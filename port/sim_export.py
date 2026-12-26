"""Export VKB FlightDeck configurations to sim-native binding files (Elite, Star Citizen, DCS)."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from xml.dom import minidom


def _collect_bindings(cfg: dict) -> tuple[dict[str, tuple[str, str]], dict[str, int]]:
    """Return (axis_role -> (side, abs_name), action -> btn_index_1based)."""
    axis_map: dict[str, tuple[str, str]] = {}
    action_btn: dict[str, int] = {}
    next_btn = 1
    for side in ("stick", "throttle", "aux"):
        dev = cfg.get(side) or {}
        for ax, role in (dev.get("axes") or {}).items():
            if role and role != "NONE" and role not in axis_map:
                axis_map[role] = (side, ax)
        btns = dev.get("buttons") or {}
        for bkey in sorted(btns.keys(), key=lambda x: int(x) if str(x).isdigit() else 999):
            act = btns[bkey]
            if not act or act == "NONE":
                continue
            if act.startswith("JOY_") and act[4:].isdigit():
                idx = int(act[4:])
            else:
                idx = next_btn
                next_btn += 1
            if act not in action_btn and 1 <= idx <= 64:
                action_btn[act] = idx
    return axis_map, action_btn


_AXIS_ED_MAP = {
    "ABS_X": "Joy_XAxis",
    "ABS_Y": "Joy_YAxis",
    "ABS_Z": "Joy_ZAxis",
    "ABS_RX": "Joy_RXAxis",
    "ABS_RY": "Joy_RYAxis",
    "ABS_RZ": "Joy_RZAxis",
    "ABS_THROTTLE": "Joy_UAxis",
    "ABS_RUDDER": "Joy_VAxis",
}

_AXIS_DCS_MAP = {
    "LX": ("a2001cdnil", "JOY_X"),
    "LY": ("a2002cdnil", "JOY_Y"),
    "TWIST_YAW": ("a2003cdnil", "JOY_RZ"),
    "RUDDER_YAW": ("a2003cdnil", "JOY_RZ"),
    "THROTTLE": ("a2004cdnil", "JOY_Z"),
    "THROTTLE_L": ("a2005cdnil", "JOY_Z"),
    "THROTTLE_R": ("a2006cdnil", "JOY_SLIDER1"),
}


def _pretty_xml(root: ET.Element) -> str:
    raw = ET.tostring(root, encoding="utf-8")
    return minidom.parseString(raw).toprettyxml(indent="  ", encoding="utf-8").decode("utf-8")


def export_elite_binds(cfg: dict) -> str:
    """Generate a starter Elite Dangerous .binds XML file from FlightDeck bindings."""
    axis_map, action_btn = _collect_bindings(cfg)
    root = ET.Element("Root", {"PresetName": "VKB-FlightDeck", "MajorVersion": "4", "MinorVersion": "1"})
    settings = cfg.get("settings") or {}
    dz = f"{float(settings.get('deadzone', 0.04)):.4f}"

    def _add_axis(tag: str, role: str, default_ax: str, invert: bool = False) -> None:
        el = ET.SubElement(root, tag)
        src = axis_map.get(role)
        ax_key = _AXIS_ED_MAP.get(src[1], default_ax) if src else default_ax
        ET.SubElement(el, "Binding", {"Device": "VKB_FlightDeck", "Key": ax_key})
        ET.SubElement(el, "Inverted", {"Value": "1" if invert else "0"})
        ET.SubElement(el, "Deadzone", {"Value": dz})

    _add_axis("RollAxisRaw", "LX", "Joy_XAxis")
    _add_axis("PitchAxisRaw", "LY", "Joy_YAxis", bool(settings.get("invert_y", False)))
    _add_axis("YawAxisRaw", "TWIST_YAW" if "TWIST_YAW" in axis_map else "RUDDER_YAW", "Joy_RZAxis", bool(settings.get("invert_rudder", False)))
    _add_axis("ThrottleAxis", "THROTTLE", "Joy_ZAxis", bool(settings.get("invert_throttle", False)))
    _add_axis("LateralThrustRaw", "STRAFE_X", "Joy_RXAxis")
    _add_axis("VerticalThrustRaw", "STRAFE_Y", "Joy_RYAxis")

    btn_targets = [
        ("PrimaryFire", "A"),
        ("SecondaryFire", "B"),
        ("CycleNextFireGroup", "X"),
        ("SelectTarget", "Y"),
        ("UseBoostJuice", "RB"),
        ("FireChaffLauncher", "FLARES"),
        ("ToggleFlightAssist", "HIGH_G"),
        ("HyperSuperCombination", "START"),
        ("DeployHardpointToggle", "BACK"),
        ("ToggleCargoScoop", "KB_G"),
    ]
    for tag, act in btn_targets:
        el = ET.SubElement(root, tag)
        bnum = action_btn.get(act)
        if bnum is not None:
            ET.SubElement(el, "Primary", {"Device": "VKB_FlightDeck", "Key": f"Joy_{bnum}"})
        else:
            ET.SubElement(el, "Primary", {"Device": "{NoDevice}", "Key": ""})
        ET.SubElement(el, "Secondary", {"Device": "{NoDevice}", "Key": ""})

    return _pretty_xml(root)


def export_star_citizen_xml(cfg: dict) -> str:
    """Generate a starter Star Citizen ActionMaps XML profile from FlightDeck bindings."""
    axis_map, action_btn = _collect_bindings(cfg)
    root = ET.Element("ActionMaps", {"version": "1", "optionsVersion": "2", "rebindVersion": "2", "profileName": "VKB-FlightDeck"})
    custom = ET.SubElement(root, "CustomisationUIHeader", {"label": "VKB-FlightDeck", "description": "Exported from VKB FlightDeck"})
    ET.SubElement(custom, "devices")
    ET.SubElement(ET.SubElement(custom, "categories"), "category", {"label": "@ui_CCSpaceFlight"})
    ET.SubElement(root, "deviceoptions", {"name": "VKB FlightDeck Combined HOTAS"})

    def _add_map(am_name: str, items: list[tuple[str, str]]) -> None:
        am = ET.SubElement(root, "actionmap", {"name": am_name})
        for act_name, bind in items:
            a = ET.SubElement(am, "action", {"name": act_name})
            ET.SubElement(a, "rebind", {"input": bind})

    move_items = [
        ("v_roll", "js1_x"),
        ("v_pitch", "js1_y"),
        ("v_yaw", "js1_rotz" if ("TWIST_YAW" in axis_map or "RUDDER_YAW" in axis_map) else "js1_x"),
        ("v_throttle_abs", "js1_z"),
    ]
    if "STRAFE_X" in axis_map:
        move_items.append(("v_strafe_lateral", "js1_rotx"))
    if "STRAFE_Y" in axis_map:
        move_items.append(("v_strafe_vertical", "js1_roty"))
    if "STRAFE_Z" in axis_map:
        move_items.append(("v_strafe_longitudinal", "js1_slider1"))
    _add_map("spaceship_movement", move_items)

    def _btn(act: str, fallback: str) -> str:
        b = action_btn.get(act)
        return f"js1_button{b}" if b is not None else fallback

    _add_map("spaceship_weapons", [
        ("v_attack1_group1", _btn("A", "js1_button1")),
        ("v_attack1_group2", _btn("B", "js1_button2")),
        ("v_weapon_cycle_ammo", _btn("X", "js1_button3")),
    ])
    _add_map("spaceship_targeting", [
        ("v_target_cycle_hostile_fwd", _btn("Y", "js1_button4")),
        ("v_target_reticle_focus", _btn("R3", "js1_button10")),
    ])
    _add_map("spaceship_defensive", [
        ("v_weapon_launch_countermeasure", _btn("FLARES", "js1_button11")),
    ])
    return _pretty_xml(root)


def export_dcs_diff_lua(cfg: dict) -> str:
    """Generate a starter DCS World input .diff.lua file from FlightDeck bindings."""
    axis_map, action_btn = _collect_bindings(cfg)
    lines = [
        "-- Generated by VKB FlightDeck (starter DCS World .diff.lua)",
        "local diff = {",
        '\t["axisDiffs"] = {',
    ]
    for role, (key, joy_ax) in _AXIS_DCS_MAP.items():
        if role not in axis_map:
            continue
        lines += [
            f'\t\t["{key}"] = {{',
            '\t\t\t["added"] = {',
            '\t\t\t\t[1] = {',
            f'\t\t\t\t\t["key"] = "{joy_ax}",',
            "\t\t\t\t},",
            "\t\t\t},",
            f'\t\t\t["name"] = "{role}",',
            "\t\t},",
        ]
    lines += ["\t},", '\t["keyDiffs"] = {']
    key_defs = [
        ("d84pnilu84cdnilvd1vpnilvu0", "A", "Weapon Fire / Gun"),
        ("d350pnilu351cdnilvd1vpnilvu0", "B", "Weapon Release / Missile"),
        ("d101pnilunilcdnilvd1vpnilvu0", "X", "Switch Weapon"),
        ("d86pnilunilcdnilvd1vpnilvu0", "Y", "Target Next"),
        ("d176pnilunilcdnilvd1vpnilvu0", "FLARES", "Countermeasures / Flares"),
        ("d68pnilunilcdnilvd1vpnilvu0", "KB_G", "Landing Gear Toggle"),
        ("d72pnilunilcdnilvd1vpnilvu0", "KB_F", "Flaps Toggle"),
    ]
    for dcs_id, act, label in key_defs:
        b = action_btn.get(act)
        if b is None:
            continue
        lines += [
            f'\t\t["{dcs_id}"] = {{',
            '\t\t\t["added"] = {',
            '\t\t\t\t[1] = {',
            f'\t\t\t\t\t["key"] = "JOY_BTN{b}",',
            "\t\t\t\t},",
            "\t\t\t},",
            f'\t\t\t["name"] = "{label}",',
            "\t\t},",
        ]
    lines += ["\t},", "}", "return diff", ""]
    return "\n".join(lines)


def export_sim_profile(cfg: dict, target: str) -> tuple[str, str, str]:
    """Return (filename, content_type, body_text) for target in elite|starcitizen|dcs."""
    t = str(target or "").strip().lower()
    if t in ("elite", "ed", "binds"):
        return "VKB-FlightDeck.4.1.binds", "application/xml; charset=utf-8", export_elite_binds(cfg)
    if t in ("starcitizen", "sc", "xml"):
        return "layout_vkb_flightdeck_exported.xml", "application/xml; charset=utf-8", export_star_citizen_xml(cfg)
    if t in ("dcs", "lua"):
        return "vkb_flightdeck_dcs.diff.lua", "text/plain; charset=utf-8", export_dcs_diff_lua(cfg)
    raise ValueError(f"Unsupported export target: {target!r} (expected elite, starcitizen, or dcs)")
