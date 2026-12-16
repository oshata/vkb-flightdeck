#!/usr/bin/env python3
"""Offline integration tests for the Phase 1 local web bench (`port/web.py`).

    python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import base64
import json
import pathlib
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from port.config import Config                                             # noqa: E402
from port.mock import ramp                                                 # noqa: E402
from port.web import VkbHttpServer, WebState                               # noqa: E402


class WebBenchTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self._tmp.name)
        self.captures_dir = root / "captures"
        self.backups_dir = root / "backups"
        self.state = WebState(
            Config(),
            mode="mock",
            ng=False,
            captures_dir=self.captures_dir,
            backups_dir=self.backups_dir,
        )
        self.srv = VkbHttpServer(("127.0.0.1", 0), self.state)
        self.port = self.srv.server_address[1]
        self.base = f"http://127.0.0.1:{self.port}"
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self._thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self._thread.start()

    def tearDown(self) -> None:
        self.srv.shutdown()
        self.srv.server_close()
        self._thread.join(timeout=2)
        self._tmp.cleanup()

    def _req(self, path: str, method: str = "GET",
             body: dict | None = None) -> tuple[int, dict | bytes]:
        data = None
        headers = {}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data,
                                     headers=headers, method=method)
        try:
            with self._opener.open(req, timeout=5) as resp:
                raw = resp.read()
                ctype = resp.headers.get("Content-Type", "")
                if "application/json" in ctype:
                    return resp.status, json.loads(raw.decode("utf-8"))
                return resp.status, raw
        except urllib.error.HTTPError as exc:
            with exc:
                raw = exc.read()
                return exc.code, json.loads(raw.decode("utf-8"))

    def test_root_serves_accessible_bench_html(self):
        status, body = self._req("/")
        self.assertEqual(status, 200)
        html = body.decode("utf-8")
        self.assertIn('<meta name="color-scheme" content="dark light">', html)
        self.assertIn('<dialog id="confirm-dialog"', html)
        self.assertIn('role="tablist"', html)

    def test_state_and_config_round_trip(self):
        status, s0 = self._req("/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(s0["mode"], "mock")
        self.assertFalse(s0["ng"])

        status, s1 = self._req("/api/config", "POST", {
            "ng": True,
            "cfg": {
                "report_id": "0x01",
                "partial_write": True,
                "partial_write_mask": "3F",
                "partial_write_mask_ng": "0F0F",
            },
        })
        self.assertEqual(status, 200)
        self.assertTrue(s1["ng"])
        self.assertEqual(s1["cfg"]["report_id"], 1)
        self.assertEqual(s1["cfg"]["partial_write_mask"], 0x3F)
        self.assertEqual(s1["cfg"]["partial_write_mask_ng"], 0x0F0F)
        self.assertIn("PartialWriteMask=3F", s1["ini_lines"])
        self.assertIn("PartialWriteMaskNG=0F0F", s1["ini_lines"])

    def test_scan_returns_valid_json(self):
        status, res = self._req("/api/scan")
        self.assertEqual(status, 200)
        self.assertIn("hidapi_available", res)
        self.assertIn("devices", res)
        self.assertTrue(res["mock_available"])

    def test_mask_preview_classic_ng_calibration_and_all_ones(self):
        status, classic = self._req("/api/mask/preview", "POST", {
            "ng": False,
            "mask": "3F",
            "partial_write": True,
            "partial_cmd": "0x2a",
        })
        self.assertEqual(status, 200)
        self.assertEqual(classic["width"], 8)
        self.assertTrue(classic["dry_run"]["frame_hex"].startswith("2a a5 5a 14 3f"))

        status, ng = self._req("/api/mask/preview", "POST", {
            "ng": True,
            "mask": "1234",
            "partial_write": True,
            "partial_cmd": "0x2a",
        })
        self.assertEqual(status, 200)
        self.assertEqual(ng["width"], 16)
        self.assertTrue(ng["dry_run"]["frame_hex"].startswith("2a a5 55 34 12"))

        status, cal = self._req("/api/mask/preview", "POST", {
            "ng": True,
            "calibration": True,
            "mask": "5A",
        })
        self.assertEqual(status, 200)
        self.assertEqual(cal["width"], 8)
        self.assertEqual(cal["ini_literal"], "PartialCalibrationMask=5A")

        status, noop = self._req("/api/mask/preview", "POST", {
            "ng": False,
            "mask": "FF",
            "partial_write": True,
        })
        self.assertEqual(status, 200)
        self.assertTrue(noop["is_all_ones"])
        self.assertFalse(noop["dry_run"]["would_send"])

    def test_partial_send_mock_and_fault_simulation(self):
        status, res = self._req("/api/partial/send", "POST", {
            "ng": False,
            "mask": "3F",
            "partial_write": True,
        })
        self.assertEqual(status, 200)
        self.assertEqual(res["status"], "ok")
        self.assertTrue(res["ok"])

        self._req("/api/config", "POST", {"mock_partial_ack": False})
        status, fault = self._req("/api/partial/send", "POST", {
            "ng": False,
            "mask": "3F",
            "partial_write": True,
            "tolerate_fault": True,
        })
        self.assertEqual(status, 200)
        self.assertEqual(fault["status"], "fault")
        self.assertTrue(fault["fault"])

    def test_backup_diff_restore_round_trip_on_persistent_mock(self):
        status, bk = self._req("/api/backup", "POST", {
            "cmd": "0x0f",
            "addr": "0x0010",
            "size": 64,
            "name": "slot0.bin",
        })
        self.assertEqual(status, 200)
        self.assertEqual(bk["manifest"]["size"], 64)

        status, listing = self._req("/api/backups")
        self.assertEqual(status, 200)
        self.assertEqual([b["name"] for b in listing["backups"]], ["slot0.bin"])

        status, diff_ok = self._req("/api/diff", "POST", {
            "cmd": "0x0f",
            "addr": "0x0010",
            "name": "slot0.bin",
        })
        self.assertEqual(status, 200)
        self.assertTrue(diff_ok["identical"])

        # Modify bytes at 0x0010 via restore, verify diff detects exact byte
        original = ramp(64 + 16)[16:]
        modified = bytearray(original)
        modified[5] ^= 0xFF
        status, rst = self._req("/api/restore", "POST", {
            "cmd": "0x0f",
            "addr": "0x0010",
            "data_b64": base64.b64encode(bytes(modified)).decode("ascii"),
        })
        self.assertEqual(status, 200)
        self.assertEqual(rst["sent"], 64)

        status, diff_bad = self._req("/api/diff", "POST", {
            "cmd": "0x0f",
            "addr": "0x0010",
            "name": "slot0.bin",
        })
        self.assertEqual(status, 200)
        self.assertFalse(diff_bad["identical"])
        self.assertEqual(diff_bad["first_diff_offset"], 5)
        self.assertEqual(diff_bad["differing_count"], 1)

        # Restore original backup using manifest address
        status, rst2 = self._req("/api/restore", "POST", {
            "cmd": "0x0f",
            "name": "slot0.bin",
        })
        self.assertEqual(status, 200)
        self.assertEqual(rst2["addr"], 0x0010)
        self.assertFalse(rst2["manifest_mismatch"])

        status, diff_restored = self._req("/api/diff", "POST", {
            "cmd": "0x0f",
            "addr": "0x0010",
            "name": "slot0.bin",
        })
        self.assertEqual(status, 200)
        self.assertTrue(diff_restored["identical"])

    def test_hardware_write_gate_requires_confirm_write_without_touching_hidapi(self):
        self._req("/api/config", "POST", {
            "mode": "hardware",
            "cfg": {"vid": "0x231d", "pid": "0x0200"},
        })
        raw_b64 = base64.b64encode(b"\x01\x02\x03\x04").decode("ascii")
        gated = [
            ("/api/restore", {"cmd": "0x10", "data_b64": raw_b64}),
            ("/api/write", {"cmd": "0x10", "data_b64": raw_b64}),
            ("/api/partial/send", {"mask": "3F", "partial_write": True}),
            ("/api/short", {"cmd": "0x12"}),
            ("/api/monitor", {"cmd": "0x12", "polls": 1}),
        ]
        for path, body in gated:
            status, res = self._req(path, "POST", body)
            self.assertEqual(status, 409, f"{path} should return 409 without confirm_write")
            self.assertEqual(res["error"], "confirmation_required")
            self.assertNotIn("hid", res["message"].lower())

    def test_capture_tap_import_analyse_and_replay(self):
        # 1. Tap a mock read
        status, rd = self._req("/api/read", "POST", {
            "cmd": "0x0f",
            "addr": "0x000f",
            "size": 64,
            "tap": "bench_read.jsonl",
        })
        self.assertEqual(status, 200)
        self.assertEqual(rd["tap_file"], "bench_read.jsonl")
        self.assertTrue((self.captures_dir / "bench_read.jsonl").is_file())

        # 2. Analyse the tapped capture
        status, analysed = self._req("/api/captures/analyse", "POST", {
            "name": "bench_read.jsonl",
        })
        self.assertEqual(status, 200)
        self.assertGreaterEqual(analysed["findings"]["n_tx"], 1)
        self.assertIn("15", [str(k) for k in analysed["findings"]["commands"]])

        # 3. Replay the capture and verify identical bytes
        self._req("/api/config", "POST", {
            "mode": "replay",
            "replay_file": "bench_read.jsonl",
        })
        status, replayed = self._req("/api/read", "POST", {
            "cmd": "0x0f",
            "addr": "0x000f",
            "size": 64,
        })
        self.assertEqual(status, 200)
        self.assertEqual(replayed["data_b64"], rd["data_b64"])

        # 4. Import raw §E hex frames
        status, imp = self._req("/api/captures/import", "POST", {
            "name": "manual.jsonl",
            "frames_text": (
                "# §E test\n"
                "tx 00 a5 8f 40 00 0f 00 00 00\n"
                "rx -\n"
                "rx 00 5a 8f 04 00 0f 00 f4 f1 01 02 03 04\n"
            ),
        })
        self.assertEqual(status, 200)
        self.assertEqual(imp["findings"]["n_tx"], 1)
        self.assertEqual(imp["findings"]["n_rx"], 1)
        self.assertEqual(imp["findings"]["n_empty"], 1)

    def test_path_traversal_is_rejected(self):
        status, err1 = self._req("/api/backups/..%2Fsecret.bin")
        self.assertEqual(status, 400)
        self.assertEqual(err1["error"], "invalid_name")

        status, err2 = self._req("/api/backup", "POST", {
            "cmd": "0x0f",
            "addr": 0,
            "size": 16,
            "name": "../escape.bin",
        })
        self.assertEqual(status, 400)
        self.assertEqual(err2["error"], "invalid_name")

        status, err3 = self._req("/api/captures/analyse", "POST", {
            "name": "/etc/passwd",
        })
        self.assertEqual(status, 400)
        self.assertEqual(err3["error"], "invalid_name")


if __name__ == "__main__":
    unittest.main(verbosity=2)
