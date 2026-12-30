#!/usr/bin/env python3
"""
VKB Gladiator EVO R & STECS Mini Visual Configurator for Ace Combat 8.
Uses the official VKB PDF diagrams as interactive backgrounds with dropdowns,
hybrid Xbox 360 + Keyboard + Thrustmaster UHID output modes, live SVG response
curve preview, missing-command checklist, profile management, and live telemetry.
"""

import argparse
import hashlib
import json
import os
import selectors
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import evdev
from evdev import ecodes

VKB_VENDOR = 0x231D
VIRTUAL_HOTAS_PID = 0xF001


def _is_virtual_flightdeck_device(vendor: int, product: int, name: str = "") -> bool:
    return int(product or 0) == VIRTUAL_HOTAS_PID or "flightdeck" in (name or "").lower()
STICK_PIDS = {0x0200, 0x0201, 0x0126, 0x0127, 0x0116, 0x0117, 0x0112, 0x0113, 0x0114, 0x0115}
LEFT_STICK_PIDS = {0x0201}
THROTTLE_PIDS = {0x012B, 0x012C, 0x012D, 0x012E, 0x012F, 0x0130, 0x0131, 0x0132, 0x0133}
PEDAL_PIDS = {0x011E, 0x011F}
SLOTS = ("stick", "throttle", "aux")
BTN_BASE = ecodes.BTN_JOYSTICK

BIN_DIR = os.path.dirname(os.path.abspath(__file__))
if BIN_DIR not in sys.path:
    sys.path.insert(0, BIN_DIR)


def _compute_build_id():
    h = hashlib.sha256()
    paths = [
        __file__,
        os.path.join(BIN_DIR, "ui", "configurator.html"),
        os.path.join(BIN_DIR, "ui", "configurator.css"),
        os.path.join(BIN_DIR, "port", "web_ui.html"),
        os.path.join(BIN_DIR, "port", "hud.html"),
    ]
    js_dir = os.path.join(BIN_DIR, "ui", "js")
    if os.path.isdir(js_dir):
        for name in sorted(os.listdir(js_dir)):
            if name.endswith(".js"):
                paths.append(os.path.join(js_dir, name))
    for p in paths:
        try:
            with open(p, "rb") as fh:
                h.update(fh.read())
        except OSError:
            pass
    return h.hexdigest()[:16]


APP_BUILD_ID = _compute_build_id()
APP_VERSION = "0.3.23"


def _resolve_icon_path(filename):
    for cand in (os.path.join(BIN_DIR, filename), os.path.join(BIN_DIR, "assets", filename)):
        if os.path.isfile(cand):
            return cand
    return None


def _data_dir():
    if os.environ.get("APPIMAGE") or not os.access(BIN_DIR, os.W_OK):
        return os.path.join(
            os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share")),
            "vkb-flightdeck",
        )
    return BIN_DIR

from port.auditor import audit_bindings
from port.config import Config as HwConfig
from port.diagnostics_bundle import build_diagnostic_bundle_zip
from port.led import DEFAULT_REACTIVE_RULES, LED_MODES, normalize_reactive_rules
from port.migration import export_migration_zip, import_migration_zip
from port.profile_library import (
    LIBRARY_CATEGORIES,
    build_library_config,
    get_library_profile,
    list_library_profiles,
)
from port.share import (
    decode_share_code,
    diff_configs,
    encode_share_code,
    render_kneeboard_diagram_svg,
    render_kneeboard_svg,
    render_markdown_summary,
)
from port.sim_export import export_sim_profile
from port.sim_import import apply_imported_patch, auto_import_external_profile
from port.sim_telemetry import generate_dcs_export_lua, generate_msfs_bridge_script
from port.simulator import simulate_inputs
from port.snapshots import create_snapshot, delete_snapshot, list_snapshots, load_snapshot
from port.steam_discovery import discover_installed_sims, save_sim_export_to_dir
from port.web import (WebState as HwWebState, handle_api_get as hw_handle_get,
                      handle_api_post as hw_handle_post,
                      serve_ui_html as hw_serve_ui_html)
FALLBACK_BIN = os.path.expanduser("~/.local/bin")
BRIDGE_SCRIPT = os.path.join(BIN_DIR, "vkb-ac8-hotas.py")
LAUNCH_SCRIPT = os.path.join(BIN_DIR, "vkb-ac8-launch.sh")


def _find_img(name):
    p = os.path.join(BIN_DIR, name)
    return p if os.path.exists(p) else os.path.join(FALLBACK_BIN, name)


DIAGRAM_KEYS = (
    "gladiator", "stecs",
    "gladiator-lh", "gunfighter-mcg", "ota-lh",
    "stecs-stem", "stecs-atem", "stecs-stg-lh",
    "gnx-thq", "gnx-thq-ww2", "gnx-sem", "gnx-fsm-ga",
    "gladiator-f14", "gunfighter-f14",
    "gladiator-kg12", "gunfighter-kg12",
)
DIAGRAM_IMAGES = {}
for _k in DIAGRAM_KEYS:
    _light = _find_img(f"vkb-{_k}.png")
    _dark = _find_img(f"vkb-{_k}-dark.png")
    DIAGRAM_IMAGES[f"{_k}.png"] = _light
    DIAGRAM_IMAGES[f"{_k}-dark.png"] = _dark if os.path.exists(_dark) else _light

DIAGRAM_BOXES_PATH = os.path.join(BIN_DIR, "vkb-diagram-boxes.json")


def load_diagram_boxes():
    if not os.path.exists(DIAGRAM_BOXES_PATH):
        return {}
    with open(DIAGRAM_BOXES_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

CONFIG_DIR = os.path.expanduser("~/.config/vkb-ac8-hotas")
CONFIG_PATH = os.path.join(CONFIG_DIR, "bindings.json")
PROFILES_DIR = os.path.join(CONFIG_DIR, "profiles")
PAUSE_PATH = os.path.join(CONFIG_DIR, "paused")
TELEMETRY_ADDR = ("127.0.0.1", 47891)

DEFAULT_SETTINGS = {
    "game": "ac8",
    "output_mode": "xbox",
    "stick_model": "gladiator_scg_rh",
    "throttle_model": "stecs_mini",
    "aux_model": "none",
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
    "invert_rudder": False,
    "auto_switch": False,
    "tempo_ms": 300,
    "roller_steps": 24,
    "roller_up_action": "WHEEL_UP",
    "roller_down_action": "WHEEL_DOWN",
    "osd_notifications": True,
    "audio_cues": False,
    "audio_theme": "fighter",
    "custom_audio_cues": {},
    "throttle_split_mode": "combined",
    "split_right_role": "AUX_SLIDER",
    "a1_ministick_mode": "analog",
    "a1_cycle_mouse": True,
    "mouse_speed": 14,
    "reactive_leds": False,
    "reactive_led_id": 10,
    "reactive_led_ids": "0, 10",
    "per_device_leds": False,
    "stick_led_ids": "10",
    "throttle_led_ids": "0, 2",
    "stecs_dial_led_sync": True,
    "stecs_dial_led_id": 2,
    "led_stealth_off": False,
    "trim_step": 0.025,
    "opentrack_enabled": False,
    "opentrack_port": 4242,
    "opentrack_yaw_scale": 45.0,
    "opentrack_pitch_scale": 35.0,
    "opentrack_target": "camera",
    "sim_telemetry_enabled": False,
    "sim_telemetry_port": 47895,
    "elite_status_path": "",
    "sc_log_path": "",
    "axis_smoothing": 0.0,
    "onboarding_done": False,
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
    "aux": {
        "TR_Z": {"type": "axis", "axis": "ABS_Z"},
        "TR_X": {"type": "axis", "axis": "ABS_X"},
        "TR_RZ": {"type": "axis", "axis": "ABS_RZ"},
    },
}

DEFAULT_DETENT_PRESETS = {
    "none": {"label": "None (Linear / Default)", "zones": []},
    "idle_ab": {
        "label": "Idle Cutoff + Afterburner (MIL 80%)",
        "zones": [
            {"name": "Idle Cutoff", "pos": 0.06, "width": 0.04, "mode": "below", "snap": 0.0, "action": "NONE", "trigger": "hold"},
            {"name": "Afterburner", "pos": 0.80, "width": 0.04, "mode": "above", "snap": 0.80, "action": "RT", "trigger": "hold"},
        ],
    },
    "ab_only": {
        "label": "Afterburner Detent Only (80%)",
        "zones": [
            {"name": "Afterburner", "pos": 0.80, "width": 0.04, "mode": "above", "snap": 0.80, "action": "RT", "trigger": "hold"},
        ],
    },
    "center_space": {
        "label": "Center Reverse Detent (50% Space)",
        "zones": [
            {"name": "Center Stop", "pos": 0.50, "width": 0.06, "mode": "in", "snap": 0.50, "action": "NONE", "trigger": "hold"},
        ],
    },
    "ac_cruise_ab": {
        "label": "Ace Combat (Idle + Cruise 50% + AB 82%)",
        "zones": [
            {"name": "Idle Cutoff", "pos": 0.05, "width": 0.03, "mode": "below", "snap": 0.0, "action": "NONE", "trigger": "hold"},
            {"name": "Cruise Center", "pos": 0.50, "width": 0.05, "mode": "in", "snap": 0.50, "action": "NONE", "trigger": "hold"},
            {"name": "Afterburner", "pos": 0.82, "width": 0.04, "mode": "above", "snap": 0.82, "action": "RT", "trigger": "hold"},
        ],
    },
}

DEFAULT_THROTTLE_DETENTS = {
    "enabled": False,
    "active_preset": "none",
    "zones": [],
    "presets": {},
}

DEFAULT_MODE_DIAL = {
    "enabled": False,
    "side": "throttle",
    "positions": [
        {"slot": i, "btn": str(2 + i), "label": f"Pos {i}", "target_type": "none", "target": ""}
        for i in range(1, 6)
    ],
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
    "aux": {
        "buttons": {},
        "shift_buttons": {},
        "axes": {
            "ABS_X": "RUDDER_YAW",
            "ABS_Z": "RUDDER_YAW",
            "ABS_RZ": "RUDDER_YAW",
        },
        "hat": "DPAD",
    },
    "pdf_slots": DEFAULT_SLOTS,
    "axis_cal": {},
    "game_watchers": {
        "AceCombat7": "",
        "AceCombat8": "",
        "AceCombatZero": "",
        "ProjectWingman": "",
        "starwarssquadrons": "",
        "DCS.exe": "",
        "EliteDangerous64": "",
        "FlightSimulator2024": "",
        "aces": "",
        "Il-2": "",
        "StarCitizen": "",
    },
    "macros": {},
    "tempo": {s: {} for s in SLOTS},
    "axis_curves": {},
    "throttle_detents": json.loads(json.dumps(DEFAULT_THROTTLE_DETENTS)),
    "mode_dial": json.loads(json.dumps(DEFAULT_MODE_DIAL)),
    "reactive_led_palette": {},
    "axis_bands": [],
    "button_ramps": [
        {"id": 1, "name": "Aux Slider Ramp", "target_axis": "AUX_SLIDER", "rate": 0.45, "default_val": 0.5},
        {"id": 2, "name": "Camera / Zoom Ramp", "target_axis": "RY", "rate": 0.45, "default_val": 0.5},
    ],
}

DEFAULT_WATCHERS = dict(DEFAULT_CONFIG["game_watchers"])

last_input_lock = threading.Lock()
last_input = {
    "bridge_running": False,
    "output_mode": "xbox",
    "paused": False,
    "grabbed": False,
    "devices": {s: "" for s in SLOTS},
    "detected_models": {s: None for s in SLOTS},
    "active_auto_profile": None,
    "active_mode_dial": "",
    "active_detents": [],
    "a1_hat_mode": False,
    "a1_mode": "analog",
    "throttle_norm": 0.0,
    "trim": {"pitch": 0.0, "roll": 0.0, "yaw": 0.0},
    "sim_telemetry": {"sim": "", "connected": False},
    "profiler": {"hz": 0.0, "axes": {}},
    "device": None,
    "button": None,
    "ts": 0,
    "held": {s: [] for s in SLOTS},
    "hat": {s: [] for s in SLOTS},
    "axes_active": {s: {} for s in SLOTS},
    "axes_raw": {s: {} for s in SLOTS},
    "xbox": {"lx": 0, "ly": 0, "rx": 0, "ry": 0, "lt": 0, "rt": 0, "buttons": [], "dpad": [0, 0]},
}
telemetry_last_seen = 0.0
sim_override_until = 0.0
axis_baseline = {s: {} for s in SLOTS}
axis_ranges = {s: {} for s in SLOTS}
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
    for slot in SLOTS:
        if slot not in cfg or not isinstance(cfg[slot], dict):
            cfg[slot] = json.loads(json.dumps(DEFAULT_CONFIG[slot]))
        else:
            cfg[slot].setdefault("buttons", {})
            cfg[slot].setdefault("axes", {})
            cfg[slot].setdefault("hat", "DPAD")
    if "pdf_slots" not in cfg or not isinstance(cfg["pdf_slots"], dict):
        cfg["pdf_slots"] = json.loads(json.dumps(DEFAULT_SLOTS))
    else:
        for slot in SLOTS:
            cfg["pdf_slots"].setdefault(slot, json.loads(json.dumps(DEFAULT_SLOTS[slot])))
    if "axis_cal" not in cfg or not isinstance(cfg["axis_cal"], dict):
        cfg["axis_cal"] = {}
    if "game_watchers" not in cfg or not isinstance(cfg["game_watchers"], dict):
        cfg["game_watchers"] = dict(DEFAULT_WATCHERS)
    else:
        for k, v in DEFAULT_WATCHERS.items():
            cfg["game_watchers"].setdefault(k, v)
    if "macros" not in cfg or not isinstance(cfg["macros"], dict):
        cfg["macros"] = {}
    if "custom_labels" not in cfg or not isinstance(cfg["custom_labels"], dict):
        cfg["custom_labels"] = {}
    if "tempo" not in cfg or not isinstance(cfg["tempo"], dict):
        cfg["tempo"] = {s: {} for s in SLOTS}
    else:
        for slot in SLOTS:
            cfg["tempo"].setdefault(slot, {})
    if "axis_curves" not in cfg or not isinstance(cfg["axis_curves"], dict):
        cfg["axis_curves"] = {}
    if "throttle_detents" not in cfg or not isinstance(cfg["throttle_detents"], dict):
        cfg["throttle_detents"] = json.loads(json.dumps(DEFAULT_THROTTLE_DETENTS))
    else:
        td = cfg["throttle_detents"]
        td.setdefault("enabled", False)
        td.setdefault("active_preset", "none")
        if not isinstance(td.get("zones"), list):
            td["zones"] = []
        if not isinstance(td.get("presets"), dict):
            td["presets"] = {}
    if "mode_dial" not in cfg or not isinstance(cfg["mode_dial"], dict):
        cfg["mode_dial"] = json.loads(json.dumps(DEFAULT_MODE_DIAL))
    else:
        md = cfg["mode_dial"]
        md.setdefault("enabled", False)
        md.setdefault("side", "throttle")
        if not isinstance(md.get("positions"), list) or not md["positions"]:
            md["positions"] = json.loads(json.dumps(DEFAULT_MODE_DIAL["positions"]))
    if "reactive_led_palette" not in cfg or not isinstance(cfg["reactive_led_palette"], dict):
        cfg["reactive_led_palette"] = {}
    from port.led import parse_led_ids as _parse_led_ids
    _raw_ids = cfg["settings"].get("reactive_led_ids")
    _fallback_id = int(cfg["settings"].get("reactive_led_id", 10))
    _ids = _parse_led_ids(_raw_ids, default=(0, 10) if _raw_ids in (None, "") else (_fallback_id,))
    cfg["settings"]["reactive_led_ids"] = ", ".join(str(x) for x in _ids)
    cfg["settings"]["reactive_led_id"] = _ids[0]
    cfg["settings"]["per_device_leds"] = bool(cfg["settings"].get("per_device_leds", False))
    _s_ids = _parse_led_ids(cfg["settings"].get("stick_led_ids"), default=(10,))
    _t_ids = _parse_led_ids(cfg["settings"].get("throttle_led_ids"), default=(0, 2))
    cfg["settings"]["stick_led_ids"] = ", ".join(str(x) for x in _s_ids)
    cfg["settings"]["throttle_led_ids"] = ", ".join(str(x) for x in _t_ids)
    cfg["settings"]["stecs_dial_led_sync"] = bool(cfg["settings"].get("stecs_dial_led_sync", True))
    try:
        cfg["settings"]["stecs_dial_led_id"] = max(0, min(127, int(cfg["settings"].get("stecs_dial_led_id", 2))))
    except (TypeError, ValueError):
        cfg["settings"]["stecs_dial_led_id"] = 2
    cfg["settings"]["led_stealth_off"] = bool(cfg["settings"].get("led_stealth_off", False))
    if "axis_bands" not in cfg or not isinstance(cfg["axis_bands"], list):
        cfg["axis_bands"] = []
    if "button_ramps" not in cfg or not isinstance(cfg["button_ramps"], list) or not cfg["button_ramps"]:
        cfg["button_ramps"] = [
            {"id": 1, "name": "Aux Slider Ramp", "target_axis": "AUX_SLIDER", "rate": 0.45, "default_val": 0.5},
            {"id": 2, "name": "Camera / Zoom Ramp", "target_axis": "RY", "rate": 0.45, "default_val": 0.5},
        ]
    return cfg


def load_config():
    os.makedirs(CONFIG_DIR, exist_ok=True)
    if not os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        return json.loads(json.dumps(DEFAULT_CONFIG))
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return normalize_config(json.load(f))


def _snapshots_dir():
    return os.path.join(CONFIG_DIR, "snapshots")


def save_config(cfg, *, reason="save", snapshot=True):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    norm_cfg = normalize_config(cfg)
    if snapshot and os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
                prev_cfg = json.load(fh)
            if isinstance(prev_cfg, dict) and prev_cfg != norm_cfg:
                create_snapshot(_snapshots_dir(), prev_cfg, reason=reason)
        except Exception:
            pass
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(norm_cfg, f, indent=2)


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


def run_system_diagnostics(cfg):
    checks = []

    def add(check_id, label, status, detail):
        checks.append({"id": check_id, "label": label, "status": status, "detail": detail})

    # Virtual input devices
    for dev_path, name, req in (
        ("/dev/uinput", "Virtual Xbox / Keyboard / Mouse (/dev/uinput)", True),
        ("/dev/uhid", "Virtual T.Flight Hotas 4 (/dev/uhid)", False),
    ):
        if os.path.exists(dev_path):
            ok = os.access(dev_path, os.R_OK | os.W_OK)
            add(
                dev_path.strip("/").replace("/", "_"),
                name,
                "pass" if ok else "fail",
                "Readable and writable by current user." if ok else f"Permission denied on {dev_path} (check udev rules or input group).",
            )
        else:
            add(
                dev_path.strip("/").replace("/", "_"),
                name,
                "fail" if req else "warn",
                f"{dev_path} not present (kernel module may not be loaded).",
            )

    # udev rule presence
    rule_paths = [
        "/etc/udev/rules.d/70-vkb-flightdeck.rules",
        "/usr/lib/udev/rules.d/70-vkb-flightdeck.rules",
    ]
    found_rule = next((p for p in rule_paths if os.path.exists(p)), None)
    add(
        "udev_rule",
        "VKB udev permissions (70-vkb-flightdeck.rules)",
        "pass" if found_rule else "warn",
        f"Installed at {found_rule}." if found_rule else "Not installed. Run scripts/install-udev-rules.sh for non-root hidraw access.",
    )

    # VKB USB evdev scan
    vkb_devs = []
    try:
        for p in evdev.list_devices():
            try:
                d = evdev.InputDevice(p)
                if getattr(d.info, "vendor", 0) == 0x231D and not _is_virtual_flightdeck_device(
                    d.info.vendor, getattr(d.info, "product", 0), d.name
                ):
                    vkb_devs.append(f"{d.name} ({p})")
                d.close()
            except Exception:
                continue
    except Exception:
        pass
    add(
        "vkb_evdev",
        "VKB USB Controllers (VID 0x231D)",
        "pass" if vkb_devs else "warn",
        ", ".join(vkb_devs) if vkb_devs else "No VKB controllers currently detected via evdev.",
    )

    # Steam Input conflict check
    steam_running = False
    try:
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            try:
                with open(f"/proc/{pid}/comm", "r", encoding="utf-8", errors="ignore") as f:
                    comm = f.read().strip().lower()
                if comm in ("steam", "steamwebhelper"):
                    steam_running = True
                    break
            except Exception:
                continue
    except Exception:
        pass
    grab_on = bool((cfg.get("settings") or {}).get("grab", False))
    if steam_running and not grab_on:
        add(
            "steam_input",
            "Steam Input Double-Input Check",
            "warn",
            "Steam is running while Grab Mode is OFF. Proton may see both raw VKB and virtual devices.",
        )
    elif steam_running and grab_on:
        add(
            "steam_input",
            "Steam Input Double-Input Check",
            "pass",
            "Steam is running with Grab Mode ON (raw VKB devices hidden from Proton).",
        )
    else:
        add(
            "steam_input",
            "Steam Input Double-Input Check",
            "pass",
            "Steam is not currently running." + (" Grab Mode is ON." if grab_on else " Grab Mode is OFF."),
        )

    # OSD & audio tools
    has_notify = shutil.which("notify-send") is not None
    audio_tool = next((t for t in ("pw-play", "paplay", "aplay") if shutil.which(t)), None)
    add(
        "osd_audio",
        "OSD Notifications & Audio Cues",
        "pass" if (has_notify and audio_tool) else "warn",
        f"notify-send: {'ok' if has_notify else 'missing'}, audio player: {audio_tool or 'missing'}.",
    )

    counts = {"pass": 0, "warn": 0, "fail": 0}
    for c in checks:
        counts[c["status"]] = counts.get(c["status"], 0) + 1
    return {
        "checks": checks,
        "summary": counts,
        "output_mode": (cfg.get("settings") or {}).get("output_mode", "xbox"),
        "grab": grab_on,
        "bridge_running": is_bridge_running(),
        "steam_running": steam_running,
    }


def _parse_semver(tag: str):
    cleaned = str(tag or "").strip().lstrip("vV")
    nums = []
    for part in cleaned.split("."):
        digits = ""
        for ch in part:
            if ch.isdigit():
                digits += ch
            else:
                break
        if not digits:
            break
        nums.append(int(digits))
    return tuple(nums) if nums else (0,)


def check_github_update(current_version=APP_VERSION, opener=None):
    url = "https://api.github.com/repos/oshata/vkb-flightdeck/releases/latest"
    req = urllib.request.Request(
        url,
        headers={"Accept": "application/vnd.github+json", "User-Agent": f"VKB-FlightDeck/{current_version}"},
    )
    try:
        op = opener or urllib.request.build_opener()
        with op.open(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        latest_tag = str(data.get("tag_name") or "").strip()
        latest_ver = latest_tag.lstrip("vV") or current_version
        update_avail = _parse_semver(latest_ver) > _parse_semver(current_version)
        return {
            "ok": True,
            "current_version": current_version,
            "latest_tag": latest_tag or f"v{current_version}",
            "latest_version": latest_ver,
            "update_available": update_avail,
            "release_url": str(data.get("html_url") or "https://github.com/oshata/vkb-flightdeck/releases/latest"),
            "published_at": str(data.get("published_at") or ""),
        }
    except Exception as exc:
        return {
            "ok": False,
            "current_version": current_version,
            "update_available": False,
            "error": str(exc),
            "release_url": "https://github.com/oshata/vkb-flightdeck/releases/latest",
        }


def apply_appimage_update(dry_run=True, tag="latest", dest_path=None, opener=None):
    """Preview (dry_run=True) or download, SHA-256 verify, and atomically update the AppImage."""
    import tempfile

    repo = "oshata/vkb-flightdeck"
    asset = "VKB-FlightDeck-x86_64.AppImage"
    sha_asset = f"{asset}.sha256"
    running_appimage = bool(os.environ.get("APPIMAGE"))
    dest = dest_path or os.environ.get("APPIMAGE") or ""
    if not dest:
        cand = os.path.join(BIN_DIR, "dist", asset)
        dest = cand if os.path.isfile(cand) else os.path.expanduser(f"~/.local/bin/{asset}")

    clean_tag = str(tag or "latest").strip() or "latest"
    if clean_tag == "latest":
        base_url = f"https://github.com/{repo}/releases/latest/download"
    else:
        base_url = f"https://github.com/{repo}/releases/download/{clean_tag}"
    app_url = f"{base_url}/{asset}"
    sha_url = f"{base_url}/{sha_asset}"

    if dry_run:
        chk = check_github_update(current_version=APP_VERSION, opener=opener)
        return {
            "ok": True,
            "dry_run": True,
            "running_appimage": running_appimage,
            "current_version": APP_VERSION,
            "latest_tag": chk.get("latest_tag") if chk.get("ok") else clean_tag,
            "update_available": bool(chk.get("update_available", False)),
            "check_ok": bool(chk.get("ok", False)),
            "check_error": chk.get("error", ""),
            "app_url": app_url,
            "sha_url": sha_url,
            "dest_path": dest,
        }

    op = opener or urllib.request.build_opener()
    ua = f"VKB-FlightDeck/{APP_VERSION}"
    with tempfile.TemporaryDirectory(prefix="vkb-fd-upd-") as td:
        sha_req = urllib.request.Request(sha_url, headers={"User-Agent": ua})
        with op.open(sha_req, timeout=20) as r:
            sha_text = r.read().decode("utf-8", errors="replace").strip()
        expected_sha = sha_text.split()[0].lower() if sha_text else ""
        if len(expected_sha) != 64 or any(c not in "0123456789abcdef" for c in expected_sha):
            raise ValueError(f"Invalid SHA-256 manifest from {sha_url}")

        tmp_app = os.path.join(td, asset)
        h = hashlib.sha256()
        total_bytes = 0
        app_req = urllib.request.Request(app_url, headers={"User-Agent": ua})
        with op.open(app_req, timeout=120) as r, open(tmp_app, "wb") as out_f:
            while True:
                chunk = r.read(65536)
                if not chunk:
                    break
                out_f.write(chunk)
                h.update(chunk)
                total_bytes += len(chunk)

        actual_sha = h.hexdigest().lower()
        if actual_sha != expected_sha:
            raise ValueError(f"SHA-256 mismatch: expected {expected_sha[:16]}…, got {actual_sha[:16]}…")

        os.chmod(tmp_app, 0o755)
        dest_dir = os.path.dirname(os.path.abspath(dest))
        os.makedirs(dest_dir, exist_ok=True)
        staged = os.path.join(dest_dir, f".{os.path.basename(dest)}.new.{os.getpid()}")
        shutil.copy2(tmp_app, staged)
        os.chmod(staged, 0o755)
        os.replace(staged, dest)
        return {
            "ok": True,
            "dry_run": False,
            "dest_path": dest,
            "tag": clean_tag,
            "sha256": actual_sha,
            "bytes": total_bytes,
            "restart_required": True,
        }


def _udev_cmd_string():
    script = os.path.join(BIN_DIR, "scripts", "install-udev-rules.sh")
    if os.path.isfile(script):
        return f'sudo bash "{script}"'
    return (
        'printf \'SUBSYSTEM=="hidraw", ATTRS{idVendor}=="231d", MODE="0660", TAG+="uaccess"\\n\' '
        '| sudo tee /etc/udev/rules.d/70-vkb-flightdeck.rules && sudo udevadm control --reload-rules '
        '&& sudo udevadm trigger --subsystem-match=hidraw --action=change'
    )


def _bridge_service_unit_path():
    xdg_cfg = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
    return os.path.join(xdg_cfg, "systemd", "user", "vkb-flightdeck-bridge.service")


def render_bridge_systemd_unit(appimage_path=""):
    if not appimage_path:
        appimage_path = os.environ.get("APPIMAGE") or ""
        if not appimage_path:
            cand = os.path.join(BIN_DIR, "dist", "VKB-FlightDeck-x86_64.AppImage")
            if os.path.isfile(cand):
                appimage_path = cand
    if appimage_path:
        exec_cmd = f'"{appimage_path}" --bridge'
    else:
        exec_cmd = f'"{sys.executable}" "{BRIDGE_SCRIPT}"'
    return (
        "[Unit]\n"
        "Description=VKB FlightDeck Virtual HOTAS Bridge\n"
        "After=default.target\n\n"
        "[Service]\n"
        "Type=simple\n"
        f"ExecStart={exec_cmd}\n"
        "Restart=on-failure\n"
        "RestartSec=3\n\n"
        "[Install]\n"
        "WantedBy=default.target\n"
    )


def manage_bridge_systemd_service(enable=True, *, dry_run=False):
    global bridge_proc
    unit_path = _bridge_service_unit_path()
    unit_text = render_bridge_systemd_unit()
    if dry_run:
        return {
            "ok": True,
            "dry_run": True,
            "enable": bool(enable),
            "unit_path": unit_path,
            "unit_text": unit_text,
        }
    systemctl = shutil.which("systemctl")
    rc = 0
    note = ""
    if enable:
        os.makedirs(os.path.dirname(unit_path), exist_ok=True)
        with open(unit_path, "w", encoding="utf-8") as fh:
            fh.write(unit_text)
        if bridge_proc is not None and bridge_proc.poll() is None:
            bridge_proc.terminate()
            try:
                bridge_proc.wait(timeout=2)
            except Exception:
                bridge_proc.kill()
            bridge_proc = None
        if systemctl:
            subprocess.run([systemctl, "--user", "daemon-reload"], capture_output=True, text=True, timeout=8, check=False)
            p = subprocess.run([systemctl, "--user", "enable", "--now", "vkb-flightdeck-bridge.service"], capture_output=True, text=True, timeout=8, check=False)
            rc = p.returncode
            note = (p.stderr or p.stdout or "").strip()
        else:
            note = "systemctl not found; unit file written"
    else:
        if systemctl:
            p = subprocess.run([systemctl, "--user", "disable", "--now", "vkb-flightdeck-bridge.service"], capture_output=True, text=True, timeout=8, check=False)
            rc = p.returncode
            note = (p.stderr or p.stdout or "").strip()
        if os.path.isfile(unit_path):
            os.remove(unit_path)
        if systemctl:
            subprocess.run([systemctl, "--user", "daemon-reload"], capture_output=True, text=True, timeout=5, check=False)
    return {
        "ok": True,
        "dry_run": False,
        "enable": bool(enable),
        "unit_path": unit_path,
        "systemctl_rc": rc,
        "systemctl_note": note,
        "status": get_setup_status(),
    }


def get_setup_status():
    xdg_data = os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share"))
    xdg_cfg = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
    desktop_path = os.path.join(xdg_data, "applications", "vkb-flightdeck.desktop")
    autostart_path = os.path.join(xdg_cfg, "autostart", "vkb-flightdeck-tray.desktop")
    icon_path = os.path.join(xdg_data, "icons", "hicolor", "256x256", "apps", "vkb-flightdeck.png")
    bridge_unit_path = _bridge_service_unit_path()
    udev_installed = any(
        os.path.exists(p)
        for p in (
            "/etc/udev/rules.d/70-vkb-flightdeck.rules",
            "/usr/lib/udev/rules.d/70-vkb-flightdeck.rules",
        )
    )
    appimage_path = os.environ.get("APPIMAGE") or ""
    if not appimage_path:
        cand = os.path.join(BIN_DIR, "dist", "VKB-FlightDeck-x86_64.AppImage")
        if os.path.isfile(cand):
            appimage_path = cand
    cli_prefix = f'"{appimage_path}"' if appimage_path else f'python3 "{os.path.join(BIN_DIR, "vkb-ac8-configurator.py")}"'
    return {
        "version": APP_VERSION,
        "build_id": APP_BUILD_ID,
        "appimage": appimage_path,
        "running_appimage": bool(os.environ.get("APPIMAGE")),
        "cli_prefix": cli_prefix,
        "desktop_installed": os.path.isfile(desktop_path),
        "desktop_path": desktop_path,
        "tray_autostart_installed": os.path.isfile(autostart_path),
        "autostart_path": autostart_path,
        "icon_installed": os.path.isfile(icon_path),
        "bridge_service_installed": os.path.isfile(bridge_unit_path),
        "bridge_service_path": bridge_unit_path,
        "udev_installed": udev_installed,
        "udev_command": _udev_cmd_string(),
        "uinput_ok": os.access("/dev/uinput", os.R_OK | os.W_OK) if os.path.exists("/dev/uinput") else False,
        "uhid_ok": os.access("/dev/uhid", os.R_OK | os.W_OK) if os.path.exists("/dev/uhid") else False,
    }


def install_user_desktop_setup(tray_autostart=True):
    xdg_data = os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share"))
    xdg_cfg = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
    app_dir = os.path.join(xdg_data, "applications")
    icon_dir = os.path.join(xdg_data, "icons", "hicolor", "256x256", "apps")
    auto_dir = os.path.join(xdg_cfg, "autostart")
    os.makedirs(app_dir, exist_ok=True)
    os.makedirs(icon_dir, exist_ok=True)
    if tray_autostart:
        os.makedirs(auto_dir, exist_ok=True)

    icon_src = _resolve_icon_path("vkb-flightdeck.png")
    icon_dst = os.path.join(icon_dir, "vkb-flightdeck.png")
    if icon_src:
        shutil.copy2(icon_src, icon_dst)

    appimage = os.environ.get("APPIMAGE") or ""
    if not appimage:
        cand = os.path.join(BIN_DIR, "dist", "VKB-FlightDeck-x86_64.AppImage")
        if os.path.isfile(cand):
            appimage = cand
    if appimage:
        exec_ui = f'"{appimage}"'
        exec_tray = f'"{appimage}" --tray'
    else:
        exec_ui = f'python3 "{os.path.join(BIN_DIR, "vkb-ac8-configurator.py")}"'
        exec_tray = f'python3 "{os.path.join(BIN_DIR, "vkb-tray.py")}"'

    desktop_path = os.path.join(app_dir, "vkb-flightdeck.desktop")
    with open(desktop_path, "w", encoding="utf-8") as fh:
        fh.write(
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=VKB FlightDeck\n"
            "Comment=VKB-Sim HOTAS Bridge, Configurator & Hardware Bench\n"
            f"Exec={exec_ui}\n"
            "Icon=vkb-flightdeck\n"
            "StartupWMClass=vkb-flightdeck\n"
            "Terminal=false\n"
            "Categories=Game;Utility;\n"
            "Keywords=VKB;HOTAS;Joystick;Throttle;Flight;\n"
        )
    autostart_path = os.path.join(auto_dir, "vkb-flightdeck-tray.desktop")
    if tray_autostart:
        with open(autostart_path, "w", encoding="utf-8") as fh:
            fh.write(
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=VKB FlightDeck Tray\n"
                "Comment=KDE Plasma / AppIndicator Tray for VKB FlightDeck\n"
                f"Exec={exec_tray}\n"
                "Icon=vkb-flightdeck\n"
                "Terminal=false\n"
                "X-KDE-autostart-after=panel\n"
            )
    return {
        "ok": True,
        "desktop_path": desktop_path,
        "autostart_path": autostart_path if tray_autostart else "",
        "icon_path": icon_dst if icon_src else "",
        "status": get_setup_status(),
    }


def export_bundle():
    profiles = {}
    for name in list_profiles():
        try:
            profiles[name] = load_profile(name)
        except Exception:
            continue
    return {
        "format": "vkb-flightdeck-bundle",
        "schema_version": 1,
        "exported_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "active_config": load_config(),
        "profiles": profiles,
    }


def import_bundle(bundle, *, apply_active=True, overwrite_profiles=True):
    if not isinstance(bundle, dict) or bundle.get("format") != "vkb-flightdeck-bundle":
        raise ValueError("Invalid bundle format: expected format='vkb-flightdeck-bundle'")
    os.makedirs(PROFILES_DIR, exist_ok=True)
    imported = []
    skipped = []
    raw_profiles = bundle.get("profiles", {})
    if raw_profiles is not None and not isinstance(raw_profiles, dict):
        raise ValueError("Bundle 'profiles' must be an object")
    for name, pcfg in (raw_profiles or {}).items():
        if not isinstance(pcfg, dict):
            continue
        safe = safe_profile_name(name)
        dst = os.path.join(PROFILES_DIR, safe + ".json")
        if os.path.exists(dst) and not overwrite_profiles:
            skipped.append(safe)
            continue
        save_profile(safe, normalize_config(json.loads(json.dumps(pcfg))))
        imported.append(safe)
    applied = False
    if apply_active and isinstance(bundle.get("active_config"), dict):
        save_config(normalize_config(json.loads(json.dumps(bundle["active_config"]))))
        applied = True
    return {
        "ok": True,
        "imported_profiles": imported,
        "skipped_profiles": skipped,
        "applied_active": applied,
        "config": load_config(),
    }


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
                if "devices" in pkt:
                    last_input["devices"] = pkt["devices"]
                if "detected_models" in pkt and isinstance(pkt["detected_models"], dict):
                    last_input["detected_models"] = pkt["detected_models"]
                if "active_auto_profile" in pkt:
                    last_input["active_auto_profile"] = pkt.get("active_auto_profile")
                for fld in ("active_mode_dial", "active_detents", "a1_hat_mode", "a1_mode", "throttle_norm", "trim", "sim_telemetry", "profiler"):
                    if fld in pkt:
                        last_input[fld] = pkt[fld]
                held_pkt = pkt.get("held", {})
                hat_pkt = pkt.get("hat", {})
                raw_pkt = pkt.get("axes_raw", {})
                for s in SLOTS:
                    last_input["held"][s] = held_pkt.get(s, [])
                    last_input["hat"][s] = hat_pkt.get(s, [])
                    if s in raw_pkt:
                        last_input["axes_raw"][s] = raw_pkt[s]
                    for k, pct in pkt.get("axes_active", {}).get(s, {}).items():
                        last_input["axes_active"].setdefault(s, {})[k] = {"pct": pct, "exp": time.monotonic() + 0.6}
                last_input["xbox"] = pkt.get("xbox", last_input["xbox"])
                if pkt.get("device") and pkt.get("button") and pkt.get("ts", 0) != 0:
                    if pkt["device"] != last_input["device"] or pkt["button"] != last_input["button"] or pkt.get("ts") != last_input.get("_bseq"):
                        last_input["device"] = pkt["device"]
                        last_input["button"] = pkt["button"]
                        last_input["_bseq"] = pkt.get("ts")
                        last_input["ts"] += 1
        except Exception:
            time.sleep(0.2)


def detect_vkb_model(product: int, name: str, slot: str):
    """Best-effort FlightDeck model ID from USB PID, product string, and assigned slot."""
    if _is_virtual_flightdeck_device(VKB_VENDOR, product, name):
        return None
    lname = (name or "").lower()
    padded = f" {lname} "
    if product in PEDAL_PIDS or "rudder" in lname or "trudder" in lname:
        return "trudder"
    if "fsm" in lname:
        return "gnx_fsm_ga"
    if "sem" in lname:
        return "gnx_sem_aux" if slot == "aux" else "gnx_sem"
    if "thq" in lname:
        is_ww2 = ("ww2" in lname) or ("wwii" in lname)
        if slot == "aux":
            return "gnx_thq_ww2_aux" if is_ww2 else "gnx_thq_aux"
        return "gnx_thq_ww2" if is_ww2 else "gnx_thq"
    if "stecs" in lname or product in THROTTLE_PIDS:
        if "space" in lname or "stg" in lname:
            return "stecs_stg_lh"
        if any(k in lname for k in ("max", "standard", "stem", "atem")):
            return "stecs_max"
        return "stecs_mini"
    if (" ota " in padded) or ("-ota" in lname) or ("ota-" in lname) or ("omni" in lname) or (" ot " in padded):
        return "ota_left_stick" if slot == "stick" else "ota_left"
    is_f14 = ("f-14" in lname) or ("f14" in lname) or ("tomcat" in lname)
    is_kg12 = ("kg12" in lname) or ("wwii" in lname) or ("ww2" in lname)
    is_gf = ("gunfighter" in lname) or ("mcg" in lname)
    if is_f14:
        return "gunfighter_f14" if is_gf else "gladiator_f14"
    if is_kg12:
        return "gunfighter_kg12" if is_gf else "gladiator_kg12"
    if is_gf:
        return "gunfighter_mcg"
    if product in LEFT_STICK_PIDS or "scg l" in lname or ("left" in lname and "gladiator" in lname):
        return "gladiator_scg_lh"
    if "gladiator" in lname or slot == "stick":
        return "gladiator_scg_rh"
    return None


def classify_vkb_device(
    vendor: int,
    product: int,
    name: str,
    *,
    have_stick: bool = False,
    have_throttle: bool = False,
    have_aux: bool = False,
):
    if vendor != VKB_VENDOR or _is_virtual_flightdeck_device(vendor, product, name):
        return None
    lname = (name or "").lower()
    if product in PEDAL_PIDS or "rudder" in lname or "trudder" in lname:
        return "aux" if not have_aux else None
    padded = f" {lname} "
    is_ota = (" ota " in padded) or ("-ota" in lname) or ("ota-" in lname) or ("omni" in lname) or (" ot " in padded)
    is_throttle = (product in THROTTLE_PIDS) or is_ota or any(
        k in lname for k in ("stecs", "throttle", "thq", "sem", "fsm")
    )
    if is_throttle:
        if not have_throttle:
            return "throttle"
        if not have_aux:
            return "aux"
        return None
    is_left_stick = (product in LEFT_STICK_PIDS) or ("scg l" in lname) or ("left" in lname and "gladiator" in lname)
    if is_left_stick and have_stick and not have_throttle:
        return "throttle"
    if not have_stick:
        return "stick"
    if not have_throttle:
        return "throttle"
    if not have_aux:
        return "aux"
    return None


def _vkb_sort_key(dev):
    lname = (dev.name or "").lower()
    pid = dev.info.product
    if pid in PEDAL_PIDS or "rudder" in lname or "trudder" in lname:
        return (4, dev.path)
    if any(k in lname for k in ("fsm", "sem")) and not any(k in lname for k in ("stecs", "thq")):
        return (3, dev.path)
    if (pid in THROTTLE_PIDS) or any(k in lname for k in ("stecs", "throttle", "thq", "ota", "omni")):
        return (2, dev.path)
    if (pid in LEFT_STICK_PIDS) or ("scg l" in lname) or ("left" in lname and "gladiator" in lname):
        return (1, dev.path)
    return (0, dev.path)


def _list_vkb_sysfs_events():
    """Return set of physical /dev/input/event* paths for VKB (0x231d, excluding virtual 0xf001)."""
    import glob
    out = set()
    for vp in glob.glob("/sys/class/input/event*/device/id/vendor"):
        try:
            with open(vp, "r", encoding="utf-8") as fh:
                if fh.read().strip().lower() != "231d":
                    continue
            pp = os.path.join(os.path.dirname(vp), "product")
            try:
                with open(pp, "r", encoding="utf-8") as pfh:
                    if pfh.read().strip().lower() == "f001":
                        continue
            except OSError:
                pass
            ev_name = vp.split("/")[4]
            out.add(f"/dev/input/{ev_name}")
        except OSError:
            continue
    return out


def input_listener():
    global last_input
    while True:
        if time.monotonic() - telemetry_last_seen < 1.2:
            time.sleep(0.5)
            continue

        known_vkb_events = _list_vkb_sysfs_events()
        sel = selectors.DefaultSelector()
        candidates = []
        for path in evdev.list_devices():
            try:
                d = evdev.InputDevice(path)
            except Exception:
                continue
            if d.info.vendor == VKB_VENDOR and not _is_virtual_flightdeck_device(
                d.info.vendor, d.info.product, d.name
            ):
                candidates.append(d)
            else:
                d.close()

        candidates.sort(key=_vkb_sort_key)
        assigned = {s: False for s in SLOTS}
        devs = []
        detected_names = {s: "" for s in SLOTS}
        detected_models = {s: None for s in SLOTS}
        for d in candidates:
            side = classify_vkb_device(
                d.info.vendor,
                d.info.product,
                d.name,
                have_stick=assigned["stick"],
                have_throttle=assigned["throttle"],
                have_aux=assigned["aux"],
            )
            if not side:
                d.close()
                continue
            assigned[side] = True
            detected_names[side] = d.name
            detected_models[side] = detect_vkb_model(d.info.product, d.name, side)
            try:
                latched = [str(btn_num(c)) for c in d.active_keys()]
            except Exception:
                latched = []
            with last_input_lock:
                last_input["held"][side] = latched
            for code, info in d.capabilities().get(ecodes.EV_ABS, []):
                if code in (ecodes.ABS_HAT0X, ecodes.ABS_HAT0Y):
                    continue
                aname = ecodes.ABS.get(code, "")
                if aname and info.max > info.min:
                    axis_ranges[side][aname] = (info.min, info.max)
                    axis_baseline[side][aname] = info.value
                    with last_input_lock:
                        last_input["axes_raw"][side][aname] = {"val": info.value, "min": info.min, "max": info.max}
            sel.register(d, selectors.EVENT_READ, data=side)
            devs.append(d)
        with last_input_lock:
            last_input["devices"] = detected_names
            last_input["detected_models"] = detected_models

        if not devs:
            sel.close()
            time.sleep(2.0)
            continue

        try:
            last_hotplug_chk = time.monotonic()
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
                now_hp = time.monotonic()
                if now_hp - last_hotplug_chk >= 1.5:
                    last_hotplug_chk = now_hp
                    if _list_vkb_sysfs_events() != known_vkb_events:
                        raise RuntimeError("hotplug")
        except RuntimeError:
            pass
        finally:
            sel.close()
            for d in devs:
                try:
                    d.close()
                except Exception:
                    pass


def _load_html_page():
    ui_dir = os.path.join(BIN_DIR, "ui")
    with open(os.path.join(ui_dir, "configurator.html"), "r", encoding="utf-8") as fh:
        html = fh.read()
    with open(os.path.join(ui_dir, "configurator.css"), "r", encoding="utf-8") as fh:
        css = fh.read()
    js_dir = os.path.join(ui_dir, "js")
    js_parts = []
    for name in sorted(os.listdir(js_dir)):
        if name.endswith(".js"):
            with open(os.path.join(js_dir, name), "r", encoding="utf-8") as fh:
                js_parts.append(fh.read())
    js = "\n".join(js_parts)
    return html.replace("/* __CONFIGURATOR_CSS__ */", css).replace("/* __CONFIGURATOR_JS__ */", js)


HTML_PAGE = _load_html_page()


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
        elif path == "/hud":
            hud_path = os.path.join(BIN_DIR, "port", "hud.html")
            if os.path.isfile(hud_path):
                self._file(hud_path, "text/html; charset=utf-8")
            else:
                self.send_error(404)
        elif path == "/api/steam/discover":
            self._json(200, discover_installed_sims())
        elif path == "/api/sim-telemetry/dcs-lua":
            port_val = int((load_config().get("settings") or {}).get("sim_telemetry_port", 47895))
            body = generate_dcs_export_lua(port_val).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="VKB-FlightDeck-Export.lua"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/sim-telemetry/msfs-bridge":
            port_val = int((load_config().get("settings") or {}).get("sim_telemetry_port", 47895))
            body = generate_msfs_bridge_script(port_val).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/x-python; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="VKB-FlightDeck-MSFS-Bridge.py"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/library":
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            cat = (qs.get("category") or [""])[0]
            q = (qs.get("q") or [""])[0]
            self._json(200, {
                "categories": list(LIBRARY_CATEGORIES),
                "profiles": list_library_profiles(category=cat, query=q),
            })
        elif path == "/api/library/item":
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            pid = (qs.get("id") or [""])[0].strip()
            entry = get_library_profile(pid)
            if entry is None:
                self._json(404, {"error": f"Unknown library profile: {pid!r}"})
                return
            current_cfg = load_config()
            merged = normalize_config(build_library_config(pid, current_cfg))
            self._json(200, {
                "profile": entry,
                "config": merged,
                "share_code": encode_share_code(merged),
                "diff": diff_configs(current_cfg, merged),
            })
        elif path in ("/icon.png", "/favicon.ico"):
            p = _resolve_icon_path("vkb-flightdeck.png")
            if p:
                self._file(p, "image/png")
            else:
                self._json(404, {"error": "icon not found"})
        elif path == "/icon.svg":
            p = _resolve_icon_path("vkb-flightdeck.svg")
            if p:
                self._file(p, "image/svg+xml")
            else:
                self._json(404, {"error": "icon not found"})
        elif path == "/manifest.webmanifest":
            manifest = {
                "name": "VKB FlightDeck",
                "short_name": "FlightDeck",
                "start_url": "/",
                "display": "standalone",
                "background_color": "#0a0f18",
                "theme_color": "#0a0f18",
                "icons": [
                    {"src": "/icon.png", "sizes": "256x256", "type": "image/png"},
                    {"src": "/icon.svg", "sizes": "any", "type": "image/svg+xml"},
                ],
            }
            body = json.dumps(manifest).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/manifest+json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path.startswith("/img/") and path[5:] in DIAGRAM_IMAGES:
            self._file(DIAGRAM_IMAGES[path[5:]], "image/png")
        elif path == "/api/diagrams":
            self._json(200, load_diagram_boxes())
        elif path == "/api/meta":
            import platform as _plat
            appimage = os.environ.get("APPIMAGE")
            meta_payload = {
                "launch_cmd": f'"{appimage}" --steam-launch %command%' if appimage else f'"{LAUNCH_SCRIPT}" %command%',
                "appimage": bool(appimage),
                "build_id": APP_BUILD_ID,
                "version": APP_VERSION,
                "python_version": _plat.python_version(),
                "platform": f"{_plat.system()} {_plat.release()} ({_plat.machine()})",
                "license": "MIT",
                "repo_url": "https://github.com/oshata/vkb-flightdeck",
            }
            self._json(200, meta_payload)
        elif path == "/api/update-check":
            self._json(200, check_github_update())
        elif path == "/api/setup/status":
            self._json(200, get_setup_status())
        elif path == "/api/kneeboard.svg":
            cfg_now = load_config()
            svg = render_kneeboard_svg(cfg_now, str((cfg_now.get("settings") or {}).get("game", "")).upper())
            body = svg.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="vkb-flightdeck-kneeboard.svg"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/kneeboard-diagram.svg":
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            side = (qs.get("side") or ["both"])[0]
            layer = (qs.get("layer") or ["both"])[0]
            labels = (qs.get("labels") or ["friendly"])[0]
            theme = (qs.get("theme") or ["dark"])[0]
            swap_q = (qs.get("swap") or [""])[0].lower()
            aux_q = (qs.get("aux") or [""])[0].lower()
            cfg_now = load_config()
            swap_sides = (swap_q in ("1", "true", "yes")) if swap_q else bool((cfg_now.get("settings") or {}).get("swap_side_by_side", False))
            include_aux = aux_q in ("1", "true", "yes")
            svg = render_kneeboard_diagram_svg(
                cfg_now,
                boxes_map=load_diagram_boxes(),
                diagram_paths=DIAGRAM_IMAGES,
                game_name=str((cfg_now.get("settings") or {}).get("game", "")).upper(),
                side=side,
                layer=layer,
                labels=labels,
                swap_sides=swap_sides,
                include_aux=include_aux,
                theme=theme,
            )
            body = svg.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="vkb-flightdeck-kneeboard-diagram.svg"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/update-apply":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            dry_run = bool(data.get("dry_run", True))
            tag = str(data.get("tag") or "latest").strip() or "latest"
            try:
                self._json(200, apply_appimage_update(dry_run=dry_run, tag=tag))
            except Exception as exc:
                self._json(400, {"ok": False, "error": str(exc)})
        elif path == "/api/audit":
            self._json(200, audit_bindings(load_config()))
        elif path == "/api/config":
            self._json(200, load_config())
        elif path == "/api/profiles":
            self._json(200, list_profiles())
        elif path == "/api/snapshots":
            self._json(200, {"snapshots": list_snapshots(_snapshots_dir())})
        elif path == "/api/snapshots/preview":
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            sid = (qs.get("id") or [""])[0].strip()
            try:
                snap = load_snapshot(_snapshots_dir(), sid)
                snap_cfg = normalize_config(snap["config"])
                current_cfg = load_config()
                meta = {k: v for k, v in snap.items() if k != "config"}
                self._json(200, {
                    "snapshot": meta,
                    "config": snap_cfg,
                    "diff": diff_configs(current_cfg, snap_cfg),
                })
            except FileNotFoundError as e:
                self._json(404, {"error": str(e)})
            except ValueError as e:
                self._json(400, {"error": str(e)})
        elif path == "/api/bundle/export":
            body = json.dumps(export_bundle(), indent=2).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="vkb-flightdeck-bundle.json"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/migration/export":
            fname, zbytes = export_migration_zip(CONFIG_DIR, app_version=APP_VERSION)
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
            self.send_header("Content-Length", str(len(zbytes)))
            self.end_headers()
            self.wfile.write(zbytes)
        elif path == "/api/diagnostics":
            self._json(200, run_system_diagnostics(load_config()))
        elif path == "/api/diagnostics/bundle":
            cfg_now = load_config()
            with last_input_lock:
                snap = json.loads(json.dumps(last_input))
            hw_health = None
            try:
                hw_health = self.server.hw_state.njoy32_health_check({})
            except Exception:
                hw_health = None
            fname, zbytes = build_diagnostic_bundle_zip(
                app_version=APP_VERSION,
                build_id=APP_BUILD_ID,
                diagnostics=run_system_diagnostics(cfg_now),
                setup_status=get_setup_status(),
                active_config=cfg_now,
                profile_names=list_profiles(),
                last_input=snap,
                hw_health=hw_health,
            )
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
            self.send_header("Content-Length", str(len(zbytes)))
            self.end_headers()
            self.wfile.write(zbytes)
        elif path == "/api/export/sim":
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            target = (qs.get("target") or ["elite"])[0]
            try:
                fname, ctype, text = export_sim_profile(load_config(), target)
            except ValueError as e:
                self._json(400, {"error": str(e)})
                return
            body = text.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/last-input":
            now = time.monotonic()
            running = is_bridge_running()
            with last_input_lock:
                axes_out = {s: {} for s in SLOTS}
                for s in SLOTS:
                    expired = [k for k, v in last_input["axes_active"][s].items() if v["exp"] < now]
                    for k in expired:
                        del last_input["axes_active"][s][k]
                    axes_out[s] = {k: v["pct"] for k, v in last_input["axes_active"][s].items()}
                payload = dict(last_input)
                payload["bridge_running"] = running
                payload["paused"] = os.path.exists(PAUSE_PATH)
                payload["sim_active"] = now < sim_override_until
                payload["axes_active"] = axes_out
                _enrich_mode_dial_hud_fields(payload, load_config())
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
        elif path == "/api/library/install":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            pid = str(data.get("id") or "").strip()
            apply_active = bool(data.get("apply_active", True))
            save_as = str(data.get("save_as") or "").strip()
            try:
                merged = normalize_config(build_library_config(pid, load_config()))
                saved_name = ""
                if save_as:
                    saved_name = save_profile(save_as, merged)
                if apply_active:
                    save_config(merged, reason="library")
                self._json(200, {
                    "ok": True,
                    "profile_id": pid,
                    "saved_name": saved_name,
                    "applied": apply_active,
                    "config": merged,
                })
            except Exception as e:
                self._json(400, {"error": str(e)})
        elif path == "/api/bundle/import":
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            if isinstance(data, dict) and data.get("format") == "vkb-flightdeck-bundle":
                bundle = data
                apply_active = True
                overwrite_profiles = True
            else:
                bundle = data.get("bundle") if isinstance(data, dict) else None
                apply_active = bool(data.get("apply_active", True)) if isinstance(data, dict) else True
                overwrite_profiles = bool(data.get("overwrite_profiles", True)) if isinstance(data, dict) else True
            try:
                res = import_bundle(bundle, apply_active=apply_active, overwrite_profiles=overwrite_profiles)
                self._json(200, res)
            except ValueError as e:
                self._json(400, {"error": str(e)})
        elif path == "/api/migration/import":
            import base64
            length = int(self.headers.get("Content-Length", "0"))
            raw_bytes = self.rfile.read(length) if length else b""
            ctype = (self.headers.get("Content-Type") or "").lower()
            overwrite_profiles = True
            include_snapshots = True
            try:
                if "application/zip" in ctype or raw_bytes.startswith(b"PK\x03\x04"):
                    zip_bytes = raw_bytes
                else:
                    data = json.loads(raw_bytes.decode("utf-8")) if raw_bytes.strip() else {}
                    zip_bytes = base64.b64decode(str(data.get("zip_b64") or ""), validate=True)
                    overwrite_profiles = bool(data.get("overwrite_profiles", True))
                    include_snapshots = bool(data.get("include_snapshots", True))
                res = import_migration_zip(
                    zip_bytes,
                    CONFIG_DIR,
                    overwrite_profiles=overwrite_profiles,
                    include_snapshots=include_snapshots,
                    normalize_fn=normalize_config,
                )
                res["config"] = load_config()
                self._json(200, res)
            except Exception as exc:
                self._json(400, {"ok": False, "error": str(exc)})
        elif path == "/api/sim-input":
            global sim_override_until
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            cfg_use = normalize_config(data.get("config")) if isinstance(data.get("config"), dict) else load_config()
            state_in = data.get("state") if isinstance(data.get("state"), dict) else {}
            active = bool(data.get("active", True))
            res = simulate_inputs(cfg_use, state_in)
            if active and (time.monotonic() - telemetry_last_seen >= 1.2):
                with last_input_lock:
                    last_input["output_mode"] = res["output_mode"]
                    last_input["shift_held"] = res["shift_held"]
                    last_input["throttle_norm"] = res["throttle_norm"]
                    last_input["active_detents"] = list(res["active_detents"])
                    last_input["sim_telemetry"] = dict(res.get("sim_telemetry") or {})
                    last_input["xbox"] = dict(res["xbox"])
                    for s in SLOTS:
                        last_input["held"][s] = list(res["held"].get(s, []))
                    last_input["axes_raw"] = res["axes_raw"]
                    sim_override_until = time.monotonic() + 30.0
            self._json(200, res)
        elif path == "/api/sim-input/reset":
            sim_override_until = 0.0
            if time.monotonic() - telemetry_last_seen >= 1.2:
                with last_input_lock:
                    last_input["shift_held"] = False
                    last_input["throttle_norm"] = 0.0
                    last_input["active_detents"] = []
                    last_input["sim_telemetry"] = {}
                    last_input["xbox"] = {"lx": 0, "ly": 0, "rx": 0, "ry": 0, "lt": 0, "rt": 0, "buttons": [], "dpad": [0, 0]}
                    for s in SLOTS:
                        last_input["held"][s] = []
            self._json(200, {"ok": True})
        elif path == "/api/import/external":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            current_cfg = load_config()
            try:
                parsed = auto_import_external_profile(
                    str(data.get("text") or ""),
                    filename=str(data.get("filename") or ""),
                    fmt=str(data.get("format") or "auto"),
                )
                merged = normalize_config(apply_imported_patch(current_cfg, parsed["patch"]))
                if bool(data.get("apply", False)):
                    save_config(merged, reason="external-import")
                self._json(200, {
                    "ok": True,
                    "format": parsed["format"],
                    "mapped_buttons": parsed["mapped_buttons"],
                    "mapped_axes": parsed["mapped_axes"],
                    "warnings": parsed["warnings"],
                    "diff": diff_configs(current_cfg, merged),
                    "config": merged,
                })
            except ValueError as e:
                self._json(400, {"error": str(e)})
        elif path == "/api/snapshots/restore":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            sid = str(data.get("id") or "").strip()
            try:
                snap = load_snapshot(_snapshots_dir(), sid)
                save_config(normalize_config(snap["config"]), reason="restore")
                self._json(200, {"ok": True, "restored_id": sid, "config": load_config()})
            except FileNotFoundError as e:
                self._json(404, {"error": str(e)})
            except ValueError as e:
                self._json(400, {"error": str(e)})
        elif path == "/api/snapshots/delete":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            sid = str(data.get("id") or "").strip()
            try:
                removed = delete_snapshot(_snapshots_dir(), sid)
                self._json(200, {"ok": True, "removed": removed})
            except ValueError as e:
                self._json(400, {"error": str(e)})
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
            save_config(DEFAULT_CONFIG, reason="reset")
            self._json(200, DEFAULT_CONFIG)
        elif path == "/api/setup/install":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            try:
                self._json(200, install_user_desktop_setup(tray_autostart=bool(data.get("tray_autostart", True))))
            except Exception as e:
                self._json(500, {"error": str(e)})
        elif path == "/api/setup/bridge-service":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            try:
                self._json(
                    200,
                    manage_bridge_systemd_service(
                        enable=bool(data.get("enable", True)),
                        dry_run=bool(data.get("dry_run", False)),
                    ),
                )
            except Exception as e:
                self._json(500, {"error": str(e)})
        elif path == "/api/share/encode":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            try:
                cfg_use = normalize_config(data.get("config")) if isinstance(data.get("config"), dict) else load_config()
                code = encode_share_code(cfg_use)
                self._json(200, {"code": code, "markdown": render_markdown_summary(cfg_use)})
            except ValueError as e:
                self._json(400, {"error": str(e)})
        elif path == "/api/share/markdown":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            cfg_use = normalize_config(data.get("config")) if isinstance(data.get("config"), dict) else load_config()
            self._json(200, {"markdown": render_markdown_summary(cfg_use)})
        elif path == "/api/share/decode":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            try:
                decoded = normalize_config(decode_share_code(data.get("code", "")))
                self._json(200, {"config": decoded})
            except ValueError as e:
                self._json(400, {"error": str(e)})
        elif path == "/api/export/sim/save":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            try:
                res = save_sim_export_to_dir(
                    load_config(),
                    str(data.get("target") or "elite"),
                    str(data.get("dest_dir") or ""),
                )
                self._json(200, res)
            except ValueError as e:
                self._json(400, {"error": str(e)})
        elif path == "/api/leds/live":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            from port.led import (
                COLOR_MODES,
                LED_MODES,
                build_led_test_report,
                normalize_reactive_rules,
                pack_led_entry,
                parse_led_ids,
                read_factory_led_palette_from_nvram,
                restore_factory_leds_from_nvram,
                send_ram_leds_to_hardware,
            )
            cfg_now = load_config()
            action = str(data.get("action") or "set").strip().lower()
            device_role = str(data.get("device_role") or "all").strip().lower()
            if device_role not in ("all", "stick", "throttle"):
                device_role = "all"
            dry_run = bool(data.get("dry_run", False))
            if action == "import_factory_palette":
                hw_res = (
                    {"devices_read": 0, "devices": [], "palette_patch": {}, "events_by_device": {}}
                    if dry_run
                    else read_factory_led_palette_from_nvram(device_role=device_role)
                )
                self._json(200, {
                    "ok": True,
                    "read_only": True,
                    "action": "import_factory_palette",
                    "device_role": device_role,
                    "dry_run": dry_run,
                    **hw_res,
                })
                return
            if action == "factory_restore":
                hw_res = (
                    {"devices_updated": 0, "devices": [], "restored": {}}
                    if dry_run
                    else restore_factory_leds_from_nvram(device_role=device_role)
                )
                self._json(200, {
                    "ok": True,
                    "ram_only": True,
                    "action": "factory_restore",
                    "device_role": device_role,
                    "dry_run": dry_run,
                    **hw_res,
                })
                return
            raw_ids = data.get("led_ids")
            if raw_ids in (None, ""):
                if action == "off":
                    ids = [0, 1, 2, 10, 11]
                elif device_role == "stick":
                    ids = parse_led_ids(cfg_now.get("settings", {}).get("stick_led_ids"), default=(10,))
                elif device_role == "throttle":
                    ids = parse_led_ids(cfg_now.get("settings", {}).get("throttle_led_ids"), default=(0, 2))
                else:
                    ids = parse_led_ids(cfg_now.get("settings", {}).get("reactive_led_ids"), default=(0, 10))
            else:
                ids = parse_led_ids(raw_ids, default=(0, 10))
            rgb2 = (0, 0, 0)
            cmode_name = "color1"
            if action == "off":
                rgb = (0, 0, 0)
                mode_name = "off"
            elif action == "restore":
                rules = normalize_reactive_rules(cfg_now.get("reactive_led_palette"))
                idle = rules.get("idle") or {"rgb": (0, 1, 4), "rgb2": (0, 0, 0), "mode": "constant", "color_mode": "color1"}
                rgb = tuple(idle.get("rgb", (0, 1, 4)))
                rgb2 = tuple(idle.get("rgb2", (0, 0, 0)))
                mode_name = str(idle.get("mode", "constant"))
                cmode_name = str(idle.get("color_mode", "color1"))
            else:
                raw_rgb = data.get("rgb")
                if isinstance(raw_rgb, (list, tuple)) and len(raw_rgb) == 3:
                    rgb = tuple(max(0, min(7, int(c))) for c in raw_rgb)
                else:
                    rgb = (
                        max(0, min(7, int(data.get("r1", 0)))),
                        max(0, min(7, int(data.get("g1", 1)))),
                        max(0, min(7, int(data.get("b1", 4)))),
                    )
                raw_rgb2 = data.get("rgb2")
                if isinstance(raw_rgb2, (list, tuple)) and len(raw_rgb2) == 3:
                    rgb2 = tuple(max(0, min(7, int(c))) for c in raw_rgb2)
                mode_name = str(data.get("mode") or data.get("led_mode") or "constant").strip().lower()
                if mode_name not in LED_MODES:
                    mode_name = "constant"
                cmode_name = str(data.get("color_mode") or "color1").strip().lower()
                if cmode_name not in COLOR_MODES:
                    cmode_name = "color1"
            lm = LED_MODES.get(mode_name, 1)
            cm = COLOR_MODES.get(cmode_name, 0)
            entries = [pack_led_entry(lid, rgb[0], rgb[1], rgb[2], rgb2[0], rgb2[1], rgb2[2], color_mode=cm, led_mode=lm) for lid in ids]
            rep = build_led_test_report(entries, report_id=0x59, report_size=129, nonce=(0x11, 0x22))
            crc = rep[3] | (rep[4] << 8)
            hw_res = {"devices_updated": 0, "devices": []} if dry_run else send_ram_leds_to_hardware(entries, device_role=device_role)
            self._json(200, {
                "ok": True,
                "ram_only": True,
                "action": action,
                "device_role": device_role,
                "led_ids": ids,
                "rgb": list(rgb),
                "rgb2": list(rgb2),
                "mode": mode_name,
                "color_mode": cmode_name,
                "count": len(entries),
                "crc_hex": f"0x{crc:04x}",
                "frame_hex": rep[:max(16, 8 + len(entries) * 4)].hex(" "),
                "dry_run": dry_run,
                "devices_updated": int(hw_res.get("devices_updated", 0)),
                "devices": list(hw_res.get("devices", [])),
            })
        elif path == "/api/quick-setting":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            key = str(data.get("key") or "")
            val = data.get("value")
            allowed = ("output_mode", "grab", "reactive_leds", "led_stealth_off", "audio_cues", "audio_theme", "osd_notifications")
            if key not in allowed:
                self._json(400, {"error": f"Unsupported quick setting: {key!r}"})
                return
            if key == "output_mode" and val not in ("xbox", "thrustmaster", "hotas"):
                self._json(400, {"error": f"Invalid output_mode: {val!r}"})
                return
            if key == "audio_theme" and val not in ("subtle", "fighter", "scifi"):
                self._json(400, {"error": f"Invalid audio_theme: {val!r}"})
                return
            cfg_now = load_config()
            cfg_now.setdefault("settings", {})[key] = bool(val) if key in ("grab", "reactive_leds", "led_stealth_off", "audio_cues", "osd_notifications") else val
            save_config(cfg_now)
            if key == "led_stealth_off":
                from port.led import LED_MODES, normalize_reactive_rules, pack_led_entry, parse_led_ids, send_ram_leds_to_hardware
                if bool(val):
                    ents = [pack_led_entry(lid, 0, 0, 0, color_mode=0, led_mode=LED_MODES["off"]) for lid in (0, 1, 2, 10, 11)]
                else:
                    ids = parse_led_ids(cfg_now.get("settings", {}).get("reactive_led_ids"), default=(0, 10))
                    idle = normalize_reactive_rules(cfg_now.get("reactive_led_palette")).get("idle") or {"rgb": (0, 1, 4), "mode": "constant"}
                    ir, ig, ib = idle.get("rgb", (0, 1, 4))
                    im = LED_MODES.get(str(idle.get("mode", "constant")), 1)
                    ents = [pack_led_entry(lid, ir, ig, ib, color_mode=0, led_mode=im) for lid in ids]
                send_ram_leds_to_hardware(ents)
            self._json(200, {"ok": True, "key": key, "value": cfg_now["settings"][key]})
        elif path == "/api/profiles/diff":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            def _resolve(ref):
                if ref == "__active__":
                    return normalize_config(data.get("current_config") or load_config())
                if not ref or ref == "__saved__":
                    return load_config()
                return load_profile(str(ref))
            try:
                self._json(200, diff_configs(_resolve(data.get("left")), _resolve(data.get("right"))))
            except Exception as e:
                self._json(400, {"error": str(e)})
        elif path == "/api/audio/test":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            kind = str(data.get("kind") or "detent")
            theme = str(data.get("theme") or "fighter")
            custom_path = str(data.get("custom_path") or "").strip()
            dry_run = bool(data.get("dry_run", False))
            import importlib.util as _ilu
            spec = _ilu.spec_from_file_location("_vkb_hotas_audio", os.path.join(BIN_DIR, "vkb-ac8-hotas.py"))
            mod = _ilu.module_from_spec(spec)
            spec.loader.exec_module(mod)
            cmap = {kind: custom_path} if custom_path else {}
            wav_p = mod._ensure_cue_wav(kind, theme=theme, custom_map=cmap)
            if not wav_p:
                self._json(400, {"ok": False, "error": f"Unknown cue event: {kind!r}"})
                return
            if not dry_run:
                for player in ("pw-play", "paplay", "aplay"):
                    exe = shutil.which(player)
                    if exe:
                        cmd = [exe, "-q", wav_p] if player == "aplay" else [exe, wav_p]
                        try:
                            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
                        except OSError:
                            pass
                        break
            self._json(200, {"ok": True, "path": wav_p, "theme": theme, "kind": kind})
        elif path == "/api/update-apply":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            dry_run = bool(data.get("dry_run", True))
            tag = str(data.get("tag") or "latest").strip() or "latest"
            try:
                self._json(200, apply_appimage_update(dry_run=dry_run, tag=tag))
            except Exception as exc:
                self._json(400, {"ok": False, "error": str(exc)})
        elif path == "/api/audit":
            length = int(self.headers.get("Content-Length", "0"))
            raw_b = self.rfile.read(length).decode("utf-8") if length else "{}"
            data = json.loads(raw_b) if raw_b.strip() else {}
            cfg_use = normalize_config(data.get("config")) if isinstance(data.get("config"), dict) else load_config()
            self._json(200, audit_bindings(cfg_use))
        elif path == "/api/quit":
            srv = self.server
            self._json(200, {"quitting": True})
            threading.Thread(target=lambda: (time.sleep(0.15), srv.shutdown()), daemon=True).start()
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
                ["flatpak", "run", app_id, "--class=vkb-flightdeck", "--name=vkb-flightdeck", f"--app={url}"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return
        except Exception:
            pass
    webbrowser.open(url)


def _running_instance_meta(host, port):
    if not port:
        return None
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(f"http://{host}:{port}/api/meta", timeout=0.5) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    return None


def cli_get_status(host="127.0.0.1", port=47892):
    """Collect headless status summary (combining local config/bridge state + live server if running)."""
    cfg = load_config()
    settings = cfg.get("settings") or {}
    profiles = list_profiles()
    live_meta = _running_instance_meta(host, port) if port else None
    bridge_running = is_bridge_running()
    paused = os.path.exists(PAUSE_PATH)
    devices = {}
    if live_meta is not None:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(f"http://{host}:{port}/api/last-input", timeout=0.5) as resp:
                if resp.status == 200:
                    li = json.loads(resp.read().decode("utf-8"))
                    bridge_running = bool(li.get("bridge_running", bridge_running))
                    paused = bool(li.get("paused", paused))
                    devices = li.get("devices") or {}
        except Exception:
            pass
    audit = audit_bindings(cfg)
    return {
        "version": APP_VERSION,
        "build_id": APP_BUILD_ID,
        "server_running": live_meta is not None,
        "server_url": f"http://{host}:{port}/" if live_meta is not None else "",
        "bridge_running": bridge_running,
        "paused": paused,
        "game": str(settings.get("game") or "ac8"),
        "output_mode": str(settings.get("output_mode") or "xbox"),
        "stick_model": str(settings.get("stick_model") or "gladiator_scg_rh"),
        "throttle_model": str(settings.get("throttle_model") or "stecs_mini"),
        "profiles": profiles,
        "profile_count": len(profiles),
        "devices": devices,
        "coverage_pct": audit["overall_coverage_pct"],
        "essential_missing": len(audit["essential"]["missing"]),
    }


def _enrich_mode_dial_hud_fields(payload, cfg):
    """Attach resolved mode_dial_slot (1..5) and mode_dial_rgb ([r,g,b] 0..7) for /hud pill tinting."""
    from port.led import normalize_reactive_rules, resolve_mode_dial_slot

    slot = resolve_mode_dial_slot(payload)
    payload["mode_dial_slot"] = slot
    if slot and 1 <= slot <= 5:
        rules = normalize_reactive_rules((cfg or {}).get("reactive_led_palette"))
        spec = rules.get(f"mode_dial_{slot}") or {}
        rgb = spec.get("rgb") or (0, 7, 0)
        payload["mode_dial_rgb"] = [int(rgb[0]), int(rgb[1]), int(rgb[2])]
    else:
        payload["mode_dial_rgb"] = None


def cli_control_leds(spec, *, dry_run=False):
    """Headless RAM-only LED control: 'off', 'factory', 'idle', or '<ids>:<r>,<g>,<b>[:<mode>]'."""
    from port.led import (
        LED_MODES,
        build_led_test_report,
        normalize_reactive_rules,
        pack_led_entry,
        parse_led_ids,
        restore_factory_leds_from_nvram,
        send_ram_leds_to_hardware,
    )

    raw = str(spec or "").strip()
    low = raw.lower()
    effective_dry = bool(dry_run) or (os.environ.get("VKB_FLIGHTDECK_NO_LIVE_HID") == "1")
    if low == "factory":
        hw_res = (
            {"devices_updated": 0, "devices": [], "restored": {}}
            if effective_dry
            else restore_factory_leds_from_nvram()
        )
        return {"ok": True, "ram_only": True, "action": "factory", "dry_run": bool(dry_run), **hw_res}

    if low in ("off", "stealth"):
        ids = [0, 1, 2, 10, 11]
        rgb = (0, 0, 0)
        mode_name = "off"
        action = "off"
    elif low == "idle":
        cfg_now = load_config()
        ids = parse_led_ids(cfg_now.get("settings", {}).get("reactive_led_ids"), default=(0, 10))
        rules = normalize_reactive_rules(cfg_now.get("reactive_led_palette"))
        idle = rules.get("idle") or {"rgb": (0, 1, 4), "mode": "constant"}
        rgb = tuple(int(c) for c in idle.get("rgb", (0, 1, 4)))
        mode_name = str(idle.get("mode", "constant"))
        action = "idle"
    elif ":" in raw:
        parts = raw.split(":")
        if len(parts) not in (2, 3):
            raise ValueError("Invalid --leds spec. Use 'off', 'factory', 'idle', or '<ids>:<r>,<g>,<b>[:<mode>]'")
        ids = parse_led_ids(parts[0], default=())
        if not ids:
            raise ValueError(f"No valid LED IDs in {parts[0]!r}")
        rgb_parts = [p.strip() for p in parts[1].split(",")]
        if len(rgb_parts) != 3:
            raise ValueError("RGB must have 3 comma-separated ints 0..7 (e.g. '7,0,0')")
        try:
            rgb = tuple(max(0, min(7, int(p))) for p in rgb_parts)
        except ValueError as exc:
            raise ValueError("RGB channels must be integers 0..7") from exc
        mode_name = parts[2].strip().lower() if len(parts) == 3 and parts[2].strip() else "constant"
        if mode_name not in LED_MODES:
            raise ValueError(f"Unknown LED mode {mode_name!r}; expected one of: {', '.join(LED_MODES)}")
        action = "set"
    else:
        raise ValueError(
            f"Unknown --leds spec {raw!r}. Use 'off', 'factory', 'idle', or '<ids>:<r>,<g>,<b>[:<mode>]'"
        )

    lm = LED_MODES[mode_name]
    entries = [pack_led_entry(lid, rgb[0], rgb[1], rgb[2], color_mode=0, led_mode=lm) for lid in ids]
    rep = build_led_test_report(entries, report_id=0x59, report_size=129, nonce=(0x11, 0x22))
    crc = rep[3] | (rep[4] << 8)
    hw_res = {"devices_updated": 0, "devices": []} if effective_dry else send_ram_leds_to_hardware(entries)
    return {
        "ok": True,
        "ram_only": True,
        "action": action,
        "led_ids": ids,
        "rgb": list(rgb),
        "mode": mode_name,
        "crc_hex": f"0x{crc:04x}",
        "dry_run": bool(dry_run),
        "devices_updated": int(hw_res.get("devices_updated", 0)),
        "devices": list(hw_res.get("devices", [])),
    }


def cli_switch_profile(name):
    """Load saved profile `name` and apply it as the active config (triggers bridge hot-reload)."""
    safe = safe_profile_name(name)
    avail = list_profiles()
    if safe not in avail:
        raise FileNotFoundError(f"Profile {name!r} not found. Available: {', '.join(avail) if avail else '(none)'}")
    cfg = load_profile(safe)
    save_config(cfg, reason=f"cli-switch:{safe}")
    settings = cfg.get("settings") or {}
    return {
        "ok": True,
        "profile": safe,
        "game": str(settings.get("game") or "ac8"),
        "output_mode": str(settings.get("output_mode") or "xbox"),
        "config_path": CONFIG_PATH,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="VKB FlightDeck unified configurator & hardware protocol bench."
    )
    ap.add_argument("--host", default="127.0.0.1", help="bind address (default 127.0.0.1)")
    ap.add_argument("--port", type=int, default=47892, help="TCP port (default 47892; 0 = ephemeral)")
    ap.add_argument("--no-open", action="store_true", help="do not launch browser/app window")
    ap.add_argument("--hw-mode", choices=("mock", "hardware", "replay"), default="mock",
                    help="initial mode for the Hardware Bench tab (default mock)")
    ap.add_argument("--smoke-ui", action="store_true",
                    help="run headless HTTP smoke test against an ephemeral mock server and exit")
    ap.add_argument("--status", action="store_true",
                    help="print current FlightDeck status (bridge, game, mode, profiles) and exit")
    ap.add_argument("--list-profiles", action="store_true",
                    help="list saved FlightDeck profile names and exit")
    ap.add_argument("--switch-profile", metavar="NAME",
                    help="headlessly activate a saved profile (triggers live bridge hot-reload) and exit")
    ap.add_argument("--leds", metavar="SPEC",
                    help="RAM-only LED control: 'off', 'factory', 'idle', or '<ids>:<r>,<g>,<b>[:<mode>]' (zero flash writes)")
    ap.add_argument("--leds-dry-run", action="store_true",
                    help="preview --leds frame without sending USB HID reports")
    ap.add_argument("--backup-nvram-zip", metavar="OUT_ZIP",
                    help="read-only 4096 B raw + decrypted NVRAM backup ZIP of all connected VKB controllers")
    ap.add_argument("--dry-run", action="store_true",
                    help="dry-run mode for --backup-nvram-zip without touching USB HID")
    ap.add_argument("--json", action="store_true",
                    help="emit machine-readable JSON for --status, --list-profiles, --switch-profile, --leds, or --backup-nvram-zip")
    args = ap.parse_args(argv)

    if args.backup_nvram_zip is not None:
        hw_st = HwWebState(HwConfig(), mode="mock")
        default_name, zbytes = hw_st.backup_all_controllers_zip(dry_run=bool(args.dry_run))
        out_path = args.backup_nvram_zip.strip() or default_name
        if os.path.isdir(out_path):
            out_path = os.path.join(out_path, default_name)
        parent = os.path.dirname(os.path.abspath(out_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        tmp_out = out_path + ".tmp"
        with open(tmp_out, "wb") as fh:
            fh.write(zbytes)
        os.replace(tmp_out, out_path)
        import io as _io
        import zipfile as _zf
        with _zf.ZipFile(_io.BytesIO(zbytes), "r") as zf:
            man = json.loads(zf.read("manifest.json").decode("utf-8"))
        res = {
            "ok": True,
            "path": os.path.abspath(out_path),
            "bytes": len(zbytes),
            "controllers": man.get("controllers", []),
            "dry_run": bool(man.get("dry_run", False)),
        }
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"Saved NVRAM backup ZIP: {res['path']} ({res['bytes']} B, {len(res['controllers'])} controller(s))")
        return 0

    if args.leds is not None:
        try:
            res = cli_control_leds(args.leds, dry_run=args.leds_dry_run)
        except ValueError as exc:
            if args.json:
                print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
            else:
                print(f"Error: {exc}", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            dry_tag = " [dry-run]" if res.get("dry_run") else ""
            print(f"LEDs ({res['action']}{dry_tag}): updated {res.get('devices_updated', 0)} controller(s)")
        return 0

    if args.list_profiles:
        names = list_profiles()
        if args.json:
            print(json.dumps({"profiles": names, "count": len(names)}, indent=2))
        else:
            if not names:
                print("(no saved profiles)")
            else:
                for n in names:
                    print(n)
        return 0

    if args.switch_profile is not None:
        try:
            res = cli_switch_profile(args.switch_profile)
        except (FileNotFoundError, ValueError) as exc:
            if args.json:
                print(json.dumps({"ok": False, "error": str(exc)}, indent=2))
            else:
                print(f"Error: {exc}", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"Switched active profile to '{res['profile']}' (game={res['game']}, mode={res['output_mode']})")
        return 0

    if args.status:
        st = cli_get_status(args.host, args.port)
        if args.json:
            print(json.dumps(st, indent=2))
        else:
            srv_lbl = f"Running ({st['server_url']})" if st["server_running"] else "Stopped"
            br_lbl = "Running" if st["bridge_running"] else "Stopped"
            if st["paused"]:
                br_lbl += " (PAUSED)"
            print(f"VKB FlightDeck v{st['version']} (build {st['build_id']})")
            print(f"  Server:   {srv_lbl}")
            print(f"  Bridge:   {br_lbl}")
            print(f"  Game:     {st['game']} | Output: {st['output_mode']}")
            print(f"  Hardware: stick={st['stick_model']}, throttle={st['throttle_model']}")
            print(f"  Coverage: {st['coverage_pct']}% buttons bound | {st['essential_missing']} essential action(s) missing")
            print(f"  Profiles: {st['profile_count']} saved")
        return 0

    if args.smoke_ui:
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            hw_st = HwWebState(
                HwConfig(),
                mode="mock",
                captures_dir=os.path.join(td, "captures"),
                backups_dir=os.path.join(td, "backups"),
            )
            srv = create_server("127.0.0.1", 0, hw_state=hw_st)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            base = f"http://127.0.0.1:{srv.server_address[1]}"
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            try:
                for route, needle in (
                    ("/", b"VKB FlightDeck"),
                    ("/hud", b"Telemetry HUD"),
                    ("/hardware", b"led-preview-btn"),
                    ("/api/meta", APP_VERSION.encode("utf-8")),
                    ("/api/diagnostics", b"checks"),
                    ("/api/setup/status", b"udev_command"),
                    ("/api/kneeboard.svg", b"<svg"),
                    ("/api/kneeboard-diagram.svg", b"<svg"),
                    ("/api/kneeboard-diagram.svg?side=stick&layer=shift", b"Shift Layer"),
                    ("/api/kneeboard-diagram.svg?theme=light", b"Light (Ink-Saver)"),
                    ("/api/audit", b"overall_coverage_pct"),
                    ("/api/steam/discover", b"installed_sims"),
                    ("/api/sim-telemetry/dcs-lua", b"LuaExportAfterNextFrame"),
                    ("/api/sim-telemetry/msfs-bridge", b"SimConnect"),
                    ("/api/diagnostics/bundle", b"PK\x03\x04"),
                    ("/api/migration/export", b"PK\x03\x04"),
                    ("/api/library", b"ac7-8-ace-detents"),
                    ("/api/snapshots", b"snapshots"),
                ):
                    with op.open(base + route, timeout=5) as resp:
                        body = resp.read()
                        assert resp.status == 200, f"{route} returned {resp.status}"
                        assert needle in body, f"{route} missing {needle!r}"
            finally:
                srv.shutdown()
                srv.server_close()
                t.join(timeout=2)
        print("SMOKE_UI_OK")
        return 0

    if args.port != 0:
        existing = _running_instance_meta(args.host, args.port)
        if existing is not None:
            url = f"http://{args.host}:{args.port}/"
            if existing.get("build_id") == APP_BUILD_ID:
                print(f"VKB FlightDeck already running at {url}")
                if not args.no_open:
                    open_app_window(url)
                return 0
            print(f"Replacing older VKB FlightDeck instance at {url} ...")
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            try:
                req = urllib.request.Request(f"http://{args.host}:{args.port}/api/quit", method="POST", data=b"")
                opener.open(req, timeout=1.0).read()
            except Exception:
                pass
            for _ in range(25):
                time.sleep(0.1)
                if _running_instance_meta(args.host, args.port) is None:
                    break

    threading.Thread(target=telemetry_listener, daemon=True).start()
    threading.Thread(target=input_listener, daemon=True).start()

    data_dir = _data_dir()
    caps_dir = os.path.join(data_dir, "captures")
    baks_dir = os.path.join(data_dir, "backups")
    os.makedirs(caps_dir, exist_ok=True)
    os.makedirs(baks_dir, exist_ok=True)

    hw_state = HwWebState(
        HwConfig(),
        mode=args.hw_mode,
        captures_dir=caps_dir,
        backups_dir=baks_dir,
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
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    sys.exit(main())
