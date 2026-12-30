#!/usr/bin/env python3
"""Headless browser console & DOM hydration smoke test for VKB FlightDeck.

Starts an ephemeral mock FlightDeck server (isolated temp config dir) and renders
key UI routes & modals in headless Chrome/Chromium, verifying:
  - Zero uncaught JS errors / unhandled rejections (<meta id="fd-js-errors" content="0">)
  - Live DOM hydration (diagram dropdowns rendered, audit pill updated, modals open, /hud live)
"""

from __future__ import annotations

import importlib.util
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
os.environ.setdefault("VKB_FLIGHTDECK_NO_LIVE_HID", "1")


def _find_chrome_cmd() -> list[str] | None:
    for cand in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        exe = shutil.which(cand)
        if exe:
            return [exe]
    if shutil.which("flatpak"):
        chk = subprocess.run(
            ["flatpak", "info", "com.google.Chrome"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if chk.returncode == 0:
            return ["flatpak", "run", "com.google.Chrome"]
    return None


def _load_configurator():
    spec = importlib.util.spec_from_file_location("vkb_cfg_smoke", ROOT / "vkb-ac8-configurator.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _dump_dom(chrome_cmd: list[str], url: str) -> str:
    cmd = chrome_cmd + [
        "--headless=new",
        "--no-sandbox",
        "--no-proxy-server",
        "--disable-gpu",
        "--window-size=1440,960",
        "--virtual-time-budget=3000",
        "--dump-dom",
        url,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        raise RuntimeError(f"Chrome failed ({proc.returncode}) on {url}: {proc.stderr[-300:]}")
    return proc.stdout


def main() -> int:
    chrome_cmd = _find_chrome_cmd()
    if not chrome_cmd:
        print("SMOKE_BROWSER_SKIPPED (no Chrome/Chromium found)")
        return 0

    cfg_mod = _load_configurator()
    with tempfile.TemporaryDirectory(prefix="vkb-fd-browser-smoke-") as td:
        cfg_mod.CONFIG_DIR = td
        cfg_mod.CONFIG_PATH = os.path.join(td, "bindings.json")
        cfg_mod.PROFILES_DIR = os.path.join(td, "profiles")
        cfg_mod.PAUSE_PATH = os.path.join(td, "paused")

        hw_st = cfg_mod.HwWebState(
            cfg_mod.HwConfig(),
            mode="mock",
            captures_dir=os.path.join(td, "captures"),
            backups_dir=os.path.join(td, "backups"),
        )
        srv = cfg_mod.create_server("127.0.0.1", 0, hw_state=hw_st)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        checks = [
            ("/", [r'class="pdf-select"', r'id="btn-audit-pill"[^>]*>[^<]*%']),
            ("/?modal=audit", [r'<dialog[^>]*id="audit-dialog"[^>]*open']),
            ("/?modal=kneeboard-diagram", [r'<dialog[^>]*id="kneeboard-dialog"[^>]*open', r'id="kneeboard-diagram-img"']),
            ("/?modal=setup", [r'<dialog[^>]*id="setup-dialog"[^>]*open', r'id="setup-cli-switch-cmd"']),
            ("/?modal=shortcuts", [r'<dialog[^>]*id="shortcuts-dialog"[^>]*open']),
            ("/?modal=obs-hud", [r'<dialog[^>]*id="obs-hud-dialog"[^>]*open', r'id="obs-hud-url"']),
            ("/?modal=led-palette", [r'<dialog[^>]*id="led-palette-dialog"[^>]*open', r'id="btn-palette-all-off"']),
            ("/?modal=about", [r'<dialog[^>]*id="about-dialog"[^>]*open', r'id="about-version-pill"']),
            ("/hud", [r'id="ann-gear"', r'id="ann-brk"', r'id="hud-stick-dot"']),
        ]
        try:
            for route, patterns in checks:
                dom = _dump_dom(chrome_cmd, base + route)
                m = re.search(r'<meta[^>]+id="fd-js-errors"[^>]+content="([^"]*)"', dom)
                if not m:
                    raise AssertionError(f"{route}: missing <meta id=\"fd-js-errors\">")
                if m.group(1) != "0":
                    raise AssertionError(f"{route}: uncaught JS error(s): {m.group(1)}")
                for pat in patterns:
                    if not re.search(pat, dom):
                        raise AssertionError(f"{route}: DOM missing expected pattern {pat!r}")
                print(f"BROWSER_OK {route}")
        finally:
            srv.shutdown()
            srv.server_close()
            t.join(timeout=2)

    print("SMOKE_BROWSER_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
