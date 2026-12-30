"""Read-only parser and version comparator for official VKB .vkb firmware bundles.

Strictly read-only: FlightDeck never enters bootloader mode or flashes firmware.
Header layout verified across 54 official VKBDevCfg-C v2.20.C .vkb bundles:
  0x00..0x0A (11 B): ASCII device/MCU family tag (e.g. 'GLADIATORG4', 'S_TECS G4  ', 'NXT MODULE ')
  0x0B       ( 1 B): 0xA9 ('©' copyright marker)
  0x0C..0x0F ( 4 B): Vendor/family suffix ('NXT\\0' or 'VKB\\0')
  0x10..0x11 ( 2 B): Little-endian BCD firmware version (e.g. 0x220C -> v2.20.C)
  0x12..0x1D (12 B): Null-terminated ASCII build date (e.g. 'Mar 26 2026')
  0x1E..0x27 (10 B): Null-terminated ASCII build time (e.g. '23:22:57')
  0x28..0x4F (40 B): Null-terminated ASCII copyright string ('(c) Alex Oz 2012 www.vkb-pro.com')
  0x50..EOF        : Encrypted firmware image payload
"""
from __future__ import annotations

import hashlib
import zlib

VKB_FW_HEADER_SIZE = 0x50


def format_vkb_bcd_version(ver_u16: int) -> str:
    """Format a 16-bit NJoy32/.vkb BCD firmware version word (0x220C -> 'v2.20.C')."""
    v = int(ver_u16) & 0xFFFF
    if v in (0, 0xFFFF):
        return ""
    return f"v{(v >> 12) & 0xF}.{(v >> 8) & 0xF}{(v >> 4) & 0xF}.{v & 0xF:X}"


def parse_vkb_firmware_bytes(blob: bytes, *, filename: str = "") -> dict:
    """Parse the 80-byte plaintext header and hashes of a .vkb firmware bundle (read-only)."""
    if not isinstance(blob, (bytes, bytearray)) or len(blob) < VKB_FW_HEADER_SIZE:
        raise ValueError(f".vkb file too small (need >= {VKB_FW_HEADER_SIZE} bytes)")
    raw = bytes(blob)
    hdr = raw[:VKB_FW_HEADER_SIZE]
    if hdr[0x0B] != 0xA9 and b"Alex Oz" not in hdr and b"vkb" not in hdr.lower():
        raise ValueError("Unrecognized .vkb firmware header (missing 0xA9/VKB marker)")

    family_tag = hdr[0x00:0x0B].decode("latin-1", errors="replace").strip("\x00 ")
    vendor_tag = hdr[0x0C:0x0F].decode("latin-1", errors="replace").strip("\x00 ")
    ver_u16 = int.from_bytes(hdr[0x10:0x12], "little")
    build_date = hdr[0x12:0x1E].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
    build_time = hdr[0x1E:0x28].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
    copyright_txt = hdr[0x28:0x50].split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()
    mcu_gen = "STM32G4" if "G4" in family_tag.upper() else "NJoy32 / STM32F"
    return {
        "filename": str(filename or ""),
        "size": len(raw),
        "family_tag": family_tag,
        "vendor_tag": vendor_tag,
        "mcu_gen": mcu_gen,
        "version_u16": ver_u16,
        "version_hex": f"0x{ver_u16:04x}",
        "version_str": format_vkb_bcd_version(ver_u16),
        "build_date": build_date,
        "build_time": build_time,
        "copyright": copyright_txt,
        "payload_size": len(raw) - VKB_FW_HEADER_SIZE,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "crc32": f"{zlib.crc32(raw) & 0xFFFFFFFF:08x}",
    }


def match_firmware_for_device(product_id: int, product_name: str, bundles: list[dict]) -> dict | None:
    """Find the best matching parsed .vkb firmware bundle for a connected VKB controller."""
    if not bundles:
        return None
    pid = int(product_id or 0)
    lname = (product_name or "").lower()
    is_stecs = pid in (0x012B, 0x012C, 0x012D, 0x012E, 0x012F) or ("stecs" in lname) or ("s-tecs" in lname)
    is_evo = pid in (0x0200, 0x0201) or ("gladiator evo" in lname)
    is_gnx = any(k in lname for k in ("gnx", "thq", "sem", "fsm"))

    scored: list[tuple[int, int, dict]] = []
    for b in bundles:
        if not isinstance(b, dict):
            continue
        fam = str(b.get("family_tag") or "").upper()
        fname = str(b.get("filename") or "").lower()
        ver = int(b.get("version_u16") or 0)
        if is_stecs:
            if "S_TECS" not in fam and "stecs" not in fname:
                continue
            want_cosmo = any(k in lname for k in ("space", "stg", "cosmo"))
            score = 2 if (want_cosmo and "cosmo" in fname) or ((not want_cosmo) and "unified" in fname) else 1
            scored.append((score, ver, b))
        elif is_evo:
            if fam != "GLADIATORG4" and "gladiator_evo" not in fname:
                continue
            want_ota = ("ota" in lname) or ("omni" in lname)
            is_ota_file = "_ota_" in fname
            score = 2 if (want_ota == is_ota_file and "gladiator_evo" in fname) else 1
            scored.append((score, ver, b))
        elif is_gnx:
            if "NXT MODULE" not in fam and "gnx_usb" not in fname:
                continue
            score = 2 if ("mod_start" not in fname) else 1
            scored.append((score, ver, b))
    if not scored:
        return None
    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return scored[0][2]


def compare_controller_firmware(live_ver_u16: int | None, bundle: dict | None) -> dict:
    """Compare a controller's live NVRAM BCD firmware version against a parsed .vkb bundle."""
    live_v = int(live_ver_u16 or 0)
    live_str = format_vkb_bcd_version(live_v) if live_v else ""
    if not live_v or not isinstance(bundle, dict) or not bundle.get("version_u16"):
        return {
            "status": "no_bundle",
            "live_version_u16": live_v,
            "live_version_str": live_str,
            "bundle_version_u16": 0,
            "bundle_version_str": "",
            "bundle_filename": "",
            "bundle_date": "",
        }
    bver = int(bundle["version_u16"])
    if live_v == bver:
        status = "up_to_date"
    elif bver > live_v:
        status = "update_available_on_disk"
    else:
        status = "newer_on_device"
    return {
        "status": status,
        "live_version_u16": live_v,
        "live_version_str": live_str,
        "bundle_version_u16": bver,
        "bundle_version_str": str(bundle.get("version_str") or format_vkb_bcd_version(bver)),
        "bundle_filename": str(bundle.get("filename") or ""),
        "bundle_date": str(bundle.get("build_date") or ""),
    }
