"""Headerless short/register command — port of ShortCMD @ 0x412494 (spec §4).

Frame at 0xfbaa80: [cmd][0xA5][byte param][word lo][word hi], zero-padded to
ReportSize; sent with HidD_SetFeature, reply read back into the same buffer.
There is no CRC on this frame (§4).
"""
from __future__ import annotations

import time

from .config import Config
from .frame import MARKER_REQUEST

SHORT_FRAME = bytes  # documentation alias


def build_short_frame(cmd: int, byte_param: int, word_param: int,
                      report_size: int) -> bytes:
    frame = bytearray(report_size)
    frame[0] = cmd & 0xFF                 # 0x412522
    frame[1] = MARKER_REQUEST             # movb $0xa5 @ 0x41252b
    frame[2] = byte_param & 0xFF          # 0x412533
    frame[3] = word_param & 0xFF          # 0x41253d
    frame[4] = (word_param >> 8) & 0xFF   # 0x412549
    return bytes(frame)


def short_cmd(link, cfg: Config, cmd: int, byte_param: int = 0,
              word_param: int = 0, expect_reply: bool = True,
              delay_ms: int = 4) -> bytes | None:
    """Send one short command; returns the reply buffer (None if none asked
    for or none arrived). The command byte normally comes from a per-device-class
    string table (§4 step 1), so callers resolve it, not this function."""
    if cmd is None:
        return None                         # table lookup failed -> not sent
    frame = build_short_frame(cmd, byte_param, word_param, cfg.report_size)
    if not link.send_feature(frame):        # call 0x9de7e0 @ 0x4125a8
        return None
    if not expect_reply:                    # push 1 = "expect reply" @ 0x4125c1
        return None
    time.sleep(delay_ms / 1000.0)
    return link.poll_feature(cfg.report_size, cfg.first_reply_polls, cfg.poll_ms)
