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


THROTTLE_USB_PIDS = {0x012B, 0x012C, 0x012D, 0x012E, 0x012F, 0x0130, 0x0131, 0x0132, 0x0133}


def classify_vkb_led_role(pid: int, product_string: str = "") -> str:
    """Classify a connected VKB 0x231D controller as 'throttle' or 'stick' for LED routing."""
    if int(pid) in THROTTLE_USB_PIDS:
        return "throttle"
    low = (product_string or "").lower()
    if any(tok in low for tok in ("stecs", "s-tecs", "throttle", "thq")):
        return "throttle"
    return "stick"


def normalize_reactive_rules(custom: dict | None) -> dict[str, dict]:
    """Merge user reactive LED palette overrides onto DEFAULT_REACTIVE_RULES."""
    out = {
        k: {
            "rgb": tuple(v["rgb"]),
            "rgb2": tuple(v.get("rgb2", (0, 0, 0))),
            "mode": v["mode"],
            "color_mode": v.get("color_mode", "color1"),
        }
        for k, v in DEFAULT_REACTIVE_RULES.items()
    }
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
        raw_rgb2 = val.get("rgb2")
        if isinstance(raw_rgb2, (list, tuple)) and len(raw_rgb2) == 3:
            try:
                rgb2 = tuple(max(0, min(7, int(c))) for c in raw_rgb2)
            except (TypeError, ValueError):
                rgb2 = out[key]["rgb2"]
        else:
            rgb2 = out[key]["rgb2"]
        mode = str(val.get("mode", out[key]["mode"]))
        if mode not in LED_MODES:
            mode = out[key]["mode"]
        cmode = str(val.get("color_mode", out[key]["color_mode"]))
        if cmode not in COLOR_MODES:
            cmode = out[key]["color_mode"]
        out[key] = {"rgb": rgb, "rgb2": rgb2, "mode": mode, "color_mode": cmode}
    return out


def parse_led_ids(raw, default: Sequence[int] = (0, 10)) -> list[int]:
    """Parse single int, list/tuple, or comma/space-separated LED IDs into unique 0..127 ints (max 12)."""
    import re

    out: list[int] = []
    if isinstance(raw, bool):
        raw = None
    if isinstance(raw, int):
        if 0 <= raw <= 127:
            out.append(raw)
    elif isinstance(raw, (list, tuple, set)):
        for item in raw:
            try:
                val = int(item)
            except (TypeError, ValueError):
                continue
            if 0 <= val <= 127 and val not in out:
                out.append(val)
    elif isinstance(raw, str):
        for tok in re.split(r"[\s,;]+", raw.strip()):
            if not tok:
                continue
            try:
                val = int(tok, 10)
            except ValueError:
                continue
            if 0 <= val <= 127 and val not in out:
                out.append(val)
    if not out:
        for item in default:
            val = max(0, min(127, int(item)))
            if val not in out:
                out.append(val)
    return out[:12]


def send_ram_leds_to_hardware(entries: Sequence[bytes], *, device_role: str = "all") -> dict:
    """Send a RAM-only 0xA5 0x0A LED report to connected VKB (VID 0x231D) controllers."""
    if os.environ.get("VKB_FLIGHTDECK_NO_LIVE_HID") == "1":
        return {"devices_updated": 0, "devices": [], "skipped": True}
    role_filter = str(device_role or "all").strip().lower()
    try:
        import hid  # type: ignore
        from .config import Config
        from .hid_link import HidLink, probe_hidraw_feature_geometry
    except Exception as exc:
        return {"devices_updated": 0, "devices": [], "error": str(exc)}

    opened: list[tuple[str, object, object]] = []
    seen_paths: set = set()
    try:
        for d in (hid.enumerate() or []):
            if int(d.get("vendor_id") or 0) != 0x231D:
                continue
            path = d.get("path")
            if path in seen_paths:
                continue
            seen_paths.add(path)
            pid = int(d.get("product_id") or 0)
            name = str(d.get("product_string") or f"0x231d:0x{pid:04x}").strip()
            if role_filter in ("stick", "throttle") and classify_vkb_led_role(pid, name) != role_filter:
                continue
            geom = probe_hidraw_feature_geometry(path)
            rid, rsize = geom if geom else (0x59, 129)
            cfg = Config(vid=0x231D, pid=pid, path=path, report_id=rid, report_size=rsize)
            try:
                lnk = HidLink.open(cfg)
                opened.append((name, lnk, cfg))
            except Exception:
                continue
        updated_names: list[str] = []
        for name, lnk, cfg in opened:
            try:
                send_led_test(lnk, cfg, entries)
                updated_names.append(name)
            except Exception:
                continue
        return {"devices_updated": len(updated_names), "devices": updated_names}
    finally:
        for _name, lnk, _cfg in opened:
            try:
                lnk.close()
            except Exception:
                pass


def restore_factory_leds_from_nvram(
    *,
    device_role: str = "all",
    clear_ids: Sequence[int] = (0, 1, 2, 10, 11),
) -> dict:
    """Read each controller's saved NVRAM LED table (read-only) and restore baseline LEDs in RAM."""
    if os.environ.get("VKB_FLIGHTDECK_NO_LIVE_HID") == "1":
        return {"devices_updated": 0, "devices": [], "restored": {}, "skipped": True}
    role_filter = str(device_role or "all").strip().lower()
    try:
        import hid  # type: ignore
        from .block_io import njoy32_read_block
        from .config import Config
        from .hid_link import HidLink, probe_hidraw_feature_geometry
        from .nvram import decode_njoy32_led_events, derive_njoy32_rc4_key, rc4_crypt
    except Exception as exc:
        return {"devices_updated": 0, "devices": [], "restored": {}, "error": str(exc)}

    updated_names: list[str] = []
    restored: dict[str, list[dict]] = {}
    seen_paths: set = set()
    for d in (hid.enumerate() or []):
        if int(d.get("vendor_id") or 0) != 0x231D:
            continue
        path = d.get("path")
        if path in seen_paths:
            continue
        seen_paths.add(path)
        pid = int(d.get("product_id") or 0)
        name = str(d.get("product_string") or f"0x231d:0x{pid:04x}").strip()
        if role_filter in ("stick", "throttle") and classify_vkb_led_role(pid, name) != role_filter:
            continue
        geom = probe_hidraw_feature_geometry(path)
        rid, rsize = geom if geom else (0x59, 129)
        cfg = Config(vid=0x231D, pid=pid, path=path, report_id=rid, report_size=rsize)
        lnk = None
        try:
            lnk = HidLink.open(cfg)
            lnk.drain()
            cpuid = njoy32_read_block(lnk, cfg, 0x0B, 0, 0x78)
            key15 = derive_njoy32_rc4_key(cpuid.data)
            lnk.drain()
            prof_res = njoy32_read_block(lnk, cfg, 0x02, 0x0000, 0x0C00)
            plain = rc4_crypt(prof_res.data, key15)
            if plain[0:2] != b"\xff\xff":
                continue
            events = decode_njoy32_led_events(plain, 0x3B8, 32)
            by_lid: dict[int, dict] = {}
            # First pass: Always-On (0x01) baseline LEDs
            for ev in events:
                if ev["event_id"] == 0x01 and ev["led_id"] not in by_lid:
                    by_lid[ev["led_id"]] = ev
            # Second pass: Mode Dial position 1 (0x26, param1=1) if led_id not already covered
            for ev in events:
                if ev["event_id"] == 0x26 and ev["param1"] == 1 and ev["led_id"] not in by_lid:
                    by_lid[ev["led_id"]] = ev

            entries: list[bytes] = []
            summary: list[dict] = []
            for lid, ev in sorted(by_lid.items()):
                if len(entries) >= 12:
                    break
                entries.append(pack_led_entry(
                    lid, ev["r1"], ev["g1"], ev["b1"], ev["r2"], ev["g2"], ev["b2"],
                    color_mode=ev["color_mode"], led_mode=ev["led_mode"],
                ))
                summary.append({
                    "led_id": lid,
                    "rgb": [ev["r1"], ev["g1"], ev["b1"]],
                    "led_mode": ev["led_mode"],
                    "event": ev["event_name"],
                })
            for lid in clear_ids:
                if lid not in by_lid and len(entries) < 12:
                    entries.append(pack_led_entry(lid, 0, 0, 0, color_mode=0, led_mode=LED_MODES["off"]))
                    summary.append({"led_id": int(lid), "rgb": [0, 0, 0], "led_mode": 0, "event": "Cleared"})
            if entries:
                send_led_test(lnk, cfg, entries)
                updated_names.append(name)
                restored[name] = summary
        except Exception:
            continue
        finally:
            if lnk is not None:
                try:
                    lnk.close()
                except Exception:
                    pass
    return {"devices_updated": len(updated_names), "devices": updated_names, "restored": restored}


def resolve_mode_dial_slot(state: dict) -> int | None:
    """Resolve active STECS Mode Dial slot (1..5) from active_mode_dial text or latched B3..B7."""
    import re

    st = state or {}
    dial_txt = str(st.get("active_mode_dial") or "")
    m = re.search(r"([1-5])", dial_txt)
    if m:
        return int(m.group(1))
    held_thr = None
    held = st.get("held")
    if isinstance(held, dict):
        held_thr = held.get("throttle")
    if held_thr is None:
        held_thr = st.get("held_throttle")
    if isinstance(held_thr, (list, tuple, set)):
        for b in held_thr:
            bs = str(b).strip()
            if bs in ("3", "4", "5", "6", "7"):
                return int(bs) - 2
    return None


def compute_mode_dial_led_entry(
    state: dict,
    rules: dict | None = None,
    dial_led_id: int = 2,
) -> bytes:
    """Compute the 4-byte LED entry for the STECS Mode Dial LED (default LED #2)."""
    tbl = rules or DEFAULT_REACTIVE_RULES
    slot = resolve_mode_dial_slot(state)
    key = f"mode_dial_{slot}" if slot else "mode_dial_1"
    spec = tbl.get(key) or DEFAULT_REACTIVE_RULES.get(key) or DEFAULT_REACTIVE_RULES["mode_dial_1"]
    r, g, b = spec.get("rgb", (0, 7, 0))
    r2, g2, b2 = spec.get("rgb2", (0, 0, 0))
    mode_val = spec.get("mode", "constant")
    lm = LED_MODES.get(mode_val, 1) if isinstance(mode_val, str) else int(mode_val)
    cm_val = spec.get("color_mode", "color1")
    cm = COLOR_MODES.get(cm_val, 0) if isinstance(cm_val, str) else int(cm_val)
    return pack_led_entry(max(0, min(127, int(dial_led_id))), r, g, b, r2, g2, b2, color_mode=cm, led_mode=lm)


def extract_palette_from_led_events(events: list[dict]) -> dict:
    """Extract FlightDeck reactive_led_palette overrides from decoded +0x3B8 NVRAM LED events."""
    rev_led = {v: k for k, v in LED_MODES.items()}
    rev_cm = {v: k for k, v in COLOR_MODES.items()}
    patch: dict[str, dict] = {}
    idle_lid = -1
    for ev in events or []:
        if not isinstance(ev, dict):
            continue
        ev_id = int(ev.get("event_id", 0))
        lid = int(ev.get("led_id", 0))
        p1 = int(ev.get("param1", 0))
        entry = {
            "rgb": [int(ev.get("r1", 0)), int(ev.get("g1", 0)), int(ev.get("b1", 0))],
            "rgb2": [int(ev.get("r2", 0)), int(ev.get("g2", 0)), int(ev.get("b2", 0))],
            "mode": rev_led.get(int(ev.get("led_mode", 1)), "constant"),
            "color_mode": rev_cm.get(int(ev.get("color_mode", 0)), "color1"),
        }
        if ev_id == 0x01:
            if "idle" not in patch or (lid == 10 and idle_lid != 10):
                patch["idle"] = entry
                idle_lid = lid
        elif ev_id == 0x26 and 1 <= p1 <= 5:
            patch[f"mode_dial_{p1}"] = entry
        elif ev_id == 0x0D and "shift" not in patch:
            patch["shift"] = entry
        elif ev_id == 0x1E and "a1_mouse" not in patch:
            patch["a1_mouse"] = entry
    return patch


def read_factory_led_palette_from_nvram(*, device_role: str = "all") -> dict:
    """Strictly read-only NVRAM (+0x3B8) read across connected VKB controllers to import factory LED colors."""
    import os
    if os.environ.get("VKB_FLIGHTDECK_NO_LIVE_HID") == "1":
        return {"devices_read": 0, "devices": [], "palette_patch": {}, "events_by_device": {}}
    try:
        import hid  # type: ignore
        from .block_io import njoy32_read_block
        from .config import Config
        from .hid_link import HidLink, probe_hidraw_feature_geometry
        from .nvram import decode_njoy32_led_events, derive_njoy32_rc4_key, rc4_crypt
    except Exception:
        return {"devices_read": 0, "devices": [], "palette_patch": {}, "events_by_device": {}}

    role_filter = str(device_role or "all").strip().lower()
    raw = hid.enumerate() or []
    seen_paths: set = set()
    read_names: list[str] = []
    merged_patch: dict[str, dict] = {}
    events_by_dev: dict[str, list[dict]] = {}
    stick_idle_set = False
    for d in raw:
        if int(d.get("vendor_id") or 0) != 0x231D:
            continue
        path = d.get("path")
        if path in seen_paths:
            continue
        seen_paths.add(path)
        pid = int(d.get("product_id") or 0)
        name = str(d.get("product_string") or f"0x231d:0x{pid:04x}").strip()
        role = classify_vkb_led_role(pid, name)
        if role_filter in ("stick", "throttle") and role != role_filter:
            continue
        geom = probe_hidraw_feature_geometry(path)
        rid, rsize = geom if geom else (0x59, 129)
        cfg = Config(vid=0x231D, pid=pid, path=path, report_id=rid, report_size=rsize)
        lnk = None
        try:
            lnk = HidLink.open(cfg)
            lnk.drain()
            cpuid = njoy32_read_block(lnk, cfg, 0x0B, 0, 0x78)
            key15 = derive_njoy32_rc4_key(cpuid.data)
            lnk.drain()
            prof_res = njoy32_read_block(lnk, cfg, 0x02, 0x0000, 0x0C00)
            plain = rc4_crypt(prof_res.data, key15)
            if plain[0:2] != b"\xff\xff":
                continue
            events = decode_njoy32_led_events(plain, 0x3B8, 32)
            read_names.append(name)
            events_by_dev[name] = events
            dev_patch = extract_palette_from_led_events(events)
            for k, v in dev_patch.items():
                if k == "idle":
                    if role == "stick" or not stick_idle_set:
                        merged_patch["idle"] = v
                        if role == "stick":
                            stick_idle_set = True
                else:
                    merged_patch[k] = v
        except Exception:
            continue
        finally:
            if lnk is not None:
                try:
                    lnk.close()
                except Exception:
                    pass
    return {
        "devices_read": len(read_names),
        "devices": read_names,
        "palette_patch": merged_patch,
        "events_by_device": events_by_dev,
    }


def compute_reactive_led_entries(
    state: dict,
    rules: dict | None = None,
    led_id: int = 10,
    led_ids=None,
) -> tuple[str, list[bytes]]:
    """Map live FlightDeck state to a (state_name, [4-byte LED entries]) pair."""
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
        slot = resolve_mode_dial_slot(st)
        if slot:
            key = f"mode_dial_{slot}"
        else:
            key = "idle"

    spec = tbl.get(key) or DEFAULT_REACTIVE_RULES["idle"]
    r, g, b = spec.get("rgb", (0, 1, 4))
    r2, g2, b2 = spec.get("rgb2", (0, 0, 0))
    mode_val = spec.get("mode", "constant")
    lm = LED_MODES.get(mode_val, 1) if isinstance(mode_val, str) else int(mode_val)
    cm_val = spec.get("color_mode", "color1")
    cm = COLOR_MODES.get(cm_val, 0) if isinstance(cm_val, str) else int(cm_val)
    ids = parse_led_ids(led_ids, default=(int(led_id),)) if led_ids is not None else [max(0, min(127, int(led_id)))]
    return key, [pack_led_entry(lid, r, g, b, r2, g2, b2, color_mode=cm, led_mode=lm) for lid in ids]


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
        for item in self._auto_links:
            try:
                item[0].close()
            except Exception:
                pass
        self._auto_links = []

    def _ensure_links(self) -> list[tuple[object, int, int, str]]:
        if self._link is not None:
            return [(self._link, self._report_id, self._report_size, "stick")]
        if self._auto_links:
            return self._auto_links
        try:
            import hid  # type: ignore
            from .config import Config
            from .hid_link import HidLink, probe_hidraw_feature_geometry

            raw = hid.enumerate() or []
            seen_paths: set = set()
            opened: list[tuple[object, int, int, str]] = []
            for d in raw:
                if int(d.get("vendor_id") or 0) == 0x231D:
                    path = d.get("path")
                    if path in seen_paths:
                        continue
                    seen_paths.add(path)
                    pid = int(d.get("product_id") or 0)
                    name = str(d.get("product_string") or "")
                    role = classify_vkb_led_role(pid, name)
                    geom = probe_hidraw_feature_geometry(path)
                    rid, rsize = geom if geom else (self._report_id, self._report_size)
                    cfg = Config(vid=0x231D, pid=pid, report_id=rid, report_size=rsize, path=path)
                    try:
                        hlink = HidLink.open(cfg)
                        opened.append((hlink, rid, rsize, role))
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
        led_ids=None,
        per_device_leds: bool = False,
        stick_led_ids=None,
        throttle_led_ids=None,
        stecs_dial_led_sync: bool = False,
        stecs_dial_led_id: int = 2,
        stealth_off: bool = False,
        rules: dict | None = None,
        now: float | None = None,
    ) -> dict | None:
        import time

        ids = parse_led_ids(led_ids, default=(int(led_id),)) if led_ids is not None else [max(0, min(127, int(led_id)))]
        s_ids = parse_led_ids(stick_led_ids, default=ids) if per_device_leds else ids
        t_ids = parse_led_ids(throttle_led_ids, default=ids) if per_device_leds else ids
        dial_lid = max(0, min(127, int(stecs_dial_led_id)))
        merged = normalize_reactive_rules(rules) if rules else None
        if not enabled and not stealth_off:
            if self._last_entries is not None:
                links = self._ensure_links()
                if links:
                    from .config import Config

                    idle_spec = (merged or DEFAULT_REACTIVE_RULES).get("idle") or DEFAULT_REACTIVE_RULES["idle"]
                    ir, ig, ib = idle_spec.get("rgb", (0, 1, 4))
                    ir2, ig2, ib2 = idle_spec.get("rgb2", (0, 0, 0))
                    im_raw = idle_spec.get("mode", "constant")
                    im = LED_MODES.get(im_raw, 1) if isinstance(im_raw, str) else int(im_raw)
                    icm_raw = idle_spec.get("color_mode", "color1")
                    icm = COLOR_MODES.get(icm_raw, 0) if isinstance(icm_raw, str) else int(icm_raw)
                    s_rest = [pack_led_entry(lid, ir, ig, ib, ir2, ig2, ib2, color_mode=icm, led_mode=im) for lid in s_ids]
                    if stecs_dial_led_sync:
                        t_base_ids = [lid for lid in t_ids if lid != dial_lid]
                        t_rest = [pack_led_entry(lid, ir, ig, ib, ir2, ig2, ib2, color_mode=icm, led_mode=im) for lid in t_base_ids]
                        t_rest.append(compute_mode_dial_led_entry(state, rules=merged, dial_led_id=dial_lid))
                    else:
                        t_rest = [pack_led_entry(lid, ir, ig, ib, ir2, ig2, ib2, color_mode=icm, led_mode=im) for lid in t_ids]
                    for item in list(links):
                        lnk, rid, rsize = item[0], item[1], item[2]
                        role = item[3] if len(item) > 3 else "stick"
                        try:
                            send_led_test(lnk, Config(report_id=rid, report_size=rsize), t_rest if role == "throttle" else s_rest)
                        except Exception:
                            pass
                self._last_entries = None
                self.last_state = ""
            return None
        t = time.monotonic() if now is None else float(now)
        if stealth_off:
            name = "stealth_off"
            stick_entries = [pack_led_entry(lid, 0, 0, 0, color_mode=0, led_mode=LED_MODES["off"]) for lid in s_ids]
            t_off_ids = list(t_ids)
            if stecs_dial_led_sync and dial_lid not in t_off_ids:
                t_off_ids.append(dial_lid)
            throttle_entries = [pack_led_entry(lid, 0, 0, 0, color_mode=0, led_mode=LED_MODES["off"]) for lid in t_off_ids]
        else:
            name, stick_entries = compute_reactive_led_entries(state, rules=merged, led_id=led_id, led_ids=s_ids)
            if stecs_dial_led_sync:
                t_base_ids = [lid for lid in t_ids if lid != dial_lid]
                _, t_base_entries = (
                    compute_reactive_led_entries(state, rules=merged, led_id=led_id, led_ids=t_base_ids)
                    if t_base_ids
                    else ("", [])
                )
                if (state or {}).get("paused"):
                    _, dial_entries = compute_reactive_led_entries(state, rules=merged, led_id=dial_lid, led_ids=[dial_lid])
                else:
                    dial_entries = [compute_mode_dial_led_entry(state, rules=merged, dial_led_id=dial_lid)]
                throttle_entries = list(t_base_entries) + list(dial_entries)
            elif per_device_leds and t_ids != s_ids:
                _, throttle_entries = compute_reactive_led_entries(state, rules=merged, led_id=led_id, led_ids=t_ids)
            else:
                throttle_entries = stick_entries
        dedup_key = (tuple(stick_entries), tuple(throttle_entries))
        if dedup_key == self._last_entries:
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
        for item in list(links):
            lnk, rid, rsize = item[0], item[1], item[2]
            role = item[3] if len(item) > 3 else "stick"
            ents = throttle_entries if ((per_device_leds or stecs_dial_led_sync) and role == "throttle") else stick_entries
            try:
                cfg = Config(report_id=rid, report_size=rsize)
                last_res = send_led_test(lnk, cfg, ents)
                ok_count += 1
            except Exception:
                had_error = True
        if had_error and self._link is None:
            self._close_auto_links()
        if ok_count == 0 or last_res is None:
            return None
        last_res["reactive_state"] = name
        last_res["devices_updated"] = ok_count
        self._last_entries = dedup_key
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

