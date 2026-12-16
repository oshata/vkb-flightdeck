#!/usr/bin/env python3
"""Offline tests for the capture kit (port/capture.py, port/replay.py).

    python3 -m unittest discover -s tests -v      # or: python3 tests/test_capture.py

These are the tests that make a future live capture useful: they pin the file
format, the frame classification (including the two cases the spec says are
ambiguous — the section-list frame that also carries 0xA5 at +1, and a §4 reply
whose 0x5A is not a transfer header), and the per-§6-item findings the analyser
claims from a session. Everything runs against `MockLink`, so a pass shows the kit
is honest about what the *spec* proves — not about what a device does.
"""
from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from port.block_io import block_read, block_write, send_partial_mask   # noqa: E402
from port.capture import (CaptureError, CaptureWriter, TappingLink,   # noqa: E402
                          analyse_capture, classify, load_capture, summarise)
from port.config import Config                                       # noqa: E402
from port.crc import crc16                                           # noqa: E402
from port.frame import (ENGINE_A_FLAGS, HDR_SIZE, MARKER_REPLY,       # noqa: E402
                        MARKER_REQUEST, pack_hdr)
from port.mock import MockLink, ramp                                 # noqa: E402
from port.replay import ReplayError, ReplayLink                      # noqa: E402


def framed(cmd: int, size: int, addr: int, payload: bytes = b"",
           marker: int = MARKER_REQUEST, flags: int = ENGINE_A_FLAGS,
           off: int = 1, total: int = 64) -> bytes:
    buf = bytearray(total)
    buf[off:off + HDR_SIZE] = pack_hdr(cmd, size, addr, crc16(payload),
                                       marker=marker, flags=flags)
    buf[off + HDR_SIZE:off + HDR_SIZE + len(payload)] = payload
    return bytes(buf)


class CaptureFormatTests(unittest.TestCase):
    def test_frames_round_trip_including_empty_polls(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "s.jsonl"
            with CaptureWriter(path, header={"cfg": {"report_size": 64}}) as cap:
                cap.record("tx", framed(0x0f, 4, 0x10), rc=1)
                cap.record("rx", framed(0x0f, 4, 0x10, b"abcd",
                                        marker=MARKER_REPLY))
                cap.record("rx", None)
            got = load_capture(path)
            self.assertEqual(got.header["cfg"], {"report_size": 64})
            self.assertEqual(len(got.records), 3)
            self.assertEqual([r.direction for r in got.records],
                             ["tx", "rx", "rx"])
            self.assertEqual(got.records[0].rc, 1)
            self.assertEqual(len(got.records[1].data), 64)
            self.assertTrue(got.records[2].empty)
            self.assertEqual(len(got.tx), 1)
            self.assertEqual(len(got.rx), 1)

    def test_bad_or_foreign_file_is_a_capture_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty = pathlib.Path(tmp) / "empty.jsonl"
            empty.write_text("")
            with self.assertRaises(CaptureError):
                load_capture(empty)
            foreign = pathlib.Path(tmp) / "v2.jsonl"
            foreign.write_text('{"kind":"header","v":2}\n')
            with self.assertRaises(CaptureError) as ctx:
                load_capture(foreign)
            self.assertIn("capture version", str(ctx.exception))


class ClassifyTests(unittest.TestCase):
    def test_section_list_frames_are_read_before_the_header_scan(self):
        # classic: [0]=cmd [1]=0xA5 [2]=0x5A [3]=0x14 [4]=mask8 (0x4123e8-0x412407)
        classic = bytearray(64)
        classic[:5] = bytes((0x12, MARKER_REQUEST, MARKER_REPLY, 0x14, 0x3F))
        fr = classify(bytes(classic))
        self.assertEqual((fr.kind, fr.ng, fr.mask), ("partial-request", False, 0x3F))
        # next-gen: [1]=0xA5 [2]=0x55 [3..4]=mask16 LE (0x41252b-0x41254c)
        ng = bytearray(64)
        ng[:5] = bytes((0x12, MARKER_REQUEST, 0x55, 0x34, 0x12))
        fr = classify(bytes(ng))
        self.assertEqual((fr.kind, fr.ng, fr.mask), ("partial-request", True, 0x1234))

    def test_both_ack_pairs_are_named(self):
        for first, ng in ((MARKER_REPLY, False), (0x55, True)):
            buf = bytearray(64)
            buf[:3] = bytes((0x00, first, MARKER_REQUEST))
            fr = classify(bytes(buf))
            self.assertEqual((fr.kind, fr.ng), ("partial-ack", ng))

    def test_header_crc_is_checked_over_the_payload_only(self):
        fr = classify(framed(0x0f, 16, 0x10, b"A" * 16, marker=MARKER_REPLY))
        self.assertEqual((fr.kind, fr.offset, fr.crc_ok), ("header", 1, True))
        # a header claiming more than the report carries cannot be checked
        bad = framed(0x0f, 200, 0x10, b"A" * 8, marker=MARKER_REPLY)
        self.assertIsNone(classify(bad).crc_ok)

    def test_a_reply_that_is_not_a_transfer_header_is_not_called_one(self):
        # §4 replies are validated by the same 0x5A at +1 but carry no header. A
        # reply whose size field cannot be covered by the report cannot be a §3
        # header, so the analyser separates it; when the two param bytes happen to
        # form a *plausible* size the two forms are indistinguishable without the
        # command byte, and the analyser says "header" rather than guess.
        buf = bytearray(64)
        buf[1], buf[2], buf[3], buf[4] = MARKER_REPLY, 0x11, 0xFF, 0xFF
        fr = classify(bytes(buf))
        self.assertEqual(fr.kind, "short-reply")
        self.assertIn("payload byte(s)", fr.note)

    def test_blank_and_short_frames(self):
        self.assertEqual(classify(bytes(64)).kind, "blank")
        self.assertEqual(classify(framed(0x0f, 0, 0)).kind, "header")
        short = bytearray(8)
        short[:2] = bytes((0x21, MARKER_REQUEST))
        self.assertEqual(classify(bytes(short), header_offsets=(9,)).kind, "short")

    def test_a_frame_that_ends_mid_header_does_not_raise(self):
        # Transcription from a wire capture can be short. Guessing a header from
        # six bytes would be worse than counting it as truncated.
        fr = classify(bytes.fromhex("00a58f40000f00"))
        self.assertEqual(fr.kind, "truncated")
        self.assertEqual(fr.offset, 1)
        self.assertIn("byte(s) from there", fr.note)


class TapTests(unittest.TestCase):
    def test_polls_are_recorded_but_a_drain_is_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "t.jsonl"
            tap = TappingLink(MockLink(), CaptureWriter(path))
            tap.send_feature(framed(0x0f, 4, 0x10))
            self.assertIsNotNone(tap.get_feature(64))
            self.assertIsNone(tap.poll_feature(64, 3, 0))
            tap.drain()
            tap.capture.close()
            got = load_capture(path)
            self.assertEqual([r.direction for r in got.records],
                             ["tx", "rx", "rx", "rx", "rx"])
            self.assertEqual(sum(1 for r in got.records if r.empty), 3)
            self.assertEqual(tap.frames, 5)


def _session(tmp: str, name: str, send) -> str:
    """Tap one scripted exchange into `name` and return its path."""
    path = str(pathlib.Path(tmp) / name)
    tap = TappingLink(MockLink(), CaptureWriter(path, header={"cfg": {}}))
    send(tap)
    tap.capture.close()
    return path


class AnalysisTests(unittest.TestCase):
    def test_a_read_session_answers_items_1_2_4_and_5(self):
        with tempfile.TemporaryDirectory() as tmp:
            def send(link):
                block_read(link, Config(), 0x0F, 0x0F, 64)
            path = _session(tmp, "read.jsonl", send)
            f = analyse_capture(load_capture(path))
            self.assertEqual(f.tx_byte0, {0: f.n_tx})
            self.assertEqual(set(f.reply_offsets), {1})
            self.assertEqual(f.crc.get("ok"), f.n_rx)
            self.assertIn(0x0F, f.commands)
            self.assertEqual(f.commands[0x0F]["addrs"], [0x0F])
            self.assertTrue(f.addr_runs)
            self.assertTrue(all(set(run) == {0x0F} for run in f.addr_runs))
            text = "\n".join(summarise(f))
            self.assertIn("--report-id-mode prepend", text)
            self.assertIn("leave --advance-addr-per-chunk off", text)
            self.assertIn("read 0xf", text)

    def test_a_partial_session_recovers_the_command_byte_and_ack(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Config(partial_write=True, partial_write_mask=0x3F)

            def send(link):
                send_partial_mask(link, cfg, cmd=0x12)
            path = _session(tmp, "partial.jsonl", send)
            f = analyse_capture(load_capture(path))
            self.assertEqual(f.partial_acks, {"classic (5A A5)": 1})
            self.assertEqual(f.partial_requests[0]["cmd_byte"], 0x12)
            text = "\n".join(summarise(f))
            self.assertIn("section-list 0x12", text)
            self.assertIn("classic (5A A5)", text)

    def test_a_write_session_repeats_the_address_in_every_chunk(self):
        with tempfile.TemporaryDirectory() as tmp:
            def send(link):
                block_write(link, Config(), 0x10, ramp(80), 0)
            path = _session(tmp, "write.jsonl", send)
            f = analyse_capture(load_capture(path))
            self.assertIn(0x10, f.commands)
            self.assertGreaterEqual(f.commands[0x10]["requests"], 2)
            self.assertEqual(set(f.commands[0x10]["addrs"]), {0})


class ReplayTests(unittest.TestCase):
    def test_a_recorded_read_replays_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            def send(link):
                block_read(link, Config(), 0x0F, 0x0F, 64)
            path = _session(tmp, "again.jsonl", send)
            direct = block_read(MockLink(), Config(), 0x0F, 0x0F, 64).data
            link = ReplayLink.from_capture(load_capture(path))
            again = block_read(link, Config(), 0x0F, 0x0F, 64)
            self.assertEqual(again.data, direct)
            self.assertTrue(link.clean)
            self.assertIn("0 mismatch", link.progress())

    def test_strict_replay_refuses_an_unrecorded_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _session(
                tmp, "strict.jsonl",
                lambda link: block_read(link, Config(), 0x0F, 0x0F, 64))
            link = ReplayLink.from_capture(load_capture(path))
            self.assertEqual(link.send_feature(framed(0x33, 4, 0x99)), 0)
            self.assertEqual(len(link.mismatches), 1)
            self.assertIsNone(link.get_feature(64))

    def test_lenient_replay_skips_ahead_to_the_matching_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _session(
                tmp, "lenient.jsonl",
                lambda link: block_read(link, Config(), 0x0F, 0x0F, 64))
            cap = load_capture(path)
            second = next(r.data for r in cap.records
                          if r.direction == "tx" and r.data[3] == 0x20)
            link = ReplayLink.from_capture(cap, strict=False)
            self.assertEqual(link.send_feature(second), 1)
            self.assertEqual(len(link.mismatches), 1)
            self.assertIsNotNone(link.get_feature(64))

    def test_a_capture_with_nothing_to_replay_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "none.jsonl"
            with CaptureWriter(path) as cap:
                cap.record("rx", None)
            with self.assertRaises(ReplayError):
                ReplayLink.from_capture(load_capture(path))


if __name__ == "__main__":
    unittest.main(verbosity=2)

