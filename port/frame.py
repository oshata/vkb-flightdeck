"""8-byte HDR pack/parse (spec §2). Staged at 0xfbbeac by sub_4e5260/sub_4e5514.

  off 0  marker      0xA5 request / 0x5A reply
  off 1  cmd|0x80 (engine A) or cmd|0xC0 (engine B)
  off 2  size  (LE word)   off 4 addr (LE word)   off 6 crc16 (LE word)
"""
from dataclasses import dataclass

MARKER_REQUEST = 0xA5          # movb $0xa5,0xfbbeac @ 0x4e53fb / 0x4e56c5
MARKER_REPLY = 0x5A            # read-engine reply check (log 0xdfc70e)
HDR_SIZE = 8
ENGINE_A_FLAGS = 0x80          # or $0x80,%dl @ 0x4e5402
ENGINE_B_FLAGS = 0xC0          # or $0xc0,%dl @ 0x4e56c2
CMD_MASK = 0x3F                # B: which bits of HDR+1 are the command (§6 #2)
ERR = 0xFFFF                   # failure sentinel of the read engine (§3 step 1)

# Partial (block-list) path, spec §10.2. It runs from the *ReadParam* button
# handler (`btnReadParamClick`, 0x410814-0x410e00), before the transfer engines.
# Both forms are §4 short commands, so the command byte at 0xfbaa80[0] is looked
# up at run time (grade C); what the image pins is the parameter pair each form
# carries:
#   classic   `0x412354`, called with EDX = (mask << 8) | 0x14 @ 0x410bfe
#   next-gen  `0x412494`, called with EDX = mask16, CL = 0x55  @ 0x410b78-0x410b7c
# The form is chosen by the device-class flag byte at 0xf081a3
# (`cmpb $0x0,0xf081a3` / `je 0x410be8` @ 0x410b5e-0x410b68), the same flag that
# selects which mask global is loaded (0xf086e3 byte vs 0xf086e4 word @
# 0x410a76-0x410a85).
# Neither parameter byte can be mistaken for a transfer-header command byte:
# engine A ORs 0x80 and engine B ORs 0xC0 into that slot, both leaving bit 7
# clear here.
PARTIAL_PARAM_CLASSIC = 0x14   # low byte of the word param, classic form
PARTIAL_PARAM_NG = 0x55        # byte param (CL), next-gen form
PARTIAL_MARKER_PAIR = (0xA5, 0x5A)   # classic form's [1]/[2] (0x4123e8, 0x4123f0)

# The ACK each form expects is *not* the same pair. Both compare offset +1
# against the form's own parameter byte and +2 against 0xA5, so:
#   classic   +1 == 0x5A ('Z') and +2 == 0xA5   @ 0x410c3b-0x410c52
#   next-gen  +1 == 0x55 ('U') and +2 == 0xA5   @ 0x410bbb-0x410bd2
# (`mov 0xfbaa81,%cl; cmp $0x55,%ecx` then `mov 0xfbaa82,%al; cmp $0xa5,%eax`).
PARTIAL_ACK_PAIR_CLASSIC = (0x5A, 0xA5)
PARTIAL_ACK_PAIR_NG = (0x55, 0xA5)
PARTIAL_ACK_PAIR = PARTIAL_ACK_PAIR_CLASSIC   # back-compat alias

# The gate opens when the enable global is set *or* a force key is held:
# `push $0xa4 / call 0xda9af6` (VK_RMENU) @ 0x410a32 and
# `push $0xa5 / call 0xda9af6` (VK_RCONTROL) @ 0x410a41, the results OR'd into a
# byte (@ 0x410a50-0x410a54) that is only consulted when 0xf08989 is clear
# (cmpb $0x0,0xf08989 @ 0x410a59, test %al,%al @ 0x410a62). See §10.2.
PARTIAL_FORCE_VK_ALT = 0xA4        # VK_RMENU    (pushed @ 0x410a32)
PARTIAL_FORCE_VK_CONTROL = 0xA5    # VK_RCONTROL (pushed @ 0x410a41)
PARTIAL_FORCE_VKS = (PARTIAL_FORCE_VK_ALT, PARTIAL_FORCE_VK_CONTROL)
PARTIAL_SHIFT_VKS = PARTIAL_FORCE_VKS    # deprecated misnomer, kept for old callers


class FrameError(ValueError):
    pass


@dataclass
class Header:
    marker: int
    cmd_raw: int
    size: int
    addr: int
    crc16: int

    @property
    def cmd(self) -> int:
        return self.cmd_raw & CMD_MASK

    @property
    def is_reply(self) -> bool:
        return self.marker == MARKER_REPLY


def pack_hdr(cmd: int, size: int, addr: int, crc16: int = 0, *,
             marker: int = MARKER_REQUEST, flags: int = ENGINE_B_FLAGS) -> bytes:
    if not 0 <= size <= 0xFFFF or not 0 <= addr <= 0xFFFF:
        raise FrameError(f"size/addr out of 16-bit range: {size:#x}/{addr:#x}")
    return bytes((
        marker & 0xFF,
        (cmd | flags) & 0xFF,
        size & 0xFF, (size >> 8) & 0xFF,
        addr & 0xFF, (addr >> 8) & 0xFF,
        crc16 & 0xFF, (crc16 >> 8) & 0xFF,
    ))


def parse_hdr(raw: bytes) -> Header:
    if len(raw) < HDR_SIZE:
        raise FrameError(f"short header: {len(raw)} bytes")
    return Header(raw[0], raw[1],
                  raw[2] | (raw[3] << 8),
                  raw[4] | (raw[5] << 8),
                  raw[6] | (raw[7] << 8))
