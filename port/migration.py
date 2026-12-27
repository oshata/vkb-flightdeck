"""Full machine migration backup & restore (.zip) for VKB FlightDeck.

Packages ~/.config/vkb-ac8-hotas/ (bindings.json, profiles/*.json, snapshots/*.json)
into a portable ZIP archive with a manifest.json for distro-hopping or moving PCs.
"""

from __future__ import annotations

import datetime
import io
import json
import os
import zipfile

from port.snapshots import create_snapshot

MIGRATION_FORMAT = "vkb-flightdeck-migration"
SCHEMA_VERSION = 1
MAX_MEMBER_BYTES = 10 * 1024 * 1024  # 10 MiB safety ceiling per JSON file


def _safe_rel_json(name: str, expected_dir: str | None = None) -> str | None:
    """Validate a ZIP member path is strictly relative, clean, and a .json file."""
    if not name or name.startswith("/") or name.startswith("\\") or "\x00" in name:
        return None
    norm = name.replace("\\", "/")
    parts = [p for p in norm.split("/") if p]
    if any(p in (".", "..") for p in parts):
        return None
    if expected_dir is None:
        if len(parts) != 1 or not parts[0].endswith(".json"):
            return None
        return parts[0]
    if len(parts) != 2 or parts[0] != expected_dir or not parts[1].endswith(".json"):
        return None
    return parts[1]


def export_migration_zip(config_dir: str, app_version: str = "") -> tuple[str, bytes]:
    """Build a portable ZIP containing bindings.json, profiles/*.json, and snapshots/*.json."""
    now = datetime.datetime.now(datetime.timezone.utc)
    stamp = now.strftime("%Y%m%d-%H%M%S")
    filename = f"vkb-flightdeck-migration-{stamp}.zip"

    bindings_path = os.path.join(config_dir, "bindings.json")
    profiles_dir = os.path.join(config_dir, "profiles")
    snapshots_dir = os.path.join(config_dir, "snapshots")

    has_active = os.path.isfile(bindings_path)
    profile_files: list[str] = []
    if os.path.isdir(profiles_dir):
        profile_files = sorted(f for f in os.listdir(profiles_dir) if f.endswith(".json"))
    snapshot_files: list[str] = []
    if os.path.isdir(snapshots_dir):
        snapshot_files = sorted(f for f in os.listdir(snapshots_dir) if f.endswith(".json"))

    manifest = {
        "format": MIGRATION_FORMAT,
        "schema_version": SCHEMA_VERSION,
        "app_version": str(app_version or ""),
        "exported_at": now.isoformat(),
        "has_active_config": has_active,
        "profile_count": len(profile_files),
        "snapshot_count": len(snapshot_files),
        "profiles": [f[:-5] for f in profile_files],
    }

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", json.dumps(manifest, indent=2).encode("utf-8"))
        if has_active:
            with open(bindings_path, "rb") as fh:
                zf.writestr("bindings.json", fh.read())
        for fn in profile_files:
            p = os.path.join(profiles_dir, fn)
            if os.path.isfile(p):
                with open(p, "rb") as fh:
                    zf.writestr(f"profiles/{fn}", fh.read())
        for fn in snapshot_files:
            p = os.path.join(snapshots_dir, fn)
            if os.path.isfile(p):
                with open(p, "rb") as fh:
                    zf.writestr(f"snapshots/{fn}", fh.read())

    return filename, buf.getvalue()


def import_migration_zip(
    zip_bytes: bytes,
    config_dir: str,
    *,
    overwrite_profiles: bool = True,
    include_snapshots: bool = True,
    normalize_fn=None,
) -> dict:
    """Validate and restore a VKB FlightDeck migration ZIP into config_dir."""
    if not zip_bytes:
        raise ValueError("Empty migration archive")

    try:
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes), "r")
    except zipfile.BadZipFile as exc:
        raise ValueError(f"Invalid ZIP archive: {exc}") from exc

    with zf:
        infos = zf.infolist()
        names = [info.filename for info in infos]
        if "manifest.json" not in names:
            raise ValueError("Archive is missing manifest.json (not a VKB FlightDeck migration ZIP)")

        manifest_raw = zf.read("manifest.json")
        if len(manifest_raw) > MAX_MEMBER_BYTES:
            raise ValueError("manifest.json exceeds safety size limit")
        try:
            manifest = json.loads(manifest_raw.decode("utf-8"))
        except Exception as exc:
            raise ValueError(f"Malformed manifest.json: {exc}") from exc

        if not isinstance(manifest, dict) or manifest.get("format") != MIGRATION_FORMAT:
            raise ValueError("Archive format is not vkb-flightdeck-migration")

        # Validate every member before touching disk
        staged_active = None
        staged_profiles: dict[str, dict] = {}
        staged_snapshots: dict[str, dict] = {}

        for info in infos:
            if info.is_dir():
                continue
            if info.file_size > MAX_MEMBER_BYTES:
                raise ValueError(f"Archive entry too large: {info.filename}")
            # Reject symlinks (Unix mode 0o120000 in upper 16 bits of external_attr)
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError(f"Symlinks are not allowed in migration archive: {info.filename}")

            fn = info.filename
            if fn == "manifest.json":
                continue

            root_json = _safe_rel_json(fn, None)
            prof_json = _safe_rel_json(fn, "profiles")
            snap_json = _safe_rel_json(fn, "snapshots")

            if root_json == "bindings.json":
                parsed = json.loads(zf.read(info).decode("utf-8"))
                if not isinstance(parsed, dict):
                    raise ValueError("bindings.json must be a JSON object")
                staged_active = normalize_fn(parsed) if callable(normalize_fn) else parsed
            elif prof_json:
                parsed = json.loads(zf.read(info).decode("utf-8"))
                if not isinstance(parsed, dict):
                    raise ValueError(f"Profile {prof_json} must be a JSON object")
                staged_profiles[prof_json] = normalize_fn(parsed) if callable(normalize_fn) else parsed
            elif snap_json:
                if include_snapshots:
                    parsed = json.loads(zf.read(info).decode("utf-8"))
                    if isinstance(parsed, dict):
                        staged_snapshots[snap_json] = parsed
            else:
                raise ValueError(f"Unexpected or unsafe path in migration archive: {fn}")

    os.makedirs(config_dir, exist_ok=True)
    profiles_dir = os.path.join(config_dir, "profiles")
    snapshots_dir = os.path.join(config_dir, "snapshots")
    os.makedirs(profiles_dir, exist_ok=True)
    os.makedirs(snapshots_dir, exist_ok=True)

    restored_active = False
    bindings_path = os.path.join(config_dir, "bindings.json")
    if staged_active is not None:
        if os.path.isfile(bindings_path):
            try:
                with open(bindings_path, "r", encoding="utf-8") as fh:
                    prev = json.load(fh)
                if isinstance(prev, dict):
                    create_snapshot(snapshots_dir, prev, reason="pre-migration")
            except Exception:
                pass
        with open(bindings_path, "w", encoding="utf-8") as fh:
            json.dump(staged_active, fh, indent=2)
        restored_active = True

    imported_profiles: list[str] = []
    skipped_profiles: list[str] = []
    for fn, pdata in sorted(staged_profiles.items()):
        dst = os.path.join(profiles_dir, fn)
        if os.path.exists(dst) and not overwrite_profiles:
            skipped_profiles.append(fn[:-5])
            continue
        with open(dst, "w", encoding="utf-8") as fh:
            json.dump(pdata, fh, indent=2)
        imported_profiles.append(fn[:-5])

    imported_snapshots = 0
    if include_snapshots:
        for fn, sdata in sorted(staged_snapshots.items()):
            dst = os.path.join(snapshots_dir, fn)
            if not os.path.exists(dst):
                with open(dst, "w", encoding="utf-8") as fh:
                    json.dump(sdata, fh, indent=2)
                imported_snapshots += 1

    return {
        "ok": True,
        "restored_active": restored_active,
        "imported_profiles": imported_profiles,
        "skipped_profiles": skipped_profiles,
        "imported_snapshots": imported_snapshots,
        "manifest": manifest,
    }
