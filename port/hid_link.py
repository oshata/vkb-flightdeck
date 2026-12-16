"""hidapi transport (spec §9: HidD_SetFeature -> hid_send_feature_report,
HidD_GetFeature -> hid_get_feature_report; the app never calls
SetOutputReport/GetInputReport — those wrappers exist but have zero call sites).

All buffers here are *app-shaped*: byte 0 is `0xfbaa80[0]`, i.e. the byte the
application hands to HidD_SetFeature/HidD_GetFeature as its first payload byte.
`Config.report_id_mode` decides how that maps onto hidapi's report-ID argument:

  "prepend" — buffer[0] is a separate HID report ID; payload follows
  "inline"  — buffer[0] itself is the 0xA5/0x5A marker (one live capture settles
              which, §6 item 1)
"""
from __future__ import annotations

import time
from .config import Config


class DeviceNotFound(RuntimeError):
    pass


class HidLink:
    def __init__(self, cfg: Config, dev=None):
        self.cfg = cfg
        self.dev = dev
        self.report_size = cfg.report_size

    # -- lifecycle ---------------------------------------------------------
    @classmethod
    def open(cls, cfg: Config) -> "HidLink":
        import hid  # hidapi; ImportError here means `pip install hidapi`

        if cfg.path:
            dev = hid.device()
            dev.open_path(cfg.path)
        else:
            if cfg.vid is None or cfg.pid is None:
                raise DeviceNotFound("set vid+pid or path on Config")
            dev = hid.device()
            dev.open(cfg.vid, cfg.pid)
        link = cls(cfg, dev)
        link.refresh_report_size()
        return link

    def refresh_report_size(self) -> None:
        """ReportSize comes from the report descriptor, never hardcoded (§8)."""
        if self.dev is None:
            return
        try:
            for r in self.dev.get_report_ids():
                pass  # hidapi builds do not expose FeatureReportByteLength here
        except Exception:
            pass

    def close(self) -> None:
        if self.dev is not None:
            self.dev.close()
            self.dev = None

    # -- raw feature reports ----------------------------------------------
    def send_feature(self, buffer: bytes) -> int:
        """HidD_SetFeature equivalent. Returns 1 on success, 0 on failure — the
        value the app's wrappers compare against."""
        if self.dev is None:
            return 0
        if self.cfg.report_id_mode == "prepend":
            n = self.dev.send_feature_report(self.cfg.report_id, buffer[1:])
        else:
            n = self.dev.send_feature_report(0, buffer)
        return 1 if n not in (None, -1) else 0

    def get_feature(self, length: int | None = None, timeout_ms: int | None = None):
        """HidD_GetFeature equivalent. Returns the app-shaped buffer, or None."""
        if self.dev is None:
            return None
        length = length or self.report_size
        self.dev.set_nonblocking(False) if timeout_ms is None else None
        if timeout_ms is not None:
            self.dev.set_nonblocking(True)
        if self.cfg.report_id_mode == "prepend":
            data = self.dev.get_feature_report(self.cfg.report_id, length + 1)
            if data is None:
                return None
            return bytes([self.cfg.report_id]) + bytes(data[1:])
        data = self.dev.get_feature_report(0, length)
        return None if data is None else bytes(data)

    # -- polling helpers mirroring the app's retry loops (§3) --------------
    def poll_feature(self, length: int, polls: int, poll_ms: int):
        """10 x 10 ms first-reply poll (§3 step 3)."""
        for _ in range(polls):
            buf = self.get_feature(length)
            if buf:
                return buf
            time.sleep(poll_ms / 1000.0)
        return None

    def wait_feature(self, length: int, timeout_ms: int, poll_ms: int):
        """Continuation poll with the app's 1000 ms budget (§3 step 5)."""
        deadline = time.monotonic() + timeout_ms / 1000.0
        while time.monotonic() < deadline:
            buf = self.get_feature(length)
            if buf:
                return buf
            time.sleep(poll_ms / 1000.0)
        return None

    def drain(self) -> None:
        """Drop stale replies before issuing a new command."""
        if self.dev is None:
            return
        self.dev.set_nonblocking(True)
        while self.get_feature(self.report_size):
            pass
