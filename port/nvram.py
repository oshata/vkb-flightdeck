"""Read-only Phase 2 NVRAM / .cfg layout inspector (Experimental, spec docs/profile_layout.md)."""
from __future__ import annotations

import hashlib

from .crc import crc32_image

NG_BLOCK_SIZE = 0xC00  # 3072 bytes per NG PAR or PROFILE block

# Verified from VKBDevCfg-C_v0.93.89 DAT_00dab588 + 0x411050 (dw3 >>= 3) + 0x41107c (dw1 = 0x4e8d6cd2)
NJOY32_SYS_ENCODE_MASTER_KEY_13 = bytes.fromhex("f91462a0d26c8d4e88c6b04c29")


def derive_njoy32_rc4_key(cpuid_120: bytes) -> bytes:
    """Derive the 15-byte per-device SYS_Encode RC4 key from a 120 B cmd_READ_CPUID (0x0B) reply."""
    if not isinstance(cpuid_120, (bytes, bytearray)) or len(cpuid_120) < 0x68:
        raise ValueError("CPUID payload must be at least 0x68 (104) bytes")
    return rc4_crypt(bytes(cpuid_120[0x58:0x68]), NJOY32_SYS_ENCODE_MASTER_KEY_13)[:15]


def parse_njoy32_fw_version(buf: bytes) -> str | None:
    """Decode NJoy32 NG firmware version from plaintext header @+0x008 when bytes 0..1 == 0xFFFF."""
    if len(buf) < 10 or buf[0:2] != b"\xff\xff":
        return None
    ver = int.from_bytes(buf[8:10], "little")
    if ver == 0 or ver == 0xFFFF:
        return None
    return f"v{(ver >> 12) & 0xF}.{(ver >> 8) & 0xF}{(ver >> 4) & 0xF}.{ver & 0xF:X} (0x{ver:04x})"


def rc4_crypt(data: bytes, key: bytes) -> bytes:
    """Standard RC4 cipher matching VKBDevCfg FUN_004e9a58 (SYS_Encode)."""
    if not key:
        raise ValueError("RC4 key must not be empty")
    s = list(range(256))
    j = 0
    klen = len(key)
    for i in range(256):
        j = (j + s[i] + key[i % klen]) & 0xFF
        s[i], s[j] = s[j], s[i]

    out = bytearray(len(data))
    i = 0
    j = 0
    for idx, b in enumerate(data):
        i = (i + 1) & 0xFF
        j = (j + s[i]) & 0xFF
        s[i], s[j] = s[j], s[i]
        out[idx] = b ^ s[(s[i] + s[j]) & 0xFF]
    return bytes(out)


def _describe_region(buf: bytes, base_offset: int, name: str, rel: int, size: int) -> dict:
    chunk = buf[rel:rel + size]
    nonzero = sum(1 for b in chunk if b != 0 and b != 0xFF)
    return {
        "name": name,
        "offset": base_offset + rel,
        "rel_offset": f"0x{rel:x}",
        "size": len(chunk),
        "nonzero": nonzero,
        "head_hex": chunk[:16].hex(" "),
    }


NG_BUTTON_OPCODES = {
    0: "Button / Standard",
    1: "Toggle / Latch",
    2: "Generator / Pulse",
    3: "Logical / Shift / Tempo",
    4: "Extended (2-Slot)",
    5: "Switch / Mode",
    6: "Encoder / Step",
    7: "HAT / POV",
    12: "Extended Macro (2-Slot)",
}

NG_BOOL_FUNCS = {
    0: "None",
    1: "AND",
    2: "OR",
    3: "XOR",
    4: "JMP",
    5: "NOT",
    13: "Axis2Btn / Multi-Step",
    17: "Range / Band",
}

NJOY32_LED_EVENTS = {
    0x00: "Disabled",
    0x01: "Zero / Always On",
    0x04: "Sys / Cal Fault",
    0x0D: "Shift Active",
    0x1E: "POV / Ministick Mode",
    0x26: "Rotary Mode Dial",
}


def decode_njoy32_hw_axes(buf: bytes) -> list[dict]:
    """Decode hardware-verified 8 x 8 B axis config (+0x040) paired with 8 x 8 B cal (+0x080)."""
    out: list[dict] = []
    if len(buf) < 0x0C0:
        return out
    for idx in range(8):
        cfg_off = 0x040 + idx * 8
        cal_off = 0x080 + idx * 8
        cfg_rec = buf[cfg_off:cfg_off + 8]
        cal_rec = buf[cal_off:cal_off + 8]
        active = (cfg_rec != b"\x00" * 8 and cfg_rec != b"\xff" * 8) or (
            cal_rec != b"\x00" * 8 and cal_rec != b"\xff" * 8
        )
        out.append({
            "axis_num": idx + 1,
            "offset": f"0x{cfg_off:03x}",
            "active": active,
            "deadzone_byte": cfg_rec[0],
            "axis_id_tag": f"0x{cfg_rec[4]:02x}",
            "resolution_bits": cfg_rec[6],
            "config_hex": cfg_rec.hex(),
            "cal_hex": cal_rec.hex(),
        })
    return out


def decode_njoy32_hw_buttons(buf: bytes) -> list[dict]:
    """Decode hardware-verified 2-byte physical button matrix slots at +0x140..+0x27F."""
    out: list[dict] = []
    if len(buf) < 0x280:
        return out
    for slot in range(160):
        off = 0x140 + slot * 2
        b0, b1 = buf[off], buf[off + 1]
        if (b0 & 0x80) == 0 or b0 == 0xFF:
            continue
        out.append({
            "slot": slot + 1,
            "offset": f"0x{off:03x}",
            "logical_btn": (b0 & 0x7F) + 1,
            "b0_hex": f"0x{b0:02x}",
            "b1_hex": f"0x{b1:02x}",
            "raw_hex": f"{b0:02x}{b1:02x}",
        })
    return out


def inspect_njoy32_curve_table(buf: bytes) -> dict:
    """Inspect the 128-byte hardware response curve table at +0x0C0..+0x13F (0x80 = 1:1 linear)."""
    if len(buf) < 0x140:
        return {"linear_bytes": 0, "custom_bytes": 0, "is_linear_default": True}
    chunk = buf[0x0C0:0x140]
    linear_bytes = chunk.count(0x80)
    custom_bytes = sum(1 for b in chunk if b not in (0x00, 0x80, 0xFF))
    return {
        "linear_bytes": linear_bytes,
        "custom_bytes": custom_bytes,
        "is_linear_default": custom_bytes <= 2,
    }


def decode_njoy32_led_events(buf: bytes, base_offset: int = 0x3B8, max_entries: int = 32) -> list[dict]:
    """Decode hardware-verified 6-byte NJoy32 LED event records at +0x3B8."""
    from .led import unpack_led_entry

    out: list[dict] = []
    for idx in range(max_entries):
        off = base_offset + idx * 6
        if off + 6 > len(buf):
            break
        rec = buf[off:off + 6]
        if rec == b"\x00" * 6 or rec == b"\xff" * 6:
            continue
        ev_id = rec[3]
        if ev_id in (0x00, 0xFF):
            continue
        unpacked = unpack_led_entry(bytes([rec[5] & 0x7F, rec[0], rec[1], rec[2]]))
        out.append({
            "index": idx,
            "offset": f"0x{off:03x}",
            "event_id": ev_id,
            "event_name": NJOY32_LED_EVENTS.get(ev_id, f"Event 0x{ev_id:02x}"),
            "param1": rec[4],
            "flags_b5": rec[5],
            **unpacked,
            "raw_hex": rec.hex(),
        })
    return out


def decode_ng_physical_buttons(prof: bytes) -> list[dict]:
    """Decode the 128 x 3-byte physical button table at +0x800 in a 0xC00 NG profile."""
    out: list[dict] = []
    if len(prof) < 0x800 + 128 * 3:
        return out
    for idx in range(128):
        off = 0x800 + idx * 3
        rec = prof[off:off + 3]
        if rec == b"\x00\x00\x00" or rec == b"\xff\xff\xff":
            continue
        b0, b1, b2 = rec[0], rec[1], rec[2]
        opcode = b0 >> 3
        out.append({
            "phys_btn": idx + 1,
            "offset": f"0x{off:03x}",
            "opcode": opcode,
            "opcode_name": NG_BUTTON_OPCODES.get(opcode, f"Opcode {opcode}"),
            "submode": b0 & 7,
            "param": b1 & 0x7F,
            "two_slot": opcode in (4, 12),
            "flags": b2,
            "raw_hex": rec.hex(),
        })
    return out


def decode_ng_booleans(prof: bytes, max_entries: int = 32) -> list[dict]:
    """Decode 8-byte boolean / axis2btn entries at +0x470 in a 0xC00 NG profile."""
    out: list[dict] = []
    for idx in range(max_entries):
        off = 0x470 + idx * 8
        if off + 8 > len(prof):
            break
        rec = prof[off:off + 8]
        fn_bits = (rec[5] | (rec[6] << 8)) & 0x7C0
        if fn_bits == 0 or rec[3] == 0xFF:
            continue
        fcode = fn_bits >> 6
        out.append({
            "index": idx,
            "offset": f"0x{off:03x}",
            "target_btn": rec[3] + 1,
            "func_code": fcode,
            "func_name": NG_BOOL_FUNCS.get(fcode, f"Func {fcode}"),
            "virtual_layer": bool(rec[5] & 2),
            "span": (rec[6] & 0x78) >> 3,
            "raw_hex": rec.hex(),
        })
    return out


def decode_ng_encoders_pov(prof: bytes, max_entries: int = 12) -> list[dict]:
    """Decode 6-byte Encoder / POV-to-Buttons records at +0x270..+0x2B7 (before +0x2B9 shift hdr)."""
    out: list[dict] = []
    for idx in range(max_entries):
        off = 0x270 + idx * 6
        if off + 6 > len(prof):
            break
        rec = prof[off:off + 6]
        if rec == b"\x00" * 6 or rec == b"\xff" * 6:
            continue
        mode = rec[0] & 7
        base_raw = rec[4] & 0x7F
        if mode == 0 and base_raw == 0:
            continue
        out.append({
            "index": idx,
            "offset": f"0x{off:03x}",
            "mode": mode,
            "flags": rec[2],
            "base_btn": base_raw + 1,
            "raw_hex": rec.hex(),
        })
    return out


def decode_ng_hat_axis2btn(prof: bytes, max_entries: int = 16) -> list[dict]:
    """Decode 4-byte HAT / Axis2Btn mapping entries at +0x2C0 in a 0xC00 NG profile."""
    out: list[dict] = []
    for idx in range(max_entries):
        off = 0x2C0 + idx * 4
        if off + 4 > len(prof):
            break
        rec = prof[off:off + 4]
        if rec == b"\x00" * 4 or rec == b"\xff" * 4:
            continue
        out.append({
            "index": idx,
            "offset": f"0x{off:03x}",
            "flags": rec[0],
            "target_btn": (rec[1] >> 1) + 1,
            "raw_hex": rec.hex(),
        })
    return out


def decode_ng_logical_buttons(prof: bytes) -> list[dict]:
    """Scan +0x9E0..+0xBBF (480 B) as 120 x 4-byte logical/extended button slots."""
    out: list[dict] = []
    if len(prof) < 0x9E0 + 0x1E0:
        return out
    for slot in range(120):
        off = 0x9E0 + slot * 4
        rec = prof[off:off + 4]
        if rec == b"\x00" * 4 or rec == b"\xff" * 4:
            continue
        out.append({
            "slot": slot + 1,
            "offset": f"0x{off:03x}",
            "b0": rec[0],
            "b1": rec[1],
            "b2": rec[2],
            "b3": rec[3],
            "raw_hex": rec.hex(),
        })
    return out


def inspect_nvram(blob: bytes, *, ng: bool = True, rc4_key: bytes | None = None) -> dict:
    """Decode structural headers and verified sub-tables from an NVRAM backup dump."""
    if not isinstance(blob, (bytes, bytearray)) or not blob:
        raise ValueError("NVRAM blob must not be empty")
    raw = bytes(blob)
    work = rc4_crypt(raw, rc4_key) if rc4_key else raw

    flags: dict = {}
    regions: list[dict] = []
    axes_classic: list[dict] = []
    buttons_ng: list[dict] = []
    booleans_ng: list[dict] = []
    encoders_pov_ng: list[dict] = []
    hat_axis2btn_ng: list[dict] = []
    logical_buttons_ng: list[dict] = []
    shift_header_ng: dict = {}

    if ng:
        prof: bytes | None = None
        prof_off = 0
        if len(work) == NG_BLOCK_SIZE:
            layout = "nextgen_profile_3072"
            prof = work
            prof_off = 0
        elif len(work) >= 2 * NG_BLOCK_SIZE and len(work) % NG_BLOCK_SIZE == 0:
            n_prof = (len(work) // NG_BLOCK_SIZE) - 1
            layout = f"nextgen_par_plus_{n_prof}_profiles"
            prof = work[NG_BLOCK_SIZE:2 * NG_BLOCK_SIZE]
            prof_off = NG_BLOCK_SIZE
        elif len(work) > NG_BLOCK_SIZE:
            layout = "nextgen_combined_par_profile"
            prof_off = len(work) - NG_BLOCK_SIZE
            prof = work[prof_off:]
        else:
            layout = "raw_short"

        if prof is not None and len(prof) == NG_BLOCK_SIZE:
            flags = {
                "profile_flags_0x00c": prof[0x00C],
                "bit0_active": bool(prof[0x00C] & 1),
            }
            regions = [
                _describe_region(prof, prof_off, "ng_table_6c0", 0x6C0, 0x100),
                _describe_region(prof, prof_off, "ng_table_800", 0x800, 0x180),
                _describe_region(prof, prof_off, "ng_table_9e0", 0x9E0, 0x1E0),
            ]
            buttons_ng = decode_ng_physical_buttons(prof)
            booleans_ng = decode_ng_booleans(prof)
            encoders_pov_ng = decode_ng_encoders_pov(prof)
            hat_axis2btn_ng = decode_ng_hat_axis2btn(prof)
            logical_buttons_ng = decode_ng_logical_buttons(prof)
            shift_header_ng = {
                "enabled": bool(prof[0x2BB] & 1),
                "base_btn": (prof[0x2B9] >> 1) + 1,
                "flags_2ba": prof[0x2BA],
                "secondary_2bd": prof[0x2BD],
            }
    else:
        if len(work) == 0x400:
            layout = "classic_1024"
        elif len(work) > 0x400:
            layout = "classic_extended"
        else:
            layout = "raw_short"

        if len(work) >= 0x20:
            flags = {
                "compat_sig_0x002": work[0x002],
                "flags_0x00b": work[0x00B],
                "ext_flags_0x00e": work[0x00E],
                "mode_flags_0x010": work[0x010],
                "active_profile_0x01d": work[0x01D],
            }
        if len(work) >= 0x3B0:
            for idx in range(8):
                off = 0x330 + idx * 0x10
                rec = work[off:off + 0x10]
                axes_classic.append({
                    "index": idx,
                    "axis_num": idx + 1,
                    "offset": f"0x{off:03x}",
                    "enabled": bool(rec[0] & 0x80),
                    "mpl": rec[1] & 0x0F,
                    "sensor_type": rec[2] & 0x1F,
                    "raw_hex": rec.hex(),
                })

    fw_version = parse_njoy32_fw_version(work)
    led_header_hex = ""
    led_events: list[dict] = []
    hw_axes: list[dict] = []
    hw_buttons: list[dict] = []
    hw_curves: dict = {"linear_bytes": 0, "custom_bytes": 0, "is_linear_default": True}
    if len(work) >= 0x478 and work[0:2] == b"\xff\xff":
        led_header_hex = work[0x3B0:0x3B8].hex(" ")
        led_events = decode_njoy32_led_events(work, 0x3B8, 32)
        hw_axes = decode_njoy32_hw_axes(work)
        hw_buttons = decode_njoy32_hw_buttons(work)
        hw_curves = inspect_njoy32_curve_table(work)
        if not axes_classic and len(work) >= 0x3B0:
            for idx in range(8):
                off = 0x330 + idx * 0x10
                rec = work[off:off + 0x10]
                axes_classic.append({
                    "index": idx,
                    "axis_num": idx + 1,
                    "offset": f"0x{off:03x}",
                    "enabled": bool(rec[0] & 0x80),
                    "mpl": rec[1] & 0x0F,
                    "sensor_type": rec[2] & 0x1F,
                    "raw_hex": rec.hex(),
                })
    unique_bytes = len(set(work))
    zero_bytes = work.count(0)
    likely_encrypted = (
        len(work) >= 512 and unique_bytes >= 245 and (zero_bytes / len(work)) < 0.05
    )
    profile_stats = {
        "active_buttons": len(buttons_ng),
        "active_booleans": len(booleans_ng),
        "active_encoders_pov": len(encoders_pov_ng),
        "active_hat_axis2btn": len(hat_axis2btn_ng),
        "active_logical_slots": len(logical_buttons_ng),
        "active_led_events": len(led_events),
        "active_hw_axes": sum(1 for a in hw_axes if a.get("active")),
        "active_hw_buttons": len(hw_buttons),
        "nonzero_ratio": round(1.0 - (zero_bytes / float(len(work))), 3),
    }

    return {
        "experimental": True,
        "size": len(work),
        "sha256": hashlib.sha256(work).hexdigest(),
        "crc32": f"{crc32_image(work):08x}",
        "ng": bool(ng),
        "rc4_applied": bool(rc4_key),
        "fw_version": fw_version,
        "unique_bytes": unique_bytes,
        "zero_bytes": zero_bytes,
        "likely_encrypted": likely_encrypted,
        "layout": layout,
        "flags": flags,
        "regions": regions,
        "axes_classic": axes_classic,
        "led_header_hex": led_header_hex,
        "led_events": led_events,
        "hw_axes": hw_axes,
        "hw_buttons": hw_buttons,
        "hw_curves": hw_curves,
        "buttons_ng": buttons_ng,
        "booleans_ng": booleans_ng,
        "encoders_pov_ng": encoders_pov_ng,
        "hat_axis2btn_ng": hat_axis2btn_ng,
        "logical_buttons_ng": logical_buttons_ng,
        "profile_stats": profile_stats,
        "shift_header_ng": shift_header_ng,
        "preview_hex": work[:64].hex(" "),
    }


def diff_nvram(blob_a: bytes, blob_b: bytes, *, ng: bool = True,
               rc4_key: bytes | None = None) -> dict:
    """Compare two NVRAM / .cfg dumps across structural tables and raw bytes."""
    work_a = rc4_crypt(bytes(blob_a), rc4_key) if rc4_key else bytes(blob_a)
    work_b = rc4_crypt(bytes(blob_b), rc4_key) if rc4_key else bytes(blob_b)
    info_a = inspect_nvram(work_a, ng=ng, rc4_key=None)
    info_b = inspect_nvram(work_b, ng=ng, rc4_key=None)

    shared = min(len(work_a), len(work_b))
    byte_diffs: list[dict] = []
    diff_count = abs(len(work_a) - len(work_b))
    for i in range(shared):
        if work_a[i] != work_b[i]:
            diff_count += 1
            if len(byte_diffs) < 64:
                byte_diffs.append({
                    "offset": f"0x{i:04x}",
                    "a": f"0x{work_a[i]:02x}",
                    "b": f"0x{work_b[i]:02x}",
                })

    map_a = {b["phys_btn"]: b for b in info_a.get("buttons_ng", [])}
    map_b = {b["phys_btn"]: b for b in info_b.get("buttons_ng", [])}
    button_diffs: list[dict] = []
    for btn in sorted(set(map_a) | set(map_b)):
        ba, bb = map_a.get(btn), map_b.get(btn)
        if ba != bb:
            status = "added" if ba is None else ("removed" if bb is None else "changed")
            button_diffs.append({"phys_btn": btn, "status": status, "a": ba, "b": bb})

    bool_a = {x["index"]: x for x in info_a.get("booleans_ng", [])}
    bool_b = {x["index"]: x for x in info_b.get("booleans_ng", [])}
    boolean_diffs: list[dict] = []
    for idx in sorted(set(bool_a) | set(bool_b)):
        xa, xb = bool_a.get(idx), bool_b.get(idx)
        if xa != xb:
            status = "added" if xa is None else ("removed" if xb is None else "changed")
            boolean_diffs.append({"index": idx, "status": status, "a": xa, "b": xb})

    region_diffs: list[dict] = []
    reg_b_map = {r["name"]: r for r in info_b.get("regions", [])}
    for ra in info_a.get("regions", []):
        rb = reg_b_map.get(ra["name"])
        if rb and ra["size"] == rb["size"]:
            sa = work_a[ra["offset"]:ra["offset"] + ra["size"]]
            sb = work_b[rb["offset"]:rb["offset"] + rb["size"]]
            changed = sum(1 for x, y in zip(sa, sb) if x != y)
            region_diffs.append({
                "name": ra["name"],
                "rel_offset": ra["rel_offset"],
                "size": ra["size"],
                "changed_bytes": changed,
            })

    ax_a = {x["index"]: x for x in info_a.get("axes_classic", [])}
    ax_b = {x["index"]: x for x in info_b.get("axes_classic", [])}
    axis_diffs: list[dict] = []
    for idx in sorted(set(ax_a) | set(ax_b)):
        aa, ab = ax_a.get(idx), ax_b.get(idx)
        if aa != ab:
            status = "added" if aa is None else ("removed" if ab is None else "changed")
            axis_diffs.append({"index": idx, "status": status, "a": aa, "b": ab})

    # Hardware-verified 0xFFFF NVRAM tables (+0x040 axes, +0x0C0 curves, +0x140 buttons, +0x3B8 LEDs)
    hwa_a = {x["axis_num"]: x for x in info_a.get("hw_axes", [])}
    hwa_b = {x["axis_num"]: x for x in info_b.get("hw_axes", [])}
    hw_axes_diffs: list[dict] = []
    for idx in sorted(set(hwa_a) | set(hwa_b)):
        aa, ab = hwa_a.get(idx), hwa_b.get(idx)
        if aa != ab:
            status = "added" if aa is None else ("removed" if ab is None else "changed")
            hw_axes_diffs.append({"axis_num": idx, "status": status, "a": aa, "b": ab})

    hwb_a = {x["slot"]: x for x in info_a.get("hw_buttons", [])}
    hwb_b = {x["slot"]: x for x in info_b.get("hw_buttons", [])}
    hw_buttons_diffs: list[dict] = []
    for sl in sorted(set(hwb_a) | set(hwb_b)):
        ba, bb = hwb_a.get(sl), hwb_b.get(sl)
        if ba != bb:
            status = "added" if ba is None else ("removed" if bb is None else "changed")
            hw_buttons_diffs.append({"slot": sl, "status": status, "a": ba, "b": bb})

    led_a = {x["index"]: x for x in info_a.get("led_events", [])}
    led_b = {x["index"]: x for x in info_b.get("led_events", [])}
    led_events_diffs: list[dict] = []
    for idx in sorted(set(led_a) | set(led_b)):
        la, lb = led_a.get(idx), led_b.get(idx)
        if la != lb:
            status = "added" if la is None else ("removed" if lb is None else "changed")
            led_events_diffs.append({"index": idx, "status": status, "a": la, "b": lb})

    curve_changed_bytes = 0
    if len(work_a) >= 0x140 and len(work_b) >= 0x140:
        curve_changed_bytes = sum(
            1 for x, y in zip(work_a[0x0C0:0x140], work_b[0x0C0:0x140]) if x != y
        )

    def _fw_tag(blob: bytes) -> str:
        if len(blob) >= 10 and blob[0:2] == b"\xff\xff":
            ver = int.from_bytes(blob[8:10], "little")
            return f"v{(ver >> 12) & 0xF}.{(ver >> 8) & 0xF}{(ver >> 4) & 0xF}.{ver & 0xF:X} (0x{ver:04x})"
        return ""

    return {
        "experimental": True,
        "ng": bool(ng),
        "rc4_applied": bool(rc4_key),
        "identical": diff_count == 0,
        "size_a": len(work_a),
        "size_b": len(work_b),
        "diff_count": diff_count,
        "fw_version_a": _fw_tag(work_a),
        "fw_version_b": _fw_tag(work_b),
        "byte_diffs": byte_diffs,
        "button_diffs": button_diffs,
        "boolean_diffs": boolean_diffs,
        "region_diffs": region_diffs,
        "axis_diffs": axis_diffs,
        "hw_axes_diffs": hw_axes_diffs,
        "hw_buttons_diffs": hw_buttons_diffs,
        "led_events_diffs": led_events_diffs,
        "curve_changed_bytes": curve_changed_bytes,
        "summary_a": {k: info_a[k] for k in ("layout", "size", "crc32", "shift_header_ng")},
        "summary_b": {k: info_b[k] for k in ("layout", "size", "crc32", "shift_header_ng")},
    }
