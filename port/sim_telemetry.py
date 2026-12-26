"""True sim telemetry sync: Elite Status.json, Star Citizen Game.log, DCS/MSFS/X-Plane UDP."""
from __future__ import annotations

import json
import os
import pathlib
import re
import socket
import struct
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

_BOOL_FIELDS = (
    "gear",
    "flaps",
    "hardpoints",
    "supercruise",
    "cargo_scoop",
    "silent_running",
    "fa_off",
    "overheating",
    "master_caution",
    "lights",
    "docked",
    "landed",
    "afterburner",
    "airbrake",
)

_SC_VEHICLE_RE = re.compile(r"(?:OnEnterVehicle|Vehicle Control Flow.*Granted|Entering ship|PilotSeat)", re.IGNORECASE)
_SC_NAME_RE = re.compile(r"(?:vehicle|ship)\s*[=:]\s*['\"]?([A-Za-z0-9_-]{2,48})", re.IGNORECASE)
_SC_GEAR_RE = re.compile(r"(?:landing[ _]?gear|SetLandingGear)", re.IGNORECASE)
_SC_QT_RE = re.compile(r"quantum[ _]?(?:drive|travel|spool)", re.IGNORECASE)
_SC_MODE_RE = re.compile(r"(?:master[ _]?mode|weapon[ _]?group|combat[ _]?mode)", re.IGNORECASE)
_SC_DECOUPLED_RE = re.compile(r"(?:decoupled|ifcs.*decoupl)", re.IGNORECASE)
_SC_WARN_RE = re.compile(r"(?:overheat|heat[ _]?warning|master[ _]?caution|missile[ _]?lock|major[ _]?torque)", re.IGNORECASE)
_SC_LAND_RE = re.compile(r"(?:landing[ _]?complete|touchdown|\bdocked\b|takeoff|liftoff|undocked)", re.IGNORECASE)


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


def parse_starcitizen_log_lines(lines: list[str], state: dict | None = None) -> dict:
    """Incrementally parse Star Citizen Game.log lines into normalized annunciators."""
    st = dict(state) if isinstance(state, dict) else empty_sim_telemetry()
    for line in lines or ():
        if not isinstance(line, str) or not line:
            continue
        low = line.lower()

        if _SC_VEHICLE_RE.search(line):
            st["sim"] = "starcitizen"
            st["connected"] = True
            m = _SC_NAME_RE.search(line)
            if m:
                st["aircraft"] = m.group(1)

        if _SC_GEAR_RE.search(line):
            st["sim"] = "starcitizen"
            st["connected"] = True
            if re.search(r"(?:deploy|down|extended|\btrue\b|=1\b)", low):
                st["gear"] = True
            elif re.search(r"(?:retract|\bup\b|stowed|\bfalse\b|=0\b)", low):
                st["gear"] = False

        if _SC_QT_RE.search(line):
            st["sim"] = "starcitizen"
            st["connected"] = True
            if re.search(r"(?:spool|engag|active|enter|\bjump\b)", low):
                st["supercruise"] = True
            elif re.search(r"(?:exit|disengag|idle|cooldown|abort|complete)", low):
                st["supercruise"] = False

        if _SC_MODE_RE.search(line):
            st["sim"] = "starcitizen"
            st["connected"] = True
            if re.search(r"(?:\bscm\b|\bguns\b|combat|armed|active)", low):
                st["hardpoints"] = True
            elif re.search(r"(?:\bnav\b|travel|stowed|\boff\b)", low):
                st["hardpoints"] = False

        if _SC_DECOUPLED_RE.search(line):
            st["sim"] = "starcitizen"
            st["connected"] = True
            if re.search(r"(?:\bon\b|\btrue\b|=1\b|enabled)", low):
                st["fa_off"] = True
            elif re.search(r"(?:\boff\b|\bfalse\b|=0\b|disabled)", low):
                st["fa_off"] = False

        if _SC_WARN_RE.search(line):
            st["sim"] = "starcitizen"
            st["connected"] = True
            clearing = bool(re.search(r"(?:cleared|resolved|normal|\boff\b)", low))
            if "heat" in low:
                st["overheating"] = not clearing
            st["master_caution"] = not clearing

        if _SC_LAND_RE.search(line):
            st["sim"] = "starcitizen"
            st["connected"] = True
            if re.search(r"(?:takeoff|liftoff|undocked)", low):
                st["landed"] = False
                st["docked"] = False
            else:
                st["landed"] = True
                if "docked" in low:
                    st["docked"] = True
    return st


def parse_xplane_udp_packet(raw: bytes) -> dict | None:
    """Parse X-Plane binary DATA UDP packet (header b'DATA\\0' + 36-byte <i8f records)."""
    if not isinstance(raw, (bytes, bytearray)) or len(raw) < 41 or raw[:4] != b"DATA":
        return None
    st = empty_sim_telemetry()
    decoded = 0
    for off in range(5, len(raw) - 35, 36):
        rec = struct.unpack_from("<i8f", raw, off)
        group = rec[0]
        vals = rec[1:]
        decoded += 1
        if group == 13:
            if vals[3] > 0.1:
                st["flaps"] = True
            if vals[5] > 0.15:
                st["airbrake"] = True
        elif group == 14:
            if vals[0] > 0.5:
                st["gear"] = True
        elif group == 42:
            if vals[0] > 0.1:
                st["afterburner"] = True
        elif group in (113, 127):
            if vals[0] > 0.5 or vals[1] > 0.5:
                st["master_caution"] = True
    if not decoded:
        return None
    st["sim"] = "xplane"
    st["connected"] = True
    return st


def parse_sim_udp_packet(raw: bytes) -> dict | None:
    """Parse X-Plane binary DATA packets or JSON UDP packets (DCS, MSFS, X-Plane JSON)."""
    if not isinstance(raw, (bytes, bytearray)) or not raw:
        return None
    if raw[:4] == b"DATA":
        return parse_xplane_udp_packet(raw)
    try:
        data = json.loads(raw.decode("utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    st = empty_sim_telemetry()
    st["sim"] = str(data.get("sim") or "dcs")
    st["connected"] = True
    st["aircraft"] = str(data.get("aircraft") or "")
    for fld in _BOOL_FIELDS:
        if fld in data:
            st[fld] = bool(data.get(fld, False))
    raw_pips = data.get("pips")
    if isinstance(raw_pips, list):
        st["pips"] = [int(x) for x in raw_pips[:3]]
    return st


def parse_dcs_udp_packet(raw: bytes) -> dict | None:
    """Parse a JSON UDP annunciator packet sent by VKB FlightDeck's DCS Export.lua."""
    if not isinstance(raw, (bytes, bytearray)) or not raw or raw[:4] == b"DATA":
        return None
    return parse_sim_udp_packet(raw)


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


def find_starcitizen_log_path(extra_roots: list[str] | None = None) -> str:
    """Locate Star Citizen Game.log across bounded common Linux Wine/Lutris/Bottles/Steam paths."""
    home = pathlib.Path.home()
    base_roots = [
        home / "Games/star-citizen/drive_c/Program Files",
        home / ".local/share/lutris/runners",
        home / ".local/share/Steam/steamapps/compatdata",
        home / ".var/app/com.usebottles.bottles/data/bottles/bottles",
    ]
    if extra_roots:
        base_roots = [pathlib.Path(r) for r in extra_roots] + base_roots
    rels = (
        "Roberts Space Industries/StarCitizen/LIVE/Game.log",
        "Roberts Space Industries/StarCitizen/PTU/Game.log",
        "drive_c/Program Files/Roberts Space Industries/StarCitizen/LIVE/Game.log",
        "drive_c/Program Files/Roberts Space Industries/StarCitizen/PTU/Game.log",
    )
    for root in base_roots:
        if not root.is_dir():
            continue
        for rel in rels:
            cand = root / rel
            if cand.is_file():
                return str(cand)
        # Check one level deep for named prefixes (Bottles / compatdata) without recursive walk.
        try:
            children = list(root.iterdir())[:40]
        except OSError:
            continue
        for child in children:
            if not child.is_dir():
                continue
            for rel in (
                "pfx/drive_c/Program Files/Roberts Space Industries/StarCitizen/LIVE/Game.log",
                "pfx/drive_c/Program Files/Roberts Space Industries/StarCitizen/PTU/Game.log",
                "drive_c/Program Files/Roberts Space Industries/StarCitizen/LIVE/Game.log",
                "drive_c/Program Files/Roberts Space Industries/StarCitizen/PTU/Game.log",
            ):
                cand = child / rel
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


def generate_msfs_bridge_script(port: int = 47895) -> str:
    """Return a standalone Python SimConnect-to-UDP bridge script for MSFS."""
    p = max(1024, min(65535, int(port)))
    return f'''#!/usr/bin/env python3
"""VKB FlightDeck MSFS SimConnect -> UDP Telemetry Bridge.

Streams MSFS aircraft annunciators to VKB FlightDeck over UDP JSON.
Requires the optional Windows `SimConnect` package for live flight data,
or pass `--demo` to send test packets without SimConnect installed.
"""
from __future__ import annotations

import argparse
import json
import socket
import sys
import time


def send_packet(sock: socket.socket, host: str, port: int, payload: dict) -> None:
    sock.sendto(json.dumps(payload).encode("utf-8"), (host, port))


def run_demo(host: str, port: int, interval: float = 0.25) -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    print(f"Sending MSFS demo telemetry to {{host}}:{{port}} (Ctrl+C to stop)")
    step = 0
    try:
        while True:
            pkt = {{
                "sim": "msfs",
                "aircraft": "Cessna 172 Demo",
                "gear": True,
                "flaps": (step % 4) >= 2,
                "airbrake": False,
                "afterburner": False,
                "master_caution": (step % 8) == 7,
            }}
            send_packet(sock, host, port, pkt)
            step += 1
            time.sleep(interval)
    finally:
        sock.close()


def run_simconnect(host: str, port: int, interval: float = 0.15) -> None:
    try:
        from SimConnect import AircraftRequests, SimConnect
    except ImportError:
        print(
            "ERROR: Python SimConnect package not installed. "
            "Install via `pip install SimConnect` or run with `--demo`.",
            file=sys.stderr,
        )
        sys.exit(1)

    sm = SimConnect()
    aq = AircraftRequests(sm, _time=150)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    print(f"Streaming MSFS SimConnect telemetry to {{host}}:{{port}} (Ctrl+C to stop)")
    try:
        while True:
            gear = float(aq.get("GEAR_HANDLE_POSITION") or 0) > 0.5
            flaps = float(aq.get("FLAPS_HANDLE_PERCENT") or 0) > 0.1
            airbrake = float(aq.get("SPOILERS_HANDLE_POSITION") or 0) > 0.15
            ab = float(aq.get("TURB_ENG_AFTERBURNER:1") or 0) > 0.5
            warn = float(aq.get("MASTER_CAUTION_ACTIVE") or 0) > 0.5
            title = str(aq.get("TITLE") or "").strip()
            pkt = {{
                "sim": "msfs",
                "aircraft": title,
                "gear": gear,
                "flaps": flaps,
                "airbrake": airbrake,
                "afterburner": ab,
                "master_caution": warn,
            }}
            send_packet(sock, host, port, pkt)
            time.sleep(interval)
    finally:
        sock.close()
        sm.exit()


def main() -> None:
    ap = argparse.ArgumentParser(description="VKB FlightDeck MSFS SimConnect UDP bridge")
    ap.add_argument("--host", default="127.0.0.1", help="FlightDeck host (default 127.0.0.1)")
    ap.add_argument("--port", type=int, default={p}, help="FlightDeck UDP port (default {p})")
    ap.add_argument("--interval", type=float, default=0.15, help="Poll interval seconds")
    ap.add_argument("--demo", action="store_true", help="Send test packets without SimConnect")
    args = ap.parse_args()
    if args.demo:
        run_demo(args.host, args.port, args.interval)
    else:
        run_simconnect(args.host, args.port, args.interval)


if __name__ == "__main__":
    main()
'''


class SimTelemetryReader:
    """Polls DCS/MSFS/X-Plane UDP, Star Citizen Game.log, and Elite Dangerous Status.json."""

    def __init__(self, udp_timeout_s: float = 5.0) -> None:
        self._udp_timeout_s = float(udp_timeout_s)
        self._sock: socket.socket | None = None
        self._bound_port: int | None = None
        self._elite_mtime: float = -1.0
        self._elite_path: str = ""
        self._sc_path: str = ""
        self._sc_offset: int = 0
        self._sc_mtime: float = -1.0
        self._last_sc_state: dict | None = None
        self._last_sc_ts: float = -999.0
        self._last_udp_ts: float = -999.0
        self._last_udp_state: dict | None = None
        self._last_elite_state: dict | None = None
        self.state: dict = empty_sim_telemetry()

    def _ensure_udp(self, port: int) -> None:
        if port <= 0:
            self.close()
            return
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

    def _poll_starcitizen(self, sc_log_path: str, now: float) -> None:
        sp = os.path.expanduser(str(sc_log_path or "").strip())
        if not sp:
            sp = self._sc_path or find_starcitizen_log_path()
            self._sc_path = sp
        elif sp != self._sc_path:
            self._sc_path = sp
            self._sc_offset = 0
            self._sc_mtime = -1.0
            self._last_sc_state = None
        if not sp or not os.path.isfile(sp):
            return
        try:
            stat = os.stat(sp)
            if stat.st_mtime == self._sc_mtime and stat.st_size == self._sc_offset:
                return
            if self._sc_offset == 0 or stat.st_size < self._sc_offset:
                self._last_sc_state = None
                start = max(0, stat.st_size - 65536)
            else:
                start = self._sc_offset
            with open(sp, "rb") as fh:
                fh.seek(start)
                chunk = fh.read().decode("utf-8", errors="ignore")
            lines = chunk.splitlines()
            if start > 0 and self._sc_offset == 0 and len(lines) > 1:
                lines = lines[1:]
            self._last_sc_state = parse_starcitizen_log_lines(lines, self._last_sc_state)
            self._sc_offset = stat.st_size
            self._sc_mtime = stat.st_mtime
            self._last_sc_ts = now
        except OSError:
            pass

    def poll(
        self,
        *,
        enabled: bool,
        port: int = 47895,
        elite_path: str = "",
        sc_log_path: str = "",
        now: float | None = None,
    ) -> dict:
        if not enabled:
            self.close()
            self.state = empty_sim_telemetry()
            return self.state

        t = time.monotonic() if now is None else float(now)
        raw_port = int(port)
        p = max(1024, min(65535, raw_port)) if raw_port > 0 else 0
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
                parsed = parse_sim_udp_packet(last_raw)
                if parsed is not None:
                    self._last_udp_state = parsed
                    self._last_udp_ts = t

        self._poll_starcitizen(sc_log_path, t)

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
        elif self._last_sc_state is not None and self._last_sc_state.get("connected"):
            self.state = dict(self._last_sc_state)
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
