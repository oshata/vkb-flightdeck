#!/usr/bin/env python3
"""
VKB Gladiator EVO R & STECS Mini Visual Configurator for Ace Combat 8.
Uses the official VKB PDF diagrams as interactive backgrounds with dropdowns,
hybrid Xbox 360 + Keyboard + Thrustmaster UHID output modes, live SVG response
curve preview, missing-command checklist, profile management, and live telemetry.
"""

import argparse
import json
import os
import selectors
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import evdev
from evdev import ecodes

VKB_VENDOR = 0x231D
THROTTLE_PIDS = {0x012B, 0x012C, 0x012D, 0x012E, 0x012F, 0x0130, 0x0131, 0x0132, 0x0133}
BTN_BASE = ecodes.BTN_JOYSTICK

BIN_DIR = os.path.dirname(os.path.abspath(__file__))
if BIN_DIR not in sys.path:
    sys.path.insert(0, BIN_DIR)

from port.config import Config as HwConfig
from port.web import (WebState as HwWebState, handle_api_get as hw_handle_get,
                      handle_api_post as hw_handle_post,
                      serve_ui_html as hw_serve_ui_html)
FALLBACK_BIN = os.path.expanduser("~/.local/bin")
BRIDGE_SCRIPT = os.path.join(BIN_DIR, "vkb-ac8-hotas.py")
LAUNCH_SCRIPT = os.path.join(BIN_DIR, "vkb-ac8-launch.sh")


def _find_img(name):
    p = os.path.join(BIN_DIR, name)
    return p if os.path.exists(p) else os.path.join(FALLBACK_BIN, name)


STECS_IMG = _find_img("vkb-stecs.png")
GLADIATOR_IMG = _find_img("vkb-gladiator.png")

CONFIG_DIR = os.path.expanduser("~/.config/vkb-ac8-hotas")
CONFIG_PATH = os.path.join(CONFIG_DIR, "bindings.json")
PROFILES_DIR = os.path.join(CONFIG_DIR, "profiles")
PAUSE_PATH = os.path.join(CONFIG_DIR, "paused")
TELEMETRY_ADDR = ("127.0.0.1", 47891)

DEFAULT_SETTINGS = {
    "output_mode": "xbox",
    "grab": False,
    "deadzone": 0.04,
    "expo": 1.25,
    "cam_deadzone": 0.08,
    "twist_threshold": 0.30,
    "throttle_idle_cutoff": False,
    "throttle_center": 0.50,
    "throttle_deadband": 0.05,
    "smart_high_g": False,
    "invert_y": False,
    "invert_ry": False,
    "invert_throttle": False,
}

DEFAULT_SLOTS = {
    "stick": {
        "MT_A": {"type": "btn", "btn": "1"},
        "MT_B": {"type": "btn", "btn": "2"},
        "A2_A": {"type": "btn", "btn": "3"},
        "B1_A": {"type": "btn", "btn": "4"},
        "D1_A": {"type": "btn", "btn": "5"},
        "A3_A": {"type": "btn", "btn": "10"},
        "A3_B": {"type": "btn", "btn": "6"},
        "A3_C": {"type": "btn", "btn": "8"},
        "A3_D": {"type": "btn", "btn": "9"},
        "A3_E": {"type": "btn", "btn": "7"},
        "A4_A": {"type": "btn", "btn": "15"},
        "A4_B": {"type": "btn", "btn": "11"},
        "A4_C": {"type": "btn", "btn": "13"},
        "A4_D": {"type": "btn", "btn": "14"},
        "A4_E": {"type": "btn", "btn": "12"},
        "C1_A": {"type": "btn", "btn": "20"},
        "C1_B": {"type": "btn", "btn": "16"},
        "C1_C": {"type": "btn", "btn": "18"},
        "C1_D": {"type": "btn", "btn": "19"},
        "C1_E": {"type": "btn", "btn": "17"},
        "RFT_A": {"type": "btn", "btn": "22"},
        "RFT_B": {"type": "btn", "btn": "21"},
        "EN1_A": {"type": "btn", "btn": "23"},
        "EN1_B": {"type": "btn", "btn": "24"},
        "SW1_A": {"type": "btn", "btn": "25"},
        "SW1_B": {"type": "btn", "btn": "26"},
        "BASE_A": {"type": "btn", "btn": "28"},
        "BASE_B": {"type": "btn", "btn": "27"},
        "BASE_C": {"type": "btn", "btn": "29"},
        "A1_B": {"type": "hat_dir", "dir": "UP"},
        "A1_C": {"type": "hat_dir", "dir": "DOWN"},
        "A1_D": {"type": "hat_dir", "dir": "LEFT"},
        "A1_E": {"type": "hat_dir", "dir": "RIGHT"},
        "AX_X": {"type": "axis", "axis": "ABS_X"},
        "AX_Y": {"type": "axis", "axis": "ABS_Y"},
        "AX_TWIST": {"type": "axis", "axis": "ABS_RZ"},
        "AX_THROTTLE": {"type": "axis", "axis": "ABS_Z"},
        "A1_X": {"type": "axis", "axis": "ABS_RX"},
        "A1_Y": {"type": "axis", "axis": "ABS_RY"},
    },
    "throttle": {
        "Base_7": {"type": "btn", "btn": "1"},
        "Base_6": {"type": "btn", "btn": "2"},
        "Base_1": {"type": "btn", "btn": "3"},
        "Base_2": {"type": "btn", "btn": "4"},
        "Base_3": {"type": "btn", "btn": "5"},
        "Base_4": {"type": "btn", "btn": "6"},
        "Base_5": {"type": "btn", "btn": "7"},
        "AFT_L": {"type": "btn", "btn": "8"},
        "FWD_TRIG_1": {"type": "btn", "btn": "9"},
        "FWD_TRIG_2": {"type": "btn", "btn": "17"},
        "WEP": {"type": "btn", "btn": "10"},
        "RST": {"type": "btn", "btn": "11"},
        "RING_ENCODE_1": {"type": "btn", "btn": "12"},
        "RING_ENCODE_2": {"type": "btn", "btn": "13"},
        "SIDE_ENCODE_1": {"type": "btn", "btn": "15"},
        "SIDE_ENCODE_2": {"type": "btn", "btn": "14"},
        "AFT_R": {"type": "btn", "btn": "16"},
        "ENT": {"type": "btn", "btn": "18"},
        "OTS_1": {"type": "btn", "btn": "19"},
        "BRK_1": {"type": "btn", "btn": "20"},
        "MB1_1": {"type": "btn", "btn": "21"},
        "RADIO_1": {"type": "btn", "btn": "22"},
        "MB2_1": {"type": "btn", "btn": "23"},
        "OP_1": {"type": "btn", "btn": "24"},
        "BRK_2": {"type": "btn", "btn": "25"},
        "BRK_3": {"type": "btn", "btn": "26"},
        "BRK_4": {"type": "btn", "btn": "28"},
        "BRK_5": {"type": "btn", "btn": "27"},
        "OTS_2": {"type": "btn", "btn": "31"},
        "OTS_3": {"type": "btn", "btn": "29"},
        "OTS_4": {"type": "btn", "btn": "30"},
        "OTS_5": {"type": "btn", "btn": "32"},
        "MB1_2": {"type": "hat_dir", "dir": "UP"},
        "MB1_3": {"type": "hat_dir", "dir": "DOWN"},
        "MB1_4": {"type": "hat_dir", "dir": "LEFT"},
        "MB1_5": {"type": "hat_dir", "dir": "RIGHT"},
        "Ax_MTG_L": {"type": "axis", "axis": "ABS_X"},
        "Ax_MTG_R": {"type": "axis", "axis": "ABS_Y"},
        "Ax_Thumb": {"type": "axis", "axis": "ABS_Z"},
        "Ax_MB1_x": {"type": "axis", "axis": "ABS_RX"},
        "Ax_MB1_y": {"type": "axis", "axis": "ABS_RY"},
    },
}

DEFAULT_CONFIG = {
    "settings": DEFAULT_SETTINGS,
    "stick": {
        "buttons": {
            "1": "A", "3": "B", "4": "X", "5": "Y",
            "6": "R3", "7": "LB", "8": "RB", "9": "BACK", "10": "START",
            "13": "HIGH_G", "14": "HIGH_G",
        },
        "axes": {
            "ABS_X": "LX", "ABS_Y": "LY", "ABS_RX": "RX", "ABS_RY": "RY",
            "ABS_RZ": "TWIST_YAW",
        },
        "hat": "DPAD",
    },
    "throttle": {
        "buttons": {
            "1": "B", "2": "X", "3": "Y", "4": "LB", "5": "RB", "6": "R3",
            "7": "BACK", "8": "START", "9": "A", "10": "B",
            "11": "HIGH_G", "12": "HIGH_G", "13": "FLARES", "14": "FLARES",
        },
        "axes": {
            "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE",
            "ABS_RX": "RX", "ABS_RY": "RY",
        },
        "hat": "DPAD",
    },
    "pdf_slots": DEFAULT_SLOTS,
}

last_input_lock = threading.Lock()
last_input = {
    "bridge_running": False,
    "output_mode": "xbox",
    "paused": False,
    "grabbed": False,
    "device": None,
    "button": None,
    "ts": 0,
    "held": {"stick": [], "throttle": []},
    "hat": {"stick": [], "throttle": []},
    "axes_active": {"stick": {}, "throttle": {}},
    "axes_raw": {"stick": {}, "throttle": {}},
    "xbox": {"lx": 0, "ly": 0, "rx": 0, "ry": 0, "lt": 0, "rt": 0, "buttons": [], "dpad": [0, 0]},
}
telemetry_last_seen = 0.0
axis_baseline = {"stick": {}, "throttle": {}}
axis_ranges = {"stick": {}, "throttle": {}}
bridge_proc = None


def btn_num(code: int) -> int:
    if code >= ecodes.BTN_TRIGGER_HAPPY1:
        return 17 + (code - ecodes.BTN_TRIGGER_HAPPY1)
    return 1 + (code - BTN_BASE)


def normalize_config(cfg):
    if "settings" not in cfg:
        cfg["settings"] = dict(DEFAULT_SETTINGS)
    else:
        for k, v in DEFAULT_SETTINGS.items():
            cfg["settings"].setdefault(k, v)
    if "pdf_slots" not in cfg:
        cfg["pdf_slots"] = json.loads(json.dumps(DEFAULT_SLOTS))
    return cfg


def load_config():
    os.makedirs(CONFIG_DIR, exist_ok=True)
    if not os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        return json.loads(json.dumps(DEFAULT_CONFIG))
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return normalize_config(json.load(f))


def save_config(cfg):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(normalize_config(cfg), f, indent=2)


def list_profiles():
    os.makedirs(PROFILES_DIR, exist_ok=True)
    return sorted(f[:-5] for f in os.listdir(PROFILES_DIR) if f.endswith(".json"))


def safe_profile_name(name):
    safe = "".join(c for c in name if c.isalnum() or c in ("-", "_")).strip()
    if not safe:
        raise ValueError("Invalid profile name")
    return safe


def save_profile(name, cfg):
    os.makedirs(PROFILES_DIR, exist_ok=True)
    safe = safe_profile_name(name)
    with open(os.path.join(PROFILES_DIR, safe + ".json"), "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    return safe


def load_profile(name):
    safe = safe_profile_name(name)
    with open(os.path.join(PROFILES_DIR, safe + ".json"), "r", encoding="utf-8") as f:
        return normalize_config(json.load(f))


def delete_profile(name):
    safe = safe_profile_name(name)
    p = os.path.join(PROFILES_DIR, safe + ".json")
    if os.path.exists(p):
        os.remove(p)


def is_bridge_running():
    global bridge_proc
    if bridge_proc is not None and bridge_proc.poll() is None:
        return True
    if time.monotonic() - telemetry_last_seen < 1.2:
        return True
    try:
        out = subprocess.check_output(["pgrep", "-f", "vkb-ac8-hotas.py"], text=True)
        return bool(out.strip())
    except Exception:
        return False


def toggle_bridge():
    global bridge_proc
    if is_bridge_running():
        if bridge_proc is not None and bridge_proc.poll() is None:
            bridge_proc.terminate()
            try:
                bridge_proc.wait(timeout=2)
            except Exception:
                bridge_proc.kill()
            bridge_proc = None
        else:
            subprocess.run(["pkill", "-f", "vkb-ac8-hotas.py"], check=False)
        return False
    else:
        log = open("/tmp/vkb-ac8-hotas.log", "w", encoding="utf-8")
        bridge_proc = subprocess.Popen(
            [sys.executable, BRIDGE_SCRIPT],
            stdout=log,
            stderr=log,
            start_new_session=True,
        )
        return True


def telemetry_listener():
    global telemetry_last_seen, last_input
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        sock.bind(TELEMETRY_ADDR)
    except OSError:
        return
    while True:
        try:
            data, _ = sock.recvfrom(8192)
            pkt = json.loads(data.decode("utf-8"))
            telemetry_last_seen = time.monotonic()
            with last_input_lock:
                last_input["bridge_running"] = True
                last_input["output_mode"] = pkt.get("output_mode", "xbox")
                last_input["paused"] = pkt.get("paused", False)
                last_input["grabbed"] = pkt.get("grabbed", False)
                last_input["held"] = pkt.get("held", {"stick": [], "throttle": []})
                last_input["hat"] = pkt.get("hat", {"stick": [], "throttle": []})
                last_input["xbox"] = pkt.get("xbox", last_input["xbox"])
                if "axes_raw" in pkt:
                    last_input["axes_raw"] = pkt["axes_raw"]
                for s in ("stick", "throttle"):
                    for k, pct in pkt.get("axes_active", {}).get(s, {}).items():
                        last_input["axes_active"][s][k] = {"pct": pct, "exp": time.monotonic() + 0.6}
                if pkt.get("device") and pkt.get("button") and pkt.get("ts", 0) != 0:
                    if pkt["device"] != last_input["device"] or pkt["button"] != last_input["button"] or pkt.get("ts") != last_input.get("_bseq"):
                        last_input["device"] = pkt["device"]
                        last_input["button"] = pkt["button"]
                        last_input["_bseq"] = pkt.get("ts")
                        last_input["ts"] += 1
        except Exception:
            time.sleep(0.2)


def input_listener():
    global last_input
    while True:
        if time.monotonic() - telemetry_last_seen < 1.2:
            time.sleep(0.5)
            continue

        sel = selectors.DefaultSelector()
        devs = []
        for path in evdev.list_devices():
            try:
                d = evdev.InputDevice(path)
            except Exception:
                continue
            if d.info.vendor == VKB_VENDOR:
                lname = d.name.lower()
                is_throttle = (d.info.product in THROTTLE_PIDS) or any(k in lname for k in ("stecs", "throttle", "thq", "sem", "fsm"))
                side = "throttle" if is_throttle else "stick"
                for code, info in d.capabilities().get(ecodes.EV_ABS, []):
                    aname = ecodes.ABS.get(code, "")
                    if aname and info.max > info.min:
                        axis_ranges[side][aname] = (info.min, info.max)
                        axis_baseline[side][aname] = info.value
                        with last_input_lock:
                            last_input["axes_raw"][side][aname] = {"val": info.value, "min": info.min, "max": info.max}
                sel.register(d, selectors.EVENT_READ, data=side)
                devs.append(d)
            else:
                d.close()

        if not devs:
            sel.close()
            time.sleep(2.0)
            continue

        try:
            while time.monotonic() - telemetry_last_seen >= 1.2:
                for key, _ in sel.select(timeout=0.5):
                    try:
                        for ev in key.fileobj.read():
                            if ev.type == ecodes.EV_KEY and ev.value in (0, 1):
                                b = str(btn_num(ev.code))
                                with last_input_lock:
                                    held_list = last_input["held"][key.data]
                                    if ev.value == 1:
                                        if b not in held_list:
                                            held_list.append(b)
                                        last_input["device"] = key.data
                                        last_input["button"] = b
                                        last_input["ts"] += 1
                                    else:
                                        if b in held_list:
                                            held_list.remove(b)
                            elif ev.type == ecodes.EV_ABS:
                                if ev.code in (ecodes.ABS_HAT0X, ecodes.ABS_HAT0Y):
                                    with last_input_lock:
                                        hlist = last_input["hat"][key.data]
                                        if ev.code == ecodes.ABS_HAT0X:
                                            for d in ("LEFT", "RIGHT"):
                                                if d in hlist:
                                                    hlist.remove(d)
                                            if ev.value == -1:
                                                hlist.append("LEFT")
                                            elif ev.value == 1:
                                                hlist.append("RIGHT")
                                        else:
                                            for d in ("UP", "DOWN"):
                                                if d in hlist:
                                                    hlist.remove(d)
                                            if ev.value == -1:
                                                hlist.append("UP")
                                            elif ev.value == 1:
                                                hlist.append("DOWN")
                                else:
                                    aname = ecodes.ABS.get(ev.code, "")
                                    rng = axis_ranges[key.data].get(aname)
                                    if rng:
                                        lo, hi = rng
                                        span = hi - lo
                                        with last_input_lock:
                                            last_input["axes_raw"][key.data][aname] = {"val": ev.value, "min": lo, "max": hi}
                                        base = axis_baseline[key.data].get(aname, ev.value)
                                        if abs(ev.value - base) > span * 0.015:
                                            axis_baseline[key.data][aname] = ev.value
                                            pct = int(round(((ev.value - lo) / span) * 100))
                                            with last_input_lock:
                                                last_input["axes_active"][key.data][aname] = {
                                                    "pct": pct,
                                                    "exp": time.monotonic() + 0.6,
                                                }
                    except OSError:
                        raise RuntimeError("disconnected")
        except RuntimeError:
            pass
        finally:
            sel.close()
            for d in devs:
                try:
                    d.close()
                except Exception:
                    pass


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>VKB FlightDeck</title>
<style>
  :root {
    --bg: #0f172a; --card: #1e293b; --panel: #0b1220; --border: #334155;
    --text: #f1f5f9; --muted: #94a3b8; --accent: #38bdf8; --ok: #22c55e; --warn: #f59e0b; --bad: #ef4444;
  }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); padding: 12px 16px; }
  .wrap { max-width: 1700px; margin: 0 auto; }
  header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; padding-bottom: 10px; border-bottom: 1px solid var(--border); margin-bottom: 8px; }
  h1 { font-size: 18px; margin: 0; }
  .sub { font-size: 12px; color: var(--muted); margin-top: 2px; }
  .actions { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  button, select.bar-sel { cursor: pointer; border: 1px solid var(--border); background: var(--card); color: var(--text); padding: 6px 10px; border-radius: 8px; font-size: 12px; font-weight: 600; }
  button.primary { background: var(--accent); color: #082f49; border-color: var(--accent); }
  button.tab.active { background: #0c4a6e; border-color: var(--accent); color: var(--accent); }
  button:hover { filter: brightness(1.1); }
  .bar { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 8px 12px; margin-bottom: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; font-size: 12px; }
  .tuning { gap: 12px; justify-content: flex-start; }
  .tuning label { display: flex; align-items: center; gap: 5px; color: var(--text); font-weight: 600; cursor: pointer; }
  .pill { display: inline-block; padding: 2px 9px; border-radius: 999px; font-weight: 700; font-size: 11px; background: #0c4a6e; color: var(--accent); transition: all 0.1s; }
  .pill.active { background: #fde047; color: #451a03; box-shadow: 0 0 0 2px rgba(245, 158, 11, 0.75); }
  .pill.ok { background: #14532d; color: #86efac; }
  .pill.bad { background: #7f1d1d; color: #fecaca; }
  .pill.warn { background: #78350f; color: #fde68a; }
  .chk-row { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .chk-item { padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; background: var(--panel); border: 1px solid var(--border); color: var(--muted); }
  .chk-item.bound { background: #14532d; border-color: #22c55e; color: #bbf7d0; }
  .sheet-wrap { background: #fff; border-radius: 10px; overflow-x: auto; border: 2px solid var(--border); box-shadow: 0 10px 25px rgba(0,0,0,0.35); }
  .sheet-wrap.both { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; background: var(--border); }
  .sheet-wrap.both .sheet { min-width: 620px; background-color: #fff; }
  .sheet { position: relative; width: 100%; min-width: 820px; aspect-ratio: 792 / 612; background-size: 100% 100%; background-repeat: no-repeat; }
  .pdf-select {
    position: absolute; font-size: clamp(9px, 0.92vw, 12px); font-weight: 600;
    color: #0f172a; background: rgba(255, 255, 255, 0.92);
    border: 1px solid rgba(15, 23, 42, 0.28); border-radius: 3px;
    padding: 0 2px; cursor: pointer; outline: none;
  }
  .pdf-select:focus { border-color: #0284c7; box-shadow: 0 0 0 2px rgba(2, 132, 199, 0.35); z-index: 10; }
  .pdf-select.assigned { background: rgba(224, 242, 254, 0.96); border-color: #0284c7; color: #0c4a6e; }
  .pdf-select.kb { background: rgba(243, 232, 255, 0.96); border-color: #9333ea; color: #581c87; }
  .pdf-select.held { background: #fef08a !important; border-color: #d97706 !important; box-shadow: 0 0 0 3px rgba(245, 158, 11, 0.75); z-index: 20; }
  .btn-badge {
    position: absolute; font-size: clamp(8px, 0.78vw, 10px); font-weight: 700;
    color: #334155; background: rgba(241, 245, 249, 0.9);
    border: 1px dashed rgba(100, 116, 139, 0.55); border-radius: 3px;
    display: flex; align-items: center; justify-content: center; cursor: pointer; user-select: none;
  }
  .btn-badge:hover { background: #e0f2fe; border-color: #0284c7; color: #0c4a6e; }
  .btn-badge.armed { background: #fef08a; border-color: #d97706; color: #78350f; }
  .btn-badge.held { background: #fde047 !important; border-color: #b45309 !important; color: #451a03 !important; box-shadow: 0 0 0 2px rgba(245, 158, 11, 0.75); z-index: 21; }
  .xbox-bar { font-family: ui-monospace, monospace; font-size: 12px; color: var(--muted); }
  .xbox-bar strong { color: var(--text); }
  .toast { position: fixed; bottom: 18px; right: 18px; background: var(--ok); color: #052e16; font-weight: 700; padding: 10px 16px; border-radius: 8px; font-size: 13px; display: none; z-index: 50; }
  @media print {
    body { background: #fff; padding: 0; }
    header, .bar, .toast { display: none !important; }
    .sheet-wrap { border: none; box-shadow: none; }
    .sheet { min-width: 0; width: 100%; }
  }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>VKB FlightDeck</h1>
      <div class="sub">Hold STECS <code>SYS+START</code> (B1+B2) 1s in-game to pause/resume virtual pad. Click any <code>B#</code> badge + press a physical button to re-link.</div>
    </div>
    <div class="actions">
      <button id="tab-stick" class="tab active">Gladiator EVO R</button>
      <button id="tab-throttle" class="tab">STECS Mini</button>
      <button id="tab-both" class="tab">Both</button>
      <button id="tab-hw" class="tab" title="USB HID protocol bench (scan, backup/diff/restore, section masks, capture analyser)">Hardware Bench</button>
      <button id="btn-layer" class="tab" title="Switch between Normal bindings and Shift-held second layer">Layer: Normal</button>
      <button id="btn-axes-mon" class="tab">Axis Monitor</button>
      <select id="profile-select" class="bar-sel"><option value="">Load Profile…</option></select>
      <button id="btn-save-profile">Save Profile…</button>
      <button id="btn-del-profile">Delete Profile</button>
      <button id="btn-export">Export JSON</button>
      <button id="btn-import">Import JSON</button>
      <button id="btn-print">Print / PDF</button>
      <button id="btn-steam">Copy Steam Launch</button>
      <input id="import-file" type="file" accept=".json,application/json" style="display:none;" />
      <button id="btn-pause">Pause Virtual Pad</button>
      <button id="btn-clear">Clear All</button>
      <button id="btn-reset">Reset Defaults</button>
      <button id="btn-save" class="primary">Save &amp; Apply</button>
    </div>
  </header>

  <div class="bar tuning hotas-only">
    <div style="display:flex;align-items:center;gap:6px;">
      <span id="bridge-pill" class="pill bad">Bridge: Stopped</span>
      <button id="btn-bridge">Start Bridge</button>
    </div>
    <label>
      Mode:
      <select id="opt-mode" class="bar-sel">
        <option value="xbox">Xbox 360 + Keyboard (Recommended)</option>
        <option value="thrustmaster">Thrustmaster T.Flight HOTAS (uhid)</option>
      </select>
    </label>
    <label title="Hide raw VKB devices from Steam/Proton so AC8 only sees the clean virtual pad">
      <input type="checkbox" id="opt-grab" /> Grab Raw VKB
    </label>
    <label title="Keep LT=0 when throttle is at 0%-4% idle">
      <input type="checkbox" id="opt-cutoff" /> Menu-Safe 0%
    </label>
    <label title="Auto-engage High-G Turn (LT+RT) when pulling Pitch >85% while throttling/braking">
      <input type="checkbox" id="opt-smarthg" /> Smart High-G
    </label>
    <label><input type="checkbox" id="opt-invy" /> Inv Pitch</label>
    <label><input type="checkbox" id="opt-invry" /> Inv CamY</label>
    <label><input type="checkbox" id="opt-invthr" /> Inv Throttle</label>
  </div>

  <div class="bar tuning hotas-only">
    <svg id="curve-svg" width="54" height="36" viewBox="0 0 54 36" style="background:var(--panel);border:1px solid var(--border);border-radius:6px;flex-shrink:0;">
      <line x1="0" y1="36" x2="54" y2="0" stroke="#334155" stroke-width="1" stroke-dasharray="2 2"/>
      <path id="curve-path" d="" fill="none" stroke="#38bdf8" stroke-width="2"/>
    </svg>
    <label>Deadzone: <input type="range" id="opt-dz" min="0" max="0.15" step="0.01" style="width:70px;" /><span id="lbl-dz">4%</span></label>
    <label>Expo: <input type="range" id="opt-expo" min="1.0" max="2.5" step="0.05" style="width:70px;" /><span id="lbl-expo">1.25</span></label>
    <label>Twist Cut: <input type="range" id="opt-twist" min="0.15" max="0.60" step="0.05" style="width:65px;" /><span id="lbl-twist">30%</span></label>
    <label>Throttle Ctr: <input type="range" id="opt-tcenter" min="0.25" max="0.75" step="0.05" style="width:65px;" /><span id="lbl-tcenter">50%</span></label>
    <label>Deadband: <input type="range" id="opt-tdb" min="0.02" max="0.15" step="0.01" style="width:65px;" /><span id="lbl-tdb">5%</span></label>
  </div>

  <div class="bar hotas-only">
    <div>
      <strong>Hardware:</strong>
      <span id="live-pill" class="pill">Press any button or move an axis…</span>
    </div>
    <div class="chk-row" id="checklist"></div>
    <div class="xbox-bar" id="xbox-readout">Virtual Out: idle</div>
  </div>

  <div class="bar" id="axis-monitor" style="display:none; flex-direction:column; align-items:stretch; gap:6px;">
    <div style="font-weight:700;">Live Raw Axis Diagnostics (spot uncalibrated axes or jitter):</div>
    <div id="axis-monitor-grid" style="display:grid; grid-template-columns:repeat(auto-fill,minmax(210px,1fr)); gap:6px; font-family:ui-monospace,monospace; font-size:11px;"></div>
  </div>

  <div class="sheet-wrap" id="sheet-wrap">
    <div id="sheet-stick" class="sheet" style="background-image:url('/img/gladiator.png');"></div>
    <div id="sheet-throttle" class="sheet" style="background-image:url('/img/stecs.png'); display:none;"></div>
  </div>
  <div id="hw-bench-wrap" style="display:none; margin-top:6px;">
    <iframe id="hw-bench-frame" title="VKB Hardware Protocol Bench"
            data-src="/hardware?api=/api/hw&amp;embed=1&amp;theme=dark"
            style="width:100%; height:calc(100vh - 135px); min-height:680px; border:1px solid var(--border); border-radius:10px; background:#0d1117;"></iframe>
  </div>
</div>
<div id="toast" class="toast">Saved &amp; Applied!</div>

<script>
const BUTTON_ACTIONS = [
  ["NONE", "— Unassigned —"],
  ["SHIFT", "★ Shift Layer Modifier (Hold)"],
  ["A", "Machine Gun (Xbox A)"],
  ["B", "Fire Missile / Sp.Wpn (Xbox B)"],
  ["X", "Switch Special Weapon (Xbox X)"],
  ["Y", "Switch Target (Xbox Y)"],
  ["LB", "Yaw Left (Xbox LB)"],
  ["RB", "Yaw Right (Xbox RB)"],
  ["HIGH_G", "High-G Turn (LT + RT)"],
  ["FLARES", "Flares (L3 + R3)"],
  ["LT", "Airbrake (Xbox LT)"],
  ["RT", "Accelerate (Xbox RT)"],
  ["R3", "Change View (Xbox R3)"],
  ["L3", "Left Stick Click (Xbox L3)"],
  ["BACK", "Map / Radar (Xbox Back)"],
  ["START", "Pause Menu (Xbox Start)"],
  ["DPAD_UP", "Wingman Up (D-Pad Up)"],
  ["DPAD_DOWN", "Wingman Down (D-Pad Down)"],
  ["DPAD_LEFT", "Wingman Left (D-Pad Left)"],
  ["DPAD_RIGHT", "Wingman Right (D-Pad Right)"],
  ["KB_ENTER", "Key: Enter (Menu OK)"],
  ["KB_ESC", "Key: Esc (Menu Back)"],
  ["KB_SPACE", "Key: Space"],
  ["KB_UP", "Key: Arrow Up"],
  ["KB_DOWN", "Key: Arrow Down"],
  ["KB_LEFT", "Key: Arrow Left"],
  ["KB_RIGHT", "Key: Arrow Right"],
  ["KB_TAB", "Key: Tab"],
  ["KB_F12", "Key: F12 (Screenshot)"],
  ["KB_M", "Key: M"],
  ["KB_F", "Key: F"],
  ["KB_C", "Key: C"],
];

const AXIS_OPTIONS = [
  ["NONE", "— Unassigned —"],
  ["LX", "Roll (Left Stick X)"],
  ["LY", "Pitch (Left Stick Y)"],
  ["TWIST_YAW", "Yaw (Twist)"],
  ["THROTTLE", "Throttle (RT / LT Split)"],
  ["RX", "Camera X (Right Stick X)"],
  ["RY", "Camera Y (Right Stick Y)"],
];

const CORE_CHECKLIST = [
  ["Gun", ["A"]],
  ["Missile", ["B"]],
  ["Sp.Wpn", ["X"]],
  ["Target", ["Y"]],
  ["Yaw", ["LB", "RB", "TWIST_YAW"]],
  ["High-G", ["HIGH_G"]],
  ["Flares", ["FLARES"]],
  ["D-Pad", ["DPAD"]],
];

const GLADIATOR_BOXES = [
  ["A1_A", 10.45, 14.86, 22.30, 2.57, 7.58, 2.75],
  ["A1_B", 10.45, 17.59, 22.30, 2.57, 7.58, 2.75],
  ["A1_C", 10.45, 20.33, 22.30, 2.57, 7.58, 2.75],
  ["A1_D", 10.45, 23.06, 22.30, 2.57, 7.58, 2.75],
  ["A1_E", 10.45, 25.80, 22.30, 2.57, 7.58, 2.75],
  ["A2_A", 10.45, 33.57, 22.30, 2.81, 7.58, 2.75],
  ["RFT_A", 10.45, 41.58, 22.30, 2.57, 7.58, 2.75],
  ["RFT_B", 10.45, 44.32, 22.30, 2.57, 7.58, 2.75],
  ["MT_A", 10.38, 52.09, 22.30, 2.57, 7.50, 2.75],
  ["MT_B", 10.38, 54.82, 22.30, 2.57, 7.50, 2.75],
  ["C1_A", 10.38, 62.99, 22.30, 2.57, 7.50, 2.75],
  ["C1_B", 10.38, 65.72, 22.30, 2.57, 7.50, 2.75],
  ["C1_C", 10.38, 68.46, 22.30, 2.57, 7.50, 2.75],
  ["C1_D", 10.38, 71.19, 22.30, 2.57, 7.50, 2.75],
  ["C1_E", 10.38, 73.92, 22.30, 2.57, 7.50, 2.75],
  ["D1_A", 10.45, 81.25, 22.30, 2.81, 7.58, 2.75],
  ["SW1_A", 10.45, 88.81, 22.30, 2.57, 7.58, 2.75],
  ["SW1_B", 10.45, 91.54, 22.30, 2.57, 7.58, 2.75],
  ["B1_A", 73.03, 20.73, 22.30, 2.81, 70.15, 2.75],
  ["A4_A", 73.03, 28.22, 22.30, 2.57, 70.15, 2.75],
  ["A4_B", 73.03, 30.95, 22.30, 2.57, 70.15, 2.75],
  ["A4_C", 73.03, 33.69, 22.30, 2.57, 70.15, 2.75],
  ["A4_D", 73.03, 36.42, 22.30, 2.57, 70.15, 2.75],
  ["A4_E", 73.03, 39.16, 22.30, 2.57, 70.15, 2.75],
  ["A3_A", 73.03, 46.41, 22.30, 2.57, 70.15, 2.75],
  ["A3_B", 73.03, 49.15, 22.30, 2.57, 70.15, 2.75],
  ["A3_C", 73.03, 51.88, 22.30, 2.57, 70.15, 2.75],
  ["A3_D", 73.03, 54.62, 22.30, 2.57, 70.15, 2.75],
  ["A3_E", 73.03, 57.35, 22.30, 2.57, 70.15, 2.75],
  ["BASE_A", 73.03, 64.61, 22.30, 2.57, 70.15, 2.75],
  ["BASE_B", 73.03, 67.34, 22.30, 2.57, 70.15, 2.75],
  ["BASE_C", 73.03, 70.08, 22.30, 2.57, 70.15, 2.75],
  ["EN1_A", 73.03, 78.00, 22.30, 2.57, 70.15, 2.75],
  ["EN1_B", 73.03, 80.73, 22.30, 2.57, 70.15, 2.75],
  ["AX_X", 41.96, 83.18, 22.31, 2.57, null, 0],
  ["AX_Y", 41.96, 85.91, 22.31, 2.57, null, 0],
  ["AX_TWIST", 41.96, 88.65, 22.31, 2.57, null, 0],
  ["AX_THROTTLE", 41.96, 91.38, 22.31, 2.57, null, 0],
  ["A1_X", 73.02, 88.65, 22.31, 2.57, null, 0],
  ["A1_Y", 73.02, 91.38, 22.31, 2.57, null, 0],
];

const STECS_BOXES = [
  ["AFT_L", 10.45, 14.89, 22.30, 2.57, 7.58, 2.75],
  ["AFT_R", 10.45, 17.63, 22.30, 2.57, 7.58, 2.75],
  ["RADIO_1", 10.45, 23.75, 22.30, 2.57, 7.58, 2.75],
  ["RADIO_2", 10.45, 26.48, 22.30, 2.57, 7.58, 2.75],
  ["RADIO_3", 10.45, 29.22, 22.30, 2.57, 7.58, 2.75],
  ["RADIO_4", 10.45, 31.95, 22.30, 2.57, 7.58, 2.75],
  ["RADIO_5", 10.45, 34.69, 22.30, 2.57, 7.58, 2.75],
  ["BRK_1", 10.45, 40.89, 22.30, 2.57, 7.58, 2.75],
  ["BRK_2", 10.45, 43.62, 22.30, 2.57, 7.58, 2.75],
  ["BRK_3", 10.45, 46.36, 22.30, 2.57, 7.58, 2.75],
  ["BRK_4", 10.45, 49.09, 22.30, 2.57, 7.58, 2.75],
  ["BRK_5", 10.45, 51.83, 22.30, 2.57, 7.58, 2.75],
  ["OP_1", 10.45, 57.93, 22.30, 2.57, 7.58, 2.75],
  ["OP_2", 10.45, 60.67, 22.30, 2.57, 7.58, 2.75],
  ["OP_3", 10.45, 63.40, 22.30, 2.57, 7.58, 2.75],
  ["OP_4", 10.45, 66.13, 22.30, 2.57, 7.58, 2.75],
  ["OP_5", 10.45, 68.87, 22.30, 2.57, 7.58, 2.75],
  ["Base_1", 12.03, 74.97, 20.72, 2.57, 9.15, 2.75],
  ["Base_2", 12.03, 77.71, 20.72, 2.57, 9.15, 2.75],
  ["Base_3", 12.03, 80.44, 20.72, 2.57, 9.15, 2.75],
  ["Base_4", 12.03, 83.17, 20.72, 2.57, 9.15, 2.75],
  ["Base_5", 12.03, 85.91, 20.72, 2.57, 9.15, 2.75],
  ["Base_6", 12.03, 88.64, 20.72, 2.57, 9.15, 2.75],
  ["Base_7", 12.03, 91.37, 20.72, 2.57, 9.15, 2.75],
  ["OTS_1", 41.74, 18.59, 22.30, 2.57, 38.86, 2.75],
  ["OTS_2", 41.74, 21.32, 22.30, 2.57, 38.86, 2.75],
  ["OTS_3", 41.74, 24.06, 22.30, 2.57, 38.86, 2.75],
  ["OTS_4", 41.74, 26.79, 22.30, 2.57, 38.86, 2.75],
  ["OTS_5", 41.74, 29.52, 22.30, 2.57, 38.86, 2.75],
  ["SIDE_ENCODE_1", 73.03, 24.98, 22.30, 2.57, 70.15, 2.75],
  ["SIDE_ENCODE_2", 73.03, 27.71, 22.30, 2.57, 70.15, 2.75],
  ["RST", 74.31, 34.02, 21.02, 2.57, 71.43, 2.75],
  ["ENT", 74.31, 36.75, 21.02, 2.57, 71.43, 2.75],
  ["WEP", 74.31, 39.49, 21.02, 2.57, 71.43, 2.75],
  ["RING_ENCODE_1", 73.03, 45.67, 22.30, 2.57, 70.15, 2.75],
  ["RING_ENCODE_2", 73.03, 48.40, 22.30, 2.57, 70.15, 2.75],
  ["FWD_TRIG_1", 73.03, 54.53, 22.30, 2.57, 70.15, 2.75],
  ["FWD_TRIG_2", 73.03, 57.26, 22.30, 2.57, 70.15, 2.75],
  ["MB2_1", 73.03, 63.39, 22.30, 2.57, 70.15, 2.75],
  ["MB2_2", 73.03, 66.12, 22.30, 2.57, 70.15, 2.75],
  ["MB2_3", 73.03, 68.86, 22.30, 2.57, 70.15, 2.75],
  ["MB2_4", 73.03, 71.59, 22.30, 2.57, 70.15, 2.75],
  ["MB2_5", 73.03, 74.33, 22.30, 2.57, 70.15, 2.75],
  ["MB1_1", 73.03, 80.44, 22.30, 2.57, 70.15, 2.75],
  ["MB1_2", 73.03, 83.18, 22.30, 2.57, 70.15, 2.75],
  ["MB1_3", 73.03, 85.91, 22.30, 2.57, 70.15, 2.75],
  ["MB1_4", 73.03, 88.65, 22.30, 2.57, 70.15, 2.75],
  ["MB1_5", 73.03, 91.38, 22.30, 2.57, 70.15, 2.75],
  ["Ax_MTG_L", 42.53, 74.97, 21.51, 2.57, null, 0],
  ["Ax_MTG_R", 42.53, 77.71, 21.51, 2.57, null, 0],
  ["Ax_Thumb", 42.53, 80.44, 21.51, 2.57, null, 0],
  ["Ax_OTS_x", 42.53, 83.18, 21.51, 2.57, null, 0],
  ["Ax_OTS_y", 42.53, 85.91, 21.51, 2.57, null, 0],
  ["Ax_MB1_x", 42.53, 88.65, 21.51, 2.57, null, 0],
  ["Ax_MB1_y", 42.53, 91.38, 21.51, 2.57, null, 0],
];

let cfg = {};
let armedSlot = null;
let lastTs = 0;
let editLayer = "normal";

function getSlotMeta(side, slotId) {
  return (cfg.pdf_slots && cfg.pdf_slots[side] && cfg.pdf_slots[side][slotId]) || null;
}

function getBtnMap(side) {
  if (editLayer === "shift") {
    if (!cfg[side].shift_buttons) cfg[side].shift_buttons = {};
    return cfg[side].shift_buttons;
  }
  if (!cfg[side].buttons) cfg[side].buttons = {};
  return cfg[side].buttons;
}

function getSlotValue(side, slotId) {
  const meta = getSlotMeta(side, slotId);
  if (!meta) return "NONE";
  if (meta.type === "pending") return meta.pending_action || "NONE";
  if (meta.type === "btn") return getBtnMap(side)[meta.btn] || "NONE";
  if (meta.type === "axis") return (cfg[side].axes && cfg[side].axes[meta.axis]) || "NONE";
  if (meta.type === "hat_dir") return cfg[side].hat === "DPAD" ? "DPAD_" + meta.dir : "NONE";
  return "NONE";
}

function setSlotValue(side, slotId, val) {
  let meta = getSlotMeta(side, slotId);
  if (!meta) {
    if (!cfg.pdf_slots) cfg.pdf_slots = { stick: {}, throttle: {} };
    if (!cfg.pdf_slots[side]) cfg.pdf_slots[side] = {};
    cfg.pdf_slots[side][slotId] = { type: "pending", pending_action: val };
    armedSlot = { side, slotId };
    showToast(`Now press the physical button on your ${side} to link it!`);
    renderAll();
    return;
  }
  if (meta.type === "pending") { meta.pending_action = val; return; }
  if (meta.type === "btn") {
    const bmap = getBtnMap(side);
    if (val === "NONE") delete bmap[meta.btn];
    else bmap[meta.btn] = val;
  } else if (meta.type === "axis") {
    if (val === "NONE") delete cfg[side].axes[meta.axis];
    else cfg[side].axes[meta.axis] = val;
  } else if (meta.type === "hat_dir") {
    cfg[side].hat = val.startsWith("DPAD") ? "DPAD" : "NONE";
  }
  renderChecklist();
}

function styleSelect(sel, val) {
  sel.className = "pdf-select" + (val.startsWith("KB_") ? " kb" : (val !== "NONE" ? " assigned" : ""));
}

function renderSheet(side, boxes, container) {
  container.innerHTML = "";
  for (const [slotId, x, y, w, h, bx, bw] of boxes) {
    const meta = getSlotMeta(side, slotId);
    const isAxis = slotId.startsWith("AX_") || slotId.startsWith("Ax_") || slotId === "A1_X" || slotId === "A1_Y";
    const opts = isAxis ? AXIS_OPTIONS : BUTTON_ACTIONS;
    const curVal = getSlotValue(side, slotId);

    const sel = document.createElement("select");
    styleSelect(sel, curVal);
    sel.style.left = x + "%"; sel.style.top = y + "%";
    sel.style.width = w + "%"; sel.style.height = h + "%";
    sel.dataset.side = side; sel.dataset.slot = slotId;

    if (isAxis && !meta) {
      sel.addEventListener("mousedown", () => {
        if (!getSlotMeta(side, slotId)) {
          const guessAxis = slotId.replace("AX_", "ABS_").replace("Ax_", "ABS_");
          if (!cfg.pdf_slots[side]) cfg.pdf_slots[side] = {};
          cfg.pdf_slots[side][slotId] = { type: "axis", axis: guessAxis };
        }
      });
    }

    for (const [ov, ot] of opts) {
      const o = document.createElement("option");
      o.value = ov; o.textContent = ot;
      if (ov === curVal) o.selected = true;
      sel.appendChild(o);
    }
    sel.addEventListener("change", () => {
      setSlotValue(side, slotId, sel.value);
      styleSelect(sel, sel.value);
    });
    container.appendChild(sel);

    if (bx !== null) {
      const badge = document.createElement("div");
      const isArmed = armedSlot && armedSlot.side === side && armedSlot.slotId === slotId;
      badge.className = "btn-badge" + (isArmed ? " armed" : "");
      badge.style.left = bx + "%"; badge.style.top = y + "%";
      badge.style.width = bw + "%"; badge.style.height = h + "%";
      badge.dataset.side = side; badge.dataset.slot = slotId;
      if (meta && meta.type === "btn") badge.textContent = "B" + meta.btn;
      else if (meta && meta.type === "pending") badge.textContent = "…";
      else if (meta && meta.type === "hat_dir") badge.textContent = "HAT";
      else badge.textContent = "—";
      badge.addEventListener("click", () => {
        document.querySelectorAll(".btn-badge.armed").forEach(b => b.classList.remove("armed"));
        armedSlot = { side, slotId };
        badge.classList.add("armed");
        showToast(`Armed ${slotId} — press physical button on ${side}`);
      });
      container.appendChild(badge);
    }
  }
}

function renderChecklist() {
  const allVals = new Set([
    ...Object.values((cfg.stick && cfg.stick.buttons) || {}),
    ...Object.values((cfg.throttle && cfg.throttle.buttons) || {}),
    ...Object.values((cfg.stick && cfg.stick.axes) || {}),
    ...Object.values((cfg.throttle && cfg.throttle.axes) || {}),
    (cfg.stick && cfg.stick.hat) || "",
    (cfg.throttle && cfg.throttle.hat) || "",
  ]);
  const el = document.getElementById("checklist");
  el.innerHTML = "";
  for (const [label, keys] of CORE_CHECKLIST) {
    const ok = keys.some(k => allVals.has(k));
    const span = document.createElement("span");
    span.className = "chk-item" + (ok ? " bound" : "");
    span.textContent = (ok ? "✓ " : "○ ") + label;
    el.appendChild(span);
  }
}

function drawCurve() {
  const s = cfg.settings || {};
  const dz = Number(s.deadzone ?? 0.04);
  const expo = Number(s.expo ?? 1.25);
  let pts = [];
  for (let i = 0; i <= 27; i++) {
    const x = i / 27;
    let y = 0;
    if (x >= dz) {
      const m = Math.min(1, (x - dz) / Math.max(1e-6, 1 - dz));
      y = Math.pow(m, expo);
    }
    const px = (x * 54).toFixed(1);
    const py = (36 - y * 36).toFixed(1);
    pts.push((i === 0 ? "M" : "L") + px + "," + py);
  }
  document.getElementById("curve-path").setAttribute("d", pts.join(" "));
}

function renderSettings() {
  const s = cfg.settings || {};
  document.getElementById("opt-mode").value = s.output_mode || "xbox";
  document.getElementById("opt-grab").checked = !!s.grab;
  document.getElementById("opt-cutoff").checked = !!s.throttle_idle_cutoff;
  document.getElementById("opt-smarthg").checked = !!s.smart_high_g;
  document.getElementById("opt-invy").checked = !!s.invert_y;
  document.getElementById("opt-invry").checked = !!s.invert_ry;
  document.getElementById("opt-invthr").checked = !!s.invert_throttle;
  const dz = s.deadzone ?? 0.04;
  document.getElementById("opt-dz").value = dz;
  document.getElementById("lbl-dz").textContent = Math.round(dz * 100) + "%";
  const ex = s.expo ?? 1.25;
  document.getElementById("opt-expo").value = ex;
  document.getElementById("lbl-expo").textContent = Number(ex).toFixed(2);
  const tw = s.twist_threshold ?? 0.30;
  document.getElementById("opt-twist").value = tw;
  document.getElementById("lbl-twist").textContent = Math.round(tw * 100) + "%";
  const tc = s.throttle_center ?? 0.50;
  document.getElementById("opt-tcenter").value = tc;
  document.getElementById("lbl-tcenter").textContent = Math.round(tc * 100) + "%";
  const tdb = s.throttle_deadband ?? 0.05;
  document.getElementById("opt-tdb").value = tdb;
  document.getElementById("lbl-tdb").textContent = Math.round(tdb * 100) + "%";
  drawCurve();
}

function renderAll() {
  renderSettings();
  renderChecklist();
  renderSheet("stick", GLADIATOR_BOXES, document.getElementById("sheet-stick"));
  renderSheet("throttle", STECS_BOXES, document.getElementById("sheet-throttle"));
}

function showToast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg; t.style.display = "block";
  setTimeout(() => t.style.display = "none", 2200);
}

function updatePauseBtn(paused) {
  const b = document.getElementById("btn-pause");
  if (paused) {
    b.textContent = "Resume Virtual Pad";
    b.style.background = "#991b1b"; b.style.borderColor = "#ef4444";
  } else {
    b.textContent = "Pause Virtual Pad";
    b.style.background = ""; b.style.borderColor = "";
  }
}

function updateBridgeUI(running, paused, grabbed, mode) {
  const p = document.getElementById("bridge-pill");
  const btn = document.getElementById("btn-bridge");
  const m = mode === "thrustmaster" ? "TM HOTAS" : "Xbox+KB";
  if (!running) {
    p.textContent = "Bridge: Stopped"; p.className = "pill bad"; btn.textContent = "Start Bridge";
  } else if (paused) {
    p.textContent = "Bridge: Paused"; p.className = "pill warn"; btn.textContent = "Stop Bridge";
  } else {
    p.textContent = `Bridge: ${m}${grabbed ? " (Grabbed)" : ""}`;
    p.className = "pill ok"; btn.textContent = "Stop Bridge";
  }
}

async function refreshProfiles() {
  const res = await fetch("/api/profiles");
  const names = await res.json();
  const sel = document.getElementById("profile-select");
  sel.innerHTML = '<option value="">Load Profile…</option>';
  for (const n of names) {
    const o = document.createElement("option");
    o.value = n; o.textContent = n; sel.appendChild(o);
  }
}

async function load() {
  const res = await fetch("/api/config");
  cfg = await res.json();
  renderAll();
  refreshProfiles();
}

document.getElementById("opt-mode").addEventListener("change", e => { cfg.settings.output_mode = e.target.value; });
document.getElementById("opt-grab").addEventListener("change", e => { cfg.settings.grab = e.target.checked; });
document.getElementById("opt-cutoff").addEventListener("change", e => { cfg.settings.throttle_idle_cutoff = e.target.checked; });
document.getElementById("opt-smarthg").addEventListener("change", e => { cfg.settings.smart_high_g = e.target.checked; });
document.getElementById("opt-invy").addEventListener("change", e => { cfg.settings.invert_y = e.target.checked; });
document.getElementById("opt-invry").addEventListener("change", e => { cfg.settings.invert_ry = e.target.checked; });
document.getElementById("opt-invthr").addEventListener("change", e => { cfg.settings.invert_throttle = e.target.checked; });
document.getElementById("opt-dz").addEventListener("input", e => {
  cfg.settings.deadzone = parseFloat(e.target.value);
  document.getElementById("lbl-dz").textContent = Math.round(cfg.settings.deadzone * 100) + "%";
  drawCurve();
});
document.getElementById("opt-expo").addEventListener("input", e => {
  cfg.settings.expo = parseFloat(e.target.value);
  document.getElementById("lbl-expo").textContent = cfg.settings.expo.toFixed(2);
  drawCurve();
});
document.getElementById("opt-twist").addEventListener("input", e => {
  cfg.settings.twist_threshold = parseFloat(e.target.value);
  document.getElementById("lbl-twist").textContent = Math.round(cfg.settings.twist_threshold * 100) + "%";
});
document.getElementById("opt-tcenter").addEventListener("input", e => {
  cfg.settings.throttle_center = parseFloat(e.target.value);
  document.getElementById("lbl-tcenter").textContent = Math.round(cfg.settings.throttle_center * 100) + "%";
});
document.getElementById("opt-tdb").addEventListener("input", e => {
  cfg.settings.throttle_deadband = parseFloat(e.target.value);
  document.getElementById("lbl-tdb").textContent = Math.round(cfg.settings.throttle_deadband * 100) + "%";
});

function setViewMode(mode) {
  const wrap = document.getElementById("sheet-wrap");
  const st = document.getElementById("sheet-stick");
  const th = document.getElementById("sheet-throttle");
  const hwWrap = document.getElementById("hw-bench-wrap");
  const axisMon = document.getElementById("axis-monitor");
  document.getElementById("tab-stick").classList.toggle("active", mode === "stick");
  document.getElementById("tab-throttle").classList.toggle("active", mode === "throttle");
  document.getElementById("tab-both").classList.toggle("active", mode === "both");
  document.getElementById("tab-hw").classList.toggle("active", mode === "hw");
  const isHw = mode === "hw";
  document.querySelectorAll(".hotas-only").forEach(el => {
    el.style.display = isHw ? "none" : "";
  });
  wrap.style.display = isHw ? "none" : "";
  hwWrap.style.display = isHw ? "block" : "none";
  if (isHw) {
    axisMon.style.display = "none";
    const frame = document.getElementById("hw-bench-frame");
    if (!frame.getAttribute("src")) {
      frame.setAttribute("src", frame.dataset.src);
    }
    return;
  }
  wrap.classList.toggle("both", mode === "both");
  st.style.display = (mode === "stick" || mode === "both") ? "block" : "none";
  th.style.display = (mode === "throttle" || mode === "both") ? "block" : "none";
}
document.getElementById("tab-stick").addEventListener("click", () => setViewMode("stick"));
document.getElementById("tab-throttle").addEventListener("click", () => setViewMode("throttle"));
document.getElementById("tab-both").addEventListener("click", () => setViewMode("both"));
document.getElementById("tab-hw").addEventListener("click", () => setViewMode("hw"));
document.getElementById("btn-layer").addEventListener("click", () => {
  editLayer = editLayer === "normal" ? "shift" : "normal";
  const b = document.getElementById("btn-layer");
  b.textContent = editLayer === "shift" ? "Layer: SHIFT" : "Layer: Normal";
  b.classList.toggle("active", editLayer === "shift");
  renderAll();
});
document.getElementById("btn-axes-mon").addEventListener("click", () => {
  const m = document.getElementById("axis-monitor");
  const show = m.style.display === "none";
  m.style.display = show ? "flex" : "none";
  document.getElementById("btn-axes-mon").classList.toggle("active", show);
});

document.getElementById("btn-save").addEventListener("click", async () => {
  await fetch("/api/config", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(cfg) });
  showToast("Saved & Applied!");
});
document.getElementById("btn-bridge").addEventListener("click", async () => {
  const res = await fetch("/api/bridge/toggle", { method: "POST" });
  const d = await res.json();
  updateBridgeUI(d.running, false, false, cfg.settings.output_mode);
  showToast(d.running ? "Bridge Started" : "Bridge Stopped");
});
document.getElementById("btn-pause").addEventListener("click", async () => {
  const res = await fetch("/api/pause", { method: "POST" });
  const d = await res.json();
  updatePauseBtn(d.paused);
  showToast(d.paused ? "Virtual Pad Paused" : "Virtual Pad Resumed");
});
document.getElementById("btn-save-profile").addEventListener("click", async () => {
  const name = prompt("Profile name (letters, numbers, - or _):", "ac8-custom");
  if (!name) return;
  const res = await fetch("/api/profiles", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ name, config: cfg }) });
  if (res.ok) { await refreshProfiles(); showToast("Profile saved!"); }
});
document.getElementById("btn-del-profile").addEventListener("click", async () => {
  const name = prompt("Enter profile name to delete:");
  if (!name) return;
  await fetch("/api/profiles/delete", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ name }) });
  await refreshProfiles(); showToast(`Deleted "${name}"`);
});
document.getElementById("profile-select").addEventListener("change", async e => {
  const name = e.target.value;
  if (!name) return;
  const res = await fetch("/api/profiles/load", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ name }) });
  if (res.ok) { cfg = await res.json(); renderAll(); showToast(`Loaded "${name}"`); }
  e.target.value = "";
});
document.getElementById("btn-export").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify(cfg, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = "ac8-vkb-bindings.json"; a.click();
  URL.revokeObjectURL(a.href);
});
document.getElementById("btn-import").addEventListener("click", () => document.getElementById("import-file").click());
document.getElementById("import-file").addEventListener("change", async e => {
  const file = e.target.files[0];
  if (!file) return;
  try {
    const parsed = JSON.parse(await file.text());
    if (!parsed.stick || !parsed.throttle) throw new Error("Missing stick/throttle keys");
    cfg = parsed;
    await fetch("/api/config", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(cfg) });
    renderAll(); showToast("Imported & Applied!");
  } catch (err) { alert("Invalid config file: " + err.message); }
  e.target.value = "";
});
document.getElementById("btn-print").addEventListener("click", () => window.print());
document.getElementById("btn-steam").addEventListener("click", async () => {
  let cmd = '"/home/lrose/Dev/VKB FlightDeck/vkb-ac8-launch.sh" %command%';
  try {
    const res = await fetch("/api/meta");
    if (res.ok) {
      const meta = await res.json();
      if (meta.launch_cmd) cmd = meta.launch_cmd;
    }
  } catch {}
  try { await navigator.clipboard.writeText(cmd); showToast("Copied Steam Launch Option!"); }
  catch { prompt("Copy Steam Launch Option:", cmd); }
});
document.getElementById("btn-clear").addEventListener("click", () => {
  if (!confirm("Clear all button and axis assignments? (Your current layout won't overwrite until Save & Apply)")) return;
  cfg.stick.buttons = {}; cfg.stick.axes = {}; cfg.stick.hat = "NONE";
  cfg.throttle.buttons = {}; cfg.throttle.axes = {}; cfg.throttle.hat = "NONE";
  renderAll();
});
document.getElementById("btn-reset").addEventListener("click", async () => {
  if (!confirm("Reset all bindings to defaults? (Current config backed up as 'last-before-reset')")) return;
  const res = await fetch("/api/reset", { method: "POST" });
  cfg = await res.json(); renderAll(); refreshProfiles();
  showToast("Reset to defaults (backup saved)");
});

setInterval(async () => {
  try {
    const res = await fetch("/api/last-input");
    const data = await res.json();
    updateBridgeUI(data.bridge_running, data.paused, data.grabbed, data.output_mode);
    updatePauseBtn(data.paused);

    if (data.xbox) {
      const x = data.xbox;
      const pct = v => Math.round((v / 32767) * 100);
      const tpct = v => Math.round((v / 255) * 100);
      const btns = (x.buttons && x.buttons.length) ? x.buttons.join("+") : "none";
      document.getElementById("xbox-readout").innerHTML =
        `Out: <strong>LX:${pct(x.lx)}% LY:${pct(x.ly)}%</strong> | <strong>LT:${tpct(x.lt)}% RT:${tpct(x.rt)}%</strong> | Btns: <strong>${btns}</strong>`;
    }

    document.querySelectorAll(".pdf-select.held, .btn-badge.held").forEach(e => e.classList.remove("held"));
    const activeLabels = [];
    for (const side of ["stick", "throttle"]) {
      const heldBtns = (data.held && data.held[side]) || [];
      const heldHats = (data.hat && data.hat[side]) || [];
      const activeAxes = (data.axes_active && data.axes_active[side]) || {};
      for (const b of heldBtns) activeLabels.push(`${side.toUpperCase()} Btn ${b}`);
      for (const h of heldHats) activeLabels.push(`${side.toUpperCase()} HAT ${h}`);
      for (const [ax, pct] of Object.entries(activeAxes)) activeLabels.push(`${side.toUpperCase()} ${ax} (${pct}%)`);
      const slots = (cfg.pdf_slots && cfg.pdf_slots[side]) || {};
      for (const [sid, meta] of Object.entries(slots)) {
        const isBtnHeld = meta && meta.type === "btn" && heldBtns.includes(String(meta.btn));
        const isHatHeld = meta && meta.type === "hat_dir" && heldHats.includes(meta.dir);
        const isAxisHeld = meta && meta.type === "axis" && Object.prototype.hasOwnProperty.call(activeAxes, meta.axis);
        if (isBtnHeld || isHatHeld || isAxisHeld) {
          const selEl = document.querySelector(`.pdf-select[data-side="${side}"][data-slot="${sid}"]`);
          const badEl = document.querySelector(`.btn-badge[data-side="${side}"][data-slot="${sid}"]`);
          if (selEl) selEl.classList.add("held");
          if (badEl) badEl.classList.add("held");
        }
      }
    }
    const pill = document.getElementById("live-pill");
    if (activeLabels.length > 0) {
      pill.textContent = "PRESSED: " + activeLabels.join(" + ");
      pill.classList.add("active");
    } else {
      pill.classList.remove("active");
      if (data.device && data.button) pill.textContent = `Last: ${data.device.toUpperCase()} — Btn ${data.button}`;
    }

    if (data.axes_raw && document.getElementById("axis-monitor").style.display !== "none") {
      const grid = document.getElementById("axis-monitor-grid");
      let html = "";
      for (const side of ["stick", "throttle"]) {
        for (const [ax, info] of Object.entries(data.axes_raw[side] || {})) {
          const pct = Math.round(((info.val - info.min) / Math.max(1, info.max - info.min)) * 100);
          html += `<div style="background:var(--panel);border:1px solid var(--border);border-radius:6px;padding:4px 8px;"><strong>${side.toUpperCase()} ${ax}</strong>: ${info.val} <span style="color:var(--muted)">(${info.min}..${info.max}, ${pct}%)</span></div>`;
        }
      }
      grid.innerHTML = html || "<span style='color:var(--muted)'>No axes detected yet</span>";
    }

    if (data.ts && data.ts !== lastTs) {
      lastTs = data.ts;
      if (armedSlot && armedSlot.side === data.device) {
        if (!cfg.pdf_slots) cfg.pdf_slots = { stick: {}, throttle: {} };
        const prev = cfg.pdf_slots[armedSlot.side][armedSlot.slotId];
        const pendingAction = prev && prev.type === "pending" ? prev.pending_action : null;
        cfg.pdf_slots[armedSlot.side][armedSlot.slotId] = { type: "btn", btn: String(data.button) };
        if (pendingAction && pendingAction !== "NONE") getBtnMap(armedSlot.side)[String(data.button)] = pendingAction;
        const justArmed = armedSlot; armedSlot = null;
        showToast(`Linked Btn ${data.button} to ${justArmed.slotId}`);
        renderAll();
      } else if (!armedSlot && !document.getElementById("tab-both").classList.contains("active") && !document.getElementById("tab-hw").classList.contains("active")) {
        if (data.device === "stick") setViewMode("stick");
        else if (data.device === "throttle") setViewMode("throttle");
      }
    }
  } catch {}
}, 100);

load();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _json(self, code, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path, ctype):
        with open(path, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/":
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/hardware":
            hw_serve_ui_html(self)
        elif path == "/img/gladiator.png":
            self._file(GLADIATOR_IMG, "image/png")
        elif path == "/img/stecs.png":
            self._file(STECS_IMG, "image/png")
        elif path == "/api/meta":
            self._json(200, {"launch_cmd": f'"{LAUNCH_SCRIPT}" %command%'})
        elif path == "/api/config":
            self._json(200, load_config())
        elif path == "/api/profiles":
            self._json(200, list_profiles())
        elif path == "/api/last-input":
            now = time.monotonic()
            running = is_bridge_running()
            with last_input_lock:
                axes_out = {"stick": {}, "throttle": {}}
                for s in ("stick", "throttle"):
                    expired = [k for k, v in last_input["axes_active"][s].items() if v["exp"] < now]
                    for k in expired:
                        del last_input["axes_active"][s][k]
                    axes_out[s] = {k: v["pct"] for k, v in last_input["axes_active"][s].items()}
                payload = dict(last_input)
                payload["bridge_running"] = running
                payload["paused"] = os.path.exists(PAUSE_PATH)
                payload["axes_active"] = axes_out
                self._json(200, payload)
        elif hw_handle_get(self, self.server.hw_state, prefix="/api/hw"):
            return
        else:
            self.send_error(404)

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/config":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            save_config(data)
            self._json(200, {"ok": True})
        elif path == "/api/bridge/toggle":
            running = toggle_bridge()
            self._json(200, {"running": running})
        elif path == "/api/profiles":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            try:
                name = save_profile(data["name"], data["config"])
                self._json(200, {"ok": True, "name": name})
            except Exception as e:
                self._json(400, {"error": str(e)})
        elif path == "/api/profiles/load":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            cfg = load_profile(data["name"])
            save_config(cfg)
            self._json(200, cfg)
        elif path == "/api/profiles/delete":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            delete_profile(data["name"])
            self._json(200, {"ok": True})
        elif path == "/api/pause":
            os.makedirs(CONFIG_DIR, exist_ok=True)
            if os.path.exists(PAUSE_PATH):
                os.remove(PAUSE_PATH)
                self._json(200, {"paused": False})
            else:
                with open(PAUSE_PATH, "w", encoding="utf-8") as f:
                    f.write("1")
                self._json(200, {"paused": True})
        elif path == "/api/reset":
            try:
                save_profile("last-before-reset", load_config())
            except Exception:
                pass
            save_config(DEFAULT_CONFIG)
            self._json(200, DEFAULT_CONFIG)
        elif hw_handle_post(self, self.server.hw_state, prefix="/api/hw"):
            return
        else:
            self.send_error(404)


def create_server(host="127.0.0.1", port=0, hw_state=None):
    if hw_state is None:
        hw_state = HwWebState(
            HwConfig(),
            mode="mock",
            captures_dir=os.path.join(BIN_DIR, "captures"),
            backups_dir=os.path.join(BIN_DIR, "backups"),
        )
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    server.hw_state = hw_state
    return server


def open_app_window(url):
    """Open in a standalone desktop app window if Chrome/Edge flatpak is installed."""
    for app_id in ("com.google.Chrome", "com.microsoft.Edge"):
        try:
            subprocess.Popen(
                ["flatpak", "run", app_id, f"--app={url}"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return
        except Exception:
            pass
    webbrowser.open(url)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="VKB FlightDeck unified configurator & hardware protocol bench."
    )
    ap.add_argument("--host", default="127.0.0.1", help="bind address (default 127.0.0.1)")
    ap.add_argument("--port", type=int, default=0, help="TCP port (default 0 = ephemeral)")
    ap.add_argument("--no-open", action="store_true", help="do not launch browser/app window")
    ap.add_argument("--hw-mode", choices=("mock", "hardware", "replay"), default="mock",
                    help="initial mode for the Hardware Bench tab (default mock)")
    args = ap.parse_args(argv)

    threading.Thread(target=telemetry_listener, daemon=True).start()
    threading.Thread(target=input_listener, daemon=True).start()

    hw_state = HwWebState(
        HwConfig(),
        mode=args.hw_mode,
        captures_dir=os.path.join(BIN_DIR, "captures"),
        backups_dir=os.path.join(BIN_DIR, "backups"),
    )
    server = create_server(args.host, args.port, hw_state=hw_state)
    port = server.server_address[1]
    url = f"http://{args.host}:{port}/"
    print(f"VKB FlightDeck running at {url} (hw_mode={args.hw_mode})")
    print("Press Ctrl+C to stop.")
    if not args.no_open:
        open_app_window(url)

    def handle_sig(signum, frame):
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_sig)
    signal.signal(signal.SIGTERM, handle_sig)
    server.serve_forever()


if __name__ == "__main__":
    main()
