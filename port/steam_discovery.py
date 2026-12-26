"""Steam / Proton library discovery and direct sim binding export with automatic backups."""
from __future__ import annotations

import os
import pathlib
import re
import shutil
import time

from .sim_export import export_sim_profile

KNOWN_SIMS: dict[str, dict] = {
    "359320": {
        "name": "Elite Dangerous",
        "game_id": "elite",
        "watcher": "EliteDangerous64",
        "export_target": "elite",
        "proton_subpath": "drive_c/users/steamuser/AppData/Local/Frontier Developments/Elite Dangerous/Options/Bindings",
    },
    "223750": {
        "name": "DCS World",
        "game_id": "dcs",
        "watcher": "DCS.exe",
        "export_target": "dcs",
        "proton_subpath": "drive_c/users/steamuser/Saved Games/DCS/Config/Input",
    },
    "502500": {
        "name": "Ace Combat 7: Skies Unknown",
        "game_id": "ac8",
        "watcher": "AceCombat7",
    },
    "895870": {
        "name": "Project Wingman",
        "game_id": "pw",
        "watcher": "ProjectWingman",
    },
    "1222730": {
        "name": "Star Wars: Squadrons",
        "game_id": "sws",
        "watcher": "starwarssquadrons",
    },
    "236390": {
        "name": "War Thunder",
        "game_id": "wt",
        "watcher": "aces",
    },
    "307960": {
        "name": "IL-2 Sturmovik: Great Battles",
        "game_id": "il2",
        "watcher": "Il-2",
    },
    "2537590": {
        "name": "Microsoft Flight Simulator 2024",
        "game_id": "msfs",
        "watcher": "FlightSimulator2024",
    },
}

_VDF_PATH_RE = re.compile(r'"path"\s+"((?:\\.|[^"\\])*)"')
_ACF_NAME_RE = re.compile(r'"name"\s+"((?:\\.|[^"\\])*)"')


def parse_vdf_paths(text: str) -> list[str]:
    """Extract unescaped library folder paths from Steam libraryfolders.vdf text."""
    seen: set[str] = set()
    out: list[str] = []
    for match in _VDF_PATH_RE.finditer(text or ""):
        raw = match.group(1).replace(r"\\", "\\").replace(r'\"', '"').strip()
        if raw and raw not in seen:
            seen.add(raw)
            out.append(raw)
    return out


def discover_installed_sims(steam_roots: list[str] | None = None) -> dict:
    """Scan Steam/Proton libraries and Star Citizen paths for installed flight/space sims."""
    if steam_roots is None:
        home = pathlib.Path.home()
        candidates = [
            home / ".local/share/Steam",
            home / ".steam/steam",
            home / ".var/app/com.valvesoftware.Steam/.local/share/Steam",
        ]
    else:
        candidates = [pathlib.Path(p) for p in steam_roots]

    libraries: list[str] = []
    seen_libs: set[str] = set()

    def _add_lib(p: pathlib.Path) -> None:
        try:
            key = str(p.resolve()) if p.exists() else str(p)
        except OSError:
            key = str(p)
        if key not in seen_libs and p.is_dir():
            seen_libs.add(key)
            libraries.append(str(p))

    for root in candidates:
        if not root.is_dir():
            continue
        _add_lib(root)
        for vdf_rel in ("steamapps/libraryfolders.vdf", "config/libraryfolders.vdf"):
            vdf = root / vdf_rel
            if vdf.is_file():
                try:
                    for lib_str in parse_vdf_paths(vdf.read_text(encoding="utf-8", errors="ignore")):
                        _add_lib(pathlib.Path(lib_str))
                except OSError:
                    continue

    installed_sims: list[dict] = []
    seen_appids: set[str] = set()
    export_dirs: dict[str, str] = {"elite": "", "dcs": "", "starcitizen": ""}

    for lib_str in libraries:
        sapps = pathlib.Path(lib_str) / "steamapps"
        if not sapps.is_dir():
            continue
        for appid, meta in KNOWN_SIMS.items():
            manifest = sapps / f"appmanifest_{appid}.acf"
            if not manifest.is_file():
                continue
            disp_name = meta["name"]
            try:
                txt = manifest.read_text(encoding="utf-8", errors="ignore")
                nm = _ACF_NAME_RE.search(txt)
                if nm:
                    disp_name = nm.group(1)
            except OSError:
                pass
            export_dir = ""
            sub = meta.get("proton_subpath")
            if sub:
                cand_dir = sapps / "compatdata" / appid / "pfx" / sub
                if cand_dir.is_dir() or (sapps / "compatdata" / appid / "pfx").is_dir():
                    export_dir = str(cand_dir)
                    et = meta.get("export_target")
                    if et and not export_dirs.get(et):
                        export_dirs[et] = export_dir
            if appid not in seen_appids:
                seen_appids.add(appid)
                installed_sims.append({
                    "appid": appid,
                    "name": disp_name,
                    "game_id": meta["game_id"],
                    "watcher": meta["watcher"],
                    "library": lib_str,
                    "export_target": meta.get("export_target", ""),
                    "export_dir": export_dir,
                })

    home = pathlib.Path.home()
    sc_candidates = [
        home / "Games/star-citizen/drive_c/Program Files/Roberts Space Industries/StarCitizen/LIVE/USER/Client/0/Controls/Mappings",
        home / "Games/star-citizen/drive_c/Program Files/Roberts Space Industries/StarCitizen/PTU/USER/Client/0/Controls/Mappings",
        home / ".local/share/lutris/games/star-citizen/drive_c/Program Files/Roberts Space Industries/StarCitizen/LIVE/USER/Client/0/Controls/Mappings",
    ]
    for sc in sc_candidates:
        if sc.is_dir() or sc.parent.is_dir():
            export_dirs["starcitizen"] = str(sc)
            break

    return {
        "steam_libraries": libraries,
        "installed_sims": installed_sims,
        "export_dirs": export_dirs,
    }


def save_sim_export_to_dir(cfg: dict, target: str, dest_dir: str) -> dict:
    """Export starter sim bindings straight to dest_dir, backing up any existing file first."""
    clean_dir = str(dest_dir or "").strip()
    if not clean_dir:
        raise ValueError("Destination folder path is required")
    target_dir = pathlib.Path(os.path.expanduser(clean_dir))
    if target_dir.exists() and not target_dir.is_dir():
        raise ValueError(f"Destination path is not a directory: {target_dir}")
    if not target_dir.exists():
        if not target_dir.parent.exists():
            raise ValueError(f"Parent directory does not exist: {target_dir.parent}")
        target_dir.mkdir(parents=True, exist_ok=True)

    filename, _ctype, body = export_sim_profile(cfg, target)
    dest_path = target_dir / filename
    bak_path = ""
    if dest_path.exists():
        stamp = time.strftime("%Y%m%d_%H%M%S")
        cand = target_dir / f"{filename}.{stamp}.bak"
        shutil.copy2(dest_path, cand)
        bak_path = str(cand)

    dest_path.write_text(body, encoding="utf-8")
    return {
        "ok": True,
        "filename": filename,
        "path": str(dest_path),
        "backup_path": bak_path,
        "bytes": len(body.encode("utf-8")),
    }
