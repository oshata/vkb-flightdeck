"""True sim telemetry sync: Elite Dangerous Status.json & DCS World Export.lua UDP."""
from __future__ import annotations

import json
import os
import pathlib
import socket
import time

ELITE_FLAGS = {
    "docked": 1 << 0,
    "landed": 1 << 1,
    "landing_gear": 1 << 2,
    "shields_up": 1 << 3,
    "supercruise": 1 << 4,
    "flight_assist_off": 1 << 5,
    "hardpoints": 1 << 6,
    "lights_on": 1 << 8,
    "cargo_scoop": 1 << 9,
    "silent_running": 1 << 10,
    "scooping_fuel": 1 << 11,
    "overheating": 1 << 20,
    "in_danger": 1 << 22,
    "fsd_charging": 1 << 17,
}


def empty_sim_telemetry() -> dict:
    """Return a clean normalized cockpit annunciator state dictionary."""
    return {
        "sim": "",
        "connected": False,
        "aircraft": "",
        "gear": False,
        "flaps": False,
        "hardpoints": False,
        "supercruise": False,
        "cargo_scoop": False,
        "silent_running": False,
        "fa_off": False,
        "overheating": False,
        "master_caution": False,
        "lights": False,
        "docked": False,
        "landed": False,
        "afterburner": False,
        "airbrake": False,
        "pips": [],
    }


def parse_elite_status(raw: str | dict) -> dict:
    """Parse Elite Dangerous Status.json text or dict into normalized annunciators."""
    data = json.loads(raw) if isinstance(raw, (str, bytes, bytearray)) else raw
    if not isinstance(data, dict):
        return empty_sim_telemetry()
    flags = int(data.get("Flags", 0) or 0)
    overheating = bool(flags & ELITE_FLAGS["overheating"])
    in_danger = bool(flags & ELITE_FLAGS["in_danger"])
    raw_pips = data.get("Pips")
    pips = [int(x) for x in raw_pips[:3]] if isinstance(raw_pips, list) else []
    st = empty_sim_telemetry()
    st.update({
        "sim": "elite",
        "connected": True,
        "docked": bool(flags & ELITE_FLAGS["docked"]),
        "landed": bool(flags & ELITE_FLAGS["landed"]),
        "gear": bool(flags & ELITE_FLAGS["landing_gear"]),
        "supercruise": bool(flags & ELITE_FLAGS["supercruise"]),
        "fa_off": bool(flags & ELITE_FLAGS["flight_assist_off"]),
        "hardpoints": bool(flags & ELITE_FLAGS["hardpoints"]),
        "lights": bool(flags & ELITE_FLAGS["lights_on"]),
        "cargo_scoop": bool(flags & ELITE_FLAGS["cargo_scoop"]),
        "silent_running": bool(flags & ELITE_FLAGS["silent_running"]),
        "overheating": overheating,
        "master_caution": overheating or in_danger,
        "pips": pips,
    })
    return st


def parse_dcs_udp_packet(raw: bytes) -> dict | None:
    """Parse a JSON UDP annunciator packet sent by VKB FlightDeck's DCS Export.lua."""
    if not isinstance(raw, (bytes, bytearray)) or not raw:
        return None
    try:
        data = json.loads(raw.decode("utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    st = empty_sim_telemetry()
    st.update({
        "sim": str(data.get("sim") or "dcs"),
        "connected": True,
        "aircraft": str(data.get("aircraft") or ""),
        "gear": bool(data.get("gear", False)),
        "flaps": bool(data.get("flaps", False)),
        "hardpoints": bool(data.get("hardpoints", False)),
        "afterburner": bool(data.get("afterburner", False)),
        "airbrake": bool(data.get("airbrake", False)),
        "master_caution": bool(data.get("master_caution", False)),
        "overheating": bool(data.get("overheating", False)),
    })
    return st


def find_elite_status_path(extra_roots: list[str] | None = None) -> str:
    """Locate Elite Dangerous Status.json inside Linux/Proton Steam libraries."""
    home = pathlib.Path.home()
    roots = [
        home / ".local/share/Steam",
        home / ".steam/steam",
        home / ".var/app/com.valvesoftware.Steam/.local/share/Steam",
    ]
    if extra_roots:
        roots = [pathlib.Path(r) for r in extra_roots] + roots
    rel = "steamapps/compatdata/359320/pfx/drive_c/users/steamuser/Saved Games/Frontier Developments/Elite Dangerous/Status.json"
    for root in roots:
        cand = root / rel
        if cand.is_file():
            return str(cand)
    return ""


def generate_dcs_export_lua(port: int = 47895) -> str:
    """Return a minimal DCS World Export.lua snippet streaming annunciators over UDP."""
    p = max(1024, min(65535, int(port)))
    return f"""-- VKB FlightDeck DCS World Telemetry Export (UDP 127.0.0.1:{p})
-- Save/append to: Saved Games/DCS/Scripts/Export.lua
local fd_socket = require("socket")
local fd_udp = fd_socket.udp()
fd_udp:settimeout(0)
fd_udp:setpeername("127.0.0.1", {p})
local fd_last_t = 0

local _prev_after = LuaExportAfterNextFrame
function LuaExportAfterNextFrame()
    if _prev_after then _prev_after() end
    local t = LoGetModelTime() or 0
    if (t - fd_last_t) < 0.15 then return end
    fd_last_t = t
    local mech = LoGetMechInfo() or {{}}
    local gear = (mech.gear and mech.gear.value or 0) > 0.5
    local flaps = (mech.flaps and mech.flaps.value or 0) > 0.15
    local airbrake = (mech.speedbrakes and mech.speedbrakes.value or 0) > 0.15
    local eng = LoGetEngineInfo() or {{}}
    local rpm = (eng.RPM and eng.RPM.left or 0)
    local ab = rpm > 96
    local warn = (GetDevice and false) or false
    local self_data = LoGetSelfData() or {{}}
    local ac = tostring(self_data.Name or ""):gsub('"', "'")
    local pkt = string.format(
        '{{"sim":"dcs","aircraft":"%s","gear":%s,"flaps":%s,"airbrake":%s,"afterburner":%s,"master_caution":%s}}',
        ac, tostring(gear), tostring(flaps), tostring(airbrake), tostring(ab), tostring(warn)
    )
    pcall(function() fd_udp:send(pkt) end)
end
"""


class SimTelemetryReader:
    """Polls Elite Dangerous Status.json (mtime-cached) and DCS Export.lua UDP packets."""

    def __init__(self, udp_timeout_s: float = 5.0) -> None:
        self._udp_timeout_s = float(udp_timeout_s)
        self._sock: socket.socket | None = None
        self._bound_port: int | None = None
        self._elite_mtime: float = -1.0
        self._elite_path: str = ""
        self._last_udp_ts: float = -999.0
        self._last_udp_state: dict | None = None
        self._last_elite_state: dict | None = None
        self.state: dict = empty_sim_telemetry()

    def _ensure_udp(self, port: int) -> None:
        if self._sock is not None and self._bound_port == port:
            return
        self.close()
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setblocking(False)
            s.bind(("127.0.0.1", port))
            self._sock = s
            self._bound_port = port
        except OSError:
            self._sock = None
            self._bound_port = None

    def poll(
        self,
        *,
        enabled: bool,
        port: int = 47895,
        elite_path: str = "",
        now: float | None = None,
    ) -> dict:
        if not enabled:
            self.close()
            self.state = empty_sim_telemetry()
            return self.state

        t = time.monotonic() if now is None else float(now)
        p = max(1024, min(65535, int(port)))
        self._ensure_udp(p)

        if self._sock is not None:
            last_raw = None
            for _ in range(16):
                try:
                    data, _ = self._sock.recvfrom(2048)
                    last_raw = data
                except BlockingIOError:
                    break
                except OSError:
                    break
            if last_raw is not None:
                parsed = parse_dcs_udp_packet(last_raw)
                if parsed is not None:
                    self._last_udp_state = parsed
                    self._last_udp_ts = t

        ep = os.path.expanduser(str(elite_path or "").strip())
        if not ep:
            ep = self._elite_path or find_elite_status_path()
            self._elite_path = ep
        if ep and os.path.isfile(ep):
            try:
                mt = os.path.getmtime(ep)
                if mt != self._elite_mtime:
                    raw = pathlib.Path(ep).read_text(encoding="utf-8", errors="ignore")
                    self._last_elite_state = parse_elite_status(raw)
                    self._elite_mtime = mt
            except Exception:
                pass

        if self._last_udp_state is not None and (t - self._last_udp_ts) <= self._udp_timeout_s:
            self.state = dict(self._last_udp_state)
        elif self._last_elite_state is not None:
            self.state = dict(self._last_elite_state)
        else:
            self.state = empty_sim_telemetry()
        return self.state

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            except Exception:
                pass
            self._sock = None
            self._bound_port = None
