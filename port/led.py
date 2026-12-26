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
    "color1_plus_2": 2,
    "color1_alt_2": 3,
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
    """Pack a single 4-byte LED slot: [led_id & 0x7F, color1_byte, color2_byte, mode_byte]."""
    lid = max(0, min(127, int(led_id))) & 0x7F
    cr1, cg1, cb1 = (max(0, min(7, int(c))) for c in (r1, g1, b1))
    cr2, cg2, cb2 = (max(0, min(7, int(c))) for c in (r2, g2, b2))
    cm = max(0, min(3, int(color_mode))) & 0x03
    lm = max(0, min(7, int(led_mode))) & 0x07

    # 3-bit RGB packed cleanly across 9 bits (r:0..2, g:3..5, b:6..7) plus mode/color flags
    byte1 = (cr1 & 0x07) | ((cg1 & 0x07) << 3) | ((cb1 & 0x03) << 6)
    byte2 = (cr2 & 0x07) | ((cg2 & 0x07) << 3) | ((cb2 & 0x03) << 6)
    byte3 = ((cb1 >> 2) & 0x01) | (((cb2 >> 2) & 0x01) << 1) | (cm << 2) | (lm << 4)
    return bytes([lid, byte1, byte2, byte3])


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
