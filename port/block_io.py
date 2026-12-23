"""Block transfer engines (spec §3).

block_read  <- sub_4e4e30   chunking + continuation + payload CRC check
block_write <- sub_4e5514  'LongTransferWrite': per-chunk ACK read

Both speak feature reports only (§9): HidD_SetFeature / HidD_GetFeature.
"""
from __future__ import annotations

import time

from .config import Config
from .crc import crc16_fast
from .frame import (ENGINE_A_FLAGS, ENGINE_B_FLAGS, ERR, HDR_SIZE, Header,
                    MARKER_REQUEST, MARKER_REPLY,
                    PARTIAL_ACK_PAIR_CLASSIC, PARTIAL_ACK_PAIR_NG,
                    PARTIAL_PARAM_CLASSIC, PARTIAL_PARAM_NG, pack_hdr, parse_hdr)

ERR_WRITE_FAILED = 36   # error code -0x60(%ebp) @ 0x4e573c
ERR_LOOP_LIMIT = 48     # error code on the loop-limit path @ 0x4e57e2


class TransferError(RuntimeError):
    def __init__(self, code: int, msg: str = ""):
        super().__init__(f"transfer error {code} (0x{code:04x}) {msg}")
        self.code = code


class BlockResult:
    def __init__(self, data: bytes, header: Header, crc_ok: bool | None):
        self.data = data
        self.header = header
        self.crc_ok = crc_ok      # None == device sent CRC 0, which is legal (§5)

    def __len__(self) -> int:
        return len(self.data)


def negotiate_read_block(cfg: Config, fw: bool = False) -> int:
    """§3 step 4 ceiling ladder plus the 969 / 1050 clamps of §3 step 10."""
    cand = [(cfg.fw_report_size if fw else cfg.report_size) - 1,
            cfg.fw_report_size - 1, 0x41a]
    chunk = min(cand)
    chunk = min(chunk, cfg.max_read_chunk, cfg.max_call_bytes)
    return max(chunk, 1)


def _emit(link, cfg: Config, hdr: bytes, payload: bytes = b"",
          header_offset: int | None = None,
          buffer_bytes: int | None = None) -> int:
    off = cfg.header_offset if header_offset is None else header_offset
    size = cfg.report_size if buffer_bytes is None else buffer_bytes
    buf = bytearray(size)                          # zero padding to ReportSize (§2)
    if off:
        buf[0] = cfg.report_id & 0xFF              # §8: byte 0 is the report ID
    buf[off:off + HDR_SIZE] = hdr
    buf[off + HDR_SIZE:off + HDR_SIZE + len(payload)] = payload
    return link.send_feature(bytes(buf))


def block_read(link, cfg: Config, cmd: int, addr: int, size: int, *,
               flags: int = ENGINE_A_FLAGS, fw: bool = False,
               payload_out: bytearray | None = None) -> BlockResult:
    """Port of sub_4e4e30.

    The device dictates how many bytes each reply carries (its HDR+2 field is
    subtracted from the remaining counter, §3 step 5), so the loop keeps asking
    until that counter hits zero instead of reading a fixed number of reports.
    """
    if size > cfg.max_call_bytes:
        raise TransferError(ERR, f"size {size} exceeds the {cfg.max_call_bytes} clamp")
    block = negotiate_read_block(cfg, fw)
    roff = cfg.reply_header_offset      # §8: replies come back at a fixed +1
    remaining, got = size, bytearray()
    cur_addr, first, last_hdr, crc_ok = addr, True, None, None
    while remaining > 0:
        chunk = min(remaining, block)
        # §3 step 3: HDR+4 has one writer per engine, fed by a once-written
        # local, so the reference client repeats the caller's address in every
        # request and lets the device advance internally.
        # advance_addr_per_chunk=True restores the superseded reading (a
        # per-chunk running address).
        hdr_addr = cur_addr if cfg.advance_addr_per_chunk else addr
        hdr = pack_hdr(cmd, chunk, hdr_addr, 0, flags=flags)
        if not _emit(link, cfg, hdr):
            raise TransferError(ERR, "send failed")
        reply = (link.poll_feature(cfg.report_size, cfg.first_reply_polls,
                                   cfg.poll_ms)
                 if first else
                 link.wait_feature(cfg.report_size, cfg.reply_timeout_ms,
                                   cfg.poll_ms))
        if reply is None:
            raise TransferError(ERR, "no reply inside the poll budget")
        h = parse_hdr(reply[roff:roff + HDR_SIZE])
        last_hdr = h
        if not h.is_reply:
            # app log: "Read fault - prefix 0x5A error" (0xdfc70e)
            raise TransferError(ERR, f"reply marker {h.marker:#04x} != 0x5a")
        n = h.size
        if n == 0:
            break
        payload = reply[roff + HDR_SIZE:roff + HDR_SIZE + n]
        if not payload:
            break
        take = payload[:min(n, remaining)]
        got += take
        if payload_out is not None:
            payload_out += take
        if cfg.verify_reply_crc and h.crc16:
            # app log: "CRC ERROR!!  read - %04X   calk - %04X" (0xdfc738)
            scope = (take if cfg.reply_crc_scope == "payload" else bytes(got))
            crc_ok = crc16_fast(bytes(scope)) == h.crc16
        remaining -= n
        cur_addr += n
        first = False
    return BlockResult(bytes(got), last_hdr or Header(0, 0, 0, 0, 0), crc_ok)


def njoy32_read_block(link, cfg: Config, cmd: int, addr: int, size: int) -> BlockResult:
    """Strictly read-only port of the NJoy32 Type=6 read path (sub_4e5514 + sub_4e4e30).

    1. Sends ONE 8-byte header with flags=ENGINE_B_FLAGS (cmd | 0xC0), size, addr, crc=0.
    2. Sleeps read_delay1_ms (if > 0).
    3. Outer sub-block loop (sub_4e5514.c:84-101) until `size` bytes are collected:
       - Polls the sub-block reply header (`0x5A` at offset `reply_header_offset`).
       - Reads up to (report_size - HDR_SIZE - roff) bytes from the first packet.
       - Reads raw continuation packets (NO 8-byte header, up to report_size - roff
         bytes per packet) until the sub-block target is collected.
       - Checks CRC-16/MODBUS over each sub-block payload when h.crc16 != 0.
    """
    hdr = pack_hdr(cmd, size, addr, 0, flags=ENGINE_B_FLAGS)
    if not _emit(link, cfg, hdr):
        raise TransferError(ERR, "send failed")
    if cfg.read_delay1_ms > 0:
        time.sleep(cfg.read_delay1_ms / 1000.0)

    roff = cfg.reply_header_offset
    first_cap = max(cfg.report_size - HDR_SIZE - roff, 0)
    cont_cap = max(cfg.report_size - roff, 0)

    total = bytearray()
    last_hdr: Header | None = None
    sub_crcs: list[bool] = []
    while len(total) < size:
        reply = link.poll_feature(cfg.report_size, cfg.first_reply_polls, cfg.poll_ms)
        if reply is None:
            raise TransferError(ERR, "no reply inside the poll budget")
        h = parse_hdr(reply[roff:roff + HDR_SIZE])
        last_hdr = h
        if not h.is_reply:
            raise TransferError(ERR, f"reply marker {h.marker:#04x} != 0x5a")

        remaining_total = size - len(total)
        sub_target = min(h.size, remaining_total) if h.size else remaining_total
        if sub_target <= 0:
            break
        sub = bytearray(reply[roff + HDR_SIZE:roff + HDR_SIZE + min(first_cap, sub_target)])
        while len(sub) < sub_target:
            cont = link.wait_feature(cfg.report_size, cfg.reply_timeout_ms, cfg.poll_ms)
            if cont is None:
                raise TransferError(ERR, "continuation timeout")
            rem = sub_target - len(sub)
            chunk = cont[roff:roff + min(cont_cap, rem)]
            if not chunk:
                break
            sub += chunk

        sub_bytes = bytes(sub[:sub_target])
        if cfg.verify_reply_crc and h.crc16:
            sub_crcs.append(crc16_fast(sub_bytes) == h.crc16)
        total += sub_bytes

    data = bytes(total[:size])
    crc_ok = all(sub_crcs) if sub_crcs else None
    return BlockResult(data, last_hdr or Header(0, 0, 0, 0, 0), crc_ok)


def _ack_read(link, cfg: Config, cmd: int, addr: int, size: int) -> int:
    """One request/reply round trip in engine-A form; returns the reply's size
    field (§3 step 6-7). Deliberately a *single* round trip: the write loop
    advances by what the device says it consumed, so a short ACK does not turn
    into a nested read loop that re-requests the rest.
    """
    hdr = pack_hdr(cmd, size, addr, 0, flags=ENGINE_A_FLAGS)
    if not _emit(link, cfg, hdr):
        raise TransferError(ERR_WRITE_FAILED, "ack read send failed")
    reply = link.poll_feature(cfg.report_size, cfg.first_reply_polls, cfg.poll_ms)
    if reply is None:
        raise TransferError(ERR_WRITE_FAILED, "no ack inside the poll budget")
    roff = cfg.reply_header_offset      # §3/§8: replies are read at a fixed +1
    h = parse_hdr(reply[roff:roff + HDR_SIZE])
    if not h.is_reply:
        raise TransferError(ERR_WRITE_FAILED,
                            f"ack marker {h.marker:#04x} != 0x5a")
    return h.size


def block_write(link, cfg: Config, cmd: int, data: bytes, addr: int = 0, *,
                flags: int = ENGINE_B_FLAGS, ack: bool = True,
                max_rounds: int = 4096) -> int:
    """Port of sub_4e5514.

    Header size field = *remaining* bytes (§3 step 2), CRC field = 0 (engine B,
    §3 step 3), header at buffer + 1 (`mov $0x1,%al` @ 0x4e56b0 + `add
    $0xfbaa80,%eax` @ 0x4e56eb — see §8); byte 0 is the report ID. Each chunk is
    ACKed by a read-back carrying the same command byte in engine-A form (§3
    step 6) and the *reply's* size field advances the pointer (§3 step 7).
    """
    off = cfg.long_write_header_offset
    total, sent, rounds = len(data), 0, 0
    chunk_max = cfg.report_size - off - HDR_SIZE   # bx = ReportSize - 8 - esi
    if chunk_max <= 0:
        raise TransferError(ERR_WRITE_FAILED,
                            "long_write_header_offset leaves no payload room")
    while sent < total:
        rounds += 1
        if rounds > max_rounds:
            raise TransferError(ERR_LOOP_LIMIT, "loop limit reached")
        remaining = total - sent
        chunk = min(remaining, chunk_max)
        # §3 step 3 / §6 item 4: HDR+4 is written once per transfer in engine B
        # (0x4e5695 → 0x4e56e4); only the size field counts down.
        cur = addr + sent if cfg.advance_addr_per_chunk else addr
        buf = bytearray(cfg.buffer_bytes)                 # FillChar(..., 0x41a)
        buf[0] = cfg.report_id & 0xFF                     # arg1 @ 0x4e56b2
        buf[off:off + HDR_SIZE] = pack_hdr(cmd, remaining, cur, 0,
                                           flags=flags)
        buf[off + HDR_SIZE:off + HDR_SIZE + chunk] = data[sent:sent + chunk]
        ok = False
        for _ in range(cfg.write_retries + 1):            # retry at -0x54(%ebp)
            if link.send_feature(bytes(buf[:cfg.report_size])):
                ok = True
                break
            time.sleep(0.004)                             # Sleep(4) @ 0x4e5775
        if not ok:
            raise TransferError(ERR_WRITE_FAILED, "feature report failed")
        if ack:
            step = _ack_read(link, cfg, cmd, cur, remaining) or chunk
        else:
            step = chunk
        sent += min(step, remaining)
        if cfg.inter_chunk_delay_ms:                      # Sleep([0xf086cd])
            time.sleep(cfg.inter_chunk_delay_ms / 1000.0)
    return sent


# ---------------------------------------------------------------------------
# Partial (block-list) path — spec §10.2
#
# Attribution, corrected: this is NOT in the WriteParam handler. It runs from
# `btnReadParamClick` (0x410814-0x410e00) as a pre-pass before the chunked
# engines, and it is a one-shot command report naming the profile *sections* a
# following transfer applies to. Two builders feed it:
#     classic   `0x412354` — a generic short-command helper with 36 callers, of
#               which exactly one (0x410bfe) is the partial write
#     next-gen  `0x412494` — built for this path, single caller (0x410b7c)
#
# Gates, in the order the CPU walks them (all inside btnReadParamClick):
#   0x410a2a  `test %bl,%bl`            the caller's proceed flag
#   0x410a32  GetAsyncKeyState(VK_RMENU = 0xa4), 0x410a41 VK_RCONTROL = 0xa5
#   0x410a59  enable global 0xf08989 — and only when that global is clear is the
#             right Alt / right Ctrl result consulted; neither set -> skip (0x410caf)
#   0x410a6a  the byte at -0x39(%ebp) must be clear (set @ 0x4108e5/913/93e)
#   0x410b0b  `testb $0x1,-0x3e(%ebp)`  the caller's enable byte, bit 0
#   0x410b1c  the effective mask must not be all-ones -> otherwise skip
# The mask is read from 0xf086e3 (classic, byte) or 0xf086e4 (next-gen, word) @
# 0x410a76-0x410a85 — which one is chosen by the device-class flag byte
# 0xf081a3 — and is re-stored from the value actually sent (0x410b71 / 0x410bf4).
#
# On an ACK fault the app logs `cmd Partial Write Fault` (0xdac648, loaded @
# 0x410c72), calls 0x933928 (0x410ca4) and zeroes %ebx (0x410ca9). %bl is never
# set anywhere else in the routine (the only writes are `xor %ebx,%ebx` @
# 0x4108a8 / 0x410a28 / 0x410cad), so the `test %bl,%bl` @ 0x410caf +
# `je 0x410d58` @ 0x410cb1 is taken from every path: the fault is *logged* and the
# routine carries on into the command chain at 0x410d58. The transfer-body block
# at 0x410cb7-0x410d56 is therefore unreachable dead code (its in-line 16-entry
# section table is §10.2 table B; the strings it loads have other live callers).
# This port still surfaces a missed ACK loudly (TransferError by default) — see
# send_partial_mask below, and abort_on_fault=False for the binary's own behaviour.
#
# The mask is a bitmask over profile *sections* — the two 8-box panels of the
# "Partial Write Settings" form (TFORM17: cb_Profile Tag 0-7 = bits 0-7,
# cb_Global Tag 0-7 = bits 8-15), not over transfer block indices; see
# PARTIAL_SECTIONS_PROFILE / PARTIAL_SECTIONS_GLOBAL.
# ---------------------------------------------------------------------------

MASK_BITS_CLASSIC = 8          # User\PartialWriteMask, default 'FF' (0xdac0eb)
MASK_BITS_NG = 16              # User\PartialWriteMaskNG, default 'FFFF' (0xdac106)

# What each mask bit means. The names are the checkbox captions of the "Partial
# Write Settings" form (dfm_text/TFORM17.dfm.txt), whose section boxes carry
# Tag = bit index (grade A: captions and Tag values are straight from the .dfm).
# The form has two group boxes of eight section boxes each — GroupBox1 (line 50,
# sCheckBox1..8) with the panel box `cb_Profile` (190), and GroupBox2 (202,
# sCheckBox9..16) with `cb_Global` (317). Assigning the GroupBox1 panel to bits 0-7
# and the GroupBox2 panel to bits 8-15 is grade B — it is the only split consistent
# with the classic mask being a byte and the next-gen one a word, and the .dfm does
# not pin it.
#
# Two caveats the tables keep visible rather than hiding:
#   * the global panel repeats four captions, so bits 8-11 and 12-15 carry the
#     same names (Tag 0/4 'Common', 1/5 'Physical AXES', 2/6 'External  Devices',
#     3/7 'LED Events'); only the Tag 4-7 boxes are Checked in the DFM;
#   * the captions are what the reference form *shows*, and they are kept here
#     verbatim (double space included) only so the table round-trips against the
#     .dfm in tests. They are evidence about the wire, not a UI spec: a front end
#     of our own may rename or regroup the sections (§6 UI policy), as long as the
#     bit indices and the 8/16 split stay put. What a bit selects in the transfer
#     is decided device-side, so the port only uses these names for
#     reporting/logging (`partial_sections`).
PARTIAL_SECTIONS_PROFILE = (
    "Virtual AXES",       # 0
    "Logical AXES",       # 1
    "Curves",             # 2
    "Buttons",            # 3
    "POVs",               # 4
    "LED Events",         # 5
    "Special (A2B)",      # 6
    "Boolean",            # 7
)
PARTIAL_SECTIONS_GLOBAL = (
    "Common",             # 8   Tag 0
    "Physical AXES",      # 9   Tag 1
    "External  Devices",  # 10  Tag 2 (two spaces, verbatim from the .dfm)
    "LED Events",         # 11  Tag 3
    "Common",             # 12  Tag 4 (checked in the .dfm)
    "Physical AXES",      # 13  Tag 5 (checked)
    "External  Devices",  # 14  Tag 6 (checked)
    "LED Events",         # 15  Tag 7 (checked)
)
# Why the upper bits exist at all: the classic builder truncates what it sends
# (`and $0xff` @ 0x410bee) while the next-gen one passes the whole word, and both
# store the value they actually sent back to the mask globals (0x410bf4 writes the
# byte 0xf086e3, 0x410b71 the word 0xf086e4). Bits 8-15 therefore only survive on
# a next-gen connection.


def effective_partial_mask(cfg: Config, *, ng: bool = False,
                           calibration: bool = False) -> int | None:
    """The section mask for this transfer, or None when it is a no-op.

    None covers both "no mask loaded" and "mask selects every section": the app
    tests `mask & 0xffff == 0xffff` at 0x410b1c and jumps past the whole partial
    path when it matches, so an all-ones mask must not emit a command either.
    The width follows the global the CPU actually reads: the device-class flag
    byte 0xf081a3 selects 0xf086e3 (byte, classic) at 0x410a85 or 0xf086e4
    (word, next-gen) at 0x410a76, which is what the `ng` argument stands for.
    """
    if calibration:
        mask, bits = cfg.partial_calibration_mask, MASK_BITS_CLASSIC
    elif ng:
        mask, bits = cfg.partial_write_mask_ng, MASK_BITS_NG
    else:
        mask, bits = cfg.partial_write_mask, MASK_BITS_CLASSIC
    if mask is None:
        return None
    mask &= (1 << bits) - 1
    if mask == (1 << bits) - 1:
        return None
    return mask


def block_indices(mask: int, count: int | None = None) -> list[int]:
    """Mask bit indices set in *mask*, lowest bit first.

    The mask *widths* are pinned by the image (byte for the classic global, word
    for the NG one, §10). What the bits *name* is the profile-section table
    below (`partial_sections`); a mask is not a set of transfer block indices,
    which is what an earlier draft of §10.1 assumed.
    """
    out = [i for i in range(mask.bit_length()) if (mask >> i) & 1]
    return out if count is None else out[:count]


def partial_sections(mask: int, limit: int | None = None) -> list[tuple[int, str]]:
    """(bit, section name) for every bit set in *mask*.

    Names come from the TFORM17 checkbox captions (Tag == bit index). Slots the
    form leaves without a checkbox come back as "<bit N>". `limit` clips to the
    mask width when the caller knows it (8 for classic, 16 for next-gen).
    """
    table = PARTIAL_SECTIONS_PROFILE + PARTIAL_SECTIONS_GLOBAL
    top = mask.bit_length() if limit is None else min(limit, len(table))
    out = []
    for bit in range(top):
        if (mask >> bit) & 1:
            name = table[bit] if bit < len(table) else ""
            out.append((bit, name or f"<bit {bit}>"))
    return out


def partial_sections_global(mask: int) -> list[tuple[int, str]]:
    """The second (non-profile) group on its own.

    *mask* is the *global* mask — an 8-bit value whose bit 0 lines up with bit 8
    of a profile mask (that pairing is why a next-gen mask is stored as a WORD).
    The returned indices are the 16-bit positions (8..15), so they can be
    compared directly against `partial_sections` output.
    """
    out = []
    for bit in range(8):
        if (mask >> bit) & 1:
            name = PARTIAL_SECTIONS_GLOBAL[bit]
            out.append((8 + bit, name or f"<bit {8 + bit}>"))
    return out


def partial_write_report(cfg: Config, mask: int, *, ng: bool = False,
                         cmd: int | None = None) -> bytes:
    """Build the partial-write command report, byte for byte as the app does.

    Both forms are §4 short commands, so `cmd` is the short-frame command byte
    that the app resolves at run time from the device-class row
    (`mov 0x3cc(%edi),%eax; call 0x945098` + `0x40eda4` + `0x4e958c` @
    0x4124c4-0x4124e7 in the NG form, same shape at 0x412381-0x4123a3); it is
    *not* statically resolvable, which is why it is a parameter. When it is not
    known the port falls back to `cfg.report_id`, the byte the transport puts in
    that slot anyway (§8).

    classic (`0x412354`, called with `EDX = (mask << 8) | 0x14` @ 0x410bfe):
        [0] command byte   `mov %cl,0xfbaa80(%ebx)` @ 0x4123e1
        [1] 0xA5           `movb $0xa5,...`         @ 0x4123e8
        [2] 0x5A           `movb $0x5a,...`         @ 0x4123f0
        [3] 0x14           `mov -0x30(%ebp),%cl`    @ 0x4123fb
        [4] mask byte      `shr $0x8` + `mov %al`   @ 0x412404/0x412407
    next-gen (`0x412494`, called with `EDX = mask16`, `ECX = 0x55` @ 0x410b7c):
        [0] command byte                            @ 0x412524
        [1] 0xA5                                    @ 0x41252b
        [2] 0x55           `mov -0x31(%ebp),%cl`    @ 0x412536
        [3] mask lo        `mov -0x30(%ebp),%al`    @ 0x412540
        [4] mask hi        `shr $0x8` + `mov %dl`   @ 0x412549/0x41254c

    Both zero-fill 0x80 bytes first (`FillChar(0xfbaa80, 0, 0x80)` @ 0x4123d3 /
    0x412516) and are only sent when the device handle is live (the
    `0xf08b84` + byte+8 gate @ 0x412449/0x41258e). When `0xf08192 == 6` and
    `0xf0897b != 0` the app also stamps 16 bytes from `0xf08b5e` at offset 0x58
    and runs `0x4e9a58(buf+5, 0x78, buf+1, 4)` @ 0x412433-0x412441 — a signed
    profile-write path the port does not model (§6 open).
    """
    buf = bytearray(max(0x80, cfg.report_size))
    buf[0] = (cfg.report_id if cmd is None else cmd) & 0xFF
    buf[1] = MARKER_REQUEST
    if ng:
        buf[2] = PARTIAL_PARAM_NG
        buf[3] = mask & 0xFF
        buf[4] = (mask >> 8) & 0xFF
    else:
        buf[2] = MARKER_REPLY
        buf[3] = PARTIAL_PARAM_CLASSIC
        buf[4] = mask & 0xFF
    return bytes(buf[:cfg.report_size])


def partial_ack_ok(reply: bytes | None, offset: int = 1, *,
                   ng: bool = False) -> bool:
    """True when a report is the partial-write ACK for the form that was sent.

    The ACK echoes the *parameter byte of the request* as its first marker, so
    the two forms have different pairs: classic compares 0x5A at +1
    (`mov 0xfbaa81,%cl; cmp $0x5a` @ 0x410c3b-0x410c44) and next-gen compares
    0x55 at +1 (0x410bbb-0x410bc4); both then require 0xA5 at +2
    (0x410c48-0x410c52 / 0x410bc8-0x410bd2). Nothing else in the report is read,
    so it is deliberately not parsed as an 8-byte header — and a classic ACK does
    not satisfy a next-gen transfer, nor the other way round.
    """
    pair = PARTIAL_ACK_PAIR_NG if ng else PARTIAL_ACK_PAIR_CLASSIC
    if reply is None or len(reply) < offset + 2:
        return False
    return (reply[offset], reply[offset + 1]) == pair


PARTIAL_DISABLED = "disabled"    # a gate closed; the app jumps to 0x410caf
PARTIAL_NO_OP = "no-op"          # mask selects everything: skip @ 0x410b1c-0x410b23
PARTIAL_OK = "ok"                # the device echoed the ACK pair
PARTIAL_FAULT = "fault"          # no ACK in the probe window -> app aborts

ERR_PARTIAL_FAULT = -1           # not a device code — the app has none here; it
                                 # logs (0xdac648) and clears its proceed flag


class PartialOutcome:
    """What the partial pre-pass decided.

    Truthy only for `ok`, so the old `if send_partial_mask(...)` reads still
    work. On `fault` the reference app aborts the whole transfer, so callers
    should treat it as fatal — `abort_on_fault=True` (the default) does that by
    raising instead of returning.
    """

    def __init__(self, status: str, mask: int | None = None, *, ng: bool = False,
                 polls: int = 0):
        self.status = status
        self.mask = mask
        self.ng = ng
        self.polls = polls

    def __bool__(self) -> bool:
        return self.status == PARTIAL_OK

    def __repr__(self) -> str:
        return (f"<PartialOutcome {self.status} mask={self.mask!r} "
                f"ng={self.ng} polls={self.polls}>")

    @property
    def ok(self) -> bool:
        return self.status == PARTIAL_OK

    @property
    def fault(self) -> bool:
        return self.status == PARTIAL_FAULT


def send_partial_mask(link, cfg: Config, *, ng: bool = False,
                      calibration: bool = False, cmd: int | None = None,
                      force: bool | None = None, busy: bool = False,
                      abort_on_fault: bool = True) -> PartialOutcome:
    """Issue the section-list command and wait for its ACK.

    `cmd` is the short-command byte for the device class (§4 step 1, grade C);
    leave it None to use the transport's report ID and see whether the device
    answers anyway. `force` models the right Alt / right Ctrl override
    (`cfg.partial_force_keys` by default), `busy` the byte at -0x39(%ebp) that must
    be clear (0x410a6a).

    The probe window is the app's own loop: up to `cfg.partial_ack_polls`
    iterations, each one sleeping *before* polling (`Sleep(10)` @ 0x410b88 /
    0x410c08) and a 1000 ms settle after a hit (`mov $0x3e8,%esi` @ 0x410bdb /
    0x410c5b).

    Fault semantics: the image only *logs* a missed ACK (`cmd Partial Write Fault`
    @ 0x410c72 + `call 0x933928` @ 0x410ca4) and carries on — `test %bl,%bl` @
    0x410caf is taken from every path because %bl is never set, so nothing hinges
    on it (see §10.2). This port still treats a silent device as a hard error,
    because in a port that is almost always a wiring bug: it raises
    `TransferError(ERR_PARTIAL_FAULT, ...)` unless you pass `abort_on_fault=False`
    to get the `PARTIAL_FAULT` outcome back instead.
    """
    gate = cfg.partial_calibration if calibration else cfg.partial_write
    override = cfg.partial_force_keys if force is None else force
    if not ((gate or override) and not busy):     # 0x410a59 + 0x410a6a
        return PartialOutcome(PARTIAL_DISABLED)
    mask = effective_partial_mask(cfg, ng=ng, calibration=calibration)
    if mask is None:
        return PartialOutcome(PARTIAL_NO_OP)
    if not link.send_feature(partial_write_report(cfg, mask, ng=ng, cmd=cmd)):
        raise TransferError(ERR_WRITE_FAILED, "partial write send failed")
    polls = 0
    for _ in range(cfg.partial_ack_polls):
        polls += 1
        if partial_ack_ok(link.poll_feature(cfg.report_size, 1, cfg.poll_ms), ng=ng):
            if cfg.partial_settle_ms:             # mov $0x3e8,%esi @ 0x410bdb
                time.sleep(cfg.partial_settle_ms / 1000.0)
            return PartialOutcome(PARTIAL_OK, mask, ng=ng, polls=polls)
    out = PartialOutcome(PARTIAL_FAULT, mask, ng=ng, polls=polls)
    if abort_on_fault:
        raise TransferError(ERR_PARTIAL_FAULT, "partial mask not acknowledged")
    return out


