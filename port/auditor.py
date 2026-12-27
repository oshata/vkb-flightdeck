"""Binding Coverage & Dead-Button Auditor for VKB FlightDeck.

Analyzes a FlightDeck configuration to report:
- Physical button & axis coverage % per controller (stick / throttle)
- Unbound physical controls with their VKB diagram slot names
- Essential sim-action coverage for the active game + 1-click Auto-Assign suggestions
- Housekeeping warnings (unused macros, enabled empty detents, same-side duplicates)
"""

from __future__ import annotations

import copy

# Mirrors GAMES[gid].checklist in ui/js/01-catalog.js
GAME_CHECKLISTS: dict[str, list[tuple[str, list[str]]]] = {
    "ac8": [
        ("Gun", ["A"]),
        ("Missile", ["B"]),
        ("Sp.Wpn", ["X"]),
        ("Target", ["Y"]),
        ("Yaw", ["LB", "RB", "TWIST_YAW", "RUDDER_YAW"]),
        ("High-G", ["HIGH_G"]),
        ("Flares", ["FLARES"]),
        ("D-Pad", ["DPAD"]),
    ],
    "acz": [
        ("Gun", ["A"]),
        ("Missile", ["B"]),
        ("Sp.Wpn", ["X"]),
        ("Target", ["Y"]),
        ("Yaw", ["LB", "RB", "TWIST_YAW", "RUDDER_YAW"]),
        ("Autopilot", ["HIGH_G"]),
        ("Wingman", ["DPAD"]),
        ("Throttle", ["THROTTLE"]),
    ],
    "pw": [
        ("Gun", ["A"]),
        ("Weapon", ["B"]),
        ("Cycle", ["X"]),
        ("Target", ["Y"]),
        ("Yaw", ["LB", "RB", "TWIST_YAW", "RUDDER_YAW"]),
        ("AOA", ["HIGH_G"]),
        ("Flares", ["FLARES"]),
        ("Throttle", ["THROTTLE"]),
    ],
    "sws": [
        ("Lasers", ["A"]),
        ("Aux L", ["B"]),
        ("Aux R", ["X"]),
        ("Target", ["Y"]),
        ("Boost/Drift", ["HIGH_G"]),
        ("Counter", ["FLARES"]),
        ("Power Hat", ["DPAD"]),
        ("Throttle", ["THROTTLE"]),
    ],
    "dcs": [
        ("Cannon", ["A"]),
        ("Release", ["B"]),
        ("Pitch/Roll", ["LX", "LY"]),
        ("Rudder", ["TWIST_YAW", "RUDDER_YAW"]),
        ("Throttle", ["THROTTLE"]),
        ("Trim Hat", ["DPAD"]),
        ("CMDS", ["FLARES"]),
    ],
    "elite": [
        ("Primary", ["A"]),
        ("Secondary", ["B"]),
        ("Boost", ["RB"]),
        ("FA-Off", ["HIGH_G"]),
        ("Roll/Pitch", ["LX", "LY"]),
        ("Yaw", ["TWIST_YAW", "RUDDER_YAW"]),
        ("Pips Hat", ["DPAD"]),
        ("Throttle", ["THROTTLE"]),
    ],
    "msfs": [
        ("Brakes", ["A"]),
        ("Gear", ["B"]),
        ("Flaps", ["X", "Y"]),
        ("Aileron/Elev", ["LX", "LY"]),
        ("Rudder", ["TWIST_YAW", "RUDDER_YAW"]),
        ("Throttle", ["THROTTLE"]),
        ("Trim", ["DPAD"]),
    ],
    "wt": [
        ("Guns", ["A"]),
        ("Cannons", ["B"]),
        ("Ordnance", ["X"]),
        ("Lock", ["Y"]),
        ("Roll/Pitch", ["LX", "LY"]),
        ("Rudder", ["TWIST_YAW", "RUDDER_YAW"]),
        ("Throttle", ["THROTTLE"]),
    ],
    "il2": [
        ("MG", ["A"]),
        ("Cannon", ["B"]),
        ("Bombs", ["X"]),
        ("Aileron/Elev", ["LX", "LY"]),
        ("Rudder", ["TWIST_YAW", "RUDDER_YAW"]),
        ("Throttle", ["THROTTLE"]),
        ("Trim", ["DPAD"]),
    ],
    "sc": [
        ("Weapon 1", ["A"]),
        ("Weapon 2", ["B"]),
        ("Pitch/Yaw/Roll", ["LX", "LY", "TWIST_YAW"]),
        ("Strafe 6DoF", ["STRAFE_X", "STRAFE_Y", "STRAFE_Z"]),
        ("Boost", ["RB"]),
        ("Decoy", ["FLARES"]),
    ],
    "elite_hosas": [
        ("Primary", ["A"]),
        ("Secondary", ["B"]),
        ("FA-Off", ["HIGH_G"]),
        ("Strafe 6DoF", ["STRAFE_X", "STRAFE_Y", "STRAFE_Z"]),
        ("Pips Hat", ["DPAD"]),
    ],
    "generic": [
        ("Trigger", ["A"]),
        ("Sec", ["B"]),
        ("Roll/Pitch", ["LX", "LY"]),
        ("Yaw", ["TWIST_YAW", "RUDDER_YAW", "LB", "RB"]),
        ("Throttle", ["THROTTLE"]),
        ("Hat", ["DPAD"]),
    ],
}

AXIS_ROLES = {
    "LX",
    "LY",
    "RX",
    "RY",
    "TWIST_YAW",
    "RUDDER_YAW",
    "THROTTLE",
    "THROTTLE_L",
    "THROTTLE_R",
    "AUX_SLIDER",
    "STRAFE_X",
    "STRAFE_Y",
    "STRAFE_Z",
    "MOUSE_X",
    "MOUSE_Y",
}

_THROTTLE_PREFERRED_ACTIONS = {"FLARES", "HIGH_G", "RB", "LB", "THROTTLE", "STRAFE_X", "STRAFE_Y", "STRAFE_Z"}
_DEFAULT_AXIS_FOR_ROLE = {
    "LX": ("stick", "ABS_X"),
    "LY": ("stick", "ABS_Y"),
    "TWIST_YAW": ("stick", "ABS_RZ"),
    "RUDDER_YAW": ("stick", "ABS_RZ"),
    "THROTTLE": ("throttle", "ABS_X"),
    "STRAFE_X": ("throttle", "ABS_X"),
    "STRAFE_Z": ("throttle", "ABS_Y"),
    "STRAFE_Y": ("throttle", "ABS_RZ"),
}


def _btn_sort_key(b: str) -> tuple[int, str]:
    try:
        return (0, f"{int(b):05d}")
    except ValueError:
        return (1, str(b))


def _collect_bound_actions(cfg: dict) -> set[str]:
    """Return every active action/role/hat bound across stick, throttle, aux, tempo, detents, and bands."""
    found: set[str] = set()
    aux_model = str((cfg.get("settings") or {}).get("aux_model") or "none")
    active_sides = ("stick", "throttle", "aux") if aux_model != "none" else ("stick", "throttle")
    for side in active_sides:
        dev = cfg.get(side) or {}
        for act in (dev.get("buttons") or {}).values():
            if act and act != "NONE":
                found.add(str(act))
        for act in (dev.get("shift_buttons") or {}).values():
            if act and act != "NONE":
                found.add(str(act))
        for role in (dev.get("axes") or {}).values():
            if role and role != "NONE":
                found.add(str(role))
        hat = str(dev.get("hat") or "NONE")
        if hat and hat != "NONE":
            found.add(hat)
        for rule in ((cfg.get("tempo") or {}).get(side) or {}).values():
            if isinstance(rule, dict):
                for k in ("short", "long"):
                    val = str(rule.get(k) or "")
                    if val and val != "NONE":
                        found.add(val)
    for z in ((cfg.get("throttle_detents") or {}).get("zones") or []):
        if isinstance(z, dict):
            act = str(z.get("action") or "")
            if act and act != "NONE":
                found.add(act)
    for b in (cfg.get("axis_bands") or []):
        if isinstance(b, dict) and b.get("enabled", True):
            act = str(b.get("action") or "")
            if act and act != "NONE":
                found.add(act)
    return found


def _side_slot_inventory(cfg: dict, side: str) -> tuple[dict[str, str], dict[str, str]]:
    """Return (btn_to_slot, axis_to_slot) maps for a controller side."""
    btn_to_slot: dict[str, str] = {}
    axis_to_slot: dict[str, str] = {}
    slots = ((cfg.get("pdf_slots") or {}).get(side) or {})
    for sid, meta in slots.items():
        if not isinstance(meta, dict):
            continue
        mtype = meta.get("type")
        if mtype == "btn" and meta.get("btn"):
            b = str(meta["btn"])
            btn_to_slot.setdefault(b, str(sid))
        elif mtype == "axis" and meta.get("axis"):
            ax = str(meta["axis"])
            axis_to_slot.setdefault(ax, str(sid))

    # Fallback inventory when a stripped config has no pdf_slots populated
    if not btn_to_slot:
        default_count = 29 if side == "stick" else 24
        for i in range(1, default_count + 1):
            btn_to_slot[str(i)] = f"B{i}"
    if not axis_to_slot:
        default_axes = ("ABS_X", "ABS_Y", "ABS_RZ", "ABS_Z", "ABS_RX", "ABS_RY") if side == "stick" else ("ABS_X", "ABS_Y", "ABS_RX", "ABS_RY")
        for ax in default_axes:
            axis_to_slot[ax] = ax

    # Also include any bound buttons/axes outside pdf_slots so counts stay honest
    dev = cfg.get(side) or {}
    for b in list((dev.get("buttons") or {}).keys()) + list((dev.get("shift_buttons") or {}).keys()):
        btn_to_slot.setdefault(str(b), f"B{b}")
    for ax in (dev.get("axes") or {}).keys():
        axis_to_slot.setdefault(str(ax), str(ax))
    return btn_to_slot, axis_to_slot


def _is_button_bound(cfg: dict, side: str, btn: str) -> bool:
    dev = cfg.get(side) or {}
    act = str((dev.get("buttons") or {}).get(btn) or "")
    sact = str((dev.get("shift_buttons") or {}).get(btn) or "")
    trule = ((cfg.get("tempo") or {}).get(side) or {}).get(btn)
    has_tempo = isinstance(trule, dict) and bool(
        (trule.get("short") and trule.get("short") != "NONE")
        or (trule.get("long") and trule.get("long") != "NONE")
    )
    return bool((act and act != "NONE") or (sact and sact != "NONE") or has_tempo)


def audit_bindings(cfg: dict) -> dict:
    """Audit binding coverage, dead/unbound controls, missing essentials, and housekeeping issues."""
    settings = cfg.get("settings") or {}
    game_id = str(settings.get("game") or "ac8")
    if game_id not in GAME_CHECKLISTS:
        game_id = "generic"
    output_mode = str(settings.get("output_mode") or "xbox")

    sides_report: dict[str, dict] = {}
    unbound_pools: dict[str, list[dict]] = {}
    total_btns = 0
    bound_btns = 0

    for side in ("stick", "throttle"):
        dev = cfg.get(side) or {}
        btn_to_slot, axis_to_slot = _side_slot_inventory(cfg, side)
        unbound_slots: list[dict] = []
        s_bound = 0
        for b in sorted(btn_to_slot.keys(), key=_btn_sort_key):
            if _is_button_bound(cfg, side, b):
                s_bound += 1
            else:
                unbound_slots.append({"side": side, "btn": b, "slot": btn_to_slot[b]})
        s_total = len(btn_to_slot)
        total_btns += s_total
        bound_btns += s_bound

        axes_map = dev.get("axes") or {}
        bound_axes = sum(1 for ax in axis_to_slot if axes_map.get(ax) and axes_map.get(ax) != "NONE")
        total_axes = len(axis_to_slot)

        sides_report[side] = {
            "bound_buttons": s_bound,
            "total_buttons": s_total,
            "coverage_pct": round((s_bound / s_total) * 100.0, 1) if s_total else 0.0,
            "unbound_count": len(unbound_slots),
            "unbound_slots": unbound_slots,
            "bound_axes": bound_axes,
            "total_axes": total_axes,
        }
        unbound_pools[side] = list(unbound_slots)

    overall_pct = round((bound_btns / total_btns) * 100.0, 1) if total_btns else 0.0

    # Essential checklist coverage + non-colliding auto-assign suggestions
    active_actions = _collect_bound_actions(cfg)
    covered: list[dict] = []
    missing: list[dict] = []
    claimed_btns: set[tuple[str, str]] = set()

    def _pick_free_btn(prefer_side: str) -> dict | None:
        order = [prefer_side, "throttle" if prefer_side == "stick" else "stick"]
        for s in order:
            for item in unbound_pools.get(s, []):
                key = (s, item["btn"])
                if key not in claimed_btns:
                    claimed_btns.add(key)
                    return item
        return None

    for label, keys in GAME_CHECKLISTS[game_id]:
        matched = [k for k in keys if k in active_actions]
        if matched:
            covered.append({"label": label, "keys": list(keys), "matched": matched})
            continue

        primary = keys[0]
        suggestion: dict | None = None
        if primary == "DPAD":
            suggestion = {
                "kind": "hat",
                "side": "stick",
                "action": "DPAD",
                "slot": "HAT",
                "summary": "Assign Stick HAT → DPAD",
            }
        elif primary in AXIS_ROLES:
            pref_side, pref_ax = _DEFAULT_AXIS_FOR_ROLE.get(primary, ("stick", "ABS_Z"))
            suggestion = {
                "kind": "axis",
                "side": pref_side,
                "axis": pref_ax,
                "action": primary,
                "slot": pref_ax,
                "summary": f"Assign {pref_side.title()} {pref_ax} → {primary}",
            }
        else:
            pref = "throttle" if primary in _THROTTLE_PREFERRED_ACTIONS else "stick"
            free = _pick_free_btn(pref)
            if free:
                suggestion = {
                    "kind": "btn",
                    "side": free["side"],
                    "btn": free["btn"],
                    "slot": free["slot"],
                    "action": primary,
                    "summary": f"Assign {free['side'].title()} B{free['btn']} ({free['slot']}) → {primary}",
                }

        missing.append({
            "label": label,
            "keys": list(keys),
            "suggestion": suggestion,
        })

    # Housekeeping: unused macros
    macros = cfg.get("macros") or {}
    used_macros = {a[6:] for a in active_actions if a.startswith("MACRO:")}
    unused_macros = sorted(m for m in macros.keys() if m not in used_macros)

    # Housekeeping: enabled detents with 0 zones
    detents = cfg.get("throttle_detents") or {}
    empty_detents = bool(detents.get("enabled") and not (detents.get("zones") or []))

    # Housekeeping: same-side duplicate button actions on normal layer
    overlaps: list[dict] = []
    for side in ("stick", "throttle"):
        dev = cfg.get(side) or {}
        by_act: dict[str, list[str]] = {}
        for b, act in (dev.get("buttons") or {}).items():
            if not act or act in ("NONE", "SHIFT", "SHIFT_TOGGLE"):
                continue
            by_act.setdefault(str(act), []).append(str(b))
        for act, btns in sorted(by_act.items()):
            if len(btns) >= 2:
                btns_sorted = sorted(btns, key=_btn_sort_key)
                overlaps.append({
                    "side": side,
                    "action": act,
                    "buttons": [f"B{b}" for b in btns_sorted],
                })

    essential_total = len(covered) + len(missing)
    essential_pct = round((len(covered) / essential_total) * 100.0, 1) if essential_total else 100.0

    return {
        "game": game_id,
        "output_mode": output_mode,
        "overall_coverage_pct": overall_pct,
        "bound_buttons": bound_btns,
        "total_buttons": total_btns,
        "sides": sides_report,
        "essential": {
            "covered": covered,
            "missing": missing,
            "covered_count": len(covered),
            "total_count": essential_total,
            "coverage_pct": essential_pct,
        },
        "warnings": {
            "unused_macros": unused_macros,
            "empty_detents": empty_detents,
            "overlaps": overlaps,
        },
    }


def apply_audit_suggestion(cfg: dict, suggestion: dict) -> dict:
    """Return a deep-copied config with one auditor suggestion applied."""
    out = copy.deepcopy(cfg)
    if not isinstance(suggestion, dict):
        return out
    kind = str(suggestion.get("kind") or "")
    side = str(suggestion.get("side") or "stick")
    if side not in ("stick", "throttle", "aux"):
        return out
    dev = out.setdefault(side, {"buttons": {}, "shift_buttons": {}, "axes": {}, "hat": "NONE"})
    action = str(suggestion.get("action") or "")
    if not action or action == "NONE":
        return out
    if kind == "btn":
        btn = str(suggestion.get("btn") or "")
        if btn:
            dev.setdefault("buttons", {})[btn] = action
    elif kind == "axis":
        axis = str(suggestion.get("axis") or "")
        if axis:
            dev.setdefault("axes", {})[axis] = action
    elif kind == "hat":
        dev["hat"] = action
    return out
