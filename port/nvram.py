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

    fw_version = parse_njoy32_fw_version(work)
    unique_bytes = len(set(work))
    zero_bytes = work.count(0)
    likely_encrypted = (
        len(work) >= 512 and unique_bytes >= 245 and (zero_bytes / len(work)) < 0.05
    )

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
        "buttons_ng": buttons_ng,
        "booleans_ng": booleans_ng,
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

    return {
        "experimental": True,
        "ng": bool(ng),
        "rc4_applied": bool(rc4_key),
        "identical": diff_count == 0,
        "size_a": len(work_a),
        "size_b": len(work_b),
        "diff_count": diff_count,
        "byte_diffs": byte_diffs,
        "button_diffs": button_diffs,
        "boolean_diffs": boolean_diffs,
        "region_diffs": region_diffs,
        "axis_diffs": axis_diffs,
        "summary_a": {k: info_a[k] for k in ("layout", "size", "crc32", "shift_header_ng")},
        "summary_b": {k: info_b[k] for k in ("layout", "size", "crc32", "shift_header_ng")},
    }
