#!/usr/bin/env python3
"""
VKB Gladiator EVO R + S-TECS Modern Throttle Mini -> Virtual Controller Bridge
for Ace Combat 8: Wings of Theve (Linux / Proton).

Output Modes:
  - "xbox"         : Virtual Microsoft X-Box 360 pad + Virtual Keyboard (uinput)
  - "thrustmaster" : Virtual Thrustmaster T.Flight Hotas 4 via /dev/uhid (true analog yaw & throttle)

Features:
  - Hot-reloads ~/.config/vkb-ac8-hotas/bindings.json
  - Hardware Pause/Resume combo (hold STECS B1+B2 for 1s) + ~/.config/vkb-ac8-hotas/paused
  - Optional exclusive device grab (hides raw VKB devices from Proton/Steam)
  - Independent Deadzone, Expo curve, Twist threshold, Throttle center/deadband, Smart High-G
  - Auto-reconnects if VKB USB devices are unplugged/replugged
  - Streams live telemetry to 127.0.0.1:47891 for the Configurator
"""

import argparse
from collections import deque
import json
import math
import os
import selectors
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time
import wave
import evdev
from evdev import ecodes, AbsInfo, UInput

VKB_VENDOR = 0x231D
VIRTUAL_HOTAS_PID = 0xF001


def _is_virtual_flightdeck_device(vendor: int, product: int, name: str = "") -> bool:
    return int(product or 0) == VIRTUAL_HOTAS_PID or "flightdeck" in (name or "").lower()
STICK_PIDS = {0x0200, 0x0201, 0x0126, 0x0127, 0x0116, 0x0117, 0x0112, 0x0113, 0x0114, 0x0115}  # Gladiator EVO / Gunfighter / SCG / MCG
LEFT_STICK_PIDS = {0x0201}  # Gladiator EVO SCG Left / Omni Throttle
THROTTLE_PIDS = {0x012B, 0x012C, 0x012D, 0x012E, 0x012F, 0x0130, 0x0131, 0x0132, 0x0133}  # STECS / THQ / SEM
PEDAL_PIDS = {0x011E, 0x011F}  # VKB T-Rudder Mk.IV / Mk.V
SLOTS = ("stick", "throttle", "aux")

BTN_BASE = ecodes.BTN_JOYSTICK  # 288 -> Button 1
CONFIG_DIR = os.path.expanduser("~/.config/vkb-ac8-hotas")
CONFIG_PATH = os.path.join(CONFIG_DIR, "bindings.json")
PAUSE_PATH = os.path.join(CONFIG_DIR, "paused")
TELEMETRY_ADDR = ("127.0.0.1", 47891)

# T.Flight Hotas 4 HID Report Descriptor (4 axes, 1 hat, 12 buttons)
TM_HOTAS4_RDESC = bytes([
    0x05, 0x01,        # Usage Page (Generic Desktop)
    0x09, 0x04,        # Usage (Joystick)
    0xA1, 0x01,        # Collection (Application)
    0x05, 0x02,        #   Usage Page (Simulation Controls)
    0x09, 0xBB,        #   Usage (Throttle)
    0x15, 0x00,        #   Logical Minimum (0)
    0x26, 0xFF, 0x00,  #   Logical Maximum (255)
    0x75, 0x08,        #   Report Size (8)
    0x95, 0x01,        #   Report Count (1)
    0x81, 0x02,        #   Input (Data,Var,Abs)
    0x05, 0x01,        #   Usage Page (Generic Desktop)
    0x09, 0x30,        #   Usage (X)
    0x09, 0x31,        #   Usage (Y)
    0x09, 0x35,        #   Usage (Rz - Twist/Rudder)
    0x15, 0x00,        #   Logical Minimum (0)
    0x26, 0xFF, 0x00,  #   Logical Maximum (255)
    0x75, 0x08,        #   Report Size (8)
    0x95, 0x03,        #   Report Count (3)
    0x81, 0x02,        #   Input (Data,Var,Abs)
    0x09, 0x39,        #   Usage (Hat switch)
    0x15, 0x00,        #   Logical Minimum (0)
    0x25, 0x07,        #   Logical Maximum (7)
    0x35, 0x00,        #   Physical Minimum (0)
    0x46, 0x3B, 0x01,  #   Physical Maximum (315)
    0x65, 0x14,        #   Unit (Eng Rot:Angular Pos)
    0x75, 0x04,        #   Report Size (4)
    0x95, 0x01,        #   Report Count (1)
    0x81, 0x42,        #   Input (Data,Var,Abs,Null)
    0x75, 0x04,        #   Report Size (4) - padding
    0x95, 0x01,        #   Report Count (1)
    0x81, 0x03,        #   Input (Const,Var,Abs)
    0x05, 0x09,        #   Usage Page (Button)
    0x19, 0x01,        #   Usage Minimum (1)
    0x29, 0x0C,        #   Usage Maximum (12)
    0x15, 0x00,        #   Logical Minimum (0)
    0x25, 0x01,        #   Logical Maximum (1)
    0x75, 0x01,        #   Report Size (1)
    0x95, 0x0C,        #   Report Count (12)
    0x81, 0x02,        #   Input (Data,Var,Abs)
    0x75, 0x04,        #   Report Size (4) - padding
    0x95, 0x01,        #   Report Count (1)
    0x81, 0x03,        #   Input (Const,Var,Abs)
    0xC0,              # End Collection
])

DEFAULT_SETTINGS = {
    "game": "ac8",
    "output_mode": "xbox",
    "stick_model": "gladiator_scg_rh",
    "throttle_model": "stecs_mini",
    "aux_model": "none",
    "grab": False,
    "auto_switch": False,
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
}

DEFAULT_WATCHERS = {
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
    "axis_cal": {},
    "axis_curves": {},
    "game_watchers": dict(DEFAULT_WATCHERS),
    "macros": {},
    "tempo": {s: {} for s in SLOTS},
    "throttle_detents": json.loads(json.dumps(DEFAULT_THROTTLE_DETENTS)),
    "mode_dial": json.loads(json.dumps(DEFAULT_MODE_DIAL)),
}

ACTION_TO_KEY = {
    "A": ecodes.BTN_A,
    "B": ecodes.BTN_B,
    "X": ecodes.BTN_X,
    "Y": ecodes.BTN_Y,
    "LB": ecodes.BTN_TL,
    "RB": ecodes.BTN_TR,
    "L3": ecodes.BTN_THUMBL,
    "R3": ecodes.BTN_THUMBR,
    "BACK": ecodes.BTN_SELECT,
    "START": ecodes.BTN_START,
}

KEY_TO_NAME = {v: k for k, v in ACTION_TO_KEY.items()}

KB_ACTION_TO_KEY = {
    "KB_ENTER": ecodes.KEY_ENTER,
    "KB_ESC": ecodes.KEY_ESC,
    "KB_SPACE": ecodes.KEY_SPACE,
    "KB_UP": ecodes.KEY_UP,
    "KB_DOWN": ecodes.KEY_DOWN,
    "KB_LEFT": ecodes.KEY_LEFT,
    "KB_RIGHT": ecodes.KEY_RIGHT,
    "KB_TAB": ecodes.KEY_TAB,
    "KB_F12": ecodes.KEY_F12,
    "KB_M": ecodes.KEY_M,
    "KB_F": ecodes.KEY_F,
    "KB_C": ecodes.KEY_C,
    "KB_A": ecodes.KEY_A,
    "KB_D": ecodes.KEY_D,
    "KB_W": ecodes.KEY_W,
    "KB_S": ecodes.KEY_S,
    "KB_Q": ecodes.KEY_Q,
    "KB_E": ecodes.KEY_E,
    "KB_R": ecodes.KEY_R,
    "KB_LCTRL": ecodes.KEY_LEFTCTRL,
    "KB_LSHIFT": ecodes.KEY_LEFTSHIFT,
    "KB_PLUS": ecodes.KEY_EQUAL,
    "KB_MINUS": ecodes.KEY_MINUS,
    "KB_KP_PLUS": ecodes.KEY_KPPLUS,
    "KB_KP_MINUS": ecodes.KEY_KPMINUS,
    "KB_LBRACE": ecodes.KEY_LEFTBRACE,
    "KB_RBRACE": ecodes.KEY_RIGHTBRACE,
    "KB_PGUP": ecodes.KEY_PAGEUP,
    "KB_PGDN": ecodes.KEY_PAGEDOWN,
    "KB_COMMA": ecodes.KEY_COMMA,
    "KB_DOT": ecodes.KEY_DOT,
    "KB_G": ecodes.KEY_G,
    "KB_T": ecodes.KEY_T,
    "KB_Z": ecodes.KEY_Z,
    "KB_X": ecodes.KEY_X,
    "KB_1": ecodes.KEY_1,
    "KB_2": ecodes.KEY_2,
    "KB_3": ecodes.KEY_3,
    "KB_4": ecodes.KEY_4,
}

STEP_AXIS_ROLES = {
    "STEP_WHEEL": ("WHEEL_UP", "WHEEL_DOWN"),
    "STEP_ZOOM": ("KB_KP_PLUS", "KB_KP_MINUS"),
    "STEP_RADAR": ("KB_RBRACE", "KB_LBRACE"),
    "STEP_TRIM": ("KB_PGUP", "KB_PGDN"),
}

MOUSE_ACTION_TO_KEY = {
    "MOUSE_LEFT": ecodes.BTN_LEFT,
    "MOUSE_RIGHT": ecodes.BTN_RIGHT,
    "MOUSE_MIDDLE": ecodes.BTN_MIDDLE,
}


def compute_mouse_rel_step(vx: float, vy: float, speed: float = 14.0, dt: float = 0.02, rem_x: float = 0.0, rem_y: float = 0.0):
    """Integrate normalized pointer velocity [-1..1] into integer REL_X/REL_Y pixels + remainders."""
    clamped_dt = max(0.0, min(0.05, float(dt)))
    scale = (max(4.0, min(32.0, float(speed))) / 0.02) * clamped_dt
    fx = float(vx) * scale + float(rem_x)
    fy = float(vy) * scale + float(rem_y)
    dx = int(round(fx))
    dy = int(round(fy))
    return dx, dy, fx - dx, fy - dy


TRIM_ACTIONS = {
    "TRIM_PITCH_UP": ("pitch", 1.0),
    "TRIM_PITCH_DOWN": ("pitch", -1.0),
    "TRIM_ROLL_LEFT": ("roll", -1.0),
    "TRIM_ROLL_RIGHT": ("roll", 1.0),
    "TRIM_YAW_LEFT": ("yaw", -1.0),
    "TRIM_YAW_RIGHT": ("yaw", 1.0),
    "TRIM_RESET": ("reset", 0.0),
}


def apply_trim_offset(val: int, trim_norm: float) -> int:
    """Apply normalized trim offset [-0.5..0.5] to signed 16-bit axis value."""
    shifted = int(val) + int(round(float(trim_norm) * 32767.0))
    return max(-32768, min(32767, shifted))


def parse_opentrack_packet(data: bytes) -> tuple[float, float, float, float, float, float] | None:
    """Unpack OpenTrack 6DoF UDP packet (<6d: x, y, z, yaw, pitch, roll)."""
    if not isinstance(data, (bytes, bytearray)) or len(data) < 48:
        return None
    try:
        vals = struct.unpack_from("<6d", data, 0)
    except struct.error:
        return None
    if not all(math.isfinite(v) for v in vals):
        return None
    return vals  # type: ignore[return-value]


def opentrack_to_norm(
    yaw_deg: float,
    pitch_deg: float,
    yaw_scale: float = 45.0,
    pitch_scale: float = 35.0,
) -> tuple[float, float]:
    """Map OpenTrack yaw/pitch angles (degrees) into normalized [-1.0..1.0]."""
    ys = max(5.0, float(yaw_scale))
    ps = max(5.0, float(pitch_scale))
    nx = max(-1.0, min(1.0, float(yaw_deg) / ys))
    ny = max(-1.0, min(1.0, -float(pitch_deg) / ps))
    return nx, ny

TM_ACTION_TO_BTN = {
    "A": 0, "B": 1, "X": 2, "Y": 3, "LB": 4, "RB": 5,
    "BACK": 6, "START": 7, "L3": 8, "R3": 9, "FLARES": 10, "HIGH_G": 11,
}

# Combined Virtual HOTAS mode: 32 buttons (B1..B16 on BTN_JOYSTICK..+15, B17..B32 on BTN_TRIGGER_HAPPY1..+15)
HOTAS_BTN_CODES = [BTN_BASE + i for i in range(16)] + [ecodes.BTN_TRIGGER_HAPPY1 + i for i in range(16)]
HOTAS_CODE_TO_NAME = {code: f"B{idx + 1}" for idx, code in enumerate(HOTAS_BTN_CODES)}
HOTAS_ACTION_TO_KEY = {
    "A": HOTAS_BTN_CODES[0],
    "B": HOTAS_BTN_CODES[1],
    "X": HOTAS_BTN_CODES[2],
    "Y": HOTAS_BTN_CODES[3],
    "LB": HOTAS_BTN_CODES[4],
    "RB": HOTAS_BTN_CODES[5],
    "BACK": HOTAS_BTN_CODES[6],
    "START": HOTAS_BTN_CODES[7],
    "L3": HOTAS_BTN_CODES[8],
    "R3": HOTAS_BTN_CODES[9],
    "FLARES": HOTAS_BTN_CODES[10],
    "HIGH_G": HOTAS_BTN_CODES[11],
    "LT": HOTAS_BTN_CODES[12],
    "RT": HOTAS_BTN_CODES[13],
}
for _i, _code in enumerate(HOTAS_BTN_CODES):
    HOTAS_ACTION_TO_KEY[f"JOY_{_i + 1}"] = _code

CUE_SPECS = {
    "detent": [(880.0, 0.045)],
    "dial": [(660.0, 0.042), (880.0, 0.052)],
    "shift_on": [(740.0, 0.040)],
    "shift_off": [(520.0, 0.040)],
    "pause": [(440.0, 0.052), (330.0, 0.062)],
    "resume": [(330.0, 0.040), (550.0, 0.052)],
    "ministick": [(980.0, 0.045)],
    "trim": [(720.0, 0.025)],
}

AUDIO_THEMES = {
    "subtle": {
        "gain": 0.14,
        "cues": {
            "detent": [(600.0, 0.028)],
            "dial": [(520.0, 0.025), (660.0, 0.030)],
            "shift_on": [(580.0, 0.025)],
            "shift_off": [(440.0, 0.025)],
            "pause": [(390.0, 0.035), (300.0, 0.040)],
            "resume": [(320.0, 0.030), (460.0, 0.035)],
            "ministick": [(700.0, 0.026)],
            "trim": [(540.0, 0.018)],
        },
    },
    "fighter": {"gain": 0.22, "cues": CUE_SPECS},
    "scifi": {
        "gain": 0.20,
        "cues": {
            "detent": [(523.25, 0.030), (1046.5, 0.040)],
            "dial": [(440.0, 0.032), (659.25, 0.032), (880.0, 0.045)],
            "shift_on": [(587.33, 0.030), (880.0, 0.038)],
            "shift_off": [(880.0, 0.030), (587.33, 0.038)],
            "pause": [(523.25, 0.045), (392.0, 0.045), (261.63, 0.060)],
            "resume": [(261.63, 0.035), (392.0, 0.035), (523.25, 0.050)],
            "ministick": [(783.99, 0.030), (1174.66, 0.038)],
            "trim": [(659.25, 0.020), (783.99, 0.022)],
        },
    },
}


def _ensure_cue_wav(kind: str, theme: str = "fighter", custom_map: dict | None = None) -> str | None:
    """Resolve a custom .wav path or synthesize/cache a themed mono 22050 Hz WAV cue."""
    if isinstance(custom_map, dict):
        custom_path = str(custom_map.get(kind) or "").strip()
        if custom_path and os.path.isfile(os.path.expanduser(custom_path)):
            return os.path.expanduser(custom_path)
    tname = str(theme or "fighter").strip().lower()
    if tname not in AUDIO_THEMES:
        tname = "fighter"
    tdata = AUDIO_THEMES[tname]
    spec = tdata["cues"].get(kind) or CUE_SPECS.get(kind)
    if not spec:
        return None
    gain = float(tdata["gain"])
    cue_dir = os.path.join(tempfile.gettempdir(), "vkb-fd-cues")
    path = os.path.join(cue_dir, f"{tname}_{kind}.wav")
    if os.path.exists(path) and os.path.getsize(path) > 44:
        return path
    try:
        os.makedirs(cue_dir, exist_ok=True)
        sr = 22050
        samples = bytearray()
        for freq, dur in spec:
            n = max(1, int(sr * dur))
            fade = max(1, int(sr * 0.008))
            for i in range(n):
                env = 1.0
                if i < fade:
                    env = i / float(fade)
                elif i > n - fade:
                    env = (n - i) / float(fade)
                val = int(round(math.sin(2.0 * math.pi * freq * (i / float(sr))) * gain * env * 32767))
                samples.extend(struct.pack("<h", max(-32768, min(32767, val))))
        tmp = path + ".tmp"
        with wave.open(tmp, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(bytes(samples))
        os.replace(tmp, path)
        return path
    except OSError:
        return None


def evaluate_axis_bands(norm: float, bands: list[dict]) -> list[tuple[int, dict]]:
    """Return active (index, band) pairs whose [min, max] range includes norm [0..1]."""
    nv = max(0.0, min(1.0, float(norm)))
    out = []
    for idx, b in enumerate(bands or []):
        if not isinstance(b, dict) or not b.get("enabled", True):
            continue
        act = str(b.get("action") or "").strip()
        if not act or act == "NONE":
            continue
        try:
            lo = float(b.get("min", 0.0))
            hi = float(b.get("max", 1.0))
        except (TypeError, ValueError):
            continue
        if lo > hi:
            lo, hi = hi, lo
        if lo <= nv <= hi:
            out.append((idx, b))
    return out


def step_button_ramp(cur: float, direction: int, rate: float, dt: float) -> float:
    """Integrate a button-controlled virtual axis ramp [0..1]."""
    spd = max(0.05, min(2.0, float(rate)))
    return max(0.0, min(1.0, float(cur) + float(direction) * spd * max(0.0, min(0.1, float(dt)))))


def compute_hands_off_deadzone(samples, lo: int, hi: int, *, centered: bool = True) -> dict:
    """Compute recommended deadzone & calibrated center from a hands-off rest sample window."""
    vals = [float(v) for v in (samples or [])]
    if not vals:
        return {"peak_to_peak_pct": 0.0, "center_drift_pct": 0.0, "recommended_dz": 0.02, "suggested_center": None}
    span = max(1.0, float(hi - lo))
    p2p_frac = (max(vals) - min(vals)) / span
    avg = sum(vals) / len(vals)
    mid = (float(lo) + float(hi)) / 2.0
    drift_frac = (abs(avg - mid) / (span / 2.0)) if centered else 0.0
    dz_raw = p2p_frac * 2.5 + (drift_frac * 0.5 if drift_frac <= 0.05 else 0.0)
    rec_dz = round(max(0.02, min(0.15, dz_raw)), 2)
    return {
        "peak_to_peak_pct": round(p2p_frac * 100.0, 2),
        "center_drift_pct": round(drift_frac * 100.0, 2),
        "recommended_dz": rec_dz,
        "suggested_center": int(round(avg)) if centered else None,
    }


def compute_axis_profiler_stats(samples, lo: int, hi: int) -> dict:
    """Compute polling rate (Hz), raw span, detrended sensor jitter %, and suggested deadzone."""
    if not samples:
        return {"hz": 0.0, "span": 0, "jitter_pct": 0.0, "recommended_deadzone": 0.02, "recent": []}
    pts = list(samples)
    ts_list = [float(t) for t, _v in pts]
    vals = [float(v) for _t, v in pts]
    n = len(vals)
    span_range = max(1.0, float(hi - lo))
    vmin, vmax = min(vals), max(vals)
    raw_span = vmax - vmin

    # OLS linear detrending over time so intentional constant-velocity lever travel is not counted as jitter
    t_mean = sum(ts_list) / n
    v_mean = sum(vals) / n
    t_var = sum((t - t_mean) ** 2 for t in ts_list)
    slope = (sum((ts_list[i] - t_mean) * (vals[i] - v_mean) for i in range(n)) / t_var) if t_var > 1e-9 else 0.0
    residuals = [vals[i] - (v_mean + slope * (ts_list[i] - t_mean)) for i in range(n)]
    ols_stddev = math.sqrt(sum(r * r for r in residuals) / n)
    ols_span = max(residuals) - min(residuals) if residuals else 0.0

    # Second-difference high-pass noise estimator (insensitive to smooth curved acceleration too)
    if n >= 3:
        d2 = [(vals[i] - 2.0 * vals[i - 1] + vals[i - 2]) / math.sqrt(6.0) for i in range(2, n)]
        diff2_rms = math.sqrt(sum(x * x for x in d2) / len(d2))
        noise_rms = min(ols_stddev, diff2_rms)
    else:
        noise_rms = ols_stddev

    eff_noise_span = min(ols_span, 4.0 * noise_rms)
    jitter_pct = round((noise_rms / span_range) * 100.0, 3)
    rec_dz = max(0.01, min(0.15, round((eff_noise_span / span_range) * 1.5, 3)))

    hz = 0.0
    if n >= 2:
        dt = ts_list[-1] - ts_list[0]
        if dt > 1e-4:
            hz = round(min(2000.0, (n - 1) / dt), 1)
    recent = [round((v - float(lo)) / span_range, 4) for v in vals[-32:]]
    return {
        "hz": hz,
        "span": int(round(raw_span)),
        "jitter_pct": jitter_pct,
        "recommended_deadzone": rec_dz,
        "recent": recent,
    }


RAMP_ACTIONS = {
    "RAMP_1_INC": (1, 1),
    "RAMP_1_DEC": (1, -1),
    "RAMP_1_RESET": (1, 0),
    "RAMP_2_INC": (2, 1),
    "RAMP_2_DEC": (2, -1),
    "RAMP_2_RESET": (2, 0),
}


def compute_split_throttle(norm_l: float, norm_r: float, mode: str = "combined"):
    """Compute (main_norm, right_norm, diff_yaw) for STECS split-lever throttle modes."""
    nl = max(0.0, min(1.0, float(norm_l)))
    nr = max(0.0, min(1.0, float(norm_r)))
    m = str(mode or "combined").strip().lower()
    if m in ("independent", "right_aux"):
        return nl, nr, 0.0
    if m == "diff_yaw":
        avg = (nl + nr) / 2.0
        diff = nl - nr
        if abs(diff) <= 0.06:
            yaw = 0.0
        else:
            sign = 1.0 if diff > 0 else -1.0
            yaw = max(-1.0, min(1.0, sign * (abs(diff) - 0.06) / 0.94))
        return avg, avg, yaw
    avg = (nl + nr) / 2.0
    return avg, avg, 0.0


def btn_num(code: int) -> int:
    if code >= ecodes.BTN_TRIGGER_HAPPY1:
        return 17 + (code - ecodes.BTN_TRIGGER_HAPPY1)
    return 1 + (code - BTN_BASE)


def load_or_create_config():
    os.makedirs(CONFIG_DIR, exist_ok=True)
    if not os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        return json.loads(json.dumps(DEFAULT_CONFIG))
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)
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
    if "axis_cal" not in cfg or not isinstance(cfg["axis_cal"], dict):
        cfg["axis_cal"] = {}
    if "axis_curves" not in cfg or not isinstance(cfg["axis_curves"], dict):
        cfg["axis_curves"] = {}
    if "game_watchers" not in cfg or not isinstance(cfg["game_watchers"], dict):
        cfg["game_watchers"] = dict(DEFAULT_WATCHERS)
    else:
        for k, v in DEFAULT_WATCHERS.items():
            cfg["game_watchers"].setdefault(k, v)
    if "macros" not in cfg or not isinstance(cfg["macros"], dict):
        cfg["macros"] = {}
    if "tempo" not in cfg or not isinstance(cfg["tempo"], dict):
        cfg["tempo"] = {s: {} for s in SLOTS}
    else:
        for slot in SLOTS:
            cfg["tempo"].setdefault(slot, {})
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
    return cfg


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


def parse_game_watcher_entry(val) -> dict:
    """Normalize a game_watchers value (legacy profile string or action dict)."""
    if isinstance(val, dict):
        led_mode = str(val.get("led_mode") or "").strip().lower()
        if led_mode not in ("", "reactive", "stealth", "factory"):
            led_mode = ""
        return {
            "profile": str(val.get("profile") or "").strip(),
            "detent_preset": str(val.get("detent_preset") or "").strip(),
            "led_mode": led_mode,
        }
    return {
        "profile": str(val or "").strip(),
        "detent_preset": "",
        "led_mode": "",
    }


def match_game_watcher_action(cmdlines, watchers):
    """Return (pattern, action_dict) for the first matching running process cmdline."""
    if not watchers:
        return None
    for pattern, raw_val in watchers.items():
        pat = (pattern or "").strip().lower()
        act = parse_game_watcher_entry(raw_val)
        if not pat or not (act["profile"] or act["detent_preset"] or act["led_mode"]):
            continue
        for cmd in cmdlines:
            if pat in cmd.lower():
                return pattern, act
    return None


def match_game_watcher(cmdlines, watchers):
    """Return (pattern, profile_name) for the first matching running process cmdline."""
    if not watchers:
        return None
    for pattern, raw_val in watchers.items():
        pat = (pattern or "").strip().lower()
        act = parse_game_watcher_entry(raw_val)
        pname = act["profile"]
        if not pat or not pname:
            continue
        for cmd in cmdlines:
            if pat in cmd.lower():
                return pattern, pname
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
    """Map a VKB HID device into 'stick', 'throttle', or 'aux' (or None if not VKB / full)."""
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

    # Sticks: right-hand / Gunfighter / Gladiator EVO, plus HOSAS left stick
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


def find_vkb_devices():
    candidates = []
    for path in evdev.list_devices():
        try:
            dev = evdev.InputDevice(path)
        except Exception:
            continue
        if dev.info.vendor == VKB_VENDOR and not _is_virtual_flightdeck_device(
            dev.info.vendor, dev.info.product, dev.name
        ):
            candidates.append(dev)
        else:
            dev.close()

    candidates.sort(key=_vkb_sort_key)
    slots = {"stick": None, "throttle": None, "aux": None}
    for dev in candidates:
        slot = classify_vkb_device(
            dev.info.vendor,
            dev.info.product,
            dev.name,
            have_stick=slots["stick"] is not None,
            have_throttle=slots["throttle"] is not None,
            have_aux=slots["aux"] is not None,
        )
        if slot and slots[slot] is None:
            slots[slot] = dev
        else:
            dev.close()
    return slots["stick"], slots["throttle"], slots["aux"]


def eval_curve_points(mag: float, points) -> float:
    """Piecewise-linear evaluation of custom curve control points in [0, 1] x [0, 1]."""
    m = max(0.0, min(1.0, float(mag)))
    pts = []
    for p in (points or []):
        try:
            x, y = float(p[0]), float(p[1])
        except (TypeError, ValueError, IndexError):
            continue
        pts.append((max(0.0, min(1.0, x)), max(0.0, min(1.0, y))))
    if not pts:
        return m
    pts.sort(key=lambda pair: pair[0])
    if pts[0][0] > 0.0:
        pts.insert(0, (0.0, 0.0))
    if pts[-1][0] < 1.0:
        pts.append((1.0, pts[-1][1]))
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if m <= x1:
            if x1 <= x0:
                return y1
            t = (m - x0) / (x1 - x0)
            return y0 + t * (y1 - y0)
    return pts[-1][1]


def resolve_detent_preset(preset_key: str, cfg: dict | None = None):
    key = str(preset_key or "").strip()
    if not key:
        return None
    custom = ((cfg or {}).get("throttle_detents") or {}).get("presets") or {}
    if isinstance(custom, dict) and key in custom and isinstance(custom[key], dict):
        return custom[key]
    return DEFAULT_DETENT_PRESETS.get(key)


def evaluate_throttle_detents(norm: float, detents_cfg: dict | None):
    """Evaluate software throttle detents on normalized [0.0, 1.0] position.

    Returns (shaped_norm, active_zones[(idx, zone_dict)], idle_cutoff_bool).
    """
    n = max(0.0, min(1.0, float(norm)))
    if not isinstance(detents_cfg, dict) or not detents_cfg.get("enabled"):
        return n, [], False
    zones = detents_cfg.get("zones") or []
    shaped = n
    active_zones = []
    idle_cutoff = False
    for idx, z in enumerate(zones):
        if not isinstance(z, dict):
            continue
        try:
            pos = max(0.0, min(1.0, float(z.get("pos", 0.5))))
        except (TypeError, ValueError):
            continue
        try:
            width = max(0.0, min(0.25, float(z.get("width", 0.04))))
        except (TypeError, ValueError):
            width = 0.04
        mode = str(z.get("mode", "in")).strip().lower()
        raw_snap = z.get("snap", None)
        snap = None
        if raw_snap is not None and raw_snap != "":
            try:
                snap = max(0.0, min(1.0, float(raw_snap)))
            except (TypeError, ValueError):
                snap = None
        half = width / 2.0
        active = False
        if mode == "below":
            active = n <= pos
            if active and snap is not None:
                shaped = snap
                if snap <= 0.001:
                    idle_cutoff = True
        elif mode == "above":
            active = n >= pos
            if snap is not None and (pos - width) <= n < pos:
                shaped = snap
        else:
            active = abs(n - pos) <= half
            if active and snap is not None:
                shaped = snap
        if active:
            active_zones.append((idx, z))
    return max(0.0, min(1.0, shaped)), active_zones, idle_cutoff


def compute_axis_step_delta(val: int, lo: int, hi: int, steps: int = 24, prev_bucket=None):
    """Quantize an analog axis into discrete step buckets and return (bucket, clamped_delta)."""
    if hi <= lo:
        return (0 if prev_bucket is None else prev_bucket), 0
    s = max(8, min(64, int(steps)))
    norm = max(0.0, min(1.0, (val - lo) / float(hi - lo)))
    bucket = int(round(norm * s))
    if prev_bucket is None:
        return bucket, 0
    delta = bucket - prev_bucket
    if delta > 4:
        delta = 4
    elif delta < -4:
        delta = -4
    return bucket, delta


def apply_ema_smooth(prev: float | None, val: float, smoothing: float) -> float:
    """Apply exponential moving average smoothing (0.0 = off, up to 0.85)."""
    s = max(0.0, min(0.85, float(smoothing or 0.0)))
    if prev is None or s <= 0.0:
        return float(val)
    alpha = 1.0 - s
    return float(prev) + alpha * (float(val) - float(prev))


def scale_axis_centered(
    val: int,
    min_v: int,
    max_v: int,
    deadzone: float = 0.04,
    expo: float = 1.0,
    center_v=None,
    saturation: float = 1.0,
    points=None,
    neg_expo=None,
    neg_saturation=None,
) -> int:
    if max_v <= min_v:
        return 0
    mid = float(center_v) if (center_v is not None and min_v < float(center_v) < max_v) else (min_v + max_v) / 2.0
    if val >= mid:
        span = max(1e-6, max_v - mid)
        norm = min(1.0, (val - mid) / span)
    else:
        span = max(1e-6, mid - min_v)
        norm = max(-1.0, (val - mid) / span)
    if abs(norm) < deadzone:
        return 0
    sign = 1.0 if norm > 0 else -1.0
    eff_expo = float(neg_expo) if (norm < 0 and neg_expo is not None) else float(expo)
    eff_sat = float(neg_saturation) if (norm < 0 and neg_saturation is not None) else float(saturation)
    mag = (abs(norm) - deadzone) / max(1e-6, 1.0 - deadzone)
    mag = max(0.0, min(1.0, mag))
    if points:
        mag = eval_curve_points(mag, points)
    elif eff_expo != 1.0:
        mag = math.pow(mag, max(0.5, min(3.0, eff_expo)))
    sat = max(0.2, min(1.0, eff_sat))
    return int(round(sign * mag * sat * 32767))


class UhidThrustmaster:
    """Virtual Thrustmaster T.Flight Hotas 4 via /dev/uhid."""
    UHID_CREATE2 = 11
    UHID_DESTROY = 1
    UHID_INPUT2 = 12

    def __init__(self):
        self.fd = os.open("/dev/uhid", os.O_RDWR | os.O_NONBLOCK)
        name = b"Thrustmaster T.Flight Hotas 4".ljust(128, b"\x00")
        phys = b"vkb-ac8-uhid".ljust(64, b"\x00")
        uniq = b"".ljust(64, b"\x00")
        rdesc = TM_HOTAS4_RDESC.ljust(4096, b"\x00")
        pkt = struct.pack(
            "<I128s64s64sHHIIII4096s",
            self.UHID_CREATE2,
            name, phys, uniq,
            len(TM_HOTAS4_RDESC), 3, 0x044F, 0xB67B, 0x0110, 0,
            rdesc,
        )
        os.write(self.fd, pkt)
        self.throttle = 128
        self.x = 128
        self.y = 128
        self.rz = 128
        self.hat_x = 0
        self.hat_y = 0
        self.buttons = 0

    def _hat_nibble(self):
        table = {
            (0, -1): 0, (1, -1): 1, (1, 0): 2, (1, 1): 3,
            (0, 1): 4, (-1, 1): 5, (-1, 0): 6, (-1, -1): 7,
        }
        return table.get((self.hat_x, self.hat_y), 8)

    def send(self):
        hat_and_b0_3 = (self._hat_nibble() & 0x0F) | ((self.buttons & 0x0F) << 4)
        b4_11 = (self.buttons >> 4) & 0xFF
        report = bytes([self.throttle, self.x, self.y, self.rz, hat_and_b0_3, b4_11])
        pkt = struct.pack("<IH", self.UHID_INPUT2, len(report)) + report.ljust(4096, b"\x00")
        try:
            os.write(self.fd, pkt)
        except OSError:
            pass

    def close(self):
        try:
            os.write(self.fd, struct.pack("<I", self.UHID_DESTROY))
        except OSError:
            pass
        try:
            os.close(self.fd)
        except OSError:
            pass


class AC8HotasBridge:
    def __init__(self, debug: bool = False):
        self.debug = debug
        self.stick = None
        self.throttle = None
        self.grabbed = False
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        self.cap = {
            ecodes.EV_KEY: [
                ecodes.BTN_A, ecodes.BTN_B, ecodes.BTN_X, ecodes.BTN_Y,
                ecodes.BTN_TL, ecodes.BTN_TR, ecodes.BTN_SELECT, ecodes.BTN_START,
                ecodes.BTN_MODE, ecodes.BTN_THUMBL, ecodes.BTN_THUMBR,
            ],
            ecodes.EV_ABS: [
                (ecodes.ABS_X, AbsInfo(0, -32768, 32767, 16, 128, 0)),
                (ecodes.ABS_Y, AbsInfo(0, -32768, 32767, 16, 128, 0)),
                (ecodes.ABS_Z, AbsInfo(0, 0, 255, 0, 0, 0)),
                (ecodes.ABS_RX, AbsInfo(0, -32768, 32767, 16, 128, 0)),
                (ecodes.ABS_RY, AbsInfo(0, -32768, 32767, 16, 128, 0)),
                (ecodes.ABS_RZ, AbsInfo(0, 0, 255, 0, 0, 0)),
                (ecodes.ABS_HAT0X, AbsInfo(0, -1, 1, 0, 0, 0)),
                (ecodes.ABS_HAT0Y, AbsInfo(0, -1, 1, 0, 0, 0)),
            ],
        }

        self.kb_cap = {ecodes.EV_KEY: list(KB_ACTION_TO_KEY.values())}
        self.hotas_cap = {
            ecodes.EV_KEY: list(HOTAS_BTN_CODES),
            ecodes.EV_ABS: [
                (ecodes.ABS_X, AbsInfo(0, -32768, 32767, 16, 128, 0)),
                (ecodes.ABS_Y, AbsInfo(0, -32768, 32767, 16, 128, 0)),
                (ecodes.ABS_Z, AbsInfo(0, 0, 32767, 0, 0, 0)),
                (ecodes.ABS_RX, AbsInfo(0, -32768, 32767, 16, 128, 0)),
                (ecodes.ABS_RY, AbsInfo(0, -32768, 32767, 16, 128, 0)),
                (ecodes.ABS_RZ, AbsInfo(0, -32768, 32767, 16, 128, 0)),
                (ecodes.ABS_THROTTLE, AbsInfo(0, 0, 32767, 0, 0, 0)),
                (ecodes.ABS_RUDDER, AbsInfo(0, 0, 32767, 0, 0, 0)),
                (ecodes.ABS_HAT0X, AbsInfo(0, -1, 1, 0, 0, 0)),
                (ecodes.ABS_HAT0Y, AbsInfo(0, -1, 1, 0, 0, 0)),
            ],
        }
        self.mouse_cap = {
            ecodes.EV_REL: [ecodes.REL_X, ecodes.REL_Y, ecodes.REL_WHEEL],
            ecodes.EV_KEY: [ecodes.BTN_LEFT, ecodes.BTN_RIGHT, ecodes.BTN_MIDDLE],
        }

        self.stick = None
        self.throttle = None
        self.aux = None
        self.ui = None
        self.kb = None
        self.mouse = None
        self.tm = None
        self._axis_step_pos = {}
        self.output_mode = "xbox"
        self.paused = os.path.exists(PAUSE_PATH)

        self.throttle_x = 0
        self.throttle_y = 0
        self.throttle_axes = {}
        self.stick_ly_norm = 0.0
        self.high_g_held = False
        self.lt_btn_held = False
        self.rt_btn_held = False
        self.shift_held = False
        self._active_detent_zones = {}
        self._detent_lt_held = False
        self._detent_rt_held = False
        self._detent_high_g_held = False
        self.active_detent_names = []
        self.throttle_norm = 0.0
        self.active_mode_dial = ""
        self.a1_mode = "analog"
        self.a1_hat_mode = False
        self._a1_hat_x = 0
        self._a1_hat_y = 0
        self._mouse_vx = 0.0
        self._mouse_vy = 0.0
        self._last_mouse_tick = 0.0
        self._mouse_rem_x = 0.0
        self._mouse_rem_y = 0.0
        self.trim = {"pitch": 0.0, "roll": 0.0, "yaw": 0.0}
        self._last_raw_axes = {"LX": 0, "LY": 0, "YAW": 0}
        self._active_axis_bands = {}
        self._ramp_values = {1: 0.5, 2: 0.5}
        self._ramp_dirs = {1: 0, 2: 0}
        self._last_ramp_tick = 0.0
        self._ot_sock = None
        self._ot_port = None
        self._reactive_led = None
        try:
            from port.led import ReactiveLedController
            self._reactive_led = ReactiveLedController()
        except Exception:
            self._reactive_led = None
        self._sim_telem = None
        try:
            from port.sim_telemetry import SimTelemetryReader
            self._sim_telem = SimTelemetryReader()
        except Exception:
            self._sim_telem = None
        self.sim_telemetry = {"sim": "", "connected": False}
        self._prof_samples = {}
        self._prof_event_ts = deque(maxlen=128)
        self._last_detent_notify = {}
        self._ema_state = {}
        self.twist_calibrated_center = False
        self.config_mtime = 0.0
        self.config = {}

        self.combo_start = None
        self.combo_fired = False
        self._tempo_state = {}
        self._macro_queue = []

        self.ts = 0
        self.last_device = None
        self.last_button = None
        self.device_names = {s: "" for s in SLOTS}
        self.detected_models = {s: "" for s in SLOTS}
        self.active_auto_profile = ""
        self._last_watch_check = 0.0
        self.held_btns = {s: [] for s in SLOTS}
        self.held_hat = {s: [] for s in SLOTS}
        self.axis_ranges = {s: {} for s in SLOTS}
        self.axis_baseline = {s: {} for s in SLOTS}
        self.axes_active = {s: {} for s in SLOTS}
        self.axes_raw = {s: {} for s in SLOTS}
        self.xbox_out = {"lx": 0, "ly": 0, "rx": 0, "ry": 0, "lt": 0, "rt": 0, "buttons": [], "dpad": [0, 0]}
        self.hosas_out = {"strafe_x": 0, "strafe_y": 0, "strafe_z": 0}
        self._strafe_keys = {}

        self.reload_config()
        if not self.paused:
            self._create_ui()

    def _create_ui(self):
        mode = self.config.get("settings", {}).get("output_mode", "xbox")
        want_tm = mode == "thrustmaster"
        want_hotas = mode == "hotas"
        if want_tm:
            if self.tm is None:
                try:
                    self.tm = UhidThrustmaster()
                    self.output_mode = "thrustmaster"
                except OSError as e:
                    print(f"UHID Thrustmaster unavailable ({e}), falling back to Xbox 360 mode", file=sys.stderr)
                    want_tm = False

        if want_hotas:
            self.output_mode = "hotas"
            if self.ui is None:
                self.ui = UInput(
                    self.hotas_cap,
                    name="VKB FlightDeck Combined HOTAS",
                    vendor=0x231D,
                    product=0xF001,
                    version=0x0110,
                )
        elif not want_tm:
            self.output_mode = "xbox"
            if self.ui is None:
                self.ui = UInput(
                    self.cap,
                    name="Microsoft X-Box 360 pad",
                    vendor=0x045E,
                    product=0x028E,
                    version=0x0110,
                )

        if self.kb is None:
            try:
                self.kb = UInput(self.kb_cap, name="VKB AC8 Virtual Keyboard")
            except OSError:
                self.kb = None

        if self.mouse is None:
            try:
                self.mouse = UInput(self.mouse_cap, name="VKB FlightDeck Virtual Wheel")
            except OSError:
                self.mouse = None

    def _close_ui(self):
        for dev_attr in ("ui", "kb", "mouse", "tm"):
            obj = getattr(self, dev_attr)
            if obj is not None:
                try:
                    obj.close()
                except Exception:
                    pass
                setattr(self, dev_attr, None)

    def _release_all(self):
        self.high_g_held = False
        self.lt_btn_held = False
        self.rt_btn_held = False
        self.shift_held = False
        self._detent_lt_held = False
        self._detent_rt_held = False
        self._detent_high_g_held = False
        if getattr(self, "_active_detent_zones", None):
            self._active_detent_zones.clear()
        self.active_detent_names = []
        if self.ui is not None:
            key_list = HOTAS_BTN_CODES if self.output_mode == "hotas" else (
                list(ACTION_TO_KEY.values()) + [ecodes.BTN_THUMBL, ecodes.BTN_THUMBR]
            )
            for code in key_list:
                self.ui.write(ecodes.EV_KEY, code, 0)
            abs_list = (
                ecodes.ABS_X, ecodes.ABS_Y, ecodes.ABS_RX, ecodes.ABS_RY,
                ecodes.ABS_Z, ecodes.ABS_RZ, ecodes.ABS_HAT0X, ecodes.ABS_HAT0Y,
            )
            if self.output_mode == "hotas":
                abs_list = abs_list + (ecodes.ABS_THROTTLE, ecodes.ABS_RUDDER)
            for code in abs_list:
                self.ui.write(ecodes.EV_ABS, code, 0)
            self.ui.syn()
        if self.kb is not None:
            for code in KB_ACTION_TO_KEY.values():
                self.kb.write(ecodes.EV_KEY, code, 0)
            self.kb.syn()
        if self.tm is not None:
            self.tm.buttons = 0
            self.tm.x = self.tm.y = self.tm.rz = 128
            self.tm.hat_x = self.tm.hat_y = 0
            self.tm.send()
        self.xbox_out = {"lx": 0, "ly": 0, "rx": 0, "ry": 0, "lt": 0, "rt": 0, "buttons": [], "dpad": [0, 0]}

    def _set_grab(self, want_grab: bool):
        if want_grab == self.grabbed:
            return
        for dev in (self.stick, self.throttle, self.aux):
            if dev is None:
                continue
            try:
                if want_grab:
                    dev.grab()
                else:
                    dev.ungrab()
            except OSError as e:
                if self.debug:
                    print(f"grab({want_grab}) failed on {dev.path}: {e}", file=sys.stderr)
        self.grabbed = want_grab

    def reload_config(self):
        try:
            old_mode = self.config.get("settings", {}).get("output_mode", "xbox") if self.config else "xbox"
            self.config = load_or_create_config()
            self.config_mtime = os.path.getmtime(CONFIG_PATH)
            self.throttle_axes.clear()
            if hasattr(self, "_axis_step_pos"):
                self._axis_step_pos.clear()
            init_mode = str(self.config.get("settings", {}).get("a1_ministick_mode", "analog"))
            self.a1_mode = init_mode if init_mode in ("analog", "hat", "mouse") else "analog"
            self.a1_hat_mode = (self.a1_mode == "hat")
            self._a1_hat_x = 0
            self._a1_hat_y = 0
            self._mouse_vx = 0.0
            self._mouse_vy = 0.0
            self._mouse_rem_x = 0.0
            self._mouse_rem_y = 0.0
            self._release_all()
            new_mode = self.config.get("settings", {}).get("output_mode", "xbox")
            if new_mode != old_mode and not self.paused:
                self._close_ui()
                self._create_ui()
            want_grab = bool(self.config.get("settings", {}).get("grab", False)) and not self.paused
            self._set_grab(want_grab)
        except Exception as e:
            print(f"Failed to load config: {e}", file=sys.stderr)
            if not self.config:
                self.config = DEFAULT_CONFIG

    def check_reload(self):
        try:
            mtime = os.path.getmtime(CONFIG_PATH)
            if mtime > self.config_mtime:
                self.reload_config()
                print("Reloaded bindings.json")
        except OSError:
            pass

    def _toggle_pause_file(self):
        os.makedirs(CONFIG_DIR, exist_ok=True)
        if os.path.exists(PAUSE_PATH):
            os.remove(PAUSE_PATH)
        else:
            with open(PAUSE_PATH, "w", encoding="utf-8") as f:
                f.write("1")

    def check_pause(self):
        if "1" in self.held_btns["throttle"] and "2" in self.held_btns["throttle"]:
            if self.combo_start is None:
                self.combo_start = time.monotonic()
            elif not self.combo_fired and time.monotonic() - self.combo_start >= 1.0:
                self.combo_fired = True
                self._toggle_pause_file()
        else:
            self.combo_start = None
            self.combo_fired = False

        now_paused = os.path.exists(PAUSE_PATH)
        if now_paused != self.paused:
            self.paused = now_paused
            if self.paused:
                self._set_grab(False)
                self._release_all()
                self._close_ui()
                print("Virtual Pad PAUSED (removed)")
                self._notify_osd("VKB FlightDeck", "Virtual pad PAUSED", kind="pause")
                self._play_cue("pause")
            else:
                self._create_ui()
                want_grab = bool(self.config.get("settings", {}).get("grab", False))
                self._set_grab(want_grab)
                print("Virtual Pad RESUMED")
                self._notify_osd("VKB FlightDeck", "Virtual pad RESUMED", kind="dial")
                self._play_cue("dial")
            self.emit_telemetry()

    def _notify_osd(self, title: str, body: str, kind: str = "info"):
        if getattr(self, "_suppress_side_effects", False):
            return
        settings = (getattr(self, "config", None) or {}).get("settings", DEFAULT_SETTINGS)
        if not settings.get("osd_notifications", True):
            return
        cmd = None
        if shutil.which("notify-send"):
            cmd = [
                "notify-send",
                "-a", "VKB FlightDeck",
                "-t", "1800",
                "-h", "string:x-canonical-private-synchronous:vkb-flightdeck",
                str(title),
                str(body),
            ]
        elif shutil.which("gdbus"):
            cmd = [
                "gdbus", "call", "--session",
                "--dest", "org.freedesktop.Notifications",
                "--object-path", "/org/freedesktop/Notifications",
                "--method", "org.freedesktop.Notifications.Notify",
                "VKB FlightDeck", "0", "input-gaming",
                str(title), str(body), "[]", "{}", "1800",
            ]
        if not cmd:
            return
        try:
            subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError:
            pass

    def _play_cue(self, kind: str):
        if getattr(self, "_suppress_side_effects", False):
            return
        settings = (getattr(self, "config", None) or {}).get("settings", DEFAULT_SETTINGS)
        if not settings.get("audio_cues", False):
            return
        wav_path = _ensure_cue_wav(
            kind,
            theme=str(settings.get("audio_theme", "fighter")),
            custom_map=settings.get("custom_audio_cues"),
        )
        if not wav_path:
            return
        for player in ("pw-play", "paplay", "aplay"):
            exe = shutil.which(player)
            if not exe:
                continue
            cmd = [exe, "-q", wav_path] if player == "aplay" else [exe, wav_path]
            try:
                subprocess.Popen(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
            except OSError:
                pass
            return

    def emit_telemetry(self):
        now = time.monotonic()
        axes_out = {s: {} for s in SLOTS}
        for s in SLOTS:
            expired = [k for k, v in self.axes_active[s].items() if v["exp"] < now]
            for k in expired:
                del self.axes_active[s][k]
            axes_out[s] = {k: v["pct"] for k, v in self.axes_active[s].items()}

        payload = {
            "bridge_running": True,
            "output_mode": self.output_mode,
            "paused": self.paused,
            "grabbed": self.grabbed,
            "shift_held": self.shift_held,
            "devices": self.device_names,
            "detected_models": self.detected_models,
            "active_auto_profile": self.active_auto_profile,
            "active_mode_dial": getattr(self, "active_mode_dial", ""),
            "a1_mode": getattr(self, "a1_mode", "hat" if getattr(self, "a1_hat_mode", False) else "analog"),
            "a1_hat_mode": bool(getattr(self, "a1_hat_mode", False)),
            "throttle_norm": round(getattr(self, "throttle_norm", 0.0), 4),
            "active_detents": list(getattr(self, "active_detent_names", [])),
            "device": self.last_device,
            "button": self.last_button,
            "ts": self.ts,
            "held": self.held_btns,
            "hat": self.held_hat,
            "axes_active": axes_out,
            "axes_raw": self.axes_raw,
            "xbox": self.xbox_out,
            "hosas": getattr(self, "hosas_out", {"strafe_x": 0, "strafe_y": 0, "strafe_z": 0}),
            "trim": dict(getattr(self, "trim", {"pitch": 0.0, "roll": 0.0, "yaw": 0.0})),
            "sim_telemetry": dict(getattr(self, "sim_telemetry", {"sim": "", "connected": False})),
            "profiler": self._build_profiler_payload(now),
        }
        try:
            self.sock.sendto(json.dumps(payload).encode("utf-8"), TELEMETRY_ADDR)
        except OSError:
            pass
        self._update_reactive_leds()

    def _build_profiler_payload(self, now: float | None = None) -> dict:
        t = time.monotonic() if now is None else float(now)
        ts_q = getattr(self, "_prof_event_ts", None)
        overall_hz = 0.0
        if ts_q:
            recent = [x for x in ts_q if (t - x) <= 1.0]
            if len(recent) >= 2:
                dt = recent[-1] - recent[0]
                if dt > 1e-4:
                    overall_hz = round(min(2000.0, (len(recent) - 1) / dt), 1)
        axes_stats = {}
        ps = getattr(self, "_prof_samples", None) or {}
        for key, dq in ps.items():
            side, ax = key.split(":", 1)
            lo, hi = self._axis_range(side, ax, default=(0, 4095))
            axes_stats[key] = compute_axis_profiler_stats(dq, lo, hi)
        return {"hz": overall_hz, "axes": axes_stats}

    def _update_reactive_leds(self, now: float | None = None):
        ctrl = getattr(self, "_reactive_led", None)
        if ctrl is None:
            return
        if getattr(self, "_suppress_side_effects", False) and getattr(ctrl, "_link", None) is None:
            return
        settings = (getattr(self, "config", None) or {}).get("settings", DEFAULT_SETTINGS)
        enabled = bool(settings.get("reactive_leds", False))
        stealth_off = bool(settings.get("led_stealth_off", False))
        led_id = int(settings.get("reactive_led_id", 10))
        led_ids = settings.get("reactive_led_ids") if "reactive_led_ids" in settings else None
        palette = (getattr(self, "config", None) or {}).get("reactive_led_palette") or None
        state = {
            "paused": bool(getattr(self, "paused", False)),
            "shift_held": bool(getattr(self, "shift_held", False)),
            "active_detents": list(getattr(self, "active_detent_names", [])),
            "a1_mode": getattr(self, "a1_mode", "hat" if getattr(self, "a1_hat_mode", False) else "analog"),
            "a1_hat_mode": bool(getattr(self, "a1_hat_mode", False)),
            "active_mode_dial": getattr(self, "active_mode_dial", ""),
            "held": dict(getattr(self, "held_btns", {})),
            "sim_telemetry": dict(getattr(self, "sim_telemetry", {})),
        }
        try:
            ctrl.update(
                state,
                enabled=enabled,
                led_id=led_id,
                led_ids=led_ids,
                per_device_leds=bool(settings.get("per_device_leds", False)),
                stick_led_ids=settings.get("stick_led_ids", "10"),
                throttle_led_ids=settings.get("throttle_led_ids", "0, 2"),
                stecs_dial_led_sync=bool(settings.get("stecs_dial_led_sync", True)),
                stecs_dial_led_id=int(settings.get("stecs_dial_led_id", 2)),
                stealth_off=stealth_off,
                rules=palette,
                now=now,
            )
        except Exception:
            pass

    def _poll_opentrack(self, now: float | None = None):
        settings = (getattr(self, "config", None) or {}).get("settings", DEFAULT_SETTINGS)
        enabled = bool(settings.get("opentrack_enabled", False))
        port = max(1024, min(65535, int(settings.get("opentrack_port", 4242))))
        sock = getattr(self, "_ot_sock", None)
        if not enabled:
            if sock is not None:
                try:
                    sock.close()
                except Exception:
                    pass
                self._ot_sock = None
                self._ot_port = None
            return
        if sock is None or getattr(self, "_ot_port", None) != port:
            if sock is not None:
                try:
                    sock.close()
                except Exception:
                    pass
            try:
                ns = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                ns.setblocking(False)
                ns.bind(("127.0.0.1", port))
                self._ot_sock = ns
                self._ot_port = port
                sock = ns
            except OSError:
                self._ot_sock = None
                self._ot_port = None
                return
        last_pkt = None
        for _ in range(32):
            try:
                data, _ = sock.recvfrom(256)
                last_pkt = data
            except BlockingIOError:
                break
            except OSError:
                break
        if last_pkt is None:
            return
        parsed = parse_opentrack_packet(last_pkt)
        if parsed is None:
            return
        _x, _y, _z, yaw, pitch, _roll = parsed
        nx, ny = opentrack_to_norm(
            yaw,
            pitch,
            settings.get("opentrack_yaw_scale", 45.0),
            settings.get("opentrack_pitch_scale", 35.0),
        )
        target = str(settings.get("opentrack_target", "camera")).lower()
        if target == "mouse":
            self._mouse_vx = nx
            self._mouse_vy = ny
        else:
            rx = int(round(nx * 32767.0))
            ry = int(round(ny * 32767.0))
            self._write_abs(ecodes.ABS_RX, rx)
            self._write_abs(ecodes.ABS_RY, ry)
            if self.ui is not None:
                self.ui.syn()

    def _write_key(self, code: int, val: int):
        if self.ui is not None:
            self.ui.write(ecodes.EV_KEY, code, val)
        name = (HOTAS_CODE_TO_NAME.get(code) if getattr(self, "output_mode", "xbox") == "hotas" else KEY_TO_NAME.get(code))
        if name:
            btns = self.xbox_out["buttons"]
            if val and name not in btns:
                btns.append(name)
            elif not val and name in btns:
                btns.remove(name)

    def _write_abs(self, code: int, val: int):
        if self.ui is not None:
            self.ui.write(ecodes.EV_ABS, code, val)
        if code == ecodes.ABS_X:
            self.xbox_out["lx"] = val
        elif code == ecodes.ABS_Y:
            self.xbox_out["ly"] = val
        elif code == ecodes.ABS_RX:
            self.xbox_out["rx"] = val
        elif code == ecodes.ABS_RY:
            self.xbox_out["ry"] = val
        elif code == ecodes.ABS_Z:
            self.xbox_out["lt"] = val
        elif code == ecodes.ABS_RZ:
            self.xbox_out["rt"] = val
        elif code == ecodes.ABS_HAT0X:
            self.xbox_out["dpad"][0] = val
        elif code == ecodes.ABS_HAT0Y:
            self.xbox_out["dpad"][1] = val

    def _axis_range(self, side: str, axis_name: str, default=(0, 4095)):
        ranges = getattr(self, "axis_ranges", None) or {}
        rng = ranges.get(side, {}).get(axis_name)
        if rng and rng[1] > rng[0]:
            return rng
        return default

    def _axis_cal(self, side: str, axis_name: str, default=(0, 4095)):
        lo, hi = self._axis_range(side, axis_name, default=default)
        center = None
        cfg = getattr(self, "config", None) or {}
        cal = cfg.get("axis_cal", {}).get(side, {}).get(axis_name)
        if isinstance(cal, dict):
            c_lo = cal.get("min")
            c_hi = cal.get("max")
            if isinstance(c_lo, (int, float)) and isinstance(c_hi, (int, float)) and c_hi > c_lo:
                lo, hi = int(c_lo), int(c_hi)
            c_mid = cal.get("center")
            if isinstance(c_mid, (int, float)) and lo < c_mid < hi:
                center = float(c_mid)
        return lo, hi, center

    def _axis_curve(self, role: str, default_dz: float, default_expo: float):
        curves = (getattr(self, "config", None) or {}).get("axis_curves", {})
        c = curves.get(role) if isinstance(curves, dict) else None
        if not isinstance(c, dict):
            return default_dz, default_expo, 1.0, None
        dz = max(0.0, min(0.25, float(c.get("deadzone", default_dz))))
        expo = max(0.5, min(3.0, float(c.get("expo", default_expo))))
        sat = max(0.2, min(1.0, float(c.get("saturation", 1.0))))
        raw_pts = c.get("points")
        pts = raw_pts if (isinstance(raw_pts, list) and len(raw_pts) >= 2) else None
        return dz, expo, sat, pts

    def _smooth_raw_axis(self, side: str, axis_name: str, role: str, raw_val: int) -> int:
        cfg = getattr(self, "config", None) or {}
        curves = cfg.get("axis_curves") if isinstance(cfg.get("axis_curves"), dict) else {}
        c = curves.get(role) if isinstance(curves, dict) else None
        settings = cfg.get("settings") if isinstance(cfg.get("settings"), dict) else DEFAULT_SETTINGS
        raw_sm = c.get("smoothing") if (isinstance(c, dict) and c.get("smoothing") is not None) else settings.get("axis_smoothing", 0.0)
        smoothing = max(0.0, min(0.85, float(raw_sm or 0.0)))
        if not hasattr(self, "_ema_state"):
            self._ema_state = {}
        key = (side, axis_name)
        if smoothing <= 0.0:
            self._ema_state.pop(key, None)
            return raw_val
        prev = self._ema_state.get(key)
        smoothed = apply_ema_smooth(prev, float(raw_val), smoothing)
        self._ema_state[key] = smoothed
        return int(round(smoothed))

    def _axis_asym(self, role: str):
        curves = (getattr(self, "config", None) or {}).get("axis_curves", {})
        c = curves.get(role) if isinstance(curves, dict) else None
        if not isinstance(c, dict):
            return None, None
        ne = c.get("neg_expo")
        ns = c.get("neg_saturation")
        neg_expo = max(0.5, min(3.0, float(ne))) if isinstance(ne, (int, float)) else None
        neg_sat = max(0.2, min(1.0, float(ns))) if isinstance(ns, (int, float)) else None
        return neg_expo, neg_sat

    def _ramp_cfg(self, rid: int) -> dict:
        ramps = (getattr(self, "config", None) or {}).get("button_ramps") or []
        for r in ramps:
            if isinstance(r, dict) and int(r.get("id", 0)) == rid:
                return r
        return {"id": rid, "target_axis": "AUX_SLIDER" if rid == 1 else "RY", "rate": 0.45, "default_val": 0.5}

    def _apply_ramp_output(self, rid: int):
        rcfg = self._ramp_cfg(rid)
        nv = max(0.0, min(1.0, float(getattr(self, "_ramp_values", {}).get(rid, 0.5))))
        target = str(rcfg.get("target_axis") or "AUX_SLIDER").upper()
        if target == "AUX_SLIDER":
            if getattr(self, "output_mode", "xbox") == "hotas" and self.ui is not None:
                self.ui.write(ecodes.EV_ABS, ecodes.ABS_RUDDER, int(round(nv * 32767)))
            self.xbox_out["lt"] = int(round(nv * 255))
        elif target == "RX":
            val = int(round((nv * 2.0 - 1.0) * 32767))
            self._write_abs(ecodes.ABS_RX, val)
            self.xbox_out["rx"] = val
        elif target == "RY":
            val = int(round((nv * 2.0 - 1.0) * 32767))
            self._write_abs(ecodes.ABS_RY, val)
            self.xbox_out["ry"] = val
        elif target == "THROTTLE":
            self.throttle_norm = nv
            if self.tm is not None:
                self.tm.throttle = max(0, min(255, int(round(nv * 255))))
                self.tm.send()
            elif getattr(self, "output_mode", "xbox") == "hotas" and self.ui is not None:
                self.ui.write(ecodes.EV_ABS, ecodes.ABS_Z, int(round(nv * 32767)))
            self.xbox_out["rt"] = int(round(nv * 255))
        if self.ui is not None:
            self.ui.syn()

    def _process_axis_bands(self, side: str, axis_name: str, raw_val: int, lo: int, hi: int, now: float | None = None):
        all_bands = (getattr(self, "config", None) or {}).get("axis_bands") or []
        if not all_bands or hi <= lo:
            return
        matching = [
            (idx, b) for idx, b in enumerate(all_bands)
            if isinstance(b, dict) and b.get("side") == side and b.get("axis") == axis_name
        ]
        if not matching:
            return
        norm = max(0.0, min(1.0, (raw_val - lo) / float(hi - lo)))
        if not hasattr(self, "_active_axis_bands"):
            self._active_axis_bands = {}
        active_now = {idx: b for idx, b in evaluate_axis_bands(norm, [b for _, b in matching])}
        # Remap local index back to global index
        global_active = {matching[loc][0]: b for loc, b in active_now.items()}
        for idx, _b in matching:
            was_on = self._active_axis_bands.get(idx)
            now_b = global_active.get(idx)
            if now_b and not was_on:
                act = str(now_b.get("action") or "")
                self._active_axis_bands[idx] = act
                self.apply_action(act, 1, now=now)
            elif was_on and not now_b:
                self._active_axis_bands.pop(idx, None)
                self.apply_action(was_on, 0, now=now)

    def _set_strafe_pair(self, key_id: str, val: int, neg_code: int, pos_code: int):
        if not hasattr(self, "_strafe_keys"):
            self._strafe_keys = {}
        state = 1 if val > 6500 else (-1 if val < -6500 else 0)
        prev = self._strafe_keys.get(key_id, 0)
        if state == prev:
            return
        self._strafe_keys[key_id] = state
        if self.kb is not None:
            self.kb.write(ecodes.EV_KEY, neg_code, 1 if state == -1 else 0)
            self.kb.write(ecodes.EV_KEY, pos_code, 1 if state == 1 else 0)
            self.kb.syn()

    def check_auto_switch(self):
        settings = self.config.get("settings", {})
        if not settings.get("auto_switch", False):
            return
        now = time.monotonic()
        if now - self._last_watch_check < 3.0:
            return
        self._last_watch_check = now
        watchers = self.config.get("game_watchers", {})
        if not watchers:
            return
        cmdlines = []
        try:
            for entry in os.listdir("/proc"):
                if not entry.isdigit():
                    continue
                try:
                    with open(f"/proc/{entry}/cmdline", "rb") as f:
                        raw = f.read().replace(b"\x00", b" ").decode("utf-8", errors="ignore").strip()
                    if raw:
                        cmdlines.append(raw)
                except OSError:
                    continue
        except OSError:
            return
        matched = match_game_watcher_action(cmdlines, watchers)
        if not matched:
            self.active_auto_profile = ""
            self._active_auto_watcher_key = None
            return
        pattern, act = matched
        pname = act["profile"]
        det_preset = act["detent_preset"]
        led_mode = act["led_mode"]
        wkey = (pattern, pname, det_preset, led_mode)
        if wkey == getattr(self, "_active_auto_watcher_key", None):
            return
        try:
            new_cfg = None
            if pname:
                prof_path = os.path.join(CONFIG_DIR, "profiles", f"{pname}.json")
                if os.path.exists(prof_path):
                    with open(prof_path, "r", encoding="utf-8") as f:
                        new_cfg = json.load(f)
            if new_cfg is None:
                if not det_preset and not led_mode:
                    return
                new_cfg = json.loads(json.dumps(self.config))
            new_cfg.setdefault("settings", {})["auto_switch"] = True
            if "game_watchers" not in new_cfg:
                new_cfg["game_watchers"] = dict(watchers)
            if det_preset:
                preset_obj = resolve_detent_preset(det_preset, new_cfg)
                if isinstance(preset_obj, dict):
                    td = new_cfg.setdefault("throttle_detents", {})
                    td["enabled"] = True
                    td["active_preset"] = det_preset
                    td["zones"] = json.loads(json.dumps(preset_obj.get("zones") or []))
            if led_mode == "stealth":
                new_cfg["settings"]["led_stealth_off"] = True
            elif led_mode == "reactive":
                new_cfg["settings"]["led_stealth_off"] = False
                new_cfg["settings"]["reactive_leds"] = True
            elif led_mode == "factory":
                new_cfg["settings"]["led_stealth_off"] = False
                new_cfg["settings"]["reactive_leds"] = False
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(new_cfg, f, indent=2)
            self.active_auto_profile = pname or pattern
            self._active_auto_watcher_key = wkey
            self.reload_config()
            if led_mode == "factory":
                try:
                    from port.led import restore_factory_leds_all
                    restore_factory_leds_all(dry_run=False)
                except Exception:
                    pass
            parts = [p for p in (
                f"profile='{pname}'" if pname else "",
                f"detents='{det_preset}'" if det_preset else "",
                f"leds='{led_mode}'" if led_mode else "",
            ) if p]
            print(f"Auto-switched {', '.join(parts)} (matched '{pattern}')")
        except Exception as e:
            if self.debug:
                print(f"auto_switch failed for {pattern}: {e}", file=sys.stderr)

    def _normalized_throttle(self) -> float:
        throttle_axes = getattr(self, "throttle_axes", None) or {}
        if throttle_axes:
            norms = [
                max(0.0, min(1.0, (val - lo) / float(hi - lo)))
                for (val, lo, hi) in throttle_axes.values()
                if hi > lo
            ]
            if norms:
                return sum(norms) / len(norms)
        raw = (getattr(self, "throttle_x", 0) + getattr(self, "throttle_y", 0)) / 2.0
        return max(0.0, min(1.0, raw / 4095.0))

    def _apply_detent_action(self, action: str, value: int, now: float):
        if not action or action == "NONE":
            return
        if action == "LT":
            self._detent_lt_held = bool(value)
            return
        if action == "RT":
            self._detent_rt_held = bool(value)
            return
        if action == "HIGH_G":
            self._detent_high_g_held = bool(value)
            return
        self.apply_action(action, value, now=now)

    def _release_detent_holds(self, now: float | None = None):
        t = time.monotonic() if now is None else now
        prev = getattr(self, "_active_detent_zones", None)
        if prev:
            for held_act in list(prev.values()):
                self._apply_detent_action(held_act, 0, t)
            prev.clear()
        self._detent_lt_held = False
        self._detent_rt_held = False
        self._detent_high_g_held = False
        self.active_detent_names = []

    def _process_throttle_detents(self, raw_norm: float, now: float | None = None):
        t = time.monotonic() if now is None else now
        shaped, active_list, detent_idle_cutoff = evaluate_throttle_detents(
            raw_norm, (getattr(self, "config", None) or {}).get("throttle_detents")
        )
        self.throttle_norm = max(0.0, min(1.0, float(raw_norm)))
        self.active_detent_names = [
            str(z.get("name") or f"Detent {idx + 1}") for idx, z in active_list
        ]
        if not hasattr(self, "_active_detent_zones"):
            self._active_detent_zones = {}
        if not hasattr(self, "_macro_queue"):
            self._macro_queue = []

        prev = self._active_detent_zones
        zones = ((getattr(self, "config", None) or {}).get("throttle_detents") or {}).get("zones") or []
        now_map = {idx: z for idx, z in active_list}
        entered = [idx for idx in now_map if idx not in getattr(self, "_detent_prev_indices", set())]
        exited = [idx for idx in getattr(self, "_detent_prev_indices", set()) if idx not in now_map]
        self._detent_prev_indices = set(now_map.keys())

        for idx in exited:
            held_act = prev.pop(idx, "")
            if held_act:
                self._apply_detent_action(held_act, 0, t)
            if 0 <= idx < len(zones) and isinstance(zones[idx], dict):
                z = zones[idx]
                act = str(z.get("action") or "").strip()
                trig = str(z.get("trigger") or "hold").strip().lower()
                if trig == "pulse_exit" and act and act != "NONE":
                    if act.startswith("MACRO:"):
                        self.apply_action(act, 1, now=t)
                    elif act not in ("LT", "RT", "HIGH_G"):
                        self.apply_action(act, 1, now=t)
                        self._macro_queue.append((t + 0.06, act, 0))

        for idx in entered:
            z = now_map[idx]
            zname = str(z.get("name") or f"Detent {idx + 1}")
            if not hasattr(self, "_last_detent_notify"):
                self._last_detent_notify = {}
            if t - self._last_detent_notify.get(idx, -999.0) >= 0.35:
                self._last_detent_notify[idx] = t
                self._notify_osd("Throttle Detent", zname, kind="detent")
                self._play_cue("detent")
            act = str(z.get("action") or "").strip()
            trig = str(z.get("trigger") or "hold").strip().lower()
            if not act or act == "NONE":
                continue
            if trig == "hold":
                self._apply_detent_action(act, 1, t)
                prev[idx] = act
            elif trig == "pulse_enter":
                if act.startswith("MACRO:"):
                    self.apply_action(act, 1, now=t)
                elif act not in ("LT", "RT", "HIGH_G"):
                    self.apply_action(act, 1, now=t)
                    self._macro_queue.append((t + 0.06, act, 0))

        return shaped, detent_idle_cutoff

    def _handle_mode_dial(self, side: str, bkey: str, val: int) -> bool:
        md = (getattr(self, "config", None) or {}).get("mode_dial") or {}
        if not md.get("enabled") or side != md.get("side", "throttle"):
            return False
        matched = None
        for pos in (md.get("positions") or []):
            if not isinstance(pos, dict):
                continue
            if str(pos.get("btn", "")) == bkey and pos.get("target_type") in ("profile", "detent") and pos.get("target"):
                matched = pos
                break
        if matched is None:
            return False
        if val == 1:
            slot = matched.get("slot", "?")
            ttype = matched["target_type"]
            target = str(matched["target"]).strip()
            if ttype == "detent":
                preset = resolve_detent_preset(target, self.config)
                if preset is not None:
                    self._release_detent_holds()
                    self._detent_prev_indices = set()
                    td = self.config.setdefault("throttle_detents", json.loads(json.dumps(DEFAULT_THROTTLE_DETENTS)))
                    td["enabled"] = (target != "none")
                    td["active_preset"] = target
                    td["zones"] = json.loads(json.dumps(preset.get("zones", [])))
                    try:
                        os.makedirs(CONFIG_DIR, exist_ok=True)
                        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                            json.dump(self.config, f, indent=2)
                        self.config_mtime = os.path.getmtime(CONFIG_PATH)
                    except OSError:
                        pass
                    self.active_mode_dial = f"Pos {slot}: Detent {preset.get('label', target)}"
                    self._notify_osd("STECS Mode Dial", self.active_mode_dial, kind="dial")
                    self._play_cue("dial")
                    self.update_throttle_triggers()
                    self._sync_virtual_outputs()
            elif ttype == "profile":
                prof_path = os.path.join(CONFIG_DIR, "profiles", f"{target}.json")
                if os.path.exists(prof_path):
                    try:
                        saved_md = json.loads(json.dumps(md))
                        saved_watchers = dict(self.config.get("game_watchers", {}))
                        with open(prof_path, "r", encoding="utf-8") as f:
                            new_cfg = json.load(f)
                        new_cfg["mode_dial"] = saved_md
                        if "game_watchers" not in new_cfg:
                            new_cfg["game_watchers"] = saved_watchers
                        os.makedirs(CONFIG_DIR, exist_ok=True)
                        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                            json.dump(new_cfg, f, indent=2)
                        self.reload_config()
                        self.active_mode_dial = f"Pos {slot}: Profile {target}"
                        self.active_auto_profile = target
                        self._notify_osd("STECS Mode Dial", self.active_mode_dial, kind="dial")
                        self._play_cue("dial")
                    except Exception as e:
                        if getattr(self, "debug", False):
                            print(f"mode_dial profile switch failed for {target}: {e}", file=sys.stderr)
            self.emit_telemetry()
        return True

    def update_throttle_triggers(self):
        settings = self.config.get("settings", DEFAULT_SETTINGS)
        split_mode = str(settings.get("throttle_split_mode", "combined")).strip().lower()
        t_axes = getattr(self, "throttle_axes", None) or {}

        def _axis_pair_norms():
            nl = None
            nr = None
            for (_s, ax), (v, lo, hi) in t_axes.items():
                if hi <= lo:
                    continue
                nv = max(0.0, min(1.0, (v - lo) / float(hi - lo)))
                if ax == "ABS_X":
                    nl = nv
                elif ax == "ABS_Y":
                    nr = nv
            if nl is None and nr is None:
                base = self._normalized_throttle()
                return base, base
            if nl is None:
                nl = nr
            if nr is None:
                nr = nl
            return nl, nr

        if getattr(self, "output_mode", "xbox") == "hotas":
            nl, nr = _axis_pair_norms()
            if settings.get("invert_throttle", False):
                nl, nr = 1.0 - nl, 1.0 - nr
            main_n, right_n, diff_yaw = compute_split_throttle(nl, nr, split_mode)
            main_n, _detent_cutoff = self._process_throttle_detents(main_n)
            t_dz, t_expo, t_sat, t_pts = self._axis_curve("THROTTLE", 0.0, 1.0)
            def _shape(v):
                if t_dz > 0.0:
                    v = 0.0 if v <= t_dz else min(1.0, (v - t_dz) / max(1e-6, 1.0 - t_dz))
                if t_pts:
                    v = eval_curve_points(v, t_pts)
                elif t_expo != 1.0:
                    v = math.pow(max(0.0, v), t_expo)
                return max(0.0, min(1.0, v * t_sat))
            m_out = _shape(main_n)
            r_out = _shape(right_n) if split_mode == "independent" else m_out
            z_val = int(round(m_out * 32767))
            thr_val = int(round(r_out * 32767))
            if self.ui is not None:
                self.ui.write(ecodes.EV_ABS, ecodes.ABS_Z, z_val)
                if split_mode != "right_aux":
                    self.ui.write(ecodes.EV_ABS, ecodes.ABS_THROTTLE, thr_val)
                if split_mode == "diff_yaw":
                    yaw_val = int(round(diff_yaw * 32767))
                    self.ui.write(ecodes.EV_ABS, ecodes.ABS_RZ, yaw_val)
                    self.xbox_out["rx"] = yaw_val
            self.xbox_out["rt"] = int(round(m_out * 255))
            if split_mode == "independent":
                self.xbox_out["lt"] = int(round(r_out * 255))
            return

        if self.tm is not None:
            nl, nr = _axis_pair_norms()
            if settings.get("invert_throttle", False):
                nl, nr = 1.0 - nl, 1.0 - nr
            norm, _right_n, diff_yaw = compute_split_throttle(nl, nr, split_mode)
            norm, _detent_cutoff = self._process_throttle_detents(norm)
            t_dz, t_expo, t_sat, t_pts = self._axis_curve("THROTTLE", 0.0, 1.0)
            if t_dz > 0.0:
                norm = 0.0 if norm <= t_dz else min(1.0, (norm - t_dz) / max(1e-6, 1.0 - t_dz))
            if t_pts:
                norm = eval_curve_points(norm, t_pts)
            elif t_expo != 1.0:
                norm = math.pow(max(0.0, norm), t_expo)
            norm = max(0.0, min(1.0, norm * t_sat))
            self.tm.throttle = int(round(norm * 255))
            if split_mode == "diff_yaw":
                self.tm.rz = max(0, min(255, int(round(127.5 + diff_yaw * 127.5))))
                self.xbox_out["rx"] = int(round(diff_yaw * 32767))
            self.tm.send()
            self.xbox_out["rt"] = self.tm.throttle
            return

        has_throttle_input = bool(t_axes) or getattr(self, "throttle", None) is not None
        norm = 0.0
        detent_idle_cutoff = False
        diff_yaw = 0.0
        if has_throttle_input:
            nl, nr = _axis_pair_norms()
            if settings.get("invert_throttle", False):
                nl, nr = 1.0 - nl, 1.0 - nr
            raw_norm, _right_n, diff_yaw = compute_split_throttle(nl, nr, split_mode)
            norm, detent_idle_cutoff = self._process_throttle_detents(raw_norm)
            if split_mode == "diff_yaw":
                self._write_key(ecodes.BTN_TL, 1 if diff_yaw < -0.15 else 0)
                self._write_key(ecodes.BTN_TR, 1 if diff_yaw > 0.15 else 0)

        effective_high_g = self.high_g_held or getattr(self, "_detent_high_g_held", False)
        effective_lt = self.lt_btn_held or getattr(self, "_detent_lt_held", False)
        effective_rt = self.rt_btn_held or getattr(self, "_detent_rt_held", False)

        smart_hg = bool(settings.get("smart_high_g", False)) and abs(self.stick_ly_norm) > 0.85
        if effective_high_g or (smart_hg and (self.xbox_out["lt"] > 30 or self.xbox_out["rt"] > 30)):
            self._write_abs(ecodes.ABS_Z, 255)
            self._write_abs(ecodes.ABS_RZ, 255)
            return

        lt = 255 if effective_lt else 0
        rt = 255 if effective_rt else 0

        if has_throttle_input and not effective_lt and not effective_rt:
            idle_cutoff = bool(settings.get("throttle_idle_cutoff", False)) or detent_idle_cutoff
            center = max(0.20, min(0.80, float(settings.get("throttle_center", 0.50))))
            db = max(0.02, min(0.15, float(settings.get("throttle_deadband", 0.05))))
            hi_edge = min(0.95, center + db)
            lo_edge = max(0.05, center - db)
            if norm > hi_edge:
                rt = int(round(((norm - hi_edge) / max(1e-6, 1.0 - hi_edge)) * 255))
            elif norm < lo_edge:
                if detent_idle_cutoff or (idle_cutoff and norm < 0.04):
                    lt = 0
                else:
                    low_min = 0.04 if idle_cutoff else 0.0
                    lt = int(round(((lo_edge - norm) / max(1e-6, lo_edge - low_min)) * 255))

        self._write_abs(ecodes.ABS_Z, max(0, min(255, lt)))
        self._write_abs(ecodes.ABS_RZ, max(0, min(255, rt)))

    def _sync_virtual_outputs(self):
        if self.ui is not None:
            self.ui.syn()

    def trigger_macro(self, name: str, now: float | None = None):
        macros = (getattr(self, "config", None) or {}).get("macros", {})
        spec = macros.get(name)
        if not spec:
            return
        steps = spec.get("steps", []) if isinstance(spec, dict) else (spec if isinstance(spec, list) else [])
        if not steps:
            return
        if not hasattr(self, "_macro_queue"):
            self._macro_queue = []
        t = time.monotonic() if now is None else now
        for step in steps:
            if isinstance(step, str):
                kind, act, hold_ms, delay_ms = "tap", step.strip(), 50, 60
            elif isinstance(step, dict):
                kind = str(step.get("kind", "tap")).strip().lower()
                act = str(step.get("action", "")).strip()
                hold_ms = int(step.get("hold_ms", 50))
                delay_ms = int(step.get("delay_ms", 60))
            else:
                continue
            if kind == "wait":
                t += max(0.01, delay_ms / 1000.0)
                continue
            if not act or act.startswith("MACRO:"):
                continue
            if kind == "press":
                self._macro_queue.append((t, act, 1))
                t += max(0.005, delay_ms / 1000.0)
            elif kind == "release":
                self._macro_queue.append((t, act, 0))
                t += max(0.005, delay_ms / 1000.0)
            else:
                hold_s = max(0.01, hold_ms / 1000.0)
                delay_s = max(hold_s + 0.005, delay_ms / 1000.0)
                self._macro_queue.append((t, act, 1))
                self._macro_queue.append((t + hold_s, act, 0))
                t += delay_s
        self.tick_timers(now=time.monotonic() if now is None else now)

    def tick_timers(self, now: float | None = None):
        t = time.monotonic() if now is None else now
        tstate = getattr(self, "_tempo_state", None)
        if tstate:
            fired_any = False
            for st in tstate.values():
                if not st["long_fired"] and (t - st["down_ts"]) >= st["threshold"]:
                    st["long_fired"] = True
                    if st.get("long"):
                        self.apply_action(st["long"], 1, now=t)
                        fired_any = True
            if fired_any:
                self._sync_virtual_outputs()

        mqueue = getattr(self, "_macro_queue", None)
        if mqueue:
            mqueue.sort(key=lambda item: item[0])
            ran = False
            while mqueue and mqueue[0][0] <= t:
                _due, act, val = mqueue.pop(0)
                self.apply_action(act, val, now=t)
                ran = True
            if ran:
                self._sync_virtual_outputs()

        mvx = float(getattr(self, "_mouse_vx", 0.0))
        mvy = float(getattr(self, "_mouse_vy", 0.0))
        if abs(mvx) > 0.01 or abs(mvy) > 0.01:
            last_t = float(getattr(self, "_last_mouse_tick", 0.0))
            dt = 0.02 if last_t <= 0.0 or t <= last_t else min(0.05, t - last_t)
            self._last_mouse_tick = t
            settings = (getattr(self, "config", None) or {}).get("settings", DEFAULT_SETTINGS)
            spd = float(settings.get("mouse_speed", 14))
            dx, dy, rx, ry = compute_mouse_rel_step(
                mvx, mvy, spd, dt,
                getattr(self, "_mouse_rem_x", 0.0),
                getattr(self, "_mouse_rem_y", 0.0),
            )
            self._mouse_rem_x = rx
            self._mouse_rem_y = ry
            mouse = getattr(self, "mouse", None)
            if mouse is not None and (dx != 0 or dy != 0):
                if dx != 0:
                    mouse.write(ecodes.EV_REL, ecodes.REL_X, dx)
                if dy != 0:
                    mouse.write(ecodes.EV_REL, ecodes.REL_Y, dy)
                mouse.syn()
        else:
            self._last_mouse_tick = t
            self._mouse_rem_x = 0.0
            self._mouse_rem_y = 0.0
        self._poll_opentrack(t)
        sim_reader = getattr(self, "_sim_telem", None)
        if sim_reader is not None:
            s_cfg = (getattr(self, "config", None) or {}).get("settings", DEFAULT_SETTINGS)
            try:
                self.sim_telemetry = sim_reader.poll(
                    enabled=bool(s_cfg.get("sim_telemetry_enabled", False)),
                    port=int(s_cfg.get("sim_telemetry_port", 47895)),
                    elite_path=str(s_cfg.get("elite_status_path", "")),
                    sc_log_path=str(s_cfg.get("sc_log_path", "")),
                    now=t,
                )
            except Exception:
                pass
        rdirs = getattr(self, "_ramp_dirs", None)
        if rdirs and any(v != 0 for v in rdirs.values()):
            last_rt = float(getattr(self, "_last_ramp_tick", 0.0))
            dt = 0.02 if last_rt <= 0.0 or t <= last_rt else min(0.05, t - last_rt)
            self._last_ramp_tick = t
            if not hasattr(self, "_ramp_values"):
                self._ramp_values = {1: 0.5, 2: 0.5}
            for rid, d in list(rdirs.items()):
                if d != 0:
                    rcfg = self._ramp_cfg(rid)
                    self._ramp_values[rid] = step_button_ramp(
                        self._ramp_values.get(rid, 0.5),
                        d,
                        float(rcfg.get("rate", 0.45)),
                        dt,
                    )
                    self._apply_ramp_output(rid)
        else:
            self._last_ramp_tick = t

    def apply_action(self, action: str, value: int, now: float | None = None):
        if not action or action == "NONE":
            return
        if action in RAMP_ACTIONS:
            rid, direction = RAMP_ACTIONS[action]
            if not hasattr(self, "_ramp_dirs"):
                self._ramp_dirs = {1: 0, 2: 0}
            if not hasattr(self, "_ramp_values"):
                self._ramp_values = {1: 0.5, 2: 0.5}
            if direction == 0:
                if value:
                    dval = max(0.0, min(1.0, float(self._ramp_cfg(rid).get("default_val", 0.5))))
                    self._ramp_values[rid] = dval
                    self._ramp_dirs[rid] = 0
                    self._apply_ramp_output(rid)
            else:
                self._ramp_dirs[rid] = direction if value else 0
            return
        if action in TRIM_ACTIONS:
            if value:
                if not hasattr(self, "trim"):
                    self.trim = {"pitch": 0.0, "roll": 0.0, "yaw": 0.0}
                if not hasattr(self, "_last_raw_axes"):
                    self._last_raw_axes = {"LX": 0, "LY": 0, "YAW": 0}
                settings = (getattr(self, "config", None) or {}).get("settings", DEFAULT_SETTINGS)
                step = max(0.005, min(0.15, float(settings.get("trim_step", 0.025))))
                axis_key, sgn = TRIM_ACTIONS[action]
                if axis_key == "reset":
                    self.trim = {"pitch": 0.0, "roll": 0.0, "yaw": 0.0}
                    msg = "Trim reset to neutral"
                else:
                    nxt = max(-0.5, min(0.5, self.trim.get(axis_key, 0.0) + sgn * step))
                    self.trim[axis_key] = round(nxt, 4)
                    msg = f"{axis_key.title()} Trim: {self.trim[axis_key] * 100:+.1f}%"
                lx_val = apply_trim_offset(self._last_raw_axes.get("LX", 0), self.trim["roll"])
                ly_val = apply_trim_offset(self._last_raw_axes.get("LY", 0), self.trim["pitch"])
                if self.tm is not None:
                    self.tm.x = max(0, min(255, int(round(((lx_val + 32768) / 65535.0) * 255))))
                    self.tm.y = max(0, min(255, int(round(((ly_val + 32768) / 65535.0) * 255))))
                    self.xbox_out["lx"] = lx_val
                    self.xbox_out["ly"] = ly_val
                    self.tm.send()
                elif self.ui is not None:
                    self._write_abs(ecodes.ABS_X, lx_val)
                    self._write_abs(ecodes.ABS_Y, ly_val)
                    if getattr(self, "output_mode", "xbox") == "hotas":
                        yv = apply_trim_offset(self._last_raw_axes.get("YAW", 0), self.trim["yaw"])
                        self._write_abs(ecodes.ABS_RZ, yv)
                        self.xbox_out["rx"] = yv
                    self.ui.syn()
                self._notify_osd("VKB FlightDeck Trim", msg, kind="trim")
                self.emit_telemetry()
            return
        if action.startswith("MACRO:"):
            if value:
                self.trigger_macro(action[6:], now=now)
            return
        if action == "SHIFT":
            new_shift = bool(value)
            if new_shift != self.shift_held:
                self.shift_held = new_shift
                self._play_cue("shift_on" if new_shift else "shift_off")
                if new_shift:
                    self._notify_osd("VKB FlightDeck", "Shift Layer ACTIVE", kind="shift_on")
            return
        if action == "SHIFT_TOGGLE":
            if value:
                self.shift_held = not self.shift_held
                self._play_cue("shift_on" if self.shift_held else "shift_off")
                self._notify_osd(
                    "VKB FlightDeck",
                    "Shift Layer LOCKED" if self.shift_held else "Shift Layer OFF",
                    kind="shift_on" if self.shift_held else "shift_off",
                )
                self.emit_telemetry()
            return
        if action == "TOGGLE_A1_MODE":
            if value:
                settings = (getattr(self, "config", None) or {}).get("settings", DEFAULT_SETTINGS)
                cycle_mouse = bool(settings.get("a1_cycle_mouse", True))
                cur = getattr(self, "a1_mode", "hat" if getattr(self, "a1_hat_mode", False) else "analog")
                if cycle_mouse:
                    order = ("analog", "hat", "mouse")
                    nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else "hat"
                else:
                    nxt = "analog" if cur == "hat" else "hat"
                self.a1_mode = nxt
                self.a1_hat_mode = (nxt == "hat")
                self._a1_hat_x = 0
                self._a1_hat_y = 0
                self._mouse_vx = 0.0
                self._mouse_vy = 0.0
                self._mouse_rem_x = 0.0
                self._mouse_rem_y = 0.0
                if self.tm is not None:
                    self.tm.hat_x = 0
                    self.tm.hat_y = 0
                    self.tm.send()
                elif self.ui is not None:
                    self._write_abs(ecodes.ABS_HAT0X, 0)
                    self._write_abs(ecodes.ABS_HAT0Y, 0)
                    self._write_abs(ecodes.ABS_RX, 0)
                    self._write_abs(ecodes.ABS_RY, 0)
                    self.ui.syn()
                labels = {
                    "analog": "Analog Camera Mode",
                    "hat": "POV Hat Mode",
                    "mouse": "Cockpit Mouse Cursor Mode",
                }
                self._notify_osd("Gladiator A1 Ministick", labels[nxt], kind="ministick")
                self._play_cue("ministick")
                self.emit_telemetry()
            return
        if action in MOUSE_ACTION_TO_KEY:
            mouse = getattr(self, "mouse", None)
            if mouse is not None:
                mouse.write(ecodes.EV_KEY, MOUSE_ACTION_TO_KEY[action], 1 if value else 0)
                mouse.syn()
            return
        if action in ("WHEEL_UP", "WHEEL_DOWN"):
            if value:
                self._emit_wheel(1 if action == "WHEEL_UP" else -1)
            return
        if action in KB_ACTION_TO_KEY:
            if self.kb is not None:
                self.kb.write(ecodes.EV_KEY, KB_ACTION_TO_KEY[action], 1 if value else 0)
                self.kb.syn()
            return

        if getattr(self, "output_mode", "xbox") == "hotas":
            if action == "DPAD_UP":
                self._write_abs(ecodes.ABS_HAT0Y, -1 if value else 0)
            elif action == "DPAD_DOWN":
                self._write_abs(ecodes.ABS_HAT0Y, 1 if value else 0)
            elif action == "DPAD_LEFT":
                self._write_abs(ecodes.ABS_HAT0X, -1 if value else 0)
            elif action == "DPAD_RIGHT":
                self._write_abs(ecodes.ABS_HAT0X, 1 if value else 0)
            elif action in HOTAS_ACTION_TO_KEY:
                self._write_key(HOTAS_ACTION_TO_KEY[action], 1 if value else 0)
            return

        if self.tm is not None:
            idx = TM_ACTION_TO_BTN.get(action)
            if idx is not None:
                bname = f"B{idx + 1}"
                btns = self.xbox_out["buttons"]
                if value:
                    self.tm.buttons |= (1 << idx)
                    if bname not in btns:
                        btns.append(bname)
                else:
                    self.tm.buttons &= ~(1 << idx)
                    if bname in btns:
                        btns.remove(bname)
                self.tm.send()
            elif action == "DPAD_UP":
                self.tm.hat_y = -1 if value else 0
                self.xbox_out["dpad"][1] = self.tm.hat_y
                self.tm.send()
            elif action == "DPAD_DOWN":
                self.tm.hat_y = 1 if value else 0
                self.xbox_out["dpad"][1] = self.tm.hat_y
                self.tm.send()
            elif action == "DPAD_LEFT":
                self.tm.hat_x = -1 if value else 0
                self.xbox_out["dpad"][0] = self.tm.hat_x
                self.tm.send()
            elif action == "DPAD_RIGHT":
                self.tm.hat_x = 1 if value else 0
                self.xbox_out["dpad"][0] = self.tm.hat_x
                self.tm.send()
            return

        if action == "HIGH_G":
            self.high_g_held = bool(value)
            self.update_throttle_triggers()
        elif action == "LT":
            self.lt_btn_held = bool(value)
            self.update_throttle_triggers()
        elif action == "RT":
            self.rt_btn_held = bool(value)
            self.update_throttle_triggers()
        elif action == "FLARES":
            v = 1 if value else 0
            self._write_key(ecodes.BTN_THUMBL, v)
            self._write_key(ecodes.BTN_THUMBR, v)
        elif action == "DPAD_UP":
            self._write_abs(ecodes.ABS_HAT0Y, -1 if value else 0)
        elif action == "DPAD_DOWN":
            self._write_abs(ecodes.ABS_HAT0Y, 1 if value else 0)
        elif action == "DPAD_LEFT":
            self._write_abs(ecodes.ABS_HAT0X, -1 if value else 0)
        elif action == "DPAD_RIGHT":
            self._write_abs(ecodes.ABS_HAT0X, 1 if value else 0)
        elif action in ACTION_TO_KEY:
            self._write_key(ACTION_TO_KEY[action], 1 if value else 0)

    def _emit_wheel(self, direction: int):
        mouse = getattr(self, "mouse", None)
        if mouse is None:
            return
        mouse.write(ecodes.EV_REL, ecodes.REL_WHEEL, 1 if direction > 0 else -1)
        mouse.syn()

    def _handle_step_axis(self, side: str, axis_name: str, target: str, val: int, now: float | None = None):
        settings = (getattr(self, "config", None) or {}).get("settings", DEFAULT_SETTINGS)
        lo, hi, _center = self._axis_cal(side, axis_name, default=(0, 1023))
        steps = max(8, min(64, int(settings.get("roller_steps", 24))))
        if not hasattr(self, "_axis_step_pos"):
            self._axis_step_pos = {}
        key = (side, axis_name)
        bucket, delta = compute_axis_step_delta(val, lo, hi, steps, self._axis_step_pos.get(key))
        self._axis_step_pos[key] = bucket
        if delta == 0:
            return
        if target in STEP_AXIS_ROLES:
            up_act, down_act = STEP_AXIS_ROLES[target]
        else:
            up_act = str(settings.get("roller_up_action", "WHEEL_UP"))
            down_act = str(settings.get("roller_down_action", "WHEEL_DOWN"))
        act = up_act if delta > 0 else down_act
        if not act or act == "NONE":
            return
        t = time.monotonic() if now is None else now
        if act in ("WHEEL_UP", "WHEEL_DOWN"):
            direction = 1 if act == "WHEEL_UP" else -1
            for _ in range(abs(delta)):
                self._emit_wheel(direction)
            return
        if act.startswith("MACRO:"):
            self.apply_action(act, 1, now=t)
            return
        if not hasattr(self, "_macro_queue"):
            self._macro_queue = []
        self.apply_action(act, 1, now=t)
        self._macro_queue.append((t + 0.04, act, 0))
        for i in range(1, abs(delta)):
            ts = t + i * 0.075
            self._macro_queue.append((ts, act, 1))
            self._macro_queue.append((ts + 0.04, act, 0))

    def _record_raw_event(self, side: str, ev: evdev.InputEvent):
        if ev.type == ecodes.EV_KEY and ev.value in (0, 1):
            b = str(btn_num(ev.code))
            hlist = self.held_btns[side]
            if ev.value == 1:
                if b not in hlist:
                    hlist.append(b)
                self.last_device = side
                self.last_button = b
                self.ts += 1
            else:
                if b in hlist:
                    hlist.remove(b)
        elif ev.type == ecodes.EV_ABS:
            if ev.code in (ecodes.ABS_HAT0X, ecodes.ABS_HAT0Y):
                hlist = self.held_hat[side]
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
                rng = self.axis_ranges[side].get(aname)
                if rng:
                    lo, hi = rng
                    span = hi - lo
                    self.axes_raw[side][aname] = {"val": ev.value, "min": lo, "max": hi}
                    base = self.axis_baseline[side].get(aname, ev.value)
                    if abs(ev.value - base) > span * 0.015:
                        self.axis_baseline[side][aname] = ev.value
                        pct = int(round(((ev.value - lo) / span) * 100))
                        self.axes_active[side][aname] = {"pct": pct, "exp": time.monotonic() + 0.6}

    def handle_device_event(self, side: str, ev: evdev.InputEvent, now: float | None = None):
        self._record_raw_event(side, ev)
        if self.paused:
            return

        dev_cfg = self.config.get(side, {})
        settings = self.config.get("settings", DEFAULT_SETTINGS)
        dz = float(settings.get("deadzone", 0.04))
        cam_dz = float(settings.get("cam_deadzone", 0.08))
        expo = float(settings.get("expo", 1.25))
        twist_th = float(settings.get("twist_threshold", 0.30))

        if ev.type == ecodes.EV_ABS:
            axis_name = ecodes.ABS.get(ev.code, "")
            if ev.code in (ecodes.ABS_HAT0X, ecodes.ABS_HAT0Y):
                if dev_cfg.get("hat", "DPAD") == "DPAD":
                    if self.tm is not None:
                        if ev.code == ecodes.ABS_HAT0X:
                            self.tm.hat_x = ev.value
                        else:
                            self.tm.hat_y = ev.value
                        self.tm.send()
                    elif self.ui is not None:
                        self._write_abs(ev.code, ev.value)
                        self.ui.syn()
                return

            target = dev_cfg.get("axes", {}).get(axis_name, "")
            b_lo, b_hi, _b_ctr = self._axis_cal(side, axis_name, default=(0, 4095))
            ts_ev = time.monotonic() if now is None else float(now)
            if not hasattr(self, "_prof_samples"):
                self._prof_samples = {}
            if not hasattr(self, "_prof_event_ts"):
                self._prof_event_ts = deque(maxlen=128)
            pk = f"{side}:{axis_name}"
            dq = self._prof_samples.get(pk)
            if dq is None:
                dq = deque(maxlen=64)
                self._prof_samples[pk] = dq
            dq.append((ts_ev, ev.value))
            self._prof_event_ts.append(ts_ev)
            self._process_axis_bands(side, axis_name, ev.value, b_lo, b_hi, now=now)
            if (
                target == "THROTTLE"
                and axis_name == "ABS_Y"
                and str(settings.get("throttle_split_mode", "combined")).lower() == "right_aux"
            ):
                target = str(settings.get("split_right_role", "AUX_SLIDER"))

            ev_val = ev.value
            if target in (
                "LX", "LY", "RX", "RY", "MOUSE_X", "MOUSE_Y",
                "TWIST_YAW", "RUDDER_YAW", "THROTTLE", "THROTTLE_L",
                "THROTTLE_R", "AUX_SLIDER", "STRAFE_X", "STRAFE_Y", "STRAFE_Z",
            ):
                ev_val = self._smooth_raw_axis(side, axis_name, target, ev.value)

            if target == "LX":
                lo, hi, center = self._axis_cal(side, axis_name)
                a_dz, a_expo, a_sat, a_pts = self._axis_curve("LX", dz, expo)
                n_expo, n_sat = self._axis_asym("LX")
                raw_val = scale_axis_centered(ev_val, lo, hi, a_dz, a_expo, center_v=center, saturation=a_sat, points=a_pts, neg_expo=n_expo, neg_saturation=n_sat)
                if not hasattr(self, "_last_raw_axes"):
                    self._last_raw_axes = {"LX": 0, "LY": 0, "YAW": 0}
                self._last_raw_axes["LX"] = raw_val
                val = apply_trim_offset(raw_val, getattr(self, "trim", {}).get("roll", 0.0))
                if self.tm is not None:
                    self.tm.x = max(0, min(255, int(round(((val + 32768) / 65535.0) * 255))))
                    self.xbox_out["lx"] = val
                    self.tm.send()
                else:
                    self._write_abs(ecodes.ABS_X, val)
            elif target == "LY":
                lo, hi, center = self._axis_cal(side, axis_name)
                a_dz, a_expo, a_sat, a_pts = self._axis_curve("LY", dz, expo)
                n_expo, n_sat = self._axis_asym("LY")
                raw_val = scale_axis_centered(ev_val, lo, hi, a_dz, a_expo, center_v=center, saturation=a_sat, points=a_pts, neg_expo=n_expo, neg_saturation=n_sat)
                if settings.get("invert_y", False):
                    raw_val = -raw_val if raw_val != -32768 else 32767
                if not hasattr(self, "_last_raw_axes"):
                    self._last_raw_axes = {"LX": 0, "LY": 0, "YAW": 0}
                self._last_raw_axes["LY"] = raw_val
                val = apply_trim_offset(raw_val, getattr(self, "trim", {}).get("pitch", 0.0))
                self.stick_ly_norm = val / 32767.0
                if self.tm is not None:
                    self.tm.y = max(0, min(255, int(round(((val + 32768) / 65535.0) * 255))))
                    self.xbox_out["ly"] = val
                    self.tm.send()
                else:
                    self._write_abs(ecodes.ABS_Y, val)
                    if settings.get("smart_high_g", False):
                        self.update_throttle_triggers()
            elif target == "RX":
                default_max = 1023 if side == "throttle" else 4095
                lo, hi, center = self._axis_cal(side, axis_name, default=(0, default_max))
                a_dz, a_expo, a_sat, a_pts = self._axis_curve("RX", cam_dz, 1.0)
                val = scale_axis_centered(ev_val, lo, hi, a_dz, a_expo, center_v=center, saturation=a_sat, points=a_pts)
                a1m = getattr(self, "a1_mode", "hat" if getattr(self, "a1_hat_mode", False) else "analog")
                if side == "stick" and a1m == "mouse":
                    self._mouse_vx = val / 32767.0
                elif side == "stick" and a1m == "hat":
                    hx = 1 if val > 14745 else (-1 if val < -14745 else 0)
                    if hx != getattr(self, "_a1_hat_x", 0):
                        self._a1_hat_x = hx
                        if self.tm is not None:
                            self.tm.hat_x = hx
                            self.xbox_out["dpad"][0] = hx
                            self.tm.send()
                        else:
                            self._write_abs(ecodes.ABS_HAT0X, hx)
                else:
                    self._write_abs(ecodes.ABS_RX, val)
            elif target == "RY":
                default_max = 1023 if side == "throttle" else 4095
                lo, hi, center = self._axis_cal(side, axis_name, default=(0, default_max))
                a_dz, a_expo, a_sat, a_pts = self._axis_curve("RY", cam_dz, 1.0)
                val = scale_axis_centered(ev_val, lo, hi, a_dz, a_expo, center_v=center, saturation=a_sat, points=a_pts)
                if settings.get("invert_ry", False):
                    val = -val if val != -32768 else 32767
                a1m = getattr(self, "a1_mode", "hat" if getattr(self, "a1_hat_mode", False) else "analog")
                if side == "stick" and a1m == "mouse":
                    self._mouse_vy = val / 32767.0
                elif side == "stick" and a1m == "hat":
                    hy = 1 if val > 14745 else (-1 if val < -14745 else 0)
                    if hy != getattr(self, "_a1_hat_y", 0):
                        self._a1_hat_y = hy
                        if self.tm is not None:
                            self.tm.hat_y = hy
                            self.xbox_out["dpad"][1] = hy
                            self.tm.send()
                        else:
                            self._write_abs(ecodes.ABS_HAT0Y, hy)
                else:
                    self._write_abs(ecodes.ABS_RY, val)
            elif target == "MOUSE_X":
                default_max = 1023 if side == "throttle" else 4095
                lo, hi, center = self._axis_cal(side, axis_name, default=(0, default_max))
                a_dz, a_expo, a_sat, a_pts = self._axis_curve("RX", cam_dz, 1.0)
                val = scale_axis_centered(ev_val, lo, hi, a_dz, a_expo, center_v=center, saturation=a_sat, points=a_pts)
                self._mouse_vx = val / 32767.0
            elif target == "MOUSE_Y":
                default_max = 1023 if side == "throttle" else 4095
                lo, hi, center = self._axis_cal(side, axis_name, default=(0, default_max))
                a_dz, a_expo, a_sat, a_pts = self._axis_curve("RY", cam_dz, 1.0)
                val = scale_axis_centered(ev_val, lo, hi, a_dz, a_expo, center_v=center, saturation=a_sat, points=a_pts)
                if settings.get("invert_ry", False):
                    val = -val if val != -32768 else 32767
                self._mouse_vy = val / 32767.0
            elif target == "AUX_SLIDER":
                lo, hi, _center = self._axis_cal(side, axis_name, default=(0, 4095 if side == "throttle" else 1023))
                if hi > lo:
                    nv = max(0.0, min(1.0, (ev_val - lo) / float(hi - lo)))
                    if self.output_mode == "hotas" and self.ui is not None:
                        self.ui.write(ecodes.EV_ABS, ecodes.ABS_RUDDER, int(round(nv * 32767)))
                    self.xbox_out["lt"] = int(round(nv * 255))
            elif target == "THROTTLE_L":
                lo, hi, _center = self._axis_cal(side, axis_name, default=(0, 4095))
                if hi > lo:
                    nv = max(0.0, min(1.0, (ev_val - lo) / float(hi - lo)))
                    if settings.get("invert_throttle", False):
                        nv = 1.0 - nv
                    if self.output_mode == "hotas" and self.ui is not None:
                        self.ui.write(ecodes.EV_ABS, ecodes.ABS_Z, int(round(nv * 32767)))
                    self.xbox_out["rt"] = int(round(nv * 255))
            elif target == "THROTTLE_R":
                lo, hi, _center = self._axis_cal(side, axis_name, default=(0, 4095))
                if hi > lo:
                    nv = max(0.0, min(1.0, (ev_val - lo) / float(hi - lo)))
                    if settings.get("invert_throttle", False):
                        nv = 1.0 - nv
                    if self.output_mode == "hotas" and self.ui is not None:
                        self.ui.write(ecodes.EV_ABS, ecodes.ABS_THROTTLE, int(round(nv * 32767)))
                    self.xbox_out["lt"] = int(round(nv * 255))
            elif target == "TWIST_YAW":
                lo, hi, center = self._axis_cal(side, axis_name, default=(0, 2047))
                a_dz, a_expo, a_sat, a_pts = self._axis_curve("TWIST_YAW", dz, expo)
                mid = float(center) if center is not None else (lo + hi) / 2.0
                half = max(1.0, (hi - lo) / 2.0)
                if abs(ev_val - mid) <= half * 0.35:
                    self.twist_calibrated_center = True
                if self.twist_calibrated_center:
                    if getattr(self, "output_mode", "xbox") == "hotas":
                        raw_sc = scale_axis_centered(ev_val, lo, hi, a_dz, a_expo, center_v=center, saturation=a_sat, points=a_pts)
                        if not hasattr(self, "_last_raw_axes"):
                            self._last_raw_axes = {"LX": 0, "LY": 0, "YAW": 0}
                        self._last_raw_axes["YAW"] = raw_sc
                        scaled = apply_trim_offset(raw_sc, getattr(self, "trim", {}).get("yaw", 0.0))
                        self._write_abs(ecodes.ABS_RZ, scaled)
                        self.xbox_out["rx"] = scaled
                    elif self.tm is not None:
                        raw_sc = scale_axis_centered(ev_val, lo, hi, a_dz, a_expo, center_v=center, saturation=a_sat, points=a_pts)
                        scaled = apply_trim_offset(raw_sc, getattr(self, "trim", {}).get("yaw", 0.0))
                        frac = max(0.0, min(1.0, 0.5 - (scaled / 65534.0)))
                        self.tm.rz = max(0, min(255, int(round(frac * 255))))
                        self.xbox_out["rx"] = int(round(((self.tm.rz - 128) / 127.0) * 32767))
                        self.tm.send()
                    else:
                        hi_cut = mid + max(1.0, hi - mid) * twist_th
                        lo_cut = mid - max(1.0, mid - lo) * twist_th
                        self._write_key(ecodes.BTN_TL, 1 if ev_val > hi_cut else 0)
                        self._write_key(ecodes.BTN_TR, 1 if ev_val < lo_cut else 0)
            elif target == "RUDDER_YAW":
                lo, hi, center = self._axis_cal(side, axis_name, default=(0, 4095))
                a_dz, a_expo, a_sat, a_pts = self._axis_curve("RUDDER_YAW", dz, expo)
                scaled = scale_axis_centered(ev_val, lo, hi, a_dz, a_expo, center_v=center, saturation=a_sat, points=a_pts)
                norm = scaled / 32767.0
                if settings.get("invert_rudder", False):
                    norm = -norm
                if getattr(self, "output_mode", "xbox") == "hotas":
                    raw_yaw = int(round(norm * 32767))
                    if not hasattr(self, "_last_raw_axes"):
                        self._last_raw_axes = {"LX": 0, "LY": 0, "YAW": 0}
                    self._last_raw_axes["YAW"] = raw_yaw
                    yaw_val = apply_trim_offset(raw_yaw, getattr(self, "trim", {}).get("yaw", 0.0))
                    self._write_abs(ecodes.ABS_RZ, yaw_val)
                    self.xbox_out["rx"] = yaw_val
                elif self.tm is not None:
                    tn = max(-1.0, min(1.0, norm + getattr(self, "trim", {}).get("yaw", 0.0)))
                    self.tm.rz = max(0, min(255, int(round(127.5 + tn * 127.5))))
                    self.xbox_out["rx"] = int(round(tn * 32767))
                    self.tm.send()
                else:
                    self._write_key(ecodes.BTN_TL, 1 if norm < -twist_th else 0)
                    self._write_key(ecodes.BTN_TR, 1 if norm > twist_th else 0)
            elif target in ("STRAFE_X", "STRAFE_Y", "STRAFE_Z"):
                lo, hi, center = self._axis_cal(side, axis_name, default=(0, 4095))
                a_dz, a_expo, a_sat, a_pts = self._axis_curve(target, dz, expo)
                val = scale_axis_centered(ev_val, lo, hi, a_dz, a_expo, center_v=center, saturation=a_sat, points=a_pts)
                if not hasattr(self, "hosas_out"):
                    self.hosas_out = {"strafe_x": 0, "strafe_y": 0, "strafe_z": 0}
                if target == "STRAFE_X":
                    self.hosas_out["strafe_x"] = val
                    self._set_strafe_pair("STRAFE_X", val, ecodes.KEY_A, ecodes.KEY_D)
                elif target == "STRAFE_Y":
                    self.hosas_out["strafe_y"] = val
                    self._set_strafe_pair("STRAFE_Y", val, ecodes.KEY_LEFTCTRL, ecodes.KEY_SPACE)
                else:
                    self.hosas_out["strafe_z"] = val
                    self._set_strafe_pair("STRAFE_Z", val, ecodes.KEY_S, ecodes.KEY_W)
            elif target == "THROTTLE":
                lo, hi, _center = self._axis_cal(side, axis_name, default=(0, 4095))
                if not hasattr(self, "throttle_axes"):
                    self.throttle_axes = {}
                self.throttle_axes[(side, axis_name)] = (ev_val, lo, hi)
                if ev.code == ecodes.ABS_X:
                    self.throttle_x = ev_val
                elif ev.code == ecodes.ABS_Y:
                    self.throttle_y = ev_val
                else:
                    self.throttle_x = ev_val
                    self.throttle_y = ev_val
                self.update_throttle_triggers()
            elif target in STEP_AXIS_ROLES or target == "STEP_CUSTOM":
                self._handle_step_axis(side, axis_name, target, ev.value, now=now)
            if self.ui is not None:
                self.ui.syn()

        elif ev.type == ecodes.EV_KEY:
            bnum = btn_num(ev.code)
            if self.debug:
                print(f"[{side.upper()}] code={ev.code} (btn {bnum}) val={ev.value}")
            bkey = str(bnum)
            if self._handle_mode_dial(side, bkey, ev.value):
                return
            if not hasattr(self, "_tempo_state"):
                self._tempo_state = {}
            if not hasattr(self, "_macro_queue"):
                self._macro_queue = []

            t = time.monotonic() if now is None else now
            tempo_rule = self.config.get("tempo", {}).get(side, {}).get(bkey)
            has_tempo = isinstance(tempo_rule, dict) and (tempo_rule.get("short") or tempo_rule.get("long"))
            if has_tempo and not self.shift_held:
                tkey = (side, bkey)
                if ev.value == 1:
                    ms = float(tempo_rule.get("ms") or settings.get("tempo_ms", 300))
                    self._tempo_state[tkey] = {
                        "down_ts": t,
                        "threshold": max(0.08, ms / 1000.0),
                        "short": str(tempo_rule.get("short", "")),
                        "long": str(tempo_rule.get("long", "")),
                        "long_fired": False,
                    }
                    return
                if ev.value == 0:
                    st = self._tempo_state.pop(tkey, None)
                    if st:
                        if st["long_fired"]:
                            if st["long"]:
                                self.apply_action(st["long"], 0, now=t)
                        elif st["short"]:
                            if st["short"].startswith("MACRO:"):
                                self.apply_action(st["short"], 1, now=t)
                            else:
                                self.apply_action(st["short"], 1, now=t)
                                self._macro_queue.append((t + 0.06, st["short"], 0))
                        self._sync_virtual_outputs()
                        return

            action = ""
            if self.shift_held:
                action = dev_cfg.get("shift_buttons", {}).get(bkey, "")
            if not action:
                action = dev_cfg.get("buttons", {}).get(bkey, "")
            if action:
                self.apply_action(action, ev.value, now=t)
                self._sync_virtual_outputs()

    def _register_devices(self):
        self.stick, self.throttle, self.aux = find_vkb_devices()
        if not self.stick and not self.throttle and not self.aux:
            return None
        self.throttle_axes.clear()
        sel = selectors.DefaultSelector()
        for side, dev in (("stick", self.stick), ("throttle", self.throttle), ("aux", self.aux)):
            self.device_names[side] = dev.name if dev is not None else ""
            self.detected_models[side] = (detect_vkb_model(dev.info.product, dev.name, side) or "") if dev is not None else ""
            if dev is None:
                continue
            try:
                self.held_btns[side] = [str(btn_num(c)) for c in dev.active_keys()]
            except Exception:
                self.held_btns[side] = []
            for code, info in dev.capabilities().get(ecodes.EV_ABS, []):
                if code in (ecodes.ABS_HAT0X, ecodes.ABS_HAT0Y):
                    continue
                aname = ecodes.ABS.get(code, "")
                if aname and info.max > info.min:
                    self.axis_ranges[side][aname] = (info.min, info.max)
                    self.axis_baseline[side][aname] = info.value
                    self.axes_raw[side][aname] = {"val": info.value, "min": info.min, "max": info.max}
            sel.register(dev, selectors.EVENT_READ, data=side)
        want_grab = bool(self.config.get("settings", {}).get("grab", False)) and not self.paused
        self.grabbed = False
        self._set_grab(want_grab)
        return sel

    def _close_devices(self, sel):
        self._set_grab(False)
        if sel is not None:
            sel.close()
        for dev in (self.stick, self.throttle, self.aux):
            if dev is not None:
                try:
                    dev.close()
                except Exception:
                    pass
        self.stick = None
        self.throttle = None
        self.aux = None
        self.device_names = {s: "" for s in SLOTS}
        self.detected_models = {s: "" for s in SLOTS}
        self.throttle_axes.clear()

    def run(self):
        print("VKB HOTAS Bridge starting for Ace Combat 8...")
        print(f"  Config  : {CONFIG_PATH}")
        print(f"  Mode    : {self.output_mode}")
        print("Press Ctrl+C to stop.")

        try:
            while True:
                known_vkb_events = _list_vkb_sysfs_events()
                sel = self._register_devices()
                if sel is None:
                    self.check_reload()
                    self.check_auto_switch()
                    self.check_pause()
                    self.emit_telemetry()
                    time.sleep(1.5)
                    continue

                if self.stick:
                    print(f"  Stick   : {self.stick.name} ({self.stick.path})")
                if self.throttle:
                    print(f"  Throttle: {self.throttle.name} ({self.throttle.path})")
                if self.aux:
                    print(f"  Aux/Ped : {self.aux.name} ({self.aux.path})")

                last_hb = 0.0
                last_hotplug_chk = time.monotonic()
                try:
                    while True:
                        self.check_reload()
                        self.check_auto_switch()
                        self.check_pause()
                        self.tick_timers()
                        pending_timers = bool(
                            getattr(self, "_tempo_state", None)
                            or getattr(self, "_macro_queue", None)
                            or abs(float(getattr(self, "_mouse_vx", 0.0))) > 0.01
                            or abs(float(getattr(self, "_mouse_vy", 0.0))) > 0.01
                            or bool((getattr(self, "config", None) or {}).get("settings", {}).get("opentrack_enabled", False))
                            or any(v != 0 for v in getattr(self, "_ramp_dirs", {}).values())
                        )
                        events = sel.select(timeout=0.02 if pending_timers else 0.25)
                        changed = False
                        for key, _ in events:
                            dev = key.fileobj
                            try:
                                for ev in dev.read():
                                    self.handle_device_event(key.data, ev)
                                    changed = True
                            except OSError:
                                print(f"Device disconnected: {key.data} — waiting to reconnect...", file=sys.stderr)
                                raise RuntimeError("reconnect")
                        self.tick_timers()
                        now = time.monotonic()
                        if changed or now - last_hb >= 0.4:
                            self.emit_telemetry()
                            last_hb = now
                        if now - last_hotplug_chk >= 1.5:
                            last_hotplug_chk = now
                            if _list_vkb_sysfs_events() != known_vkb_events:
                                print("VKB USB topology changed — re-scanning controllers...", file=sys.stderr)
                                raise RuntimeError("hotplug")
                except RuntimeError:
                    self._close_devices(sel)
                    time.sleep(1.0)
        finally:
            self._set_grab(False)
            if getattr(self, "_ot_sock", None) is not None:
                try:
                    self._ot_sock.close()
                except Exception:
                    pass
            if getattr(self, "_reactive_led", None) is not None:
                try:
                    self._reactive_led.close()
                except Exception:
                    pass
            if getattr(self, "_sim_telem", None) is not None:
                try:
                    self._sim_telem.close()
                except Exception:
                    pass
            self._close_ui()
            self.sock.close()


def main():
    parser = argparse.ArgumentParser(description="VKB HOTAS bridge for Ace Combat 8")
    parser.add_argument("--debug", action="store_true", help="Print raw VKB button presses")
    args = parser.parse_args()

    def handle_sig(signum, frame):
        sys.exit(0)

    signal.signal(signal.SIGINT, handle_sig)
    signal.signal(signal.SIGTERM, handle_sig)

    bridge = AC8HotasBridge(debug=args.debug)
    bridge.run()


if __name__ == "__main__":
    main()
