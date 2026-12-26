"""Curated community starter profile library for VKB FlightDeck."""
from __future__ import annotations

import copy

LIBRARY_CATEGORIES = ("All", "Arcade", "Combat Sim", "Space Sim", "Civilian")

COMMUNITY_PROFILES: list[dict] = [
    {
        "id": "ac7-8-ace-detents",
        "name": "Ace Combat 7/8 — Fighter Detents & Smart High-G",
        "category": "Arcade",
        "game": "ac8",
        "hardware": "Gladiator EVO R + STECS Mini",
        "output_mode": "xbox",
        "tags": ["ace-combat", "xbox", "detents", "smart-high-g"],
        "author": "VKB FlightDeck Team",
        "description": (
            "Ready-to-fly Ace Combat 7/8 setup tuned for Xbox 360 + Keyboard emulation with "
            "Cruise 50% and Afterburner 82% software detents plus Smart High-G turn assist."
        ),
        "highlights": [
            "Idle 5%, Cruise Center 50%, and Afterburner 82% STECS detents",
            "Smart High-G enabled with responsive arcade pitch curve",
            "Shift layer keeps secondary weapon/map shortcuts close at hand",
        ],
        "config": {
            "settings": {
                "game": "ac8",
                "output_mode": "xbox",
                "stick_model": "gladiator_scg_rh",
                "throttle_model": "stecs_mini",
                "smart_high_g": True,
                "deadzone": 0.04,
                "expo": 1.15,
                "throttle_center": 0.50,
                "throttle_deadband": 0.05,
                "a1_cycle_mouse": True,
            },
            "stick": {
                "buttons": {
                    "1": "A", "2": "SHIFT", "3": "B", "4": "X", "5": "Y",
                    "6": "R3", "7": "LB", "8": "RB", "9": "BACK", "10": "START",
                    "13": "HIGH_G", "14": "HIGH_G", "20": "TOGGLE_A1_MODE",
                },
                "shift_buttons": {"1": "FLARES", "3": "KB_F12", "9": "TRIM_RESET"},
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
            "throttle_detents": {
                "enabled": True,
                "active_preset": "ac_cruise_ab",
                "zones": [
                    {"name": "Idle Cutoff", "pos": 0.05, "width": 0.03, "mode": "below", "snap": 0.0, "action": "NONE", "trigger": "hold"},
                    {"name": "Cruise Center", "pos": 0.50, "width": 0.05, "mode": "in", "snap": 0.50, "action": "NONE", "trigger": "hold"},
                    {"name": "Afterburner", "pos": 0.82, "width": 0.04, "mode": "above", "snap": 0.82, "action": "RT", "trigger": "hold"},
                ],
                "presets": {},
            },
            "axis_curves": {
                "LY": {"deadzone": 0.04, "expo": 1.15, "neg_expo": 1.05, "saturation": 1.0},
            },
            "macros": {},
            "tempo": {"stick": {}, "throttle": {}, "aux": {}},
        },
    },
    {
        "id": "dcs-fa18c-modern",
        "name": "DCS World — Modern Jet (F/A-18C / F-16C)",
        "category": "Combat Sim",
        "game": "dcs",
        "hardware": "Gladiator EVO R + STECS Mini",
        "output_mode": "hotas",
        "tags": ["dcs", "hotas", "asymmetric-curve", "sim-telemetry"],
        "author": "VKB FlightDeck Team",
        "description": (
            "Combined Virtual HOTAS layout tailored for modern DCS jets with MIL/Afterburner "
            "detents, asymmetric pitch expo for AAR & carrier traps, CMDS Shift layer, and live "
            "Export.lua telemetry sync."
        ),
        "highlights": [
            "Idle Cutoff 6% + Afterburner MIL 80% STECS detents",
            "Asymmetric LY pitch curve (expo 1.75 / neg 1.55) for precision AAR",
            "Sim Telemetry Sync pre-enabled for DCS Export.lua & /hud annunciators",
        ],
        "config": {
            "settings": {
                "game": "dcs",
                "output_mode": "hotas",
                "stick_model": "gladiator_scg_rh",
                "throttle_model": "stecs_mini",
                "deadzone": 0.03,
                "expo": 1.55,
                "a1_cycle_mouse": True,
                "sim_telemetry_enabled": True,
                "roller_up_action": "KB_KP_PLUS",
                "roller_down_action": "KB_KP_MINUS",
            },
            "stick": {
                "buttons": {
                    "1": "A", "2": "SHIFT", "3": "B", "4": "X", "5": "Y",
                    "6": "R3", "7": "LB", "8": "RB", "9": "BACK", "10": "START",
                    "13": "HIGH_G", "15": "TRIM_PITCH_DOWN", "16": "TRIM_PITCH_UP",
                    "17": "TRIM_ROLL_LEFT", "18": "TRIM_ROLL_RIGHT", "20": "TOGGLE_A1_MODE",
                },
                "shift_buttons": {
                    "1": "FLARES", "3": "KB_F", "4": "KB_G", "10": "TRIM_RESET",
                },
                "axes": {
                    "ABS_X": "LX", "ABS_Y": "LY", "ABS_RX": "RX", "ABS_RY": "RY",
                    "ABS_RZ": "TWIST_YAW",
                },
                "hat": "DPAD",
            },
            "throttle": {
                "buttons": {
                    "1": "START", "2": "BACK", "4": "LB", "5": "RB",
                    "9": "A", "10": "B", "11": "HIGH_G", "12": "KB_F",
                    "13": "FLARES", "14": "KB_LBRACE", "15": "KB_RBRACE",
                },
                "axes": {
                    "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE",
                    "ABS_Z": "STEP_ZOOM", "ABS_RX": "RX", "ABS_RY": "RY",
                },
                "hat": "DPAD",
            },
            "throttle_detents": {
                "enabled": True,
                "active_preset": "idle_ab",
                "zones": [
                    {"name": "Idle Cutoff", "pos": 0.06, "width": 0.04, "mode": "below", "snap": 0.0, "action": "NONE", "trigger": "hold"},
                    {"name": "Afterburner", "pos": 0.80, "width": 0.04, "mode": "above", "snap": 0.80, "action": "RT", "trigger": "hold"},
                ],
                "presets": {},
            },
            "axis_curves": {
                "LY": {"deadzone": 0.03, "expo": 1.75, "neg_expo": 1.55, "saturation": 0.95},
                "LX": {"deadzone": 0.03, "expo": 1.50, "saturation": 1.0},
            },
            "macros": {
                "cmds_pop": {
                    "steps": [
                        {"kind": "tap", "action": "FLARES", "hold_ms": 60, "delay_ms": 120},
                        {"kind": "tap", "action": "FLARES", "hold_ms": 60, "delay_ms": 120},
                    ]
                }
            },
            "tempo": {"stick": {}, "throttle": {}, "aux": {}},
        },
    },
    {
        "id": "elite-hotas-explorer",
        "name": "Elite Dangerous — HOTAS Combat & Explorer",
        "category": "Space Sim",
        "game": "elite",
        "hardware": "Gladiator EVO R + STECS Mini",
        "output_mode": "hotas",
        "tags": ["elite", "hotas", "space", "sim-telemetry"],
        "author": "VKB FlightDeck Team",
        "description": (
            "Full-range Combined Virtual HOTAS profile for Elite Dangerous with a 50% Center "
            "reverse stop detent, Pips on D-Pad, A1 3-way mouse-look, and Status.json telemetry sync."
        ),
        "highlights": [
            "Center Stop 50% detent for forward/reverse thrust",
            "Sim Telemetry Sync enabled for Elite Status.json annunciators & LEDs",
            "A1 3-way Analog/Hat/Mouse toggle for cockpit panel navigation",
        ],
        "config": {
            "settings": {
                "game": "elite",
                "output_mode": "hotas",
                "stick_model": "gladiator_scg_rh",
                "throttle_model": "stecs_mini",
                "deadzone": 0.04,
                "expo": 1.45,
                "a1_cycle_mouse": True,
                "sim_telemetry_enabled": True,
                "roller_up_action": "WHEEL_UP",
                "roller_down_action": "WHEEL_DOWN",
            },
            "stick": {
                "buttons": {
                    "1": "A", "2": "SHIFT", "3": "B", "4": "X", "5": "Y",
                    "6": "R3", "7": "LB", "8": "RB", "9": "BACK", "10": "START",
                    "13": "HIGH_G", "20": "TOGGLE_A1_MODE",
                },
                "shift_buttons": {"1": "FLARES", "4": "KB_G", "5": "KB_M"},
                "axes": {
                    "ABS_X": "LX", "ABS_Y": "LY", "ABS_RX": "RX", "ABS_RY": "RY",
                    "ABS_RZ": "TWIST_YAW",
                },
                "hat": "DPAD",
            },
            "throttle": {
                "buttons": {
                    "1": "START", "2": "BACK", "4": "LB", "5": "RB",
                    "9": "A", "10": "B", "11": "HIGH_G", "13": "FLARES",
                },
                "axes": {
                    "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE",
                    "ABS_Z": "STEP_WHEEL", "ABS_RX": "RX", "ABS_RY": "RY",
                },
                "hat": "DPAD",
            },
            "throttle_detents": {
                "enabled": True,
                "active_preset": "center_space",
                "zones": [
                    {"name": "Center Stop", "pos": 0.50, "width": 0.06, "mode": "in", "snap": 0.50, "action": "NONE", "trigger": "hold"},
                ],
                "presets": {},
            },
            "axis_curves": {
                "LX": {"deadzone": 0.04, "expo": 1.45, "saturation": 1.0},
                "LY": {"deadzone": 0.04, "expo": 1.45, "saturation": 1.0},
            },
            "macros": {},
            "tempo": {"stick": {}, "throttle": {}, "aux": {}},
        },
    },
    {
        "id": "elite-hosas-6dof",
        "name": "Elite Dangerous — 6DoF Dual-Stick (HOSAS)",
        "category": "Space Sim",
        "game": "elite_hosas",
        "hardware": "Gladiator EVO R + Omni Throttle L [Unconfirmed]",
        "output_mode": "hotas",
        "tags": ["elite", "hosas", "6dof", "unconfirmed"],
        "author": "VKB FlightDeck Team",
        "description": (
            "Dual-stick 6DoF profile mapping left-hand Omni Throttle axes directly to lateral, "
            "vertical, and longitudinal thrusters with fine hover expo curves."
        ),
        "highlights": [
            "6DoF strafe axes (STRAFE_X / STRAFE_Y / STRAFE_Z) on left stick",
            "Fine Hover curves (expo 2.0) for landing & cargo scoop alignment",
            "Sim Telemetry Sync enabled for Elite Dangerous Status.json",
        ],
        "config": {
            "settings": {
                "game": "elite_hosas",
                "output_mode": "hotas",
                "stick_model": "gladiator_scg_rh",
                "throttle_model": "ota_left",
                "deadzone": 0.05,
                "expo": 1.85,
                "sim_telemetry_enabled": True,
            },
            "stick": {
                "buttons": {
                    "1": "A", "2": "SHIFT", "3": "B", "4": "X", "5": "Y",
                    "6": "R3", "9": "BACK", "10": "START", "13": "HIGH_G",
                    "20": "TOGGLE_A1_MODE",
                },
                "axes": {
                    "ABS_X": "LX", "ABS_Y": "LY", "ABS_RX": "RX", "ABS_RY": "RY",
                    "ABS_RZ": "TWIST_YAW",
                },
                "hat": "DPAD",
            },
            "throttle": {
                "buttons": {
                    "1": "KB_LSHIFT", "3": "FLARES", "4": "KB_G", "5": "KB_C",
                    "9": "BACK", "10": "START", "11": "HIGH_G",
                },
                "axes": {
                    "ABS_X": "STRAFE_X", "ABS_Y": "STRAFE_Z", "ABS_RZ": "STRAFE_Y",
                },
                "hat": "DPAD",
            },
            "throttle_detents": {"enabled": False, "active_preset": "none", "zones": [], "presets": {}},
            "axis_curves": {
                "STRAFE_X": {"deadzone": 0.05, "expo": 2.00, "saturation": 0.85},
                "STRAFE_Y": {"deadzone": 0.05, "expo": 2.00, "saturation": 0.85},
                "STRAFE_Z": {"deadzone": 0.05, "expo": 1.90, "saturation": 0.90},
            },
            "macros": {},
            "tempo": {"stick": {}, "throttle": {}, "aux": {}},
        },
    },
    {
        "id": "sc-hosas-combat",
        "name": "Star Citizen — 6DoF Dual-Stick Combat",
        "category": "Space Sim",
        "game": "sc",
        "hardware": "Gladiator EVO R + Omni Throttle L [Unconfirmed]",
        "output_mode": "hotas",
        "tags": ["starcitizen", "hosas", "6dof", "sim-telemetry"],
        "author": "VKB FlightDeck Team",
        "description": (
            "Responsive dual-stick dogfighting preset for Star Citizen with 6DoF thruster axes, "
            "SCM/Decoupled quick toggles, countermeasures, and Game.log telemetry sync."
        ),
        "highlights": [
            "6DoF strafe axes on left Omni Throttle with hover curve shaping",
            "Quick access to Boost, Countermeasures, and Decoupled flight",
            "Sim Telemetry Sync pre-enabled for Star Citizen Game.log watcher",
        ],
        "config": {
            "settings": {
                "game": "sc",
                "output_mode": "hotas",
                "stick_model": "gladiator_scg_rh",
                "throttle_model": "ota_left",
                "deadzone": 0.04,
                "expo": 1.65,
                "a1_cycle_mouse": True,
                "sim_telemetry_enabled": True,
            },
            "stick": {
                "buttons": {
                    "1": "A", "2": "SHIFT", "3": "B", "4": "X", "5": "Y",
                    "6": "R3", "7": "LB", "8": "RB", "9": "BACK", "10": "START",
                    "13": "HIGH_G", "20": "TOGGLE_A1_MODE",
                },
                "shift_buttons": {"1": "MOUSE_LEFT", "3": "MOUSE_RIGHT", "5": "KB_T"},
                "axes": {
                    "ABS_X": "LX", "ABS_Y": "LY", "ABS_RX": "RX", "ABS_RY": "RY",
                    "ABS_RZ": "TWIST_YAW",
                },
                "hat": "DPAD",
            },
            "throttle": {
                "buttons": {
                    "1": "KB_LSHIFT", "3": "FLARES", "4": "KB_C", "5": "KB_G",
                    "9": "BACK", "10": "START", "11": "HIGH_G",
                },
                "axes": {
                    "ABS_X": "STRAFE_X", "ABS_Y": "STRAFE_Z", "ABS_RZ": "STRAFE_Y",
                },
                "hat": "DPAD",
            },
            "throttle_detents": {"enabled": False, "active_preset": "none", "zones": [], "presets": {}},
            "axis_curves": {
                "LX": {"deadzone": 0.04, "expo": 1.65, "saturation": 1.0},
                "LY": {"deadzone": 0.04, "expo": 1.65, "saturation": 1.0},
                "STRAFE_Z": {"deadzone": 0.05, "expo": 1.85, "saturation": 0.90},
            },
            "macros": {},
            "tempo": {"stick": {}, "throttle": {}, "aux": {}},
        },
    },
    {
        "id": "sc-hotas-stecs",
        "name": "Star Citizen — Gladiator + STECS Mini HOTAS",
        "category": "Space Sim",
        "game": "sc",
        "hardware": "Gladiator EVO R + STECS Mini",
        "output_mode": "hotas",
        "tags": ["starcitizen", "hotas", "stecs", "mouse-look"],
        "author": "VKB FlightDeck Team",
        "description": (
            "Single-throttle Star Citizen layout for confirmed Gladiator EVO R + STECS Mini hardware "
            "using Thumb Roller speed limiter ticks, 50% center detent, and A1 MFD mouse-look."
        ),
        "highlights": [
            "Thumb Roller drives Mouse Wheel speed limiter ticks",
            "Center Stop 50% detent for zero-velocity hover control",
            "A1 3-way toggle switches between camera look, hat, and MFD cursor",
        ],
        "config": {
            "settings": {
                "game": "sc",
                "output_mode": "hotas",
                "stick_model": "gladiator_scg_rh",
                "throttle_model": "stecs_mini",
                "deadzone": 0.04,
                "expo": 1.50,
                "a1_cycle_mouse": True,
                "sim_telemetry_enabled": True,
                "roller_steps": 24,
                "roller_up_action": "WHEEL_UP",
                "roller_down_action": "WHEEL_DOWN",
            },
            "stick": {
                "buttons": {
                    "1": "A", "2": "SHIFT", "3": "B", "4": "X", "5": "Y",
                    "6": "R3", "9": "BACK", "10": "START", "13": "HIGH_G",
                    "20": "TOGGLE_A1_MODE",
                },
                "shift_buttons": {"1": "MOUSE_LEFT", "3": "MOUSE_RIGHT"},
                "axes": {
                    "ABS_X": "LX", "ABS_Y": "LY", "ABS_RX": "RX", "ABS_RY": "RY",
                    "ABS_RZ": "TWIST_YAW",
                },
                "hat": "DPAD",
            },
            "throttle": {
                "buttons": {
                    "1": "KB_LSHIFT", "2": "BACK", "4": "LB", "5": "RB",
                    "9": "A", "10": "B", "11": "HIGH_G", "13": "FLARES",
                },
                "axes": {
                    "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE",
                    "ABS_Z": "STEP_WHEEL", "ABS_RX": "RX", "ABS_RY": "RY",
                },
                "hat": "DPAD",
            },
            "throttle_detents": {
                "enabled": True,
                "active_preset": "center_space",
                "zones": [
                    {"name": "Center Stop", "pos": 0.50, "width": 0.06, "mode": "in", "snap": 0.50, "action": "NONE", "trigger": "hold"},
                ],
                "presets": {},
            },
            "axis_curves": {
                "LX": {"deadzone": 0.04, "expo": 1.50, "saturation": 1.0},
                "LY": {"deadzone": 0.04, "expo": 1.50, "saturation": 1.0},
            },
            "macros": {},
            "tempo": {"stick": {}, "throttle": {}, "aux": {}},
        },
    },
    {
        "id": "msfs-ga-precision",
        "name": "MSFS 2024 — Precision GA & Airliner",
        "category": "Civilian",
        "game": "msfs",
        "hardware": "Gladiator EVO R + STECS Mini (+ T-Rudder)",
        "output_mode": "hotas",
        "tags": ["msfs", "civilian", "trim", "sim-telemetry"],
        "author": "VKB FlightDeck Team",
        "description": (
            "Smooth, high-precision civilian flight profile with gentle center curves, dedicated "
            "pitch/roll trim controls, Idle Cutoff detent, and MSFS SimConnect UDP bridge support."
        ),
        "highlights": [
            "Soft-center pitch/roll curves (expo 1.85) for hand-flown ILS approaches",
            "Software trim buttons pre-mapped on stick hat/encoder",
            "Sim Telemetry Sync enabled for MSFS Bridge & /hud annunciators",
        ],
        "config": {
            "settings": {
                "game": "msfs",
                "output_mode": "hotas",
                "stick_model": "gladiator_scg_rh",
                "throttle_model": "stecs_mini",
                "deadzone": 0.02,
                "expo": 1.85,
                "trim_step": 0.02,
                "a1_cycle_mouse": True,
                "sim_telemetry_enabled": True,
                "roller_up_action": "KB_PGUP",
                "roller_down_action": "KB_PGDN",
            },
            "stick": {
                "buttons": {
                    "1": "A", "2": "SHIFT", "3": "B", "4": "X", "5": "Y",
                    "6": "R3", "7": "LB", "8": "RB", "9": "BACK", "10": "START",
                    "15": "TRIM_PITCH_DOWN", "16": "TRIM_PITCH_UP",
                    "17": "TRIM_ROLL_LEFT", "18": "TRIM_ROLL_RIGHT",
                    "20": "TOGGLE_A1_MODE", "28": "TRIM_RESET",
                },
                "axes": {
                    "ABS_X": "LX", "ABS_Y": "LY", "ABS_RX": "RX", "ABS_RY": "RY",
                    "ABS_RZ": "TWIST_YAW",
                },
                "hat": "DPAD",
            },
            "throttle": {
                "buttons": {
                    "1": "START", "2": "BACK", "4": "KB_LBRACE", "5": "KB_RBRACE",
                    "9": "KB_G", "10": "KB_F", "11": "KB_SPACE", "12": "TRIM_PITCH_UP",
                    "13": "TRIM_PITCH_DOWN",
                },
                "axes": {
                    "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE",
                    "ABS_Z": "STEP_TRIM", "ABS_RX": "RX", "ABS_RY": "RY",
                },
                "hat": "DPAD",
            },
            "throttle_detents": {
                "enabled": True,
                "active_preset": "idle_cutoff",
                "zones": [
                    {"name": "Idle Cutoff", "pos": 0.06, "width": 0.04, "mode": "below", "snap": 0.0, "action": "NONE", "trigger": "hold"},
                ],
                "presets": {},
            },
            "axis_curves": {
                "LX": {"deadzone": 0.02, "expo": 1.80, "saturation": 0.95},
                "LY": {"deadzone": 0.02, "expo": 1.85, "saturation": 0.95},
            },
            "macros": {},
            "tempo": {"stick": {}, "throttle": {}, "aux": {}},
        },
    },
    {
        "id": "il2-warbird-classic",
        "name": "IL-2 Great Battles — WWII Warbird",
        "category": "Combat Sim",
        "game": "il2",
        "hardware": "Gladiator EVO R + STECS Mini",
        "output_mode": "thrustmaster",
        "tags": ["il2", "wwii", "warbird", "gunnery"],
        "author": "VKB FlightDeck Team",
        "description": (
            "Classic prop-fighter profile using T.Flight Hotas 4 compatibility mode with a "
            "Precision Gunner curve, WEP 85% boost detent, and flaps/radiator encoder ticks."
        ),
        "highlights": [
            "Precision Gunner curves (expo 1.60, saturation 0.85) for deflection shots",
            "WEP / Emergency Power detent at 85% throttle",
            "Flaps and trim controls mapped to STECS encoders",
        ],
        "config": {
            "settings": {
                "game": "il2",
                "output_mode": "thrustmaster",
                "stick_model": "gladiator_scg_rh",
                "throttle_model": "stecs_mini",
                "deadzone": 0.02,
                "expo": 1.60,
                "roller_up_action": "KB_RBRACE",
                "roller_down_action": "KB_LBRACE",
            },
            "stick": {
                "buttons": {
                    "1": "A", "2": "SHIFT", "3": "B", "4": "X", "5": "Y",
                    "6": "R3", "7": "LB", "8": "RB", "9": "BACK", "10": "START",
                    "13": "HIGH_G",
                },
                "axes": {
                    "ABS_X": "LX", "ABS_Y": "LY", "ABS_RZ": "TWIST_YAW",
                },
                "hat": "DPAD",
            },
            "throttle": {
                "buttons": {
                    "1": "START", "2": "BACK", "4": "KB_G", "5": "KB_F",
                    "9": "A", "10": "B", "11": "HIGH_G",
                    "12": "TRIM_PITCH_UP", "13": "TRIM_PITCH_DOWN",
                    "14": "KB_LBRACE", "15": "KB_RBRACE",
                },
                "axes": {
                    "ABS_X": "THROTTLE", "ABS_Y": "THROTTLE", "ABS_Z": "STEP_RADAR",
                },
                "hat": "DPAD",
            },
            "throttle_detents": {
                "enabled": True,
                "active_preset": "wep_85",
                "zones": [
                    {"name": "WEP", "pos": 0.85, "width": 0.04, "mode": "above", "snap": 0.85, "action": "HIGH_G", "trigger": "hold"},
                ],
                "presets": {},
            },
            "axis_curves": {
                "LX": {"deadzone": 0.02, "expo": 1.60, "saturation": 0.85},
                "LY": {"deadzone": 0.02, "expo": 1.60, "saturation": 0.85},
            },
            "macros": {},
            "tempo": {"stick": {}, "throttle": {}, "aux": {}},
        },
    },
]


def _profile_summary(entry: dict) -> dict:
    cfg = entry.get("config") or {}
    stick_btns = len(((cfg.get("stick") or {}).get("buttons")) or {})
    thr_btns = len(((cfg.get("throttle") or {}).get("buttons")) or {})
    detents = len(((cfg.get("throttle_detents") or {}).get("zones")) or [])
    curves = len(cfg.get("axis_curves") or {})
    return {
        "id": entry["id"],
        "name": entry["name"],
        "category": entry["category"],
        "game": entry["game"],
        "hardware": entry["hardware"],
        "output_mode": entry["output_mode"],
        "tags": list(entry.get("tags") or []),
        "author": entry.get("author", "Community"),
        "description": entry.get("description", ""),
        "highlights": list(entry.get("highlights") or []),
        "stats": {
            "stick_buttons": stick_btns,
            "throttle_buttons": thr_btns,
            "detents": detents,
            "curves": curves,
        },
    }


def list_library_profiles(*, category: str = "", query: str = "") -> list[dict]:
    """Return lightweight summaries filtered by optional category and search query."""
    cat = str(category or "").strip().lower()
    q = str(query or "").strip().lower()
    results = []
    for entry in COMMUNITY_PROFILES:
        if cat and cat != "all" and entry["category"].lower() != cat:
            continue
        if q:
            haystack = " ".join([
                entry["id"],
                entry["name"],
                entry["category"],
                entry["game"],
                entry["hardware"],
                entry["output_mode"],
                entry.get("description", ""),
                " ".join(entry.get("tags") or []),
            ]).lower()
            if q not in haystack:
                continue
        results.append(_profile_summary(entry))
    return results


def get_library_profile(profile_id: str) -> dict | None:
    """Return a deep copy of a single curated profile entry, or None if not found."""
    pid = str(profile_id or "").strip()
    for entry in COMMUNITY_PROFILES:
        if entry["id"] == pid:
            return copy.deepcopy(entry)
    return None


def build_library_config(profile_id: str, base_config: dict) -> dict:
    """Merge a library profile onto base_config while preserving user hardware slots/cal."""
    entry = get_library_profile(profile_id)
    if entry is None:
        raise ValueError(f"Unknown library profile: {profile_id!r}")
    merged = copy.deepcopy(base_config or {})
    src = entry.get("config") or {}

    base_settings = dict(merged.get("settings") or {})
    onboarding_done = bool(base_settings.get("onboarding_done", False))
    new_settings = dict(base_settings)
    new_settings.update(copy.deepcopy(src.get("settings") or {}))
    new_settings["onboarding_done"] = onboarding_done
    merged["settings"] = new_settings

    for key in ("stick", "throttle"):
        if key in src:
            merged[key] = copy.deepcopy(src[key])
    if "aux" in src:
        merged["aux"] = copy.deepcopy(src["aux"])
    if "throttle_detents" in src:
        merged["throttle_detents"] = copy.deepcopy(src["throttle_detents"])
    if "axis_curves" in src:
        merged["axis_curves"] = copy.deepcopy(src["axis_curves"])
    if "macros" in src:
        merged["macros"] = copy.deepcopy(src["macros"])
    if "tempo" in src:
        merged["tempo"] = copy.deepcopy(src["tempo"])
    return merged
