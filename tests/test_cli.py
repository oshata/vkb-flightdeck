#!/usr/bin/env python3
"""Offline tests for the CLI front end (port/cli.py) — stdlib only, no device.

    python3 -m unittest discover -s tests -v      # or: python3 tests/test_cli.py

These pin the *UI-facing* semantics: which bits a label selects, how a mask is
rendered back into an INI literal, which mask width is allowed for which global,
and that the frames the CLI prints are the ones §10.2 pins. The wire engines
themselves are covered by tests/test_port.py.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from port import cli                                                     # noqa: E402
from port.mock import ramp                                               # noqa: E402


def run_cli(argv: list[str]) -> tuple[int, str]:
    """Run the CLI, returning (exit code, captured stdout)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cli.main(argv)
    return code, out.getvalue()


def run_cli_exits(argv: list[str]) -> str:
    """Run the CLI expecting a SystemExit (our own argument errors and argparse's);
    returns the message it would have printed."""
    err, out = io.StringIO(), io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
        try:
            code = cli.main(argv)
        except SystemExit as exc:
            if isinstance(exc.code, str):
                return exc.code
            return err.getvalue() + out.getvalue()
    return f"expected SystemExit, got rc={code}"


class CliMaskTests(unittest.TestCase):
    def test_classic_sections_are_the_profile_panel(self):
        code, text = run_cli(["sections"])
        self.assertEqual(code, 0)
        self.assertIn("bit  0  Virtual AXES", text)
        self.assertIn("bit  7  Boolean", text)
        self.assertNotIn("bit  8", text)
        self.assertIn("and $0xff` @ 0x410bee", text)

    def test_ng_sections_reach_the_global_panel_verbatim(self):
        code, text = run_cli(["--ng", "sections"])
        self.assertEqual(code, 0)
        self.assertIn("bit 10  External  Devices", text)     # two spaces, .dfm
        self.assertIn("bit 15  LED Events", text)
        self.assertNotIn("0x410bee", text)

    def test_labels_select_bits_and_duplicates_stay_separate(self):
        code, text = run_cli(["--ng", "mask", "--on", "Curves", "--on", "Buttons",
                              "--on", "external devices"])
        self.assertEqual(code, 0)
        self.assertIn("PartialWriteMaskNG=440C", text)       # 2,3,10,14
        self.assertIn("names 2 separate bits 10/14", text)
        self.assertIn("bit 10  External  Devices", text)

    def test_explicit_bit_list_wins_and_classic_reflects_the_width(self):
        code, text = run_cli(["--ng", "mask", "--bits", "0,9"])
        self.assertEqual(code, 0)
        self.assertIn("PartialWriteMaskNG=0201", text)
        msg = run_cli_exits(["mask", "--bits", "8,9"])
        self.assertIn("0x410bee", msg)                       # classic truncation
        self.assertIn("pass --ng", msg)

    def test_off_clears_only_the_named_bit(self):
        code, text = run_cli(["mask", "--set", "FF", "--off", "Boolean"])
        self.assertEqual(code, 0)
        self.assertIn("PartialWriteMask=7F", text)

    def test_unknown_section_names_the_known_ones(self):
        msg = run_cli_exits(["mask", "--on", "Gyro"])
        self.assertIn("no section named", msg)
        self.assertIn("Virtual AXES", msg)

    def test_calibration_mask_has_no_section_names(self):
        # TFORM18 boxes are captioned " #1".." #8"; the profile captions must not
        # leak into this mask, and it is a separate 8-bit value (§10.1/§10.3).
        code, text = run_cli(["--calibration-mask", "5A", "mask", "--calibration"])
        self.assertEqual(code, 0)
        self.assertIn("PartialCalibrationMask=5A", text)
        self.assertIn("bit  1  calibration box #2", text)
        self.assertNotIn("Logical AXES", text)
        self.assertIn("separate 8-bit calibration mask", text)

    def test_all_ones_mask_reports_the_no_op(self):
        code, text = run_cli(["mask", "--set", "FF"])
        self.assertEqual(code, 0)
        self.assertIn("all ones", text)
        self.assertIn("0x410b1c", text)


class CliPrintConfigTests(unittest.TestCase):
    def test_ini_keys_are_the_10_1_names(self):
        code, text = run_cli(["--print-config", "--partial-write",
                              "--partial-mask", "3F", "--partial-mask-ng", "0F0F",
                              "mask"])
        self.assertEqual(code, 0)
        self.assertIn("PartialWrite=1", text)
        self.assertIn("PartialWriteMask=3F", text)
        self.assertIn("PartialWriteMaskNG=0F0F", text)
        self.assertIn("Misc\\Read_Delay1=4", text)
        self.assertIn("ReportID=0", text)


class CliPartialTests(unittest.TestCase):
    def test_dry_run_classic_frame_is_the_10_2_layout(self):
        code, text = run_cli(["--partial-write", "--partial-mask", "3F",
                              "--partial-cmd", "0x2a", "partial", "--dry-run"])
        self.assertEqual(code, 0)
        self.assertIn("2a a5 5a 14 3f", text)        # cmd, A5, 5A, 0x14, mask
        self.assertIn("0x412354", text)
        self.assertIn("selected bit  5  LED Events", text)

    def test_dry_run_next_gen_frame_carries_the_whole_word(self):
        code, text = run_cli(["--ng", "--partial-write", "--partial-mask-ng", "1234",
                              "--partial-cmd", "0x2a", "partial", "--dry-run"])
        self.assertEqual(code, 0)
        self.assertIn("2a a5 55 34 12", text)        # cmd, A5, 0x55, mask LE
        self.assertIn("0x412494", text)

    def test_dry_run_says_when_the_gate_is_closed(self):
        code, text = run_cli(["--partial-mask", "3F", "partial", "--dry-run"])
        self.assertEqual(code, 0)
        self.assertIn("gate is closed", text)
        self.assertIn("0x410a59", text)

    def test_all_ones_mask_sends_nothing(self):
        code, text = run_cli(["--partial-write", "--partial-mask", "FF",
                              "partial", "--dry-run"])
        self.assertEqual(code, 0)
        self.assertIn("nothing would be sent", text)
        self.assertIn("no-op", text)

    def test_send_against_the_mock_reports_the_ack(self):
        code, text = run_cli(["--mock", "--partial-write", "--partial-mask", "3F",
                              "--partial-settle-ms", "0", "partial"])
        self.assertEqual(code, 0)
        self.assertIn("partial      : ok", text)
        self.assertIn("1 ACK poll", text)

    def test_closed_gate_is_reported_as_disabled_and_fails(self):
        code, text = run_cli(["--mock", "--partial-mask", "3F", "partial"])
        self.assertEqual(code, 1)
        self.assertIn("disabled", text)
        self.assertIn("0x410caf", text)

    def test_force_keys_open_the_gate_without_the_ini_enable(self):
        code, text = run_cli(["--mock", "--force-keys", "--partial-mask", "0F",
                              "--partial-settle-ms", "0", "partial"])
        self.assertEqual(code, 0)
        self.assertIn("partial      : ok", text)


class CliTransferTests(unittest.TestCase):
    def test_read_round_trips_the_mock_memory(self):
        code, text = run_cli(["--mock", "read", "0x0f", "0", "40"])
        self.assertEqual(code, 0)
        self.assertIn("40 of 40 bytes", text)
        self.assertIn("reply CRC    : ok", text)
        self.assertIn("chunk ceiling: 63 bytes", text)
        self.assertIn("03 0a 11 18 1f 26 2d 34", text)   # ramp(40) first row

    def test_read_to_a_file_writes_exactly_the_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = pathlib.Path(tmp) / "dump.bin"
            code, text = run_cli(["--mock", "read", "0x0f", "0", "64",
                                  "--out", str(dest)])
            self.assertEqual(code, 0)
            self.assertIn(f"written      : {dest}", text)
            self.assertEqual(dest.read_bytes(), ramp(64)[:64])

    def test_write_sends_every_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "blob.bin"
            src.write_bytes(ramp(64))
            code, text = run_cli(["--mock", "write", "0x0f", str(src)])
            self.assertEqual(code, 0)
            self.assertIn("64 of 64 bytes", text)

    def test_short_frame_reply_is_checked_for_the_marker(self):
        # MockLink scans for a transfer header at +1 before its short-frame
        # branch, and a §4 frame carries 0xA5 at +1, so the mock answers this one
        # through the header path. That is the mock's ordering, not the CLI's:
        # what the CLI guarantees is the +1 == 0x5A marker check of §4.
        code, text = run_cli(["--mock", "short", "0x12", "--word", "0x2211"])
        self.assertEqual(code, 0)
        self.assertIn("reply marker 5a (ok, 0x5A)", text)
        self.assertIn("000000  ", text)            # the reply is hexdumped

    def test_settings_must_come_before_the_verb(self):
        # Documented in the module docstring; the failure mode is an argparse
        # "unrecognized arguments", so pin it rather than let it surprise anyone.
        msg = run_cli_exits(["--mock", "partial", "--partial-cmd", "0x2a"])
        self.assertIn("unrecognized arguments", msg)


class CaptureCliTests(unittest.TestCase):
    """The capture kit end to end: `--tap` -> `analyse` -> `--from-capture`, the
    backup/restore/diff safety net, and the `--yes` gate for a real device."""

    def run_all(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_tap_then_analyse_names_the_command_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            cap = str(pathlib.Path(tmp) / "s.jsonl")
            code, _, _ = self.run_all(["--mock", "--tap", cap,
                                       "read", "0x0f", "0x0f", "64"])
            self.assertEqual(code, 0)
            self.assertTrue(pathlib.Path(cap).exists())
            code, out, _ = self.run_all(["analyse", cap])
            self.assertEqual(code, 0)
            self.assertIn("§6 item 1", out)
            self.assertIn("block cmd 0x0f", out)
            self.assertIn("--report-id-mode prepend", out)

    def test_analyse_json_is_machine_readable(self):
        with tempfile.TemporaryDirectory() as tmp:
            cap = str(pathlib.Path(tmp) / "s.jsonl")
            self.run_all(["--mock", "--tap", cap, "--partial-write",
                          "--partial-mask", "3F", "--partial-cmd", "0x12",
                          "partial"])
            code, out, _ = self.run_all(["analyse", cap, "--json"])
            self.assertEqual(code, 0)
            data = json.loads(out)
            self.assertGreaterEqual(data["n_tx"], 1)
            self.assertEqual(list(data["partial_acks"]), ["classic (5A A5)"])

    def test_from_capture_replays_the_recorded_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            cap = str(pathlib.Path(tmp) / "s.jsonl")
            direct = str(pathlib.Path(tmp) / "direct.bin")
            replay = str(pathlib.Path(tmp) / "replay.bin")
            self.run_all(["--mock", "--tap", cap, "read", "0x0f", "0x0f", "64",
                          "--out", direct])
            code, _, err = self.run_all(["--from-capture", cap, "read", "0x0f",
                                         "0x0f", "64", "--out", replay])
            self.assertEqual(code, 0, err)
            self.assertEqual(pathlib.Path(direct).read_bytes(),
                             pathlib.Path(replay).read_bytes())

    def test_analyse_on_a_missing_file_is_an_error_not_a_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _, err = self.run_all(["analyse", str(pathlib.Path(tmp) / "nope.jsonl")])
            self.assertEqual(code, 1)
            self.assertIn("error:", err)

    def test_state_changing_verbs_need_yes_and_never_touch_hidapi(self):
        # rc 2 *and* no "No module named 'hid'" anywhere: the gate has to fire
        # before anything tries to open a device.
        with tempfile.TemporaryDirectory() as tmp:
            payload = pathlib.Path(tmp) / "pay.bin"
            payload.write_bytes(bytes(range(16)))
            real = ["--vid", "0x007e", "--pid", "0x05a4"]
            cases = [
                real + ["write", "0x10", str(payload)],
                real + ["--partial-write", "--partial-mask", "3F", "partial"],
                real + ["mask", "--set", "3F", "--send"],
                real + ["short", "0x12"],
                real + ["monitor", "--cmd", "0x12"],
                real + ["restore", "0x10", str(payload)],
            ]
            for argv in cases:
                code, out, err = self.run_all(argv)
                self.assertEqual(code, 2, argv)
                self.assertIn("--yes", err)
                self.assertNotIn("hid", err.lower())

    def test_backup_writes_payload_and_manifest_together(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "region.bin"
            code, text, _ = self.run_all(["--mock", "backup", "0x0f", "0x0f", "64",
                                          "--out", str(out)])
            self.assertEqual(code, 0)
            data = out.read_bytes()
            self.assertEqual(len(data), 64)
            man = json.loads(pathlib.Path(str(out) + ".json").read_text(
                encoding="utf-8"))
            self.assertEqual(man["addr"], 0x0F)
            self.assertEqual(man["cmd"], 0x0F)
            self.assertEqual(man["size"], 64)
            self.assertEqual(man["sha256"], hashlib.sha256(data).hexdigest())

    def test_restore_reuses_the_manifest_address(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "region.bin"
            self.run_all(["--mock", "backup", "0x0f", "0x0f", "64",
                          "--out", str(out)])
            code, text, _ = self.run_all(["--mock", "restore", "0x10", str(out)])
            self.assertEqual(code, 0)
            self.assertIn("at addr 0x000f", text)

    def test_diff_says_identical_or_points_at_the_first_difference(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / "region.bin"
            self.run_all(["--mock", "backup", "0x0f", "0x0f", "64",
                          "--out", str(out)])
            code, text, _ = self.run_all(["--mock", "diff", "0x0f", "0x0f", "64",
                                          "--file", str(out)])
            self.assertEqual(code, 0)
            self.assertIn("identical over 64 byte(s)", text)
            tampered = bytearray(out.read_bytes())
            tampered[7] ^= 0xFF
            out.write_bytes(bytes(tampered))
            code, text, _ = self.run_all(["--mock", "diff", "0x0f", "0x0f", "64",
                                          "--file", str(out)])
            self.assertEqual(code, 1)
            self.assertIn("first difference at +0x0007", text)

    def test_monitor_prints_what_answered(self):
        code, text, _ = self.run_all(["--mock", "monitor", "--cmd", "0x12",
                                      "--word", "0x2211", "--polls", "1",
                                      "--interval-ms", "0"])
        self.assertEqual(code, 0)
        self.assertIn("probe      : short frame 12a5001122", text)
        self.assertIn("1 report(s)", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
