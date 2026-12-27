"""Offline virtual input simulator for testing curves, detents, bands, Shift, ramps, POV, and /hud unplugged."""
from __future__ import annotations

import math

from port.led import compute_reactive_led_entries

_RAMP_ACTIONS = {
    "RAMP_1_INC": (1, 1),
    "RAMP_1_DEC": (1, -1),
    "RAMP_1_RESET": (1, 0),
    "RAMP_2_INC": (2, 1),
    "RAMP_2_DEC": (2, -1),
    "RAMP_2_RESET": (2, 0),
}

_POV_LABELS = {
    (0, 0): "CENTER",
    (0, -1): "N",
    (1, -1): "NE",
    (1, 0): "E",
    (1, 1): "SE",
    (0, 1): "S",
    (-1, 1): "SW",
    (-1, 0): "W",
    (-1, -1): "NW",
}


def eval_curve_points(mag: float, points) -> float:
    """Piecewise-linear interpolation over normalized (x, y) curve points."""
    m = max(0.0, min(1.0, float(mag)))
    if not isinstance(points, (list, tuple)) or not points:
        return m
    pts = []
    for p in points:
        try:
            px, py = float(p[0]), float(p[1])
        except Exception:
            continue
        if math.isfinite(px) and math.isfinite(py):
            pts.append((max(0.0, min(1.0, px)), max(0.0, min(1.0, py))))
    if not pts:
        return m
    pts.sort(key=lambda item: item[0])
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
            return y0 + ((m - x0) / (x1 - x0)) * (y1 - y0)
    return pts[-1][1]


def scale_centered_norm(
    norm: float,
    deadzone: float = 0.04,
    expo: float = 1.0,
    saturation: float = 1.0,
    points=None,
    neg_expo=None,
    neg_saturation=None,
) -> int:
    """Scale a normalized [-1.0, 1.0] axis value to [-32767, 32767]."""
    n = max(-1.0, min(1.0, float(norm or 0.0)))
    dz = max(0.0, min(0.25, float(deadzone or 0.0)))
    if abs(n) < dz:
        return 0
    sign = 1.0 if n > 0 else -1.0
    eff_expo = float(neg_expo) if (n < 0 and neg_expo is not None) else float(expo)
    eff_sat = float(neg_saturation) if (n < 0 and neg_saturation is not None) else float(saturation)
    mag = max(0.0, min(1.0, (abs(n) - dz) / max(1e-6, 1.0 - dz)))
    if points:
        mag = eval_curve_points(mag, points)
    elif eff_expo != 1.0:
        mag = math.pow(mag, max(0.5, min(3.0, eff_expo)))
    sat = max(0.2, min(1.0, eff_sat))
    return int(round(sign * mag * sat * 32767))


def eval_detents(thr_norm: float, detents_cfg: dict | None) -> tuple[float, list[str], list[str]]:
    """Return (shaped_norm, active_detent_names, triggered_actions)."""
    raw = max(0.0, min(1.0, float(thr_norm or 0.0)))
    if not isinstance(detents_cfg, dict) or not detents_cfg.get("enabled"):
        return raw, [], []
    zones = detents_cfg.get("zones") or []
    if not isinstance(zones, list) or not zones:
        return raw, [], []
    shaped = raw
    names: list[str] = []
    actions: list[str] = []
    for idx, z in enumerate(zones):
        if not isinstance(z, dict):
            continue
        pos = max(0.0, min(1.0, float(z.get("pos", 0.5))))
        half = max(0.0, min(0.5, float(z.get("width", 0.04))))
        mode = str(z.get("mode", "in")).strip().lower()
        hit = False
        if mode == "below":
            hit = raw <= (pos + half)
        elif mode == "above":
            hit = raw >= (pos - half)
        else:
            hit = abs(raw - pos) <= half
        if hit:
            names.append(str(z.get("name") or f"Detent {idx + 1}"))
            snap = z.get("snap")
            if isinstance(snap, (int, float)):
                shaped = max(0.0, min(1.0, float(snap)))
            act = str(z.get("action") or "").strip()
            if act and act != "NONE":
                actions.append(act)
    return shaped, names, actions


def eval_axis_bands(norm: float, bands: list[dict] | None) -> list[str]:
    """Return active band action names for a normalized [0.0, 1.0] axis."""
    if not bands:
        return []
    n = max(0.0, min(1.0, float(norm or 0.0)))
    out: list[str] = []
    for b in bands:
        if not isinstance(b, dict) or not b.get("enabled", True):
            continue
        lo = float(b.get("min", 0.0))
        hi = float(b.get("max", 1.0))
        if lo <= n <= hi:
            act = str(b.get("action") or "").strip()
            if act and act != "NONE":
                out.append(act)
    return out


def _curve_for_role(cfg: dict, role: str, default_dz: float, default_expo: float):
    curves = cfg.get("axis_curves") if isinstance(cfg.get("axis_curves"), dict) else {}
    c = curves.get(role) if isinstance(curves, dict) else None
    if not isinstance(c, dict):
        return default_dz, default_expo, 1.0, None, None, None
    dz = max(0.0, min(0.25, float(c.get("deadzone", default_dz))))
    expo = max(0.5, min(3.0, float(c.get("expo", default_expo))))
    sat = max(0.2, min(1.0, float(c.get("saturation", 1.0))))
    raw_pts = c.get("points")
    pts = raw_pts if (isinstance(raw_pts, list) and len(raw_pts) >= 2) else None
    ne = c.get("neg_expo")
    ns = c.get("neg_saturation")
    neg_expo = max(0.5, min(3.0, float(ne))) if isinstance(ne, (int, float)) else None
    neg_sat = max(0.2, min(1.0, float(ns))) if isinstance(ns, (int, float)) else None
    return dz, expo, sat, pts, neg_expo, neg_sat


def _ramp_cfg_for(cfg: dict, rid: int) -> dict:
    ramps = cfg.get("button_ramps") if isinstance(cfg.get("button_ramps"), list) else []
    for r in ramps:
        if isinstance(r, dict) and int(r.get("id", 0)) == rid:
            return r
    return {"id": rid, "target_axis": "AUX_SLIDER" if rid == 1 else "RY", "rate": 0.45, "default_val": 0.5}


def simulate_inputs(cfg: dict, sim_state: dict) -> dict:
    """Evaluate synthetic inputs against cfg and return a telemetry-compatible output dict."""
    c = cfg if isinstance(cfg, dict) else {}
    s = sim_state if isinstance(sim_state, dict) else {}
    settings = c.get("settings") if isinstance(c.get("settings"), dict) else {}

    mode = str(settings.get("output_mode") or "xbox").lower()
    dz = float(settings.get("deadzone", 0.04))
    expo = float(settings.get("expo", 1.25))
    twist_th = float(settings.get("twist_threshold", 0.30))

    sx = max(-1.0, min(1.0, float(s.get("stick_x", 0.0) or 0.0)))
    sy = max(-1.0, min(1.0, float(s.get("stick_y", 0.0) or 0.0)))
    tw = max(-1.0, min(1.0, float(s.get("twist", 0.0) or 0.0)))
    aux_in = max(-1.0, min(1.0, float(s.get("aux_rudder", 0.0) or 0.0)))
    thr_in = max(0.0, min(1.0, float(s.get("throttle", 0.0) or 0.0)))
    hat_x = max(-1, min(1, int(s.get("hat_x", 0) or 0)))
    hat_y = max(-1, min(1, int(s.get("hat_y", 0) or 0)))
    pov_label = _POV_LABELS.get((hat_x, hat_y), "CENTER")

    held_map: dict[str, list[str]] = {"stick": [], "throttle": [], "aux": []}
    raw_pressed = s.get("pressed") or []
    for item in raw_pressed:
        if isinstance(item, dict):
            side = str(item.get("side") or "stick")
            bstr = str(item.get("btn") or "").strip()
            if side in held_map and bstr and bstr not in held_map[side]:
                held_map[side].append(bstr)

    # Determine effective Shift state (explicit sticky toggle or held SHIFT/SHIFT_TOGGLE button)
    effective_shift = bool(s.get("shift_held", False))
    for side in ("stick", "throttle", "aux"):
        bmap = ((c.get(side) or {}).get("buttons")) or {}
        for b in held_map[side]:
            act = str(bmap.get(b) or "")
            if act in ("SHIFT", "SHIFT_TOGGLE"):
                effective_shift = True

    out_btns: list[str] = []
    for side in ("stick", "throttle", "aux"):
        dev = c.get(side) or {}
        n_map = dev.get("buttons") or {}
        sh_map = dev.get("shift_buttons") or {}
        for b in held_map[side]:
            act = ""
            if effective_shift:
                act = str(sh_map.get(b) or "")
            if not act:
                act = str(n_map.get(b) or "")
            if act and act not in ("NONE", "SHIFT", "SHIFT_TOGGLE") and act not in out_btns:
                out_btns.append(act)

    # Curves for Stick X / Y / Twist / Aux Rudder
    lx_dz, lx_ex, lx_sat, lx_pts, lx_ne, lx_ns = _curve_for_role(c, "LX", dz, expo)
    lx = scale_centered_norm(sx, lx_dz, lx_ex, lx_sat, lx_pts, lx_ne, lx_ns)

    ly_dz, ly_ex, ly_sat, ly_pts, ly_ne, ly_ns = _curve_for_role(c, "LY", dz, expo)
    ly = scale_centered_norm(sy, ly_dz, ly_ex, ly_sat, ly_pts, ly_ne, ly_ns)
    if settings.get("invert_y", False):
        ly = -ly if ly != -32768 else 32767

    tw_dz, tw_ex, tw_sat, tw_pts, tw_ne, tw_ns = _curve_for_role(c, "TWIST_YAW", dz, expo)
    tw_scaled = scale_centered_norm(tw, tw_dz, tw_ex, tw_sat, tw_pts, tw_ne, tw_ns)
    if settings.get("invert_rudder", False):
        tw_scaled = -tw_scaled if tw_scaled != -32768 else 32767

    ax_dz, ax_ex, ax_sat, ax_pts, ax_ne, ax_ns = _curve_for_role(c, "RUDDER_YAW", dz, expo)
    aux_scaled = scale_centered_norm(aux_in, ax_dz, ax_ex, ax_sat, ax_pts, ax_ne, ax_ns)
    if settings.get("invert_rudder", False):
        aux_scaled = -aux_scaled if aux_scaled != -32768 else 32767

    # Combine twist and aux rudder (prefer whichever has larger deflection)
    yaw_scaled = aux_scaled if abs(aux_in) > abs(tw) else tw_scaled

    rx = 0
    ry = 0
    if mode in ("hotas", "thrustmaster"):
        rx = yaw_scaled
    else:
        eff_yaw_norm = aux_in if abs(aux_in) > abs(tw) else tw
        if settings.get("invert_rudder", False):
            eff_yaw_norm = -eff_yaw_norm
        if eff_yaw_norm > twist_th and "LB" not in out_btns:
            out_btns.append("LB")
        elif eff_yaw_norm < -twist_th and "RB" not in out_btns:
            out_btns.append("RB")

    # Throttle + detents
    thr_raw = (1.0 - thr_in) if settings.get("invert_throttle", False) else thr_in
    thr_shaped, detent_names, detent_actions = eval_detents(thr_raw, c.get("throttle_detents"))
    t_dz, t_ex, t_sat, t_pts, _t_ne, _t_ns = _curve_for_role(c, "THROTTLE", 0.0, 1.0)
    t_out = thr_shaped
    if t_dz > 0.0:
        t_out = 0.0 if t_out <= t_dz else min(1.0, (t_out - t_dz) / max(1e-6, 1.0 - t_dz))
    if t_pts:
        t_out = eval_curve_points(t_out, t_pts)
    elif t_ex != 1.0:
        t_out = math.pow(max(0.0, t_out), t_ex)
    t_out = max(0.0, min(1.0, t_out * t_sat))

    lt = 0
    rt = 0
    if mode in ("hotas", "thrustmaster"):
        rt = int(round(t_out * 255))
    else:
        center = max(0.1, min(0.9, float(settings.get("throttle_center", 0.50))))
        db = max(0.0, min(0.25, float(settings.get("throttle_deadband", 0.05))))
        if t_out >= center + db:
            rt = int(round(min(1.0, (t_out - (center + db)) / max(1e-6, 1.0 - (center + db))) * 255))
        elif t_out <= center - db:
            if not (settings.get("throttle_idle_cutoff", False) and t_out <= 0.04):
                lt = int(round(min(1.0, ((center - db) - t_out) / max(1e-6, center - db)) * 255))
        if settings.get("smart_high_g", False) and abs(ly / 32767.0) > 0.85 and (lt > 0 or rt > 0):
            lt = max(lt, 220)
            rt = max(rt, 220)
            if "HIGH_G" not in out_btns:
                out_btns.append("HIGH_G")

    for dact in detent_actions:
        if dact == "LT":
            lt = 255
        elif dact == "RT":
            rt = 255
        elif dact == "HIGH_G":
            lt = 255
            rt = 255
            if "HIGH_G" not in out_btns:
                out_btns.append("HIGH_G")
        elif dact not in out_btns:
            out_btns.append(dact)

    # Axis bands across simulated axes
    all_bands = c.get("axis_bands") if isinstance(c.get("axis_bands"), list) else []
    axis_norm_pairs = {
        ("stick", "ABS_X"): (sx + 1.0) * 0.5,
        ("stick", "ABS_Y"): (sy + 1.0) * 0.5,
        ("stick", "ABS_RZ"): (tw + 1.0) * 0.5,
        ("throttle", "ABS_X"): thr_raw,
        ("throttle", "ABS_Y"): thr_raw,
        ("aux", "ABS_Z"): (aux_in + 1.0) * 0.5,
        ("aux", "ABS_RZ"): (aux_in + 1.0) * 0.5,
    }
    active_bands: list[str] = []
    for (side, ax_name), norm01 in axis_norm_pairs.items():
        matching = [b for b in all_bands if isinstance(b, dict) and b.get("side") == side and b.get("axis") == ax_name]
        for act in eval_axis_bands(norm01, matching):
            if act not in active_bands:
                active_bands.append(act)
            if act not in out_btns:
                out_btns.append(act)

    # Button-to-axis ramp simulation
    raw_ramps = s.get("ramp_values") if isinstance(s.get("ramp_values"), dict) else {}
    ramp_dt = max(0.0, min(1.0, float(s.get("ramp_step_dt", 0.0) or 0.0)))
    ramp_values = {
        "1": max(0.0, min(1.0, float(raw_ramps.get("1", raw_ramps.get(1, _ramp_cfg_for(c, 1).get("default_val", 0.5)))))),
        "2": max(0.0, min(1.0, float(raw_ramps.get("2", raw_ramps.get(2, _ramp_cfg_for(c, 2).get("default_val", 0.5)))))),
    }
    ramp_stepped_ids: set[str] = set()
    for act in list(out_btns):
        if act in _RAMP_ACTIONS:
            rid, direction = _RAMP_ACTIONS[act]
            rkey = str(rid)
            rcfg = _ramp_cfg_for(c, rid)
            if direction == 0:
                ramp_values[rkey] = max(0.0, min(1.0, float(rcfg.get("default_val", 0.5))))
                ramp_stepped_ids.add(rkey)
            elif ramp_dt > 0.0:
                rate = max(0.05, min(2.0, float(rcfg.get("rate", 0.45))))
                ramp_values[rkey] = round(max(0.0, min(1.0, ramp_values[rkey] + direction * rate * ramp_dt)), 4)
                ramp_stepped_ids.add(rkey)

    for rkey in ("1", "2"):
        rcfg = _ramp_cfg_for(c, int(rkey))
        nv = ramp_values[rkey]
        is_default = abs(nv - float(rcfg.get("default_val", 0.5))) <= 1e-4
        if rkey not in ramp_stepped_ids and is_default:
            continue
        target = str(rcfg.get("target_axis") or "").upper()
        if target == "AUX_SLIDER" and not abs(aux_in) > 0.01:
            aux_scaled = int(round((nv * 2.0 - 1.0) * 32767))
        elif target == "RX":
            rx = int(round((nv * 2.0 - 1.0) * 32767))
        elif target == "RY":
            ry = int(round((nv * 2.0 - 1.0) * 32767))
        elif target == "THROTTLE" and rkey in ramp_stepped_ids:
            rt = int(round(nv * 255))

    # Optional synthetic sim telemetry annunciators (for previewing /hud, OBS & sim-synced LEDs unplugged)
    raw_sim = s.get("sim_telemetry") if isinstance(s.get("sim_telemetry"), dict) else {}
    sim_tel_flags = {
        "gear": bool(raw_sim.get("gear", False)),
        "flaps": bool(raw_sim.get("flaps", False)),
        "hardpoints": bool(raw_sim.get("hardpoints", False)),
        "supercruise": bool(raw_sim.get("supercruise", False)),
        "cargo_scoop": bool(raw_sim.get("cargo_scoop", False)),
        "fa_off": bool(raw_sim.get("fa_off", False)),
        "afterburner": bool(raw_sim.get("afterburner", False)),
        "airbrake": bool(raw_sim.get("airbrake", False)),
        "master_caution": bool(raw_sim.get("master_caution", False)),
        "overheating": bool(raw_sim.get("overheating", False)),
    }
    sim_aircraft = str(raw_sim.get("aircraft") or "").strip()[:48]
    sim_name = str(raw_sim.get("sim") or "sim").strip()[:24]
    sim_connected = bool(raw_sim.get("connected", False) or any(sim_tel_flags.values()) or sim_aircraft)
    sim_telemetry = {
        "connected": sim_connected,
        "sim": sim_name if sim_connected else "",
        "aircraft": sim_aircraft,
        **sim_tel_flags,
    }

    reactive_key = compute_reactive_led_entries({
        "paused": False,
        "shift_held": effective_shift,
        "active_detents": detent_names,
        "a1_mode": "analog",
        "sim_telemetry": sim_telemetry if sim_connected else {},
    })[0]

    axes_raw = {
        "stick": {
            "ABS_X": {"val": int(round((sx + 1.0) * 2047.5)), "min": 0, "max": 4095},
            "ABS_Y": {"val": int(round((sy + 1.0) * 2047.5)), "min": 0, "max": 4095},
            "ABS_RZ": {"val": int(round((tw + 1.0) * 2047.5)), "min": 0, "max": 4095},
        },
        "throttle": {
            "ABS_X": {"val": int(round(thr_raw * 4095)), "min": 0, "max": 4095},
        },
        "aux": {
            "ABS_Z": {"val": int(round((aux_in + 1.0) * 2047.5)), "min": 0, "max": 4095},
        },
    }

    return {
        "sim_active": True,
        "output_mode": mode,
        "shift_held": effective_shift,
        "throttle_norm": round(thr_raw, 4),
        "pov_label": pov_label,
        "active_detents": detent_names,
        "active_bands": active_bands,
        "ramp_values": ramp_values,
        "reactive_state": reactive_key,
        "sim_telemetry": sim_telemetry,
        "xbox": {
            "lx": lx,
            "ly": ly,
            "rx": rx,
            "ry": ry,
            "lt": lt,
            "rt": rt,
            "aux": aux_scaled if (mode == "hotas" or abs(aux_in) > 0.01) else 0,
            "buttons": out_btns,
            "dpad": [hat_x, hat_y],
        },
        "held": held_map,
        "axes_raw": axes_raw,
    }
