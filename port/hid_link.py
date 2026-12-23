"""hidapi transport (spec §9: HidD_SetFeature -> hid_send_feature_report,
HidD_GetFeature -> hid_get_feature_report; the app never calls
SetOutputReport/GetInputReport — those wrappers exist but have zero call sites).

Supports both Python HID bindings commonly found on Linux:
  - `hid` (ctypes wrapper, e.g. Fedora/Bazzite `python3-hid`): `hid.Device`
  - `hidapi` (Cython wrapper, `pip install hidapi`): `hid.device`

All buffers here are *app-shaped*: byte 0 is `0xfbaa80[0]`, i.e. the byte the
application hands to HidD_SetFeature/HidD_GetFeature as its first payload byte.
`Config.report_id_mode` decides how that maps onto hidapi's report-ID argument:

  "prepend" — buffer[0] is a separate HID report ID; payload follows
  "inline"  — buffer[0] itself is the 0xA5/0x5A marker (verified on EVO R &
              STECS Mini: Feature Report ID is 0x59 (89), 129 B incl. RID)
"""
from __future__ import annotations

import re
import time
from .config import Config


_HIDRAW_DEV_RE = re.compile(r"^/dev/(hidraw\d+)$")


def parse_hid_feature_reports(desc: bytes) -> list[tuple[int, int]]:
    """Return [(report_id, total_bytes_incl_id), ...] for Feature items in a HID descriptor."""
    i = 0
    n = len(desc)
    report_size_bits = 0
    report_count = 0
    report_id = 0
    stack: list[tuple[int, int, int]] = []
    feature_bits: dict[int, int] = {}

    while i < n:
        b = desc[i]
        if b == 0xFE:  # long item
            if i + 1 >= n:
                break
            data_len = desc[i + 1]
            i += 3 + data_len
            continue
        size_code = b & 0x03
        data_len = 4 if size_code == 3 else size_code
        item_type = (b >> 2) & 0x03  # 0=Main, 1=Global, 2=Local
        tag = (b >> 4) & 0x0F
        if i + 1 + data_len > n:
            break
        val = int.from_bytes(desc[i + 1:i + 1 + data_len], "little") if data_len else 0
        if item_type == 1:  # Global
            if tag == 7:    # Report Size
                report_size_bits = val
            elif tag == 8:  # Report ID
                report_id = val
            elif tag == 9:  # Report Count
                report_count = val
            elif tag == 10:  # Push
                stack.append((report_size_bits, report_id, report_count))
            elif tag == 11 and stack:  # Pop
                report_size_bits, report_id, report_count = stack.pop()
        elif item_type == 0:  # Main
            if tag == 11:   # Feature (0xB0)
                feature_bits[report_id] = (
                    feature_bits.get(report_id, 0) + report_size_bits * report_count
                )
        i += 1 + data_len

    out: list[tuple[int, int]] = []
    for rid, bits in feature_bits.items():
        if bits <= 0:
            continue
        payload_bytes = (bits + 7) // 8
        total_bytes = payload_bytes + (1 if rid != 0 else 0)
        out.append((rid, total_bytes))
    return out


def probe_hidraw_feature_geometry(path: str | bytes | None) -> tuple[int, int] | None:
    """Inspect a Linux /dev/hidraw<N> report descriptor for its Feature (RID, total_bytes)."""
    if not path:
        return None
    p = path.decode("utf-8", "replace") if isinstance(path, bytes) else str(path)
    m = _HIDRAW_DEV_RE.match(p.strip())
    if not m:
        return None
    sysfs_path = f"/sys/class/hidraw/{m.group(1)}/device/report_descriptor"
    try:
        with open(sysfs_path, "rb") as fh:
            raw = fh.read()
    except OSError:
        return None
    reports = parse_hid_feature_reports(raw)
    if not reports:
        return None
    nonzero = [r for r in reports if r[0] != 0]
    candidates = nonzero if nonzero else reports
    return max(candidates, key=lambda item: (item[1], item[0]))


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
        import hid  # `hid` (python3-hid) or `hidapi` (`pip install hidapi`)

        if hasattr(hid, "device"):
            dev = hid.device()
            if cfg.path:
                p = cfg.path.encode("utf-8") if isinstance(cfg.path, str) else cfg.path
                dev.open_path(p)
            else:
                if cfg.vid is None or cfg.pid is None:
                    raise DeviceNotFound("set vid+pid or path on Config")
                dev.open(cfg.vid, cfg.pid)
        elif hasattr(hid, "Device"):
            if cfg.path:
                p = cfg.path.encode("utf-8") if isinstance(cfg.path, str) else cfg.path
                dev = hid.Device(path=p)
            else:
                if cfg.vid is None or cfg.pid is None:
                    raise DeviceNotFound("set vid+pid or path on Config")
                dev = hid.Device(vid=cfg.vid, pid=cfg.pid)
        else:
            raise DeviceNotFound("unsupported `hid` module: missing Device/device")

        link = cls(cfg, dev)
        link.refresh_report_size()
        return link

    def _set_nonblocking(self, flag: bool) -> None:
        if self.dev is None:
            return
        if hasattr(self.dev, "set_nonblocking"):
            self.dev.set_nonblocking(1 if flag else 0)
        elif hasattr(self.dev, "nonblocking"):
            self.dev.nonblocking = bool(flag)

    def refresh_report_size(self) -> None:
        """ReportSize comes from the report descriptor, never hardcoded (§8)."""
        geom = probe_hidraw_feature_geometry(self.cfg.path)
        if geom is not None and self.cfg.report_id == 0 and self.cfg.report_size == 64:
            rid, total_bytes = geom
            self.cfg.report_id = rid
            self.cfg.report_size = total_bytes
            self.report_size = total_bytes
        if self.dev is None:
            return
        try:
            for _ in self.dev.get_report_ids():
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
        raw = bytes(buffer)
        if self.cfg.report_id_mode == "prepend":
            pkt = bytes([self.cfg.report_id & 0xFF]) + raw[1:]
        else:
            pkt = raw
        try:
            n = self.dev.send_feature_report(pkt)
        except Exception:
            return 0
        return 1 if n not in (None, -1) else 0

    def get_feature(self, length: int | None = None, timeout_ms: int | None = None):
        """HidD_GetFeature equivalent. Returns the app-shaped buffer, or None."""
        if self.dev is None:
            return None
        length = length or self.report_size
        self._set_nonblocking(timeout_ms is not None)
        rid = (self.cfg.report_id & 0xFF) if self.cfg.report_id_mode == "prepend" else 0
        try:
            data = self.dev.get_feature_report(rid, length)
        except Exception:
            return None
        if not data:
            return None
        out = bytes(data)
        if self.cfg.report_id_mode == "prepend":
            return bytes([rid]) + out[1:]
        return out

    # -- polling helpers mirroring the app's retry loops (§3) --------------
    def poll_feature(self, length: int, polls: int, poll_ms: int):
        """10 x 10 ms first-reply poll (§3 step 3)."""
        for _ in range(polls):
            buf = self.get_feature(length)
            if buf and any(buf[1:]):
                return buf
            time.sleep(poll_ms / 1000.0)
        return None

    def wait_feature(self, length: int, timeout_ms: int, poll_ms: int):
        """Continuation poll with the app's 1000 ms budget (§3 step 5)."""
        deadline = time.monotonic() + timeout_ms / 1000.0
        while time.monotonic() < deadline:
            buf = self.get_feature(length)
            if buf and any(buf[1:]):
                return buf
            time.sleep(poll_ms / 1000.0)
        return None

    def drain(self, max_reads: int = 8) -> None:
        """Drop stale replies before issuing a new command.

        Real VKB devices answer idle GET_FEATURE(0x59) with 129 zero bytes
        (59 00 00 ...), so stop on an all-zero payload or after max_reads.
        """
        if self.dev is None:
            return
        self._set_nonblocking(True)
        for _ in range(max_reads):
            buf = self.get_feature(self.report_size, timeout_ms=0)
            if not buf or not any(buf[1:]):
                break
