"""Phase 1 local web bench for the VKBDevCfg HID protocol port (stdlib only).

Exposes only what `port/` actually honours today (spec §6 UI policy):
  * HID device scan (`hidapi`) + link/geometry/INI configuration
  * Engine A `read` / `backup`, `diff`, Engine B `write` / `restore`
  * §10.2/§10.3 section-list mask builder, dry-run frame inspector & partial send
  * Live `monitor` + `--tap` capture recording, §E frame import, §6 `analyse`,
    and `--from-capture` replay

Every state-changing hardware operation (`/api/restore`, `/api/write`,
`/api/partial/send`, `/api/short`, and `/api/monitor` with `cmd`) refuses with
HTTP 409 unless `confirm_write=True` is explicitly provided, mirroring the CLI
`--yes` safety gate before opening a real HID handle.
"""
from __future__ import annotations

import base64
import copy
import hashlib
import json
import pathlib
import threading
import time
import urllib.parse
import webbrowser
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .block_io import (MASK_BITS_CLASSIC, MASK_BITS_NG, PARTIAL_SECTIONS_GLOBAL,
                       PARTIAL_SECTIONS_PROFILE, TransferError, block_read,
                       block_write, effective_partial_mask,
                       negotiate_read_block, njoy32_read_block,
                       partial_sections, partial_write_report,
                       send_partial_mask)
from .capture import (CaptureError, CaptureWriter, TappingLink, analyse_capture,
                      classify, load_capture, summarise,
                      summarise_write_findings, transactions,
                      write_usbpcap_to_jsonl)
from .cli import (CALIBRATION_LABELS, _describe_outcome, _digests, _fmt_mask,
                  _hexdump, _ini_lines, _manifest_for, _offsets)
from .config import Config, parse_block_mask
from .frame import MARKER_REPLY, FrameError
from .hid_link import DeviceNotFound, HidLink, probe_hidraw_feature_geometry
from .led import LED_MODES, build_led_test_report, pack_led_entry, send_led_test
from .mock import MockLink
from .nvram import derive_njoy32_rc4_key, diff_nvram, inspect_nvram, rc4_crypt
from .replay import ReplayError, ReplayLink
from .short_cmd import build_short_frame, short_cmd
from .zconfig import parse_zconfig_ini, udev_rules_text

VKB_VIDS = {0x231D, 0x007E}
VALID_MODES = ("mock", "hardware", "replay")
UI_HTML_PATH = pathlib.Path(__file__).resolve().with_name("web_ui.html")


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def _safe_child(root: pathlib.Path, filename: str) -> pathlib.Path:
    """Resolve a single-segment filename strictly inside *root*."""
    if not isinstance(filename, str) or not filename:
        raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_name",
                       "filename must be a non-empty string")
    if "/" in filename or "\\" in filename or filename in (".", "..") or ".." in filename:
        raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_name",
                       f"unsafe filename {filename!r}")
    if filename.startswith("."):
        raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_name",
                       f"hidden filename {filename!r} is not allowed")
    root_resolved = root.resolve()
    target = (root_resolved / filename).resolve()
    if target.parent != root_resolved:
        raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_name",
                       f"path escapes target directory: {filename!r}")
    return target


def _parse_int(value, *, name: str = "value", allow_none: bool = False) -> int | None:
    if value is None:
        if allow_none:
            return None
        raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_number",
                       f"{name} is required")
    if isinstance(value, bool):
        raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_number",
                       f"{name} must be an integer, not bool")
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            if allow_none:
                return None
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_number",
                           f"{name} cannot be empty")
        try:
            return int(text, 0)
        except ValueError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_number",
                           f"invalid integer for {name}: {value!r}") from exc
    raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_number",
                   f"invalid type for {name}")


def _parse_mask(value, *, name: str = "mask") -> int | None:
    if value is None:
        return None
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, str):
        s = value.strip().lower()
        if s in ("", "none", "-"):
            return None
        try:
            return parse_block_mask(s)
        except ValueError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_mask",
                           f"invalid hex mask for {name}: {value!r}") from exc
    raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_mask",
                   f"invalid type for {name}")


def _parse_bool(value, *, name: str = "flag") -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return bool(value)
    if isinstance(value, str):
        low = value.strip().lower()
        if low in ("1", "true", "yes", "on"):
            return True
        if low in ("0", "false", "no", "off", ""):
            return False
    raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_bool",
                   f"invalid boolean for {name}: {value!r}")


def _decode_b64(text: str, *, name: str = "data_b64") -> bytes:
    if not isinstance(text, str):
        raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_payload",
                       f"{name} must be a base64 string")
    try:
        return base64.b64decode(text, validate=True)
    except Exception as exc:
        raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_payload",
                       f"invalid base64 in {name}: {exc}") from exc


def _hexdump_preview(data: bytes, limit: int = 512) -> tuple[str, bool]:
    clipped = data[:limit]
    return _hexdump(clipped), len(data) > limit


class WebState:
    """Thread-safe controller for the Phase 1 VKB bench."""

    def __init__(self, cfg: Config | None = None, *, mode: str = "mock",
                 ng: bool = False, replay_file: str | None = None,
                 captures_dir: str | pathlib.Path = "captures",
                 backups_dir: str | pathlib.Path = "backups") -> None:
        if mode not in VALID_MODES:
            raise ValueError(f"unsupported mode {mode!r}")
        self.cfg = copy.deepcopy(cfg) if cfg is not None else Config()
        self.mode = mode
        self.ng = bool(ng)
        self.replay_file = replay_file
        self._cli_replay_file = replay_file
        self.captures_dir = pathlib.Path(captures_dir)
        self.backups_dir = pathlib.Path(backups_dir)
        self.mock = MockLink()
        self._lock = threading.Lock()

    # -- link & safety helpers ---------------------------------------------
    def _require_write_confirm(self, body: dict, action: str) -> None:
        if self.mode != "hardware":
            return
        if body.get("confirm_write") is True:
            return
        raise ApiError(
            HTTPStatus.CONFLICT,
            "confirmation_required",
            f"Confirmation required before {action} on real hardware "
            f"(equivalent to CLI --yes). Back up the target region first.",
        )

    def _resolve_replay_path(self, name: str | None) -> pathlib.Path:
        if not name:
            raise ApiError(HTTPStatus.BAD_REQUEST, "missing_replay_file",
                           "replay mode requires a capture file")
        if self._cli_replay_file and name == self._cli_replay_file:
            p = pathlib.Path(name)
            if p.exists():
                return p
        return _safe_child(self.captures_dir, name)

    def _normalize_tap_name(self, tap: str | None) -> str | None:
        if tap is None:
            return None
        name = tap.strip()
        if not name:
            return None
        if not name.endswith(".jsonl"):
            name += ".jsonl"
        _safe_child(self.captures_dir, name)
        return name

    def _with_link(self, tap: str | None, fn):
        tap_name = self._normalize_tap_name(tap)
        raw_link = None
        close_raw = False
        cap: CaptureWriter | None = None
        try:
            if self.mode == "mock":
                # Reset per-transfer cursors while preserving persistent memory.
                self.mock._rcursor = None
                self.mock._wcursor = None
                self.mock.pending.clear()
                raw_link = self.mock
            elif self.mode == "replay":
                rpath = self._resolve_replay_path(self.replay_file)
                raw_link = ReplayLink.from_capture(rpath)
                close_raw = True
            else:
                raw_link = HidLink.open(self.cfg)
                close_raw = True

            link = raw_link
            if tap_name:
                self.captures_dir.mkdir(parents=True, exist_ok=True)
                cap_path = _safe_child(self.captures_dir, tap_name)
                cap = CaptureWriter(cap_path, header={
                    "verb": "ui",
                    "mode": self.mode,
                    "cfg": asdict(self.cfg),
                })
                link = TappingLink(raw_link, cap)

            result = fn(link)
            return result, tap_name
        except ApiError:
            raise
        except (TransferError, FrameError, DeviceNotFound, CaptureError,
                ReplayError, OSError) as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "link_error", str(exc)) from exc
        finally:
            if cap is not None:
                cap.close()
            if close_raw and raw_link is not None:
                close_fn = getattr(raw_link, "close", None)
                if close_fn is not None:
                    close_fn()

    # -- state & config ----------------------------------------------------
    def _state_payload(self) -> dict:
        return {
            "mode": self.mode,
            "ng": self.ng,
            "replay_file": self.replay_file,
            "cfg": asdict(self.cfg),
            "ini_lines": _ini_lines(self.cfg),
            "mock": {
                "mem_size": len(self.mock.mem),
                "partial_ack": self.mock.partial_ack,
                "requests_count": len(self.mock.requests),
                "partial_masks": [f"{m:#06x}" for m in self.mock.partial_masks],
            },
            "captures_dir": str(self.captures_dir),
            "backups_dir": str(self.backups_dir),
        }

    def get_state(self) -> dict:
        with self._lock:
            return self._state_payload()

    def update_config(self, body: dict) -> dict:
        with self._lock:
            if "mode" in body:
                mode = body["mode"]
                if mode not in VALID_MODES:
                    raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_mode",
                                   f"mode must be one of {VALID_MODES}")
                self.mode = mode
            if "ng" in body:
                self.ng = _parse_bool(body["ng"], name="ng")
            if "replay_file" in body:
                rf = body["replay_file"]
                if rf is None or rf == "":
                    self.replay_file = None
                else:
                    if not (self._cli_replay_file and rf == self._cli_replay_file):
                        _safe_child(self.captures_dir, rf)
                    self.replay_file = rf
            if "mock_partial_ack" in body:
                self.mock.partial_ack = _parse_bool(
                    body["mock_partial_ack"], name="mock_partial_ack")

            cfg_in = body.get("cfg", body)
            if not isinstance(cfg_in, dict):
                raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_config",
                               "cfg must be a JSON object")

            int_fields = (
                "report_id", "input_id", "report_size", "fw_report_size",
                "max_read_chunk", "max_call_bytes", "buffer_bytes",
                "header_offset", "reply_header_offset",
                "long_write_header_offset", "poll_ms", "first_reply_polls",
                "reply_timeout_ms", "write_retries", "inter_chunk_delay_ms",
                "read_delay1_ms", "partial_ack_polls", "partial_settle_ms",
            )
            nullable_int_fields = ("vid", "pid")
            bool_fields = (
                "advance_addr_per_chunk", "verify_reply_crc",
                "partial_write", "partial_calibration", "partial_force_keys",
            )
            mask_fields = (
                "partial_write_mask", "partial_write_mask_ng",
                "partial_calibration_mask",
            )

            for field_name in int_fields:
                if field_name in cfg_in:
                    val = _parse_int(cfg_in[field_name], name=field_name)
                    setattr(self.cfg, field_name, val)

            for field_name in nullable_int_fields:
                if field_name in cfg_in:
                    val = _parse_int(cfg_in[field_name], name=field_name,
                                     allow_none=True)
                    setattr(self.cfg, field_name, val)

            if "path" in cfg_in:
                p = cfg_in["path"]
                if p is not None and not isinstance(p, str):
                    raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_path",
                                   "path must be a string or null")
                self.cfg.path = p or None
                if (self.cfg.path and "report_id" not in cfg_in
                        and "report_size" not in cfg_in):
                    geom = probe_hidraw_feature_geometry(self.cfg.path)
                    if geom is not None:
                        self.cfg.report_id, self.cfg.report_size = geom

            if "report_id_mode" in cfg_in:
                rim = cfg_in["report_id_mode"]
                if rim not in ("prepend", "inline"):
                    raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_mode",
                                   "report_id_mode must be 'prepend' or 'inline'")
                self.cfg.report_id_mode = rim

            if "reply_crc_scope" in cfg_in:
                rcs = cfg_in["reply_crc_scope"]
                if rcs not in ("payload", "cumulative"):
                    raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_scope",
                                   "reply_crc_scope must be 'payload' or 'cumulative'")
                self.cfg.reply_crc_scope = rcs

            for field_name in bool_fields:
                if field_name in cfg_in:
                    setattr(self.cfg, field_name,
                            _parse_bool(cfg_in[field_name], name=field_name))

            for field_name in mask_fields:
                if field_name in cfg_in:
                    setattr(self.cfg, field_name,
                            _parse_mask(cfg_in[field_name], name=field_name))

            return self._state_payload()

    def reset_mock(self) -> dict:
        with self._lock:
            keep_ack = self.mock.partial_ack
            self.mock = MockLink(partial_ack=keep_ack)
            return self._state_payload()

    # -- device scan -------------------------------------------------------
    def scan(self) -> dict:
        try:
            import hid
        except ImportError:
            return {
                "hidapi_available": False,
                "mock_available": True,
                "devices": [],
                "hint": ("hidapi is not installed (`pip install hidapi` or "
                         "`python3-hidapi`). Use Mock or Replay mode offline."),
            }
        raw = hid.enumerate() or []
        devices = []
        for d in raw:
            vid = int(d.get("vendor_id") or 0)
            pid = int(d.get("product_id") or 0)
            path = d.get("path") or b""
            if isinstance(path, bytes):
                path = path.decode("utf-8", "replace")
            geom = probe_hidraw_feature_geometry(path)
            devices.append({
                "vendor_id": vid,
                "vendor_hex": f"{vid:#06x}",
                "product_id": pid,
                "product_hex": f"{pid:#06x}",
                "product_string": d.get("product_string") or "",
                "manufacturer_string": d.get("manufacturer_string") or "",
                "serial_number": d.get("serial_number") or "",
                "interface_number": d.get("interface_number"),
                "usage_page": d.get("usage_page"),
                "usage": d.get("usage"),
                "path": path,
                "is_vkb": vid in VKB_VIDS,
                "feature_report_id": geom[0] if geom else None,
                "feature_report_size": geom[1] if geom else None,
            })
        devices.sort(key=lambda item: (not item["is_vkb"], item["vendor_id"],
                                       item["product_id"]))
        return {
            "hidapi_available": True,
            "mock_available": True,
            "devices": devices,
            "hint": ("If VKB devices do not appear or fail to open, install a "
                     "udev rule for VID 231d (or 007e) with MODE=\"0660\"."),
        }

    # -- backups / diff / restore -----------------------------------------
    def list_backups(self) -> dict:
        if not self.backups_dir.exists():
            return {"backups": []}
        items = []
        for entry in sorted(self.backups_dir.iterdir(),
                            key=lambda p: p.stat().st_mtime, reverse=True):
            if not entry.is_file() or entry.suffix != ".bin":
                continue
            stat = entry.stat()
            man = _manifest_for(str(entry))
            items.append({
                "name": entry.name,
                "size": stat.st_size,
                "mtime": round(stat.st_mtime, 3),
                "manifest": man,
            })
        return {"backups": items}

    def get_backup(self, name: str, *, hex_view: bool = False) -> dict | bytes:
        path = _safe_child(self.backups_dir, name)
        if not path.is_file():
            raise ApiError(HTTPStatus.NOT_FOUND, "not_found",
                           f"backup {name!r} not found")
        data = path.read_bytes()
        if not hex_view:
            return data
        preview, truncated = _hexdump_preview(data, limit=4096)
        return {
            "name": path.name,
            "size": len(data),
            "manifest": _manifest_for(str(path)),
            "hexdump": preview,
            "truncated": truncated,
        }

    def backup(self, body: dict) -> dict:
        cmd = _parse_int(body.get("cmd"), name="cmd")
        addr = _parse_int(body.get("addr", 0), name="addr")
        size = _parse_int(body.get("size"), name="size")
        fw = _parse_bool(body.get("fw", False), name="fw")
        tap = body.get("tap")
        if size is None or size <= 0:
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_size",
                           "size must be > 0")
        raw_name = body.get("name") or f"backup_{cmd:02x}_{addr:04x}.bin"
        if not isinstance(raw_name, str):
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_name",
                           "name must be a string")
        raw_name = raw_name.strip()
        if not raw_name.endswith(".bin"):
            raw_name += ".bin"
        out_path = _safe_child(self.backups_dir, raw_name)

        with self._lock:
            def run(link):
                ceiling = negotiate_read_block(self.cfg, fw)
                if (self.mode == "hardware" and self.cfg.report_id == 0x59
                        and cmd in (0x02, 0x03, 0x06, 0x0B)):
                    link.drain()
                    res = njoy32_read_block(link, self.cfg, cmd, addr, size)
                else:
                    res = block_read(link, self.cfg, cmd, addr, size, fw=fw)
                return ceiling, res

            (ceiling, res), tap_name = self._with_link(tap, run)
            data = res.data
            sha, crc32 = _digests(data)
            self.backups_dir.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(data)
            manifest = {
                "file": out_path.name,
                "cmd": cmd,
                "addr": addr,
                "size": len(data),
                "requested": size,
                "fw": bool(fw),
                "sha256": sha,
                "crc32": crc32,
                "last_reply_header": {
                    "cmd_raw": res.header.cmd_raw,
                    "size": res.header.size,
                    "addr": res.header.addr,
                },
            }
            pathlib.Path(str(out_path) + ".json").write_text(
                json.dumps(manifest, indent=2, sort_keys=True),
                encoding="utf-8",
            )
            preview, truncated = _hexdump_preview(data)
            return {
                "name": out_path.name,
                "manifest": manifest,
                "incomplete": len(data) != size,
                "crc_ok": res.crc_ok,
                "chunk_ceiling": ceiling,
                "hexdump": preview,
                "hexdump_truncated": truncated,
                "tap_file": tap_name,
            }

    def diff(self, body: dict) -> dict:
        cmd = _parse_int(body.get("cmd"), name="cmd")
        addr = _parse_int(body.get("addr", 0), name="addr")
        size_opt = _parse_int(body.get("size", 0), name="size", allow_none=True) or 0
        fw = _parse_bool(body.get("fw", False), name="fw")
        tap = body.get("tap")

        if body.get("data_b64"):
            want = _decode_b64(body["data_b64"])
            source_label = body.get("name") or "uploaded bytes"
        elif body.get("name"):
            path = _safe_child(self.backups_dir, body["name"])
            if not path.is_file():
                raise ApiError(HTTPStatus.NOT_FOUND, "not_found",
                               f"backup {body['name']!r} not found")
            want = path.read_bytes()
            source_label = path.name
        else:
            raise ApiError(HTTPStatus.BAD_REQUEST, "missing_target",
                           "provide either backup 'name' or 'data_b64'")

        read_size = size_opt or len(want)
        if read_size <= 0:
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_size",
                           "diff size must be > 0")

        with self._lock:
            def run(link):
                if (self.mode == "hardware" and self.cfg.report_id == 0x59
                        and cmd in (0x02, 0x03, 0x06, 0x0B)):
                    link.drain()
                    return njoy32_read_block(link, self.cfg, cmd, addr, read_size)
                return block_read(link, self.cfg, cmd, addr, read_size, fw=fw)

            res, tap_name = self._with_link(tap, run)
            got = res.data

        shared = min(len(got), len(want))
        diffs = []
        first_diff = None
        differing_count = 0
        for i in range(shared):
            if got[i] != want[i]:
                differing_count += 1
                if first_diff is None:
                    first_diff = i
                if len(diffs) < 64:
                    diffs.append({
                        "offset": i,
                        "offset_hex": f"+{i:#06x}",
                        "device_byte": f"{got[i]:02x}",
                        "file_byte": f"{want[i]:02x}",
                    })
        identical = (first_diff is None and len(got) == len(want))
        dev_hex, _ = _hexdump_preview(got, limit=512)
        file_hex, _ = _hexdump_preview(want, limit=512)
        return {
            "identical": identical,
            "source": source_label,
            "addr": addr,
            "device_len": len(got),
            "file_len": len(want),
            "first_diff_offset": first_diff,
            "differing_count": differing_count,
            "diffs": diffs,
            "device_hexdump": dev_hex,
            "file_hexdump": file_hex,
            "crc_ok": res.crc_ok,
            "tap_file": tap_name,
        }

    def restore(self, body: dict) -> dict:
        with self._lock:
            self._require_write_confirm(body, "restoring a backup")
            cmd = _parse_int(body.get("cmd"), name="cmd")
            no_ack = _parse_bool(body.get("no_ack", False), name="no_ack")
            tap = body.get("tap")
            man = None
            if body.get("data_b64"):
                data = _decode_b64(body["data_b64"])
            elif body.get("name"):
                path = _safe_child(self.backups_dir, body["name"])
                if not path.is_file():
                    raise ApiError(HTTPStatus.NOT_FOUND, "not_found",
                                   f"backup {body['name']!r} not found")
                data = path.read_bytes()
                man = _manifest_for(str(path))
            else:
                raise ApiError(HTTPStatus.BAD_REQUEST, "missing_payload",
                               "provide either backup 'name' or 'data_b64'")

            addr_in = _parse_int(body.get("addr"), name="addr", allow_none=True)
            addr = addr_in if addr_in is not None else (man or {}).get("addr", 0)

            def run(link):
                return block_write(link, self.cfg, cmd, data, addr, ack=not no_ack)

            sent, tap_name = self._with_link(tap, run)
            sha, crc32 = _digests(data)
            mismatch = bool(man and man.get("sha256") and man["sha256"] != sha)
            return {
                "sent": sent,
                "total": len(data),
                "addr": addr,
                "sha256": sha,
                "crc32": crc32,
                "manifest_mismatch": mismatch,
                "tap_file": tap_name,
            }

    # -- raw transfers -----------------------------------------------------
    def read_block(self, body: dict) -> dict:
        cmd = _parse_int(body.get("cmd"), name="cmd")
        addr = _parse_int(body.get("addr", 0), name="addr")
        size = _parse_int(body.get("size"), name="size")
        fw = _parse_bool(body.get("fw", False), name="fw")
        tap = body.get("tap")
        if size is None or size <= 0:
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_size",
                           "size must be > 0")
        with self._lock:
            def run(link):
                ceiling = negotiate_read_block(self.cfg, fw)
                if (self.mode == "hardware" and self.cfg.report_id == 0x59
                        and cmd in (0x02, 0x03, 0x06, 0x0B)):
                    link.drain()
                    res = njoy32_read_block(link, self.cfg, cmd, addr, size)
                else:
                    res = block_read(link, self.cfg, cmd, addr, size, fw=fw)
                return ceiling, res

            (ceiling, res), tap_name = self._with_link(tap, run)
            return {
                "size": len(res.data),
                "requested": size,
                "chunk_ceiling": ceiling,
                "header": {
                    "cmd_raw": res.header.cmd_raw,
                    "cmd": res.header.cmd,
                    "size": res.header.size,
                    "addr": res.header.addr,
                    "crc16": res.header.crc16,
                },
                "crc_ok": res.crc_ok,
                "hexdump": _hexdump(res.data),
                "data_b64": base64.b64encode(res.data).decode("ascii"),
                "tap_file": tap_name,
            }

    def write_block(self, body: dict) -> dict:
        with self._lock:
            self._require_write_confirm(body, "writing raw bytes")
            cmd = _parse_int(body.get("cmd"), name="cmd")
            addr = _parse_int(body.get("addr", 0), name="addr")
            no_ack = _parse_bool(body.get("no_ack", False), name="no_ack")
            tap = body.get("tap")
            data = _decode_b64(body.get("data_b64", ""))
            if not data:
                raise ApiError(HTTPStatus.BAD_REQUEST, "empty_payload",
                               "payload must not be empty")

            def run(link):
                return block_write(link, self.cfg, cmd, data, addr, ack=not no_ack)

            sent, tap_name = self._with_link(tap, run)
            return {
                "sent": sent,
                "total": len(data),
                "addr": addr,
                "tap_file": tap_name,
            }

    def send_short(self, body: dict) -> dict:
        with self._lock:
            self._require_write_confirm(body, "sending a §4 short command")
            cmd = _parse_int(body.get("cmd"), name="cmd")
            byte_param = _parse_int(body.get("byte", 0), name="byte")
            word_param = _parse_int(body.get("word", 0), name="word")
            no_reply = _parse_bool(body.get("no_reply", False), name="no_reply")
            tap = body.get("tap")

            def run(link):
                return short_cmd(link, self.cfg, cmd, byte_param, word_param,
                                 expect_reply=not no_reply)

            reply, tap_name = self._with_link(tap, run)
            if no_reply:
                return {
                    "no_reply": True,
                    "reply_ok": True,
                    "reply_marker": None,
                    "hexdump": "",
                    "tap_file": tap_name,
                }
            if reply is None:
                return {
                    "no_reply": False,
                    "reply_ok": False,
                    "reply_marker": None,
                    "hexdump": "",
                    "tap_file": tap_name,
                }
            marker = reply[1] if len(reply) > 1 else None
            return {
                "no_reply": False,
                "reply_ok": marker == MARKER_REPLY,
                "reply_marker": marker,
                "hexdump": _hexdump(reply[:32]),
                "tap_file": tap_name,
            }

    # -- section masks & partial pre-pass (§10.2 / §10.3) ------------------
    def mask_preview(self, body: dict) -> dict:
        with self._lock:
            temp = copy.deepcopy(self.cfg)
            ng = _parse_bool(body.get("ng", self.ng), name="ng")
        calibration = _parse_bool(body.get("calibration", False),
                                  name="calibration")
        if "partial_write" in body:
            temp.partial_write = _parse_bool(body["partial_write"],
                                             name="partial_write")
        if "partial_calibration" in body:
            temp.partial_calibration = _parse_bool(body["partial_calibration"],
                                                   name="partial_calibration")
        if "force_keys" in body:
            temp.partial_force_keys = _parse_bool(body["force_keys"],
                                                  name="force_keys")

        width = (MASK_BITS_NG if (ng and not calibration) else MASK_BITS_CLASSIC)
        if "mask" in body:
            raw_mask = _parse_mask(body.get("mask"), name="mask")
        elif "bits" in body and body["bits"] is not None:
            raw_mask = 0
            for b in body["bits"]:
                bit = _parse_int(b, name="bit")
                if not 0 <= bit < width:
                    raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_bit",
                                   f"bit {bit} outside 0..{width - 1}")
                raw_mask |= 1 << bit
        else:
            raw_mask = (temp.partial_calibration_mask if calibration else
                        temp.partial_write_mask_ng if ng else
                        temp.partial_write_mask)

        if raw_mask is not None:
            raw_mask &= (1 << width) - 1

        if calibration:
            temp.partial_calibration_mask = raw_mask
        elif ng:
            temp.partial_write_mask_ng = raw_mask
        else:
            temp.partial_write_mask = raw_mask

        table = (CALIBRATION_LABELS if calibration else
                 PARTIAL_SECTIONS_PROFILE + PARTIAL_SECTIONS_GLOBAL if ng else
                 PARTIAL_SECTIONS_PROFILE)
        sections = []
        for bit, label in enumerate(table):
            panel = ("calibration" if calibration
                     else "global" if bit >= 8 else "profile")
            sections.append({
                "bit": bit,
                "label": label,
                "panel": panel,
                "checked": bool(raw_mask is not None and (raw_mask >> bit) & 1),
            })

        key = ("PartialCalibrationMask" if calibration
               else "PartialWriteMaskNG" if ng else "PartialWriteMask")
        ini_literal = f"{key}={_fmt_mask(raw_mask, ng, calibration)}"
        eff = effective_partial_mask(temp, ng=ng, calibration=calibration)
        all_ones = raw_mask is not None and raw_mask == (1 << width) - 1
        gate = temp.partial_calibration if calibration else temp.partial_write
        gate_open = bool(gate or temp.partial_force_keys)

        partial_cmd = _parse_int(body.get("partial_cmd"), name="partial_cmd",
                                 allow_none=True)
        dry_run: dict
        if eff is None:
            dry_run = {
                "would_send": False,
                "reason": ("no mask loaded" if raw_mask is None
                           else "all-ones mask -> no-op (0x410b1c)"),
                "form": None,
                "frame_hex": "",
                "hexdump": "",
                "bytes_breakdown": [],
            }
        else:
            frame = partial_write_report(temp, eff, ng=ng, cmd=partial_cmd)
            form = ("next-gen (0x412494)" if ng
                    else "classic (0x412354 @ 0x410bfe)")
            src = ("given by partial_cmd" if partial_cmd is not None
                   else "cfg.report_id: not statically resolvable, §6 item 5")
            breakdown = [
                {"index": 0, "hex": f"{frame[0]:02x}",
                 "note": f"command byte — {src}"},
                {"index": 1, "hex": f"{frame[1]:02x}",
                 "note": "request marker"},
                {"index": 2, "hex": f"{frame[2]:02x}",
                 "note": ("0x55 byte param (CL)" if ng
                          else "0x5A (classic ACK pair byte)")},
            ]
            if ng:
                breakdown += [
                    {"index": 3, "hex": f"{frame[3]:02x}",
                     "note": "mask low byte"},
                    {"index": 4, "hex": f"{frame[4]:02x}",
                     "note": "mask high byte (NG word)"},
                ]
            else:
                breakdown += [
                    {"index": 3, "hex": f"{frame[3]:02x}",
                     "note": "0x14 word-param low byte"},
                    {"index": 4, "hex": f"{frame[4]:02x}",
                     "note": "mask byte (upper half truncated)"},
                ]
            dry_run = {
                "would_send": gate_open,
                "reason": ("ready" if gate_open
                           else "gate closed (enable PartialWrite/Calibration or force_keys)"),
                "form": form,
                "frame_hex": frame[:8].hex(" "),
                "hexdump": _hexdump(frame[:8]),
                "bytes_breakdown": breakdown,
            }

        return {
            "ng": ng,
            "calibration": calibration,
            "width": width,
            "ini_key": key,
            "ini_literal": ini_literal,
            "raw_mask": raw_mask,
            "effective_mask": eff,
            "is_all_ones": all_ones,
            "gate_open": gate_open,
            "sections": sections,
            "dry_run": dry_run,
        }

    def partial_send(self, body: dict) -> dict:
        with self._lock:
            self._require_write_confirm(body, "sending the §10.2 partial mask")
            ng = _parse_bool(body.get("ng", self.ng), name="ng")
            calibration = _parse_bool(body.get("calibration", False),
                                      name="calibration")
            partial_cmd = _parse_int(body.get("partial_cmd"), name="partial_cmd",
                                     allow_none=True)
            tolerate_fault = _parse_bool(body.get("tolerate_fault", True),
                                         name="tolerate_fault")
            tap = body.get("tap")

            prev_cfg = copy.deepcopy(self.cfg)
            try:
                if "mask" in body:
                    m = _parse_mask(body.get("mask"), name="mask")
                    if calibration:
                        self.cfg.partial_calibration_mask = m
                    elif ng:
                        self.cfg.partial_write_mask_ng = m
                    else:
                        self.cfg.partial_write_mask = m
                if "partial_write" in body:
                    self.cfg.partial_write = _parse_bool(
                        body["partial_write"], name="partial_write")
                if "partial_calibration" in body:
                    self.cfg.partial_calibration = _parse_bool(
                        body["partial_calibration"], name="partial_calibration")
                if "force_keys" in body:
                    self.cfg.partial_force_keys = _parse_bool(
                        body["force_keys"], name="force_keys")

                def run(link):
                    return send_partial_mask(
                        link, self.cfg, ng=ng, calibration=calibration,
                        cmd=partial_cmd, abort_on_fault=not tolerate_fault)

                outcome, tap_name = self._with_link(tap, run)
            except Exception:
                self.cfg = prev_cfg
                raise

            selected = []
            if outcome.mask is not None:
                if calibration:
                    selected = [
                        {"bit": b, "label": CALIBRATION_LABELS[b]}
                        for b in range(len(CALIBRATION_LABELS))
                        if (outcome.mask >> b) & 1
                    ]
                else:
                    selected = [
                        {"bit": b, "label": lbl}
                        for b, lbl in partial_sections(
                            outcome.mask,
                            limit=MASK_BITS_NG if ng else MASK_BITS_CLASSIC)
                    ]
            return {
                "status": outcome.status,
                "description": _describe_outcome(outcome.status),
                "ok": outcome.ok,
                "fault": outcome.fault,
                "mask": outcome.mask,
                "mask_hex": _fmt_mask(outcome.mask, ng, calibration),
                "ng": outcome.ng,
                "polls": outcome.polls,
                "selected": selected,
                "tap_file": tap_name,
            }

    # -- captures, §6 analyser & monitor -----------------------------------
    def list_captures(self) -> dict:
        if not self.captures_dir.exists():
            return {"captures": []}
        items = []
        for entry in sorted(self.captures_dir.iterdir(),
                            key=lambda p: p.stat().st_mtime, reverse=True):
            if not entry.is_file() or entry.suffix != ".jsonl":
                continue
            stat = entry.stat()
            header = None
            try:
                with entry.open("r", encoding="utf-8") as fh:
                    first = fh.readline().strip()
                    if first:
                        header = json.loads(first)
            except (OSError, ValueError):
                header = None
            items.append({
                "name": entry.name,
                "size": stat.st_size,
                "mtime": round(stat.st_mtime, 3),
                "header": header,
            })
        return {"captures": items}

    def _analyse_loaded(self, cap) -> dict:
        with self._lock:
            offs = _offsets(self.cfg)
        findings = analyse_capture(cap, header_offsets=offs)
        txs = [
            {
                "index": t.index,
                "t": t.t,
                "tx_hex": t.tx.hex(),
                "rc": t.rc,
                "reply_count": len(t.replies),
            }
            for t in transactions(cap)
        ]
        return {
            "name": pathlib.Path(cap.path).name,
            "header": cap.header,
            "findings": findings.as_dict(),
            "summary_lines": summarise(findings),
            "transactions": txs,
            "frames": findings.frames,
        }

    def import_capture(self, body: dict) -> dict:
        raw_name = body.get("name") or f"import_{int(time.time())}.jsonl"
        if not isinstance(raw_name, str):
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_name",
                           "capture name must be a string")
        raw_name = raw_name.strip()
        if not raw_name.endswith(".jsonl"):
            raw_name += ".jsonl"
        dest = _safe_child(self.captures_dir, raw_name)
        self.captures_dir.mkdir(parents=True, exist_ok=True)

        if "jsonl" in body and body["jsonl"] is not None:
            content = body["jsonl"]
            if not isinstance(content, str) or not content.strip():
                raise ApiError(HTTPStatus.BAD_REQUEST, "empty_capture",
                               "jsonl content is empty")
            dest.write_text(content, encoding="utf-8")
            try:
                cap = load_capture(dest)
            except (CaptureError, ValueError) as exc:
                dest.unlink(missing_ok=True)
                raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_capture",
                               str(exc)) from exc
        elif "frames_text" in body and body["frames_text"] is not None:
            text = body["frames_text"]
            if not isinstance(text, str):
                raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_frames",
                               "frames_text must be a string")
            parsed: list[tuple[str, bytes | None]] = []
            for lineno, line in enumerate(text.splitlines(), 1):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                direction, sep, hexlit = line.partition(" ")
                direction = direction.strip().lower()
                if direction not in ("tx", "rx") or not sep:
                    raise ApiError(
                        HTTPStatus.BAD_REQUEST, "invalid_frames",
                        f"line {lineno}: expected 'tx <hex>' or 'rx <hex|->'")
                hexlit = hexlit.strip().replace(" ", "")
                if hexlit == "-":
                    parsed.append((direction, None))
                else:
                    try:
                        parsed.append((direction, bytes.fromhex(hexlit)))
                    except ValueError as exc:
                        raise ApiError(
                            HTTPStatus.BAD_REQUEST, "invalid_frames",
                            f"line {lineno}: bad hex bytes: {exc}") from exc
            if not parsed:
                raise ApiError(HTTPStatus.BAD_REQUEST, "empty_capture",
                               "no valid frame lines found in frames_text")
            with CaptureWriter(dest, header={"source": "ui-import"}) as writer:
                for direction, payload in parsed:
                    writer.record(direction, payload,
                                  rc=1 if direction == "tx" else None)
            cap = load_capture(dest)
        else:
            raise ApiError(HTTPStatus.BAD_REQUEST, "missing_capture_data",
                           "provide either 'jsonl' or 'frames_text'")

        return self._analyse_loaded(cap)

    def import_pcap(self, body: dict) -> dict:
        raw_name = body.get("name") or f"usbpcap_{int(time.time())}.jsonl"
        if not isinstance(raw_name, str):
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_name",
                           "capture name must be a string")
        stem = pathlib.Path(raw_name.strip()).stem or f"usbpcap_{int(time.time())}"
        out_name = f"{stem}.jsonl"
        b64 = body.get("data_b64")
        if not isinstance(b64, str) or not b64.strip():
            raise ApiError(HTTPStatus.BAD_REQUEST, "missing_pcap_data",
                           "provide base64-encoded .pcap / .pcapng data in 'data_b64'")
        try:
            raw = base64.b64decode(b64.strip())
        except Exception as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_base64",
                           f"bad base64 payload: {exc}") from exc
        if len(raw) > 20 * 1024 * 1024:
            raise ApiError(HTTPStatus.BAD_REQUEST, "pcap_too_large",
                           "pcap file exceeds 20 MiB limit")
        self.captures_dir.mkdir(parents=True, exist_ok=True)
        dest = _safe_child(self.captures_dir, out_name)
        try:
            extracted_count, cap = write_usbpcap_to_jsonl(raw, dest, source_name=raw_name.strip())
        except (CaptureError, ValueError) as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_pcap", str(exc)) from exc
        res = self._analyse_loaded(cap)
        findings = analyse_capture(cap)
        res["extracted_count"] = extracted_count
        res["write_assessment"] = summarise_write_findings(findings)
        return res

    def analyse_capture_req(self, body: dict) -> dict:
        if body.get("name"):
            path = _safe_child(self.captures_dir, body["name"])
            if not path.is_file():
                raise ApiError(HTTPStatus.NOT_FOUND, "not_found",
                               f"capture {body['name']!r} not found")
            try:
                cap = load_capture(path)
            except (CaptureError, ValueError) as exc:
                raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_capture",
                               str(exc)) from exc
            return self._analyse_loaded(cap)

    def import_pcap(self, body: dict) -> dict:
        raw_name = body.get("name") or f"usbpcap_{int(time.time())}.jsonl"
        if not isinstance(raw_name, str):
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_name",
                           "capture name must be a string")
        stem = pathlib.Path(raw_name.strip()).stem or f"usbpcap_{int(time.time())}"
        out_name = f"{stem}.jsonl"
        b64 = body.get("data_b64")
        if not isinstance(b64, str) or not b64.strip():
            raise ApiError(HTTPStatus.BAD_REQUEST, "missing_pcap_data",
                           "provide base64-encoded .pcap / .pcapng data in 'data_b64'")
        try:
            raw = base64.b64decode(b64.strip())
        except Exception as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_base64",
                           f"bad base64 payload: {exc}") from exc
        if len(raw) > 20 * 1024 * 1024:
            raise ApiError(HTTPStatus.BAD_REQUEST, "pcap_too_large",
                           "pcap file exceeds 20 MiB limit")
        self.captures_dir.mkdir(parents=True, exist_ok=True)
        dest = _safe_child(self.captures_dir, out_name)
        try:
            extracted_count, cap = write_usbpcap_to_jsonl(raw, dest, source_name=raw_name.strip())
        except (CaptureError, ValueError) as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_pcap", str(exc)) from exc
        res = self._analyse_loaded(cap)
        findings = analyse_capture(cap)
        res["extracted_count"] = extracted_count
        res["write_assessment"] = summarise_write_findings(findings)
        return res
        raise ApiError(HTTPStatus.BAD_REQUEST, "missing_name",
                       "provide capture 'name'")

    def monitor(self, body: dict) -> dict:
        cmd = _parse_int(body.get("cmd"), name="cmd", allow_none=True)
        byte_param = _parse_int(body.get("byte", 0), name="byte")
        word_param = _parse_int(body.get("word", 0), name="word")
        polls = max(1, min(200, _parse_int(body.get("polls", 10), name="polls")))
        interval_ms = max(0, min(1000, _parse_int(
            body.get("interval_ms", 10), name="interval_ms")))
        max_ms = max(10, min(15000, _parse_int(
            body.get("max_ms", 1500), name="max_ms")))
        no_drain = _parse_bool(body.get("no_drain", False), name="no_drain")
        tap = body.get("tap")

        with self._lock:
            if cmd is not None:
                self._require_write_confirm(
                    body, f"probing with short command {cmd:#04x}")

            offs = _offsets(self.cfg)

            def run(link):
                if not no_drain:
                    link.drain()
                probe_hex = None
                if cmd is not None:
                    frame = build_short_frame(
                        cmd, byte_param, word_param, self.cfg.report_size)
                    probe_hex = frame[:5].hex()
                    link.send_feature(frame)

                reports = []
                deadline = time.monotonic() + max_ms / 1000.0
                attempts = 0
                while len(reports) < polls and attempts < polls * 3 and time.monotonic() < deadline:
                    attempts += 1
                    data = link.get_feature(self.cfg.report_size)
                    if data:
                        fr = classify(data, offs)
                        detail = ""
                        if fr.kind == "header":
                            h = fr.header
                            detail = (f"off={fr.offset} cmd_raw={h.cmd_raw:02x} "
                                      f"size={h.size} addr={h.addr:#06x} "
                                      f"crc={'ok' if fr.crc_ok else 'unchecked/bad'}")
                        elif fr.kind == "partial-ack":
                            detail = "ACK " + ("55 A5 (next-gen)" if fr.ng
                                               else "5A A5 (classic)")
                        elif fr.kind == "short":
                            detail = f"cmd_byte={data[0]:02x}"
                        reports.append({
                            "index": len(reports),
                            "length": len(data),
                            "kind": fr.kind,
                            "detail": detail,
                            "hex": data[:32].hex(" "),
                        })
                    elif self.mode == "mock" and not getattr(link, "pending", None):
                        break
                    if interval_ms:
                        time.sleep(interval_ms / 1000.0)
                return probe_hex, reports

            (probe_hex, reports), tap_name = self._with_link(tap, run)
            return {
                "probe_hex": probe_hex,
                "count": len(reports),
                "reports": reports,
                "tap_file": tap_name,
            }

    def parse_zconfig(self, body: dict) -> dict:
        text = body.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ApiError(HTTPStatus.BAD_REQUEST, "empty_zconfig",
                           "provide zconfig.ini text")
        try:
            res = parse_zconfig_ini(text)
        except Exception as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_zconfig",
                           str(exc)) from exc
        apply_cfg = _parse_bool(body.get("apply", False), name="apply")
        res["applied"] = False
        if apply_cfg and res["suggested_cfg"]:
            with self._lock:
                sug = res["suggested_cfg"]
                if "report_id" in sug:
                    self.cfg.report_id = int(sug["report_id"])
                if "feature_len" in sug:
                    self.cfg.report_size = int(sug["feature_len"])
                if "partial_mask" in sug:
                    self.cfg.partial_write_mask = parse_block_mask(str(sug["partial_mask"]))
                res["applied"] = True
                res["state"] = self._state_payload()
        return res

    def scan_windows_drive(self, body: dict) -> dict:
        """Read-only scan of mounted Windows NTFS drives for zconfig*.ini, .vkb, .cfg, and .pcapng."""
        import importlib.util

        explicit_root = body.get("root") if isinstance(body, dict) else None
        dry_run = _parse_bool(body.get("dry_run", False), name="dry_run") if isinstance(body, dict) else False
        script_path = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "scan-windows-vkb.py"
        if not script_path.is_file():
            raise ApiError(HTTPStatus.NOT_FOUND, "missing_scanner", "scripts/scan-windows-vkb.py not found")
        spec = importlib.util.spec_from_file_location("_vkb_win_scan", str(script_path))
        mod = importlib.util.module_from_spec(spec)
        assert spec is not None and spec.loader is not None
        spec.loader.exec_module(mod)
        return mod.build_windows_scan_report(explicit_root, dry_run=dry_run)

    def inspect_firmware_req(self, body: dict) -> dict:
        """Read-only .vkb firmware header parser (uploaded base64 or mounted Windows drive scan)."""
        from .firmware_vkb import parse_vkb_firmware_bytes

        if isinstance(body, dict) and body.get("data_b64"):
            raw = _decode_b64(str(body["data_b64"]))
            fname = str(body.get("name") or "uploaded.vkb").strip() or "uploaded.vkb"
            try:
                parsed = parse_vkb_firmware_bytes(raw, filename=fname)
            except ValueError as exc:
                raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_vkb_firmware", str(exc)) from exc
            return {"ok": True, "read_only": True, "bundles": [parsed]}
        rep = self.scan_windows_drive(body if isinstance(body, dict) else {})
        bundles: list[dict] = []
        for sc in rep.get("scans") or []:
            bundles.extend(sc.get("vkb_firmware_parsed") or [])
        return {
            "ok": True,
            "read_only": True,
            "mounted": bool(rep.get("mounted")),
            "mount_points": list(rep.get("mount_points") or []),
            "mount_hint": str(rep.get("mount_hint") or ""),
            "bundles": bundles,
        }

    def njoy32_health_check(self, body: dict) -> dict:
        """Strictly read-only controller health & firmware version comparison (zero writes)."""
        import os
        from .firmware_vkb import compare_controller_firmware, match_firmware_for_device

        dry_run = _parse_bool(body.get("dry_run", False), name="dry_run") if isinstance(body, dict) else False
        if dry_run or os.environ.get("VKB_FLIGHTDECK_NO_LIVE_HID") == "1":
            return {
                "ok": True,
                "read_only": True,
                "dry_run": True,
                "controllers": [],
                "windows_bundles_count": 0,
            }
        win_bundles: list[dict] = []
        try:
            win_rep = self.scan_windows_drive({"root": body.get("root")} if isinstance(body, dict) else {})
            for sc in win_rep.get("scans") or []:
                win_bundles.extend(sc.get("vkb_firmware_parsed") or [])
        except Exception:
            win_bundles = []

        try:
            import hid  # type: ignore
        except Exception:
            return {
                "ok": True,
                "read_only": True,
                "dry_run": False,
                "controllers": [],
                "windows_bundles_count": len(win_bundles),
            }

        raw_devs = hid.enumerate() or []
        seen_paths: set = set()
        controllers: list[dict] = []
        with self._lock:
            for d in raw_devs:
                if int(d.get("vendor_id") or 0) != 0x231D:
                    continue
                path = d.get("path")
                if path in seen_paths:
                    continue
                seen_paths.add(path)
                pid = int(d.get("product_id") or 0)
                name = str(d.get("product_string") or f"0x231d:0x{pid:04x}").strip()
                geom = probe_hidraw_feature_geometry(path)
                rid, rsize = geom if geom else (0x59, 129)
                cfg = Config(vid=0x231D, pid=pid, path=path, report_id=rid, report_size=rsize)
                lnk = None
                try:
                    lnk = HidLink.open(cfg)
                    polls_ok = 0
                    for _ in range(2):
                        if lnk.get_feature(rsize):
                            polls_ok += 1
                    lnk.drain()
                    cpuid = njoy32_read_block(lnk, cfg, 0x0B, 0, 0x78)
                    key15 = derive_njoy32_rc4_key(cpuid.data)
                    lnk.drain()
                    prof = njoy32_read_block(lnk, cfg, 0x02, 0x0000, 0x0C00)
                    plain = rc4_crypt(prof.data, key15)
                    insp = inspect_nvram(prof.data, ng=True, rc4_key=key15)
                    ver_u16 = int.from_bytes(plain[8:10], "little") if len(plain) >= 10 and plain[0:2] == b"\xff\xff" else 0
                    led_evts = insp.get("led_events") or []
                    led_sum = ", ".join(
                        f"LED {e['led_id']} ({e['r1']},{e['g1']},{e['b1']}) {e['event_name']}"
                        for e in led_evts[:4]
                    )
                    matched = match_firmware_for_device(pid, name, win_bundles)
                    fw_cmp = compare_controller_firmware(ver_u16, matched)
                    controllers.append({
                        "product": name,
                        "pid_hex": f"0x{pid:04x}",
                        "path": path.decode("utf-8", errors="replace") if isinstance(path, bytes) else str(path),
                        "report_id": rid,
                        "report_size": rsize,
                        "polls_ok": polls_ok,
                        "crc_ok": bool(prof.crc_ok),
                        "fw_version": insp.get("fw_version") or fw_cmp.get("live_version_str") or "",
                        "fw_version_u16": ver_u16,
                        "active_buttons": len(insp.get("buttons_ng") or []),
                        "active_booleans": len(insp.get("booleans_ng") or []),
                        "active_encoders_pov": len(insp.get("encoders_pov_ng") or []),
                        "hw_axes_count": int((insp.get("profile_stats") or {}).get("active_hw_axes", 0)),
                        "hw_buttons_count": int((insp.get("profile_stats") or {}).get("active_hw_buttons", 0)),
                        "hw_curves_linear": bool((insp.get("hw_curves") or {}).get("is_linear_default", True)),
                        "led_events_count": len(led_evts),
                        "led_summary": led_sum,
                        "firmware_comparison": fw_cmp,
                    })
                except Exception as exc:
                    controllers.append({
                        "product": name,
                        "pid_hex": f"0x{pid:04x}",
                        "path": path.decode("utf-8", errors="replace") if isinstance(path, bytes) else str(path),
                        "error": str(exc),
                    })
                finally:
                    if lnk is not None:
                        try:
                            lnk.close()
                        except Exception:
                            pass
        return {
            "ok": True,
            "read_only": True,
            "dry_run": False,
            "controllers": controllers,
            "windows_bundles_count": len(win_bundles),
        }

    def backup_all_controllers_zip(self, *, dry_run: bool = False) -> tuple[str, bytes]:
        """Strictly read-only 4096 B NVRAM backup ZIP of all connected VKB controllers (zero writes)."""
        import io
        import os
        import re
        import zipfile

        ts = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
        fname = f"vkb-controllers-nvram-backup-{ts}.zip"
        effective_dry = bool(dry_run) or (os.environ.get("VKB_FLIGHTDECK_NO_LIVE_HID") == "1")
        manifest: dict = {
            "format": "vkb-flightdeck-nvram-backup",
            "schema_version": 1,
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "read_only": True,
            "dry_run": effective_dry,
            "controllers": [],
        }
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            if not effective_dry:
                try:
                    import hid  # type: ignore
                except Exception:
                    hid = None  # type: ignore
                if hid is not None:
                    raw_devs = hid.enumerate() or []
                    seen_paths: set = set()
                    with self._lock:
                        for idx, d in enumerate(raw_devs):
                            if int(d.get("vendor_id") or 0) != 0x231D:
                                continue
                            path = d.get("path")
                            if path in seen_paths:
                                continue
                            seen_paths.add(path)
                            pid = int(d.get("product_id") or 0)
                            name = str(d.get("product_string") or f"vkb_0x{pid:04x}").strip()
                            slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or f"vkb_{idx}"
                            geom = probe_hidraw_feature_geometry(path)
                            rid, rsize = geom if geom else (0x59, 129)
                            cfg = Config(vid=0x231D, pid=pid, path=path, report_id=rid, report_size=rsize)
                            lnk = None
                            try:
                                lnk = HidLink.open(cfg)
                                lnk.drain()
                                cpuid = njoy32_read_block(lnk, cfg, 0x0B, 0, 0x78)
                                key15 = derive_njoy32_rc4_key(cpuid.data)
                                lnk.drain()
                                prof = njoy32_read_block(lnk, cfg, 0x02, 0x0000, 0x1000)
                                plain = rc4_crypt(prof.data, key15)
                                insp = inspect_nvram(prof.data, ng=True, rc4_key=key15)
                                raw_sha, _raw_crc = _digests(prof.data)
                                dec_sha, _dec_crc = _digests(plain)
                                zf.writestr(f"{slug}_raw_4096.bin", prof.data)
                                zf.writestr(f"{slug}_decrypted_4096.bin", plain)
                                zf.writestr(f"{slug}_inspection.json", json.dumps(insp, indent=2))
                                pstats = insp.get("profile_stats") or {}
                                manifest["controllers"].append({
                                    "slug": slug,
                                    "product": name,
                                    "pid_hex": f"0x{pid:04x}",
                                    "fw_version": insp.get("fw_version") or "",
                                    "size": len(prof.data),
                                    "crc_ok": bool(prof.crc_ok),
                                    "raw_sha256": raw_sha,
                                    "decrypted_sha256": dec_sha,
                                    "led_events_count": int(pstats.get("active_led_events", 0)),
                                    "hw_axes_count": int(pstats.get("active_hw_axes", 0)),
                                    "hw_buttons_count": int(pstats.get("active_hw_buttons", 0)),
                                })
                            except Exception as exc:
                                manifest["controllers"].append({
                                    "slug": slug,
                                    "product": name,
                                    "pid_hex": f"0x{pid:04x}",
                                    "error": str(exc),
                                })
                            finally:
                                if lnk is not None:
                                    try:
                                        lnk.close()
                                    except Exception:
                                        pass
            zf.writestr("manifest.json", json.dumps(manifest, indent=2))
        return fname, buf.getvalue()

    def read_njoy32_profile(self, body: dict) -> dict:
        """Strictly read-only NJoy32 Type=6 live profile backup (cmd=0x02, size=0x0C00).

        In hardware mode on RID=0x59, also reads cmd_READ_CPUID (0x0B, 120 B) in memory
        to derive the per-device SYS_Encode RC4 key, saves both raw and *_decrypted.bin
        snapshots, and returns the decoded plaintext NVRAM inspection (never persisting
        the CPUID or RC4 key to disk).
        """
        raw_name = (body.get("name") or "vkb_live_profile.bin").strip()
        if not raw_name.endswith(".bin"):
            raw_name += ".bin"
        out_path = _safe_child(self.backups_dir, raw_name)
        size = _parse_int(body.get("size", 0x0C00), name="size")
        cmd = 0x02
        addr = 0
        tap = body.get("tap")
        if size is None or size <= 0 or size > 0x4000:
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_size",
                           "size must be between 1 and 16384")
        with self._lock:
            is_live_njoy = (self.mode == "hardware" and self.cfg.report_id == 0x59)

            def run(link):
                if is_live_njoy:
                    link.drain()
                    cpuid_res = njoy32_read_block(link, self.cfg, 0x0B, 0, 0x78)
                    key15 = derive_njoy32_rc4_key(cpuid_res.data)
                    link.drain()
                    prof_res = njoy32_read_block(link, self.cfg, cmd, addr, size)
                    return prof_res, key15
                link.drain()
                chunk_max = max(1, self.cfg.max_call_bytes)
                got = bytearray()
                last_res = None
                cur = addr
                while len(got) < size:
                    take = min(size - len(got), chunk_max)
                    last_res = block_read(link, self.cfg, cmd, cur, take)
                    got += last_res.data
                    cur += len(last_res.data)
                    if not last_res.data:
                        break
                last_res.data = bytes(got[:size])
                return last_res, None

            (res, key15), tap_name = self._with_link(tap, run)
            data = res.data
            sha, crc32 = _digests(data)
            self.backups_dir.mkdir(parents=True, exist_ok=True)
            out_path.write_bytes(data)

            plain_name = None
            plain_hexdump = None
            rc4_decrypted = False
            if key15 is not None:
                plain_data = rc4_crypt(data, key15)
                nvram_info = inspect_nvram(data, ng=True, rc4_key=key15)
                fw_version = nvram_info.get("fw_version")
                plain_file = out_path.with_name(f"{out_path.stem}_decrypted.bin")
                plain_file.write_bytes(plain_data)
                p_sha, p_crc32 = _digests(plain_data)
                plain_manifest = {
                    "file": plain_file.name,
                    "cmd": cmd,
                    "addr": addr,
                    "size": len(plain_data),
                    "requested": size,
                    "fw": False,
                    "encrypted": False,
                    "fw_version": fw_version,
                    "source_raw": out_path.name,
                    "sha256": p_sha,
                    "crc32": p_crc32,
                }
                pathlib.Path(str(plain_file) + ".json").write_text(
                    json.dumps(plain_manifest, indent=2, sort_keys=True),
                    encoding="utf-8",
                )
                plain_name = plain_file.name
                plain_hexdump, _ = _hexdump_preview(plain_data)
                rc4_decrypted = True
            else:
                nvram_info = inspect_nvram(data, ng=True)
                fw_version = nvram_info.get("fw_version")

            manifest = {
                "file": out_path.name,
                "cmd": cmd,
                "addr": addr,
                "size": len(data),
                "requested": size,
                "fw": False,
                "encrypted": bool(rc4_decrypted),
                "fw_version": fw_version,
                "sha256": sha,
                "crc32": crc32,
                "last_reply_header": {
                    "cmd_raw": res.header.cmd_raw,
                    "size": res.header.size,
                    "addr": res.header.addr,
                },
            }
            pathlib.Path(str(out_path) + ".json").write_text(
                json.dumps(manifest, indent=2, sort_keys=True),
                encoding="utf-8",
            )
            preview, truncated = _hexdump_preview(data)
            return {
                "name": out_path.name,
                "plain_name": plain_name,
                "fw_version": fw_version,
                "rc4_decrypted": rc4_decrypted,
                "plain_hexdump": plain_hexdump,
                "manifest": manifest,
                "crc_ok": res.crc_ok,
                "hexdump": preview,
                "hexdump_truncated": truncated,
                "nvram": nvram_info,
                "tap_file": tap_name,
            }

    def inspect_nvram_req(self, body: dict) -> dict:
        if body.get("data_b64"):
            try:
                blob = base64.b64decode(body["data_b64"], validate=True)
            except Exception as exc:
                raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_b64", str(exc)) from exc
        elif body.get("backup"):
            p = _safe_child(self.backups_dir, body["backup"])
            if not p.is_file():
                raise ApiError(HTTPStatus.NOT_FOUND, "missing_backup",
                               f"no such backup {body['backup']!r}")
            blob = p.read_bytes()
        else:
            raise ApiError(HTTPStatus.BAD_REQUEST, "missing_payload",
                           "provide backup filename or data_b64")
        ng = _parse_bool(body.get("ng", self.ng), name="ng")
        key_hex = (body.get("rc4_key") or "").strip().replace(" ", "")
        rc4_key: bytes | None = None
        if key_hex:
            try:
                rc4_key = bytes.fromhex(key_hex)
            except ValueError as exc:
                raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_key",
                               f"invalid RC4 hex key: {exc}") from exc
        try:
            return inspect_nvram(blob, ng=ng, rc4_key=rc4_key)
        except Exception as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "inspect_error", str(exc)) from exc

    def _load_blob(self, b64_val, backup_name, label: str) -> bytes:
        if b64_val:
            try:
                return base64.b64decode(b64_val, validate=True)
            except Exception as exc:
                raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_b64", str(exc)) from exc
        if backup_name:
            p = _safe_child(self.backups_dir, backup_name)
            if not p.is_file():
                raise ApiError(HTTPStatus.NOT_FOUND, "missing_backup",
                               f"no such backup {backup_name!r} for {label}")
            return p.read_bytes()
        raise ApiError(HTTPStatus.BAD_REQUEST, "missing_payload",
                       f"provide backup or base64 payload for {label}")

    def diff_nvram_req(self, body: dict) -> dict:
        blob_a = self._load_blob(body.get("data_a_b64"), body.get("backup_a"), "A")
        blob_b = self._load_blob(body.get("data_b_b64"), body.get("backup_b"), "B")
        ng = _parse_bool(body.get("ng", self.ng), name="ng")
        key_hex = (body.get("rc4_key") or "").strip().replace(" ", "")
        rc4_key: bytes | None = None
        if key_hex:
            try:
                rc4_key = bytes.fromhex(key_hex)
            except ValueError as exc:
                raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_key",
                               f"invalid RC4 hex key: {exc}") from exc
        try:
            return diff_nvram(blob_a, blob_b, ng=ng, rc4_key=rc4_key)
        except Exception as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "diff_error", str(exc)) from exc

    def njoy32_diff_live(self, body: dict) -> dict:
        """Read-only comparison of a live connected VKB controller's 4096 B NVRAM against a saved .bin or .zip backup."""
        import io
        import os
        import zipfile

        dry_run = _parse_bool(body.get("dry_run", False), name="dry_run") if isinstance(body, dict) else False
        raw_backup = self._load_blob(body.get("data_b64"), body.get("backup"), "backup")
        target_path = (body.get("path") or "").strip() if isinstance(body, dict) else ""

        def _extract_from_zip(zdata: bytes, slug_hint: str = "") -> tuple[bytes, str]:
            with zipfile.ZipFile(io.BytesIO(zdata), "r") as zf:
                names = zf.namelist()
                dec = [n for n in names if n.endswith("_decrypted.bin")]
                bins = dec or [n for n in names if n.endswith(".bin")]
                if not bins:
                    raise ApiError(HTTPStatus.BAD_REQUEST, "empty_zip", "backup ZIP contains no .bin files")
                pick = bins[0]
                if slug_hint:
                    for n in bins:
                        if slug_hint in n.lower():
                            pick = n
                            break
                return zf.read(pick), pick

        is_zip = raw_backup[:2] == b"PK"
        if dry_run or os.environ.get("VKB_FLIGHTDECK_NO_LIVE_HID") == "1":
            backup_blob, picked_name = _extract_from_zip(raw_backup) if is_zip else (raw_backup, str(body.get("backup") or "uploaded.bin"))
            live_blob = bytes(backup_blob)
            rep = diff_nvram(live_blob, backup_blob, ng=True, rc4_key=None)
            return {
                "ok": True,
                "read_only": True,
                "dry_run": True,
                "product": "Offline Mock Controller",
                "backup_member": picked_name,
                **rep,
            }

        try:
            import hid  # type: ignore
        except Exception as exc:
            raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "hid_unavailable", str(exc)) from exc

        chosen = None
        for d in (hid.enumerate() or []):
            if int(d.get("vendor_id") or 0) != 0x231D:
                continue
            p = d.get("path")
            p_str = p.decode("utf-8", errors="ignore") if isinstance(p, (bytes, bytearray)) else str(p or "")
            if not target_path or p_str == target_path:
                chosen = (d, p, p_str)
                break
        if chosen is None:
            raise ApiError(HTTPStatus.NOT_FOUND, "no_vkb_device", "No connected VKB controller found")

        d, raw_path, p_str = chosen
        pid = int(d.get("product_id") or 0)
        name = str(d.get("product_string") or f"0x231d:0x{pid:04x}").strip()
        slug = "".join(ch if ch.isalnum() else "_" for ch in name.lower()).strip("_")
        backup_blob, picked_name = _extract_from_zip(raw_backup, slug_hint=slug) if is_zip else (raw_backup, str(body.get("backup") or "uploaded.bin"))

        geom = probe_hidraw_feature_geometry(raw_path)
        rid, rsize = geom if geom else (0x59, 129)
        cfg = Config(vid=0x231D, pid=pid, path=raw_path, report_id=rid, report_size=rsize)
        with self._lock:
            lnk = HidLink.open(cfg)
            try:
                lnk.drain()
                cpuid = njoy32_read_block(lnk, cfg, 0x0B, 0, 0x78)
                key15 = derive_njoy32_rc4_key(cpuid.data)
                lnk.drain()
                prof = njoy32_read_block(lnk, cfg, 0x02, 0x0000, 0x1000)
                live_plain = rc4_crypt(prof.data, key15)
            finally:
                lnk.close()

        # If backup was a raw encrypted .bin from the same controller, decrypt it with key15 if header != 0xFFFF
        cmp_backup = backup_blob
        if len(cmp_backup) >= 10 and cmp_backup[0:2] != b"\xff\xff":
            cand = rc4_crypt(cmp_backup, key15)
            if cand[0:2] == b"\xff\xff":
                cmp_backup = cand

        rep = diff_nvram(live_plain, cmp_backup, ng=True, rc4_key=None)
        return {
            "ok": True,
            "read_only": True,
            "dry_run": False,
            "product": name,
            "path": p_str,
            "pid_hex": f"0x{pid:04x}",
            "backup_member": picked_name,
            **rep,
        }

    def njoy32_save_snapshot(self, body: dict) -> dict:
        """Strictly read-only timestamped 4096 B NVRAM snapshot(s) saved into backups_dir."""
        import os
        import re

        dry_run = _parse_bool(body.get("dry_run", False), name="dry_run") if isinstance(body, dict) else False
        effective_dry = dry_run or (os.environ.get("VKB_FLIGHTDECK_NO_LIVE_HID") == "1")
        self.backups_dir.mkdir(parents=True, exist_ok=True)
        ts = time.strftime("%Y%m%d-%H%M%S", time.gmtime())
        saved: list[dict] = []

        if effective_dry:
            buf = bytearray(4096)
            buf[0:2] = b"\xff\xff"
            buf[8:10] = (0x220C).to_bytes(2, "little")
            blob = bytes(buf)
            sha, crc = _digests(blob)
            fname = f"snap_{ts}_offline_mock.bin"
            out_path = self.backups_dir / fname
            out_path.write_bytes(blob)
            man = {
                "format": "vkb-flightdeck-nvram-snapshot",
                "read_only": True,
                "dry_run": True,
                "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "cmd": 0x02,
                "addr": 0x0000,
                "size": len(blob),
                "sha256": sha,
                "crc32": crc,
                "product": "Offline Mock Controller",
                "pid_hex": "0x0000",
                "fw_version": "v2.20.C (0x220c)",
            }
            (self.backups_dir / f"{fname}.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
            saved.append({"name": fname, "size": len(blob), **man})
            return {"ok": True, "read_only": True, "dry_run": True, "snapshots": saved}

        try:
            import hid  # type: ignore
        except Exception as exc:
            raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "hid_unavailable", str(exc)) from exc

        raw_devs = hid.enumerate() or []
        seen_paths: set = set()
        with self._lock:
            for idx, d in enumerate(raw_devs):
                if int(d.get("vendor_id") or 0) != 0x231D:
                    continue
                path = d.get("path")
                if path in seen_paths:
                    continue
                seen_paths.add(path)
                pid = int(d.get("product_id") or 0)
                name = str(d.get("product_string") or f"vkb_0x{pid:04x}").strip()
                slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or f"vkb_{idx}"
                geom = probe_hidraw_feature_geometry(path)
                rid, rsize = geom if geom else (0x59, 129)
                cfg = Config(vid=0x231D, pid=pid, path=path, report_id=rid, report_size=rsize)
                lnk = None
                try:
                    lnk = HidLink.open(cfg)
                    lnk.drain()
                    cpuid = njoy32_read_block(lnk, cfg, 0x0B, 0, 0x78)
                    key15 = derive_njoy32_rc4_key(cpuid.data)
                    lnk.drain()
                    prof = njoy32_read_block(lnk, cfg, 0x02, 0x0000, 0x1000)
                    plain = rc4_crypt(prof.data, key15)
                    insp = inspect_nvram(prof.data, ng=True, rc4_key=key15)
                    sha, crc = _digests(plain)
                    fname = f"snap_{ts}_{slug}.bin"
                    out_path = self.backups_dir / fname
                    out_path.write_bytes(plain)
                    man = {
                        "format": "vkb-flightdeck-nvram-snapshot",
                        "read_only": True,
                        "dry_run": False,
                        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                        "cmd": 0x02,
                        "addr": 0x0000,
                        "size": len(plain),
                        "crc_ok": bool(prof.crc_ok),
                        "sha256": sha,
                        "crc32": crc,
                        "product": name,
                        "pid_hex": f"0x{pid:04x}",
                        "fw_version": insp.get("fw_version") or "",
                    }
                    (self.backups_dir / f"{fname}.json").write_text(json.dumps(man, indent=2), encoding="utf-8")
                    saved.append({"name": fname, "size": len(plain), **man})
                finally:
                    if lnk is not None:
                        try:
                            lnk.close()
                        except Exception:
                            pass
        return {"ok": True, "read_only": True, "dry_run": False, "snapshots": saved}

    def _parse_led_entries(self, body: dict) -> list[bytes]:
        raw_list = body.get("entries")
        if raw_list is None:
            raw_list = [{
                "led_id": body.get("led_id", 0),
                "r1": body.get("r1", 7),
                "g1": body.get("g1", 0),
                "b1": body.get("b1", 0),
                "r2": body.get("r2", 0),
                "g2": body.get("g2", 0),
                "b2": body.get("b2", 0),
                "color_mode": body.get("color_mode", 0),
                "led_mode": body.get("led_mode", 1),
            }]
        if not isinstance(raw_list, list) or not (0 <= len(raw_list) <= 12):
            raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_led_entries", "provide 0..12 LED entries")
        out: list[bytes] = []
        for idx, item in enumerate(raw_list):
            if not isinstance(item, dict):
                raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_led_entry", f"entry {idx} must be an object")
            lm_raw = item.get("led_mode", 1)
            if isinstance(lm_raw, str):
                lm = LED_MODES.get(lm_raw.strip().lower(), 1)
            else:
                lm = _parse_int(lm_raw, name="led_mode")
            out.append(pack_led_entry(
                _parse_int(item.get("led_id", 0), name="led_id"),
                _parse_int(item.get("r1", 7), name="r1"),
                _parse_int(item.get("g1", 0), name="g1"),
                _parse_int(item.get("b1", 0), name="b1"),
                _parse_int(item.get("r2", 0), name="r2"),
                _parse_int(item.get("g2", 0), name="g2"),
                _parse_int(item.get("b2", 0), name="b2"),
                color_mode=_parse_int(item.get("color_mode", 0), name="color_mode"),
                led_mode=lm,
            ))
        return out

    def led_preview(self, body: dict) -> dict:
        entries = self._parse_led_entries(body)
        rid = int(getattr(self.cfg, "report_id", 0x59))
        rsize = int(getattr(self.cfg, "report_size", 129))
        report = build_led_test_report(entries, report_id=rid, report_size=rsize, nonce=(0x11, 0x22))
        crc = report[3] | (report[4] << 8)
        return {
            "experimental": True,
            "ram_only": True,
            "report_id": f"0x{rid:02x}",
            "report_size": len(report),
            "count": len(entries),
            "crc_hex": f"0x{crc:04x}",
            "frame_hex": report[:max(16, 8 + len(entries) * 4)].hex(" "),
            "entries_hex": [e.hex(" ") for e in entries],
        }

    def led_send(self, body: dict) -> dict:
        with self._lock:
            self._require_write_confirm(body, "sending a RAM-only RGB LED test packet")
            entries = self._parse_led_entries(body)
            tap = body.get("tap")
            res, tap_name = self._with_link(tap, lambda link: send_led_test(link, self.cfg, entries))
            res["tap_file"] = tap_name
            return res


def send_bytes(handler: BaseHTTPRequestHandler, status: int, content_type: str,
               data: bytes, extra_headers: dict[str, str] | None = None) -> None:
    handler.send_response(status)
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(data)))
    handler.send_header("Cache-Control", "no-store")
    if extra_headers:
        for k, v in extra_headers.items():
            handler.send_header(k, v)
    handler.end_headers()
    handler.wfile.write(data)


def send_json(handler: BaseHTTPRequestHandler, status: int, payload: dict) -> None:
    blob = json.dumps(payload, default=str).encode("utf-8")
    send_bytes(handler, status, "application/json; charset=utf-8", blob)


def read_json(handler: BaseHTTPRequestHandler) -> dict:
    raw_len = handler.headers.get("Content-Length", "0")
    try:
        length = int(raw_len)
    except ValueError as exc:
        raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_length",
                       "bad Content-Length") from exc
    if length > 8 * 1024 * 1024:
        raise ApiError(HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                       "payload_too_large",
                       "request body exceeds 8 MiB limit")
    if length <= 0:
        return {}
    raw = handler.rfile.read(length)
    try:
        obj = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_json",
                       f"malformed JSON body: {exc}") from exc
    if not isinstance(obj, dict):
        raise ApiError(HTTPStatus.BAD_REQUEST, "invalid_json",
                       "JSON body must be an object")
    return obj


def _dispatch(handler: BaseHTTPRequestHandler, fn) -> None:
    try:
        result = fn()
        if isinstance(result, bytes):
            return
        send_json(handler, HTTPStatus.OK, result)
    except ApiError as exc:
        send_json(handler, exc.status, {
            "error": exc.code,
            "message": exc.message,
        })
    except Exception as exc:
        send_json(handler, HTTPStatus.INTERNAL_SERVER_ERROR, {
            "error": "internal_error",
            "message": str(exc),
        })


def serve_ui_html(handler: BaseHTTPRequestHandler) -> None:
    try:
        html = UI_HTML_PATH.read_bytes()
    except OSError as exc:
        send_json(handler, HTTPStatus.INTERNAL_SERVER_ERROR, {
            "error": "missing_ui", "message": str(exc)})
        return
    send_bytes(handler, HTTPStatus.OK, "text/html; charset=utf-8", html)


def handle_api_get(handler: BaseHTTPRequestHandler, state: WebState, *,
                   prefix: str = "/api") -> bool:
    parsed = urllib.parse.urlparse(handler.path)
    path = parsed.path
    base = prefix.rstrip("/")
    if not (path == base or path.startswith(base + "/")):
        return False
    sub = path[len(base):]
    qs = urllib.parse.parse_qs(parsed.query)

    if sub == "/state":
        _dispatch(handler, state.get_state)
    elif sub == "/scan":
        _dispatch(handler, state.scan)
    elif sub == "/backups":
        _dispatch(handler, state.list_backups)
    elif sub.startswith("/backups/"):
        raw_name = urllib.parse.unquote(sub[len("/backups/"):])
        hex_view = qs.get("format", [""])[0] == "hex"

        def run():
            res = state.get_backup(raw_name, hex_view=hex_view)
            if isinstance(res, bytes):
                safe_name = pathlib.Path(raw_name).name
                send_bytes(
                    handler,
                    HTTPStatus.OK,
                    "application/octet-stream",
                    res,
                    {"Content-Disposition":
                     f'attachment; filename="{safe_name}"'},
                )
            return res

        _dispatch(handler, run)
    elif sub == "/captures":
        _dispatch(handler, state.list_captures)
    elif sub == "/udev-rules":
        _dispatch(handler, lambda: {"rules": udev_rules_text(), "filename": "70-vkb-flightdeck.rules"})
    elif sub == "/njoy32/backup-all.zip":
        dry_q = (qs.get("dry_run") or ["0"])[0].lower() in ("1", "true", "yes")

        def run_zip():
            fname, zbytes = state.backup_all_controllers_zip(dry_run=dry_q)
            send_bytes(
                handler,
                HTTPStatus.OK,
                "application/zip",
                zbytes,
                {"Content-Disposition": f'attachment; filename="{fname}"'},
            )
            return zbytes

        _dispatch(handler, run_zip)
    else:
        send_json(handler, HTTPStatus.NOT_FOUND, {
            "error": "not_found", "message": f"unknown route {path}"})
    return True


def handle_api_post(handler: BaseHTTPRequestHandler, state: WebState, *,
                    prefix: str = "/api") -> bool:
    path = urllib.parse.urlparse(handler.path).path
    base = prefix.rstrip("/")
    if not (path == base or path.startswith(base + "/")):
        return False
    sub = path[len(base):]
    routes = {
        "/config": state.update_config,
        "/mock/reset": lambda _b: state.reset_mock(),
        "/backup": state.backup,
        "/diff": state.diff,
        "/restore": state.restore,
        "/read": state.read_block,
        "/write": state.write_block,
        "/short": state.send_short,
        "/mask/preview": state.mask_preview,
        "/partial/send": state.partial_send,
        "/captures/import": state.import_capture,
        "/captures/import-pcap": state.import_pcap,
        "/captures/analyse": state.analyse_capture_req,
        "/monitor": state.monitor,
        "/zconfig/parse": state.parse_zconfig,
        "/zconfig/scan-windows": state.scan_windows_drive,
        "/firmware/inspect": state.inspect_firmware_req,
        "/njoy32/health-check": state.njoy32_health_check,
        "/njoy32/diff-live": state.njoy32_diff_live,
        "/njoy32/save-snapshot": state.njoy32_save_snapshot,
        "/nvram/inspect": state.inspect_nvram_req,
        "/nvram/diff": state.diff_nvram_req,
        "/njoy32/read-profile": state.read_njoy32_profile,
        "/led/preview": state.led_preview,
        "/led/send": state.led_send,
    }
    fn = routes.get(sub)
    if fn is None:
        send_json(handler, HTTPStatus.NOT_FOUND, {
            "error": "not_found", "message": f"unknown route {path}"})
        return True
    _dispatch(handler, lambda: fn(read_json(handler)))
    return True


def _make_handler(state: WebState):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args) -> None:
            return

        def do_GET(self) -> None:
            path = urllib.parse.urlparse(self.path).path
            if path in ("/", "/index.html"):
                serve_ui_html(self)
                return
            if not handle_api_get(self, state, prefix="/api"):
                send_json(self, HTTPStatus.NOT_FOUND, {
                    "error": "not_found", "message": f"unknown route {path}"})

        def do_POST(self) -> None:
            path = urllib.parse.urlparse(self.path).path
            if not handle_api_post(self, state, prefix="/api"):
                send_json(self, HTTPStatus.NOT_FOUND, {
                    "error": "not_found", "message": f"unknown route {path}"})

    return Handler


class VkbHttpServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, server_address: tuple[str, int], state: WebState) -> None:
        self.state = state
        super().__init__(server_address, _make_handler(state))


def serve(cfg: Config | None = None, *, host: str = "127.0.0.1",
          port: int = 8765, mode: str = "mock", ng: bool = False,
          replay_file: str | None = None,
          captures_dir: str | pathlib.Path = "captures",
          backups_dir: str | pathlib.Path = "backups",
          open_browser: bool = True) -> int:
    state = WebState(cfg, mode=mode, ng=ng, replay_file=replay_file,
                     captures_dir=captures_dir, backups_dir=backups_dir)
    srv = VkbHttpServer((host, port), state)
    actual_host, actual_port = srv.server_address[:2]
    url = f"http://{actual_host}:{actual_port}"
    print(f"vkb-linux bench UI listening at {url} (mode={state.mode}, ng={state.ng})")
    print("Press Ctrl+C to stop.")
    if open_browser:
        threading.Timer(0.15, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nshutting down.")
    finally:
        srv.server_close()
    return 0
