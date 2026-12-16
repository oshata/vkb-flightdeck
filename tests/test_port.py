#!/usr/bin/env python3
"""Offline test suite for the Linux port — runs against port.mock, no hardware.

    python3 -m unittest discover -s tests -v      # or: python3 tests/test_port.py

Everything asserted here is traceable to docs/protocol_spec.md §2-§5; the mock
device only reproduces behaviour the spec proves, so a passing suite shows that
the *port* matches the spec — not that the spec matches the device.
"""
from __future__ import annotations

import pathlib
import sys
import unittest
import zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from port.block_io import (ERR_LOOP_LIMIT, ERR_PARTIAL_FAULT, ERR_WRITE_FAILED,  # noqa: E402
                           MASK_BITS_CLASSIC, MASK_BITS_NG,
                           PARTIAL_DISABLED, PARTIAL_FAULT, PARTIAL_NO_OP,
                           PARTIAL_OK, PARTIAL_SECTIONS_GLOBAL,
                           PARTIAL_SECTIONS_PROFILE, TransferError,
                           block_indices, block_read,
                           block_write, effective_partial_mask,
                           negotiate_read_block, partial_ack_ok,
                           partial_sections, partial_sections_global,
                           partial_write_report, send_partial_mask)
from port.config import Config, parse_block_mask                      # noqa: E402
from port.crc import crc16, crc16_fast, crc32_image                     # noqa: E402
from port.frame import (ENGINE_A_FLAGS, ENGINE_B_FLAGS, HDR_SIZE,           # noqa: E402
                        MARKER_REPLY, MARKER_REQUEST,
                        PARTIAL_ACK_PAIR_CLASSIC, PARTIAL_ACK_PAIR_NG,
                        PARTIAL_FORCE_VK_ALT, PARTIAL_FORCE_VK_CONTROL,
                        PARTIAL_FORCE_VKS, PARTIAL_SHIFT_VKS,
                        pack_hdr, parse_hdr)
from port.mock import MockLink, ramp                                    # noqa: E402
from port.short_cmd import build_short_frame, short_cmd                 # noqa: E402

MEM = ramp(4096)


def write_cfg(report_size=1050):
    """Engine-B settings: 0x41a write buffer, header at buffer + 1 (§8)."""
    return Config(report_size=report_size, buffer_bytes=0x41a,
                  long_write_header_offset=1)


class CrcTest(unittest.TestCase):
    def test_modbus_check_value(self):
        self.assertEqual(crc16(b"123456789"), 0x4B37)

    def test_table_matches_bit_loop(self):
        self.assertEqual(crc16_fast(MEM), crc16(MEM))

    def test_crc32_matches_zlib(self):
        self.assertEqual(crc32_image(b"123456789"), zlib.crc32(b"123456789"))


class FrameTest(unittest.TestCase):
    def test_roundtrip(self):
        h = parse_hdr(pack_hdr(0x19, 0x50, 0x1234, 0xABCD))
        self.assertEqual((h.size, h.addr, h.crc16), (0x50, 0x1234, 0xABCD))
        self.assertEqual(h.marker, MARKER_REQUEST)
        self.assertFalse(h.is_reply)

    def test_reply_marker(self):
        self.assertTrue(parse_hdr(pack_hdr(1, 0, 0, marker=MARKER_REPLY)).is_reply)

    def test_engine_flag_bits(self):
        a = parse_hdr(pack_hdr(0x19, 1, 0, 0, flags=ENGINE_A_FLAGS))
        b = parse_hdr(pack_hdr(0x19, 1, 0, 0, flags=ENGINE_B_FLAGS))
        self.assertEqual(a.cmd_raw, 0x19 | 0x80)     # or $0x80 @ 0x4e5402
        self.assertEqual(b.cmd_raw, 0x19 | 0xC0)     # or $0xc0 @ 0x4e56c2


class ReadTest(unittest.TestCase):
    def setUp(self):
        self.cfg = Config(report_size=64)

    def test_single_report_read(self):
        link = MockLink(reply_chunk=64)
        res = block_read(link, self.cfg, 0x19, 0, 40)
        self.assertEqual(res.data, MEM[:40])
        self.assertTrue(res.crc_ok)
        self.assertEqual(len(link.requests), 1)
        self.assertEqual(link.requests[0][:3], (0x19, 40, 0))

    def test_device_drives_the_chunking(self):
        link = MockLink(reply_chunk=32)
        res = block_read(link, self.cfg, 0x19, 0, 100)
        self.assertEqual(res.data, MEM[:100])
        # host asked 64 at a time, device answered 32 at a time: the round count
        # comes from the device's size field, not the host's request (§3 step 5)
        self.assertEqual([r[1] for r in link.requests], [63, 63, 36, 4])
        # §3 step 3: HDR+4 is written once per transfer, so every request of the
        # transfer repeats the caller's address and the device advances itself
        self.assertEqual([r[2] for r in link.requests], [0, 0, 0, 0])

    def test_address_field_is_constant_across_chunks(self):
        link = MockLink(reply_chunk=32)
        res = block_read(link, self.cfg, 0x19, 0x400, 100)
        self.assertEqual([r[2] for r in link.requests], [0x400] * 4)
        self.assertEqual(res.data, MEM[0x400:0x400 + 100])

    def test_running_address_mode_is_opt_in(self):
        """The superseded reading (advance HDR+4 per chunk) still works when the
        device is configured to honour the address on every report."""
        cfg = Config(report_size=64, advance_addr_per_chunk=True)
        link = MockLink(reply_chunk=32, auto_advance=False)
        res = block_read(link, cfg, 0x19, 0x400, 100)
        self.assertEqual(res.data, MEM[0x400:0x400 + 100])
        # every request carries its own address, stepping by the reply size
        self.assertEqual([r[2] for r in link.requests],
                         [0x400, 0x420, 0x440, 0x460])

    def test_wrong_reply_marker_is_a_fault(self):
        link = MockLink(header_offsets=(1,))
        link.pending.append(bytes(64))                # marker 0x00, not 0x5A
        with self.assertRaisesRegex(TransferError, "reply marker"):
            block_read(link, self.cfg, 0x19, 0, 8)

    def test_reply_crc_mismatch_is_flagged_not_fatal(self):
        link = MockLink()
        reply = bytearray(64)
        reply[1:1 + HDR_SIZE] = pack_hdr(0x19, 8, 0, 0x0000, marker=MARKER_REPLY)
        reply[9:17] = MEM[:8]                         # CRC field is wrong on purpose
        link.pending.append(bytes(reply))
        res = block_read(link, self.cfg, 0x19, 0, 8)
        self.assertEqual(res.data, MEM[:8])
        self.assertFalse(res.crc_ok)

    def test_zero_reply_size_stops_the_loop(self):
        link = MockLink()
        reply = bytearray(64)
        reply[1:1 + HDR_SIZE] = pack_hdr(0x19, 0, 0, 0, marker=MARKER_REPLY)
        link.pending.append(bytes(reply))
        self.assertEqual(block_read(link, self.cfg, 0x19, 0, 8).data, b"")

    def test_oversize_request_is_refused(self):
        with self.assertRaisesRegex(TransferError, "clamp"):
            block_read(MockLink(), Config(max_call_bytes=256), 0x19, 0, 257)

    def test_block_ceiling_ladder(self):
        # §3 step 4 ladder, then the max_read_chunk / max_call_bytes clamps
        self.assertEqual(negotiate_read_block(Config(report_size=64)), 63)
        # 0x422 report, but the fw/boot report size (969 - 1) still caps the
        # ladder below max_read_chunk, so 968 wins over both 1050 and 969
        self.assertEqual(negotiate_read_block(Config(report_size=0x422)), 968)
        self.assertEqual(negotiate_read_block(Config(report_size=0x422,
                                                      fw_report_size=2048,
                                                      max_read_chunk=1024)), 1024)

    def test_reply_header_is_read_at_a_fixed_offset(self):
        """§3/§8: engine A reads the reply header from the literal 0xfbaa81
        (0x4e4f39 marker test, 0x4e4f4b header copy) no matter which offset the
        *request* used, so header_offset and reply_header_offset are separate."""
        cfg = Config(report_size=64, header_offset=0, reply_header_offset=1)
        link = MockLink(header_offsets=(0,), reply_header_offset=1,
                        reply_chunk=64)
        res = block_read(link, cfg, 0x19, 0, 40)
        self.assertEqual(res.data, MEM[:40])
        self.assertEqual(link.requests[0][3], 0)      # request header at +0 (§8 esi = 0)
        self.assertEqual(link.reports[0][0], MARKER_REQUEST)   # marker took the ID slot

    def test_reply_is_not_parsed_at_the_request_offset(self):
        """Same setting, mirrored reply: parsing must fail, which is what the
        hard-coded 0xfbaa81 in the engine prevents."""
        cfg = Config(report_size=64, header_offset=0, reply_header_offset=1)
        link = MockLink(header_offsets=(0,), reply_header_offset=0,
                        reply_chunk=64)
        with self.assertRaisesRegex(TransferError, "reply marker"):
            block_read(link, cfg, 0x19, 0, 40)

    def test_reply_command_byte_is_ignored(self):
        """§6 item 2: nothing in the engine reads the reply's HDR+1 — only the
        0x5A marker (0x4e4f41) and the CRC — so any command decoration is fine."""
        link = MockLink(reply_cmd=0x21, reply_chunk=64)
        res = block_read(link, self.cfg, 0x19, 0, 40)
        self.assertEqual(res.data, MEM[:40])
        self.assertTrue(res.crc_ok)
        req = parse_hdr(link.reports[0][1:1 + HDR_SIZE])
        self.assertEqual(req.cmd_raw, 0x19 | 0x80)    # request side is decorated



class WriteTest(unittest.TestCase):
    """Engine B (sub_4e5514): one write report per ACK reply, CRC field 0."""

    def setUp(self):
        self.cfg = write_cfg()

    def _writes(self, link):
        return [r for r in link.reports
                if parse_hdr(r[1:1 + HDR_SIZE]).cmd_raw == 0x18 | 0xC0]

    def test_report_count_tracks_the_ack_replies(self):
        data = ramp(200, step=31, offset=5)
        link = MockLink(reply_chunk=32)
        self.assertEqual(block_write(link, self.cfg, 0x18, data, addr=0), 200)
        # the cursor only advances by the ACK reply size (32), so 200 bytes take
        # 7 write reports even though one 1041-byte chunk would fit (§3 step 7)
        self.assertEqual(len(self._writes(link)), 7)

    def test_size_field_counts_down_and_crc_field_is_zero(self):
        link = MockLink(reply_chunk=32)
        block_write(link, self.cfg, 0x18, ramp(200, 31, 5), addr=0)
        w = self._writes(link)
        self.assertEqual(parse_hdr(w[0][1:9]).size, 200)
        self.assertEqual(parse_hdr(w[1][1:9]).size, 168)
        self.assertEqual(parse_hdr(w[0][1:9]).crc16, 0)

    def test_write_reports_repeat_the_address(self):
        """§6 item 4: engine B writes HDR+4 once (0x4e5695 → 0x4e56e4), so every
        write report of the transfer carries the caller's address."""
        link = MockLink(reply_chunk=32)
        data = ramp(200, step=31, offset=5)
        self.assertEqual(block_write(link, self.cfg, 0x18, data, addr=0x100), 200)
        self.assertEqual({parse_hdr(r[1:9]).addr for r in self._writes(link)},
                         {0x100})
        self.assertEqual(bytes(link.mem[0x100:0x100 + 200]), data)

    def test_payload_lands_in_device_memory(self):
        data = ramp(2000, step=31, offset=5)
        link = MockLink(reply_chunk=32)
        self.assertEqual(block_write(link, self.cfg, 0x18, data, addr=0), 2000)
        self.assertEqual(bytes(link.mem[:2000]), data)
        self.assertEqual(len(self._writes(link)), 63)   # 32-byte ACK steps

    def test_send_failure_retries_then_raises_write_failed(self):
        link = MockLink(reply_chunk=32, fail_sends=3)
        with self.assertRaises(TransferError) as ctx:
            block_write(link, self.cfg, 0x18, b"\x01\x02\x03")
        self.assertEqual(ctx.exception.code, ERR_WRITE_FAILED)   # 36 @ 0x4e573c
        self.assertEqual(link.sends, 3)        # write_retries = 2 -> 3 attempts

    def test_retry_recovers_after_one_failure(self):
        link = MockLink(reply_chunk=32, fail_first_send=True)
        self.assertEqual(block_write(link, self.cfg, 0x19, b"\x01\x02\x03"), 3)

    def test_loop_limit(self):
        with self.assertRaises(TransferError) as ctx:
            block_write(MockLink(reply_chunk=32), self.cfg, 0x18, ramp(200),
                        max_rounds=1)
        self.assertEqual(ctx.exception.code, ERR_LOOP_LIMIT)     # 48 @ 0x4e57e2

    def test_payload_is_clipped_to_the_report_but_size_field_is_not(self):
        # bx = ReportSize - 8 - esi caps the *copied* payload, while the header's
        # size field keeps the remaining total: a 500-byte write through a 128
        # byte report carries 119 payload bytes, the header still says 500.
        cfg = write_cfg(report_size=128)
        link = MockLink(reply_chunk=999)
        seed = bytes(link.mem)                             # what the device held
        data = bytes([(i * 31 + 0x5A) & 0xFF for i in range(500)])
        self.assertNotEqual(data[:119], seed[:119])        # payload must be distinct
        self.assertEqual(block_write(link, cfg, 0x18, data, addr=0), 500)
        w = self._writes(link)
        self.assertEqual(len(w), 1)
        self.assertEqual(len(w[0]), 128)                     # report_size, not 1050
        self.assertEqual(parse_hdr(w[0][1:9]).size, 500)     # remaining, not 119
        self.assertEqual(bytes(link.mem[:119]), data[:119])
        self.assertEqual(bytes(link.mem[119:130]), seed[119:130])  # never travelled


class ShortCmdTest(unittest.TestCase):
    def test_frame_layout(self):
        self.assertEqual(build_short_frame(0x17, 3, 0x1234, 8),
                         bytes([0x17, 0xA5, 0x03, 0x34, 0x12, 0, 0, 0]))

    def test_round_trip(self):
        rep = short_cmd(MockLink(), Config(report_size=64), 0x17, 3, 0x1234)
        self.assertIsNotNone(rep)
        self.assertEqual(rep[1], MARKER_REPLY)

    def test_unresolved_command_byte_is_not_sent(self):
        link = MockLink()
        self.assertIsNone(short_cmd(link, Config(), None))
        self.assertEqual(link.sends, 0)


class PartialMaskTest(unittest.TestCase):
    """Profile-section masks (spec §10 keys, §10.2 wire form).

    Attribution matters here: the path lives in `btnReadParamClick`
    (0x410814-0x410e00), not in the WriteParam handler. It runs only when the
    profile-state nibble is 5 (0x4109c9-0x4109d3), the device mode byte is 6
    (0x4109dd), the enable byte 0xf08988 is set *or* right Alt / right Ctrl are
    held (0x4109e4, 0x410a32-0x410a65), the confirm dialog says yes (0x4109ee) and
    the skip byte at -0x39(%ebp) is clear (0x410a6a) — then the all-ones skip
    (0x410b1c) can still turn the whole thing into a no-op. The mask is read from
    0xf086e3 as a byte for classic devices or from 0xf086e4 as a word for
    next-gen ones, and it selects profile *sections* — not transfer block
    indices. A missing ACK is logged (`cmd Partial Write Fault`, 0x410c72) and the
    routine carries on: %ebx is never set anywhere in it, so the convergence test
    at 0x410caf / jump at 0x410cb1 always leaves the block that an earlier draft
    called the transfer body dead code.
    """

    @staticmethod
    def mask_cfg(**kw):
        base = dict(report_size=64, partial_write=True, partial_settle_ms=0)
        base.update(kw)
        return Config(**base)

    def test_ini_mask_literals(self):
        # the image's own fallbacks: 'FF' (0xdac0eb), 'FFFF' (0xdac106)
        self.assertEqual(parse_block_mask("FF"), 0xFF)
        self.assertEqual(parse_block_mask("FFFF"), 0xFFFF)
        self.assertEqual(parse_block_mask("0x0f"), 0x0F)
        self.assertIsNone(parse_block_mask(None))
        self.assertIsNone(parse_block_mask(""))

    def test_all_ones_mask_is_a_no_op(self):
        # andl $0xffff / cmpl $0xffff -> je past the partial path @ 0x410b15-0x410b23
        self.assertIsNone(effective_partial_mask(self.mask_cfg(partial_write_mask=0xFF)))
        self.assertIsNone(effective_partial_mask(
            self.mask_cfg(partial_write_mask_ng=0xFFFF), ng=True))
        self.assertIsNone(effective_partial_mask(
            self.mask_cfg(partial_calibration_mask=0xFF), calibration=True))
        link = MockLink()
        out = send_partial_mask(link, self.mask_cfg(partial_write_mask=0xFF))
        self.assertEqual(out.status, PARTIAL_NO_OP)
        self.assertEqual(link.sends, 0)                 # nothing goes on the wire

    def test_disabled_switch_sends_nothing(self):
        # the enable byte 0xf08988 (INI key User\PartialWrite, read @ 0x40b9bb and
        # stored into 0xf08989 @ 0x40b9d7) is the switch: cleared, the entry test
        # at 0x4109e4 jumps past the branch
        link = MockLink()
        cfg = self.mask_cfg(partial_write=False, partial_write_mask=0x05)
        out = send_partial_mask(link, cfg)
        self.assertEqual(out.status, PARTIAL_DISABLED)
        self.assertEqual(link.sends, 0)

    def test_right_alt_or_ctrl_bypasses_the_switch(self):
        # GetAsyncKeyState(VK_RMENU 0xa4) @ 0x410a32 / VK_RCONTROL 0xa5 @ 0x410a41
        # are consulted only when the enable byte is clear (cmpb $0x0,0xf08989 @
        # 0x410a59, test %al,%al @ 0x410a62), so either key opens the gate by
        # itself. They are not Shift keys: the Shift-key test at 0x410908 belongs
        # to a different branch and writes 0xff to a skip byte.
        link = MockLink()
        cfg = self.mask_cfg(partial_write=False, partial_write_mask=0x05,
                            partial_force_keys=True)
        out = send_partial_mask(link, cfg)
        self.assertEqual(out.status, PARTIAL_OK)
        self.assertEqual(link.partial_masks, [0x05])
        # ... and the byte at -0x39(%ebp), which must be clear @ 0x410a6a, still
        # vetoed the whole thing regardless of the keys.
        link2 = MockLink()
        cfg2 = self.mask_cfg(partial_write_mask=0x05)
        self.assertEqual(send_partial_mask(link2, cfg2, busy=True).status,
                         PARTIAL_DISABLED)
        self.assertEqual(link2.sends, 0)

    def test_classic_report_layout(self):
        # 0x412354 fed EDX = (mask<<8)|0x14 @ 0x410bfe
        rep = partial_write_report(Config(report_size=64), 0x2A)
        self.assertEqual(rep[1:5], bytes([0xA5, 0x5A, 0x14, 0x2A]))
        self.assertEqual(rep[0], 0)          # unresolved short-command byte (§4)
        self.assertEqual(rep[5:], bytes(59))          # FillChar zero fill
        self.assertEqual(partial_write_report(Config(report_size=64, report_id=0x11),
                                              0x2A)[0], 0x11)
        self.assertEqual(partial_write_report(Config(report_size=64), 0x2A,
                                              cmd=0xD4)[0], 0xD4)
        # the classic builder drops the upper panel: EDX is masked `and $0xff`
        # @ 0x410bee before the report is built, so a 16-bit mask reaches the
        # wire only as its low byte (and is stored back that way @ 0x410bf4)
        self.assertEqual(partial_write_report(Config(report_size=64),
                                              0x2A05)[4], 0x05)
        self.assertEqual(partial_write_report(Config(report_size=64),
                                              0x2A05, ng=True)[3:5],
                         bytes([0x05, 0x2A]))

    def test_nextgen_report_layout(self):
        # 0x412494 fed EDX = mask16, ECX = 0x55 @ 0x410b7c
        rep = partial_write_report(Config(report_size=64), 0x2A05, ng=True)
        self.assertEqual(rep[1:5], bytes([0xA5, 0x55, 0x05, 0x2A]))

    def test_block_indices_are_mask_bits(self):
        self.assertEqual(block_indices(0b0000_0101), [0, 2])
        self.assertEqual(block_indices(0x81), [0, 7])
        self.assertEqual(block_indices(0xFF, count=3), [0, 1, 2])

    def test_mask_bits_are_profile_sections(self):
        # TFORM17 captions, checkbox Tag == bit index
        self.assertEqual([n for _, n in partial_sections(0x15)],
                         ["Virtual AXES", "Curves", "POVs"])
        self.assertEqual([n for _, n in partial_sections(0xFF, 8)],
                         ["Virtual AXES", "Logical AXES", "Curves", "Buttons",
                          "POVs", "LED Events", "Special (A2B)", "Boolean"])
        # cb_Global panel: Tag n of that panel is mask bit 8+n
        self.assertEqual([(b, n) for b, n in partial_sections(0x1FF, 16)
                          if b >= 8], [(8, "Common")])
        self.assertEqual(partial_sections_global(0x03),
                         [(8, "Common"), (9, "Physical AXES")])
        # the panel repeats four captions, so 8-11 and 12-15 are the same names;
        # the labels are verbatim .dfm captions, double space and all
        self.assertEqual([n for _, n in partial_sections(0xFF00, 16)],
                         ["Common", "Physical AXES", "External  Devices",
                          "LED Events"] * 2)
        # bits with no checkbox anywhere still report something usable
        self.assertEqual(partial_sections(1 << 17), [(17, "<bit 17>")])

    def test_the_two_panels_are_eight_checkboxes_each(self):
        # TFORM17's section UI is two group boxes of eight boxes each — GroupBox1
        # (DFM line 50) holds sCheckBox1..8 (Tag 0-7 -> mask bits 0-7) and GroupBox2
        # (line 202) holds sCheckBox9..16 (Tag 0-7 -> mask bits 8-15); cb_Profile
        # (190) and cb_Global (317) are the panel-level boxes. Not four sections,
        # and not "a second form": TFORM18 is the calibration twin, one sPanel1 with
        # eight boxes captioned ' #1'.'#8' and no names at all.
        self.assertEqual(len(PARTIAL_SECTIONS_PROFILE), MASK_BITS_CLASSIC)
        self.assertEqual(len(PARTIAL_SECTIONS_GLOBAL),
                         MASK_BITS_NG - MASK_BITS_CLASSIC)
        self.assertEqual((MASK_BITS_CLASSIC, MASK_BITS_NG), (8, 16))
        self.assertEqual(PARTIAL_SECTIONS_PROFILE[4], "POVs")
        self.assertEqual(PARTIAL_SECTIONS_GLOBAL[0], "Common")
        # the split is at bit 8: bits 0-7 are the GroupBox1 panel
        self.assertEqual([b for b, _ in partial_sections(0xFF, 8)], list(range(8)))
        # GroupBox2 repeats its four captions, and the double space in
        # 'External  Devices' is exactly what the .dfm prints (lines 249, 293)
        self.assertEqual(PARTIAL_SECTIONS_GLOBAL,
                         ("Common", "Physical AXES", "External  Devices",
                          "LED Events") * 2)

    def test_handshake_round_trip(self):
        link = MockLink()
        cfg = self.mask_cfg(partial_write_mask=0x15)
        out = send_partial_mask(link, cfg)
        self.assertEqual(out.status, PARTIAL_OK)
        self.assertTrue(out)                            # back-compat truthiness
        self.assertEqual(link.partial_masks, [0x15])    # device saw the mask
        self.assertEqual(link.partial_ng, [False])      # classic builder was used
        self.assertEqual(link.pending, [])              # ACK consumed by the poll
        self.assertEqual(partial_ack_ok(bytes([0, *PARTIAL_ACK_PAIR_CLASSIC])), True)
        self.assertEqual(partial_ack_ok(bytes([0, *PARTIAL_ACK_PAIR_NG]), ng=True),
                         True)
        # the pair is not interchangeable: the ACK echoes the request's parameter
        # byte, so 0x55../0x5A.. belong to different forms (0x410bc1 vs 0x410c43)
        self.assertFalse(partial_ack_ok(bytes([0, *PARTIAL_ACK_PAIR_CLASSIC]),
                                        ng=True))
        self.assertFalse(partial_ack_ok(bytes([0, *PARTIAL_ACK_PAIR_NG])))
        self.assertFalse(partial_ack_ok(bytes([0, 0xA5, 0x5A])))   # request != ACK
        self.assertFalse(partial_ack_ok(None))

    def test_nextgen_round_trip_wants_the_ng_ack(self):
        link = MockLink()
        cfg = self.mask_cfg(partial_write_mask_ng=0x2A05)
        out = send_partial_mask(link, cfg, ng=True)
        self.assertEqual(out.status, PARTIAL_OK)
        self.assertTrue(out.ng)
        self.assertEqual(link.partial_masks, [0x2A05])  # full 16-bit mask on wire
        self.assertEqual(link.partial_ng, [True])

    def test_nextgen_rejects_the_classic_ack_pair(self):
        # A device that answers an NG request with 0x5A/0xA5 is not acknowledged:
        # the NG loop compares against 0x55/0xA5 @ 0x410bc1-0x410bd2, and the
        # classic pair only belongs to the other builder @ 0x410c43-0x410c52.
        link = MockLink(partial_ack=False)
        link.pending.append(bytes([0, *PARTIAL_ACK_PAIR_CLASSIC]))
        cfg = self.mask_cfg(partial_write_mask_ng=0x2A05, partial_ack_polls=2)
        with self.assertRaises(TransferError) as cm:
            send_partial_mask(link, cfg, ng=True)
        self.assertEqual(cm.exception.code, ERR_PARTIAL_FAULT)
        self.assertEqual(link.partial_ng, [True])       # NG builder was used

    def test_fault_is_reported_not_fatal_to_the_routine(self):
        # In the image a missing ACK is only logged: 0x410c72 loads `cmd Partial
        # Write Fault`, 0x410ca4 calls the logger, and %ebx is never set anywhere
        # in the routine, so 0x410cb1 always jumps over 0x410cb7-0x410d56. The
        # port raises by default — a caller wants to know the device never
        # answered — and abort_on_fault=False hands back the outcome instead.
        link = MockLink(partial_ack=False)
        cfg = self.mask_cfg(partial_write_mask=0x15, partial_ack_polls=3)
        with self.assertRaises(TransferError) as cm:
            send_partial_mask(link, cfg)
        self.assertEqual(cm.exception.code, ERR_PARTIAL_FAULT)
        self.assertEqual(link.partial_masks, [0x15])
        # opt out of the raise to inspect the outcome instead
        link2 = MockLink(partial_ack=False)
        out = send_partial_mask(link2, cfg, abort_on_fault=False)
        self.assertEqual(out.status, PARTIAL_FAULT)
        self.assertTrue(out.fault)
        self.assertFalse(out)
        self.assertEqual(out.polls, 3)                  # cmp $0x5,%esi loop bound

    def test_override_key_constants_are_the_right_hand_keys(self):
        # 0xa4 / 0xa5 are VK_RMENU and VK_RCONTROL, not the Shift keys an earlier
        # draft assumed (VK_LSHIFT is 0xa0, VK_RSHIFT 0xa1).
        self.assertEqual(PARTIAL_FORCE_VKS, (0xA4, 0xA5))
        self.assertEqual(PARTIAL_FORCE_VK_ALT, 0xA4)
        self.assertEqual(PARTIAL_FORCE_VK_CONTROL, 0xA5)
        self.assertEqual(PARTIAL_SHIFT_VKS, PARTIAL_FORCE_VKS)   # deprecated alias

    def test_calibration_mask_uses_its_own_switch(self):
        cfg = self.mask_cfg(partial_calibration=True, partial_calibration_mask=0x03)
        self.assertEqual(effective_partial_mask(cfg, calibration=True), 0x03)
        self.assertIsNone(effective_partial_mask(cfg))  # write path stays unloaded


if __name__ == "__main__":
    unittest.main(verbosity=2)
