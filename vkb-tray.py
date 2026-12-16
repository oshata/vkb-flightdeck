#!/usr/bin/env python3
"""
KDE Plasma / AppIndicator3 system tray companion for VKB FlightDeck.
Provides quick access to Open FlightDeck UI, Start/Stop Bridge,
Pause/Resume Virtual Pad, Load Profile, and Quit FlightDeck.
"""

import argparse
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("AppIndicator3", "0.1")
from gi.repository import AppIndicator3, GLib, Gtk  # noqa: E402

BIN_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIGURATOR_SCRIPT = os.path.join(BIN_DIR, "vkb-ac8-configurator.py")
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def find_tray_icon() -> str:
    """Resolve the FlightDeck tray icon path across source and AppImage layouts."""
    for candidate in (
        os.path.join(BIN_DIR, "assets", "vkb-flightdeck.png"),
        os.path.join(BIN_DIR, "vkb-flightdeck.png"),
    ):
        if os.path.exists(candidate):
            return candidate
    return "input-gaming"


def api_json(base_url: str, path: str, payload=None, timeout: float = 1.5):
    """Call local FlightDeck HTTP API bypassing shell HTTP_PROXY."""
    url = f"{base_url.rstrip('/')}{path}"
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST" if data is not None else "GET",
        headers={"Content-Type": "application/json"} if data is not None else {},
    )
    with OPENER.open(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw.strip() else {}


class FlightDeckTray:
    def __init__(self, port: int = 47892, spawn: bool = True):
        self.port = port
        self.base_url = f"http://127.0.0.1:{port}"
        self.spawn = spawn
        self._last_profiles: list[str] = []

        self.ind = AppIndicator3.Indicator.new(
            "vkb-flightdeck",
            find_tray_icon(),
            AppIndicator3.IndicatorCategory.APPLICATION_STATUS,
        )
        self.ind.set_status(AppIndicator3.IndicatorStatus.ACTIVE)
        self.ind.set_title("VKB FlightDeck")

        self.menu = Gtk.Menu()

        self.item_status = Gtk.MenuItem(label="FlightDeck: Connecting…")
        self.item_status.set_sensitive(False)
        self.menu.append(self.item_status)
        self.menu.append(Gtk.SeparatorMenuItem())

        self.item_open = Gtk.MenuItem(label="Open FlightDeck UI")
        self.item_open.connect("activate", self.on_open)
        self.menu.append(self.item_open)

        self.item_bridge = Gtk.MenuItem(label="Start Bridge")
        self.item_bridge.connect("activate", self.on_toggle_bridge)
        self.menu.append(self.item_bridge)

        self.item_pause = Gtk.MenuItem(label="Pause Virtual Pad")
        self.item_pause.connect("activate", self.on_toggle_pause)
        self.menu.append(self.item_pause)

        self.item_profiles = Gtk.MenuItem(label="Load Profile")
        self.profiles_menu = Gtk.Menu()
        self.item_profiles.set_submenu(self.profiles_menu)
        self.menu.append(self.item_profiles)

        self.menu.append(Gtk.SeparatorMenuItem())
        self.item_quit = Gtk.MenuItem(label="Quit FlightDeck")
        self.item_quit.connect("activate", self.on_quit)
        self.menu.append(self.item_quit)

        self.menu.show_all()
        self.ind.set_menu(self.menu)

        if self.spawn:
            self._ensure_backend()

        self._refresh_async()
        GLib.timeout_add_seconds(2, self._on_timer)

    def _ensure_backend(self):
        try:
            api_json(self.base_url, "/api/meta", timeout=0.6)
            return
        except Exception:
            pass
        if os.path.exists(CONFIGURATOR_SCRIPT):
            subprocess.Popen(
                [sys.executable, CONFIGURATOR_SCRIPT, "--no-open", "--port", str(self.port)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )

    def _on_timer(self) -> bool:
        self._refresh_async()
        return True

    def _refresh_async(self):
        threading.Thread(target=self._fetch_state, daemon=True).start()

    def _fetch_state(self):
        try:
            state = api_json(self.base_url, "/api/last-input", timeout=1.2)
            profiles = api_json(self.base_url, "/api/profiles", timeout=1.2)
            GLib.idle_add(self._apply_state, True, state, profiles)
        except Exception:
            GLib.idle_add(self._apply_state, False, {}, [])

    def _apply_state(self, online: bool, state: dict, profiles: list) -> bool:
        if not online:
            self.item_status.set_label("FlightDeck: Offline")
            self.item_bridge.set_label("Start Bridge")
            self.item_bridge.set_sensitive(False)
            self.item_pause.set_sensitive(False)
            return False

        running = bool(state.get("bridge_running"))
        paused = bool(state.get("paused"))
        mode = "TM HOTAS" if state.get("output_mode") == "thrustmaster" else "Xbox+KB"
        auto_prof = state.get("active_auto_profile")

        if not running:
            status_lbl = "FlightDeck: Ready (Bridge Stopped)"
        elif paused:
            status_lbl = "FlightDeck: Bridge Paused"
        elif auto_prof:
            status_lbl = f"FlightDeck: {mode} [{auto_prof}]"
        else:
            status_lbl = f"FlightDeck: {mode} Active"

        self.item_status.set_label(status_lbl)
        self.item_bridge.set_sensitive(True)
        self.item_bridge.set_label("Stop Bridge" if running else "Start Bridge")
        self.item_pause.set_sensitive(True)
        self.item_pause.set_label("Resume Virtual Pad" if paused else "Pause Virtual Pad")

        prof_list = [str(p) for p in (profiles or [])]
        if prof_list != self._last_profiles:
            self._last_profiles = prof_list
            for child in self.profiles_menu.get_children():
                self.profiles_menu.remove(child)
            if not prof_list:
                empty = Gtk.MenuItem(label="(No saved profiles)")
                empty.set_sensitive(False)
                self.profiles_menu.append(empty)
            else:
                for name in prof_list:
                    mi = Gtk.MenuItem(label=name)
                    mi.connect("activate", self.on_load_profile, name)
                    self.profiles_menu.append(mi)
            self.profiles_menu.show_all()
        return False

    def on_open(self, _widget):
        if self.spawn:
            self._ensure_backend()
        webbrowser.open(self.base_url)

    def on_toggle_bridge(self, _widget):
        threading.Thread(
            target=lambda: (api_json(self.base_url, "/api/bridge/toggle", {}), self._refresh_async()),
            daemon=True,
        ).start()

    def on_toggle_pause(self, _widget):
        threading.Thread(
            target=lambda: (api_json(self.base_url, "/api/pause", {}), self._refresh_async()),
            daemon=True,
        ).start()

    def on_load_profile(self, _widget, name: str):
        threading.Thread(
            target=lambda: (
                api_json(self.base_url, "/api/profiles/load", {"name": name}),
                self._refresh_async(),
            ),
            daemon=True,
        ).start()

    def on_quit(self, _widget):
        try:
            api_json(self.base_url, "/api/quit", {}, timeout=1.0)
        except Exception:
            pass
        Gtk.main_quit()


def main():
    parser = argparse.ArgumentParser(description="VKB FlightDeck KDE/AppIndicator Tray")
    parser.add_argument("--port", type=int, default=47892, help="Configurator port (default: 47892)")
    parser.add_argument("--no-spawn", action="store_true", help="Do not auto-start configurator backend")
    args = parser.parse_args()
    FlightDeckTray(port=args.port, spawn=not args.no_spawn)
    Gtk.main()


if __name__ == "__main__":
    main()
