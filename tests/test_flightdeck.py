#!/usr/bin/env python3
"""Offline integration tests for the unified VKB FlightDeck + Hardware Bench server.

    python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import base64
import importlib.util
import json
import pathlib
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from port.config import Config                                             # noqa: E402
from port.web import WebState                                              # noqa: E402


def _load_configurator():
    path = ROOT / "vkb-ac8-configurator.py"
    spec = importlib.util.spec_from_file_location("vkb_ac8_configurator", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


class UnifiedFlightDeckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cfg_mod = _load_configurator()

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        tmp_root = pathlib.Path(self._tmp.name)
        self.hw_state = WebState(
            Config(),
            mode="mock",
            captures_dir=tmp_root / "captures",
            backups_dir=tmp_root / "backups",
        )
        self.srv = self.cfg_mod.create_server("127.0.0.1", 0, hw_state=self.hw_state)
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"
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

    def test_flightdeck_root_includes_hardware_bench_tab_and_meta(self):
        status, html_bytes = self._req("/")
        self.assertEqual(status, 200)
        html = html_bytes.decode("utf-8")
        self.assertIn('id="tab-hw"', html)
        self.assertIn('id="hw-bench-wrap"', html)
        self.assertIn('/hardware?api=/api/hw', html)
        self.assertIn('id="tools-menu"', html)
        self.assertIn('popover', html)
        self.assertIn('id="modal-dialog"', html)
        self.assertIn('id="tuning-panel"', html)
        self.assertIn('role="tablist"', html)
        self.assertIn('id="arm-banner"', html)
        self.assertIn('/img/gladiator-dark.png', html)
        self.assertIn('/img/stecs-dark.png', html)

        for img_path in ("/img/gladiator-dark.png", "/img/stecs-dark.png"):
            st, raw = self._req(img_path)
            self.assertEqual(st, 200)
            self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"))

        status, meta = self._req("/api/meta")
        self.assertEqual(status, 200)
        self.assertIn("vkb-ac8-launch.sh", meta["launch_cmd"])

    def test_embedded_hardware_bench_html_and_prefix_api(self):
        status, hw_bytes = self._req("/hardware?api=/api/hw&embed=1&theme=dark")
        self.assertEqual(status, 200)
        hw_html = hw_bytes.decode("utf-8")
        self.assertIn('<dialog id="confirm-dialog"', hw_html)
        self.assertIn("API_BASE", hw_html)

        status, state = self._req("/api/hw/state")
        self.assertEqual(status, 200)
        self.assertEqual(state["mode"], "mock")

        status, preview = self._req("/api/hw/mask/preview", "POST", {
            "ng": False,
            "mask": "3F",
            "partial_write": True,
            "partial_cmd": "0x2a",
        })
        self.assertEqual(status, 200)
        self.assertTrue(preview["dry_run"]["frame_hex"].startswith("2a a5 5a 14 3f"))

    def test_embedded_backup_diff_and_hardware_write_gate(self):
        status, bk = self._req("/api/hw/backup", "POST", {
            "cmd": "0x0f",
            "addr": "0x0000",
            "size": 64,
            "name": "fd_slot.bin",
        })
        self.assertEqual(status, 200)
        self.assertEqual(bk["manifest"]["size"], 64)

        status, diff = self._req("/api/hw/diff", "POST", {
            "cmd": "0x0f",
            "addr": "0x0000",
            "name": "fd_slot.bin",
        })
        self.assertEqual(status, 200)
        self.assertTrue(diff["identical"])

        self._req("/api/hw/config", "POST", {
            "mode": "hardware",
            "cfg": {"vid": "0x231d", "pid": "0x0200"},
        })
        raw_b64 = base64.b64encode(b"\x01\x02\x03\x04").decode("ascii")
        status, err = self._req("/api/hw/restore", "POST", {
            "cmd": "0x10",
            "data_b64": raw_b64,
        })
        self.assertEqual(status, 409)
        self.assertEqual(err["error"], "confirmation_required")
        self.assertNotIn("hid", err["message"].lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
