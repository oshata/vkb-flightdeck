"""Read-only Phase 2 NVRAM / .cfg layout inspector (Experimental, spec docs/profile_layout.md)."""
from __future__ import annotations

import hashlib

from .crc import crc32_image

NG_BLOCK_SIZE = 0xC00  # 3072 bytes per NG PAR or PROFILE block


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
        out.append({
            "index": idx,
            "offset": f"0x{off:03x}",
            "target_btn": rec[3] + 1,
            "func_code": fn_bits >> 6,
            "virtual_layer": bool(rec[5] & 2),
            "span": (rec[6] & 0x78) >> 3,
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
                    "offset": f"0x{off:03x}",
                    "sensor_type": rec[2] & 0x1F,
                    "raw_hex": rec.hex(),
                })

    return {
        "experimental": True,
        "size": len(work),
        "sha256": hashlib.sha256(work).hexdigest(),
        "crc32": f"{crc32_image(work):08x}",
        "ng": bool(ng),
        "rc4_applied": bool(rc4_key),
        "layout": layout,
        "flags": flags,
        "regions": regions,
        "axes_classic": axes_classic,
        "buttons_ng": buttons_ng,
        "booleans_ng": booleans_ng,
        "shift_header_ng": shift_header_ng,
        "preview_hex": work[:64].hex(" "),
    }
