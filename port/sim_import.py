"""Import Joystick Gremlin XML, Elite Dangerous .binds, and DCS .diff.lua profiles."""
from __future__ import annotations

import copy
import re
import xml.etree.ElementTree as ET

_REMAP_BTN_MAP = {
    1: "A", 2: "B", 3: "X", 4: "Y", 5: "LB", 6: "RB",
    7: "BACK", 8: "START", 9: "L3", 10: "R3", 11: "FLARES", 12: "HIGH_G",
}

_GREMLIN_AXIS_MAP = {
    1: ("ABS_X", "LX"),
    2: ("ABS_Y", "LY"),
    3: ("ABS_Z", "THROTTLE"),
    4: ("ABS_RX", "RX"),
    5: ("ABS_RY", "RY"),
    6: ("ABS_RZ", "TWIST_YAW"),
}

_ELITE_AXIS_TO_ABS = {
    "Joy_XAxis": "ABS_X",
    "Joy_YAxis": "ABS_Y",
    "Joy_ZAxis": "ABS_Z",
    "Joy_RXAxis": "ABS_RX",
    "Joy_RYAxis": "ABS_RY",
    "Joy_RZAxis": "ABS_RZ",
    "Joy_UAxis": "ABS_THROTTLE",
    "Joy_VAxis": "ABS_RUDDER",
}

_ELITE_AXIS_TAGS = {
    "RollAxisRaw": ("stick", "LX", False),
    "PitchAxisRaw": ("stick", "LY", True),
    "YawAxisRaw": ("stick", "TWIST_YAW", True),
    "ThrottleAxis": ("throttle", "THROTTLE", True),
    "LateralThrustRaw": ("throttle", "STRAFE_X", False),
    "VerticalThrustRaw": ("throttle", "STRAFE_Y", False),
}

_ELITE_BTN_TAGS = {
    "PrimaryFire": "A",
    "SecondaryFire": "B",
    "CycleNextFireGroup": "X",
    "SelectTarget": "Y",
    "UseBoostJuice": "RB",
    "FireChaffLauncher": "FLARES",
    "ToggleFlightAssist": "HIGH_G",
    "HyperSuperCombination": "START",
    "DeployHardpointToggle": "BACK",
    "ToggleCargoScoop": "KB_G",
    "LandingGearToggle": "KB_G",
}

_DCS_AXIS_MAP = {
    "JOY_X": ("stick", "ABS_X", "LX"),
    "JOY_Y": ("stick", "ABS_Y", "LY"),
    "JOY_RZ": ("stick", "ABS_RZ", "TWIST_YAW"),
    "JOY_Z": ("throttle", "ABS_X", "THROTTLE"),
    "JOY_SLIDER1": ("throttle", "ABS_Y", "THROTTLE_R"),
}

_KB_SCAN_MAP = {
    "1": "KB_ESC", "2": "KB_1", "3": "KB_2", "4": "KB_3", "5": "KB_4",
    "15": "KB_TAB", "16": "KB_Q", "17": "KB_W", "18": "KB_E", "19": "KB_R",
    "20": "KB_T", "26": "KB_LBRACE", "27": "KB_RBRACE", "28": "KB_ENTER",
    "29": "KB_LCTRL", "30": "KB_A", "31": "KB_S", "32": "KB_D", "33": "KB_F",
    "34": "KB_G", "42": "KB_LSHIFT", "44": "KB_Z", "45": "KB_X", "46": "KB_C",
    "50": "KB_M", "57": "KB_SPACE", "88": "KB_F12",
}


def _classify_gremlin_device(name: str, assigned_stick: bool) -> str:
    low = (name or "").lower()
    if any(k in low for k in ("rudder", "pedal", "trudder")):
        return "aux"
    if any(k in low for k in ("stecs", "throttle", "thq", "twcs", "omni", "ota")):
        return "throttle"
    return "throttle" if assigned_stick else "stick"


def _empty_patch() -> dict:
    return {
        "settings": {},
        "stick": {"buttons": {}, "axes": {}},
        "throttle": {"buttons": {}, "axes": {}},
        "aux": {"buttons": {}, "axes": {}},
        "axis_curves": {},
    }


def _remap_num_to_action(btn_id: int) -> str:
    if btn_id in _REMAP_BTN_MAP:
        return _REMAP_BTN_MAP[btn_id]
    if 15 <= btn_id <= 32:
        return f"JOY_{btn_id}"
    return f"JOY_{btn_id}" if btn_id > 0 else "NONE"


def import_joystick_gremlin_xml(xml_text: str) -> dict:
    """Parse a Joystick Gremlin profile XML string into a FlightDeck config patch."""
    if not str(xml_text or "").strip():
        raise ValueError("Empty Joystick Gremlin XML")
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid XML: {exc}") from exc

    patch = _empty_patch()
    warnings: list[str] = []
    mapped_btns = 0
    mapped_axes = 0
    assigned_stick = False

    devices = root.findall(".//devices/device")
    if not devices:
        devices = root.findall(".//device")
    if not devices:
        warnings.append("No <device> entries found in Joystick Gremlin profile.")

    for dev in devices:
        dname = dev.attrib.get("name", "")
        side = _classify_gremlin_device(dname, assigned_stick)
        if side == "stick":
            assigned_stick = True

        mode = dev.find(".//mode")
        container = mode if mode is not None else dev

        for btn_el in container.findall("button"):
            bid = btn_el.attrib.get("id", "").strip()
            if not bid.isdigit():
                continue
            action = ""
            remap_el = btn_el.find(".//remap")
            if remap_el is not None and remap_el.attrib.get("button", "").isdigit():
                action = _remap_num_to_action(int(remap_el.attrib["button"]))
            else:
                kb_el = btn_el.find(".//map-to-keyboard/key")
                if kb_el is None:
                    kb_el = btn_el.find(".//key")
                if kb_el is not None:
                    scan = kb_el.attrib.get("scan-code", "").strip()
                    key_name = kb_el.attrib.get("key", "").strip().upper()
                    if scan in _KB_SCAN_MAP:
                        action = _KB_SCAN_MAP[scan]
                    elif key_name:
                        cand = key_name if key_name.startswith("KB_") else f"KB_{key_name}"
                        action = cand
            if action and action != "NONE":
                patch[side]["buttons"][bid] = action
                mapped_btns += 1

        for ax_el in container.findall("axis"):
            aid_s = ax_el.attrib.get("id", "").strip()
            if not aid_s.isdigit():
                continue
            aid = int(aid_s)
            abs_name, default_role = _GREMLIN_AXIS_MAP.get(aid, ("ABS_X", "LX"))
            remap_el = ax_el.find(".//remap")
            if remap_el is not None and remap_el.attrib.get("axis", "").isdigit():
                target_id = int(remap_el.attrib["axis"])
                _, role = _GREMLIN_AXIS_MAP.get(target_id, (abs_name, default_role))
            else:
                role = "THROTTLE" if side == "throttle" and aid in (1, 2, 3) else default_role
            patch[side]["axes"][abs_name] = role
            mapped_axes += 1

            dz_el = ax_el.find(".//response-curve/deadzone")
            if dz_el is not None and "low" in dz_el.attrib:
                try:
                    dz_val = max(0.0, min(0.20, abs(float(dz_el.attrib["low"]))))
                    patch["axis_curves"][role] = {"deadzone": round(dz_val, 3), "expo": 1.25, "saturation": 1.0}
                except ValueError:
                    pass

    return {
        "format": "joystick_gremlin",
        "mapped_buttons": mapped_btns,
        "mapped_axes": mapped_axes,
        "warnings": warnings,
        "patch": patch,
    }


def import_elite_binds(xml_text: str) -> dict:
    """Parse an Elite Dangerous .binds XML string into a FlightDeck config patch."""
    if not str(xml_text or "").strip():
        raise ValueError("Empty Elite Dangerous .binds XML")
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid XML: {exc}") from exc

    patch = _empty_patch()
    warnings: list[str] = []
    mapped_btns = 0
    mapped_axes = 0

    for tag, (side, role, allow_invert) in _ELITE_AXIS_TAGS.items():
        el = root.find(tag)
        if el is None:
            continue
        bind = el.find("Binding")
        if bind is None:
            continue
        key = bind.attrib.get("Key", "")
        if key not in _ELITE_AXIS_TO_ABS:
            continue
        abs_name = _ELITE_AXIS_TO_ABS[key]
        patch[side]["axes"][abs_name] = role
        mapped_axes += 1

        inv_el = el.find("Inverted")
        if allow_invert and inv_el is not None:
            is_inv = inv_el.attrib.get("Value", "0") == "1"
            if role == "LY":
                patch["settings"]["invert_y"] = is_inv
            elif role == "THROTTLE":
                patch["settings"]["invert_throttle"] = is_inv
            elif role in ("TWIST_YAW", "RUDDER_YAW"):
                patch["settings"]["invert_rudder"] = is_inv

        dz_el = el.find("Deadzone")
        if dz_el is not None:
            try:
                dz_val = max(0.0, min(0.20, float(dz_el.attrib.get("Value", "0.04"))))
                patch["axis_curves"][role] = {"deadzone": round(dz_val, 3), "expo": 1.25, "saturation": 1.0}
            except ValueError:
                pass

    for tag, action in _ELITE_BTN_TAGS.items():
        el = root.find(tag)
        if el is None:
            continue
        prim = el.find("Primary")
        if prim is None:
            continue
        key = prim.attrib.get("Key", "")
        m = re.fullmatch(r"Joy_(\d+)", key)
        if not m:
            continue
        bnum = m.group(1)
        side = "throttle" if action in ("RB", "FLARES", "START", "BACK", "KB_G") and int(bnum) > 10 else "stick"
        patch[side]["buttons"][bnum] = action
        mapped_btns += 1

    if mapped_btns == 0 and mapped_axes == 0:
        warnings.append("No joystick bindings matched in Elite Dangerous .binds file.")

    patch["settings"]["game"] = "elite"
    return {
        "format": "elite_binds",
        "mapped_buttons": mapped_btns,
        "mapped_axes": mapped_axes,
        "warnings": warnings,
        "patch": patch,
    }


def _dcs_name_to_action(name: str, fallback_btn: str) -> str:
    low = (name or "").lower()
    if any(k in low for k in ("gun", "cannon", "weapon fire", "trigger")):
        return "A"
    if any(k in low for k in ("release", "missile", "pickle")):
        return "B"
    if any(k in low for k in ("switch weapon", "master mode", "mode")):
        return "X"
    if "target" in low:
        return "Y"
    if any(k in low for k in ("flare", "chaff", "countermeasure", "cmds")):
        return "FLARES"
    if "gear" in low:
        return "KB_G"
    if "flap" in low:
        return "KB_F"
    if any(k in low for k in ("speedbrake", "airbrake", "brake")):
        return "RB"
    if "trim" in low:
        if "up" in low or "nose up" in low:
            return "TRIM_PITCH_UP"
        if "down" in low or "nose down" in low:
            return "TRIM_PITCH_DOWN"
        if "left" in low:
            return "TRIM_ROLL_LEFT"
        if "right" in low:
            return "TRIM_ROLL_RIGHT"
    return f"JOY_{fallback_btn}"


def import_dcs_diff_lua(lua_text: str) -> dict:
    """Parse a DCS World input .diff.lua file into a FlightDeck config patch."""
    if not str(lua_text or "").strip():
        raise ValueError("Empty DCS .diff.lua text")

    patch = _empty_patch()
    warnings: list[str] = []
    mapped_btns = 0
    mapped_axes = 0

    axis_sec = re.search(r'\["axisDiffs"\]\s*=\s*\{(.*?)\n\t\},', lua_text, re.DOTALL)
    key_sec = re.search(r'\["keyDiffs"\]\s*=\s*\{(.*?)\n\t\},', lua_text, re.DOTALL)

    entry_re = re.compile(r'\["([^"]+)"\]\s*=\s*\{(.*?)\n\t\t\},', re.DOTALL)
    key_re = re.compile(r'\["key"\]\s*=\s*"([^"]+)"')
    name_re = re.compile(r'\["name"\]\s*=\s*"([^"]*)"')

    axis_body = axis_sec.group(1) if axis_sec else lua_text
    for _cid, blk in entry_re.findall(axis_body):
        km = key_re.search(blk)
        if not km:
            continue
        kval = km.group(1)
        if kval in _DCS_AXIS_MAP:
            side, abs_name, role = _DCS_AXIS_MAP[kval]
            patch[side]["axes"][abs_name] = role
            mapped_axes += 1

    key_body = key_sec.group(1) if key_sec else lua_text
    for _cid, blk in entry_re.findall(key_body):
        km = key_re.search(blk)
        if not km:
            continue
        bm = re.fullmatch(r"JOY_BTN(\d+)", km.group(1))
        if not bm:
            continue
        bnum = bm.group(1)
        nm = name_re.search(blk)
        action = _dcs_name_to_action(nm.group(1) if nm else "", bnum)
        side = "throttle" if action in ("FLARES", "KB_G", "KB_F", "RB") and int(bnum) > 10 else "stick"
        patch[side]["buttons"][bnum] = action
        mapped_btns += 1

    if mapped_btns == 0 and mapped_axes == 0:
        warnings.append("No JOY_ axis or JOY_BTN entries found in DCS .diff.lua file.")

    patch["settings"]["game"] = "dcs"
    return {
        "format": "dcs_diff_lua",
        "mapped_buttons": mapped_btns,
        "mapped_axes": mapped_axes,
        "warnings": warnings,
        "patch": patch,
    }


def auto_import_external_profile(text: str, filename: str = "", fmt: str = "auto") -> dict:
    """Auto-detect and parse Joystick Gremlin XML, Elite .binds, or DCS .diff.lua."""
    raw = str(text or "")
    if not raw.strip():
        raise ValueError("Input file or text is empty")
    f = str(fmt or "auto").strip().lower()
    fname = str(filename or "").lower()

    if f == "joystick_gremlin" or (f == "auto" and ("<profile" in raw.lower() or "gremlin" in fname)):
        return import_joystick_gremlin_xml(raw)
    if f == "elite_binds" or (f == "auto" and ("<root" in raw.lower() or fname.endswith(".binds"))):
        return import_elite_binds(raw)
    if f == "dcs_diff_lua" or (f == "auto" and (fname.endswith(".lua") or "axisDiffs" in raw or "keyDiffs" in raw or "local diff" in raw)):
        return import_dcs_diff_lua(raw)
    raise ValueError("Could not detect profile format. Choose Joystick Gremlin XML, Elite .binds, or DCS .diff.lua.")


def apply_imported_patch(base_config: dict, patch: dict) -> dict:
    """Merge an imported patch onto base_config while preserving user slots/calibration/watchers."""
    merged = copy.deepcopy(base_config or {})
    p = patch if isinstance(patch, dict) else {}

    base_settings = dict(merged.get("settings") or {})
    onboarding_done = bool(base_settings.get("onboarding_done", False))
    for k, v in (p.get("settings") or {}).items():
        base_settings[k] = copy.deepcopy(v)
    base_settings["onboarding_done"] = onboarding_done
    merged["settings"] = base_settings

    for side in ("stick", "throttle", "aux"):
        sp = p.get(side) or {}
        if not sp:
            continue
        merged.setdefault(side, {"buttons": {}, "axes": {}, "hat": "DPAD"})
        if sp.get("buttons"):
            merged[side].setdefault("buttons", {}).update(copy.deepcopy(sp["buttons"]))
        if sp.get("axes"):
            merged[side].setdefault("axes", {}).update(copy.deepcopy(sp["axes"]))

    if p.get("axis_curves"):
        merged.setdefault("axis_curves", {})
        for role, cdata in p["axis_curves"].items():
            merged["axis_curves"][role] = copy.deepcopy(cdata)
    return merged
