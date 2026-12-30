#!/usr/bin/env python3
"""
Cross-desktop Linux system tray companion for VKB FlightDeck.
Supports Wayland/GNOME/KDE/XFCE/Sway via AyatanaAppIndicator3, legacy
AppIndicator3, or Gtk.StatusIcon fallback.
Provides quick access to Open FlightDeck UI, Telemetry HUD, Start/Stop Bridge,
Pause/Resume Virtual Pad, Output Mode, Grab, Reactive LEDs, Load Profile, and Quit.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser

AppIndicator = GLib = Gtk = None  # type: ignore[assignment]
TRAY_BACKEND = "none"
HAS_GTK = False

try:
    import gi

    gi.require_version("Gtk", "3.0")
    from gi.repository import GLib, Gtk  # noqa: E402
    HAS_GTK = True
    for _mod_name in ("AyatanaAppIndicator3", "AppIndicator3"):
        try:
            gi.require_version(_mod_name, "0.1")
            if _mod_name == "AyatanaAppIndicator3":
                from gi.repository import AyatanaAppIndicator3 as AppIndicator  # noqa: E402
            else:
                from gi.repository import AppIndicator3 as AppIndicator  # noqa: E402
            TRAY_BACKEND = _mod_name
            break
        except (ImportError, ValueError):
            continue
    if TRAY_BACKEND == "none" and hasattr(Gtk, "StatusIcon"):
        TRAY_BACKEND = "GtkStatusIcon"
except (ImportError, ValueError):
    HAS_GTK = False
    TRAY_BACKEND = "none"

BIN_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIGURATOR_SCRIPT = os.path.join(BIN_DIR, "vkb-ac8-configurator.py")
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

QUICK_SETTING_MODES = [
    ("xbox", "Xbox 360 + Keyboard"),
    ("thrustmaster", "T.Flight Hotas 4 (uhid)"),
    ("hotas", "Combined Virtual HOTAS (32-Btn)"),
]


def detect_tray_environment() -> dict:
    """Inspect current Linux desktop/Wayland/tray/notification capabilities."""
    notify_backend = "none"
    if shutil.which("notify-send"):
        notify_backend = "notify-send"
    elif shutil.which("gdbus"):
        notify_backend = "gdbus"
    return {
        "desktop": os.environ.get("XDG_CURRENT_DESKTOP", "unknown"),
        "session_type": os.environ.get("XDG_SESSION_TYPE", "unknown"),
        "tray_backend": TRAY_BACKEND,
        "has_gtk": HAS_GTK,
        "notify_backend": notify_backend,
        "install_hints": {
            "fedora": "sudo dnf install python3-gobject libayatana-appindicator-gtk3 libnotify",
            "ubuntu_debian": "sudo apt install python3-gi gir1.2-ayatanaappindicator3-0.1 libnotify-bin",
            "arch": "sudo pacman -S python-gobject libayatana-appindicator libnotify",
        },
    }


def status_label_for_state(state: dict) -> str:
    """Format a concise human status label for the system tray menu."""
    running = bool((state or {}).get("bridge_running"))
    paused = bool((state or {}).get("paused"))
    om = str((state or {}).get("output_mode") or "xbox").lower()
    mode = {"thrustmaster": "TM HOTAS", "hotas": "Virtual HOTAS"}.get(om, "Xbox+KB")
    auto_prof = (state or {}).get("active_auto_profile")
    if not running:
        return "FlightDeck: Ready (Bridge Stopped)"
    if paused:
        return "FlightDeck: Bridge Paused"
    if auto_prof:
        return f"FlightDeck: {mode} [{auto_prof}]"
    return f"FlightDeck: {mode} Active"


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
        self._suppress_toggles = False
        self._last_output_mode = "xbox"
        self._last_grab = False
        self._last_reactive_leds = False

        self.ind = None
        self.status_icon = None
        icon_path = find_tray_icon()
        if AppIndicator is not None:
            self.ind = AppIndicator.Indicator.new(
                "vkb-flightdeck",
                icon_path,
                AppIndicator.IndicatorCategory.APPLICATION_STATUS,
            )
            self.ind.set_status(AppIndicator.IndicatorStatus.ACTIVE)
            self.ind.set_title("VKB FlightDeck")
        elif hasattr(Gtk, "StatusIcon"):
            if os.path.isfile(icon_path):
                self.status_icon = Gtk.StatusIcon.new_from_file(icon_path)
            else:
                self.status_icon = Gtk.StatusIcon.new_from_icon_name(icon_path)
            self.status_icon.set_tooltip_text("VKB FlightDeck")
            self.status_icon.set_visible(True)

        self.menu = Gtk.Menu()

        self.item_status = Gtk.MenuItem(label="FlightDeck: Connecting…")
        self.item_status.set_sensitive(False)
        self.menu.append(self.item_status)
        self.menu.append(Gtk.SeparatorMenuItem())

        self.item_open = Gtk.MenuItem(label="Open FlightDeck UI")
        self.item_open.connect("activate", self.on_open)
        self.menu.append(self.item_open)

        self.item_hud = Gtk.MenuItem(label="Open Telemetry HUD (/hud)")
        self.item_hud.connect("activate", self.on_open_hud)
        self.menu.append(self.item_hud)

        self.item_bridge = Gtk.MenuItem(label="Start Bridge")
        self.item_bridge.connect("activate", self.on_toggle_bridge)
        self.menu.append(self.item_bridge)

        self.item_pause = Gtk.MenuItem(label="Pause Virtual Pad")
        self.item_pause.connect("activate", self.on_toggle_pause)
        self.menu.append(self.item_pause)

        self.item_mode = Gtk.MenuItem(label="Output Mode")
        self.mode_menu = Gtk.Menu()
        self.mode_items = {}
        for mode_id, label in QUICK_SETTING_MODES:
            mi = Gtk.CheckMenuItem(label=label)
            mi.connect("toggled", self.on_select_mode, mode_id)
            self.mode_items[mode_id] = mi
            self.mode_menu.append(mi)
        self.item_mode.set_submenu(self.mode_menu)
        self.menu.append(self.item_mode)

        self.item_grab = Gtk.CheckMenuItem(label="Grab Raw VKB")
        self.item_grab.connect("toggled", self.on_toggle_quick_setting, "grab")
        self.menu.append(self.item_grab)

        self.item_leds = Gtk.CheckMenuItem(label="Reactive LEDs")
        self.item_leds.connect("toggled", self.on_toggle_quick_setting, "reactive_leds")
        self.menu.append(self.item_leds)

        self.item_led_stealth = Gtk.CheckMenuItem(label="Stealth Mode (LEDs Off)")
        self.item_led_stealth.connect("toggled", self.on_toggle_quick_setting, "led_stealth_off")
        self.menu.append(self.item_led_stealth)

        self.item_led_factory = Gtk.MenuItem(label="Restore Factory LEDs")
        self.item_led_factory.connect("activate", self.on_restore_factory_leds)
        self.menu.append(self.item_led_factory)

        self.item_profiles = Gtk.MenuItem(label="Load Profile")
        self.profiles_menu = Gtk.Menu()
        self.item_profiles.set_submenu(self.profiles_menu)
        self.menu.append(self.item_profiles)

        self.menu.append(Gtk.SeparatorMenuItem())
        self.item_quit = Gtk.MenuItem(label="Quit FlightDeck")
        self.item_quit.connect("activate", self.on_quit)
        self.menu.append(self.item_quit)

        self.menu.show_all()
        if self.ind is not None:
            self.ind.set_menu(self.menu)
        elif self.status_icon is not None:
            self.status_icon.connect("popup-menu", self._on_status_icon_popup)
            self.status_icon.connect("activate", self.on_open)

        if self.spawn:
            self._ensure_backend()

        self._refresh_async()
        GLib.timeout_add_seconds(2, self._on_timer)

    def _on_status_icon_popup(self, icon, button, activate_time):
        self.menu.popup(None, None, Gtk.StatusIcon.position_menu, icon, button, activate_time)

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
            cfg = api_json(self.base_url, "/api/config", timeout=1.2)
            GLib.idle_add(self._apply_state, True, state, profiles, cfg)
        except Exception:
            GLib.idle_add(self._apply_state, False, {}, [], {})

    def _apply_state(self, online: bool, state: dict, profiles: list, cfg: dict | None = None) -> bool:
        if not online:
            self.item_status.set_label("FlightDeck: Offline")
            self.item_bridge.set_label("Start Bridge")
            self.item_bridge.set_sensitive(False)
            self.item_pause.set_sensitive(False)
            self.item_mode.set_sensitive(False)
            self.item_grab.set_sensitive(False)
            self.item_leds.set_sensitive(False)
            self.item_led_stealth.set_sensitive(False)
            return False

        running = bool(state.get("bridge_running"))
        paused = bool(state.get("paused"))
        settings = ((cfg or {}).get("settings") or {})
        out_mode = str(settings.get("output_mode") or state.get("output_mode") or "xbox")
        grab_on = bool(settings.get("grab", False))
        leds_on = bool(settings.get("reactive_leds", False))
        stealth_on = bool(settings.get("led_stealth_off", False))

        self.item_status.set_label(status_label_for_state(state))
        self.item_bridge.set_sensitive(True)
        self.item_bridge.set_label("Stop Bridge" if running else "Start Bridge")
        self.item_pause.set_sensitive(True)
        self.item_pause.set_label("Resume Virtual Pad" if paused else "Pause Virtual Pad")
        self.item_mode.set_sensitive(True)
        self.item_grab.set_sensitive(True)
        self.item_leds.set_sensitive(True)
        self.item_led_stealth.set_sensitive(True)

        self._suppress_toggles = True
        try:
            self._last_output_mode = out_mode
            self._last_grab = grab_on
            self._last_reactive_leds = leds_on
            for mid, mi in self.mode_items.items():
                mi.set_active(mid == out_mode)
            self.item_grab.set_active(grab_on)
            self.item_leds.set_active(leds_on)
            self.item_led_stealth.set_active(stealth_on)
        finally:
            self._suppress_toggles = False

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

    def on_open_hud(self, _widget):
        if self.spawn:
            self._ensure_backend()
        webbrowser.open(f"{self.base_url}/hud")

    def on_select_mode(self, widget, mode_id: str):
        if self._suppress_toggles or not widget.get_active():
            return
        threading.Thread(
            target=lambda: (
                api_json(self.base_url, "/api/quick-setting", {"key": "output_mode", "value": mode_id}),
                self._refresh_async(),
            ),
            daemon=True,
        ).start()

    def on_toggle_quick_setting(self, widget, key: str):
        if self._suppress_toggles:
            return
        val = bool(widget.get_active())
        threading.Thread(
            target=lambda: (
                api_json(self.base_url, "/api/quick-setting", {"key": key, "value": val}),
                self._refresh_async(),
            ),
            daemon=True,
        ).start()

    def on_restore_factory_leds(self, _widget):
        was_stealth = bool(self.item_led_stealth.get_active())

        def _work():
            if was_stealth:
                try:
                    api_json(self.base_url, "/api/quick-setting", {"key": "led_stealth_off", "value": False})
                except Exception:
                    pass
            try:
                api_json(self.base_url, "/api/leds/live", {"action": "factory_restore"}, timeout=5.0)
            except Exception:
                pass
            self._refresh_async()

        threading.Thread(target=_work, daemon=True).start()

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


def main(argv=None):
    parser = argparse.ArgumentParser(description="VKB FlightDeck Cross-Desktop Linux System Tray")
    parser.add_argument("--port", type=int, default=47892, help="Configurator port (default: 47892)")
    parser.add_argument("--no-spawn", action="store_true", help="Do not auto-start configurator backend")
    parser.add_argument("--check-env", action="store_true", help="Inspect Linux desktop/tray/notification support and exit")
    parser.add_argument("--json", action="store_true", help="Emit JSON for --check-env")
    args = parser.parse_args(argv)
    if args.check_env:
        info = detect_tray_environment()
        if args.json:
            print(json.dumps(info, indent=2))
        else:
            print(f"Desktop:      {info['desktop']} ({info['session_type']})")
            print(f"Tray Backend: {info['tray_backend']}")
            print(f"OSD Backend:  {info['notify_backend']}")
            if info["tray_backend"] == "none":
                print("Install GTK3 + AyatanaAppIndicator3:")
                for distro, cmd in info["install_hints"].items():
                    print(f"  {distro}: {cmd}")
        return 0
    if not HAS_GTK or TRAY_BACKEND == "none":
        info = detect_tray_environment()
        print(
            "GTK3 + AyatanaAppIndicator3/AppIndicator3 (or Gtk.StatusIcon) is required to run vkb-tray.py.\n"
            f"  Fedora:        {info['install_hints']['fedora']}\n"
            f"  Ubuntu/Debian: {info['install_hints']['ubuntu_debian']}\n"
            f"  Arch Linux:    {info['install_hints']['arch']}",
            file=sys.stderr,
        )
        sys.exit(1)
    FlightDeckTray(port=args.port, spawn=not args.no_spawn)
    Gtk.main()
    return 0


if __name__ == "__main__":
    main()
