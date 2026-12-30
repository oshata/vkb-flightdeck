"""RAM-only VKB live RGB LED test packet builder (ProfileIDChange @ 0x423954).

Strictly RAM-only: sends a single SetFeature report with header [rid, 0xA5, 0x0A]
matching VKBDevCfg-C v0.93.89 Test_Leds_Packet_Setup (0x423a98) -> ProfileIDChange
(0x423954). Zero NVRAM or flash writes are performed.
"""
from __future__ import annotations

import os
from typing import Sequence

from .crc import crc16_fast

LED_MODES = {
    "off": 0,
    "constant": 1,
    "slow_blink": 2,
    "fast_blink": 3,
    "ultra_fast": 4,
}

COLOR_MODES = {
    "color1": 0,
    "color2": 1,
    "color1_div_2": 2,
    "color1_alt_2": 2,
    "color1_plus_2": 3,
    "color1_minus_2": 4,
}


def pack_led_entry(
    led_id: int,
    r1: int = 7,
    g1: int = 0,
    b1: int = 0,
    r2: int = 0,
    g2: int = 0,
    b2: int = 0,
    *,
    color_mode: int = 0,
    led_mode: int = 1,
) -> bytes:
    """Pack a single 4-byte LED slot matching VKBDevCfg-C (0x436881..0x43694a).

    Wire layout: [led_id & 0x7F, u24[7:0], u24[15:8], u24[23:16]] where u24 packs
    eight contiguous 3-bit fields:
      bits  0..2 : r1 (0..7)
      bits  3..5 : g1 (0..7)
      bits  6..8 : b1 (0..7)
      bits  9..11: r2 (0..7)
      bits 12..14: g2 (0..7)
      bits 15..17: b2 (0..7)
      bits 18..20: led_mode (0=off, 1=constant, 2=slow_blink, 3=fast_blink, 4=ultra_fast)
      bits 21..23: color_mode (0=color1, 1=color2, 2=color1/2, 3=color1+2, 4=color1-2)
    """
    lid = max(0, min(127, int(led_id))) & 0x7F
    cr1, cg1, cb1 = (max(0, min(7, int(c))) for c in (r1, g1, b1))
    cr2, cg2, cb2 = (max(0, min(7, int(c))) for c in (r2, g2, b2))
    cm = max(0, min(7, int(color_mode))) & 0x07
    lm = max(0, min(7, int(led_mode))) & 0x07

    u24 = (
        (cr1 & 0x07)
        | ((cg1 & 0x07) << 3)
        | ((cb1 & 0x07) << 6)
        | ((cr2 & 0x07) << 9)
        | ((cg2 & 0x07) << 12)
        | ((cb2 & 0x07) << 15)
        | ((lm & 0x07) << 18)
        | ((cm & 0x07) << 21)
    )
    return bytes([lid, u24 & 0xFF, (u24 >> 8) & 0xFF, (u24 >> 16) & 0xFF])


def unpack_led_entry(entry: bytes) -> dict[str, int]:
    """Unpack a 4-byte VKB ProfileIDChange LED entry back into named fields."""
    if len(entry) != 4:
        raise ValueError(f"LED entry must be exactly 4 bytes (got {len(entry)})")
    u24 = entry[1] | (entry[2] << 8) | (entry[3] << 16)
    return {
        "led_id": entry[0] & 0x7F,
        "r1": u24 & 0x07,
        "g1": (u24 >> 3) & 0x07,
        "b1": (u24 >> 6) & 0x07,
        "r2": (u24 >> 9) & 0x07,
        "g2": (u24 >> 12) & 0x07,
        "b2": (u24 >> 15) & 0x07,
        "led_mode": (u24 >> 18) & 0x07,
        "color_mode": (u24 >> 21) & 0x07,
    }


def build_led_test_report(
    entries: Sequence[bytes],
    *,
    report_id: int = 0x59,
    report_size: int = 129,
    nonce: tuple[int, int] | None = None,
) -> bytes:
    """Build exact VKBDevCfg ProfileIDChange (0x423954) RAM-only LED Feature Report.

    Wire layout (1-byte ReportID prepended):
      buf[0]     = report_id (e.g. 0x59)
      buf[1]     = 0xA5
      buf[2]     = 0x0A
      buf[3..4]  = crc16_fast(buf[5 : 5 + count * 3 + 3]) (LE)
      buf[5..6]  = 2-byte nonce (random % 0xFF in reference app)
      buf[7]     = count (number of 4-byte LED entries, max 12)
      buf[8..]   = count * 4 bytes of packed LED entries
    """
    if len(entries) > 12:
        raise ValueError("VKB ProfileIDChange supports at most 12 LED entries per report")
    for idx, ent in enumerate(entries):
        if len(ent) != 4:
            raise ValueError(f"LED entry {idx} must be exactly 4 bytes (got {len(ent)})")
    size = max(8 + len(entries) * 4, int(report_size))
    buf = bytearray(size)
    buf[0] = int(report_id) & 0xFF
    buf[1] = 0xA5
    buf[2] = 0x0A
    if nonce is None:
        raw_n = os.urandom(2)
        n0, n1 = raw_n[0] % 0xFF, raw_n[1] % 0xFF
    else:
        n0, n1 = int(nonce[0]) & 0xFF, int(nonce[1]) & 0xFF
    buf[5] = n0
    buf[6] = n1
    count = len(entries)
    buf[7] = count
    offset = 8
    for ent in entries:
        buf[offset:offset + 4] = ent
        offset += 4
    # Exact length from 0x423a42: lea (%ebx,%ebx,2),%ecx; add $3,%cx -> count * 3 + 3
    crc_len = count * 3 + 3
    crc = crc16_fast(bytes(buf[5:5 + crc_len]))
    buf[3] = crc & 0xFF
    buf[4] = (crc >> 8) & 0xFF
    return bytes(buf)


def send_led_test(
    link,
    cfg,
    entries: Sequence[bytes],
    *,
    nonce: tuple[int, int] | None = None,
) -> dict:
    """Send a RAM-only LED test Feature Report via the active HID/Mock link."""
    rid = int(getattr(cfg, "report_id", 0x59))
    rsize = int(getattr(cfg, "report_size", 129))
    report = build_led_test_report(entries, report_id=rid, report_size=rsize, nonce=nonce)
    crc = report[3] | (report[4] << 8)
    link.send_feature(report)
    return {
        "experimental": True,
        "ram_only": True,
        "report_id": f"0x{rid:02x}",
        "report_size": len(report),
        "count": len(entries),
        "crc_hex": f"0x{crc:04x}",
        "sent_hex": report[:max(16, 8 + len(entries) * 4)].hex(" "),
    }


DEFAULT_REACTIVE_RULES: dict[str, dict] = {
    "paused": {"rgb": (7, 4, 0), "mode": "fast_blink"},
    "shift": {"rgb": (0, 7, 7), "mode": "constant"},
    "sim_caution": {"rgb": (7, 0, 0), "mode": "ultra_fast"},
    "sim_silent": {"rgb": (7, 3, 0), "mode": "fast_blink"},
    "sim_hardpoints": {"rgb": (7, 0, 0), "mode": "constant"},
    "sim_gear": {"rgb": (0, 7, 0), "mode": "constant"},
    "sim_supercruise": {"rgb": (0, 6, 7), "mode": "slow_blink"},
    "afterburner": {"rgb": (7, 0, 0), "mode": "fast_blink"},
    "a1_mouse": {"rgb": (7, 0, 7), "mode": "constant"},
    "mode_dial_1": {"rgb": (0, 7, 0), "mode": "constant"},
    "mode_dial_2": {"rgb": (0, 3, 7), "mode": "constant"},
    "mode_dial_3": {"rgb": (7, 6, 0), "mode": "constant"},
    "mode_dial_4": {"rgb": (5, 0, 7), "mode": "constant"},
    "mode_dial_5": {"rgb": (7, 3, 0), "mode": "constant"},
    "idle": {"rgb": (0, 1, 4), "mode": "constant"},
}


def normalize_reactive_rules(custom: dict | None) -> dict[str, dict]:
    """Merge user reactive LED palette overrides onto DEFAULT_REACTIVE_RULES."""
    out = {k: {"rgb": tuple(v["rgb"]), "mode": v["mode"]} for k, v in DEFAULT_REACTIVE_RULES.items()}
    if not isinstance(custom, dict):
        return out
    for key, val in custom.items():
        if key not in out or not isinstance(val, dict):
            continue
        raw_rgb = val.get("rgb")
        if isinstance(raw_rgb, (list, tuple)) and len(raw_rgb) == 3:
            try:
                rgb = tuple(max(0, min(7, int(c))) for c in raw_rgb)
            except (TypeError, ValueError):
                rgb = out[key]["rgb"]
        else:
            rgb = out[key]["rgb"]
        mode = str(val.get("mode", out[key]["mode"]))
        if mode not in LED_MODES:
            mode = out[key]["mode"]
        out[key] = {"rgb": rgb, "mode": mode}
    return out


def compute_reactive_led_entries(
    state: dict,
    rules: dict | None = None,
    led_id: int = 10,
) -> tuple[str, list[bytes]]:
    """Map live FlightDeck state to a (state_name, [4-byte LED entry]) pair."""
    import re

    tbl = rules or DEFAULT_REACTIVE_RULES
    st = state or {}
    detents = [str(d).lower() for d in (st.get("active_detents") or [])]
    dial_txt = str(st.get("active_mode_dial") or "")
    a1_mode = str(st.get("a1_mode") or ("hat" if st.get("a1_hat_mode") else "analog")).lower()

    sim = st.get("sim_telemetry") if isinstance(st.get("sim_telemetry"), dict) else {}
    if st.get("paused"):
        key = "paused"
    elif st.get("shift_held"):
        key = "shift"
    elif sim.get("connected") and (sim.get("master_caution") or sim.get("overheating")):
        key = "sim_caution"
    elif sim.get("connected") and sim.get("silent_running"):
        key = "sim_silent"
    elif sim.get("connected") and sim.get("hardpoints"):
        key = "sim_hardpoints"
    elif sim.get("connected") and sim.get("gear"):
        key = "sim_gear"
    elif sim.get("connected") and sim.get("supercruise"):
        key = "sim_supercruise"
    elif any(("afterburner" in d) or (d in ("ab", "ab_detent")) or re.search(r"\bab\b", d) for d in detents):
        key = "afterburner"
    elif a1_mode == "mouse":
        key = "a1_mouse"
    else:
        m = re.search(r"([1-5])", dial_txt)
        if m:
            key = f"mode_dial_{m.group(1)}"
        else:
            key = "idle"

    spec = tbl.get(key) or DEFAULT_REACTIVE_RULES["idle"]
    r, g, b = spec.get("rgb", (0, 1, 4))
    mode_val = spec.get("mode", "constant")
    lm = LED_MODES.get(mode_val, 1) if isinstance(mode_val, str) else int(mode_val)
    return key, [pack_led_entry(led_id, r, g, b, color_mode=0, led_mode=lm)]


class ReactiveLedController:
    """Rate-limited, change-deduplicated RAM-only reactive LED updater."""

    def __init__(
        self,
        link=None,
        *,
        report_id: int = 0x59,
        report_size: int = 129,
        min_interval: float = 0.15,
    ) -> None:
        self._link = link
        self._owns_link = False
        self._auto_links: list[tuple[object, int, int]] = []
        self._report_id = int(report_id)
        self._report_size = int(report_size)
        self._min_interval = float(min_interval)
        self._last_entries: list[bytes] | None = None
        self._last_sent_at: float = 0.0
        self.last_state: str = ""

    def _close_auto_links(self) -> None:
        for lnk, _, _ in self._auto_links:
            try:
                lnk.close()
            except Exception:
                pass
        self._auto_links = []

    def _ensure_links(self) -> list[tuple[object, int, int]]:
        if self._link is not None:
            return [(self._link, self._report_id, self._report_size)]
        if self._auto_links:
            return self._auto_links
        try:
            import hid  # type: ignore
            from .config import Config
            from .hid_link import HidLink, probe_hidraw_feature_geometry

            raw = hid.enumerate() or []
            seen_paths: set = set()
            opened: list[tuple[object, int, int]] = []
            for d in raw:
                if int(d.get("vendor_id") or 0) == 0x231D:
                    path = d.get("path")
                    if path in seen_paths:
                        continue
                    seen_paths.add(path)
                    pid = int(d.get("product_id") or 0)
                    geom = probe_hidraw_feature_geometry(path)
                    rid, rsize = geom if geom else (self._report_id, self._report_size)
                    cfg = Config(vid=0x231D, pid=pid, report_id=rid, report_size=rsize, path=path)
                    try:
                        hlink = HidLink.open(cfg)
                        opened.append((hlink, rid, rsize))
                    except Exception:
                        continue
            self._auto_links = opened
            return self._auto_links
        except Exception:
            return []

    def _ensure_link(self):
        links = self._ensure_links()
        return links[0][0] if links else None

    def update(
        self,
        state: dict,
        *,
        enabled: bool,
        led_id: int = 10,
        rules: dict | None = None,
        now: float | None = None,
    ) -> dict | None:
        import time

        if not enabled:
            if self._last_entries is not None:
                links = self._ensure_links()
                if links:
                    from .config import Config

                    idle_rgb = DEFAULT_REACTIVE_RULES["idle"]["rgb"]
                    restore_entries = [
                        pack_led_entry(led_id, *idle_rgb, color_mode=0, led_mode=LED_MODES["constant"])
                    ]
                    for lnk, rid, rsize in list(links):
                        try:
                            send_led_test(lnk, Config(report_id=rid, report_size=rsize), restore_entries)
                        except Exception:
                            pass
                self._last_entries = None
                self.last_state = ""
            return None
        t = time.monotonic() if now is None else float(now)
        merged = normalize_reactive_rules(rules) if rules else None
        name, entries = compute_reactive_led_entries(state, rules=merged, led_id=led_id)
        if entries == self._last_entries:
            return None
        if self._last_sent_at > 0.0 and (t - self._last_sent_at) < self._min_interval:
            return None
        links = self._ensure_links()
        if not links:
            return None
        from .config import Config

        last_res = None
        ok_count = 0
        had_error = False
        for lnk, rid, rsize in list(links):
            try:
                cfg = Config(report_id=rid, report_size=rsize)
                last_res = send_led_test(lnk, cfg, entries)
                ok_count += 1
            except Exception:
                had_error = True
        if had_error and self._link is None:
            self._close_auto_links()
        if ok_count == 0 or last_res is None:
            return None
        last_res["reactive_state"] = name
        last_res["devices_updated"] = ok_count
        self._last_entries = list(entries)
        self._last_sent_at = t
        self.last_state = name
        return last_res

    def close(self) -> None:
        self._close_auto_links()
        if self._owns_link and self._link is not None:
            try:
                self._link.close()
            except Exception:
                pass
        if self._owns_link:
            self._link = None
            self._owns_link = False

