"""Community profile share codes (VKB1:...) and dark-mode vector SVG kneeboard export."""
from __future__ import annotations

import base64
import json
import xml.sax.saxutils as saxutils
import zlib

SHARE_PREFIX = "VKB1:"
MAX_DECOMPRESSED_BYTES = 512 * 1024
_SHARE_SECTIONS = (
    "settings",
    "stick",
    "throttle",
    "aux",
    "tempo",
    "macros",
    "detents",
    "mode_dial",
    "axis_curves",
    "reactive_led_palette",
    "axis_bands",
    "button_ramps",
)
_EXPECTED_KEYS = ("settings", "stick", "throttle")


def encode_share_code(cfg: dict) -> str:
    """Compactly encode a FlightDeck profile config as a pasteable VKB1:... share code."""
    if not isinstance(cfg, dict):
        raise ValueError("Configuration must be a dict")
    payload = {k: cfg[k] for k in _SHARE_SECTIONS if cfg.get(k)}
    if not any(k in payload for k in _EXPECTED_KEYS):
        payload["settings"] = dict(cfg.get("settings") or {})
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    compressed = zlib.compress(raw, level=9)
    b64 = base64.urlsafe_b64encode(compressed).decode("ascii").rstrip("=")
    return f"{SHARE_PREFIX}{b64}"


def decode_share_code(code: str) -> dict:
    """Decode and validate a VKB1:... share code into a config dictionary."""
    if not isinstance(code, str):
        raise ValueError("Share code must be a string")
    cleaned = "".join(code.split())
    if not cleaned.startswith(SHARE_PREFIX):
        raise ValueError(f"Invalid share code: expected prefix '{SHARE_PREFIX}'")
    b64_part = cleaned[len(SHARE_PREFIX):]
    if not b64_part:
        raise ValueError("Share code payload is empty")
    padded = b64_part + ("=" * (-len(b64_part) % 4))
    try:
        compressed = base64.urlsafe_b64decode(padded.encode("ascii"))
    except Exception as exc:
        raise ValueError(f"Invalid base64 in share code: {exc}") from exc
    try:
        decomp = zlib.decompressobj()
        raw = decomp.decompress(compressed, MAX_DECOMPRESSED_BYTES + 1)
        if len(raw) > MAX_DECOMPRESSED_BYTES or decomp.unconsumed_tail:
            raise ValueError("Share code exceeds maximum allowed size (512 KiB)")
        raw += decomp.flush()
        if len(raw) > MAX_DECOMPRESSED_BYTES:
            raise ValueError("Share code exceeds maximum allowed size (512 KiB)")
    except zlib.error as exc:
        raise ValueError(f"Invalid compressed data in share code: {exc}") from exc
    try:
        obj = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise ValueError(f"Invalid JSON in share code: {exc}") from exc
    if not isinstance(obj, dict) or not any(k in obj for k in _EXPECTED_KEYS):
        raise ValueError("Share code JSON does not look like a VKB FlightDeck profile")
    return obj


def _esc(text: object) -> str:
    return saxutils.escape(str(text), {'"': "&quot;", "'": "&apos;"})


def _collect_section_rows(cfg: dict, side: str) -> list[tuple[str, str, str]]:
    dev = cfg.get(side) or {}
    tempo_side = (cfg.get("tempo") or {}).get(side) or {}
    btns = dev.get("buttons") or {}
    shift_btns = dev.get("shift_buttons") or {}
    all_nums = sorted(
        {str(k) for k in btns} | {str(k) for k in shift_btns} | {str(k) for k in tempo_side},
        key=lambda x: (0, int(x)) if x.isdigit() else (1, x),
    )
    rows: list[tuple[str, str, str]] = []
    for b in all_nums:
        norm = btns.get(b) or "—"
        alts: list[str] = []
        if shift_btns.get(b):
            alts.append(f"Shift: {shift_btns[b]}")
        tr = tempo_side.get(b)
        if isinstance(tr, dict) and (tr.get("short") or tr.get("long")):
            alts.append(f"Tempo: {tr.get('short') or '-'} / {tr.get('long') or '-'}")
        rows.append((f"B{b}", str(norm), " | ".join(alts) or "—"))
    for ax, role in sorted((dev.get("axes") or {}).items()):
        if role and role != "NONE":
            rows.append((str(ax), str(role), "Axis"))
    hat = dev.get("hat")
    if hat and hat != "NONE":
        rows.append(("HAT", str(hat), "8-way POV"))
    return rows


def render_kneeboard_svg(cfg: dict, game_name: str = "") -> str:
    """Render a dark-mode 1200px-wide vector SVG kneeboard reference sheet."""
    settings = cfg.get("settings") or {}
    title = game_name or str(settings.get("game", "FlightDeck")).upper()
    mode = str(settings.get("output_mode", "xbox")).upper()
    stick_model = str(settings.get("stick_model", "gladiator_scg_rh"))
    thr_model = str(settings.get("throttle_model", "stecs_mini"))
    aux_model = str(settings.get("aux_model", "none"))

    cards: list[tuple[str, list[tuple[str, str, str]]]] = []
    for side, label in (("stick", "Stick Bindings"), ("throttle", "Throttle Bindings"), ("aux", "Pedals / Aux Bindings")):
        rows = _collect_section_rows(cfg, side)
        if rows:
            cards.append((label, rows))

    macro_rows: list[tuple[str, str, str]] = []
    for mname, spec in (cfg.get("macros") or {}).items():
        if isinstance(spec, dict):
            steps = spec.get("steps") or []
        elif isinstance(spec, list):
            steps = spec
        else:
            steps = []
        step_txt = " -> ".join(s if isinstance(s, str) else str(s.get("action", "")) for s in steps)
        macro_rows.append((str(mname), step_txt or "—", "Macro"))
    if macro_rows:
        cards.append(("Defined Macros", macro_rows))

    width = 1200
    margin = 32
    gap = 20
    col_w = (width - margin * 2 - gap) // 2
    row_h = 24
    card_hdr = 44

    # Lay out cards in 2 columns, tracking y cursor per column
    col_y = [116, 116]
    placed = []
    for card_title, rows in cards:
        col = 0 if col_y[0] <= col_y[1] else 1
        x = margin + col * (col_w + gap)
        y = col_y[col]
        ch = card_hdr + 26 + max(1, len(rows)) * row_h + 14
        placed.append((x, y, col_w, ch, card_title, rows))
        col_y[col] += ch + gap

    height = max(360, max(col_y) + 34)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#0d1117"/>',
        f'<rect x="{margin}" y="22" width="{width - margin * 2}" height="74" rx="10" fill="#161b22" stroke="#2a303c"/>',
        f'<text x="{margin + 20}" y="53" fill="#eceff4" font-family="system-ui, -apple-system, sans-serif" font-size="22" font-weight="700">VKB FlightDeck Kneeboard — {_esc(title)}</text>',
        f'<text x="{margin + 20}" y="79" fill="#9099ab" font-family="ui-monospace, Menlo, monospace" font-size="13">Mode: {_esc(mode)}  |  Stick: {_esc(stick_model)}  |  Throttle: {_esc(thr_model)}  |  Aux: {_esc(aux_model)}</text>',
    ]

    if not placed:
        parts.append(
            f'<text x="{margin + 20}" y="160" fill="#9099ab" font-family="system-ui, sans-serif" font-size="15">No active bindings configured.</text>'
        )

    for x, y, cw, ch, card_title, rows in placed:
        parts.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="10" fill="#161b22" stroke="#2a303c"/>')
        parts.append(f'<text x="{x + 16}" y="{y + 28}" fill="#4d9de0" font-family="system-ui, sans-serif" font-size="15" font-weight="700">{_esc(card_title)}</text>')
        hdr_y = y + 52
        parts.append(f'<line x1="{x + 12}" y1="{y + 38}" x2="{x + cw - 12}" y2="{y + 38}" stroke="#2a303c"/>')
        parts.append(f'<text x="{x + 16}" y="{hdr_y}" fill="#9099ab" font-family="ui-monospace, Menlo, monospace" font-size="11" font-weight="700">INPUT</text>')
        parts.append(f'<text x="{x + 112}" y="{hdr_y}" fill="#9099ab" font-family="ui-monospace, Menlo, monospace" font-size="11" font-weight="700">FUNCTION</text>')
        parts.append(f'<text x="{x + 318}" y="{hdr_y}" fill="#9099ab" font-family="ui-monospace, Menlo, monospace" font-size="11" font-weight="700">SHIFT / TEMPO</text>')
        ry = hdr_y + 22
        for idx, (inp, fn, alt) in enumerate(rows):
            if idx % 2 == 1:
                parts.append(f'<rect x="{x + 8}" y="{ry - 15}" width="{cw - 16}" height="{row_h}" rx="4" fill="#1b222c"/>')
            parts.append(f'<text x="{x + 16}" y="{ry}" fill="#eceff4" font-family="ui-monospace, Menlo, monospace" font-size="12" font-weight="600">{_esc(inp[:12])}</text>')
            parts.append(f'<text x="{x + 112}" y="{ry}" fill="#d2d8e2" font-family="ui-monospace, Menlo, monospace" font-size="12">{_esc(fn[:26])}</text>')
            parts.append(f'<text x="{x + 318}" y="{ry}" fill="#9099ab" font-family="ui-monospace, Menlo, monospace" font-size="11">{_esc(alt[:32])}</text>')
            ry += row_h

    parts.append(
        f'<text x="{margin}" y="{height - 12}" fill="#6e7681" font-family="ui-monospace, Menlo, monospace" font-size="11">Generated by VKB FlightDeck — https://oshata.github.io/vkb-flightdeck/</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def diff_configs(cfg_a: dict, cfg_b: dict) -> dict:
    """Compare two FlightDeck config dicts and return structured field-level diffs."""
    a = cfg_a or {}
    b = cfg_b or {}
    changes: list[dict] = []

    def _cmp_map(section: str, ma: dict, mb: dict) -> None:
        da = ma if isinstance(ma, dict) else {}
        db = mb if isinstance(mb, dict) else {}
        for k in sorted(set(da.keys()) | set(db.keys()), key=str):
            va, vb = da.get(k), db.get(k)
            if va != vb:
                changes.append({"section": section, "key": str(k), "before": va, "after": vb})

    _cmp_map("settings", a.get("settings") or {}, b.get("settings") or {})
    for side in ("stick", "throttle", "aux"):
        sa = a.get(side) or {}
        sb = b.get(side) or {}
        for sub in ("buttons", "shift_buttons", "axes"):
            _cmp_map(f"{side}.{sub}", sa.get(sub) or {}, sb.get(sub) or {})
        if sa.get("hat") != sb.get("hat"):
            changes.append({"section": side, "key": "hat", "before": sa.get("hat"), "after": sb.get("hat")})
    for sec in ("axis_curves", "throttle_detents", "mode_dial", "tempo", "macros", "reactive_led_palette"):
        va, vb = a.get(sec), b.get(sec)
        if isinstance(va, dict) or isinstance(vb, dict):
            _cmp_map(sec, va or {}, vb or {})
        elif va != vb:
            changes.append({"section": sec, "key": "*", "before": va, "after": vb})
    for sec in ("axis_bands", "button_ramps"):
        va, vb = a.get(sec) or [], b.get(sec) or []
        if va != vb:
            changes.append({"section": sec, "key": "list", "before": va, "after": vb})

    return {
        "identical": len(changes) == 0,
        "change_count": len(changes),
        "changes": changes,
    }


_DEFAULT_STICK_BOXES = [
    ("A1_A", 10.45, 14.86, 22.30, 2.57, 7.58, 2.75),
    ("A1_B", 10.45, 17.59, 22.30, 2.57, 7.58, 2.75),
    ("A1_C", 10.45, 20.33, 22.30, 2.57, 7.58, 2.75),
    ("A1_D", 10.45, 23.06, 22.30, 2.57, 7.58, 2.75),
    ("A1_E", 10.45, 25.80, 22.30, 2.57, 7.58, 2.75),
    ("A2_A", 10.45, 33.57, 22.30, 2.81, 7.58, 2.75),
    ("RFT_A", 10.45, 41.58, 22.30, 2.57, 7.58, 2.75),
    ("RFT_B", 10.45, 44.32, 22.30, 2.57, 7.58, 2.75),
    ("MT_A", 10.38, 52.09, 22.30, 2.57, 7.50, 2.75),
    ("MT_B", 10.38, 54.82, 22.30, 2.57, 7.50, 2.75),
    ("C1_A", 10.38, 62.99, 22.30, 2.57, 7.50, 2.75),
    ("C1_B", 10.38, 65.72, 22.30, 2.57, 7.50, 2.75),
    ("C1_C", 10.38, 68.46, 22.30, 2.57, 7.50, 2.75),
    ("C1_D", 10.38, 71.19, 22.30, 2.57, 7.50, 2.75),
    ("C1_E", 10.38, 73.92, 22.30, 2.57, 7.50, 2.75),
    ("D1_A", 10.45, 81.25, 22.30, 2.81, 7.58, 2.75),
    ("SW1_A", 10.45, 88.81, 22.30, 2.57, 7.58, 2.75),
    ("SW1_B", 10.45, 91.54, 22.30, 2.57, 7.58, 2.75),
    ("B1_A", 73.03, 20.73, 22.30, 2.81, 70.15, 2.75),
    ("A4_A", 73.03, 28.22, 22.30, 2.57, 70.15, 2.75),
    ("A4_B", 73.03, 30.95, 22.30, 2.57, 70.15, 2.75),
    ("A4_C", 73.03, 33.69, 22.30, 2.57, 70.15, 2.75),
    ("A4_D", 73.03, 36.42, 22.30, 2.57, 70.15, 2.75),
    ("A4_E", 73.03, 39.16, 22.30, 2.57, 70.15, 2.75),
    ("A3_A", 73.03, 46.41, 22.30, 2.57, 70.15, 2.75),
    ("A3_B", 73.03, 49.15, 22.30, 2.57, 70.15, 2.75),
    ("A3_C", 73.03, 51.88, 22.30, 2.57, 70.15, 2.75),
    ("A3_D", 73.03, 54.62, 22.30, 2.57, 70.15, 2.75),
    ("A3_E", 73.03, 57.35, 22.30, 2.57, 70.15, 2.75),
    ("BASE_A", 73.03, 64.61, 22.30, 2.57, 70.15, 2.75),
    ("BASE_B", 73.03, 67.34, 22.30, 2.57, 70.15, 2.75),
    ("BASE_C", 73.03, 70.08, 22.30, 2.57, 70.15, 2.75),
    ("EN1_A", 73.03, 78.00, 22.30, 2.57, 70.15, 2.75),
    ("EN1_B", 73.03, 80.73, 22.30, 2.57, 70.15, 2.75),
    ("AX_X", 41.96, 83.18, 22.31, 2.57, None, 0),
    ("AX_Y", 41.96, 85.91, 22.31, 2.57, None, 0),
    ("AX_TWIST", 41.96, 88.65, 22.31, 2.57, None, 0),
    ("AX_THROTTLE", 41.96, 91.38, 22.31, 2.57, None, 0),
    ("A1_X", 73.02, 88.65, 22.31, 2.57, None, 0),
    ("A1_Y", 73.02, 91.38, 22.31, 2.57, None, 0),
]

_DEFAULT_STECS_BOXES = [
    ("AFT_L", 10.45, 14.89, 22.30, 2.57, 7.58, 2.75),
    ("AFT_R", 10.45, 17.63, 22.30, 2.57, 7.58, 2.75),
    ("RADIO_1", 10.45, 23.75, 22.30, 2.57, 7.58, 2.75),
    ("RADIO_2", 10.45, 26.48, 22.30, 2.57, 7.58, 2.75),
    ("RADIO_3", 10.45, 29.22, 22.30, 2.57, 7.58, 2.75),
    ("RADIO_4", 10.45, 31.95, 22.30, 2.57, 7.58, 2.75),
    ("RADIO_5", 10.45, 34.69, 22.30, 2.57, 7.58, 2.75),
    ("BRK_1", 10.45, 40.89, 22.30, 2.57, 7.58, 2.75),
    ("BRK_2", 10.45, 43.62, 22.30, 2.57, 7.58, 2.75),
    ("BRK_3", 10.45, 46.36, 22.30, 2.57, 7.58, 2.75),
    ("BRK_4", 10.45, 49.09, 22.30, 2.57, 7.58, 2.75),
    ("BRK_5", 10.45, 51.83, 22.30, 2.57, 7.58, 2.75),
    ("OP_1", 10.45, 57.93, 22.30, 2.57, 7.58, 2.75),
    ("OP_2", 10.45, 60.67, 22.30, 2.57, 7.58, 2.75),
    ("OP_3", 10.45, 63.40, 22.30, 2.57, 7.58, 2.75),
    ("OP_4", 10.45, 66.13, 22.30, 2.57, 7.58, 2.75),
    ("OP_5", 10.45, 68.87, 22.30, 2.57, 7.58, 2.75),
    ("Base_1", 12.03, 74.97, 20.72, 2.57, 9.15, 2.75),
    ("Base_2", 12.03, 77.71, 20.72, 2.57, 9.15, 2.75),
    ("Base_3", 12.03, 80.44, 20.72, 2.57, 9.15, 2.75),
    ("Base_4", 12.03, 83.17, 20.72, 2.57, 9.15, 2.75),
    ("Base_5", 12.03, 85.91, 20.72, 2.57, 9.15, 2.75),
    ("Base_6", 12.03, 88.64, 20.72, 2.57, 9.15, 2.75),
    ("Base_7", 12.03, 91.37, 20.72, 2.57, 9.15, 2.75),
    ("OTS_1", 41.74, 18.59, 22.30, 2.57, 38.86, 2.75),
    ("OTS_2", 41.74, 21.32, 22.30, 2.57, 38.86, 2.75),
    ("OTS_3", 41.74, 24.06, 22.30, 2.57, 38.86, 2.75),
    ("OTS_4", 41.74, 26.79, 22.30, 2.57, 38.86, 2.75),
    ("OTS_5", 41.74, 29.52, 22.30, 2.57, 38.86, 2.75),
    ("SIDE_ENCODE_1", 73.03, 24.98, 22.30, 2.57, 70.15, 2.75),
    ("SIDE_ENCODE_2", 73.03, 27.71, 22.30, 2.57, 70.15, 2.75),
    ("RST", 74.31, 34.02, 21.02, 2.57, 71.43, 2.75),
    ("ENT", 74.31, 36.75, 21.02, 2.57, 71.43, 2.75),
    ("WEP", 74.31, 39.49, 21.02, 2.57, 71.43, 2.75),
    ("RING_ENCODE_1", 73.03, 45.67, 22.30, 2.57, 70.15, 2.75),
    ("RING_ENCODE_2", 73.03, 48.40, 22.30, 2.57, 70.15, 2.75),
    ("FWD_TRIG_1", 73.03, 54.53, 22.30, 2.57, 70.15, 2.75),
    ("FWD_TRIG_2", 73.03, 57.26, 22.30, 2.57, 70.15, 2.75),
    ("MB2_1", 73.03, 63.39, 22.30, 2.57, 70.15, 2.75),
    ("MB2_2", 73.03, 66.12, 22.30, 2.57, 70.15, 2.75),
    ("MB2_3", 73.03, 68.86, 22.30, 2.57, 70.15, 2.75),
    ("MB2_4", 73.03, 71.59, 22.30, 2.57, 70.15, 2.75),
    ("MB2_5", 73.03, 74.33, 22.30, 2.57, 70.15, 2.75),
    ("MB1_1", 73.03, 80.44, 22.30, 2.57, 70.15, 2.75),
    ("MB1_2", 73.03, 83.18, 22.30, 2.57, 70.15, 2.75),
    ("MB1_3", 73.03, 85.91, 22.30, 2.57, 70.15, 2.75),
    ("MB1_4", 73.03, 88.65, 22.30, 2.57, 70.15, 2.75),
    ("MB1_5", 73.03, 91.38, 22.30, 2.57, 70.15, 2.75),
    ("Ax_MTG_L", 42.53, 74.97, 21.51, 2.57, None, 0),
    ("Ax_MTG_R", 42.53, 77.71, 21.51, 2.57, None, 0),
    ("Ax_Thumb", 42.53, 80.44, 21.51, 2.57, None, 0),
    ("Ax_OTS_x", 42.53, 83.18, 21.51, 2.57, None, 0),
    ("Ax_OTS_y", 42.53, 85.91, 21.51, 2.57, None, 0),
    ("Ax_MB1_x", 42.53, 88.65, 21.51, 2.57, None, 0),
    ("Ax_MB1_y", 42.53, 91.38, 21.51, 2.57, None, 0),
]

_MODEL_TO_DIAGRAM = {
    "gladiator_scg_rh": "gladiator",
    "gladiator_scg_lh": "gladiator-lh",
    "ota_left_stick": "ota-lh",
    "gunfighter_mcg": "gunfighter-mcg",
    "gladiator_f14": "gladiator-f14",
    "gunfighter_f14": "gunfighter-f14",
    "gladiator_kg12": "gladiator-kg12",
    "gunfighter_kg12": "gunfighter-kg12",
    "stecs_mini": "stecs",
    "stecs_max": "stecs",
    "stecs_stg_lh": "stecs-stg-lh",
    "stecs_stg_lh_max": "stecs-stg-lh",
    "ota_left": "ota-lh",
    "gnx_thq": "gnx-thq",
    "gnx_thq_ww2": "gnx-thq-ww2",
    "gnx_sem": "gnx-sem",
    "gnx_sem_aux": "gnx-sem",
    "gnx_thq_aux": "gnx-thq",
    "gnx_thq_ww2_aux": "gnx-thq-ww2",
    "gnx_fsm_ga": "gnx-fsm-ga",
}


GAME_ACTION_LABELS: dict[str, dict[str, str]] = {
    "ac8": {
        "A": "Machine Gun", "B": "Missile / Sp.Wpn", "X": "Switch Sp.Wpn", "Y": "Switch Target",
        "LB": "Yaw Left", "RB": "Yaw Right", "HIGH_G": "High-G Turn", "FLARES": "Flares",
        "LT": "Airbrake", "RT": "Accelerate", "R3": "Change View", "L3": "L-Stick Click",
        "BACK": "Map / Radar", "START": "Pause Menu",
    },
    "acz": {
        "A": "Machine Gun", "B": "Missile / Sp.Wpn", "X": "Switch Sp.Wpn", "Y": "Switch Target",
        "LB": "Yaw Left", "RB": "Yaw Right", "HIGH_G": "Autopilot", "FLARES": "Unused",
        "LT": "Airbrake", "RT": "Afterburner", "R3": "Change View", "L3": "L-Stick Click",
        "BACK": "Radar Zoom", "START": "Pause Menu",
    },
    "pw": {
        "A": "Primary Gun", "B": "Fire Weapon", "X": "Cycle Weapon", "Y": "Target Nearest",
        "LB": "Yaw Left", "RB": "Yaw Right", "HIGH_G": "AOA Limiter", "FLARES": "Countermeasures",
        "LT": "Decelerate", "RT": "Afterburner", "R3": "Change Camera", "L3": "Cockpit Look",
        "BACK": "Tactical Map", "START": "Pause Menu",
    },
    "sws": {
        "A": "Primary Lasers", "B": "Left Aux", "X": "Right Aux", "Y": "Cycle Targets",
        "LB": "Shunt Left", "RB": "Shunt Right", "HIGH_G": "Drift / Boost", "FLARES": "Countermeasures",
        "LT": "Throttle Down", "RT": "Throttle Up", "R3": "Target Ahead", "L3": "Free Look",
        "BACK": "Ping / Comms", "START": "Pause Menu",
    },
    "dcs": {
        "A": "Cannon / Trig 1", "B": "Weapon Release", "X": "Master Mode", "Y": "Target Lock",
        "LB": "Wheel Brake/NWS", "RB": "Speedbrake", "HIGH_G": "Paddle / G-Lim", "FLARES": "CMDS Program",
        "LT": "Brake Down", "RT": "Throttle Up", "R3": "Center VR/TIR", "L3": "Zoom View",
        "BACK": "Kneeboard/Map", "START": "Pause/Brief",
    },
    "elite": {
        "A": "Primary Fire", "B": "Secondary Fire", "X": "Cycle Fire Grp", "Y": "Target Ahead",
        "LB": "Thrust Dn/Rev", "RB": "Boost", "HIGH_G": "Flight Assist", "FLARES": "Chaff/Heatsink",
        "LT": "Reverse Thr", "RT": "Forward Thr", "R3": "Free Look", "L3": "Scoop / Gear",
        "BACK": "System Map", "START": "Game Menu",
    },
    "msfs": {
        "A": "Brakes (Hold)", "B": "Landing Gear", "X": "Flaps Extend", "Y": "Flaps Retract",
        "LB": "Speedbrakes", "RB": "Autopilot", "HIGH_G": "TO/GA Override", "FLARES": "Parking Brake",
        "LT": "Left Brake", "RT": "Right Brake", "R3": "Toggle View", "L3": "Smart Cam",
        "BACK": "EFB / VFR Map", "START": "Pause Menu",
    },
    "wt": {
        "A": "Small Guns", "B": "Cannons/Msl", "X": "Bombs / Sec", "Y": "Lock Target",
        "LB": "Airbrake", "RB": "WEP / Flaps", "HIGH_G": "Gear / Flaps", "FLARES": "Flares & Chaff",
        "LT": "Throttle Dn", "RT": "Throttle Up", "R3": "Toggle View", "L3": "Zoom / Track",
        "BACK": "Tactical Map", "START": "Scoreboard",
    },
    "il2": {
        "A": "Machine Guns", "B": "Cannons", "X": "Bombs / Rkts", "Y": "Canopy / Bail",
        "LB": "Wheel Brakes", "RB": "Boost / WEP", "HIGH_G": "Landing Gear", "FLARES": "Signal Flare",
        "LT": "Left Brake", "RT": "Right Brake", "R3": "Center View", "L3": "Gunsight Zoom",
        "BACK": "Map Overlay", "START": "Mission Menu",
    },
    "sc": {
        "A": "Fire Group 1", "B": "Fire Group 2", "X": "Missile Lock", "Y": "Target Reticle",
        "LB": "Spacebrake", "RB": "Boost / AB", "HIGH_G": "Decoupled", "FLARES": "Decoy / Noise",
        "LT": "Strafe Back", "RT": "Strafe Fwd", "R3": "Quantum Drive", "L3": "ESP / Gimbal",
        "BACK": "Starmap", "START": "Game Menu",
    },
    "elite_hosas": {
        "A": "Primary Fire", "B": "Secondary Fire", "X": "Cycle Fire Grp", "Y": "Target Ahead",
        "LB": "Vert Dn / Rev", "RB": "Boost", "HIGH_G": "FA-Off Toggle", "FLARES": "Chaff/Heatsink",
        "LT": "Strafe Back", "RT": "Strafe Fwd", "R3": "Supercruise", "L3": "Cargo / Gear",
        "BACK": "Galaxy Map", "START": "Pause Menu",
    },
    "generic": {
        "A": "Fire Primary", "B": "Fire Secondary", "X": "Action 3", "Y": "Action 4",
        "LB": "Btn 5 / Left", "RB": "Btn 6 / Right", "HIGH_G": "Boost / Spec", "FLARES": "Countermeasures",
        "LT": "Brake (LT)", "RT": "Thrust (RT)", "R3": "View / Reset", "L3": "Look / Mod",
        "BACK": "Map / Back", "START": "Pause Menu",
    },
}

_COMMON_ACTION_LABELS: dict[str, str] = {
    "SHIFT": "★ Shift (Hold)",
    "SHIFT_TOGGLE": "★ Shift (Toggle)",
    "TOGGLE_A1_MODE": "★ A1 Mode Cycle",
    "LX": "Roll (X)",
    "LY": "Pitch (Y)",
    "RX": "Camera X",
    "RY": "Camera Y",
    "TWIST_YAW": "Yaw (Twist)",
    "RUDDER_YAW": "Yaw (Rudder)",
    "THROTTLE": "Throttle",
    "THROTTLE_L": "Throttle Left",
    "THROTTLE_R": "Throttle Right",
    "AUX_SLIDER": "Aux Slider",
    "STRAFE_X": "Strafe L/R",
    "STRAFE_Y": "Strafe Up/Dn",
    "STRAFE_Z": "Strafe Fwd/Bk",
    "MOUSE_X": "Mouse X",
    "MOUSE_Y": "Mouse Y",
    "MOUSE_LEFT": "Mouse Left",
    "MOUSE_RIGHT": "Mouse Right",
    "MOUSE_MIDDLE": "Mouse Mid",
    "WHEEL_UP": "Wheel Up",
    "WHEEL_DOWN": "Wheel Down",
    "TRIM_PITCH_UP": "Trim Pitch +",
    "TRIM_PITCH_DOWN": "Trim Pitch -",
    "TRIM_ROLL_LEFT": "Trim Roll L",
    "TRIM_ROLL_RIGHT": "Trim Roll R",
    "TRIM_YAW_LEFT": "Trim Yaw L",
    "TRIM_YAW_RIGHT": "Trim Yaw R",
    "TRIM_RESET": "Trim Reset",
    "RAMP_1_INC": "Ramp 1 +",
    "RAMP_1_DEC": "Ramp 1 -",
    "RAMP_1_RESET": "Ramp 1 Reset",
    "RAMP_2_INC": "Ramp 2 +",
    "RAMP_2_DEC": "Ramp 2 -",
    "RAMP_2_RESET": "Ramp 2 Reset",
}


def friendly_action_label(
    action: str,
    game: str = "ac8",
    custom_labels: dict | None = None,
) -> str:
    """Resolve a raw FlightDeck action code into a short game-friendly label."""
    act = str(action or "").strip()
    if not act or act == "NONE":
        return "—"
    if isinstance(custom_labels, dict) and custom_labels.get(act):
        return str(custom_labels[act]).strip()
    if act.startswith("MACRO:"):
        return f"⚡{act[6:]}"
    gmap = GAME_ACTION_LABELS.get(str(game or "ac8"), GAME_ACTION_LABELS["generic"])
    if act in gmap:
        return gmap[act]
    if act in _COMMON_ACTION_LABELS:
        return _COMMON_ACTION_LABELS[act]
    if act.startswith("KB_"):
        return f"Key:{act[3:]}"
    return act


def _slot_binding_label(
    cfg: dict,
    side: str,
    slot_id: str,
    layer: str = "both",
    labels: str = "friendly",
) -> tuple[str, str, str, bool]:
    """Return (badge, label, shift_label, is_assigned) for a diagram slot."""
    lay = str(layer or "both").lower()
    if lay not in ("both", "normal", "shift"):
        lay = "both"
    use_friendly = str(labels or "friendly").lower() != "raw"
    game_id = str((cfg.get("settings") or {}).get("game") or "ac8")
    clabels = cfg.get("custom_labels") if isinstance(cfg.get("custom_labels"), dict) else None
    fmt = (lambda a: friendly_action_label(a, game_id, clabels)) if use_friendly else (lambda a: a)

    dev = cfg.get(side) or {}
    meta = ((cfg.get("pdf_slots") or {}).get(side) or {}).get(slot_id)
    if not isinstance(meta, dict):
        return "—", "Unassigned", "", False
    mtype = meta.get("type")
    if mtype == "btn":
        b = str(meta.get("btn") or "")
        act = str((dev.get("buttons") or {}).get(b) or "")
        sact = str((dev.get("shift_buttons") or {}).get(b) or "")
        has_norm = bool(act and act != "NONE")
        has_shift = bool(sact and sact != "NONE")
        n_disp = fmt(act) if has_norm else "—"
        s_disp = fmt(sact) if has_shift else ""
        if lay == "normal":
            return f"B{b}", n_disp, "", has_norm
        if lay == "shift":
            return f"B{b}", "—", s_disp, has_shift
        return f"B{b}", n_disp, s_disp, (has_norm or has_shift)
    if mtype == "axis":
        if lay == "shift":
            return "AX", "—", "", False
        ax = str(meta.get("axis") or "")
        role = str((dev.get("axes") or {}).get(ax) or "")
        has_role = bool(role and role != "NONE")
        return "AX", (fmt(role) if has_role else "—"), "", has_role
    if mtype == "hat_dir":
        if lay == "shift":
            return "HAT", "—", "", False
        d = str(meta.get("dir") or "")
        hat = str(dev.get("hat") or "NONE")
        return "HAT", (f"DPAD_{d}" if hat == "DPAD" else "—"), "", hat == "DPAD"
    return "—", "—", "", False


def render_kneeboard_diagram_svg(
    cfg: dict,
    *,
    boxes_map: dict | None = None,
    diagram_paths: dict | None = None,
    game_name: str = "",
    side: str = "both",
    layer: str = "both",
    labels: str = "friendly",
    swap_sides: bool = False,
    include_aux: bool = False,
    theme: str = "dark",
) -> str:
    """Render dark-mode or light ink-saver VKB diagram overlay SVG with bound labels on each slot."""
    import pathlib

    settings = cfg.get("settings") or {}
    title = game_name or str(settings.get("game", "FlightDeck")).upper()
    mode = str(settings.get("output_mode", "xbox")).upper()
    stick_model = str(settings.get("stick_model", "gladiator_scg_rh"))
    thr_model = str(settings.get("throttle_model", "stecs_mini"))
    aux_model = str(settings.get("aux_model", "none"))

    lay = str(layer or "both").lower()
    if lay not in ("both", "normal", "shift"):
        lay = "both"
    lay_label = {"both": "Normal + Shift", "normal": "Normal Layer", "shift": "Shift Layer"}[lay]
    lbl_mode = "raw" if str(labels or "friendly").lower() == "raw" else "friendly"
    lbl_tag = "Raw Codes" if lbl_mode == "raw" else "Game Labels"

    is_light = str(theme or "dark").lower() in ("light", "print", "ink-saver")
    theme_tag = "Light (Ink-Saver)" if is_light else "Dark"
    bg_canvas = "#ffffff" if is_light else "#0b0f14"
    hdr_fill = "#f8fafc" if is_light else "#161b22"
    hdr_stroke = "#cbd5e1" if is_light else "#2a303c"
    hdr_title_col = "#0f172a" if is_light else "#eceff4"
    hdr_sub_col = "#475569" if is_light else "#9099ab"
    panel_fill = "#ffffff" if is_light else "#11161f"
    panel_stroke = "#cbd5e1" if is_light else "#2a303c"
    badge_fill = "#f1f5f9" if is_light else "#0f1520"
    badge_stroke = "#94a3b8" if is_light else "#394152"
    badge_txt = "#334155" if is_light else "#9099ab"
    footer_col = "#334155" if is_light else "#9099ab"
    watermark_col = "#64748b" if is_light else "#6e7681"

    s_diag = _MODEL_TO_DIAGRAM.get(stick_model, "gladiator")
    t_diag = _MODEL_TO_DIAGRAM.get(thr_model, "stecs")
    a_diag = _MODEL_TO_DIAGRAM.get(aux_model, "")

    bmap = dict(boxes_map or {})
    bmap.setdefault("gladiator", _DEFAULT_STICK_BOXES)
    bmap.setdefault("stecs", _DEFAULT_STECS_BOXES)

    want = str(side or "both").lower()
    panels: list[tuple[str, str, str]] = []
    if want == "both":
        if swap_sides:
            panels.append(("stick", s_diag, f"Stick — {stick_model}"))
            panels.append(("throttle", t_diag, f"Throttle — {thr_model}"))
        else:
            panels.append(("throttle", t_diag, f"Throttle — {thr_model}"))
            panels.append(("stick", s_diag, f"Stick — {stick_model}"))
    elif want == "throttle":
        panels.append(("throttle", t_diag, f"Throttle — {thr_model}"))
    elif want == "stick":
        panels.append(("stick", s_diag, f"Stick — {stick_model}"))
    elif want == "aux" and a_diag:
        panels.append(("aux", a_diag, f"Aux — {aux_model}"))
    if include_aux and a_diag and not any(p[0] == "aux" for p in panels):
        panels.append(("aux", a_diag, f"Aux — {aux_model}"))
    if not panels:
        panels = [("throttle", t_diag, f"Throttle — {thr_model}"), ("stick", s_diag, f"Stick — {stick_model}")]

    panel_w = 900
    panel_h = round(panel_w * (1275 / 1650))  # 695px, exact PNG aspect ratio
    margin = 24
    gap = 20
    hdr_h = 74
    total_w = margin * 2 + panel_w * len(panels) + gap * (len(panels) - 1)
    total_h = hdr_h + 24 + panel_h + 44

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" viewBox="0 0 {total_w} {total_h}">',
        f'<rect width="100%" height="100%" fill="{bg_canvas}"/>',
        f'<rect x="{margin}" y="16" width="{total_w - margin * 2}" height="{hdr_h - 10}" rx="10" fill="{hdr_fill}" stroke="{hdr_stroke}"/>',
        f'<text x="{margin + 18}" y="46" fill="{hdr_title_col}" font-family="system-ui, -apple-system, sans-serif" font-size="22" font-weight="700">VKB FlightDeck Diagram Kneeboard — {_esc(title)}</text>',
        f'<text x="{margin + 18}" y="69" fill="{hdr_sub_col}" font-family="ui-monospace, Menlo, monospace" font-size="13">Output Mode: {_esc(mode)}  |  Layer: {_esc(lay_label)}  |  Labels: {_esc(lbl_tag)}  |  Theme: {_esc(theme_tag)}</text>',
    ]

    dpaths = diagram_paths or {}
    for idx, (slot_side, diag_key, ptitle) in enumerate(panels):
        px = margin + idx * (panel_w + gap)
        py = hdr_h + 18
        parts.append(f'<rect x="{px}" y="{py}" width="{panel_w}" height="{panel_h}" rx="10" fill="{panel_fill}" stroke="{panel_stroke}"/>')

        if is_light:
            img_path = dpaths.get(f"{diag_key}.png") or dpaths.get(f"{diag_key}-dark.png")
        else:
            img_path = dpaths.get(f"{diag_key}-dark.png") or dpaths.get(f"{diag_key}.png")
        if img_path and pathlib.Path(img_path).is_file():
            try:
                raw_b64 = base64.b64encode(pathlib.Path(img_path).read_bytes()).decode("ascii")
                parts.append(
                    f'<image href="data:image/png;base64,{raw_b64}" x="{px}" y="{py}" width="{panel_w}" height="{panel_h}" preserveAspectRatio="xMidYMid meet"/>'
                )
            except OSError:
                pass
        else:
            parts.append(
                f'<text x="{px + panel_w // 2}" y="{py + panel_h // 2}" text-anchor="middle" fill="{hdr_sub_col}" font-family="ui-monospace, Menlo, monospace" font-size="16">{_esc(ptitle)}</text>'
            )

        boxes = bmap.get(diag_key) or (bmap["gladiator"] if slot_side == "stick" else bmap["stecs"])
        for entry in boxes:
            slot_id, xp, yp, wp, hp, bxp, bwp = entry
            rx = px + (float(xp) / 100.0) * panel_w
            ry = py + (float(yp) / 100.0) * panel_h
            rw = (float(wp) / 100.0) * panel_w
            rh = max(16.0, (float(hp) / 100.0) * panel_h)
            badge, lbl, s_lbl, assigned = _slot_binding_label(cfg, slot_side, str(slot_id), layer=lay, labels=lbl_mode)
            if is_light:
                if lay == "shift":
                    fill = "#fef3c7" if assigned else "#f8fafc"
                    stroke = "#d97706" if assigned else "#cbd5e1"
                    txt_col = "#92400e" if assigned else "#94a3b8"
                    disp = f"S:{s_lbl}" if s_lbl else "—"
                else:
                    fill = "#e0f2fe" if assigned else "#f8fafc"
                    stroke = "#0284c7" if assigned else "#cbd5e1"
                    if s_lbl and lbl == "—":
                        fill = "#fef3c7"
                        stroke = "#d97706"
                    txt_col = "#0f172a" if assigned else "#94a3b8"
                    disp = lbl if not s_lbl else f"{lbl} · S:{s_lbl}"
            else:
                if lay == "shift":
                    fill = "#2b2110" if assigned else "#141820"
                    stroke = "#e3b341" if assigned else "#2a303c"
                    txt_col = "#f5d77f" if assigned else "#6e7681"
                    disp = f"S:{s_lbl}" if s_lbl else "—"
                else:
                    fill = "#122436" if assigned else "#141820"
                    stroke = "#4d9de0" if assigned else "#2a303c"
                    if s_lbl and lbl == "—":
                        fill = "#2b2110"
                        stroke = "#e3b341"
                    txt_col = "#eceff4" if assigned else "#6e7681"
                    disp = lbl if not s_lbl else f"{lbl} · S:{s_lbl}"
            if len(disp) > 25:
                disp = disp[:24] + "…"

            parts.append(
                f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" rx="3" fill="{fill}" fill-opacity="0.93" stroke="{stroke}" stroke-width="1"/>'
            )
            parts.append(
                f'<text x="{rx + 5:.1f}" y="{ry + rh * 0.70:.1f}" fill="{txt_col}" font-family="ui-monospace, Menlo, monospace" font-size="10.2" font-weight="600">{_esc(disp)}</text>'
            )
            if bxp is not None and bwp:
                bx = px + (float(bxp) / 100.0) * panel_w
                bw = max(22.0, (float(bwp) / 100.0) * panel_w)
                parts.append(
                    f'<rect x="{bx:.1f}" y="{ry:.1f}" width="{bw:.1f}" height="{rh:.1f}" rx="3" fill="{badge_fill}" stroke="{badge_stroke}" stroke-width="0.9"/>'
                )
                parts.append(
                    f'<text x="{bx + bw / 2.0:.1f}" y="{ry + rh * 0.70:.1f}" text-anchor="middle" fill="{badge_txt}" font-family="ui-monospace, Menlo, monospace" font-size="9.5" font-weight="700">{_esc(badge)}</text>'
                )

        parts.append(
            f'<text x="{px + 10}" y="{py + panel_h + 18}" fill="{footer_col}" font-family="ui-monospace, Menlo, monospace" font-size="12" font-weight="700">{_esc(ptitle.upper())}</text>'
        )

    parts.append(
        f'<text x="{margin}" y="{total_h - 10}" fill="{watermark_col}" font-family="ui-monospace, Menlo, monospace" font-size="11">VKB FlightDeck — https://oshata.github.io/vkb-flightdeck/</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts)


def render_markdown_summary(cfg: dict, game_name: str = "") -> str:
    """Render a Reddit / Discord / GitHub-ready Markdown binding summary with VKB1 share code."""
    settings = cfg.get("settings") or {}
    game_id = str(settings.get("game") or "ac8")
    title = game_name or game_id.upper()
    mode = str(settings.get("output_mode") or "xbox").upper()
    stick_m = str(settings.get("stick_model") or "gladiator_scg_rh")
    thr_m = str(settings.get("throttle_model") or "stecs_mini")
    aux_m = str(settings.get("aux_model") or "none")
    clabels = cfg.get("custom_labels") if isinstance(cfg.get("custom_labels"), dict) else None

    def _fmt(act: str) -> str:
        if not act or act == "NONE":
            return "—"
        f = friendly_action_label(act, game_id, clabels)
        return f if f == act else f"{f} (`{act}`)"

    lines = [
        f"## VKB FlightDeck Profile — {title}",
        "",
        f"- **Output Mode:** `{mode}` | **Stick:** `{stick_m}` | **Throttle:** `{thr_m}`"
        + (f" | **Aux:** `{aux_m}`" if aux_m != "none" else ""),
        f"- **Tuning:** Deadzone `{int(round(float(settings.get('deadzone', 0.04)) * 100))}%` | "
        f"Expo `{float(settings.get('expo', 1.25)):.2f}` | Tempo `{int(settings.get('tempo_ms', 300))}ms`",
        "",
    ]

    sides = [("stick", "Stick"), ("throttle", "Throttle")]
    if aux_m != "none":
        sides.append(("aux", "Pedals / Aux"))

    for side, heading in sides:
        dev = cfg.get(side) or {}
        tempo_s = (cfg.get("tempo") or {}).get(side) or {}
        btns = sorted(
            set((dev.get("buttons") or {}).keys())
            | set((dev.get("shift_buttons") or {}).keys())
            | set(tempo_s.keys()),
            key=lambda x: (0, int(x)) if str(x).isdigit() else (1, str(x)),
        )
        axes = [(ax, role) for ax, role in (dev.get("axes") or {}).items() if role and role != "NONE"]
        if not btns and not axes:
            continue
        lines.append(f"### {heading}")
        lines.append("| Input | Normal | Shift / Tempo |")
        lines.append("| --- | --- | --- |")
        for b in btns:
            norm = str((dev.get("buttons") or {}).get(b) or "")
            shft = str((dev.get("shift_buttons") or {}).get(b) or "")
            tr = tempo_s.get(b)
            alts = []
            if shft and shft != "NONE":
                alts.append(f"Shift: {_fmt(shft)}")
            if isinstance(tr, dict) and (tr.get("short") or tr.get("long")):
                alts.append(f"Tap: {tr.get('short') or '—'} / Hold: {tr.get('long') or '—'}")
            if (not norm or norm == "NONE") and not alts:
                continue
            lines.append(f"| `B{b}` | {_fmt(norm)} | {' · '.join(alts) if alts else '—'} |")
        for ax, role in axes:
            lines.append(f"| `{ax}` | {_fmt(str(role))} | Axis |")
        if dev.get("hat") and dev.get("hat") != "NONE":
            lines.append(f"| `HAT` | `{dev['hat']}` | 8-way POV |")
        lines.append("")

    zones = ((cfg.get("throttle_detents") or {}).get("zones") or [])
    if zones and (cfg.get("throttle_detents") or {}).get("enabled"):
        lines.append("### Throttle Detents")
        for z in zones:
            lines.append(
                f"- **{z.get('name', 'Detent')}** @ `{int(round(float(z.get('pos', 0)) * 100))}%` "
                f"(`{z.get('mode', 'in')}`) → {_fmt(str(z.get('action') or 'NONE'))}"
            )
        lines.append("")

    code = encode_share_code(cfg)
    lines.append("### FlightDeck Share Code")
    lines.append("```text")
    lines.append(code)
    lines.append("```")
    return "\n".join(lines)
