"""Scripted device model for testing the port without hardware (spec §2-§5).

The model reproduces only what the spec proves:

  * requests carry an 0xA5 header, replies carry an 0x5A header;
  * the *device* decides how many payload bytes each reply carries
    (its HDR+2 field is what the app subtracts, §3 step 5);
  * engine B (write, HDR+1 = cmd|0xC0) is never read back — instead the app
    issues a read whose reply drives the cursor (§3 step 7);
  * the header CRC covers the payload (§5).

Offset handling follows §8: byte 0 is the report ID, the header sits at
`header_offsets` (default (1, 0) — report-ID form first, inline form as the
fallback the app's own marker scan tolerates).
"""
from __future__ import annotations

from .frame import (HDR_SIZE, MARKER_REPLY, MARKER_REQUEST, PARTIAL_PARAM_CLASSIC,
                    PARTIAL_PARAM_NG, pack_hdr, parse_hdr)
from .crc import crc16


def ramp(length: int, step: int = 7, offset: int = 3) -> bytes:
    """Deterministic filler used by the tests."""
    return bytes((i * step + offset) & 0xFF for i in range(length))


class MockLink:
    """Stand-in for HidLink exposing the same four methods."""

    def __init__(self, header_offsets=(1, 0), fail_first_send=False,
                 fail_sends=0, reply_chunk=32, reply_size=0x800,
                 reply_header_offset=None, reply_cmd=None, auto_advance=True,
                 partial_ack=True):
        self.header_offsets = tuple(header_offsets)
        self.pending: list[bytes] = []
        self.requests: list[tuple[int, int, int, int]] = []   # cmd,size,addr,off
        self.reports: list[bytes] = []                        # everything sent
        self.mem = bytearray(ramp(4096))
        self.reply_chunk = reply_chunk
        self.reply_size = reply_size
        # Engine A builds a reply header at a *literal* buffer + 1 regardless of
        # where the request header was (0x4e4f39 / 0x4e4f4b, spec §3/§8); None
        # keeps the old mirror-the-request behaviour.
        self.reply_header_offset = reply_header_offset
        # None = echo the request's command byte; any value models a device that
        # decorates the reply differently, which the app ignores (§6 item 2).
        self.reply_cmd = reply_cmd
        # §3 step 3 / §6 item 4: the engines repeat the caller's address in every
        # request of a transfer, so a faithful device keeps its own read/write
        # pointers and advances them. auto_advance = False is the simpler
        # "address means exactly what the header says, every report" model.
        self.auto_advance = auto_advance
        # §10.2: a device that never answers the section-list command is the
        # `cmd Partial Write Fault` branch (log 0xdac648 @ 0x410c72) — the
        # reference app logs it and carries on; port.send_partial_mask() raises by
        # default and returns PARTIAL_FAULT with abort_on_fault=False.
        self.partial_ack = partial_ack
        self.partial_masks: list[int] = []    # every section mask received
        self.partial_ng: list[bool] = []      # which builder each one came from
        self._rcursor: tuple[int, int] | None = None      # (addr seen, pointer)
        self._wcursor: tuple[int, int] | None = None
        self.fail_first_send = fail_first_send
        self.fail_sends = fail_sends
        self.sends = 0

    # -- host -> device ----------------------------------------------------
    def send_feature(self, buf: bytes) -> int:
        self.sends += 1
        if self.fail_first_send:
            self.fail_first_send = False
            return 0
        if self.fail_sends > 0:
            self.fail_sends -= 1
            return 0
        self.reports.append(bytes(buf))
        pmask = self._partial_mask_of(buf)          # section-list command (§10.2)
        if pmask is not None:
            ng, mask = pmask
            self.partial_masks.append(mask)
            self.partial_ng.append(ng)
            if self.partial_ack:
                self.pending.append(self._partial_reply(ng))
            return 1
        off = self._header_at(buf)
        if off is not None:
            self._handle(parse_hdr(buf[off:off + HDR_SIZE]), buf, off)
        elif len(buf) >= 2 and buf[1] == MARKER_REQUEST:      # short frame (§4)
            self.pending.append(self._short_reply(buf))
        return 1

    def _header_at(self, buf: bytes):
        for off in self.header_offsets:
            if len(buf) > off and buf[off] in (MARKER_REQUEST, MARKER_REPLY):
                return off
        return None

    @staticmethod
    def _partial_mask_of(buf: bytes) -> tuple[bool, int] | None:
        """Recognise a section-list command; return (is_next_gen, mask).

        classic:  [1]=0xA5, [2]=0x5A, [3]=0x14, [4]=mask8     (0x4123e8-0x412407)
        next-gen: [1]=0xA5, [2]=0x55, [3..4]=mask16 LE        (0x41252b-0x41254c)

        It has to be recognised before the header scan: 0xA5 at +1 would
        otherwise be parsed as an 8-byte transfer header. Byte 0 is the
        short-frame command byte, which the app resolves per device class (§4
        step 1), so the mock keys on the parameter bytes instead.
        """
        if len(buf) < 5 or buf[1] != MARKER_REQUEST:
            return None
        if buf[2] == MARKER_REPLY and buf[3] == PARTIAL_PARAM_CLASSIC:
            return False, buf[4]
        if buf[2] == PARTIAL_PARAM_NG:
            return True, buf[3] | (buf[4] << 8)
        return None

    def _partial_reply(self, ng: bool = False) -> bytes:
        """The section-list ACK.

        The device echoes the request's parameter byte as the first ACK marker:
        0x55 then 0xA5 for the next-gen form (0x410bbb-0x410bd2), 0x5A then 0xA5
        for the classic one (0x410c3b-0x410c52). Nothing else in the report is
        inspected by the app.
        """
        reply = bytearray(self.reply_size)
        reply[1] = PARTIAL_PARAM_NG if ng else MARKER_REPLY
        reply[2] = MARKER_REQUEST
        return bytes(reply)

    def _pointer(self, which: str, addr: int) -> int:
        """Device-side pointer for this request."""
        slot = self._rcursor if which == "r" else self._wcursor
        if not self.auto_advance or slot is None or slot[0] != addr:
            return addr
        return slot[1]

    def _handle(self, h, buf: bytes, off: int) -> None:
        self.requests.append((h.cmd, h.size, h.addr, off))
        if (h.cmd_raw & 0xC0) == 0xC0:        # engine B = write chunk (§3 step 6)
            src = off + HDR_SIZE
            n = min(h.size, len(buf) - src)   # the header may claim more than sent
            if self.auto_advance:
                # The device only takes what it can ACK: it accepts at most
                # reply_chunk payload bytes per report and the host then re-sends
                # an overlapping window (§3 step 7, `add %ax,%di` @ 0x4e57d3).
                n = min(n, self.reply_chunk)
            at = self._pointer("w", h.addr)
            self.mem[at:at + n] = buf[src:src + n]
            self._wcursor = (h.addr, at + n)
            return                            # the app never reads a write back
        n = min(h.size, self.reply_chunk)
        at = self._pointer("r", h.addr)
        payload = bytes(self.mem[at:at + n])
        self._rcursor = (h.addr, at + n)
        reply = bytearray(self.reply_size)
        ro = off if self.reply_header_offset is None else self.reply_header_offset
        cmd = h.cmd if self.reply_cmd is None else self.reply_cmd
        reply[ro:ro + HDR_SIZE] = pack_hdr(
            cmd, len(payload), h.addr, crc16(payload), marker=MARKER_REPLY)
        reply[ro + HDR_SIZE:ro + HDR_SIZE + len(payload)] = payload
        self.pending.append(bytes(reply))

    @staticmethod
    def _short_reply(buf: bytes) -> bytes:
        reply = bytearray(0x800)
        reply[0] = buf[0]                     # echo the report-ID byte (§4)
        reply[1] = MARKER_REPLY               # reply marker at +1 (§4 validation)
        reply[2] = 0x11
        reply[3] = 0x22
        return bytes(reply)

    # -- device -> host ----------------------------------------------------
    def get_feature(self, length: int | None = None, timeout_ms=None):
        if not self.pending:
            return None
        return self.pending.pop(0)[:length or self.reply_size]

    def poll_feature(self, length, polls, poll_ms):
        return self.get_feature(length)

    def wait_feature(self, length, timeout_ms, poll_ms):
        return self.get_feature(length)

    def drain(self):
        self.pending.clear()
