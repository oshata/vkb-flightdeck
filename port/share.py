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
