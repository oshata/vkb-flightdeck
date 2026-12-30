#!/usr/bin/env python3
"""Offline integration tests for the unified VKB FlightDeck + Hardware Bench server.

    python3 -m unittest discover -s tests -v
"""
from __future__ import annotations

import base64
import importlib.util
import json
import os
import pathlib
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
os.environ.setdefault("VKB_FLIGHTDECK_NO_LIVE_HID", "1")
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
        self._orig_cfg = (
            self.cfg_mod.CONFIG_DIR,
            self.cfg_mod.CONFIG_PATH,
            self.cfg_mod.PROFILES_DIR,
            self.cfg_mod.PAUSE_PATH,
        )
        cfg_tmp = tmp_root / "config"
        cfg_tmp.mkdir(parents=True, exist_ok=True)
        self.cfg_mod.CONFIG_DIR = str(cfg_tmp)
        self.cfg_mod.CONFIG_PATH = str(cfg_tmp / "bindings.json")
        self.cfg_mod.PROFILES_DIR = str(cfg_tmp / "profiles")
        self.cfg_mod.PAUSE_PATH = str(cfg_tmp / "paused")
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
        (
            self.cfg_mod.CONFIG_DIR,
            self.cfg_mod.CONFIG_PATH,
            self.cfg_mod.PROFILES_DIR,
            self.cfg_mod.PAUSE_PATH,
        ) = self._orig_cfg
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
        self.assertIn('--sheet-dark', html)
        self.assertIn('--sheet-light', html)
        self.assertIn('id="opt-game"', html)
        self.assertIn('id="btn-game-preset"', html)
        self.assertIn('xbox-only-ctrl', html)
        for gid in ("ac8", "acz", "pw", "sws", "generic"):
            self.assertIn(f'value="{gid}"', html)
        for ctrl_id in (
            'id="tab-aux"', 'id="sheet-aux"', 'id="stecs-ext-deck"', 'id="unconfirmed-banner"',
            'id="opt-stick-model"', 'id="opt-throttle-model"', 'id="opt-aux-model"',
            'id="opt-invrud"', 'id="btn-quit"',
        ):
            self.assertIn(ctrl_id, html)
        self.assertIn('<option value="gladiator_scg_rh">Gladiator EVO (SCG Right)</option>', html)
        self.assertIn('<option value="stecs_mini">STECS Mini / Mini Plus</option>', html)
        self.assertIn('[Unconfirmed]', html)
        for model_id in (
            "gladiator_scg_rh", "gladiator_scg_lh", "ota_left_stick", "gunfighter_mcg",
            "gladiator_f14", "gunfighter_f14", "gladiator_kg12", "gunfighter_kg12",
            "stecs_mini", "stecs_max", "stecs_stg_lh", "stecs_stg_lh_max",
            "ota_left", "gnx_thq", "gnx_thq_ww2", "gnx_sem",
            "trudder", "gnx_sem_aux", "gnx_thq_aux", "gnx_thq_ww2_aux", "gnx_fsm_ga", "RUDDER_YAW",
        ):
            self.assertIn(model_id, html)

        status, diags = self._req("/api/diagrams")
        self.assertEqual(status, 200)
        new_keys = (
            "gladiator-lh", "gunfighter-mcg", "ota-lh",
            "stecs-stem", "stecs-atem", "stecs-stg-lh",
            "gnx-thq", "gnx-thq-ww2", "gnx-sem", "gnx-fsm-ga",
            "gladiator-f14", "gunfighter-f14", "gladiator-kg12", "gunfighter-kg12",
        )
        for k in new_keys:
            self.assertIn(k, diags)
            self.assertGreater(len(diags[k]), 0, f"{k} boxes should not be empty")

        for k in ("gladiator", "stecs") + new_keys:
            for suffix in (".png", "-dark.png"):
                st, raw = self._req(f"/img/{k}{suffix}")
                self.assertEqual(st, 200, f"/img/{k}{suffix}")
                self.assertTrue(raw.startswith(b"\x89PNG\r\n\x1a\n"))

        status, meta = self._req("/api/meta")
        self.assertEqual(status, 200)
        self.assertIn("vkb-ac8-launch.sh", meta["launch_cmd"])
        self.assertIn("appimage", meta)
        self.assertFalse(meta["appimage"])

    def test_data_dir_uses_xdg_when_appimage_set(self):
        old_app = os.environ.get("APPIMAGE")
        old_xdg = os.environ.get("XDG_DATA_HOME")
        try:
            os.environ["APPIMAGE"] = "/tmp/VKB-FlightDeck-x86_64.AppImage"
            os.environ["XDG_DATA_HOME"] = "/tmp/fd-xdg-test"
            self.assertEqual(self.cfg_mod._data_dir(), "/tmp/fd-xdg-test/vkb-flightdeck")
        finally:
            if old_app is None:
                os.environ.pop("APPIMAGE", None)
            else:
                os.environ["APPIMAGE"] = old_app
            if old_xdg is None:
                os.environ.pop("XDG_DATA_HOME", None)
            else:
                os.environ["XDG_DATA_HOME"] = old_xdg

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

    def test_web_zconfig_and_udev_endpoints_and_ui_controls(self):
        status, html_bytes = self._req("/")
        self.assertEqual(status, 200)
        html = html_bytes.decode("utf-8")
        for ctrl_id in (
            'id="detect-banner"', 'id="conflict-pill"', 'id="conflict-panel"',
            'id="btn-cal-start"', 'id="opt-autoswitch"', 'id="watchers-dialog"',
            'id="btn-watchers"', 'id="btn-tempo-macros"', 'id="tempo-macros-dialog"',
            'id="btn-kneeboard"', 'id="kneeboard-dialog"',
        ):
            self.assertIn(ctrl_id, html)
        for gid in ("dcs", "elite", "msfs", "wt", "il2"):
            self.assertIn(f'value="{gid}"', html)

        status, hw_bytes = self._req("/hardware?api=/api/hw&embed=1&theme=dark")
        self.assertEqual(status, 200)
        self.assertIn('id="zconfig-text"', hw_bytes.decode("utf-8"))

        status, udev = self._req("/api/hw/udev-rules")
        self.assertEqual(status, 200)
        self.assertEqual(udev["filename"], "70-vkb-flightdeck.rules")
        self.assertLess(udev["filename"], "73-seat-late.rules")
        self.assertIn('SUBSYSTEM=="hidraw"', udev["rules"])
        self.assertIn("231d", udev["rules"])

        _, before = self._req("/api/hw/state")
        try:
            ini = "[Common]\nReportID=8\nFeatureLen=65\nPartialWriteMask=0F\ncmd_Read=15\n"
            status, p0 = self._req("/api/hw/zconfig/parse", "POST", {"text": ini, "apply": False})
            self.assertEqual(status, 200)
            self.assertFalse(p0["applied"])
            self.assertEqual(p0["suggested_cfg"], {"report_id": 8, "feature_len": 65, "partial_mask": "0xf"})
            self.assertEqual(p0["commands"], {"cmd_Read": 15})

            status, p1 = self._req("/api/hw/zconfig/parse", "POST", {"text": ini, "apply": True})
            self.assertEqual(status, 200)
            self.assertTrue(p1["applied"])
            self.assertEqual(p1["state"]["cfg"]["report_id"], 8)
            self.assertEqual(p1["state"]["cfg"]["report_size"], 65)
            self.assertEqual(p1["state"]["cfg"]["partial_write_mask"], 0x0F)
        finally:
            self._req("/api/hw/config", "POST", {
                "mode": before["mode"],
                "cfg": {
                    "report_id": before["cfg"]["report_id"],
                    "report_size": before["cfg"]["report_size"],
                    "partial_write_mask": before["cfg"]["partial_write_mask"],
                },
            })

    def test_nvram_endpoint_and_experimental_labels(self):
        status, meta = self._req("/api/meta")
        self.assertEqual(status, 200)
        self.assertRegex(meta.get("build_id", ""), r"^[0-9a-f]{16}$")

        status, html_bytes = self._req("/")
        self.assertEqual(status, 200)
        root_html = html_bytes.decode("utf-8")
        self.assertIn("Hardware Bench [Experimental]", root_html)
        self.assertIn('rel="icon"', root_html)
        self.assertIn('src="/icon.png"', root_html)
        self.assertIn('id="btn-swap-sides"', root_html)
        self.assertIn('.sheet-wrap.both.swapped', root_html)

        status, png_bytes = self._req("/icon.png")
        self.assertEqual(status, 200)
        self.assertTrue(png_bytes.startswith(b"\x89PNG"))

        status, fav_bytes = self._req("/favicon.ico")
        self.assertEqual(status, 200)
        self.assertTrue(fav_bytes.startswith(b"\x89PNG"))

        status, svg_bytes = self._req("/icon.svg")
        self.assertEqual(status, 200)
        self.assertIn(b"<svg", svg_bytes)

        status, man = self._req("/manifest.webmanifest")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(man.decode("utf-8")).get("name"), "VKB FlightDeck")

        status, hw_bytes = self._req("/hardware?api=/api/hw&embed=1&theme=dark")
        self.assertEqual(status, 200)
        hw_html = hw_bytes.decode("utf-8")
        for label in (
            "Hardware (hidapi) [Experimental]",
            "Restore [Experimental]",
            "Send Partial Mask [Experimental]",
            "Write Block [Experimental]",
            "Send Short Cmd [Experimental]",
            "Inspect NVRAM [Experimental]",
            'id="btn-nvram-inspect"',
            'id="btn-guided-hw-check"',
            'id="btn-guided-read-profile"',
            'id="btn-guided-mock-demo"',
            'id="toggle-advanced-re"',
            'id="chk-show-all-hid"',
            'id="hw-cmd-warning"',
        ):
            self.assertIn(label, hw_html)

        blob = bytearray(0xC00)
        blob[0x00C] = 0x01
        blob[0x6C0] = 0x55
        blob[0x800] = 0xAA
        blob[0x9E0] = 0x77
        status, res = self._req("/api/hw/nvram/inspect", "POST", {
            "data_b64": base64.b64encode(bytes(blob)).decode("ascii"),
            "ng": True,
        })
        self.assertEqual(status, 200)
        self.assertTrue(res["experimental"])
        self.assertEqual(res["layout"], "nextgen_profile_3072")
        self.assertTrue(res["flags"]["bit0_active"])
        self.assertEqual([r["rel_offset"] for r in res["regions"]], ["0x6c0", "0x800", "0x9e0"])
        self.assertEqual([r["nonzero"] for r in res["regions"]], [1, 1, 1])

    def test_web_nvram_diff_and_hosas_curve_ui(self):
        status, html_bytes = self._req("/")
        self.assertEqual(status, 200)
        html = html_bytes.decode("utf-8")
        for needle in (
            'id="opt-curve-axis"', 'id="opt-sat"', 'id="btn-curve-reset"',
            'value="sc"', 'value="elite_hosas"', 'STRAFE_X', 'STRAFE_Y', 'STRAFE_Z',
        ):
            self.assertIn(needle, html)

        status, hw_bytes = self._req("/hardware?api=/api/hw&embed=1&theme=dark")
        self.assertEqual(status, 200)
        hw_html = hw_bytes.decode("utf-8")
        for needle in ('id="nvram-visual"', 'id="btn-nvram-diff"', 'id="nvram-diff-visual"'):
            self.assertIn(needle, hw_html)

        a = bytearray(0xC00)
        b = bytearray(0xC00)
        a[0x800:0x803] = bytes([(3 << 3) | 1, 2, 0x01])
        b[0x800:0x803] = bytes([(3 << 3) | 1, 5, 0x01])
        b[0x6C5] = 0x99
        status, res = self._req("/api/hw/nvram/diff", "POST", {
            "data_a_b64": base64.b64encode(bytes(a)).decode("ascii"),
            "data_b_b64": base64.b64encode(bytes(b)).decode("ascii"),
            "ng": True,
        })
        self.assertEqual(status, 200)
        self.assertFalse(res["identical"])
        self.assertEqual(res["diff_count"], 2)
        self.assertEqual(len(res["button_diffs"]), 1)
        self.assertEqual(res["button_diffs"][0]["status"], "changed")
        self.assertEqual(res["button_diffs"][0]["b"]["param"], 5)

    def test_profile_bundle_export_import_roundtrip_and_ui(self):
        import tempfile
        status, html_bytes = self._req("/")
        self.assertEqual(status, 200)
        html = html_bytes.decode("utf-8")
        for needle in (
            'id="btn-curve-points"', 'id="curve-editor-dialog"', 'id="curve-editor-svg"',
            'id="btn-bundle-export"', 'id="btn-bundle-import"', 'id="bundle-import-dialog"',
        ):
            self.assertIn(needle, html)

        orig_cdir, orig_cpath, orig_pdir = (
            self.cfg_mod.CONFIG_DIR,
            self.cfg_mod.CONFIG_PATH,
            self.cfg_mod.PROFILES_DIR,
        )
        with tempfile.TemporaryDirectory() as td:
            try:
                self.cfg_mod.CONFIG_DIR = td
                self.cfg_mod.CONFIG_PATH = os.path.join(td, "bindings.json")
                self.cfg_mod.PROFILES_DIR = os.path.join(td, "profiles")

                custom_cfg = json.loads(json.dumps(self.cfg_mod.DEFAULT_CONFIG))
                custom_cfg["axis_curves"] = {
                    "LX": {"deadzone": 0.05, "expo": 1.2, "saturation": 0.9, "points": [[0, 0], [0.5, 0.25], [1, 1]]},
                }
                self.cfg_mod.save_config(custom_cfg)
                self.cfg_mod.save_profile("alpha", custom_cfg)

                status, bundle = self._req("/api/bundle/export")
                self.assertEqual(status, 200)
                self.assertEqual(bundle["format"], "vkb-flightdeck-bundle")
                self.assertIn("alpha", bundle["profiles"])

                # Bad format rejected with 400
                st_bad, err_bad = self._req("/api/bundle/import", "POST", {"bundle": {"format": "wrong"}})
                self.assertEqual(st_bad, 400)
                self.assertIn("Invalid bundle", err_bad["error"])

                # Existing profile skipped when overwrite_profiles=False
                bundle_mod = json.loads(json.dumps(bundle))
                bundle_mod["profiles"]["beta"] = custom_cfg
                bundle_mod["profiles"]["alpha"]["settings"]["game"] = "dcs"
                bundle_mod["active_config"]["settings"]["game"] = "sc"
                st1, r1 = self._req("/api/bundle/import", "POST", {
                    "bundle": bundle_mod,
                    "apply_active": False,
                    "overwrite_profiles": False,
                })
                self.assertEqual(st1, 200)
                self.assertEqual(r1["imported_profiles"], ["beta"])
                self.assertEqual(r1["skipped_profiles"], ["alpha"])
                self.assertFalse(r1["applied_active"])
                self.assertEqual(self.cfg_mod.load_profile("alpha")["settings"]["game"], "ac8")

                # Overwrite + apply_active updates both
                st2, r2 = self._req("/api/bundle/import", "POST", {
                    "bundle": bundle_mod,
                    "apply_active": True,
                    "overwrite_profiles": True,
                })
                self.assertEqual(st2, 200)
                self.assertEqual(sorted(r2["imported_profiles"]), ["alpha", "beta"])
                self.assertTrue(r2["applied_active"])
                self.assertEqual(self.cfg_mod.load_profile("alpha")["settings"]["game"], "dcs")
                self.assertEqual(self.cfg_mod.load_config()["settings"]["game"], "sc")
                self.assertEqual(
                    self.cfg_mod.load_config()["axis_curves"]["LX"]["points"],
                    [[0, 0], [0.5, 0.25], [1, 1]],
                )
            finally:
                self.cfg_mod.CONFIG_DIR = orig_cdir
                self.cfg_mod.CONFIG_PATH = orig_cpath
                self.cfg_mod.PROFILES_DIR = orig_pdir

    def test_ui_polish_regressions(self):
        status, root_bytes = self._req("/")
        self.assertEqual(status, 200)
        root_html = root_bytes.decode("utf-8")
        for needle in (
            "anchor-name: --tools-btn",
            "position-anchor: --tools-btn",
            "position-area:",
            'closedby="any"',
            "--dlg-w",
        ):
            self.assertIn(needle, root_html)

        status, hw_bytes = self._req("/hardware")
        self.assertEqual(status, 200)
        hw_html = hw_bytes.decode("utf-8")
        for needle in (
            "::file-selector-button",
            "body.embedded .topbar-inner",
            'closedby="any"',
        ):
            self.assertIn(needle, hw_html)

    def test_detents_and_mode_dial_ui_elements(self):
        status, root_bytes = self._req("/")
        self.assertEqual(status, 200)
        root_html = root_bytes.decode("utf-8")
        for needle in (
            'id="detents-dialog"',
            'id="mode-dial-dialog"',
            'id="roller-encoders-dialog"',
            'id="btn-detents"',
            'id="btn-mode-dial"',
            'id="btn-roller-encoders"',
            'id="btn-tuning-encoders"',
            'id="detents-live-needle"',
            'id="btn-bar-detents"',
            'id="btn-bar-mode-dial"',
            "STEP_WHEEL",
            "WHEEL_UP",
        ):
            self.assertIn(needle, root_html)

    def test_v031_ui_elements(self):
        status, root_bytes = self._req("/")
        self.assertEqual(status, 200)
        root_html = root_bytes.decode("utf-8")
        for needle in (
            'value="hotas"',
            'id="opt-split-mode"',
            'id="opt-split-right-role"',
            'id="opt-osd"',
            'id="opt-audio-cues"',
            'id="gladiator-base-dialog"',
            'id="btn-gladiator-base"',
            'id="btn-tuning-gladiator"',
            "TOGGLE_A1_MODE",
        ):
            self.assertIn(needle, root_html)
        status_hw, hw_bytes = self._req("/hardware")
        self.assertEqual(status_hw, 200)
        hw_html = hw_bytes.decode("utf-8")
        for needle in ("encoders_pov_ng", "logical_buttons_ng", "profile_stats"):
            self.assertIn(needle, hw_html)

    def test_v032_endpoints_and_ui(self):
        # Diagnostics endpoint
        st_d, diag = self._req("/api/diagnostics")
        self.assertEqual(st_d, 200)
        self.assertIsInstance(diag.get("checks"), list)
        self.assertIn("summary", diag)
        check_ids = {c["id"] for c in diag["checks"]}
        self.assertIn("steam_input", check_ids)
        self.assertIn("udev_rule", check_ids)

        # Sim exporter endpoints
        for target, expect in (
            ("elite", b"RollAxisRaw"),
            ("starcitizen", b"<ActionMaps"),
            ("dcs", b"axisDiffs"),
        ):
            st_e, body = self._req(f"/api/export/sim?target={target}")
            self.assertEqual(st_e, 200)
            self.assertIn(expect, body)
        st_bad, _ = self._req("/api/export/sim?target=invalid_sim")
        self.assertEqual(st_bad, 400)

        # RAM-only RGB LED preview & mock send endpoints
        st_p, prev = self._req(
            "/api/hw/led/preview",
            method="POST",
            body={"led_id": 10, "r1": 7, "g1": 0, "b1": 0, "led_mode": "constant"},
        )
        self.assertEqual(st_p, 200)
        self.assertTrue(prev["ram_only"])
        self.assertTrue(prev["experimental"])
        self.assertEqual(prev["count"], 1)
        self.assertIn("a5 0a", prev["frame_hex"])

        st_s, sent = self._req(
            "/api/hw/led/send",
            method="POST",
            body={"led_id": 10, "r1": 0, "g1": 7, "b1": 0, "led_mode": "slow_blink"},
        )
        self.assertEqual(st_s, 200)
        self.assertTrue(sent["ram_only"])
        self.assertEqual(sent["count"], 1)

        # UI elements
        st_r, root_bytes = self._req("/")
        self.assertEqual(st_r, 200)
        root_html = root_bytes.decode("utf-8")
        for needle in (
            'id="tester-dialog"',
            'id="sim-export-dialog"',
            'id="btn-tester"',
            'id="btn-bar-tester"',
            'id="btn-sim-export"',
            'id="glad-cycle-mouse"',
            'id="glad-mouse-speed"',
            "MOUSE_X",
            "MOUSE_Y",
            "MOUSE_LEFT",
        ):
            self.assertIn(needle, root_html)
        st_hw, hw_bytes = self._req("/hardware")
        self.assertEqual(st_hw, 200)
        hw_html = hw_bytes.decode("utf-8")
        for needle in ("led-preview-btn", "led-send-btn", "led-id", "led-mode"):
            self.assertIn(needle, hw_html)

    def test_v032_plus_endpoints_and_ui(self):
        import base64
        import io
        import struct

        # /api/meta version
        st_m, meta = self._req("/api/meta")
        self.assertEqual(st_m, 200)
        self.assertEqual(meta["version"], self.cfg_mod.APP_VERSION)

        # Semver + update checker (mocked opener, no live network)
        self.assertGreater(self.cfg_mod._parse_semver("v0.3.3"), self.cfg_mod._parse_semver("0.3.2"))
        self.assertEqual(self.cfg_mod._parse_semver("v0.3.2"), self.cfg_mod._parse_semver("0.3.2"))

        class _FakeResp(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *a): pass

        class _FakeOpener:
            def open(self, req, timeout=5):
                return _FakeResp(json.dumps({"tag_name": "v0.4.0", "html_url": "https://example.invalid/r"}).encode())

        upd = self.cfg_mod.check_github_update("0.3.2", opener=_FakeOpener())
        self.assertTrue(upd["ok"])
        self.assertTrue(upd["update_available"])
        self.assertEqual(upd["latest_tag"], "v0.4.0")

        # /api/setup/status
        st_st, setup = self._req("/api/setup/status")
        self.assertEqual(st_st, 200)
        self.assertEqual(setup["version"], self.cfg_mod.APP_VERSION)
        self.assertIn("udev_command", setup)

        # Share encode/decode round-trip
        sample_cfg = {
            "settings": {"game": "dcs", "output_mode": "hotas"},
            "stick": {"buttons": {"1": "A"}, "axes": {"ABS_X": "LX"}, "hat": "DPAD"},
            "throttle": {"buttons": {"1": "HIGH_G"}, "axes": {"ABS_X": "THROTTLE"}, "hat": "DPAD"},
        }
        st_en, enc = self._req("/api/share/encode", method="POST", body={"config": sample_cfg})
        self.assertEqual(st_en, 200)
        self.assertTrue(enc["code"].startswith("VKB1:"))
        st_de, dec = self._req("/api/share/decode", method="POST", body={"code": enc["code"]})
        self.assertEqual(st_de, 200)
        self.assertEqual(dec["config"]["settings"]["game"], "dcs")
        st_bad, _ = self._req("/api/share/decode", method="POST", body={"code": "BAD:123"})
        self.assertEqual(st_bad, 400)

        # /api/kneeboard.svg
        st_kb, svg_bytes = self._req("/api/kneeboard.svg")
        self.assertEqual(st_kb, 200)
        self.assertIn(b"<svg", svg_bytes)
        self.assertIn(b"VKB FlightDeck Kneeboard", svg_bytes)

        # /api/hw/captures/import-pcap (minimal synthetic USBPcap classic PCAP)
        setup_hdr = struct.pack("<BBHHH", 0x21, 0x09, 0x0359, 0, 16)
        payload = bytes([0x59, 0xA5, 0x0F, 0x00, 0x00, 0x00, 0x00, 0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08])
        usbpcap_hdr = bytearray(28)
        struct.pack_into("<H", usbpcap_hdr, 0, 28)
        struct.pack_into("<Q", usbpcap_hdr, 2, 1001)
        usbpcap_hdr[22] = 2  # control
        usbpcap_hdr[27] = 0  # setup stage
        pkt = bytes(usbpcap_hdr) + setup_hdr + payload
        pcap = struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 249)
        pcap += struct.pack("<IIII", 1, 500, len(pkt), len(pkt)) + pkt
        st_pc, pc_res = self._req(
            "/api/hw/captures/import-pcap",
            method="POST",
            body={"name": "test_write.pcap", "data_b64": base64.b64encode(pcap).decode()},
        )
        self.assertEqual(st_pc, 200)
        self.assertEqual(pc_res["extracted_count"], 1)
        self.assertIn("write_assessment", pc_res)

        # UI element checks
        st_r, root_bytes = self._req("/")
        self.assertEqual(st_r, 200)
        root_html = root_bytes.decode("utf-8")
        for needle in (
            'id="share-code-dialog"',
            'id="setup-dialog"',
            'id="btn-share-code"',
            'id="btn-setup-updates"',
            'id="btn-kneeboard-svg"',
            'id="btn-kneeboard-png"',
            'id="opt-reactive-leds"',
            'id="opt-opentrack"',
            'id="opt-trim-step"',
            'id="curve-live-dot"',
            'id="tester-trim-readout"',
            "TRIM_PITCH_UP",
            "TRIM_RESET",
        ):
            self.assertIn(needle, root_html)
        st_hw, hw_bytes = self._req("/hardware")
        self.assertEqual(st_hw, 200)
        hw_html = hw_bytes.decode("utf-8")
        self.assertIn('id="imp-pcap-file"', hw_html)
        self.assertIn('id="imp-pcap-btn"', hw_html)

    def test_v033_hud_palette_macros_steam_and_smoke_ui(self):
        # /hud route
        st_h, hud_bytes = self._req("/hud")
        self.assertEqual(st_h, 200)
        hud_html = hud_bytes.decode("utf-8")
        for needle in ("hud-stick-dot", "hud-thr-fill", "hud-trim-p", "hud-detents", "hud-btns"):
            self.assertIn(needle, hud_html)

        # /api/steam/discover
        st_sd, sd = self._req("/api/steam/discover")
        self.assertEqual(st_sd, 200)
        self.assertIn("steam_libraries", sd)
        self.assertIn("installed_sims", sd)
        self.assertIn("export_dirs", sd)

        # /api/export/sim/save (direct save with .bak)
        with tempfile.TemporaryDirectory() as td:
            st_sv1, r1 = self._req("/api/export/sim/save", method="POST", body={"target": "elite", "dest_dir": td})
            self.assertEqual(st_sv1, 200)
            self.assertTrue(pathlib.Path(r1["path"]).is_file())
            self.assertEqual(r1["backup_path"], "")
            st_sv2, r2 = self._req("/api/export/sim/save", method="POST", body={"target": "elite", "dest_dir": td})
            self.assertEqual(st_sv2, 200)
            self.assertTrue(r2["backup_path"] and pathlib.Path(r2["backup_path"]).is_file())

        # New UI markers
        st_r, root_bytes = self._req("/")
        self.assertEqual(st_r, 200)
        root_html = root_bytes.decode("utf-8")
        for needle in (
            'id="led-palette-dialog"',
            'id="btn-led-palette"',
            'id="btn-menu-led-palette"',
            'id="btn-open-hud"',
            'id="btn-tester-open-hud"',
            'id="macro-steps-editor"',
            'id="btn-macro-step-add"',
            'id="btn-macro-record"',
            'id="btn-watchers-scan"',
            'id="sim-export-dest"',
            'id="sim-export-save-direct"',
        ):
            self.assertIn(needle, root_html)

        # --smoke-ui CLI check
        self.assertEqual(self.cfg_mod.main(["--smoke-ui"]), 0)

    def test_profile_diff_engine_and_api(self):
        from port.share import diff_configs

        a = {"settings": {"game": "ac8", "expo": 1.25}, "stick": {"buttons": {"1": "A"}, "axes": {"ABS_X": "LX"}, "hat": "DPAD"}}
        b = {"settings": {"game": "dcs", "expo": 1.25}, "stick": {"buttons": {"1": "A", "2": "SHIFT"}, "axes": {"ABS_X": "LX"}, "hat": "DPAD"}}
        self.assertTrue(diff_configs(a, a)["identical"])
        res = diff_configs(a, b)
        self.assertFalse(res["identical"])
        keys = {(c["section"], c["key"]) for c in res["changes"]}
        self.assertIn(("settings", "game"), keys)
        self.assertIn(("stick.buttons", "2"), keys)

        st, api_res = self._req(
            "/api/profiles/diff",
            method="POST",
            body={"left": "__saved__", "right": "__active__", "current_config": b},
        )
        self.assertEqual(st, 200)
        self.assertGreater(api_res["change_count"], 0)

    def test_v033_final_endpoints_and_ui(self):
        # /api/quick-setting
        st_q, q_ok = self._req("/api/quick-setting", method="POST", body={"key": "output_mode", "value": "hotas"})
        self.assertEqual(st_q, 200)
        self.assertEqual(q_ok["value"], "hotas")
        st_g, g_ok = self._req("/api/quick-setting", method="POST", body={"key": "grab", "value": True})
        self.assertEqual(st_g, 200)
        self.assertTrue(g_ok["value"])
        st_t, t_ok = self._req("/api/quick-setting", method="POST", body={"key": "audio_theme", "value": "scifi"})
        self.assertEqual(st_t, 200)
        self.assertEqual(t_ok["value"], "scifi")
        st_bad, _ = self._req("/api/quick-setting", method="POST", body={"key": "output_mode", "value": "invalid"})
        self.assertEqual(st_bad, 400)
        st_bad2, _ = self._req("/api/quick-setting", method="POST", body={"key": "unknown", "value": 1})
        self.assertEqual(st_bad2, 400)

        # /api/audio/test (dry_run=True)
        st_a, a_res = self._req("/api/audio/test", method="POST", body={"kind": "dial", "theme": "scifi", "dry_run": True})
        self.assertEqual(st_a, 200)
        self.assertTrue(a_res["ok"])
        self.assertTrue(pathlib.Path(a_res["path"]).is_file())

        # UI elements
        st_r, root_bytes = self._req("/")
        self.assertEqual(st_r, 200)
        root_html = root_bytes.decode("utf-8")
        for needle in (
            'id="btn-undo"',
            'id="btn-redo"',
            'id="profile-diff-dialog"',
            'id="btn-profile-diff"',
            'id="axis-bands-dialog"',
            'id="btn-axis-bands"',
            'id="audio-cues-dialog"',
            'id="btn-audio-cues"',
            'id="opt-curve-preset"',
            'id="opt-neg-expo"',
            'id="curve-neg-path"',
            'id="opt-audio-theme"',
            "RAMP_1_INC",
            "RAMP_2_RESET",
        ):
            self.assertIn(needle, root_html)

    def test_v034_modular_ui_wizard_telemetry_and_smoke(self):
        self.assertTrue(self.cfg_mod.APP_VERSION.startswith("0.3."))
        for fn in ("configurator.html", "configurator.css"):
            self.assertTrue((ROOT / "ui" / fn).is_file(), f"Missing ui/{fn}")
        for js_fn in (
            "01-catalog.js",
            "02-state-diagrams.js",
            "03-tuning-views.js",
            "04-stecs-gladiator.js",
            "05-tools-modals.js",
            "06-telemetry-init.js",
        ):
            self.assertTrue((ROOT / "ui" / "js" / js_fn).is_file(), f"Missing ui/js/{js_fn}")
        self.assertFalse((ROOT / "ui" / "configurator.js").exists())

        st_lua, lua_bytes = self._req("/api/sim-telemetry/dcs-lua")
        self.assertEqual(st_lua, 200)
        self.assertIn(b"LuaExportAfterNextFrame", lua_bytes)

        st_r, root_bytes = self._req("/")
        self.assertEqual(st_r, 200)
        root_html = root_bytes.decode("utf-8")
        for needle in (
            'id="wizard-dialog"',
            'id="btn-wizard"',
            'id="btn-wizard-pill"',
            'id="opt-sim-telemetry"',
            'id="btn-dcs-export-lua"',
            'id="profiler-hz"',
            'id="profiler-sparkline"',
            'id="tester-profiler-line"',
            "sim_caution",
        ):
            self.assertIn(needle, root_html)

        st_h, hud_bytes = self._req("/hud")
        self.assertEqual(st_h, 200)
        self.assertIn(b"hud-annunciators", hud_bytes)
        self.assertEqual(self.cfg_mod.main(["--smoke-ui"]), 0)

    def test_update_appimage_script_dry_run(self):
        import subprocess
        for doc in ("CHANGELOG.md", "CONTRIBUTING.md", "docs/hardware_shakeout.md"):
            self.assertTrue((ROOT / doc).is_file(), f"Missing {doc}")
        proc = subprocess.run(
            ["bash", str(ROOT / "scripts" / "update-appimage.sh"), "--dry-run", "--dest", "/tmp/test-fd.AppImage"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("https://github.com/oshata/vkb-flightdeck/releases/latest/download/VKB-FlightDeck-x86_64.AppImage", proc.stdout)
        self.assertIn("/tmp/test-fd.AppImage", proc.stdout)


class _FakeTm:
    def __init__(self) -> None:
        self.buttons = 0
        self.hat_x = 0
        self.hat_y = 0
        self.x = 128
        self.y = 128
        self.rz = 128
        self.throttle = 128
        self.sends = 0

    def send(self) -> None:
        self.sends += 1


class _FakeUi:
    def __init__(self) -> None:
        self.events = []

    def write(self, etype: int, code: int, value: int) -> None:
        self.events.append((etype, code, value))

    def syn(self) -> None:
        pass


class _FakeEv:
    def __init__(self, etype: int, code: int, value: int) -> None:
        self.type = etype
        self.code = code
        self.value = value


class HotasBridgeModeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        path = ROOT / "vkb-ac8-hotas.py"
        spec = importlib.util.spec_from_file_location("vkb_ac8_hotas", path)
        mod = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(mod)
        cls.hotas_mod = mod

    def _make_bridge(self, *, tm_mode: bool = True):
        b = object.__new__(self.hotas_mod.AC8HotasBridge)
        b.stick = None
        b.throttle = None
        b.aux = None
        b.tm = _FakeTm() if tm_mode else None
        b.ui = None if tm_mode else _FakeUi()
        b.kb = None
        b.paused = False
        b.debug = False
        b.shift_held = False
        b.high_g_held = False
        b.lt_btn_held = False
        b.rt_btn_held = False
        b.twist_calibrated_center = False
        b.stick_ly_norm = 0.0
        b.throttle_x = 0
        b.throttle_y = 0
        b.throttle_axes = {}
        b.ts = 0
        b.last_device = None
        b.last_button = None
        slots = ("stick", "throttle", "aux")
        b.held_btns = {s: [] for s in slots}
        b.held_hat = {s: [] for s in slots}
        b.axis_ranges = {s: {} for s in slots}
        b.axis_baseline = {s: {} for s in slots}
        b.axes_active = {s: {} for s in slots}
        b.axes_raw = {s: {} for s in slots}
        b.config = json.loads(json.dumps(self.hotas_mod.DEFAULT_CONFIG))
        b.output_mode = "thrustmaster" if tm_mode else "xbox"
        b._suppress_side_effects = True
        b.xbox_out = {
            "lx": 0, "ly": 0, "rx": 0, "ry": 0, "lt": 0, "rt": 0,
            "buttons": [], "dpad": [0, 0],
        }
        return b

    def test_shift_and_buttons_and_hat_work_in_thrustmaster_mode(self):
        b = self._make_bridge(tm_mode=True)

        b.apply_action("SHIFT", 1)
        self.assertTrue(b.shift_held)
        b.apply_action("SHIFT", 0)
        self.assertFalse(b.shift_held)

        b.apply_action("A", 1)
        self.assertEqual(b.tm.buttons & 1, 1)
        self.assertIn("B1", b.xbox_out["buttons"])

        b.apply_action("HIGH_G", 1)
        self.assertEqual(b.tm.buttons & (1 << 11), 1 << 11)
        self.assertIn("B12", b.xbox_out["buttons"])

        b.apply_action("A", 0)
        b.apply_action("HIGH_G", 0)
        self.assertEqual(b.tm.buttons, 0)
        self.assertEqual(b.xbox_out["buttons"], [])

        b.apply_action("DPAD_UP", 1)
        self.assertEqual(b.tm.hat_y, -1)
        self.assertEqual(b.xbox_out["dpad"], [0, -1])

    def test_classify_vkb_device_full_lineup(self):
        fn = self.hotas_mod.classify_vkb_device
        vkb = self.hotas_mod.VKB_VENDOR
        self.assertIsNone(fn(0x046D, 0xC215, "Logitech Extreme 3D"))
        self.assertEqual(fn(vkb, 0x0116, "VKBsim Gunfighter Modern Combat Pro"), "stick")
        self.assertEqual(fn(vkb, 0x0201, "VKBsim Gladiator EVO L", have_stick=True), "throttle")
        self.assertEqual(fn(vkb, 0x0201, "VKBsim Gladiator EVO OT L", have_stick=False), "throttle")
        self.assertEqual(fn(vkb, 0x012B, "VKBsim STECS Standard"), "throttle")
        self.assertEqual(fn(vkb, 0x0130, "VKBsim GNX THQ"), "throttle")
        self.assertEqual(fn(vkb, 0x0131, "VKBsim GNX SEM", have_throttle=True), "aux")
        self.assertEqual(fn(vkb, 0x011E, "VKBsim T-Rudder"), "aux")

    def test_15bit_axis_scaling_and_single_lever_throttle(self):
        ecodes = self.hotas_mod.ecodes
        b = self._make_bridge(tm_mode=False)
        b.axis_ranges["stick"]["ABS_X"] = (0, 32767)
        b.axis_ranges["throttle"]["ABS_X"] = (0, 65535)
        b.config["throttle"]["axes"] = {"ABS_X": "THROTTLE"}

        b.handle_device_event("stick", _FakeEv(ecodes.EV_ABS, ecodes.ABS_X, 32767))
        self.assertEqual(b.xbox_out["lx"], 32767)
        b.handle_device_event("stick", _FakeEv(ecodes.EV_ABS, ecodes.ABS_X, 16384))
        self.assertEqual(b.xbox_out["lx"], 0)

        b.handle_device_event("throttle", _FakeEv(ecodes.EV_ABS, ecodes.ABS_X, 65535))
        self.assertEqual(b.xbox_out["rt"], 255)
        self.assertEqual(b.xbox_out["lt"], 0)

    def test_rudder_yaw_on_aux_slot_xbox_and_thrustmaster(self):
        ecodes = self.hotas_mod.ecodes
        b_tm = self._make_bridge(tm_mode=True)
        b_tm.axis_ranges["aux"]["ABS_Z"] = (0, 4095)
        b_tm.handle_device_event("aux", _FakeEv(ecodes.EV_ABS, ecodes.ABS_Z, 4095))
        self.assertEqual(b_tm.tm.rz, 255)
        b_tm.config["settings"]["invert_rudder"] = True
        b_tm.handle_device_event("aux", _FakeEv(ecodes.EV_ABS, ecodes.ABS_Z, 4095))
        self.assertEqual(b_tm.tm.rz, 0)

        b_xb = self._make_bridge(tm_mode=False)
        b_xb.axis_ranges["aux"]["ABS_Z"] = (0, 4095)
        b_xb.handle_device_event("aux", _FakeEv(ecodes.EV_ABS, ecodes.ABS_Z, 0))
        self.assertIn("LB", b_xb.xbox_out["buttons"])
        self.assertNotIn("RB", b_xb.xbox_out["buttons"])
        b_xb.config["settings"]["invert_rudder"] = True
        b_xb.handle_device_event("aux", _FakeEv(ecodes.EV_ABS, ecodes.ABS_Z, 0))
        self.assertIn("RB", b_xb.xbox_out["buttons"])
        self.assertNotIn("LB", b_xb.xbox_out["buttons"])

    def test_detect_vkb_model_all_families(self):
        vkb = self.hotas_mod.VKB_VENDOR
        det_h = self.hotas_mod.detect_vkb_model
        # Verify configurator exposes identical model detection
        import importlib.util
        spec = importlib.util.spec_from_file_location("vkb_cfg_det", ROOT / "vkb-ac8-configurator.py")
        cfg_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cfg_mod)
        det_c = cfg_mod.detect_vkb_model

        cases = [
            (0x0200, "VKB-Sim Gladiator EVO R", "stick", "gladiator_scg_rh"),
            (0x0201, "VKB-Sim Gladiator EVO L", "throttle", "gladiator_scg_lh"),
            (0x0201, "VKB-Sim Gladiator EVO OT L", "stick", "ota_left_stick"),
            (0x0201, "VKB-Sim Gladiator EVO OT L", "throttle", "ota_left"),
            (0x0116, "VKBsim Gunfighter Modern Combat Pro", "stick", "gunfighter_mcg"),
            (0x0200, "VKBsim Gladiator F-14 Combat", "stick", "gladiator_f14"),
            (0x0116, "VKBsim Gunfighter F-14 Tomcat", "stick", "gunfighter_f14"),
            (0x0200, "VKBsim Gladiator WWII KG12", "stick", "gladiator_kg12"),
            (0x0116, "VKBsim Gunfighter WWII KG12", "stick", "gunfighter_kg12"),
            (0x012B, "VKBsim STECS Mini Plus", "throttle", "stecs_mini"),
            (0x012B, "VKBsim STECS Standard + STEM", "throttle", "stecs_max"),
            (0x012C, "VKBsim STECS Space Throttle Grip", "throttle", "stecs_stg_lh"),
            (0x0130, "VKBsim GNX THQ", "throttle", "gnx_thq"),
            (0x0130, "VKBsim GNX THQ WWII", "aux", "gnx_thq_ww2_aux"),
            (0x0131, "VKBsim GNX SEM", "aux", "gnx_sem_aux"),
            (0x0132, "VKBsim GNX FSM-GA", "aux", "gnx_fsm_ga"),
            (0x011E, "VKBsim T-Rudder", "aux", "trudder"),
        ]
        for pid, name, slot, expected in cases:
            self.assertEqual(det_h(pid, name, slot), expected, f"hotas mismatch for {name}")
            self.assertEqual(det_c(pid, name, slot), expected, f"cfg mismatch for {name}")

    def test_asymmetric_axis_calibration(self):
        ecodes = self.hotas_mod.ecodes
        b = self._make_bridge(tm_mode=False)
        b.axis_ranges["stick"]["ABS_X"] = (0, 4095)
        b.axis_ranges["throttle"]["ABS_X"] = (0, 4095)
        b.config["throttle"]["axes"] = {"ABS_X": "THROTTLE"}
        b.config["axis_cal"] = {
            "stick": {"ABS_X": {"min": 200, "max": 3800, "center": 2200}},
            "throttle": {"ABS_X": {"min": 500, "max": 3500}},
        }

        b.handle_device_event("stick", _FakeEv(ecodes.EV_ABS, ecodes.ABS_X, 2200))
        self.assertEqual(b.xbox_out["lx"], 0)
        b.handle_device_event("stick", _FakeEv(ecodes.EV_ABS, ecodes.ABS_X, 3800))
        self.assertEqual(b.xbox_out["lx"], 32767)
        b.handle_device_event("stick", _FakeEv(ecodes.EV_ABS, ecodes.ABS_X, 200))
        self.assertEqual(b.xbox_out["lx"], -32767)

        b.handle_device_event("throttle", _FakeEv(ecodes.EV_ABS, ecodes.ABS_X, 3500))
        self.assertEqual(b.xbox_out["rt"], 255)
        b.handle_device_event("throttle", _FakeEv(ecodes.EV_ABS, ecodes.ABS_X, 500))
        self.assertEqual(b.xbox_out["rt"], 0)

    def test_match_game_watcher(self):
        fn = self.hotas_mod.match_game_watcher
        cmds = ["/usr/bin/python3", "Z:\\Steam\\AceCombatZero.exe -fullscreen"]
        watchers = {"AceCombat8": "", "AceCombatZero": "ac-zero"}
        self.assertEqual(fn(cmds, watchers), ("AceCombatZero", "ac-zero"))
        self.assertIsNone(fn(["/usr/bin/bash"], watchers))
        self.assertIsNone(fn(cmds, {"AceCombat8": ""}))

    def test_zconfig_parser_and_udev_rules(self):
        from port.zconfig import parse_zconfig_ini, udev_rules_text
        ini = (
            "[Common]\n"
            "ReportID=0x08\n"
            "FeatureLen=65\n"
            "PartialWrite=1\n"
            "PartialWriteMask=3F\n"
            "[Commands]\n"
            "cmd_Test=12\n"
        )
        res = parse_zconfig_ini(ini)
        self.assertEqual(res["report_ids"], {"Common.ReportID": 8})
        self.assertEqual(res["feature_lens"], {"Common.FeatureLen": 65})
        self.assertEqual(res["partial_write"], {"Common.PartialWrite": "1"})
        self.assertEqual(res["partial_masks"], {"Common.PartialWriteMask": "3F"})
        self.assertEqual(res["commands"], {"cmd_Test": 12})
        self.assertEqual(res["suggested_cfg"], {"report_id": 8, "feature_len": 65, "partial_mask": "0x3f"})
        rules = udev_rules_text()
        self.assertIn("231d", rules)
        self.assertIn("007e", rules)

    def test_nvram_rc4_and_inspect_classic_and_ng(self):
        from port.nvram import inspect_nvram, rc4_crypt

        ct = rc4_crypt(b"Plaintext", b"Key")
        self.assertEqual(ct.hex().upper(), "BBF316E8D940AF0AD3")
        self.assertEqual(rc4_crypt(ct, b"Key"), b"Plaintext")

        classic = bytearray(0x400)
        classic[0x002] = 0x42
        classic[0x00B] = 0x03
        classic[0x01D] = 0x02
        classic[0x330 + 2] = 0x07
        enc = rc4_crypt(bytes(classic), b"CPUIDKEY12345678")
        dec = inspect_nvram(enc, ng=False, rc4_key=b"CPUIDKEY12345678")
        self.assertTrue(dec["experimental"])
        self.assertTrue(dec["rc4_applied"])
        self.assertEqual(dec["layout"], "classic_1024")
        self.assertEqual(dec["flags"]["compat_sig_0x002"], 0x42)
        self.assertEqual(dec["flags"]["active_profile_0x01d"], 2)
        self.assertEqual(len(dec["axes_classic"]), 8)
        self.assertEqual(dec["axes_classic"][0]["sensor_type"], 7)

    def test_cli_inspect_nvram_subcommand(self):
        import contextlib, io, tempfile
        from port.cli import main as cli_main

        blob = bytearray(0xC00)
        blob[0x6C0] = 0x11
        with tempfile.NamedTemporaryFile(suffix=".bin") as tf:
            tf.write(blob)
            tf.flush()
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli_main(["--ng", "inspect-nvram", tf.name, "--json"])
            self.assertEqual(rc, 0)
            out = json.loads(buf.getvalue())
            self.assertEqual(out["layout"], "nextgen_profile_3072")
            self.assertEqual(out["regions"][0]["nonzero"], 1)

    def test_nvram_ng_physical_buttons_and_booleans(self):
        from port.nvram import inspect_nvram

        blob = bytearray(0xC00)
        blob[0x2B9] = 0x06
        blob[0x2BB] = 0x01
        blob[0x800:0x803] = bytes([(3 << 3) | 3, 5, 0x01])
        blob[0x803:0x806] = bytes([(4 << 3) | 0, 9, 0x02])
        blob[0x470 + 3] = 4
        blob[0x470 + 5] = 0x42
        blob[0x470 + 6] = 0x18

        res = inspect_nvram(bytes(blob), ng=True)
        self.assertTrue(res["shift_header_ng"]["enabled"])
        self.assertEqual(res["shift_header_ng"]["base_btn"], 4)
        self.assertEqual(len(res["buttons_ng"]), 2)
        self.assertEqual(res["buttons_ng"][0]["phys_btn"], 1)
        self.assertEqual(res["buttons_ng"][0]["opcode"], 3)
        self.assertEqual(res["buttons_ng"][0]["param"], 5)
        self.assertTrue(res["buttons_ng"][1]["two_slot"])
        self.assertEqual(len(res["booleans_ng"]), 1)
        self.assertEqual(res["booleans_ng"][0]["target_btn"], 5)
        self.assertTrue(res["booleans_ng"][0]["virtual_layer"])
        self.assertEqual(res["booleans_ng"][0]["span"], 3)

    def test_tempo_short_vs_long_and_macros(self):
        ecodes = self.hotas_mod.ecodes
        b = self._make_bridge(tm_mode=True)
        b.config["settings"]["tempo_ms"] = 300
        b.config["tempo"] = {"stick": {"1": {"short": "A", "long": "HIGH_G"}}}
        b.config["macros"] = {"salvo": {"steps": [
            {"action": "X", "hold_ms": 20, "delay_ms": 30},
            {"action": "B", "hold_ms": 20, "delay_ms": 30},
        ]}}

        # Short tap: press at 10.0, release at 10.10 (<300ms) -> fires A then auto-releases at 10.17
        b.handle_device_event("stick", _FakeEv(ecodes.EV_KEY, ecodes.BTN_JOYSTICK, 1), now=10.0)
        self.assertEqual(b.tm.buttons, 0)
        b.handle_device_event("stick", _FakeEv(ecodes.EV_KEY, ecodes.BTN_JOYSTICK, 0), now=10.10)
        self.assertTrue(b.tm.buttons & (1 << 0))
        b.tick_timers(now=10.18)
        self.assertEqual(b.tm.buttons, 0)

        # Long hold: press at 20.0, tick at 20.35 (>=300ms) -> HIGH_G bit 11 active until button-up
        b.handle_device_event("stick", _FakeEv(ecodes.EV_KEY, ecodes.BTN_JOYSTICK, 1), now=20.0)
        b.tick_timers(now=20.35)
        self.assertTrue(b.tm.buttons & (1 << 11))
        b.handle_device_event("stick", _FakeEv(ecodes.EV_KEY, ecodes.BTN_JOYSTICK, 0), now=20.40)
        self.assertEqual(b.tm.buttons, 0)

        # Macro salvo: immediate X (bit 2), then B (bit 1) at +30ms
        b.apply_action("MACRO:salvo", 1, now=30.0)
        self.assertTrue(b.tm.buttons & (1 << 2))
        b.tick_timers(now=30.035)
        self.assertTrue(b.tm.buttons & (1 << 1))
        b.tick_timers(now=30.10)
        self.assertEqual(b.tm.buttons, 0)

    def test_install_desktop_script_dry_run(self):
        import subprocess
        out = subprocess.check_output(
            ["bash", str(ROOT / "scripts" / "install-desktop.sh"), "--dry-run", "--tray-autostart"],
            text=True,
        )
        self.assertIn("Name=VKB FlightDeck", out)
        self.assertIn("Icon=vkb-flightdeck", out)
        self.assertIn("vkb-flightdeck-tray.desktop", out)

    def test_per_axis_curves_and_6dof_hosas(self):
        ecodes = self.hotas_mod.ecodes
        b = self._make_bridge(tm_mode=True)
        b.kb = _FakeUi()
        b.axis_ranges["stick"]["ABS_X"] = (0, 4095)
        b.axis_ranges["throttle"].update({"ABS_X": (0, 4095), "ABS_Y": (0, 4095), "ABS_RZ": (0, 4095)})
        b.config["axis_curves"] = {
            "LX": {"deadzone": 0.10, "expo": 2.0, "saturation": 0.50},
        }
        b.config["throttle"]["axes"] = {
            "ABS_X": "STRAFE_X",
            "ABS_Y": "STRAFE_Z",
            "ABS_RZ": "STRAFE_Y",
        }

        b.handle_device_event("stick", _FakeEv(ecodes.EV_ABS, ecodes.ABS_X, 4095))
        self.assertAlmostEqual(b.xbox_out["lx"], 16384, delta=2)

        b.handle_device_event("throttle", _FakeEv(ecodes.EV_ABS, ecodes.ABS_X, 0))
        self.assertLess(b.hosas_out["strafe_x"], -20000)
        self.assertIn((ecodes.EV_KEY, ecodes.KEY_A, 1), b.kb.events)

        b.handle_device_event("throttle", _FakeEv(ecodes.EV_ABS, ecodes.ABS_RZ, 4095))
        self.assertGreater(b.hosas_out["strafe_y"], 20000)
        self.assertIn((ecodes.EV_KEY, ecodes.KEY_SPACE, 1), b.kb.events)

        b.handle_device_event("throttle", _FakeEv(ecodes.EV_ABS, ecodes.ABS_Y, 4095))
        self.assertGreater(b.hosas_out["strafe_z"], 20000)
        self.assertIn((ecodes.EV_KEY, ecodes.KEY_W, 1), b.kb.events)

    def test_nvram_diff_ng_and_classic_and_cli(self):
        import contextlib, io, tempfile
        from port.cli import main as cli_main
        from port.nvram import diff_nvram, rc4_crypt

        ng_a = bytearray(0xC00)
        ng_b = bytearray(0xC00)
        ng_a[0x800:0x803] = bytes([(3 << 3) | 1, 1, 0])
        ng_b[0x800:0x803] = bytes([(3 << 3) | 1, 4, 0])
        ng_b[0x470 + 3] = 2
        ng_b[0x470 + 5] = 0x40
        ng_b[0x6C0] = 0x22
        d = diff_nvram(bytes(ng_a), bytes(ng_b), ng=True)
        self.assertEqual(d["diff_count"], 4)
        self.assertEqual(len(d["button_diffs"]), 1)
        self.assertEqual(len(d["boolean_diffs"]), 1)
        self.assertEqual([r["changed_bytes"] for r in d["region_diffs"]], [1, 1, 0])

        cl_a = bytearray(0x400)
        cl_b = bytearray(0x400)
        cl_a[0x330 + 2] = 1
        cl_b[0x330 + 2] = 5
        enc_a = rc4_crypt(bytes(cl_a), b"TESTKEY")
        enc_b = rc4_crypt(bytes(cl_b), b"TESTKEY")
        dc = diff_nvram(enc_a, enc_b, ng=False, rc4_key=b"TESTKEY")
        self.assertEqual(dc["diff_count"], 1)
        self.assertEqual(len(dc["axis_diffs"]), 1)
        self.assertEqual(dc["axis_diffs"][0]["b"]["sensor_type"], 5)

        with tempfile.NamedTemporaryFile(suffix=".bin") as f1, tempfile.NamedTemporaryFile(suffix=".bin") as f2:
            f1.write(ng_a); f1.flush()
            f2.write(ng_b); f2.flush()
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = cli_main(["--ng", "diff-nvram", f1.name, f2.name, "--json"])
            self.assertEqual(rc, 0)
            parsed = json.loads(buf.getvalue())
            self.assertEqual(parsed["diff_count"], 4)

    def test_multipoint_custom_curve_interpolation_and_bridge(self):
        eval_pts = self.hotas_mod.eval_curve_points
        pts = [[0.75, 0.85], [0.25, 0.10], [0.50, 0.50], [1.0, 1.0], [0.0, 0.0]]
        self.assertAlmostEqual(eval_pts(-0.1, pts), 0.0, places=5)
        self.assertAlmostEqual(eval_pts(0.25, pts), 0.10, places=5)
        self.assertAlmostEqual(eval_pts(0.375, pts), 0.30, places=5)
        self.assertAlmostEqual(eval_pts(1.2, pts), 1.0, places=5)

        ecodes = self.hotas_mod.ecodes
        b = self._make_bridge(tm_mode=True)
        b.axis_ranges["stick"]["ABS_X"] = (0, 4000)
        b.axis_ranges["throttle"]["ABS_X"] = (0, 4000)
        b.config["throttle"]["axes"] = {"ABS_X": "THROTTLE"}
        b.config["axis_curves"] = {
            "LX": {"deadzone": 0.0, "expo": 1.0, "saturation": 1.0, "points": [[0.0, 0.0], [0.5, 0.2], [1.0, 1.0]]},
            "THROTTLE": {"deadzone": 0.0, "expo": 1.0, "saturation": 1.0, "points": [[0.0, 0.0], [0.5, 0.8], [1.0, 1.0]]},
        }
        # Half deflection on LX (3000 in 0..4000 -> norm 0.5 -> custom y 0.2 -> 6553)
        b.handle_device_event("stick", _FakeEv(ecodes.EV_ABS, ecodes.ABS_X, 3000))
        self.assertAlmostEqual(b.xbox_out["lx"], int(round(0.2 * 32767)), delta=5)
        # Mid throttle (2000 in 0..4000 -> norm 0.5 -> custom y 0.8 -> 204)
        b.handle_device_event("throttle", _FakeEv(ecodes.EV_ABS, ecodes.ABS_X, 2000))
        self.assertAlmostEqual(b.tm.throttle, int(round(0.8 * 255)), delta=1)

    def test_hid_link_ctypes_and_cython_compat_and_bounded_drain(self):
        from port.config import Config
        from port.hid_link import HidLink

        class _CtypesDev:
            def __init__(self):
                self.nonblocking = False
                self.sent = []
                self.reads = 0

            def send_feature_report(self, data):
                self.sent.append(bytes(data))
                return len(data)

            def get_feature_report(self, rid, length):
                self.reads += 1
                return bytes([rid]) + b"\x00" * (length - 1)

            def close(self):
                pass

        cfg = Config(report_id=0x59, report_size=129, report_id_mode="prepend")
        dev = _CtypesDev()
        link = HidLink(cfg, dev)
        self.assertEqual(link.send_feature(b"\x00\xa5\x8f" + b"\x00" * 126), 1)
        self.assertEqual(dev.sent[0][:3], b"\x59\xa5\x8f")
        self.assertEqual(len(dev.sent[0]), 129)
        link.drain()
        self.assertEqual(dev.reads, 1)
        self.assertTrue(dev.nonblocking)

        class _CythonDev:
            def __init__(self):
                self.nb = None

            def set_nonblocking(self, flag):
                self.nb = flag

            def send_feature_report(self, data):
                return len(data)

            def get_feature_report(self, rid, length):
                return [rid] + [0xAA] + [0] * (length - 2)

        cdev = _CythonDev()
        clink = HidLink(cfg, cdev)
        got = clink.get_feature(129, timeout_ms=10)
        self.assertEqual(cdev.nb, 1)
        self.assertEqual(got[:2], b"\x59\xaa")
        self.assertEqual(len(got), 129)

    def test_parse_hid_feature_reports_and_idle_poll_skip(self):
        from unittest import mock
        from port.config import Config
        from port.hid_link import HidLink, parse_hid_feature_reports
        from port.web import WebState

        # Synthetic descriptor: RID 0x59, 8-bit x 128 Feature report (+ Push/Pop)
        desc_rid = bytes([
            0x06, 0x00, 0xFF,  # Usage Page (Vendor)
            0x85, 0x59,        # Report ID (0x59 / 89)
            0x75, 0x08,        # Report Size (8)
            0x95, 0x80,        # Report Count (128)
            0xA4,              # Push
            0x75, 0x01,        # Report Size (1)
            0x95, 0x08,        # Report Count (8)
            0xB4,              # Pop
            0xB1, 0x02,        # Feature (Data, Var, Abs)
        ])
        self.assertEqual(parse_hid_feature_reports(desc_rid), [(89, 129)])

        # Synthetic descriptor with no Report ID (RID 0): 64-byte payload, no ID prefix
        desc_norid = bytes([
            0x75, 0x08,        # Report Size (8)
            0x95, 0x40,        # Report Count (64)
            0xB1, 0x02,        # Feature (Data, Var, Abs)
        ])
        self.assertEqual(parse_hid_feature_reports(desc_norid), [(0, 64)])

        # poll_feature / wait_feature skip idle all-zero payloads
        class _SeqDev:
            def __init__(self, seq):
                self.seq = list(seq)
                self.nonblocking = False

            def get_feature_report(self, rid, length):
                if not self.seq:
                    return bytes([rid]) + b"\x00" * (length - 1)
                return self.seq.pop(0)

            def close(self):
                pass

        idle = bytes([0x59]) + b"\x00" * 128
        reply = bytes([0x59, 0x5A, 0x8F]) + b"\x00" * 126
        cfg = Config(report_id=0x59, report_size=129, report_id_mode="prepend")

        link_idle = HidLink(cfg, _SeqDev([idle, idle, idle]))
        self.assertIsNone(link_idle.poll_feature(129, polls=3, poll_ms=0))

        link_reply = HidLink(cfg, _SeqDev([idle, idle, reply]))
        got = link_reply.poll_feature(129, polls=4, poll_ms=0)
        self.assertEqual(got, reply)

        link_wait = HidLink(cfg, _SeqDev([idle, reply]))
        got_wait = link_wait.wait_feature(129, timeout_ms=200, poll_ms=0)
        self.assertEqual(got_wait, reply)

        # WebState.update_config auto-applies probed Feature geometry when omitted
        with tempfile.TemporaryDirectory() as tmp:
            ws = WebState(mode="mock", backups_dir=tmp, captures_dir=tmp)
            with mock.patch("port.web.probe_hidraw_feature_geometry", return_value=(0x59, 129)):
                ws.update_config({"path": "/dev/hidraw99"})
                self.assertEqual(ws.cfg.report_id, 0x59)
                self.assertEqual(ws.cfg.report_size, 129)
                # Explicit report_id/report_size wins over auto-probe
                ws.update_config({"path": "/dev/hidraw99", "report_id": 8, "report_size": 65})
                self.assertEqual(ws.cfg.report_id, 8)
                self.assertEqual(ws.cfg.report_size, 65)

    def test_zconfig_type6_njoy32_and_njoy32_read_block(self):
        from port.block_io import njoy32_read_block
        from port.config import Config
        from port.crc import crc16_fast
        from port.frame import HDR_SIZE, MARKER_REPLY, pack_hdr
        from port.zconfig import parse_zconfig_ini

        real_ini = (
            "[User]\nPartialWrite=0\nPartialCalibration=0\n"
            "[Misc]\nRead_Delay1=0\nRead_Delay2=0\n"
            "[Device]\nType=6\nCurrentProfileN=0\nVID=231D\nPID=012B\nVersion=2199\n"
        )
        parsed = parse_zconfig_ini(real_ini)
        self.assertEqual(parsed["device"], {
            "type": 6,
            "current_profile": 0,
            "vid": 0x231D,
            "pid": 0x012B,
            "version": "2199",
        })
        self.assertEqual(parsed["suggested_cfg"]["read_delay1_ms"], 0)
        self.assertEqual(parsed["suggested_cfg"]["inter_chunk_delay_ms"], 0)
        self.assertEqual(parsed["commands"]["cmd_READ_CPUID"], 0x0B)
        self.assertEqual(parsed["commands"]["cmd_READ_PARAM"], 0x02)
        self.assertEqual(parsed["commands"]["cmd_WRITE_PARAM"], 0x04)

        class _FakeNJoyLink:
            def __init__(self, replies):
                self.sent = []
                self.replies = list(replies)

            def send_feature(self, buf):
                self.sent.append(bytes(buf))
                return 1

            def poll_feature(self, length, polls, poll_ms):
                return self.replies.pop(0) if self.replies else None

            def wait_feature(self, length, timeout_ms, poll_ms):
                return self.replies.pop(0) if self.replies else None

        cfg = Config(report_id=0x59, report_size=129, read_delay1_ms=0, poll_ms=0)

        # Single-packet cmd_READ_CPUID (0x0B, 120 B)
        cpuid_payload = bytes((i * 3 + 7) & 0xFF for i in range(0x78))
        cpuid_hdr = pack_hdr(0x0B, 0x78, 0, crc16_fast(cpuid_payload), flags=0xC0, marker=MARKER_REPLY)
        pkt1 = bytes([0x59]) + cpuid_hdr + cpuid_payload
        self.assertEqual(len(pkt1), 129)
        link1 = _FakeNJoyLink([pkt1])
        res1 = njoy32_read_block(link1, cfg, 0x0B, 0, 0x78)
        self.assertEqual(link1.sent[0][:9], bytes.fromhex("59 a5 cb 78 00 00 00 00 00"))
        self.assertEqual(res1.data, cpuid_payload)
        self.assertTrue(res1.crc_ok)

        # Multi-packet ReadParam (0x02, 0xC00 = 3072 B): 1 header (120 B) + 23*128 + 1*8
        prof = bytes((i * 13 + 1) & 0xFF for i in range(0xC00))
        prof_hdr = pack_hdr(0x02, 0xC00, 0, crc16_fast(prof), flags=0xC0, marker=MARKER_REPLY)
        replies = [bytes([0x59]) + prof_hdr + prof[:120]]
        off = 120
        while off < len(prof):
            chunk = prof[off:off + 128]
            chunk = chunk + b"\x00" * (128 - len(chunk))
            replies.append(bytes([0x59]) + chunk)
            off += 128
        self.assertEqual(len(replies), 25)
        link2 = _FakeNJoyLink(replies)
        res2 = njoy32_read_block(link2, cfg, 0x02, 0, 0xC00)
        self.assertEqual(link2.sent[0][:9], bytes.fromhex("59 a5 c2 00 0c 00 00 00 00"))
        self.assertEqual(len(res2.data), 0xC00)
        self.assertEqual(res2.data, prof)
        self.assertTrue(res2.crc_ok)
        self.assertEqual(HDR_SIZE, 8)

        # Multi-sub-block NJoy32 read (sub_4e5514 outer loop): two 128B sub-blocks
        blk_a = bytes((i + 1) & 0xFF for i in range(128))
        blk_b = bytes((i + 101) & 0xFF for i in range(128))
        hdr_a = pack_hdr(0x02, 128, 0, crc16_fast(blk_a), flags=0xC0, marker=MARKER_REPLY)
        hdr_b = pack_hdr(0x02, 128, 128, crc16_fast(blk_b), flags=0xC0, marker=MARKER_REPLY)
        multi_replies = [
            bytes([0x59]) + hdr_a + blk_a[:120],
            bytes([0x59]) + blk_a[120:] + b"\x00" * 120,
            bytes([0x59]) + hdr_b + blk_b[:120],
            bytes([0x59]) + blk_b[120:] + b"\x00" * 120,
        ]
        link3 = _FakeNJoyLink(multi_replies)
        res3 = njoy32_read_block(link3, cfg, 0x02, 0, 256)
        self.assertEqual(res3.data, blk_a + blk_b)
        self.assertTrue(res3.crc_ok)

        # WebState.read_njoy32_profile in mock mode chunks cleanly and inspects NVRAM
        from port.web import WebState
        with tempfile.TemporaryDirectory() as tmp:
            ws = WebState(mode="mock", backups_dir=tmp, captures_dir=tmp)
            out = ws.read_njoy32_profile({"name": "test_live.bin", "size": 0x0C00})
            self.assertEqual(out["name"], "test_live.bin")
            self.assertEqual(out["manifest"]["size"], 0x0C00)
            self.assertEqual(out["nvram"]["layout"], "nextgen_profile_3072")
            self.assertTrue((pathlib.Path(tmp) / "test_live.bin").is_file())

    def test_njoy32_sys_encode_rc4_and_fw_version(self):
        from port.nvram import (
            NJOY32_SYS_ENCODE_MASTER_KEY_13,
            derive_njoy32_rc4_key,
            inspect_nvram,
            parse_njoy32_fw_version,
            rc4_crypt,
        )

        self.assertEqual(len(NJOY32_SYS_ENCODE_MASTER_KEY_13), 13)
        self.assertEqual(parse_njoy32_fw_version(bytes.fromhex("ffff13ff5fe55fa99921")), "v2.19.9 (0x2199)")
        self.assertEqual(parse_njoy32_fw_version(bytes.fromhex("ffff11ff4515e9650c22")), "v2.20.C (0x220c)")
        self.assertIsNone(parse_njoy32_fw_version(b"\x00" * 16))

        # Round-trip CPUID key derivation -> encrypt -> inspect decrypted vs ciphertext
        cpuid = bytearray(120)
        fake_dev_key16 = bytes(range(0x10, 0x20))
        cpuid[0x58:0x68] = rc4_crypt(fake_dev_key16, NJOY32_SYS_ENCODE_MASTER_KEY_13)
        derived = derive_njoy32_rc4_key(bytes(cpuid))
        self.assertEqual(derived, fake_dev_key16[:15])

        plain = bytearray(0xC00)
        plain[0:2] = b"\xff\xff"
        plain[8:10] = (0x2199).to_bytes(2, "little")
        enc = rc4_crypt(bytes(plain), derived)

        enc_info = inspect_nvram(enc, ng=True)
        self.assertTrue(enc_info["likely_encrypted"])
        self.assertIsNone(enc_info["fw_version"])

        dec_info = inspect_nvram(enc, ng=True, rc4_key=derived)
        self.assertFalse(dec_info["likely_encrypted"])
        self.assertTrue(dec_info["rc4_applied"])
        self.assertEqual(dec_info["fw_version"], "v2.19.9 (0x2199)")

    def test_throttle_detents_runtime(self):
        ev_det = self.hotas_mod.evaluate_throttle_detents
        idle_ab = json.loads(json.dumps(self.hotas_mod.DEFAULT_DETENT_PRESETS["idle_ab"]))
        dcfg = {"enabled": True, "active_preset": "idle_ab", "zones": idle_ab["zones"], "presets": {}}

        shaped, active, cutoff = ev_det(0.03, dcfg)
        self.assertEqual(shaped, 0.0)
        self.assertTrue(cutoff)
        self.assertEqual([z["name"] for _, z in active], ["Idle Cutoff"])

        # Afterburner MIL lip holds at snap=0.80 just before crossing pos=0.80
        shaped_lip, active_lip, cutoff_lip = ev_det(0.78, dcfg)
        self.assertAlmostEqual(shaped_lip, 0.80, places=3)
        self.assertFalse(cutoff_lip)
        self.assertEqual(active_lip, [])

        # Crossing above 0.80 activates Afterburner zone
        shaped_ab, active_ab, _ = ev_det(0.85, dcfg)
        self.assertAlmostEqual(shaped_ab, 0.85, places=3)
        self.assertEqual([z["name"] for _, z in active_ab], ["Afterburner"])

        # Center detent snaps inside width
        c_cfg = {"enabled": True, "zones": self.hotas_mod.DEFAULT_DETENT_PRESETS["center_space"]["zones"]}
        shaped_c, active_c, _ = ev_det(0.51, c_cfg)
        self.assertAlmostEqual(shaped_c, 0.50, places=3)
        self.assertEqual([z["name"] for _, z in active_c], ["Center Stop"])

        # Xbox mode: Idle Cutoff keeps LT=0; Afterburner holds RT=255 without recursion
        b = self._make_bridge(tm_mode=False)
        b.throttle = object()
        b.config["throttle_detents"] = dcfg
        b.throttle_axes = {("throttle", "ABS_X"): (100, 0, 4095)}  # ~2.4%
        b.update_throttle_triggers()
        self.assertEqual(b.xbox_out["lt"], 0)
        self.assertEqual(b.xbox_out["rt"], 0)

        b.throttle_axes = {("throttle", "ABS_X"): (3600, 0, 4095)}  # ~87.9%
        b.update_throttle_triggers()
        self.assertTrue(b._detent_rt_held)
        self.assertEqual(b.xbox_out["rt"], 255)

        b.throttle_axes = {("throttle", "ABS_X"): (2048, 0, 4095)}  # ~50%
        b.update_throttle_triggers()
        self.assertFalse(b._detent_rt_held)

        # Hold + pulse_enter + pulse_exit actions in Thrustmaster mode
        tm = self._make_bridge(tm_mode=True)
        tm.config["throttle_detents"] = {
            "enabled": True,
            "zones": [
                {"name": "Boost", "pos": 0.80, "width": 0.04, "mode": "above", "snap": 0.80, "action": "A", "trigger": "hold"},
                {"name": "EnterPulse", "pos": 0.50, "width": 0.06, "mode": "in", "snap": None, "action": "B", "trigger": "pulse_enter"},
                {"name": "ExitPulse", "pos": 0.20, "width": 0.04, "mode": "below", "snap": 0.0, "action": "X", "trigger": "pulse_exit"},
            ],
        }
        tm.throttle_axes = {("throttle", "ABS_X"): (0, 0, 4095)}
        tm.update_throttle_triggers()
        self.assertEqual(tm.tm.throttle, 0)
        tm.throttle_axes = {("throttle", "ABS_X"): (2048, 0, 4095)}
        tm.update_throttle_triggers()
        self.assertIn("B2", tm.xbox_out["buttons"])  # pulse_enter on Center (B -> B2)
        self.assertIn("B3", tm.xbox_out["buttons"])  # pulse_exit from Idle (X -> B3)
        tm.throttle_axes = {("throttle", "ABS_X"): (3600, 0, 4095)}
        tm.update_throttle_triggers()
        self.assertIn("B1", tm.xbox_out["buttons"])  # A held in Boost
        tm.throttle_axes = {("throttle", "ABS_X"): (2800, 0, 4095)}
        tm.update_throttle_triggers()
        self.assertNotIn("B1", tm.xbox_out["buttons"])  # A released

    def test_mode_dial_detent_and_profile_switching(self):
        import tempfile
        b = self._make_bridge(tm_mode=False)
        b.emit_telemetry = lambda: None
        b.reload_config = lambda: None
        b._sync_virtual_outputs = lambda: None
        with tempfile.TemporaryDirectory() as td:
            orig_cdir = self.hotas_mod.CONFIG_DIR
            orig_cpath = self.hotas_mod.CONFIG_PATH
            try:
                self.hotas_mod.CONFIG_DIR = td
                self.hotas_mod.CONFIG_PATH = os.path.join(td, "bindings.json")
                os.makedirs(os.path.join(td, "profiles"), exist_ok=True)
                prof_cfg = json.loads(json.dumps(self.hotas_mod.DEFAULT_CONFIG))
                prof_cfg["settings"]["game"] = "dcs"
                prof_cfg["mode_dial"] = {"enabled": False, "side": "throttle", "positions": []}
                with open(os.path.join(td, "profiles", "dcs_sim.json"), "w", encoding="utf-8") as f:
                    json.dump(prof_cfg, f)

                b.config["mode_dial"] = {
                    "enabled": True,
                    "side": "throttle",
                    "positions": [
                        {"slot": 1, "btn": "3", "label": "Pos 1", "target_type": "detent", "target": "idle_ab"},
                        {"slot": 2, "btn": "4", "label": "Pos 2", "target_type": "detent", "target": "center_space"},
                        {"slot": 3, "btn": "5", "label": "Pos 3", "target_type": "profile", "target": "dcs_sim"},
                    ],
                }
                b.config["throttle"]["buttons"]["3"] = "Y"

                # Consumes press & release of B3 without firing Y button
                self.assertTrue(b._handle_mode_dial("throttle", "3", 1))
                self.assertEqual(b.config["throttle_detents"]["active_preset"], "idle_ab")
                self.assertTrue(b.config["throttle_detents"]["enabled"])
                self.assertIn("Pos 1", b.active_mode_dial)
                self.assertNotIn("Y", b.xbox_out["buttons"])
                self.assertTrue(b._handle_mode_dial("throttle", "3", 0))

                # Switch to center_space detent on Pos 2
                self.assertTrue(b._handle_mode_dial("throttle", "4", 1))
                self.assertEqual(b.config["throttle_detents"]["active_preset"], "center_space")
                self.assertIn("Pos 2", b.active_mode_dial)

                # Switch to saved profile on Pos 3 while preserving mode_dial config!
                self.assertTrue(b._handle_mode_dial("throttle", "5", 1))
                with open(self.hotas_mod.CONFIG_PATH, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                self.assertEqual(saved["settings"]["game"], "dcs")
                self.assertTrue(saved["mode_dial"]["enabled"])
                self.assertEqual(len(saved["mode_dial"]["positions"]), 3)
                self.assertIn("Pos 3", b.active_mode_dial)

                # Unmapped button passes through
                self.assertFalse(b._handle_mode_dial("throttle", "9", 1))
            finally:
                self.hotas_mod.CONFIG_DIR = orig_cdir
                self.hotas_mod.CONFIG_PATH = orig_cpath

    def test_roller_step_axis_and_wheel_actions(self):
        from evdev import ecodes
        step_fn = self.hotas_mod.compute_axis_step_delta
        self.assertEqual(step_fn(512, 0, 1023, 24, None), (12, 0))
        self.assertEqual(step_fn(600, 0, 1023, 24, 12), (14, 2))
        self.assertEqual(step_fn(1023, 0, 1023, 24, 12), (24, 4))  # clamped to +4
        self.assertEqual(step_fn(0, 0, 1023, 24, 20), (0, -4))     # clamped to -4

        class _FakeDev:
            def __init__(self):
                self.events = []
            def write(self, t, c, v):
                self.events.append((t, c, v))
            def syn(self):
                self.events.append(("SYN", 0, 0))

        b = self._make_bridge(tm_mode=False)
        b.mouse = _FakeDev()
        b.kb = _FakeDev()
        b._axis_step_pos = {}
        b._macro_queue = []
        b.config["settings"]["roller_steps"] = 20

        # Direct WHEEL_UP / WHEEL_DOWN actions
        b.apply_action("WHEEL_UP", 1)
        b.apply_action("WHEEL_DOWN", 1)
        b.apply_action("WHEEL_UP", 0)
        wheel_vals = [v for (t, c, v) in b.mouse.events if t == ecodes.EV_REL and c == ecodes.REL_WHEEL]
        self.assertEqual(wheel_vals, [1, -1])

        # STEP_WHEEL: first event seeds, second emits +2 wheel ticks
        b.mouse.events.clear()
        b._handle_step_axis("throttle", "ABS_Z", "STEP_WHEEL", 512, now=1.0)
        self.assertEqual(b.mouse.events, [])
        b._handle_step_axis("throttle", "ABS_Z", "STEP_WHEEL", 615, now=1.1)
        wheel_vals2 = [v for (t, c, v) in b.mouse.events if t == ecodes.EV_REL and c == ecodes.REL_WHEEL]
        self.assertEqual(wheel_vals2, [1, 1])

        # STEP_ZOOM: pulses KEY_KPMINUS when moving down
        b._axis_step_pos.clear()
        b._macro_queue.clear()
        b.kb.events.clear()
        b._handle_step_axis("throttle", "ABS_Z", "STEP_ZOOM", 512, now=2.0)
        b._handle_step_axis("throttle", "ABS_Z", "STEP_ZOOM", 460, now=2.1)
        self.assertIn((ecodes.EV_KEY, ecodes.KEY_KPMINUS, 1), b.kb.events)
        b.tick_timers(now=2.2)
        self.assertIn((ecodes.EV_KEY, ecodes.KEY_KPMINUS, 0), b.kb.events)

        # STEP_CUSTOM: uses settings roller_up_action / roller_down_action
        b.config["settings"]["roller_up_action"] = "KB_RBRACE"
        b.config["settings"]["roller_down_action"] = "KB_LBRACE"
        b._axis_step_pos.clear()
        b._macro_queue.clear()
        b.kb.events.clear()
        b._handle_step_axis("throttle", "ABS_Z", "STEP_CUSTOM", 512, now=3.0)
        b._handle_step_axis("throttle", "ABS_Z", "STEP_CUSTOM", 565, now=3.1)
        self.assertIn((ecodes.EV_KEY, ecodes.KEY_RIGHTBRACE, 1), b.kb.events)

    def test_osd_and_audio_cues(self):
        import os, wave
        for kind in ("detent", "dial", "shift_on", "shift_off", "pause", "ministick"):
            wav_path = self.hotas_mod._ensure_cue_wav(kind)
            self.assertIsNotNone(wav_path)
            self.assertTrue(os.path.isfile(wav_path))
            with wave.open(wav_path, "rb") as wf:
                self.assertEqual(wf.getnchannels(), 1)
                self.assertEqual(wf.getframerate(), 22050)
                self.assertGreater(wf.getnframes(), 100)
        self.assertIsNone(self.hotas_mod._ensure_cue_wav("nonexistent_cue"))

        b = self._make_bridge(tm_mode=False)
        b._suppress_side_effects = True
        b.config["settings"]["osd_notifications"] = True
        b.config["settings"]["audio_cues"] = True
        b._notify_osd("Test", "Body")
        b._play_cue("detent")

    def test_combined_hotas_32btn_8axis_mode(self):
        from evdev import ecodes
        class _FakeUi:
            def __init__(self):
                self.events = []
            def write(self, t, c, v):
                self.events.append((t, c, v))
            def syn(self):
                pass

        b = self._make_bridge(tm_mode=False)
        b.output_mode = "hotas"
        b.ui = _FakeUi()
        b._suppress_side_effects = True

        self.assertEqual(len(self.hotas_mod.HOTAS_BTN_CODES), 32)
        b.apply_action("JOY_1", 1)
        b.apply_action("JOY_32", 1)
        self.assertIn("B1", b.xbox_out["buttons"])
        self.assertIn("B32", b.xbox_out["buttons"])
        b.apply_action("JOY_32", 0)
        self.assertNotIn("B32", b.xbox_out["buttons"])

        b.apply_action("DPAD_LEFT", 1)
        self.assertIn((ecodes.EV_ABS, ecodes.ABS_HAT0X, -1), b.ui.events)

        b.twist_calibrated_center = True
        b.axis_ranges["stick"]["ABS_RZ"] = (0, 2047)
        b.handle_device_event("stick", _FakeEv(ecodes.EV_ABS, ecodes.ABS_RZ, 2047))
        rz_vals = [v for (t, c, v) in b.ui.events if t == ecodes.EV_ABS and c == ecodes.ABS_RZ]
        self.assertTrue(rz_vals and rz_vals[-1] > 20000)

        b.config["throttle"]["axes"]["ABS_Z"] = "AUX_SLIDER"
        b.axis_ranges["throttle"]["ABS_Z"] = (0, 1023)
        b.handle_device_event("throttle", _FakeEv(ecodes.EV_ABS, ecodes.ABS_Z, 1023))
        self.assertIn((ecodes.EV_ABS, ecodes.ABS_RUDDER, 32767), b.ui.events)

        b.config["throttle"]["axes"]["ABS_X"] = "THROTTLE"
        b.config["throttle"]["axes"]["ABS_Y"] = "THROTTLE"
        b.config["settings"]["throttle_split_mode"] = "independent"
        b.throttle_axes = {("throttle", "ABS_X"): (4095, 0, 4095), ("throttle", "ABS_Y"): (0, 0, 4095)}
        b.ui.events.clear()
        b.update_throttle_triggers()
        self.assertIn((ecodes.EV_ABS, ecodes.ABS_Z, 32767), b.ui.events)
        self.assertIn((ecodes.EV_ABS, ecodes.ABS_THROTTLE, 0), b.ui.events)

    def test_split_dual_throttle_modes(self):
        from evdev import ecodes
        fn = self.hotas_mod.compute_split_throttle
        self.assertEqual(fn(0.2, 0.8, "combined"), (0.5, 0.5, 0.0))
        self.assertEqual(fn(0.2, 0.8, "independent"), (0.2, 0.8, 0.0))
        m, r, yaw = fn(0.8, 0.2, "diff_yaw")
        self.assertAlmostEqual(m, 0.5, places=3)
        self.assertGreater(yaw, 0.5)
        self.assertEqual(fn(0.50, 0.54, "diff_yaw")[2], 0.0)

        # right_aux routes ABS_Y to split_right_role without mixing into throttle_axes
        class _FakeUi:
            def __init__(self):
                self.events = []
            def write(self, t, c, v):
                self.events.append((t, c, v))
            def syn(self):
                pass

        b = self._make_bridge(tm_mode=False)
        b.output_mode = "hotas"
        b.ui = _FakeUi()
        b._suppress_side_effects = True
        b.config["settings"]["throttle_split_mode"] = "right_aux"
        b.config["settings"]["split_right_role"] = "AUX_SLIDER"
        b.config["throttle"]["axes"]["ABS_X"] = "THROTTLE"
        b.config["throttle"]["axes"]["ABS_Y"] = "THROTTLE"
        b.axis_ranges["throttle"]["ABS_Y"] = (0, 4095)
        b.handle_device_event("throttle", _FakeEv(ecodes.EV_ABS, ecodes.ABS_Y, 4095))
        self.assertNotIn(("throttle", "ABS_Y"), b.throttle_axes)
        self.assertIn((ecodes.EV_ABS, ecodes.ABS_RUDDER, 32767), b.ui.events)

    def test_gladiator_a1_ministick_dual_mode(self):
        from evdev import ecodes
        class _FakeUi:
            def __init__(self):
                self.events = []
            def write(self, t, c, v):
                self.events.append((t, c, v))
            def syn(self):
                pass

        b = self._make_bridge(tm_mode=False)
        b.ui = _FakeUi()
        b._suppress_side_effects = True
        b.emit_telemetry = lambda: None
        b.a1_hat_mode = False
        b._a1_hat_x = 0
        b._a1_hat_y = 0
        b.axis_ranges["stick"]["ABS_RX"] = (0, 4095)

        b.handle_device_event("stick", _FakeEv(ecodes.EV_ABS, ecodes.ABS_RX, 4095))
        self.assertGreater(b.xbox_out["rx"], 20000)

        b.apply_action("TOGGLE_A1_MODE", 1)
        self.assertTrue(b.a1_hat_mode)
        b.handle_device_event("stick", _FakeEv(ecodes.EV_ABS, ecodes.ABS_RX, 4095))
        self.assertEqual(b.xbox_out["dpad"][0], 1)
        self.assertIn((ecodes.EV_ABS, ecodes.ABS_HAT0X, 1), b.ui.events)

        b.apply_action("TOGGLE_A1_MODE", 1)
        self.assertFalse(b.a1_hat_mode)
        self.assertEqual(b.xbox_out["dpad"][0], 0)

    def test_nvram_deeper_ng_decoder(self):
        from port.nvram import (
            decode_ng_booleans,
            decode_ng_encoders_pov,
            decode_ng_hat_axis2btn,
            decode_ng_logical_buttons,
            decode_ng_physical_buttons,
            inspect_nvram,
        )
        prof = bytearray(0xC00)
        # Physical button B1: opcode=3 (Logical/Shift/Tempo), submode=1, param=5, flags=0x22
        prof[0x800:0x803] = bytes([(3 << 3) | 1, 5, 0x22])
        # Boolean entry 0: target B10, func=13 (Axis2Btn / Multi-Step -> 13<<6 = 0x340)
        prof[0x470 + 3] = 9
        prof[0x470 + 5] = 0x40
        prof[0x470 + 6] = 0x03
        # Encoder/POV entry 0 at +0x270: mode=2, flags=0x11, base_btn=B21 (raw 20)
        prof[0x270:0x276] = bytes([0x02, 0x00, 0x11, 0x00, 20, 0x00])
        # HAT/Axis2Btn entry 0 at +0x2C0
        prof[0x2C0:0x2C4] = bytes([0x05, 8 << 1, 0x01, 0x00])
        # Logical slot 1 at +0x9E0
        prof[0x9E0:0x9E4] = bytes([0x01, 0x02, 0x03, 0x04])

        btns = decode_ng_physical_buttons(bytes(prof))
        self.assertEqual(btns[0]["opcode_name"], "Logical / Shift / Tempo")
        bools = decode_ng_booleans(bytes(prof))
        self.assertEqual(bools[0]["func_name"], "Axis2Btn / Multi-Step")
        enc = decode_ng_encoders_pov(bytes(prof))
        self.assertEqual(len(enc), 1)
        self.assertEqual(enc[0]["base_btn"], 21)
        h2b = decode_ng_hat_axis2btn(bytes(prof))
        self.assertEqual(len(h2b), 1)
        self.assertEqual(h2b[0]["target_btn"], 9)
        log = decode_ng_logical_buttons(bytes(prof))
        self.assertEqual(len(log), 1)
        self.assertEqual(log[0]["slot"], 1)

        info = inspect_nvram(bytes(prof), ng=True)
        self.assertEqual(info["profile_stats"]["active_buttons"], 1)
        self.assertEqual(info["profile_stats"]["active_booleans"], 1)
        self.assertEqual(info["profile_stats"]["active_encoders_pov"], 1)
        self.assertEqual(info["profile_stats"]["active_logical_slots"], 1)

    def test_cockpit_mouse_look_and_3way_a1_toggle(self):
        from evdev import ecodes
        mod = self.hotas_mod

        # Pure relative step helper
        dx, dy, rx, ry = mod.compute_mouse_rel_step(0.0, 0.0, speed=14.0, dt=0.05)
        self.assertEqual((dx, dy), (0, 0))
        dx, dy, rx, ry = mod.compute_mouse_rel_step(1.0, -0.5, speed=20.0, dt=0.1)
        self.assertGreater(dx, 0)
        self.assertLess(dy, 0)

        class _FakeMouse:
            def __init__(self):
                self.events = []
            def write(self, t, c, v):
                self.events.append((t, c, v))
            def syn(self):
                pass

        b = self._make_bridge(tm_mode=False)
        b.ui = _FakeUi()
        b.mouse = _FakeMouse()
        b.emit_telemetry = lambda: None
        b.config["settings"]["a1_cycle_mouse"] = True
        b.config["settings"]["mouse_speed"] = 20
        b.a1_mode = "analog"
        b.a1_hat_mode = False
        b._a1_hat_x = 0
        b._a1_hat_y = 0
        b._mouse_vx = 0.0
        b._mouse_vy = 0.0
        b._mouse_rem_x = 0.0
        b._mouse_rem_y = 0.0
        b._last_mouse_tick = 0.0
        b.axis_ranges["stick"]["ABS_RX"] = (0, 4095)

        # 3-way cycle: analog -> hat -> mouse -> analog
        b.apply_action("TOGGLE_A1_MODE", 1)
        self.assertEqual(b.a1_mode, "hat")
        b.apply_action("TOGGLE_A1_MODE", 1)
        self.assertEqual(b.a1_mode, "mouse")

        # Mouse movement via A1 while in mouse mode
        b.handle_device_event("stick", _FakeEv(ecodes.EV_ABS, ecodes.ABS_RX, 4095))
        self.assertGreater(b._mouse_vx, 0.5)
        b._last_mouse_tick = 0.0
        b.tick_timers(now=0.1)
        self.assertTrue(any(t == ecodes.EV_REL and c == ecodes.REL_X and v > 0 for t, c, v in b.mouse.events))

        # Mouse clicks
        b.apply_action("MOUSE_LEFT", 1)
        b.apply_action("MOUSE_RIGHT", 1)
        b.apply_action("MOUSE_MIDDLE", 1)
        pressed_keys = {c for t, c, v in b.mouse.events if t == ecodes.EV_KEY and v == 1}
        self.assertEqual(pressed_keys, {ecodes.BTN_LEFT, ecodes.BTN_RIGHT, ecodes.BTN_MIDDLE})

        # Cycle back to analog
        b.apply_action("TOGGLE_A1_MODE", 1)
        self.assertEqual(b.a1_mode, "analog")
        self.assertEqual(b._mouse_vx, 0.0)

    def test_ram_led_packet_and_mock_send(self):
        from port.config import Config
        from port.crc import crc16_fast
        from port.led import build_led_test_report, pack_led_entry, send_led_test
        from port.mock import MockLink

        ent = pack_led_entry(10, 7, 2, 5, color_mode=0, led_mode=1)
        self.assertEqual(len(ent), 4)
        self.assertEqual(ent[0], 10)

        rep = build_led_test_report([ent], report_id=0x59, report_size=129, nonce=(0x11, 0x22))
        self.assertEqual(len(rep), 129)
        self.assertEqual(rep[:3], bytes([0x59, 0xA5, 0x0A]))
        self.assertEqual(rep[5:8], bytes([0x11, 0x22, 0x01]))
        self.assertEqual(rep[8:12], ent)
        # Exact length from 0x423a42: count * 3 + 3
        expected_crc = crc16_fast(rep[5:5 + 1 * 3 + 3])
        self.assertEqual(rep[3] | (rep[4] << 8), expected_crc)

        with self.assertRaises(ValueError):
            build_led_test_report([ent] * 13)

        sent_reports = []
        link = MockLink()
        orig_send = link.send_feature
        link.send_feature = lambda buf: (sent_reports.append(bytes(buf)), orig_send(buf))[1]
        cfg = Config(report_id=0x59, report_size=129)
        res = send_led_test(link, cfg, [ent], nonce=(0x33, 0x44))
        self.assertTrue(res["ram_only"])
        self.assertEqual(res["count"], 1)
        self.assertEqual(len(sent_reports), 1)
        self.assertEqual(sent_reports[0][:3], bytes([0x59, 0xA5, 0x0A]))

    def test_sim_exporters(self):
        from port.sim_export import (
            export_dcs_diff_lua,
            export_elite_binds,
            export_sim_profile,
            export_star_citizen_xml,
        )

        cfg = {
            "settings": {"deadzone": 0.05, "invert_y": True},
            "stick": {
                "axes": {"ABS_X": "LX", "ABS_Y": "LY", "ABS_RZ": "TWIST_YAW"},
                "buttons": {"1": "A", "3": "B", "13": "FLARES"},
            },
            "throttle": {
                "axes": {"ABS_X": "THROTTLE"},
                "buttons": {"1": "HIGH_G"},
            },
        }
        ed = export_elite_binds(cfg)
        self.assertIn("<Root", ed)
        self.assertIn("Joy_XAxis", ed)
        self.assertIn("0.0500", ed)
        self.assertIn("PrimaryFire", ed)

        sc = export_star_citizen_xml(cfg)
        self.assertIn("<ActionMaps", sc)
        self.assertIn("v_roll", sc)
        self.assertIn("js1_button1", sc)

        dcs = export_dcs_diff_lua(cfg)
        self.assertIn('["axisDiffs"]', dcs)
        self.assertIn("JOY_BTN1", dcs)

        fname, ctype, txt = export_sim_profile(cfg, "elite")
        self.assertTrue(fname.endswith(".binds"))
        self.assertIn("xml", ctype)
        self.assertEqual(txt, ed)

        with self.assertRaises(ValueError):
            export_sim_profile(cfg, "unknown_sim")

    def test_reactive_leds_priority_and_controller(self):
        from port.led import ReactiveLedController, compute_reactive_led_entries
        from port.mock import MockLink

        # Priority order checks
        name, ents = compute_reactive_led_entries({"paused": True, "shift_held": True, "active_detents": ["Afterburner"]})
        self.assertEqual(name, "paused")
        self.assertEqual(len(ents), 1)
        name, _ = compute_reactive_led_entries({"shift_held": True, "active_detents": ["Afterburner"]})
        self.assertEqual(name, "shift")
        name, _ = compute_reactive_led_entries({"active_detents": ["Afterburner Detent"]})
        self.assertEqual(name, "afterburner")
        name, _ = compute_reactive_led_entries({"a1_mode": "mouse", "active_mode_dial": "Mode 2"})
        self.assertEqual(name, "a1_mouse")
        name, _ = compute_reactive_led_entries({"active_mode_dial": "Mode 3"})
        self.assertEqual(name, "mode_dial_3")
        name, _ = compute_reactive_led_entries({})
        self.assertEqual(name, "idle")

        # Change dedup & rate limiting on MockLink
        sent = []
        link = MockLink()
        orig = link.send_feature
        link.send_feature = lambda buf: (sent.append(bytes(buf)), orig(buf))[1]
        ctrl = ReactiveLedController(link=link, min_interval=0.2)
        self.assertIsNone(ctrl.update({"paused": False}, enabled=False, now=1.0))
        r1 = ctrl.update({"shift_held": True}, enabled=True, led_id=10, now=1.0)
        self.assertIsNotNone(r1)
        self.assertEqual(r1["reactive_state"], "shift")
        # Duplicate state -> no extra send
        self.assertIsNone(ctrl.update({"shift_held": True}, enabled=True, led_id=10, now=1.02))
        # Different state inside min_interval (0.2s after 1.0) -> rate-limited
        self.assertIsNone(ctrl.update({"paused": True}, enabled=True, led_id=10, now=1.05))
        # After interval -> sends
        r2 = ctrl.update({"paused": True}, enabled=True, led_id=10, now=1.5)
        self.assertIsNotNone(r2)
        self.assertEqual(r2["reactive_state"], "paused")
        self.assertEqual(len(sent), 2)

    def test_axis_trim_and_opentrack_udp(self):
        import struct
        from evdev import ecodes
        mod = self.hotas_mod

        self.assertEqual(mod.apply_trim_offset(0, 0.1), int(round(0.1 * 32767)))
        self.assertEqual(mod.apply_trim_offset(32000, 0.5), 32767)
        self.assertEqual(mod.apply_trim_offset(-32000, -0.5), -32768)

        pkt = struct.pack("<6d", 0.0, 0.0, 0.0, 22.5, -17.5, 0.0)
        parsed = mod.parse_opentrack_packet(pkt)
        self.assertIsNotNone(parsed)
        self.assertIsNone(mod.parse_opentrack_packet(b"short"))
        nx, ny = mod.opentrack_to_norm(22.5, -17.5, 45.0, 35.0)
        self.assertAlmostEqual(nx, 0.5, places=3)
        self.assertAlmostEqual(ny, 0.5, places=3)

        b = self._make_bridge(tm_mode=False)
        b.ui = _FakeUi()
        b.emit_telemetry = lambda: None
        b.trim = {"pitch": 0.0, "roll": 0.0, "yaw": 0.0}
        b._last_raw_axes = {"LX": 0, "LY": 0, "YAW": 0}
        b.config["settings"]["trim_step"] = 0.05
        b.apply_action("TRIM_PITCH_UP", 1)
        b.apply_action("TRIM_ROLL_LEFT", 1)
        self.assertAlmostEqual(b.trim["pitch"], 0.05)
        self.assertAlmostEqual(b.trim["roll"], -0.05)
        self.assertTrue(any(t == ecodes.EV_ABS and c == ecodes.ABS_Y and v > 1500 for t, c, v in b.ui.events))
        b.apply_action("TRIM_RESET", 1)
        self.assertEqual(b.trim, {"pitch": 0.0, "roll": 0.0, "yaw": 0.0})

    def test_share_code_and_kneeboard_svg(self):
        from port.share import decode_share_code, encode_share_code, render_kneeboard_svg

        cfg = {
            "settings": {"game": "dcs", "output_mode": "hotas", "stick_model": "gladiator_scg_rh", "throttle_model": "stecs_mini"},
            "stick": {"buttons": {"1": "A", "3": "B"}, "shift_buttons": {"1": "KB_SPACE"}, "axes": {"ABS_X": "LX"}, "hat": "DPAD"},
            "throttle": {"buttons": {"1": "HIGH_G"}, "axes": {"ABS_X": "THROTTLE"}, "hat": "DPAD"},
            "tempo": {"stick": {"3": {"short": "X", "long": "Y"}}},
            "macros": {"salvo": {"steps": ["X", "B"]}},
        }
        code = encode_share_code(cfg)
        self.assertTrue(code.startswith("VKB1:"))
        dec = decode_share_code(code)
        self.assertEqual(dec["settings"]["game"], "dcs")
        self.assertEqual(dec["stick"]["buttons"]["1"], "A")
        self.assertEqual(dec["macros"]["salvo"]["steps"], ["X", "B"])

        with self.assertRaises(ValueError):
            decode_share_code("INVALID:xyz")
        with self.assertRaises(ValueError):
            decode_share_code("VKB1:!!!")

        svg = render_kneeboard_svg(cfg, "DCS World")
        self.assertIn("<svg", svg)
        self.assertIn("DCS World", svg)
        self.assertIn("Stick Bindings", svg)
        self.assertIn("Defined Macros", svg)

    def test_usbpcap_pcap_and_pcapng_import(self):
        import struct
        from port.capture import CaptureError, analyse_capture, parse_usbpcap_bytes, summarise_write_findings, write_usbpcap_to_jsonl

        # Build synthetic classic PCAP with paired SET_REPORT + GET_REPORT
        tx_payload = bytes([0x59, 0xA5, 0x0F, 0x00, 0x00, 0x00, 0x00, 0x00]) + bytes(range(16))
        rx_payload = bytes([0x59, 0x5A, 0x0F, 0x00, 0x00, 0x00, 0x00, 0x00]) + bytes(range(16))
        hdr_tx = bytearray(28)
        struct.pack_into("<HQ", hdr_tx, 0, 28, 42)
        hdr_tx[22], hdr_tx[27] = 2, 0
        pkt_tx = bytes(hdr_tx) + struct.pack("<BBHHH", 0x21, 0x09, 0x0359, 0, len(tx_payload)) + tx_payload

        hdr_get = bytearray(28)
        struct.pack_into("<HQ", hdr_get, 0, 28, 99)
        hdr_get[22], hdr_get[27] = 2, 0
        pkt_get = bytes(hdr_get) + struct.pack("<BBHHH", 0xA1, 0x01, 0x0359, 0, len(rx_payload)) + b""

        hdr_rx = bytearray(28)
        struct.pack_into("<HQ", hdr_rx, 0, 28, 99)
        hdr_rx[22], hdr_rx[27] = 2, 1
        pkt_rx = bytes(hdr_rx) + rx_payload

        pcap = struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 249)
        for idx, p in enumerate((pkt_tx, pkt_get, pkt_rx)):
            pcap += struct.pack("<IIII", 1, idx * 1000, len(p), len(p)) + p

        recs = parse_usbpcap_bytes(pcap)
        self.assertEqual([r["dir"] for r in recs], ["tx", "rx"])
        self.assertEqual(recs[0]["data"], tx_payload)
        self.assertEqual(recs[1]["data"], rx_payload)

        # Build synthetic PCAPNG containing pkt_tx
        shb_body = struct.pack("<IHHq", 0x1A2B3C4D, 1, 0, -1)
        shb = struct.pack("<II", 0x0A0D0D0A, 12 + len(shb_body)) + shb_body + struct.pack("<I", 12 + len(shb_body))
        idb_body = struct.pack("<HHI", 249, 0, 65535)
        idb = struct.pack("<II", 0x00000001, 12 + len(idb_body)) + idb_body + struct.pack("<I", 12 + len(idb_body))
        pad = b"\x00" * ((4 - (len(pkt_tx) % 4)) % 4)
        epb_body = struct.pack("<IIIII", 0, 0, 5000, len(pkt_tx), len(pkt_tx)) + pkt_tx + pad
        epb = struct.pack("<II", 0x00000006, 12 + len(epb_body)) + epb_body + struct.pack("<I", 12 + len(epb_body))
        ng_recs = parse_usbpcap_bytes(shb + idb + epb)
        self.assertEqual(len(ng_recs), 1)
        self.assertEqual(ng_recs[0]["dir"], "tx")

        with tempfile.TemporaryDirectory() as td:
            out_p = pathlib.Path(td) / "out.jsonl"
            n, cap = write_usbpcap_to_jsonl(pcap, out_p, source_name="test.pcap")
            self.assertEqual(n, 2)
            findings = analyse_capture(cap)
            wa = summarise_write_findings(findings)
            self.assertIn("tx_count", wa)
            self.assertEqual(wa["tx_count"], 1)
            self.assertEqual(wa["rx_count"], 1)

        with self.assertRaises(CaptureError):
            parse_usbpcap_bytes(b"not a pcap at all................")

    def test_reactive_led_custom_palette_and_macro_kinds(self):
        from port.led import ReactiveLedController, normalize_reactive_rules
        from port.mock import MockLink

        merged = normalize_reactive_rules({"shift": {"rgb": [99, -2, 5], "mode": "slow_blink"}, "idle": {"mode": "bogus"}})
        self.assertEqual(merged["shift"]["rgb"], (7, 0, 5))
        self.assertEqual(merged["shift"]["mode"], "slow_blink")
        self.assertEqual(merged["idle"]["mode"], "constant")

        sent = []
        link = MockLink()
        orig = link.send_feature
        link.send_feature = lambda buf: (sent.append(bytes(buf)), orig(buf))[1]
        ctrl = ReactiveLedController(link=link, min_interval=0.0)
        res = ctrl.update(
            {"shift_held": True},
            enabled=True,
            led_id=12,
            rules={"shift": {"rgb": [7, 0, 0], "mode": "ultra_fast"}},
            now=1.0,
        )
        self.assertIsNotNone(res)
        self.assertEqual(res["reactive_state"], "shift")
        self.assertEqual(sent[0][8], 12)  # led_id
        self.assertEqual(sent[0][9] & 0x07, 7)  # red channel = 7

        # Macro step kinds: press, wait, release, tap
        b = self._make_bridge(tm_mode=False)
        b.ui = _FakeUi()
        b.emit_telemetry = lambda: None
        b._macro_queue = []
        b.config["macros"] = {
            "seq": {
                "steps": [
                    {"kind": "press", "action": "A", "delay_ms": 50},
                    {"kind": "wait", "delay_ms": 100},
                    {"kind": "release", "action": "A", "delay_ms": 40},
                    {"kind": "tap", "action": "B", "hold_ms": 30, "delay_ms": 50},
                ]
            }
        }
        b.trigger_macro("seq", now=10.0)
        acts = [(round(ts - 10.0, 3), act, val) for ts, act, val in b._macro_queue]
        # Note: tick_timers(now=10.0) runs at end of trigger_macro, popping t=10.0 press A immediately
        self.assertTrue(any(act == "A" and val == 0 and ts >= 0.14 for ts, act, val in acts))
        self.assertTrue(any(act == "B" and val == 1 and ts >= 0.18 for ts, act, val in acts))
        self.assertTrue(any(act == "B" and val == 0 and ts >= 0.21 for ts, act, val in acts))

    def test_steam_discovery_and_direct_sim_save(self):
        from port.steam_discovery import discover_installed_sims, parse_vdf_paths, save_sim_export_to_dir

        vdf = '''
        "libraryfolders" {
            "0" { "path" "/home/user/.local/share/Steam" }
            "1" { "path" "/mnt/games\\\\SteamLibrary" }
        }
        '''
        paths = parse_vdf_paths(vdf)
        self.assertEqual(paths, ["/home/user/.local/share/Steam", "/mnt/games\\SteamLibrary"])

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td) / "Steam"
            sapps = root / "steamapps"
            (sapps / "compatdata" / "359320" / "pfx" / "drive_c/users/steamuser/AppData/Local/Frontier Developments/Elite Dangerous/Options/Bindings").mkdir(parents=True)
            (sapps / "appmanifest_359320.acf").write_text('"AppState" { "name" "Elite Dangerous" }', encoding="utf-8")
            (sapps / "libraryfolders.vdf").write_text(f'"libraryfolders" {{ "0" {{ "path" "{root}" }} }}', encoding="utf-8")

            res = discover_installed_sims([str(root)])
            self.assertEqual(len(res["installed_sims"]), 1)
            self.assertEqual(res["installed_sims"][0]["watcher"], "EliteDangerous64")
            self.assertTrue(res["export_dirs"]["elite"].endswith("Options/Bindings"))

            out_dir = pathlib.Path(td) / "out"
            out_dir.mkdir()
            cfg = {"settings": {"deadzone": 0.04}, "stick": {"axes": {"ABS_X": "LX"}, "buttons": {"1": "A"}}}
            s1 = save_sim_export_to_dir(cfg, "dcs", str(out_dir))
            self.assertTrue(pathlib.Path(s1["path"]).is_file())
            self.assertEqual(s1["backup_path"], "")
            s2 = save_sim_export_to_dir(cfg, "dcs", str(out_dir))
            self.assertTrue(s2["backup_path"].endswith(".bak"))

    def test_axis_bands_button_ramps_and_asymmetric_curves(self):
        from evdev import ecodes
        mod = self.hotas_mod

        # Asymmetric curves: positive expo=2.0 vs negative neg_expo=1.0
        pos_v = mod.scale_axis_centered(3071, 0, 4095, deadzone=0.0, expo=2.0, neg_expo=1.0)
        neg_v = mod.scale_axis_centered(1024, 0, 4095, deadzone=0.0, expo=2.0, neg_expo=1.0)
        self.assertGreater(abs(neg_v), abs(pos_v))

        # Axis bands pure helper
        bands = [{"side": "stick", "axis": "ABS_Z", "min": 0.7, "max": 1.0, "action": "KB_F", "enabled": True}]
        self.assertEqual(mod.evaluate_axis_bands(0.5, bands), [])
        self.assertEqual(len(mod.evaluate_axis_bands(0.85, bands)), 1)

        # Ramp pure helper
        self.assertAlmostEqual(mod.step_button_ramp(0.5, 1, 0.5, 0.1), 0.55)
        self.assertEqual(mod.step_button_ramp(0.98, 1, 0.5, 0.1), 1.0)

        # Bridge integration: axis band enter/exit + button ramp hold/reset
        b = self._make_bridge(tm_mode=False)
        b.ui = _FakeUi()
        b.emit_telemetry = lambda: None
        b._active_axis_bands = {}
        b._ramp_values = {1: 0.5, 2: 0.5}
        b._ramp_dirs = {1: 0, 2: 0}
        b._last_ramp_tick = 0.0
        b.output_mode = "hotas"
        b.config["axis_bands"] = bands
        b.config["button_ramps"] = [{"id": 1, "target_axis": "AUX_SLIDER", "rate": 1.0, "default_val": 0.5}]
        b.axis_ranges["stick"]["ABS_Z"] = (0, 4095)
        b.handle_device_event("stick", _FakeEv(ecodes.EV_ABS, ecodes.ABS_Z, 3600))
        self.assertEqual(b._active_axis_bands.get(0), "KB_F")
        b.handle_device_event("stick", _FakeEv(ecodes.EV_ABS, ecodes.ABS_Z, 500))
        self.assertNotIn(0, b._active_axis_bands)

        b.apply_action("RAMP_1_INC", 1)
        b._last_ramp_tick = 1.0
        b.tick_timers(now=1.05)
        self.assertGreater(b._ramp_values[1], 0.53)
        b.apply_action("RAMP_1_INC", 0)
        b.apply_action("RAMP_1_RESET", 1)
        self.assertAlmostEqual(b._ramp_values[1], 0.5)

    def test_audio_themes_custom_wav_and_tray_helpers(self):
        mod = self.hotas_mod
        for theme in ("subtle", "fighter", "scifi"):
            p = mod._ensure_cue_wav("dial", theme=theme)
            self.assertIsNotNone(p)
            self.assertTrue(pathlib.Path(p).is_file())
            self.assertGreater(pathlib.Path(p).stat().st_size, 44)

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
            tf.write(b"RIFFtest")
            custom_p = tf.name
        try:
            self.assertEqual(mod._ensure_cue_wav("dial", custom_map={"dial": custom_p}), custom_p)
        finally:
            os.unlink(custom_p)

        spec = importlib.util.spec_from_file_location("vkb_tray_test", ROOT / "vkb-tray.py")
        tray_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tray_mod)
        self.assertIn("Virtual HOTAS", tray_mod.status_label_for_state({"bridge_running": True, "output_mode": "hotas"}))
        self.assertIn("Paused", tray_mod.status_label_for_state({"bridge_running": True, "paused": True}))
        self.assertIn("Stopped", tray_mod.status_label_for_state({"bridge_running": False}))

    def test_sim_telemetry_elite_dcs_and_reactive_leds(self):
        from port.led import compute_reactive_led_entries
        from port.sim_telemetry import (
            ELITE_FLAGS,
            SimTelemetryReader,
            generate_dcs_export_lua,
            parse_dcs_udp_packet,
            parse_elite_status,
        )

        flags = ELITE_FLAGS["landing_gear"] | ELITE_FLAGS["hardpoints"] | ELITE_FLAGS["overheating"]
        es = parse_elite_status(json.dumps({"Flags": flags, "Pips": [4, 2, 6]}))
        self.assertTrue(es["connected"])
        self.assertEqual(es["sim"], "elite")
        self.assertTrue(es["gear"])
        self.assertTrue(es["hardpoints"])
        self.assertTrue(es["master_caution"])
        self.assertEqual(es["pips"], [4, 2, 6])

        dcs = parse_dcs_udp_packet(json.dumps({"sim": "dcs", "aircraft": "F-16C", "gear": True, "flaps": True, "afterburner": True}).encode())
        self.assertIsNotNone(dcs)
        self.assertEqual(dcs["aircraft"], "F-16C")
        self.assertTrue(dcs["afterburner"])
        self.assertIsNone(parse_dcs_udp_packet(b"{bad"))
        self.assertIn("LuaExportAfterNextFrame", generate_dcs_export_lua(47999))

        with tempfile.TemporaryDirectory() as td:
            sp = pathlib.Path(td) / "Status.json"
            sp.write_text(json.dumps({"Flags": ELITE_FLAGS["landing_gear"] | ELITE_FLAGS["supercruise"]}), encoding="utf-8")
            reader = SimTelemetryReader()
            try:
                st = reader.poll(enabled=True, port=0, elite_path=str(sp), now=10.0)
                self.assertTrue(st["connected"])
                self.assertTrue(st["gear"])
                self.assertTrue(st["supercruise"])
            finally:
                reader.close()

        # Sim-synced reactive LED priorities
        self.assertEqual(compute_reactive_led_entries({"sim_telemetry": {"connected": True, "master_caution": True}})[0], "sim_caution")
        self.assertEqual(compute_reactive_led_entries({"sim_telemetry": {"connected": True, "hardpoints": True}})[0], "sim_hardpoints")
        self.assertEqual(compute_reactive_led_entries({"sim_telemetry": {"connected": True, "gear": True}})[0], "sim_gear")
        self.assertEqual(compute_reactive_led_entries({"sim_telemetry": {"connected": True, "supercruise": True}})[0], "sim_supercruise")
        self.assertEqual(compute_reactive_led_entries({"paused": True, "sim_telemetry": {"connected": True, "master_caution": True}})[0], "paused")

    def test_axis_jitter_and_polling_rate_profiler(self):
        from evdev import ecodes
        mod = self.hotas_mod

        samples = [(1.0 + i * 0.01, 2048 + (10 if i % 2 == 0 else -10)) for i in range(11)]
        st = mod.compute_axis_profiler_stats(samples, 0, 4095)
        self.assertAlmostEqual(st["hz"], 100.0, delta=1.0)
        self.assertEqual(st["span"], 20)
        self.assertGreater(st["jitter_pct"], 0.0)
        self.assertGreaterEqual(st["recommended_deadzone"], 0.01)
        self.assertEqual(len(st["recent"]), 11)

        b = self._make_bridge(tm_mode=False)
        b.ui = _FakeUi()
        b._prof_samples = {}
        from collections import deque
        b._prof_event_ts = deque(maxlen=128)
        b.axis_ranges["stick"]["ABS_X"] = (0, 4095)
        for i in range(5):
            b.handle_device_event("stick", _FakeEv(ecodes.EV_ABS, ecodes.ABS_X, 2048 + i), now=2.0 + i * 0.01)
        prof = b._build_profiler_payload(now=2.05)
        self.assertIn("stick:ABS_X", prof["axes"])
        self.assertGreater(prof["hz"], 50.0)

    def test_diagnostic_bundle_redaction_and_zip_endpoint(self):
        import io
        import socket
        import threading
        import urllib.request
        import zipfile
        from unittest import mock
        from port.diagnostics_bundle import build_diagnostic_bundle_zip, redact_obj, redact_sensitive_text

        sample = (
            "Path /home/pilot42/Games/config.json and C:\\Users\\pilot42\\Saved "
            "email pilot42@example.com token ghp_1234567890abcdef1234 "
            "Authorization: Bearer supersecret123 FIREBASE_TOKEN=abc123xyz"
        )
        red = redact_sensitive_text(sample, home_dir="/home/pilot42", username="pilot42")
        self.assertNotIn("/home/pilot42", red)
        self.assertNotIn("pilot42@example.com", red)
        self.assertNotIn("ghp_1234567890abcdef1234", red)
        self.assertNotIn("supersecret123", red)
        self.assertNotIn("abc123xyz", red)
        self.assertIn("<redacted-email>", red)
        self.assertIn("<redacted-token>", red)

        obj_red = redact_obj(
            {"path": "/home/pilot42/test", "items": ["pilot42@example.com", 42, True, None]},
            home_dir="/home/pilot42",
            username="pilot42",
        )
        self.assertEqual(obj_red["path"], "~/test")
        self.assertEqual(obj_red["items"], ["<redacted-email>", 42, True, None])

        with tempfile.NamedTemporaryFile("w", suffix=".log", delete=False) as tf:
            tf.write("bridge ok\npath=/home/pilot42/vkb.json token=ghp_abcdefghijklmnop\n")
            log_path = tf.name
        try:
            fname, zbytes = build_diagnostic_bundle_zip(
                app_version="0.3.5",
                build_id="deadbeef",
                diagnostics={"summary": {"pass": 3, "warn": 1, "fail": 0}, "checks": [{"status": "warn", "label": "Steam", "detail": "/home/pilot42"}]},
                setup_status={"desktop_path": "/home/pilot42/.local/share/applications/vkb.desktop"},
                active_config={"settings": {"output_mode": "xbox", "elite_status_path": "/home/pilot42/Status.json"}},
                profile_names=["default"],
                last_input={"devices": {"stick": "Gladiator EVO R"}},
                bridge_log_path=log_path,
                home_dir="/home/pilot42",
                username="pilot42",
            )
        finally:
            os.unlink(log_path)

        self.assertTrue(fname.startswith("vkb-flightdeck-diag-0.3.5-"))
        self.assertTrue(fname.endswith(".zip"))
        with zipfile.ZipFile(io.BytesIO(zbytes), "r") as zf:
            names = set(zf.namelist())
            for expected in (
                "README.txt", "summary.json", "diagnostics.json", "setup_status.json",
                "active_config.json", "last_input.json", "bridge_log_tail.txt", "issue_template.md",
            ):
                self.assertIn(expected, names)
            log_txt = zf.read("bridge_log_tail.txt").decode("utf-8")
            self.assertNotIn("/home/pilot42", log_txt)
            self.assertNotIn("ghp_abcdefghijklmnop", log_txt)
            self.assertIn("<redacted-token>", log_txt)
            issue_txt = zf.read("issue_template.md").decode("utf-8")
            self.assertIn("Gladiator EVO R", issue_txt)
            self.assertIn("WARN", issue_txt)

        spec = importlib.util.spec_from_file_location("vkb_cfg_diag", ROOT / "vkb-ac8-configurator.py")
        cfg_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cfg_mod)
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(cfg_mod, "CONFIG_DIR", td), \
                 mock.patch.object(cfg_mod, "CONFIG_PATH", os.path.join(td, "bindings.json")), \
                 mock.patch.object(cfg_mod, "PROFILES_DIR", os.path.join(td, "profiles")):
                srv = cfg_mod.create_server("127.0.0.1", 0)
                t = threading.Thread(target=srv.serve_forever, daemon=True)
                t.start()
                try:
                    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                    with op.open(f"http://127.0.0.1:{srv.server_address[1]}/api/diagnostics/bundle", timeout=5) as resp:
                        self.assertEqual(resp.status, 200)
                        self.assertEqual(resp.headers.get("Content-Type"), "application/zip")
                        body = resp.read()
                    with zipfile.ZipFile(io.BytesIO(body), "r") as zf:
                        summary = json.loads(zf.read("summary.json").decode("utf-8"))
                        self.assertEqual(summary["app_version"], cfg_mod.APP_VERSION)
                finally:
                    srv.shutdown()
                    srv.server_close()
                    t.join(timeout=2)

    def test_sim_telemetry_starcitizen_xplane_and_msfs(self):
        import socket
        import struct
        from port.sim_telemetry import (
            SimTelemetryReader,
            generate_msfs_bridge_script,
            parse_sim_udp_packet,
            parse_starcitizen_log_lines,
            parse_xplane_udp_packet,
        )

        sc = parse_starcitizen_log_lines([
            "<2026-12-26> [Vehicle Control Flow] Granted vehicle=AEGS_Gladius",
            "<2026-12-26> Landing Gear deployed",
            "<2026-12-26> Quantum drive spooling",
            "<2026-12-26> Master mode switched to SCM combat",
            "<2026-12-26> IFCS decoupled=1",
            "<2026-12-26> Heat warning overheat",
        ])
        self.assertTrue(sc["connected"])
        self.assertEqual(sc["sim"], "starcitizen")
        self.assertEqual(sc["aircraft"], "AEGS_Gladius")
        self.assertTrue(sc["gear"])
        self.assertTrue(sc["supercruise"])
        self.assertTrue(sc["hardpoints"])
        self.assertTrue(sc["fa_off"])
        self.assertTrue(sc["overheating"])
        self.assertTrue(sc["master_caution"])

        sc = parse_starcitizen_log_lines([
            "<2026-12-26> Landing Gear retracted",
            "<2026-12-26> Quantum travel exit complete",
            "<2026-12-26> Master mode switched to NAV",
            "<2026-12-26> IFCS decoupled=0",
            "<2026-12-26> Heat warning cleared",
            "<2026-12-26> Landing complete touchdown",
        ], sc)
        self.assertFalse(sc["gear"])
        self.assertFalse(sc["supercruise"])
        self.assertFalse(sc["hardpoints"])
        self.assertFalse(sc["fa_off"])
        self.assertFalse(sc["overheating"])
        self.assertFalse(sc["master_caution"])
        self.assertTrue(sc["landed"])
        sc = parse_starcitizen_log_lines(["<2026-12-26> Liftoff"], sc)
        self.assertFalse(sc["landed"])

        # X-Plane binary DATA packet
        xp_pkt = (
            b"DATA\x00"
            + struct.pack("<i8f", 13, 0.0, 0.0, 0.0, 0.5, 0.0, 0.4, 0.0, 0.0)
            + struct.pack("<i8f", 14, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
            + struct.pack("<i8f", 42, 0.8, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
            + struct.pack("<i8f", 127, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
        )
        xp = parse_xplane_udp_packet(xp_pkt)
        self.assertIsNotNone(xp)
        self.assertEqual(xp["sim"], "xplane")
        self.assertTrue(xp["flaps"])
        self.assertTrue(xp["airbrake"])
        self.assertTrue(xp["gear"])
        self.assertTrue(xp["afterburner"])
        self.assertTrue(xp["master_caution"])
        self.assertIsNone(parse_xplane_udp_packet(b"BAD!"))

        # Unified UDP parser for X-Plane binary & MSFS JSON
        self.assertEqual(parse_sim_udp_packet(xp_pkt)["sim"], "xplane")
        msfs = parse_sim_udp_packet(json.dumps({
            "sim": "msfs", "aircraft": "C172", "gear": True, "flaps": True, "airbrake": False,
        }).encode("utf-8"))
        self.assertEqual(msfs["sim"], "msfs")
        self.assertEqual(msfs["aircraft"], "C172")
        self.assertTrue(msfs["flaps"])

        bridge_py = generate_msfs_bridge_script(47999)
        self.assertIn("SimConnect", bridge_py)
        self.assertIn("47999", bridge_py)

        # Reader: incremental Star Citizen Game.log + live localhost X-Plane UDP
        with tempfile.TemporaryDirectory() as td:
            log_p = pathlib.Path(td) / "Game.log"
            log_p.write_text("<1> OnEnterVehicle vehicle=ANVL_Arrow\n", encoding="utf-8")
            reader = SimTelemetryReader(udp_timeout_s=5.0)
            try:
                st1 = reader.poll(enabled=True, port=0, sc_log_path=str(log_p), now=1.0)
                self.assertEqual(st1["sim"], "starcitizen")
                self.assertEqual(st1["aircraft"], "ANVL_Arrow")

                with open(log_p, "a", encoding="utf-8") as fh:
                    fh.write("<2> Landing gear deployed\n")
                st2 = reader.poll(enabled=True, port=0, sc_log_path=str(log_p), now=2.0)
                self.assertTrue(st2["gear"])

                # Pick an ephemeral UDP port and bind reader to it
                probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                probe.bind(("127.0.0.1", 0))
                free_port = probe.getsockname()[1]
                probe.close()

                reader.poll(enabled=True, port=free_port, sc_log_path=str(log_p), now=3.0)
                sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                try:
                    sender.sendto(xp_pkt, ("127.0.0.1", free_port))
                finally:
                    sender.close()
                st3 = reader.poll(enabled=True, port=free_port, sc_log_path=str(log_p), now=3.1)
                self.assertEqual(st3["sim"], "xplane")
                self.assertTrue(st3["afterburner"])
            finally:
                reader.close()

    def test_community_profile_library_and_http_api(self):
        import threading
        import urllib.error
        import urllib.request
        from unittest import mock
        from port.profile_library import (
            COMMUNITY_PROFILES,
            build_library_config,
            get_library_profile,
            list_library_profiles,
        )
        from port.share import decode_share_code, encode_share_code

        self.assertEqual(len(COMMUNITY_PROFILES), 8)
        self.assertGreaterEqual(len(list_library_profiles(category="Space Sim")), 3)
        self.assertTrue(any(p["id"] == "dcs-fa18c-modern" for p in list_library_profiles(query="fa18c")))

        spec = importlib.util.spec_from_file_location("vkb_cfg_lib", ROOT / "vkb-ac8-configurator.py")
        cfg_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cfg_mod)

        base = json.loads(json.dumps(cfg_mod.DEFAULT_CONFIG))
        base["pdf_slots"]["stick"]["CUSTOM_SLOT"] = {"type": "btn", "btn": "42"}
        base["axis_cal"] = {"stick": {"ABS_X": {"min": 10, "max": 4000, "center": 2000}}}
        base["settings"]["onboarding_done"] = True

        for entry in COMMUNITY_PROFILES:
            merged = cfg_mod.normalize_config(build_library_config(entry["id"], base))
            self.assertEqual(merged["pdf_slots"]["stick"]["CUSTOM_SLOT"]["btn"], "42")
            self.assertEqual(merged["axis_cal"]["stick"]["ABS_X"]["min"], 10)
            self.assertTrue(merged["settings"]["onboarding_done"])
            code = encode_share_code(merged)
            self.assertTrue(code.startswith("VKB1:"))
            decoded = decode_share_code(code)
            self.assertEqual(decoded["settings"]["game"], entry["game"])

        self.assertIsNone(get_library_profile("does-not-exist"))

        with tempfile.TemporaryDirectory() as td:
            pdir = os.path.join(td, "profiles")
            cpath = os.path.join(td, "bindings.json")
            with mock.patch.object(cfg_mod, "CONFIG_DIR", td), \
                 mock.patch.object(cfg_mod, "CONFIG_PATH", cpath), \
                 mock.patch.object(cfg_mod, "PROFILES_DIR", pdir):
                srv = cfg_mod.create_server("127.0.0.1", 0)
                t = threading.Thread(target=srv.serve_forever, daemon=True)
                t.start()
                base_url = f"http://127.0.0.1:{srv.server_address[1]}"
                op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                try:
                    with op.open(f"{base_url}/api/library", timeout=5) as resp:
                        lib = json.loads(resp.read().decode("utf-8"))
                    self.assertEqual(len(lib["profiles"]), 8)

                    with op.open(f"{base_url}/api/library/item?id=dcs-fa18c-modern", timeout=5) as resp:
                        item = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(item["share_code"].startswith("VKB1:"))
                    self.assertEqual(item["config"]["settings"]["game"], "dcs")

                    with self.assertRaises(urllib.error.HTTPError) as ctx:
                        op.open(f"{base_url}/api/library/item?id=missing", timeout=5)
                    self.assertEqual(ctx.exception.code, 404)
                    ctx.exception.close()

                    req = urllib.request.Request(
                        f"{base_url}/api/library/install",
                        data=json.dumps({"id": "msfs-ga-precision", "apply_active": True, "save_as": "msfs-test"}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with op.open(req, timeout=5) as resp:
                        inst = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(inst["ok"])
                    self.assertEqual(inst["saved_name"], "msfs-test")
                    self.assertTrue(os.path.isfile(os.path.join(pdir, "msfs-test.json")))
                    saved_active = json.loads(pathlib.Path(cpath).read_text(encoding="utf-8"))
                    self.assertEqual(saved_active["settings"]["game"], "msfs")
                finally:
                    srv.shutdown()
                    srv.server_close()
                    t.join(timeout=2)

    def test_offline_input_simulator_and_api(self):
        import threading
        import urllib.request
        from unittest import mock
        from port.simulator import simulate_inputs

        cfg = {
            "settings": {"output_mode": "xbox", "deadzone": 0.05, "expo": 1.0, "smart_high_g": True, "throttle_center": 0.5, "throttle_deadband": 0.05},
            "stick": {"buttons": {"1": "A", "2": "SHIFT"}, "shift_buttons": {"1": "FLARES"}, "axes": {"ABS_X": "LX", "ABS_Y": "LY"}},
            "throttle": {"buttons": {}, "axes": {"ABS_X": "THROTTLE"}},
            "throttle_detents": {"enabled": True, "zones": [{"name": "Afterburner", "pos": 0.85, "width": 0.05, "mode": "above", "snap": 0.85, "action": "RT"}]},
            "axis_bands": [{"side": "throttle", "axis": "ABS_X", "min": 0.75, "max": 1.0, "action": "KB_F", "enabled": True}],
        }
        res = simulate_inputs(cfg, {"stick_x": 0.02, "stick_y": 0.95, "twist": 0.5, "throttle": 0.92, "pressed": [{"side": "stick", "btn": "1"}, {"side": "stick", "btn": "2"}]})
        self.assertTrue(res["sim_active"])
        self.assertEqual(res["xbox"]["lx"], 0)  # inside 5% deadzone
        self.assertGreater(res["xbox"]["ly"], 30000)
        self.assertTrue(res["shift_held"])
        self.assertIn("FLARES", res["xbox"]["buttons"])
        self.assertIn("HIGH_G", res["xbox"]["buttons"])
        self.assertIn("KB_F", res["active_bands"])
        self.assertIn("Afterburner", res["active_detents"])
        self.assertEqual(res["xbox"]["rt"], 255)
        self.assertEqual(res["reactive_state"], "shift")

        spec = importlib.util.spec_from_file_location("vkb_cfg_sim", ROOT / "vkb-ac8-configurator.py")
        cfg_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cfg_mod)
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(cfg_mod, "CONFIG_DIR", td), \
                 mock.patch.object(cfg_mod, "CONFIG_PATH", os.path.join(td, "bindings.json")), \
                 mock.patch.object(cfg_mod, "PROFILES_DIR", os.path.join(td, "profiles")):
                srv = cfg_mod.create_server("127.0.0.1", 0)
                t = threading.Thread(target=srv.serve_forever, daemon=True)
                t.start()
                base_url = f"http://127.0.0.1:{srv.server_address[1]}"
                op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                try:
                    req = urllib.request.Request(
                        f"{base_url}/api/sim-input",
                        data=json.dumps({"config": cfg, "state": {"stick_x": 0.8, "throttle": 0.9}, "active": True}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with op.open(req, timeout=5) as resp:
                        out = json.loads(resp.read().decode("utf-8"))
                    self.assertIn("Afterburner", out["active_detents"])
                    with op.open(f"{base_url}/api/last-input", timeout=5) as resp:
                        li = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(li["sim_active"])
                    self.assertIn("Afterburner", li["active_detents"])
                    rreq = urllib.request.Request(f"{base_url}/api/sim-input/reset", data=b"{}", headers={"Content-Type": "application/json"}, method="POST")
                    with op.open(rreq, timeout=5) as resp:
                        self.assertTrue(json.loads(resp.read().decode("utf-8"))["ok"])
                    with op.open(f"{base_url}/api/last-input", timeout=5) as resp:
                        self.assertFalse(json.loads(resp.read().decode("utf-8"))["sim_active"])
                finally:
                    srv.shutdown()
                    srv.server_close()
                    t.join(timeout=2)

    def test_shift_toggle_and_ema_smoothing(self):
        mod = self.hotas_mod
        self.assertEqual(mod.apply_ema_smooth(100.0, 200.0, 0.0), 200.0)
        self.assertAlmostEqual(mod.apply_ema_smooth(100.0, 200.0, 0.5), 150.0)
        self.assertAlmostEqual(mod.apply_ema_smooth(None, 200.0, 0.75), 200.0)

        b = self._make_bridge(tm_mode=False)
        b.ui = _FakeUi()
        b.emit_telemetry = lambda: None
        b._ema_state = {}
        b.config.setdefault("settings", {})["axis_smoothing"] = 0.5
        self.assertEqual(b._smooth_raw_axis("stick", "ABS_X", "LX", 100), 100)
        self.assertEqual(b._smooth_raw_axis("stick", "ABS_X", "LX", 200), 150)
        b.config["axis_curves"] = {"LX": {"smoothing": 0.0}}
        self.assertEqual(b._smooth_raw_axis("stick", "ABS_X", "LX", 250), 250)

        b.shift_held = False
        b.apply_action("SHIFT_TOGGLE", 1)
        self.assertTrue(b.shift_held)
        b.apply_action("SHIFT_TOGGLE", 0)
        self.assertTrue(b.shift_held)  # stays latched on release
        b.apply_action("SHIFT_TOGGLE", 1)
        self.assertFalse(b.shift_held)

    def test_external_profile_importers_gremlin_elite_dcs_and_api(self):
        import threading
        import urllib.request
        from unittest import mock
        from port.sim_export import export_dcs_diff_lua, export_elite_binds
        from port.sim_import import (
            apply_imported_patch,
            auto_import_external_profile,
            import_dcs_diff_lua,
            import_elite_binds,
            import_joystick_gremlin_xml,
        )

        gremlin_xml = """<profile version="10"><devices>
          <device name="VKBsim Gladiator EVO R" device-guid="{1111}">
            <mode name="Default">
              <button id="1"><container type="basic"><action-set><remap button="1"/></action-set></container></button>
              <button id="2"><container type="basic"><action-set><map-to-keyboard><key scan-code="34"/></map-to-keyboard></action-set></container></button>
              <axis id="1"><container type="basic"><action-set><remap axis="1"/></action-set></container><response-curve><deadzone low="-0.06" high="0.06"/></response-curve></axis>
            </mode>
          </device>
          <device name="STECS Modern Throttle Mini" device-guid="{2222}">
            <mode name="Default">
              <axis id="3"><container type="basic"><action-set><remap axis="3"/></action-set></container></axis>
            </mode>
          </device>
        </devices></profile>"""
        g = import_joystick_gremlin_xml(gremlin_xml)
        self.assertEqual(g["format"], "joystick_gremlin")
        self.assertEqual(g["patch"]["stick"]["buttons"]["1"], "A")
        self.assertEqual(g["patch"]["stick"]["buttons"]["2"], "KB_G")
        self.assertEqual(g["patch"]["throttle"]["axes"]["ABS_Z"], "THROTTLE")
        self.assertAlmostEqual(g["patch"]["axis_curves"]["LX"]["deadzone"], 0.06)

        src_cfg = {
            "settings": {"deadzone": 0.05, "invert_y": True},
            "stick": {"axes": {"ABS_X": "LX", "ABS_Y": "LY", "ABS_RZ": "TWIST_YAW"}, "buttons": {"1": "A", "3": "B", "4": "X"}},
            "throttle": {"axes": {"ABS_X": "THROTTLE"}, "buttons": {"13": "FLARES"}},
        }
        ed_xml = export_elite_binds(src_cfg)
        ed = import_elite_binds(ed_xml)
        self.assertEqual(ed["format"], "elite_binds")
        self.assertGreaterEqual(ed["mapped_axes"], 3)
        self.assertGreaterEqual(ed["mapped_buttons"], 3)
        self.assertTrue(ed["patch"]["settings"]["invert_y"])

        dcs_lua = export_dcs_diff_lua(src_cfg)
        dcs = import_dcs_diff_lua(dcs_lua)
        self.assertEqual(dcs["format"], "dcs_diff_lua")
        self.assertGreaterEqual(dcs["mapped_axes"], 3)
        self.assertGreaterEqual(dcs["mapped_buttons"], 3)

        self.assertEqual(auto_import_external_profile(gremlin_xml)["format"], "joystick_gremlin")
        self.assertEqual(auto_import_external_profile(ed_xml)["format"], "elite_binds")
        self.assertEqual(auto_import_external_profile(dcs_lua)["format"], "dcs_diff_lua")

        base = {"settings": {"onboarding_done": True}, "pdf_slots": {"stick": {"X": {"type": "btn", "btn": "9"}}}, "axis_cal": {"stick": {"ABS_X": {"min": 1, "max": 99, "center": 50}}}}
        merged = apply_imported_patch(base, g["patch"])
        self.assertEqual(merged["pdf_slots"]["stick"]["X"]["btn"], "9")
        self.assertEqual(merged["axis_cal"]["stick"]["ABS_X"]["min"], 1)
        self.assertTrue(merged["settings"]["onboarding_done"])

        spec = importlib.util.spec_from_file_location("vkb_cfg_ext", ROOT / "vkb-ac8-configurator.py")
        cfg_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cfg_mod)
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(cfg_mod, "CONFIG_DIR", td), \
                 mock.patch.object(cfg_mod, "CONFIG_PATH", os.path.join(td, "bindings.json")), \
                 mock.patch.object(cfg_mod, "PROFILES_DIR", os.path.join(td, "profiles")):
                srv = cfg_mod.create_server("127.0.0.1", 0)
                t = threading.Thread(target=srv.serve_forever, daemon=True)
                t.start()
                op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                try:
                    req = urllib.request.Request(
                        f"http://127.0.0.1:{srv.server_address[1]}/api/import/external",
                        data=json.dumps({"text": ed_xml, "filename": "Custom.binds", "format": "auto", "apply": True}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with op.open(req, timeout=5) as resp:
                        out = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(out["ok"])
                    self.assertEqual(out["format"], "elite_binds")
                finally:
                    srv.shutdown()
                    srv.server_close()
                    t.join(timeout=2)

    def test_config_snapshots_time_machine_and_api(self):
        import threading
        import urllib.request
        from unittest import mock
        from port.snapshots import create_snapshot, delete_snapshot, list_snapshots, load_snapshot

        with tempfile.TemporaryDirectory() as td:
            sdir = os.path.join(td, "snapshots")
            for i in range(4):
                create_snapshot(sdir, {"settings": {"game": f"g{i}"}}, reason=f"r{i}", max_keep=3)
            snaps = list_snapshots(sdir)
            self.assertEqual(len(snaps), 3)  # pruned oldest
            loaded = load_snapshot(sdir, snaps[0]["id"])
            self.assertEqual(loaded["config"]["settings"]["game"], "g3")
            with self.assertRaises(ValueError):
                load_snapshot(sdir, "../escape")
            self.assertTrue(delete_snapshot(sdir, snaps[0]["id"]))
            self.assertEqual(len(list_snapshots(sdir)), 2)

        spec = importlib.util.spec_from_file_location("vkb_cfg_snap", ROOT / "vkb-ac8-configurator.py")
        cfg_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cfg_mod)
        with tempfile.TemporaryDirectory() as td:
            cpath = os.path.join(td, "bindings.json")
            with mock.patch.object(cfg_mod, "CONFIG_DIR", td), \
                 mock.patch.object(cfg_mod, "CONFIG_PATH", cpath), \
                 mock.patch.object(cfg_mod, "PROFILES_DIR", os.path.join(td, "profiles")):
                c1 = json.loads(json.dumps(cfg_mod.DEFAULT_CONFIG))
                c1["settings"]["game"] = "ac8"
                cfg_mod.save_config(c1)
                c2 = json.loads(json.dumps(c1))
                c2["settings"]["game"] = "dcs"
                cfg_mod.save_config(c2)  # should snapshot c1 (ac8)

                srv = cfg_mod.create_server("127.0.0.1", 0)
                t = threading.Thread(target=srv.serve_forever, daemon=True)
                t.start()
                base_url = f"http://127.0.0.1:{srv.server_address[1]}"
                op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                try:
                    with op.open(f"{base_url}/api/snapshots", timeout=5) as resp:
                        sl = json.loads(resp.read().decode("utf-8"))["snapshots"]
                    self.assertEqual(len(sl), 1)
                    self.assertEqual(sl[0]["game"], "ac8")
                    sid = sl[0]["id"]

                    req = urllib.request.Request(
                        f"{base_url}/api/snapshots/restore",
                        data=json.dumps({"id": sid}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with op.open(req, timeout=5) as resp:
                        rd = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(rd["ok"])
                    self.assertEqual(rd["config"]["settings"]["game"], "ac8")

                    dreq = urllib.request.Request(
                        f"{base_url}/api/snapshots/delete",
                        data=json.dumps({"id": sid}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with op.open(dreq, timeout=5) as resp:
                        self.assertTrue(json.loads(resp.read().decode("utf-8"))["removed"])
                finally:
                    srv.shutdown()
                    srv.server_close()
                    t.join(timeout=2)

    def test_v037_simulator_polish_kneeboard_diagram_and_diff_previews(self):
        import threading
        import urllib.request
        from unittest import mock
        from port.share import render_kneeboard_diagram_svg
        from port.sim_export import export_elite_binds
        from port.simulator import simulate_inputs

        cfg_mod = _load_configurator()

        # 1. Verify UnifiedFlightDeckTests isolates CONFIG_DIR from ~/.config/vkb-ac8-hotas
        real_home_cfg = os.path.realpath(os.path.expanduser("~/.config/vkb-ac8-hotas"))
        uf = UnifiedFlightDeckTests("test_flightdeck_root_includes_hardware_bench_tab_and_meta")
        uf.setUpClass()
        uf.setUp()
        try:
            self.assertNotEqual(os.path.realpath(uf.cfg_mod.CONFIG_DIR), real_home_cfg)
        finally:
            uf.tearDown()

        # 2. Simulator polish: aux rudder, 8-way POV, ramp stepping
        sim_cfg = {
            "settings": {"output_mode": "hotas", "deadzone": 0.0, "expo": 1.0},
            "stick": {"buttons": {"1": "RAMP_1_INC", "2": "RAMP_1_RESET"}},
            "throttle": {"buttons": {}},
            "button_ramps": [{"id": 1, "target_axis": "RY", "rate": 1.0, "default_val": 0.5}],
        }
        r1 = simulate_inputs(sim_cfg, {
            "aux_rudder": 0.6,
            "hat_x": 1,
            "hat_y": -1,
            "pressed": [{"side": "stick", "btn": "1"}],
            "ramp_values": {"1": 0.5, "2": 0.5},
            "ramp_step_dt": 0.2,
        })
        self.assertEqual(r1["pov_label"], "NE")
        self.assertEqual(r1["xbox"]["dpad"], [1, -1])
        self.assertGreater(r1["xbox"]["rx"], 15000)  # aux rudder drove yaw axis
        self.assertAlmostEqual(r1["ramp_values"]["1"], 0.7, places=3)
        self.assertGreater(r1["xbox"]["ry"], 10000)

        r2 = simulate_inputs(sim_cfg, {
            "pressed": [{"side": "stick", "btn": "2"}],
            "ramp_values": r1["ramp_values"],
            "ramp_step_dt": 0.2,
        })
        self.assertAlmostEqual(r2["ramp_values"]["1"], 0.5, places=3)

        # 3. Kneeboard diagram SVG overlay (unit + HTTP endpoint)
        svg = render_kneeboard_diagram_svg(
            cfg_mod.DEFAULT_CONFIG,
            game_name="AC8",
            side="both",
        )
        self.assertIn("<svg", svg)
        self.assertIn("VKB FlightDeck Diagram Kneeboard", svg)
        self.assertIn("B1", svg)

        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(cfg_mod, "CONFIG_DIR", td), \
                 mock.patch.object(cfg_mod, "CONFIG_PATH", os.path.join(td, "bindings.json")), \
                 mock.patch.object(cfg_mod, "PROFILES_DIR", os.path.join(td, "profiles")):
                srv = cfg_mod.create_server("127.0.0.1", 0)
                t = threading.Thread(target=srv.serve_forever, daemon=True)
                t.start()
                base_url = f"http://127.0.0.1:{srv.server_address[1]}"
                op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                try:
                    with op.open(f"{base_url}/api/kneeboard-diagram.svg?side=both", timeout=5) as resp:
                        self.assertEqual(resp.status, 200)
                        kb_svg = resp.read().decode("utf-8")
                    self.assertIn("data:image/png;base64,", kb_svg)

                    with op.open(f"{base_url}/api/kneeboard-diagram.svg?side=stick", timeout=5) as resp:
                        self.assertEqual(resp.status, 200)
                        self.assertIn("STICK", resp.read().decode("utf-8"))

                    # 4. Diff previews on library item, external import, and snapshot preview
                    with op.open(f"{base_url}/api/library/item?id=dcs-fa18c-modern", timeout=5) as resp:
                        li = json.loads(resp.read().decode("utf-8"))
                    self.assertIn("diff", li)
                    self.assertIn("change_count", li["diff"])

                    c1 = json.loads(json.dumps(cfg_mod.DEFAULT_CONFIG))
                    c1["settings"]["game"] = "ac8"
                    cfg_mod.save_config(c1)
                    c2 = json.loads(json.dumps(c1))
                    c2["settings"]["game"] = "elite"
                    cfg_mod.save_config(c2)

                    with op.open(f"{base_url}/api/snapshots", timeout=5) as resp:
                        sn_data = json.loads(resp.read().decode("utf-8"))
                    self.assertGreaterEqual(len(sn_data["snapshots"]), 1)
                    sid = sn_data["snapshots"][0]["id"]
                    with op.open(f"{base_url}/api/snapshots/preview?id={sid}", timeout=5) as resp:
                        sp_data = json.loads(resp.read().decode("utf-8"))
                    self.assertIn("diff", sp_data)
                    self.assertGreater(sp_data["diff"]["change_count"], 0)

                    imp_req = urllib.request.Request(
                        f"{base_url}/api/import/external",
                        data=json.dumps({
                            "text": export_elite_binds(c1),
                            "filename": "Custom.binds",
                            "format": "auto",
                            "apply": False,
                        }).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with op.open(imp_req, timeout=5) as resp:
                        imp_data = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(imp_data["ok"])
                    self.assertIn("diff", imp_data)
                    self.assertIn("changes", imp_data["diff"])
                finally:
                    srv.shutdown()
                    srv.server_close()
                    t.join(timeout=2)

    def test_v038_kneeboard_layers_auditor_and_headless_cli(self):
        """v0.3.8: Kneeboard diagram side/layer switcher, Binding Coverage Auditor, and Headless CLI."""
        import contextlib
        import io
        import tempfile
        import threading
        import urllib.request
        from unittest import mock
        from port.auditor import apply_audit_suggestion, audit_bindings
        from port.share import render_kneeboard_diagram_svg

        cfg_mod = _load_configurator()

        # 1. Kneeboard diagram SVG layer & side filtering
        cfg_layer = cfg_mod.normalize_config(json.loads(json.dumps(cfg_mod.DEFAULT_CONFIG)))
        cfg_layer["stick"]["buttons"]["1"] = "A"
        cfg_layer["stick"].setdefault("shift_buttons", {})["1"] = "KB_F12"
        svg_norm = render_kneeboard_diagram_svg(cfg_layer, game_name="AC8", side="stick", layer="normal")
        self.assertIn("Layer: Normal Layer", svg_norm)
        self.assertNotIn("KB_F12", svg_norm)
        self.assertNotIn("THROTTLE —", svg_norm)

        svg_shift = render_kneeboard_diagram_svg(cfg_layer, game_name="AC8", side="stick", layer="shift", labels="raw")
        self.assertIn("Layer: Shift Layer", svg_shift)
        self.assertIn("S:KB_F12", svg_shift)
        self.assertIn("#e3b341", svg_shift)

        svg_thr = render_kneeboard_diagram_svg(cfg_layer, game_name="AC8", side="throttle", layer="both")
        self.assertIn("THROTTLE —", svg_thr)
        self.assertNotIn("STICK —", svg_thr)

        # 2. Binding Coverage & Dead-Button Auditor
        sparse_cfg = json.loads(json.dumps(cfg_mod.DEFAULT_CONFIG))
        sparse_cfg["settings"]["game"] = "ac8"
        sparse_cfg["stick"]["buttons"] = {"1": "A", "3": "A"}  # duplicate A on stick; missing B/X/Y/HIGH_G/FLARES
        sparse_cfg["stick"]["shift_buttons"] = {}
        sparse_cfg["stick"]["hat"] = "NONE"
        sparse_cfg["throttle"]["buttons"] = {}
        sparse_cfg["throttle"]["shift_buttons"] = {}
        sparse_cfg["throttle"]["hat"] = "NONE"
        sparse_cfg["macros"] = {"UnusedMacro": {"steps": [{"kind": "tap", "action": "KB_G"}]}}
        sparse_cfg["throttle_detents"] = {"enabled": True, "zones": []}

        rep = audit_bindings(sparse_cfg)
        self.assertEqual(rep["game"], "ac8")
        self.assertGreater(rep["sides"]["stick"]["unbound_count"], 0)
        self.assertGreater(rep["sides"]["throttle"]["unbound_count"], 0)
        missing_labels = [m["label"] for m in rep["essential"]["missing"]]
        self.assertIn("Missile", missing_labels)
        self.assertIn("Flares", missing_labels)
        self.assertIn("D-Pad", missing_labels)
        self.assertIn("UnusedMacro", rep["warnings"]["unused_macros"])
        self.assertTrue(rep["warnings"]["empty_detents"])
        self.assertTrue(any(o["side"] == "stick" and o["action"] == "A" for o in rep["warnings"]["overlaps"]))

        # Apply all auto-assign suggestions and verify missing count drops to 0
        fixed = sparse_cfg
        for m in rep["essential"]["missing"]:
            if m.get("suggestion"):
                fixed = apply_audit_suggestion(fixed, m["suggestion"])
        rep_after = audit_bindings(fixed)
        self.assertEqual(len(rep_after["essential"]["missing"]), 0)
        self.assertEqual(rep_after["essential"]["coverage_pct"], 100.0)

        # 3. HTTP routes (/api/audit GET/POST, /api/kneeboard-diagram.svg?side=&layer=) + Headless CLI
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(cfg_mod, "CONFIG_DIR", td), \
                 mock.patch.object(cfg_mod, "CONFIG_PATH", os.path.join(td, "bindings.json")), \
                 mock.patch.object(cfg_mod, "PROFILES_DIR", os.path.join(td, "profiles")), \
                 mock.patch.object(cfg_mod, "PAUSE_PATH", os.path.join(td, "paused")):
                srv = cfg_mod.create_server("127.0.0.1", 0)
                t = threading.Thread(target=srv.serve_forever, daemon=True)
                t.start()
                port = srv.server_address[1]
                base_url = f"http://127.0.0.1:{port}"
                op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                try:
                    with op.open(f"{base_url}/api/audit", timeout=5) as resp:
                        self.assertEqual(resp.status, 200)
                        aud_get = json.loads(resp.read().decode("utf-8"))
                    self.assertIn("overall_coverage_pct", aud_get)

                    post_req = urllib.request.Request(
                        f"{base_url}/api/audit",
                        data=json.dumps({"config": sparse_cfg}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with op.open(post_req, timeout=5) as resp:
                        aud_post = json.loads(resp.read().decode("utf-8"))
                    self.assertGreater(len(aud_post["essential"]["missing"]), 0)

                    with op.open(f"{base_url}/api/kneeboard-diagram.svg?side=stick&layer=shift", timeout=5) as resp:
                        self.assertEqual(resp.status, 200)
                        body_shift = resp.read().decode("utf-8")
                    self.assertIn("Layer: Shift Layer", body_shift)

                    # Save two profiles and exercise headless CLI flags
                    p_dcs = json.loads(json.dumps(cfg_mod.DEFAULT_CONFIG))
                    p_dcs["settings"]["game"] = "dcs"
                    p_dcs["settings"]["output_mode"] = "thrustmaster"
                    cfg_mod.save_profile("dcs-hornet", p_dcs)
                    cfg_mod.save_profile("ac8-default", cfg_mod.DEFAULT_CONFIG)

                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf):
                        rc = cfg_mod.main(["--list-profiles", "--json"])
                    self.assertEqual(rc, 0)
                    lp = json.loads(buf.getvalue())
                    self.assertEqual(lp["profiles"], ["ac8-default", "dcs-hornet"])

                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf):
                        rc = cfg_mod.main(["--switch-profile", "dcs-hornet", "--json"])
                    self.assertEqual(rc, 0)
                    sw = json.loads(buf.getvalue())
                    self.assertTrue(sw["ok"])
                    self.assertEqual(sw["game"], "dcs")
                    self.assertEqual(cfg_mod.load_config()["settings"]["game"], "dcs")

                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf):
                        rc = cfg_mod.main(["--status", "--port", str(port), "--json"])
                    self.assertEqual(rc, 0)
                    st = json.loads(buf.getvalue())
                    self.assertTrue(st["server_running"])
                    self.assertEqual(st["game"], "dcs")
                    self.assertEqual(st["output_mode"], "thrustmaster")
                    self.assertEqual(st["profile_count"], 2)

                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf):
                        rc = cfg_mod.main(["--switch-profile", "does-not-exist", "--json"])
                    self.assertEqual(rc, 2)
                    err_obj = json.loads(buf.getvalue())
                    self.assertFalse(err_obj["ok"])
                finally:
                    srv.shutdown()
                    srv.server_close()
                    t.join(timeout=2)

    def test_v039_friendly_labels_setup_cli_and_self_updater(self):
        """v0.3.9: Game-friendly kneeboard labels, setup CLI helper, and SHA-256 self-updater."""
        import hashlib
        import io
        import tempfile
        import threading
        import urllib.request
        from unittest import mock
        from port.share import friendly_action_label, render_kneeboard_diagram_svg

        cfg_mod = _load_configurator()

        # 1. Friendly vs raw action labels on Kneeboard Diagram SVG
        self.assertEqual(friendly_action_label("A", "ac8"), "Machine Gun")
        self.assertEqual(friendly_action_label("HIGH_G", "sc"), "Decoupled")
        self.assertEqual(friendly_action_label("MACRO:Landing", "msfs"), "⚡Landing")

        cfg_f = cfg_mod.normalize_config(json.loads(json.dumps(cfg_mod.DEFAULT_CONFIG)))
        cfg_f["settings"]["game"] = "ac8"
        cfg_f["stick"]["buttons"]["1"] = "A"
        svg_friendly = render_kneeboard_diagram_svg(cfg_f, game_name="AC8", side="stick", layer="normal", labels="friendly")
        self.assertIn("Labels: Game Labels", svg_friendly)
        self.assertIn("Machine Gun", svg_friendly)

        svg_raw = render_kneeboard_diagram_svg(cfg_f, game_name="AC8", side="stick", layer="normal", labels="raw")
        self.assertIn("Labels: Raw Codes", svg_raw)
        self.assertNotIn("Machine Gun", svg_raw)

        # 2. Setup status includes cli_prefix and general Linux title in HTML
        st = cfg_mod.get_setup_status()
        self.assertIn("cli_prefix", st)
        self.assertTrue(len(st["cli_prefix"]) > 0)
        self.assertIn("Linux Desktop Setup &amp; Updates", cfg_mod.HTML_PAGE)
        self.assertIn('id="btn-audit-pill"', cfg_mod.HTML_PAGE)
        self.assertIn('id="kb-diag-labels"', cfg_mod.HTML_PAGE)
        self.assertIn('id="matrix-friendly-labels"', cfg_mod.HTML_PAGE)

        # 3. AppImage self-updater dry-run + verified atomic apply + bad-checksum rejection
        fake_payload = b"ELF-FAKE-APPIMAGE-BYTES-039"
        good_sha = hashlib.sha256(fake_payload).hexdigest()

        class _FakeResp(io.BytesIO):
            status = 200
            def __enter__(self): return self
            def __exit__(self, *a): self.close()

        class _FakeOpener:
            def __init__(self, sha_hex):
                self.sha_hex = sha_hex
            def open(self, req, timeout=5):
                url = req.full_url if hasattr(req, "full_url") else str(req)
                if "api.github.com" in url:
                    return _FakeResp(json.dumps({
                        "tag_name": "v0.3.99",
                        "html_url": "https://github.com/oshata/vkb-flightdeck/releases/tag/v0.3.99",
                        "published_at": "2026-12-26T00:00:00Z",
                    }).encode("utf-8"))
                if url.endswith(".sha256"):
                    return _FakeResp(f"{self.sha_hex}  VKB-FlightDeck-x86_64.AppImage\n".encode("utf-8"))
                return _FakeResp(fake_payload)

        with tempfile.TemporaryDirectory() as td:
            dest = os.path.join(td, "VKB-FlightDeck-x86_64.AppImage")
            dry = cfg_mod.apply_appimage_update(dry_run=True, dest_path=dest, opener=_FakeOpener(good_sha))
            self.assertTrue(dry["ok"])
            self.assertTrue(dry["dry_run"])
            self.assertTrue(dry["update_available"])
            self.assertEqual(dry["dest_path"], dest)
            self.assertFalse(os.path.exists(dest))

            applied = cfg_mod.apply_appimage_update(dry_run=False, tag="v0.3.99", dest_path=dest, opener=_FakeOpener(good_sha))
            self.assertTrue(applied["ok"])
            self.assertEqual(applied["sha256"], good_sha)
            self.assertEqual(applied["bytes"], len(fake_payload))
            self.assertEqual(pathlib.Path(dest).read_bytes(), fake_payload)

            with self.assertRaises(ValueError):
                cfg_mod.apply_appimage_update(dry_run=False, tag="v0.3.99", dest_path=dest, opener=_FakeOpener("0" * 64))

            # HTTP check for /api/kneeboard-diagram.svg?labels=friendly and POST /api/update-apply dry_run
            with mock.patch.object(cfg_mod, "CONFIG_DIR", td), \
                 mock.patch.object(cfg_mod, "CONFIG_PATH", os.path.join(td, "bindings.json")), \
                 mock.patch.object(cfg_mod, "PROFILES_DIR", os.path.join(td, "profiles")), \
                 mock.patch.object(cfg_mod, "PAUSE_PATH", os.path.join(td, "paused")), \
                 mock.patch.object(cfg_mod, "check_github_update", return_value={"ok": True, "latest_tag": "v0.3.9", "update_available": False}):
                srv = cfg_mod.create_server("127.0.0.1", 0)
                t = threading.Thread(target=srv.serve_forever, daemon=True)
                t.start()
                base_url = f"http://127.0.0.1:{srv.server_address[1]}"
                op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                try:
                    with op.open(f"{base_url}/api/kneeboard-diagram.svg?side=stick&layer=normal&labels=friendly", timeout=5) as resp:
                        self.assertEqual(resp.status, 200)
                        body = resp.read().decode("utf-8")
                    self.assertIn("Labels: Game Labels", body)

                    upd_req = urllib.request.Request(
                        f"{base_url}/api/update-apply",
                        data=json.dumps({"dry_run": True}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with op.open(upd_req, timeout=5) as resp:
                        upd_out = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(upd_out["ok"])
                    self.assertTrue(upd_out["dry_run"])
                finally:
                    srv.shutdown()
                    srv.server_close()
                    t.join(timeout=2)

    def test_v0310_linux_packaging_tray_markdown_and_kneeboard_swap(self):
        """v0.3.10: Cross-desktop tray/OSD, Linux installer & packaging, custom labels, Markdown summary, and kneeboard swap/aux."""
        import contextlib
        import io
        import subprocess
        import tempfile
        import threading
        import urllib.request
        from unittest import mock
        from port.share import friendly_action_label, render_kneeboard_diagram_svg, render_markdown_summary

        cfg_mod = _load_configurator()

        # 1. Cross-desktop tray environment probe
        tray_spec = importlib.util.spec_from_file_location("vkb_tray_0310", ROOT / "vkb-tray.py")
        tray_mod = importlib.util.module_from_spec(tray_spec)
        tray_spec.loader.exec_module(tray_mod)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = tray_mod.main(["--check-env", "--json"])
        self.assertEqual(rc, 0)
        env_info = json.loads(buf.getvalue())
        self.assertIn("tray_backend", env_info)
        self.assertIn("notify_backend", env_info)
        self.assertIn("fedora", env_info["install_hints"])

        # 2. OSD gdbus fallback when notify-send is unavailable
        bridge = self._make_bridge()
        bridge._suppress_side_effects = False
        bridge.config["settings"]["osd_notifications"] = True
        with mock.patch("shutil.which", side_effect=lambda name: "/usr/bin/gdbus" if name == "gdbus" else None), \
             mock.patch("subprocess.Popen") as popen_mock:
            bridge._notify_osd("VKB FlightDeck", "Mode 2")
            self.assertEqual(popen_mock.call_count, 1)
            self.assertEqual(popen_mock.call_args[0][0][0], "gdbus")

        # 3. Universal Linux installer --dry-run and packaging recipes
        dry_proc = subprocess.run(
            ["bash", str(ROOT / "scripts" / "install-linux.sh"), "--dry-run"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("[dry-run] Download AppImage", dry_proc.stdout)
        for rel in (
            "packaging/README.md",
            "packaging/arch/PKGBUILD",
            "packaging/fedora/vkb-flightdeck.spec",
            "packaging/debian/control",
            "packaging/flatpak/io.github.oshata.VKBFlightDeck.yml",
        ):
            self.assertTrue((ROOT / rel).is_file(), f"Missing packaging file {rel}")

        # 4. Custom labels + Markdown/Reddit summary
        cfg_c = cfg_mod.normalize_config(json.loads(json.dumps(cfg_mod.DEFAULT_CONFIG)))
        cfg_c["custom_labels"] = {"A": "Plasma Cannon", "HIGH_G": "Afterburn Drift"}
        cfg_c["stick"]["buttons"]["1"] = "A"
        cfg_c["settings"]["aux_model"] = "gnx_sem_aux"
        self.assertEqual(friendly_action_label("A", "ac8", cfg_c["custom_labels"]), "Plasma Cannon")
        md = render_markdown_summary(cfg_c, game_name="Custom Sim")
        self.assertIn("## VKB FlightDeck Profile — Custom Sim", md)
        self.assertIn("Plasma Cannon", md)
        self.assertIn("VKB1:", md)

        # 5. Kneeboard diagram swap_sides & include_aux
        svg_norm = render_kneeboard_diagram_svg(cfg_c, side="both", swap_sides=False, include_aux=False)
        svg_swap = render_kneeboard_diagram_svg(cfg_c, side="both", swap_sides=True, include_aux=True)
        self.assertLess(svg_norm.index("THROTTLE —"), svg_norm.index("STICK —"))
        self.assertLess(svg_swap.index("STICK —"), svg_swap.index("THROTTLE —"))
        self.assertIn("AUX — GNX_SEM_AUX", svg_swap)
        self.assertIn("Plasma Cannon", svg_swap)

        # 6. UI DOM elements & HTTP routes
        for needle in (
            'id="shortcuts-dialog"',
            'id="custom-labels-dialog"',
            'id="curve-editor-live-dot"',
            'id="kb-diag-swap"',
            'id="kb-diag-aux"',
            'id="btn-share-copy-md"',
        ):
            self.assertIn(needle, cfg_mod.HTML_PAGE)

        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(cfg_mod, "CONFIG_DIR", td), \
                 mock.patch.object(cfg_mod, "CONFIG_PATH", os.path.join(td, "bindings.json")), \
                 mock.patch.object(cfg_mod, "PROFILES_DIR", os.path.join(td, "profiles")), \
                 mock.patch.object(cfg_mod, "PAUSE_PATH", os.path.join(td, "paused")):
                cfg_mod.save_config(cfg_c)
                srv = cfg_mod.create_server("127.0.0.1", 0)
                t = threading.Thread(target=srv.serve_forever, daemon=True)
                t.start()
                base_url = f"http://127.0.0.1:{srv.server_address[1]}"
                op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                try:
                    with op.open(f"{base_url}/api/kneeboard-diagram.svg?side=both&swap=1&aux=1", timeout=5) as resp:
                        body = resp.read().decode("utf-8")
                    self.assertLess(body.index("STICK —"), body.index("THROTTLE —"))
                    self.assertIn("AUX — GNX_SEM_AUX", body)

                    md_req = urllib.request.Request(
                        f"{base_url}/api/share/markdown",
                        data=json.dumps({"config": cfg_c}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with op.open(md_req, timeout=5) as resp:
                        md_out = json.loads(resp.read().decode("utf-8"))
                    self.assertIn("Plasma Cannon", md_out["markdown"])
                finally:
                    srv.shutdown()
                    srv.server_close()
                    t.join(timeout=2)

    def test_v0311_sim_annunciators_migration_zip_and_browser_smoke_hooks(self):
        """v0.3.11: /hud annunciator simulator, full machine migration ZIP, and browser smoke hooks."""
        import base64
        import io
        import tempfile
        import threading
        import urllib.request
        import zipfile
        from unittest import mock
        from port.migration import export_migration_zip, import_migration_zip
        from port.simulator import simulate_inputs

        cfg_mod = _load_configurator()

        # 1. Sim telemetry annunciator simulation
        res = simulate_inputs(cfg_mod.DEFAULT_CONFIG, {
            "throttle": 0.9,
            "sim_telemetry": {
                "sim": "dcs",
                "aircraft": "F/A-18C",
                "gear": True,
                "afterburner": True,
                "airbrake": True,
                "master_caution": True,
            },
        })
        st = res["sim_telemetry"]
        self.assertTrue(st["connected"])
        self.assertEqual(st["aircraft"], "F/A-18C")
        self.assertTrue(st["gear"])
        self.assertTrue(st["afterburner"])
        self.assertTrue(st["airbrake"])
        self.assertTrue(st["master_caution"])

        # 2. Full machine migration ZIP round-trip & path-traversal rejection
        with tempfile.TemporaryDirectory() as src_dir, tempfile.TemporaryDirectory() as dst_dir:
            with mock.patch.object(cfg_mod, "CONFIG_DIR", src_dir), \
                 mock.patch.object(cfg_mod, "CONFIG_PATH", os.path.join(src_dir, "bindings.json")), \
                 mock.patch.object(cfg_mod, "PROFILES_DIR", os.path.join(src_dir, "profiles")), \
                 mock.patch.object(cfg_mod, "PAUSE_PATH", os.path.join(src_dir, "paused")):
                c_src = cfg_mod.normalize_config(json.loads(json.dumps(cfg_mod.DEFAULT_CONFIG)))
                c_src["settings"]["game"] = "dcs"
                c_src["custom_labels"] = {"A": "Vulcan 20mm"}
                cfg_mod.save_config(c_src)
                c_src2 = json.loads(json.dumps(c_src))
                c_src2["settings"]["game"] = "sc"
                cfg_mod.save_config(c_src2)  # creates a snapshot
                cfg_mod.save_profile("hornet-mig", c_src)

                fname, zbytes = export_migration_zip(src_dir, app_version="0.3.11")
                self.assertTrue(fname.endswith(".zip"))
                self.assertTrue(zbytes.startswith(b"PK\x03\x04"))

            imp = import_migration_zip(zbytes, dst_dir, normalize_fn=cfg_mod.normalize_config)
            self.assertTrue(imp["ok"])
            self.assertTrue(imp["restored_active"])
            self.assertEqual(imp["imported_profiles"], ["hornet-mig"])
            self.assertGreaterEqual(imp["imported_snapshots"], 1)
            restored_cfg = json.loads((pathlib.Path(dst_dir) / "bindings.json").read_text(encoding="utf-8"))
            self.assertEqual(restored_cfg["settings"]["game"], "sc")
            self.assertEqual(restored_cfg["custom_labels"]["A"], "Vulcan 20mm")

            # Reject path-traversal entry
            bad_buf = io.BytesIO()
            with zipfile.ZipFile(bad_buf, "w") as zf:
                zf.writestr("manifest.json", json.dumps({"format": "vkb-flightdeck-migration"}))
                zf.writestr("../escape.json", "{}")
            with self.assertRaises(ValueError):
                import_migration_zip(bad_buf.getvalue(), dst_dir)

            # 3. HTTP endpoints (/api/sim-input sim_telemetry + /api/migration/export & /import)
            with mock.patch.object(cfg_mod, "CONFIG_DIR", dst_dir), \
                 mock.patch.object(cfg_mod, "CONFIG_PATH", os.path.join(dst_dir, "bindings.json")), \
                 mock.patch.object(cfg_mod, "PROFILES_DIR", os.path.join(dst_dir, "profiles")), \
                 mock.patch.object(cfg_mod, "PAUSE_PATH", os.path.join(dst_dir, "paused")):
                srv = cfg_mod.create_server("127.0.0.1", 0)
                t = threading.Thread(target=srv.serve_forever, daemon=True)
                t.start()
                base_url = f"http://127.0.0.1:{srv.server_address[1]}"
                op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                try:
                    sim_req = urllib.request.Request(
                        f"{base_url}/api/sim-input",
                        data=json.dumps({
                            "active": True,
                            "state": {"sim_telemetry": {"gear": True, "airbrake": True, "aircraft": "Krait Mk II"}},
                        }).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with op.open(sim_req, timeout=5) as resp:
                        self.assertEqual(resp.status, 200)
                    with op.open(f"{base_url}/api/last-input", timeout=5) as resp:
                        li = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(li["sim_telemetry"]["gear"])
                    self.assertEqual(li["sim_telemetry"]["aircraft"], "Krait Mk II")

                    with op.open(f"{base_url}/api/migration/export", timeout=5) as resp:
                        exp_bytes = resp.read()
                    self.assertTrue(exp_bytes.startswith(b"PK\x03\x04"))

                    imp_req = urllib.request.Request(
                        f"{base_url}/api/migration/import",
                        data=json.dumps({"zip_b64": base64.b64encode(exp_bytes).decode("ascii")}).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with op.open(imp_req, timeout=5) as resp:
                        imp_http = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(imp_http["ok"])
                    self.assertIn("hornet-mig", imp_http["imported_profiles"])
                finally:
                    srv.shutdown()
                    srv.server_close()
                    t.join(timeout=2)

        # 4. Browser smoke error-trap hook in UI & HUD
        self.assertIn('id="fd-js-errors"', cfg_mod.HTML_PAGE)
        self.assertIn("fd-js-errors", (ROOT / "port" / "hud.html").read_text(encoding="utf-8"))
        self.assertTrue((ROOT / "scripts" / "smoke-browser.py").is_file())

    def test_v0312_staggered_hotplug_multidevice_leds_and_view_param(self):
        """v0.3.12: Sysfs VKB hotplug detection, multi-device ReactiveLedController fan-out, and ?view= param."""
        import io
        import sys
        import types
        from unittest import mock
        from port.led import ReactiveLedController

        cfg_mod = _load_configurator()

        # 1. _list_vkb_sysfs_events() returns only physical VID 231d event paths (excluding virtual 0xF001)
        fake_paths = [
            "/sys/class/input/event257/device/id/vendor",
            "/sys/class/input/event258/device/id/vendor",
            "/sys/class/input/event259/device/id/vendor",
            "/sys/class/input/event12/device/id/vendor",
        ]
        fake_contents = {
            fake_paths[0]: "231d\n",
            "/sys/class/input/event257/device/id/product": "012b\n",
            fake_paths[1]: "231D\n",
            "/sys/class/input/event258/device/id/product": "0200\n",
            fake_paths[2]: "231d\n",
            "/sys/class/input/event259/device/id/product": "f001\n",
            fake_paths[3]: "046d\n",
            "/sys/class/input/event12/device/id/product": "4024\n",
        }
        with mock.patch("glob.glob", return_value=fake_paths), \
             mock.patch("builtins.open", side_effect=lambda p, *a, **kw: io.StringIO(fake_contents[p])):
            self.assertEqual(cfg_mod._list_vkb_sysfs_events(), {"/dev/input/event257", "/dev/input/event258"})
            self.assertEqual(self.hotas_mod._list_vkb_sysfs_events(), {"/dev/input/event257", "/dev/input/event258"})

        # Exclude FlightDeck's own Combined Virtual HOTAS (0x231D:0xF001) and avoid matching 'ota' inside 'hotas'
        for mod in (cfg_mod, self.hotas_mod):
            self.assertIsNone(mod.classify_vkb_device(0x231D, 0xF001, "VKB FlightDeck Combined HOTAS"))
            self.assertIsNone(mod.detect_vkb_model(0xF001, "VKB FlightDeck Combined HOTAS", "aux"))
            self.assertNotEqual(mod.detect_vkb_model(0x0200, "Some Generic HOTAS", "aux"), "ota_left")

        # 2. ReactiveLedController multi-device fan-out across two 0x231D controllers
        class _FakeLink:
            def __init__(self, path):
                self.path = path
                self.sent = []
                self.closed = False
            def send_feature(self, buf):
                self.sent.append(bytes(buf))
                return 1
            def close(self):
                self.closed = True

        opened_links = []
        def _fake_open(cfg):
            lnk = _FakeLink(cfg.path)
            opened_links.append(lnk)
            return lnk

        fake_hid = types.SimpleNamespace(
            enumerate=lambda: [
                {"vendor_id": 0x231D, "product_id": 0x012B, "path": b"/dev/hidraw20"},
                {"vendor_id": 0x231D, "product_id": 0x0200, "path": b"/dev/hidraw21"},
                {"vendor_id": 0x046D, "product_id": 0x4024, "path": b"/dev/hidraw19"},
            ]
        )
        with mock.patch.dict(sys.modules, {"hid": fake_hid}), \
             mock.patch("port.hid_link.HidLink.open", side_effect=_fake_open), \
             mock.patch("port.hid_link.probe_hidraw_feature_geometry", return_value=(0x59, 129)):
            ctrl = ReactiveLedController(min_interval=0.0)
            res = ctrl.update({"shift_held": True}, enabled=True, now=1.0)
            self.assertIsNotNone(res)
            self.assertEqual(res["devices_updated"], 2)
            self.assertEqual(len(opened_links), 2)
            self.assertEqual(len(opened_links[0].sent), 1)
            self.assertEqual(len(opened_links[1].sent), 1)
            ctrl.close()
            self.assertTrue(opened_links[0].closed)
            self.assertTrue(opened_links[1].closed)

        # 3. ?view= query param support in HTML_PAGE
        self.assertIn('new URLSearchParams(window.location.search).get("view")', cfg_mod.HTML_PAGE)

    def test_v0313_motion_aware_jitter_light_kneeboard_obs_hud_and_led_script(self):
        """v0.3.13: Motion-aware jitter profiler, Virtual HOTAS pill, light ink-saver kneeboard, OBS HUD builder, LED watch script."""
        import subprocess
        import sys
        import threading
        import urllib.request
        from port.share import render_kneeboard_diagram_svg

        cfg_mod = _load_configurator()

        # 1. Motion-aware Hall-sensor jitter profiler: smooth linear lever movement should NOT trigger high jitter/deadzone
        smooth_ramp = [(i * 0.004, 0.809 - i * 0.0011) for i in range(120)]
        ramp_stats = self.hotas_mod.compute_axis_profiler_stats(smooth_ramp, 0.0, 1.0)
        self.assertLess(ramp_stats["jitter_pct"], 0.25)
        self.assertLessEqual(ramp_stats["recommended_deadzone"], 0.02)

        # Stationary alternating high-frequency sensor noise MUST still be detected
        noisy_flat = [(i * 0.004, 0.50 + (0.04 if i % 2 == 0 else -0.04)) for i in range(80)]
        noisy_stats = self.hotas_mod.compute_axis_profiler_stats(noisy_flat, 0.0, 1.0)
        self.assertGreater(noisy_stats["jitter_pct"], 3.0)
        self.assertGreater(noisy_stats["recommended_deadzone"], 0.05)

        # 2. Top-bar Virtual HOTAS pill label + Light Kneeboard UI + OBS HUD Builder + hud.html query flags
        self.assertIn('"Virtual HOTAS"', cfg_mod.HTML_PAGE)
        self.assertIn('id="kb-diag-theme"', cfg_mod.HTML_PAGE)
        self.assertIn('id="obs-hud-dialog"', cfg_mod.HTML_PAGE)
        self.assertIn('modalParam === "obs-hud"', cfg_mod.HTML_PAGE)
        hud_html = (ROOT / "port" / "hud.html").read_text(encoding="utf-8")
        for flag in ("hide_top", "hide_trim", "hide_ann", "scale"):
            self.assertIn(flag, hud_html)

        # 3. Light (Ink-Saver) Kneeboard Diagram SVG rendering + HTTP ?theme=light route
        import copy
        svg_light = render_kneeboard_diagram_svg(copy.deepcopy(cfg_mod.DEFAULT_CONFIG), theme="light")
        self.assertIn("Light (Ink-Saver)", svg_light)
        self.assertIn('fill="#ffffff"', svg_light)

        with tempfile.TemporaryDirectory(prefix="vkb-fd-v0313-") as td:
            old_dir, old_cfg, old_prof, old_pause = (
                cfg_mod.CONFIG_DIR, cfg_mod.CONFIG_PATH, cfg_mod.PROFILES_DIR, cfg_mod.PAUSE_PATH
            )
            cfg_mod.CONFIG_DIR = td
            cfg_mod.CONFIG_PATH = os.path.join(td, "bindings.json")
            cfg_mod.PROFILES_DIR = os.path.join(td, "profiles")
            cfg_mod.PAUSE_PATH = os.path.join(td, "paused")
            hw_st = cfg_mod.HwWebState(
                cfg_mod.HwConfig(),
                mode="mock",
                captures_dir=os.path.join(td, "captures"),
                backups_dir=os.path.join(td, "backups"),
            )
            srv = cfg_mod.create_server("127.0.0.1", 0, hw_state=hw_st)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                url = f"http://127.0.0.1:{srv.server_address[1]}/api/kneeboard-diagram.svg?theme=light"
                body = opener.open(url, timeout=5).read().decode("utf-8")
                self.assertIn("Light (Ink-Saver)", body)
            finally:
                srv.shutdown()
                srv.server_close()
                t.join(timeout=2)
                cfg_mod.CONFIG_DIR, cfg_mod.CONFIG_PATH, cfg_mod.PROFILES_DIR, cfg_mod.PAUSE_PATH = (
                    old_dir, old_cfg, old_prof, old_pause
                )

        # 4. RAM-only LED watch test script dry-run
        led_script = ROOT / "scripts" / "led-watch-test.py"
        self.assertTrue(led_script.is_file())
        proc = subprocess.run(
            [sys.executable, str(led_script), "--dry-run"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("[dry-run] RAM-only 0xA5 0x0A LED sweep", proc.stdout)

    def test_v0314_exact_vkb_24bit_led_packing_and_restore(self):
        """v0.3.14: Exact 24-bit contiguous VKB LED bitfield (0x436881..0x43694a), unpack round-trip, and disable restore."""
        import subprocess
        import sys
        from port.led import LED_MODES, ReactiveLedController, pack_led_entry, unpack_led_entry

        # 1. Exact bit-packing check for IDLE DIM BLUE (0, 1, 4) constant (led_mode=1, color_mode=0):
        # u24 = (0) | (1 << 3) | (4 << 6) | (1 << 18) = 0x040108 -> [10, 0x08, 0x01, 0x04]
        ent = pack_led_entry(10, 0, 1, 4, color_mode=0, led_mode=LED_MODES["constant"])
        self.assertEqual(ent, bytes([10, 0x08, 0x01, 0x04]))
        self.assertEqual(
            unpack_led_entry(ent),
            {"led_id": 10, "r1": 0, "g1": 1, "b1": 4, "r2": 0, "g2": 0, "b2": 0, "led_mode": 1, "color_mode": 0},
        )

        # 2. Full 8-field 3-bit round-trip (0..7) matching 0x436881..0x43694a
        ent2 = pack_led_entry(11, 7, 5, 6, 3, 2, 7, color_mode=3, led_mode=4)
        self.assertEqual(
            unpack_led_entry(ent2),
            {"led_id": 11, "r1": 7, "g1": 5, "b1": 6, "r2": 3, "g2": 2, "b2": 7, "led_mode": 4, "color_mode": 3},
        )

        # 3. ReactiveLedController restores steady constant idle LED when disabled after blinking
        class _FakeLink:
            def __init__(self):
                self.sent = []
            def send_feature(self, buf):
                self.sent.append(bytes(buf))
                return 1
            def close(self):
                pass

        lnk = _FakeLink()
        ctrl = ReactiveLedController(link=lnk, min_interval=0.0)
        res = ctrl.update({"paused": True}, enabled=True, led_id=10, now=1.0)
        self.assertIsNotNone(res)
        self.assertEqual(unpack_led_entry(lnk.sent[-1][8:12])["led_mode"], LED_MODES["fast_blink"])
        # Disabling should send one steady constant restore packet
        self.assertIsNone(ctrl.update({"paused": True}, enabled=False, led_id=10, now=2.0))
        self.assertEqual(len(lnk.sent), 2)
        restored = unpack_led_entry(lnk.sent[-1][8:12])
        self.assertEqual(restored["led_mode"], LED_MODES["constant"])
        self.assertEqual((restored["r1"], restored["g1"], restored["b1"]), (0, 1, 4))

        # 4. led-watch-test.py --dry-run --restore and --off
        led_script = ROOT / "scripts" / "led-watch-test.py"
        for flag, expected in (("--restore", "LED restore"), ("--off", "LED off")):
            proc = subprocess.run([sys.executable, str(led_script), "--dry-run", flag], capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn(expected, proc.stdout)

        # 5. Multi-LED ID parsing, stealth_off blackout, and POST /api/leds/live + /api/quick-setting led_stealth_off
        from port.led import compute_reactive_led_entries, parse_led_ids
        self.assertEqual(parse_led_ids("0, 10, 10, 999, -1, 11"), [0, 10, 11])
        self.assertEqual(parse_led_ids("", default=(0, 10)), [0, 10])
        st_name, multi_entries = compute_reactive_led_entries({"shift_held": True}, led_ids="0, 10")
        self.assertEqual(st_name, "shift")
        self.assertEqual([e[0] for e in multi_entries], [0, 10])

        lnk2 = _FakeLink()
        ctrl2 = ReactiveLedController(link=lnk2, min_interval=0.0)
        res_stealth = ctrl2.update({}, enabled=False, led_ids="0, 10", stealth_off=True, now=1.0)
        self.assertIsNotNone(res_stealth)
        self.assertEqual(res_stealth["reactive_state"], "stealth_off")
        self.assertEqual(res_stealth["count"], 2)
        self.assertEqual(unpack_led_entry(lnk2.sent[-1][8:12])["led_mode"], LED_MODES["off"])
        self.assertEqual(unpack_led_entry(lnk2.sent[-1][12:16])["led_mode"], LED_MODES["off"])

        cfg_mod = _load_configurator()
        with tempfile.TemporaryDirectory(prefix="vkb-fd-v0314-leds-") as td:
            old_dir, old_cfg, old_prof, old_pause = (
                cfg_mod.CONFIG_DIR, cfg_mod.CONFIG_PATH, cfg_mod.PROFILES_DIR, cfg_mod.PAUSE_PATH
            )
            cfg_mod.CONFIG_DIR = td
            cfg_mod.CONFIG_PATH = os.path.join(td, "bindings.json")
            cfg_mod.PROFILES_DIR = os.path.join(td, "profiles")
            cfg_mod.PAUSE_PATH = os.path.join(td, "paused")
            hw_st = cfg_mod.HwWebState(
                cfg_mod.HwConfig(),
                mode="mock",
                captures_dir=os.path.join(td, "captures"),
                backups_dir=os.path.join(td, "backups"),
            )
            srv = cfg_mod.create_server("127.0.0.1", 0, hw_state=hw_st)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                base = f"http://127.0.0.1:{srv.server_address[1]}"

                def _post(ep, payload):
                    req = urllib.request.Request(
                        base + ep,
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    return json.loads(opener.open(req, timeout=5).read().decode("utf-8"))

                r_set = _post("/api/leds/live", {"action": "set", "led_ids": "0, 10", "rgb": [7, 0, 0], "mode": "constant", "dry_run": True})
                self.assertTrue(r_set["ok"])
                self.assertEqual(r_set["led_ids"], [0, 10])
                self.assertEqual(r_set["count"], 2)

                r_off = _post("/api/leds/live", {"action": "off", "dry_run": True})
                self.assertEqual(r_off["led_ids"], [0, 1, 2, 10, 11])
                self.assertEqual(r_off["mode"], "off")

                r_rest = _post("/api/leds/live", {"action": "restore", "dry_run": True})
                self.assertEqual(r_rest["led_ids"], [0, 10])
                self.assertEqual(r_rest["mode"], "constant")

                r_qs = _post("/api/quick-setting", {"key": "led_stealth_off", "value": True})
                self.assertTrue(r_qs["ok"])
                self.assertTrue(r_qs["value"])
                self.assertTrue(cfg_mod.load_config()["settings"]["led_stealth_off"])
            finally:
                srv.shutdown()
                srv.server_close()
                t.join(timeout=2)
                cfg_mod.CONFIG_DIR, cfg_mod.CONFIG_PATH, cfg_mod.PROFILES_DIR, cfg_mod.PAUSE_PATH = (
                    old_dir, old_cfg, old_prof, old_pause
                )

    def test_v0315_per_device_leds_nvram_led_decoder_twocolor_shakeout_and_win_scan(self):
        """v0.3.15: NVRAM LED table decoder (+0x3B8), two-color LEDs, per-device routing, Tester shakeout, & Windows scanner."""
        import subprocess
        import sys
        from port.led import (
            COLOR_MODES,
            LED_MODES,
            ReactiveLedController,
            classify_vkb_led_role,
            compute_reactive_led_entries,
            pack_led_entry,
            unpack_led_entry,
        )
        from port.nvram import decode_njoy32_led_events, inspect_nvram

        # 1. NVRAM LED event table decoder (+0x3B8) on synthetic 0xFFFF-headed 3072 B dump
        buf = bytearray(3072)
        buf[0:2] = b"\xff\xff"
        buf[0x3B0:0x3B8] = bytes([0x0C, 0x40, 0x40, 0x00, 0x00, 0x00, 0x00, 0x00])
        # Slot 0: LED 0 Always On (event=0x01) Blue (0,0,5)
        e0 = pack_led_entry(0, 0, 0, 5, color_mode=0, led_mode=LED_MODES["constant"])
        buf[0x3B8:0x3BE] = bytes([e0[1], e0[2], e0[3], 0x01, 0x00, 0x00])
        # Slot 1: LED 2 Mode Dial Pos 1 (event=0x26, p1=1) Green (0,4,0)
        e2 = pack_led_entry(2, 0, 4, 0, color_mode=0, led_mode=LED_MODES["constant"])
        buf[0x3BE:0x3C4] = bytes([e2[1], e2[2], e2[3], 0x26, 0x01, 0x02])
        evts = decode_njoy32_led_events(bytes(buf))
        self.assertEqual(len(evts), 2)
        self.assertEqual(evts[0]["led_id"], 0)
        self.assertEqual((evts[0]["r1"], evts[0]["g1"], evts[0]["b1"]), (0, 0, 5))
        self.assertEqual(evts[0]["event_name"], "Zero / Always On")
        self.assertEqual(evts[1]["led_id"], 2)
        self.assertEqual((evts[1]["r1"], evts[1]["g1"], evts[1]["b1"]), (0, 4, 0))
        self.assertEqual(evts[1]["event_name"], "Rotary Mode Dial")
        insp = inspect_nvram(bytes(buf))
        self.assertEqual(insp["led_header_hex"], "0c 40 40 00 00 00 00 00")
        self.assertEqual(len(insp["led_events"]), 2)

        # 2. Two-color alternating LEDs (color1_alt_2) in compute_reactive_led_entries
        st, ents = compute_reactive_led_entries(
            {"paused": True},
            led_ids="10",
            rules={"paused": {"rgb": [7, 0, 0], "rgb2": [0, 0, 7], "mode": "fast_blink", "color_mode": "color1_alt_2"}},
        )
        self.assertEqual(st, "paused")
        self.assertEqual(len(ents), 1)
        u = unpack_led_entry(ents[0])
        self.assertEqual((u["r1"], u["g1"], u["b1"]), (7, 0, 0))
        self.assertEqual((u["r2"], u["g2"], u["b2"]), (0, 0, 7))
        self.assertEqual(u["color_mode"], COLOR_MODES["color1_alt_2"])
        self.assertEqual(u["led_mode"], LED_MODES["fast_blink"])

        # 3. Per-device role classification & ReactiveLedController routing
        self.assertEqual(classify_vkb_led_role(0x012B, "S-TECS MODERN THROTTLE MINI"), "throttle")
        self.assertEqual(classify_vkb_led_role(0x0200, "VKBsim Gladiator EVO R"), "stick")

        class _FakeLink:
            def __init__(self):
                self.sent = []
            def send_feature(self, b):
                self.sent.append(bytes(b))
                return 1
            def close(self):
                pass

        lnk_stick = _FakeLink()
        lnk_thr = _FakeLink()
        ctrl = ReactiveLedController(min_interval=0.0)
        ctrl._auto_links = [(lnk_stick, 0x59, 129, "stick"), (lnk_thr, 0x59, 129, "throttle")]
        res = ctrl.update(
            {"shift_held": True},
            enabled=True,
            per_device_leds=True,
            stick_led_ids="10",
            throttle_led_ids="0, 2",
            now=1.0,
        )
        self.assertIsNotNone(res)
        self.assertEqual(res["devices_updated"], 2)
        self.assertEqual(unpack_led_entry(lnk_stick.sent[-1][8:12])["led_id"], 10)
        self.assertEqual(unpack_led_entry(lnk_thr.sent[-1][8:12])["led_id"], 0)
        self.assertEqual(unpack_led_entry(lnk_thr.sent[-1][12:16])["led_id"], 2)

        # 4. POST /api/leds/live (two-color, device_role, factory_restore dry_run) & UI DOM IDs
        cfg_mod = _load_configurator()
        for dom_id in (
            "btn-palette-factory-restore",
            "palette-per-device",
            "palette-stick-ids",
            "palette-throttle-ids",
            "palette-scan-role",
            "palette-scan-id",
            "btn-led-scan-blink",
            "tester-shakeout-card",
            "shk-stick",
            "shk-throttle",
            "shk-dial",
            "shk-detent",
            "shk-a1",
            "btn-tester-shakeout-reset",
        ):
            self.assertIn(f'id="{dom_id}"', cfg_mod.HTML_PAGE)

        with tempfile.TemporaryDirectory(prefix="vkb-fd-v0315-") as td:
            old_dir, old_cfg, old_prof, old_pause = (
                cfg_mod.CONFIG_DIR, cfg_mod.CONFIG_PATH, cfg_mod.PROFILES_DIR, cfg_mod.PAUSE_PATH
            )
            cfg_mod.CONFIG_DIR = td
            cfg_mod.CONFIG_PATH = os.path.join(td, "bindings.json")
            cfg_mod.PROFILES_DIR = os.path.join(td, "profiles")
            cfg_mod.PAUSE_PATH = os.path.join(td, "paused")
            hw_st = cfg_mod.HwWebState(
                cfg_mod.HwConfig(),
                mode="mock",
                captures_dir=os.path.join(td, "captures"),
                backups_dir=os.path.join(td, "backups"),
            )
            srv = cfg_mod.create_server("127.0.0.1", 0, hw_state=hw_st)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                base = f"http://127.0.0.1:{srv.server_address[1]}"

                def _post(ep, payload):
                    req = urllib.request.Request(
                        base + ep,
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    return json.loads(opener.open(req, timeout=5).read().decode("utf-8"))

                r_tc = _post(
                    "/api/leds/live",
                    {
                        "action": "set",
                        "led_ids": "2",
                        "rgb": [7, 0, 7],
                        "rgb2": [7, 7, 7],
                        "color_mode": "color1_alt_2",
                        "mode": "fast_blink",
                        "device_role": "throttle",
                        "dry_run": True,
                    },
                )
                self.assertTrue(r_tc["ok"])
                self.assertEqual(r_tc["color_mode"], "color1_alt_2")
                self.assertEqual(r_tc["rgb2"], [7, 7, 7])
                self.assertEqual(r_tc["device_role"], "throttle")

                r_fr = _post("/api/leds/live", {"action": "factory_restore", "dry_run": True})
                self.assertTrue(r_fr["ok"])
                self.assertEqual(r_fr["action"], "factory_restore")
                self.assertTrue(r_fr["dry_run"])
            finally:
                srv.shutdown()
                srv.server_close()
                t.join(timeout=2)
                cfg_mod.CONFIG_DIR, cfg_mod.CONFIG_PATH, cfg_mod.PROFILES_DIR, cfg_mod.PAUSE_PATH = (
                    old_dir, old_cfg, old_prof, old_pause
                )

            # 5. scripts/scan-windows-vkb.py --dry-run and synthetic --root scan
            win_root = os.path.join(td, "win_drive")
            os.makedirs(os.path.join(win_root, "Users", "pilot", "Downloads", "VKB"), exist_ok=True)
            with open(os.path.join(win_root, "Users", "pilot", "Downloads", "VKB", "zconfig.ini"), "w") as f:
                f.write("[Common]\nReportID=89\n")
            with open(os.path.join(win_root, "Users", "pilot", "Downloads", "VKB", "gladiator.cfg"), "wb") as f:
                f.write(b"\x00" * 64)
            scan_script = ROOT / "scripts" / "scan-windows-vkb.py"
            p_dry = subprocess.run([sys.executable, str(scan_script), "--dry-run", "--json"], capture_output=True, text=True, timeout=10)
            self.assertEqual(p_dry.returncode, 0, p_dry.stderr)
            d_dry = json.loads(p_dry.stdout)
            self.assertEqual(d_dry["uuid"], "0470EC5170EC4ACE")
            self.assertEqual(d_dry["scans"], [])
            p_root = subprocess.run([sys.executable, str(scan_script), "--root", win_root, "--json"], capture_output=True, text=True, timeout=10)
            self.assertEqual(p_root.returncode, 0, p_root.stderr)
            d_root = json.loads(p_root.stdout)
            self.assertEqual(len(d_root["scans"][0]["zconfig_files"]), 1)
            self.assertEqual(len(d_root["scans"][0]["vkb_cfg_files"]), 1)

            # 6. scripts/led-watch-test.py --dry-run --factory-restore
            led_script = ROOT / "scripts" / "led-watch-test.py"
            p_fr = subprocess.run([sys.executable, str(led_script), "--dry-run", "--factory-restore"], capture_output=True, text=True, timeout=10)
            self.assertEqual(p_fr.returncode, 0, p_fr.stderr)
            self.assertIn("factory LED restore", p_fr.stdout)

    def test_v0316_stecs_dial_led_import_factory_nvram_tables_bridge_service_and_win_scan(self):
        """v0.3.16: STECS Mode Dial LED sync, factory palette import, NVRAM +0x3B8/+0x330 UI, bridge service, & Windows scan API."""
        from port.led import (
            LED_MODES,
            ReactiveLedController,
            compute_mode_dial_led_entry,
            extract_palette_from_led_events,
            pack_led_entry,
            unpack_led_entry,
        )
        from port.nvram import inspect_nvram

        # 1. Independent STECS Mode Dial LED (#2) sync alongside reactive Stick/Base LEDs
        dial_ent = compute_mode_dial_led_entry({"active_mode_dial": "Pos 3: DCS"}, dial_led_id=2)
        u_dial = unpack_led_entry(dial_ent)
        self.assertEqual(u_dial["led_id"], 2)
        self.assertEqual((u_dial["r1"], u_dial["g1"], u_dial["b1"]), (7, 6, 0))  # mode_dial_3 yellow

        class _FakeLink:
            def __init__(self):
                self.sent = []
            def send_feature(self, b):
                self.sent.append(bytes(b))
                return 1
            def close(self):
                pass

        lnk_s, lnk_t = _FakeLink(), _FakeLink()
        ctrl = ReactiveLedController(min_interval=0.0)
        ctrl._auto_links = [(lnk_s, 0x59, 129, "stick"), (lnk_t, 0x59, 129, "throttle")]
        res = ctrl.update(
            {"shift_held": True, "active_mode_dial": "Pos 3: DCS"},
            enabled=True,
            per_device_leds=True,
            stick_led_ids="10",
            throttle_led_ids="0, 2",
            stecs_dial_led_sync=True,
            stecs_dial_led_id=2,
            now=1.0,
        )
        self.assertIsNotNone(res)
        # Stick LED 10 gets shift (cyan 0,7,7); Throttle LED 0 gets shift (0,7,7) AND LED 2 stays mode_dial_3 (7,6,0)!
        us = unpack_led_entry(lnk_s.sent[-1][8:12])
        ut0 = unpack_led_entry(lnk_t.sent[-1][8:12])
        ut2 = unpack_led_entry(lnk_t.sent[-1][12:16])
        self.assertEqual((us["led_id"], us["r1"], us["g1"], us["b1"]), (10, 0, 7, 7))
        self.assertEqual((ut0["led_id"], ut0["r1"], ut0["g1"], ut0["b1"]), (0, 0, 7, 7))
        self.assertEqual((ut2["led_id"], ut2["r1"], ut2["g1"], ut2["b1"]), (2, 7, 6, 0))

        # Paused blinks LED 2 too, and stealth_off turns LED 2 off
        ctrl.update(
            {"paused": True, "active_mode_dial": "Pos 3: DCS"},
            enabled=True,
            per_device_leds=True,
            stick_led_ids="10",
            throttle_led_ids="0, 2",
            stecs_dial_led_sync=True,
            stecs_dial_led_id=2,
            now=2.0,
        )
        ut2_p = unpack_led_entry(lnk_t.sent[-1][12:16])
        self.assertEqual(ut2_p["led_mode"], LED_MODES["fast_blink"])
        ctrl.update(
            {},
            enabled=True,
            per_device_leds=True,
            stick_led_ids="10",
            throttle_led_ids="0",
            stecs_dial_led_sync=True,
            stecs_dial_led_id=2,
            stealth_off=True,
            now=3.0,
        )
        ut2_off = unpack_led_entry(lnk_t.sent[-1][12:16])
        self.assertEqual((ut2_off["led_id"], ut2_off["led_mode"]), (2, LED_MODES["off"]))

        # 2. extract_palette_from_led_events (prefers LED 10 for idle, maps Mode Dial 1..3 + Shift + A1)
        patch = extract_palette_from_led_events([
            {"event_id": 0x01, "led_id": 0, "param1": 0, "r1": 0, "g1": 0, "b1": 3, "r2": 0, "g2": 0, "b2": 0, "led_mode": 1, "color_mode": 0},
            {"event_id": 0x01, "led_id": 10, "param1": 0, "r1": 0, "g1": 3, "b1": 5, "r2": 0, "g2": 0, "b2": 0, "led_mode": 1, "color_mode": 0},
            {"event_id": 0x26, "led_id": 2, "param1": 1, "r1": 0, "g1": 4, "b1": 0, "r2": 0, "g2": 0, "b2": 0, "led_mode": 1, "color_mode": 0},
            {"event_id": 0x26, "led_id": 2, "param1": 2, "r1": 4, "g1": 0, "b1": 0, "r2": 0, "g2": 0, "b2": 0, "led_mode": 1, "color_mode": 0},
            {"event_id": 0x0D, "led_id": 10, "param1": 0, "r1": 0, "g1": 7, "b1": 7, "r2": 0, "g2": 0, "b2": 0, "led_mode": 1, "color_mode": 0},
            {"event_id": 0x1E, "led_id": 11, "param1": 0, "r1": 2, "g1": 0, "b1": 0, "r2": 0, "g2": 0, "b2": 0, "led_mode": 1, "color_mode": 0},
        ])
        self.assertEqual(patch["idle"]["rgb"], [0, 3, 5])
        self.assertEqual(patch["mode_dial_1"]["rgb"], [0, 4, 0])
        self.assertEqual(patch["mode_dial_2"]["rgb"], [4, 0, 0])
        self.assertEqual(patch["shift"]["rgb"], [0, 7, 7])
        self.assertEqual(patch["a1_mouse"]["rgb"], [2, 0, 0])

        # 3. inspect_nvram axes_classic fields + UI DOM IDs + tray menu entry
        buf = bytearray(3072)
        buf[0:2] = b"\xff\xff"
        buf[0x330] = 0x80
        buf[0x331] = 0x09
        buf[0x332] = 0x05
        insp = inspect_nvram(bytes(buf))
        self.assertEqual(insp["axes_classic"][0]["axis_num"], 1)
        self.assertTrue(insp["axes_classic"][0]["enabled"])
        self.assertEqual(insp["axes_classic"][0]["mpl"], 9)

        cfg_mod = _load_configurator()
        for dom_id in (
            "btn-leds-factory-now",
            "btn-palette-import-factory",
            "palette-dial-led-sync",
            "palette-dial-led-id",
            "btn-toggle-bridge-service",
            "tester-shakeout-feedback",
        ):
            self.assertIn(f'id="{dom_id}"', cfg_mod.HTML_PAGE)
        hw_html = (ROOT / "port" / "web_ui.html").read_text(encoding="utf-8")
        self.assertIn('id="btn-zconfig-scan-win"', hw_html)
        self.assertIn("Decoded NVRAM LED Events @+0x3B8", hw_html)
        self.assertIn("Restore Factory LEDs", (ROOT / "vkb-tray.py").read_text(encoding="utf-8"))

        # 4. Live HTTP endpoints: import_factory_palette (dry_run), bridge-service (dry_run), hw zconfig/scan-windows
        with tempfile.TemporaryDirectory(prefix="vkb-fd-v0316-") as td:
            old_dir, old_cfg, old_prof, old_pause = (
                cfg_mod.CONFIG_DIR, cfg_mod.CONFIG_PATH, cfg_mod.PROFILES_DIR, cfg_mod.PAUSE_PATH
            )
            cfg_mod.CONFIG_DIR = td
            cfg_mod.CONFIG_PATH = os.path.join(td, "bindings.json")
            cfg_mod.PROFILES_DIR = os.path.join(td, "profiles")
            cfg_mod.PAUSE_PATH = os.path.join(td, "paused")
            hw_st = cfg_mod.HwWebState(
                cfg_mod.HwConfig(),
                mode="mock",
                captures_dir=os.path.join(td, "captures"),
                backups_dir=os.path.join(td, "backups"),
            )
            srv = cfg_mod.create_server("127.0.0.1", 0, hw_state=hw_st)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                base = f"http://127.0.0.1:{srv.server_address[1]}"

                def _post(ep, payload):
                    req = urllib.request.Request(
                        base + ep,
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    return json.loads(opener.open(req, timeout=5).read().decode("utf-8"))

                r_imp = _post("/api/leds/live", {"action": "import_factory_palette", "dry_run": True})
                self.assertTrue(r_imp["ok"])
                self.assertEqual(r_imp["action"], "import_factory_palette")
                self.assertTrue(r_imp["dry_run"])

                r_svc = _post("/api/setup/bridge-service", {"enable": True, "dry_run": True})
                self.assertTrue(r_svc["ok"])
                self.assertIn("WantedBy=default.target", r_svc["unit_text"])

                win_root = os.path.join(td, "win_drive")
                os.makedirs(os.path.join(win_root, "VKB"), exist_ok=True)
                with open(os.path.join(win_root, "VKB", "zconfig.ini"), "w") as f:
                    f.write("[Device]\nType=6\nVID=231D\nPID=012B\n")
                with open(os.path.join(win_root, "VKB", "_STECS_Unified_v2_20_C.vkb"), "wb") as f:
                    f.write(b"\x00" * 32)
                r_win = _post("/api/hw/zconfig/scan-windows", {"root": win_root})
                self.assertTrue(r_win["mounted"])
                self.assertEqual(len(r_win["scans"][0]["zconfig_files"]), 1)
                self.assertIn("Type=6", r_win["scans"][0]["zconfig_files"][0]["text"])
                self.assertEqual(len(r_win["scans"][0]["vkb_firmware_files"]), 1)
            finally:
                srv.shutdown()
                srv.server_close()
                t.join(timeout=2)
                cfg_mod.CONFIG_DIR, cfg_mod.CONFIG_PATH, cfg_mod.PROFILES_DIR, cfg_mod.PAUSE_PATH = (
                    old_dir, old_cfg, old_prof, old_pause
                )

    def test_v0317_firmware_vkb_health_check_cli_leds_and_hud_dial_rgb(self):
        """v0.3.17: Read-only .vkb parser/comparator, health-check API, --leds CLI, and /hud Mode Dial RGB."""
        import base64
        import subprocess
        import sys
        from port.firmware_vkb import (
            compare_controller_firmware,
            format_vkb_bcd_version,
            match_firmware_for_device,
            parse_vkb_firmware_bytes,
        )
        from port.led import resolve_mode_dial_slot

        def _make_vkb(family: bytes, vendor: bytes, ver_u16: int, date_s: bytes, time_s: bytes) -> bytes:
            hdr = bytearray(0x50)
            hdr[0x00:0x0B] = family.ljust(11, b" ")[:11]
            hdr[0x0B] = 0xA9
            hdr[0x0C:0x0F] = vendor.ljust(3, b"\x00")[:3]
            hdr[0x10:0x12] = int(ver_u16).to_bytes(2, "little")
            hdr[0x12:0x12 + len(date_s)] = date_s
            hdr[0x1E:0x1E + len(time_s)] = time_s
            copy_s = b"(c) Alex Oz 2012 www.vkb-pro.com"
            hdr[0x28:0x28 + len(copy_s)] = copy_s
            return bytes(hdr) + (b"\xAB" * 64)

        # 1. .vkb parser, matcher, and version comparator
        self.assertEqual(format_vkb_bcd_version(0x220C), "v2.20.C")
        self.assertEqual(format_vkb_bcd_version(0x2199), "v2.19.9")
        b_evo = parse_vkb_firmware_bytes(
            _make_vkb(b"GLADIATORG4", b"NXT", 0x220C, b"Mar 26 2026", b"23:22:57"),
            filename="_Gladiator_EVO_v2_20_C.vkb",
        )
        b_stecs = parse_vkb_firmware_bytes(
            _make_vkb(b"S_TECS G4", b"VKB", 0x220C, b"Jan  9 2026", b"19:33:43"),
            filename="_STECS_Unified_v2_20_C.vkb",
        )
        self.assertEqual(b_evo["mcu_gen"], "STM32G4")
        self.assertEqual(b_evo["version_str"], "v2.20.C")
        self.assertEqual(b_stecs["family_tag"], "S_TECS G4")
        self.assertEqual(b_stecs["payload_size"], 64)

        m_evo = match_firmware_for_device(0x0200, "VKBsim Gladiator EVO R", [b_evo, b_stecs])
        m_stecs = match_firmware_for_device(0x012B, "S-TECS MODERN THROTTLE MINI", [b_evo, b_stecs])
        self.assertEqual(m_evo["filename"], "_Gladiator_EVO_v2_20_C.vkb")
        self.assertEqual(m_stecs["filename"], "_STECS_Unified_v2_20_C.vkb")
        self.assertEqual(compare_controller_firmware(0x220C, m_evo)["status"], "up_to_date")
        self.assertEqual(compare_controller_firmware(0x2199, m_stecs)["status"], "update_available_on_disk")

        # 2. resolve_mode_dial_slot from active_mode_dial AND latched STECS B3..B7
        self.assertEqual(resolve_mode_dial_slot({"active_mode_dial": "Pos 4: Elite"}), 4)
        self.assertEqual(resolve_mode_dial_slot({"held": {"throttle": ["5"]}}), 3)
        self.assertIsNone(resolve_mode_dial_slot({"held": {"throttle": ["1"]}}))

        # 3. Headless CLI --leds
        cfg_script = str(ROOT / "vkb-ac8-configurator.py")
        env = dict(os.environ, VKB_FLIGHTDECK_NO_LIVE_HID="1")
        for spec, expect_action in (("off", "off"), ("factory", "factory"), ("10:7,0,0:fast_blink", "set")):
            p = subprocess.run(
                [sys.executable, cfg_script, "--leds", spec, "--leds-dry-run", "--json"],
                capture_output=True, text=True, timeout=15, env=env,
            )
            self.assertEqual(p.returncode, 0, p.stderr)
            d = json.loads(p.stdout)
            self.assertTrue(d["ok"])
            self.assertEqual(d["action"], expect_action)
        p_bad = subprocess.run(
            [sys.executable, cfg_script, "--leds", "bogus_spec", "--leds-dry-run", "--json"],
            capture_output=True, text=True, timeout=15, env=env,
        )
        self.assertEqual(p_bad.returncode, 2)

        # 4. DOM IDs + HTTP /api/hw/firmware/inspect, /api/hw/njoy32/health-check, and /api/last-input mode_dial_rgb
        cfg_mod = _load_configurator()
        for dom_id in ("setup-cli-leds-mode", "setup-cli-leds-cmd", "btn-copy-cli-leds"):
            self.assertIn(f'id="{dom_id}"', cfg_mod.HTML_PAGE)
        hw_html = (ROOT / "port" / "web_ui.html").read_text(encoding="utf-8")
        for dom_id in ("vkb-fw-file", "btn-vkb-fw-scan", "vkb-fw-results"):
            self.assertIn(f'id="{dom_id}"', hw_html)
        self.assertIn("mode_dial_rgb", (ROOT / "port" / "hud.html").read_text(encoding="utf-8"))

        with tempfile.TemporaryDirectory(prefix="vkb-fd-v0317-") as td:
            old_dir, old_cfg, old_prof, old_pause = (
                cfg_mod.CONFIG_DIR, cfg_mod.CONFIG_PATH, cfg_mod.PROFILES_DIR, cfg_mod.PAUSE_PATH
            )
            cfg_mod.CONFIG_DIR = td
            cfg_mod.CONFIG_PATH = os.path.join(td, "bindings.json")
            cfg_mod.PROFILES_DIR = os.path.join(td, "profiles")
            cfg_mod.PAUSE_PATH = os.path.join(td, "paused")
            hw_st = cfg_mod.HwWebState(
                cfg_mod.HwConfig(),
                mode="mock",
                captures_dir=os.path.join(td, "captures"),
                backups_dir=os.path.join(td, "backups"),
            )
            srv = cfg_mod.create_server("127.0.0.1", 0, hw_state=hw_st)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                base = f"http://127.0.0.1:{srv.server_address[1]}"

                def _post(ep, payload):
                    req = urllib.request.Request(
                        base + ep,
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    return json.loads(opener.open(req, timeout=5).read().decode("utf-8"))

                raw_vkb = _make_vkb(b"S_TECS G4", b"VKB", 0x220C, b"Jan  9 2026", b"19:33:43")
                r_fw = _post("/api/hw/firmware/inspect", {
                    "name": "_STECS_Unified_v2_20_C.vkb",
                    "data_b64": base64.b64encode(raw_vkb).decode("ascii"),
                })
                self.assertTrue(r_fw["ok"])
                self.assertEqual(r_fw["bundles"][0]["version_str"], "v2.20.C")

                r_hc = _post("/api/hw/njoy32/health-check", {"dry_run": True})
                self.assertTrue(r_hc["ok"])
                self.assertTrue(r_hc["read_only"])

                with cfg_mod.last_input_lock:
                    old_held_t = list(cfg_mod.last_input["held"]["throttle"])
                    cfg_mod.last_input["held"]["throttle"] = ["4"]  # Mode Dial Pos 2
                try:
                    li = json.loads(opener.open(base + "/api/last-input", timeout=5).read().decode("utf-8"))
                    self.assertEqual(li["mode_dial_slot"], 2)
                    self.assertEqual(li["mode_dial_rgb"], [0, 3, 7])
                finally:
                    with cfg_mod.last_input_lock:
                        cfg_mod.last_input["held"]["throttle"] = old_held_t
            finally:
                srv.shutdown()
                srv.server_close()
                t.join(timeout=2)
                cfg_mod.CONFIG_DIR, cfg_mod.CONFIG_PATH, cfg_mod.PROFILES_DIR, cfg_mod.PAUSE_PATH = (
                    old_dir, old_cfg, old_prof, old_pause
                )

    def test_v0318_hw_nvram_decoders_backup_zip_dark_bench_and_autotune(self):
        """v0.3.18: 0xFFFF HW NVRAM decoders (+0x040/+0x0C0/+0x140), backup-all ZIP, dark bench, & 2s auto-calibrator."""
        import io
        import zipfile
        from port.nvram import (
            decode_njoy32_hw_axes,
            decode_njoy32_hw_buttons,
            inspect_njoy32_curve_table,
            inspect_nvram,
        )

        # 1. Synthetic 0xFFFF-headed 4096 B NVRAM dump
        buf = bytearray(4096)
        buf[0:2] = b"\xff\xff"
        buf[8:10] = (0x220C).to_bytes(2, "little")
        buf[0x040:0x048] = bytes([0x0A, 0x00, 0x00, 0x00, 0xB1, 0x01, 0x0C, 0x1E])
        buf[0x080:0x088] = bytes([0x6E, 0x6D, 0xB5, 0x19, 0x93, 0xC9, 0x64, 0x08])
        buf[0x0C0:0x110] = b"\x80" * 80
        buf[0x140:0x144] = bytes([0x9C, 0x1C, 0x9D, 0x1D])
        buf[0x200:0x204] = bytes([0x80, 0xFF, 0x81, 0xFF])

        axes = decode_njoy32_hw_axes(bytes(buf))
        self.assertEqual(len(axes), 8)
        self.assertTrue(axes[0]["active"])
        self.assertEqual(axes[0]["axis_id_tag"], "0xb1")
        self.assertEqual(axes[0]["resolution_bits"], 12)
        self.assertFalse(axes[1]["active"])

        btns = decode_njoy32_hw_buttons(bytes(buf))
        self.assertEqual(len(btns), 4)
        self.assertEqual(btns[0]["logical_btn"], 29)  # (0x9C & 0x7F) + 1
        self.assertEqual(btns[2]["logical_btn"], 1)   # (0x80 & 0x7F) + 1

        curves = inspect_njoy32_curve_table(bytes(buf))
        self.assertEqual(curves["linear_bytes"], 80)
        self.assertTrue(curves["is_linear_default"])

        insp = inspect_nvram(bytes(buf))
        self.assertEqual(insp["profile_stats"]["active_hw_axes"], 1)
        self.assertEqual(insp["profile_stats"]["active_hw_buttons"], 4)

        # 2. compute_hands_off_deadzone
        h_spec = importlib.util.spec_from_file_location("vkb_ac8_hotas_v0318", ROOT / "vkb-ac8-hotas.py")
        hotas_mod = importlib.util.module_from_spec(h_spec)
        assert h_spec.loader is not None
        h_spec.loader.exec_module(hotas_mod)
        quiet = hotas_mod.compute_hands_off_deadzone([2047, 2048, 2048, 2049], 0, 4095, centered=True)
        self.assertEqual(quiet["recommended_dz"], 0.02)
        self.assertEqual(quiet["suggested_center"], 2048)

        noisy = hotas_mod.compute_hands_off_deadzone([1960, 2120, 2000, 2100], 0, 4095, centered=True)
        self.assertGreater(noisy["recommended_dz"], 0.05)

        off_center = hotas_mod.compute_hands_off_deadzone([2140, 2142, 2138, 2140], 0, 4095, centered=True)
        self.assertEqual(off_center["suggested_center"], 2140)
        self.assertGreater(off_center["center_drift_pct"], 3.0)

        # 3. DOM IDs + GET /api/hw/njoy32/backup-all.zip?dry_run=1
        cfg_mod = _load_configurator()
        for dom_id in ("btn-auto-tune-dz", "btn-mon-auto-tune-dz"):
            self.assertIn(f'id="{dom_id}"', cfg_mod.HTML_PAGE)
        hw_html = (ROOT / "port" / "web_ui.html").read_text(encoding="utf-8")
        for needle in (
            'id="btn-guided-backup-all-zip"',
            'html[data-theme="dark"]',
            "Decoded Hardware Axes @+0x040",
            "Decoded Hardware Button Matrix @+0x140",
        ):
            self.assertIn(needle, hw_html)

        with tempfile.TemporaryDirectory(prefix="vkb-fd-v0318-") as td:
            hw_st = cfg_mod.HwWebState(
                cfg_mod.HwConfig(),
                mode="mock",
                captures_dir=os.path.join(td, "captures"),
                backups_dir=os.path.join(td, "backups"),
            )
            srv = cfg_mod.create_server("127.0.0.1", 0, hw_state=hw_st)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                base = f"http://127.0.0.1:{srv.server_address[1]}"
                zraw = opener.open(base + "/api/hw/njoy32/backup-all.zip?dry_run=1", timeout=5).read()
                with zipfile.ZipFile(io.BytesIO(zraw), "r") as zf:
                    self.assertIn("manifest.json", zf.namelist())
                    man = json.loads(zf.read("manifest.json").decode("utf-8"))
                    self.assertEqual(man["format"], "vkb-flightdeck-nvram-backup")
                    self.assertTrue(man["read_only"])
                    self.assertTrue(man["dry_run"])
            finally:
                srv.shutdown()
                srv.server_close()
                t.join(timeout=2)

    def test_v0319_tuning_collapsible_cli_backup_zip_and_diag_hw_health(self):
        """v0.3.19: collapsible Tuning sections, --backup-nvram-zip CLI, and HW health in diagnostics ZIP."""
        import io
        import subprocess
        import zipfile
        cfg_mod = _load_configurator()
        # 1. Collapsible Tuning DOM IDs & CSS + shortcuts hint
        for needle in (
            'id="tuning-sec-split"',
            'id="tuning-sec-leds"',
            'id="tuning-sec-telemetry"',
            "--backup-nvram-zip",
        ):
            self.assertIn(needle, cfg_mod.HTML_PAGE)
        css_text = (ROOT / "ui" / "configurator.css").read_text(encoding="utf-8")
        self.assertIn(".tuning-sub", css_text)

        # 2. Diagnostics bundle includes redacted hardware_health.json + issue_template section
        from port.diagnostics_bundle import build_diagnostic_bundle_zip

        fake_health = {
            "ok": True,
            "summary": "2 VKB controller(s) checked (read-only)",
            "controllers": [
                {
                    "product": "VKBsim Gladiator EVO R",
                    "path": "/dev/hidraw20",
                    "fw_version": "v2.20.C",
                    "fw_status": "up_to_date",
                    "profile_stats": {"active_hw_axes": 8, "active_hw_buttons": 34, "active_leds": 5},
                }
            ],
        }
        _zname, zbytes = build_diagnostic_bundle_zip(
            app_version="0.3.19",
            build_id="test",
            diagnostics={"summary": {}},
            setup_status={},
            active_config={"settings": {}},
            profile_names=[],
            last_input={},
            hw_health=fake_health,
        )
        with zipfile.ZipFile(io.BytesIO(zbytes), "r") as zf:
            names = set(zf.namelist())
            self.assertIn("hardware_health.json", names)
            self.assertIn("issue_template.md", names)
            hh = json.loads(zf.read("hardware_health.json").decode("utf-8"))
            self.assertTrue(hh["ok"])
            self.assertEqual(hh["controllers"][0]["fw_version"], "v2.20.C")
            tpl = zf.read("issue_template.md").decode("utf-8")
            self.assertIn("Controller Firmware & NVRAM Health", tpl)
            self.assertIn("VKBsim Gladiator EVO R", tpl)

        # 3. Live GET /api/diagnostics/bundle returns ZIP with hardware_health.json
        with tempfile.TemporaryDirectory(prefix="vkb-fd-v0319-") as td:
            hw_st = cfg_mod.HwWebState(
                cfg_mod.HwConfig(),
                mode="mock",
                captures_dir=os.path.join(td, "captures"),
                backups_dir=os.path.join(td, "backups"),
            )
            srv = cfg_mod.create_server("127.0.0.1", 0, hw_state=hw_st)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                base = f"http://127.0.0.1:{srv.server_address[1]}"
                braw = opener.open(base + "/api/diagnostics/bundle", timeout=5).read()
                with zipfile.ZipFile(io.BytesIO(braw), "r") as zf:
                    self.assertIn("hardware_health.json", zf.namelist())
            finally:
                srv.shutdown()
                srv.server_close()
                t.join(timeout=2)

            # 4. Headless CLI --backup-nvram-zip --dry-run --json
            out_zip = os.path.join(td, "cli-backup.zip")
            env = dict(os.environ)
            env["VKB_FLIGHTDECK_NO_LIVE_HID"] = "1"
            proc = subprocess.run(
                [sys.executable, str(ROOT / "vkb-ac8-configurator.py"), "--backup-nvram-zip", out_zip, "--dry-run", "--json"],
                capture_output=True,
                text=True,
                timeout=15,
                env=env,
            )
            self.assertEqual(proc.returncode, 0, f"stderr={proc.stderr} stdout={proc.stdout}")
            payload = json.loads(proc.stdout)
            self.assertTrue(payload["ok"])
            self.assertTrue(payload["dry_run"])
            self.assertEqual(payload["path"], out_zip)
            self.assertTrue(os.path.isfile(out_zip))
            with zipfile.ZipFile(out_zip, "r") as zf:
                self.assertIn("manifest.json", zf.namelist())
                man = json.loads(zf.read("manifest.json").decode("utf-8"))
                self.assertEqual(man["format"], "vkb-flightdeck-nvram-backup")
                self.assertTrue(man["read_only"])
                self.assertTrue(man["dry_run"])

    def test_v0320_all_axes_autotune_watchers_live_diff_and_print_kneeboard(self):
        """v0.3.20: Axis Monitor DZ overlay, Watcher detent/LED actions, Live-vs-Backup NVRAM diff, Print PDF Kneeboard."""
        import base64
        import io
        import zipfile
        from port.nvram import diff_nvram

        # 1. Watcher entry parsing & rich action matching (backwards-compatible with string entries)
        h_spec = importlib.util.spec_from_file_location("vkb_ac8_hotas_v0320", ROOT / "vkb-ac8-hotas.py")
        hotas_mod = importlib.util.module_from_spec(h_spec)
        assert h_spec.loader is not None
        h_spec.loader.exec_module(hotas_mod)

        legacy = hotas_mod.parse_game_watcher_entry("my-dcs")
        self.assertEqual(legacy, {"profile": "my-dcs", "detent_preset": "", "led_mode": ""})
        rich = hotas_mod.parse_game_watcher_entry({"profile": "elite", "detent_preset": "Space 6DoF (50% Center)", "led_mode": "stealth"})
        self.assertEqual(rich["detent_preset"], "Space 6DoF (50% Center)")
        self.assertEqual(rich["led_mode"], "stealth")
        watchers = {
            "DCS.exe": "dcs-prof",
            "EliteDangerous64.exe": {"profile": "", "detent_preset": "Space 6DoF (50% Center)", "led_mode": "reactive"},
        }
        m_act = hotas_mod.match_game_watcher_action(["/bin/wine EliteDangerous64.exe"], watchers)
        self.assertIsNotNone(m_act)
        self.assertEqual(m_act[0], "EliteDangerous64.exe")
        self.assertEqual(m_act[1]["led_mode"], "reactive")
        # Legacy match_game_watcher still works for string profile entries
        self.assertEqual(hotas_mod.match_game_watcher(["DCS.exe"], watchers), ("DCS.exe", "dcs-prof"))

        # 2. Enriched diff_nvram compares 0xFFFF HW axes, curves, HW buttons, LEDs
        a = bytearray(4096)
        a[0:2] = b"\xff\xff"
        a[8:10] = (0x220C).to_bytes(2, "little")
        a[0x040:0x048] = bytes([0xB1, 0x05, 0x02, 0x00, 0x20, 0x01, 0x00, 0x00])
        a[0x0C0:0x140] = bytes([0x80] * 128)
        a[0x140:0x142] = bytes([0x9C, 0x00])
        a[0x3B8:0x3BE] = bytes([0x0A, 0x10, 0x00, 0x10, 0x40, 0x0A])
        b = bytearray(a)
        b[0x0C5] = 0x90
        b[0x140] = 0x9D
        b[0x3B8] = 0x02
        drep = diff_nvram(bytes(a), bytes(b), ng=True)
        self.assertFalse(drep["identical"])
        self.assertEqual(drep["curve_changed_bytes"], 1)
        self.assertGreaterEqual(len(drep["hw_buttons_diffs"]), 1)
        self.assertGreaterEqual(len(drep["led_events_diffs"]), 1)
        self.assertIn("v2.20.C", drep["fw_version_a"])

        # 3. POST /api/hw/njoy32/diff-live (dry_run=1 with uploaded .zip backup)
        cfg_mod = _load_configurator()
        for needle in (
            "Auto-Tune All Axes (2s)",
            "Print / Save PDF",
            "Per-Game Auto Profile, Detent &amp; LED Switchers",
        ):
            self.assertIn(needle, cfg_mod.HTML_PAGE)
        css_txt = (ROOT / "ui" / "configurator.css").read_text(encoding="utf-8")
        self.assertIn(".axis-meter-dz", css_txt)
        self.assertIn("@page { size: landscape;", css_txt)
        hw_html = (ROOT / "port" / "web_ui.html").read_text(encoding="utf-8")
        self.assertIn('id="btn-njoy32-diff-live"', hw_html)

        zbuf = io.BytesIO()
        with zipfile.ZipFile(zbuf, "w") as zf:
            zf.writestr("mock_decrypted.bin", bytes(a))
        z_b64 = base64.b64encode(zbuf.getvalue()).decode("ascii")

        with tempfile.TemporaryDirectory(prefix="vkb-fd-v0320-") as td:
            hw_st = cfg_mod.HwWebState(
                cfg_mod.HwConfig(),
                mode="mock",
                captures_dir=os.path.join(td, "captures"),
                backups_dir=os.path.join(td, "backups"),
            )
            srv = cfg_mod.create_server("127.0.0.1", 0, hw_state=hw_st)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                base = f"http://127.0.0.1:{srv.server_address[1]}"
                req = urllib.request.Request(
                    base + "/api/hw/njoy32/diff-live",
                    data=json.dumps({"data_b64": z_b64, "dry_run": True}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                res = json.loads(opener.open(req, timeout=5).read().decode("utf-8"))
                self.assertTrue(res["ok"])
                self.assertTrue(res["read_only"])
                self.assertTrue(res["identical"])
                self.assertEqual(res["backup_member"], "mock_decrypted.bin")
            finally:
                srv.shutdown()
                srv.server_close()
                t.join(timeout=2)

    def test_v0321_file_controls_help_menus_and_about_dialog(self):
        """v0.3.21: split File/Controls/Help menus, About dialog DOM, and enriched /api/meta."""
        cfg_mod = _load_configurator()
        for dom_id in (
            "btn-file",
            "file-menu",
            "btn-tools",
            "tools-menu",
            "btn-help",
            "help-menu",
            "btn-about",
            "about-dialog",
            "about-version-pill",
            "about-hw-list",
            "about-copy-info",
        ):
            self.assertIn(f'id="{dom_id}"', cfg_mod.HTML_PAGE)

        css_txt = (ROOT / "ui" / "configurator.css").read_text(encoding="utf-8")
        for needle in ("--file-btn", "--tools-btn", "--help-btn", ".menu-trigger"):
            self.assertIn(needle, css_txt)

        with tempfile.TemporaryDirectory(prefix="vkb-fd-v0321-") as td:
            hw_st = cfg_mod.HwWebState(
                cfg_mod.HwConfig(),
                mode="mock",
                captures_dir=os.path.join(td, "captures"),
                backups_dir=os.path.join(td, "backups"),
            )
            srv = cfg_mod.create_server("127.0.0.1", 0, hw_state=hw_st)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                base = f"http://127.0.0.1:{srv.server_address[1]}"
                meta = json.loads(opener.open(base + "/api/meta", timeout=5).read().decode("utf-8"))
                self.assertEqual(meta["version"], "0.3.23")
                self.assertEqual(meta["license"], "MIT")
                self.assertTrue(meta.get("python_version"))
                self.assertTrue(meta.get("platform"))
                self.assertEqual(meta["repo_url"], "https://github.com/oshata/vkb-flightdeck")
            finally:
                srv.shutdown()
                srv.server_close()
                t.join(timeout=2)

    def test_v0322_led_ux_topbar_stecs_gauge_and_nvram_snapshot(self):
        """v0.3.22: single-row top bar, Stealth toggle, STECS gauge, LED palette UX, and timestamped NVRAM snapshots."""
        cfg_mod = _load_configurator()
        for needle in (
            'id="btn-bar-stealth"',
            'id="active-profile-pill"',
            'id="stecs-mini-gauge"',
            'id="stecs-gauge-fill"',
            'id="palette-reactive-toggle"',
            'id="led-adv-routing"',
            "Hardware Bench [Experimental]",
        ):
            self.assertIn(needle, cfg_mod.HTML_PAGE)

        js05 = (ROOT / "ui" / "js" / "05-tools-modals.js").read_text(encoding="utf-8")
        for needle in ("rgb3ToHex", "hexToRgb3", "led-color-picker", "Flight & Layer States", "STECS 5-Pos Mode Dial"):
            self.assertIn(needle, js05)

        hw_html = (ROOT / "port" / "web_ui.html").read_text(encoding="utf-8")
        self.assertIn('id="btn-njoy32-save-snapshot"', hw_html)

        with tempfile.TemporaryDirectory(prefix="vkb-fd-v0322-") as td:
            hw_st = cfg_mod.HwWebState(
                cfg_mod.HwConfig(),
                mode="mock",
                captures_dir=os.path.join(td, "captures"),
                backups_dir=os.path.join(td, "backups"),
            )
            srv = cfg_mod.create_server("127.0.0.1", 0, hw_state=hw_st)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                base = f"http://127.0.0.1:{srv.server_address[1]}"
                sreq = urllib.request.Request(
                    base + "/api/hw/njoy32/save-snapshot",
                    data=b'{"dry_run": true}',
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                sres = json.loads(opener.open(sreq, timeout=5).read().decode("utf-8"))
                self.assertTrue(sres["ok"])
                self.assertEqual(len(sres["snapshots"]), 1)
                snap_name = sres["snapshots"][0]["name"]
                self.assertTrue(snap_name.startswith("snap_"))
                self.assertEqual(sres["snapshots"][0]["size"], 4096)

                blist = json.loads(opener.open(base + "/api/hw/backups", timeout=5).read().decode("utf-8"))
                self.assertTrue(any(b["name"] == snap_name for b in blist["backups"]))

                dreq = urllib.request.Request(
                    base + "/api/hw/njoy32/diff-live",
                    data=json.dumps({"backup": snap_name, "dry_run": True}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                dres = json.loads(opener.open(dreq, timeout=5).read().decode("utf-8"))
                self.assertTrue(dres["ok"])
                self.assertTrue(dres["identical"])
            finally:
                srv.shutdown()
                srv.server_close()
                t.join(timeout=2)

    def test_v0323_no_ui_emoji_and_tabbed_led_dialog(self):
        """v0.3.23: zero UI emoji, compact 4-tab Controller LEDs dialog with 3-way mode bar, calm workspace bar."""
        import re

        emoji_re = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
        ui_files = [ROOT / "ui" / "configurator.html"] + sorted((ROOT / "ui" / "js").glob("*.js"))
        for fpath in ui_files:
            txt = fpath.read_text(encoding="utf-8")
            hits = emoji_re.findall(txt)
            self.assertEqual(hits, [], f"Unexpected emoji in {fpath.name}: {hits}")

        cfg_mod = _load_configurator()
        for needle in (
            'id="btn-palette-factory-restore"',
            'id="btn-led-mode-reactive"',
            'id="btn-palette-all-off"',
            'data-led-tab="core"',
            'data-led-tab="dial"',
            'data-led-tab="sim"',
            'data-led-tab="hw"',
        ):
            self.assertIn(needle, cfg_mod.HTML_PAGE)

        css_txt = (ROOT / "ui" / "configurator.css").read_text(encoding="utf-8")
        self.assertNotIn(".led-preset-dot", css_txt)
        self.assertNotIn("linear-gradient(90deg, #2563eb", css_txt)
        self.assertIn(".led-mode-bar", css_txt)
        self.assertIn(".led-tabs", css_txt)


if __name__ == "__main__":
    unittest.main(verbosity=2)
