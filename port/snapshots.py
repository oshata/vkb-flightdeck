"""Automatic timestamped config snapshot history ('Time Machine') for VKB FlightDeck."""
from __future__ import annotations

import json
import os
import pathlib
import re
import time

_SAFE_REASON_RE = re.compile(r"[^a-zA-Z0-9_-]+")
_SAFE_ID_RE = re.compile(r"^[a-zA-Z0-9_-]+$")


def _safe_reason(reason: str) -> str:
    cleaned = _SAFE_REASON_RE.sub("-", str(reason or "save").strip().lower()).strip("-")
    return (cleaned[:24] or "save")


def _validate_id(snap_id: str) -> str:
    sid = str(snap_id or "").strip()
    if sid.endswith(".json"):
        sid = sid[:-5]
    if not sid or not _SAFE_ID_RE.fullmatch(sid):
        raise ValueError(f"Invalid snapshot id: {snap_id!r}")
    return sid


def _meta_from_doc(doc: dict) -> dict:
    return {
        "id": doc.get("id", ""),
        "created_at": doc.get("created_at", ""),
        "reason": doc.get("reason", "save"),
        "game": doc.get("game", ""),
        "output_mode": doc.get("output_mode", "xbox"),
        "stick_buttons": int(doc.get("stick_buttons", 0) or 0),
        "throttle_buttons": int(doc.get("throttle_buttons", 0) or 0),
    }


def create_snapshot(
    snapshots_dir: str,
    cfg: dict,
    *,
    reason: str = "save",
    max_keep: int = 30,
) -> dict:
    """Write a timestamped JSON snapshot of cfg and prune oldest files beyond max_keep."""
    sdir = pathlib.Path(snapshots_dir)
    sdir.mkdir(parents=True, exist_ok=True)

    ts_ms = int(time.time() * 1000)
    r_safe = _safe_reason(reason)
    snap_id = f"{ts_ms}-{r_safe}"
    path = sdir / f"{snap_id}.json"
    suffix = 1
    while path.exists():
        snap_id = f"{ts_ms}-{suffix}-{r_safe}"
        path = sdir / f"{snap_id}.json"
        suffix += 1

    settings = (cfg.get("settings") if isinstance(cfg, dict) else None) or {}
    stick_btns = len(((cfg.get("stick") or {}).get("buttons")) or {}) if isinstance(cfg, dict) else 0
    thr_btns = len(((cfg.get("throttle") or {}).get("buttons")) or {}) if isinstance(cfg, dict) else 0

    doc = {
        "id": snap_id,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts_ms / 1000.0)),
        "reason": str(reason or "save"),
        "game": str(settings.get("game") or ""),
        "output_mode": str(settings.get("output_mode") or "xbox"),
        "stick_buttons": stick_btns,
        "throttle_buttons": thr_btns,
        "config": cfg,
    }
    path.write_text(json.dumps(doc, indent=2), encoding="utf-8")

    # Prune oldest snapshots beyond max_keep
    keep = max(1, int(max_keep))
    files = sorted(sdir.glob("*.json"), key=lambda p: p.name, reverse=True)
    for old in files[keep:]:
        try:
            old.unlink()
        except OSError:
            pass
    return _meta_from_doc(doc)


def list_snapshots(snapshots_dir: str) -> list[dict]:
    """Return newest-first list of snapshot metadata dicts."""
    sdir = pathlib.Path(snapshots_dir)
    if not sdir.is_dir():
        return []
    out: list[dict] = []
    for p in sorted(sdir.glob("*.json"), key=lambda item: item.name, reverse=True):
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(doc, dict):
                out.append(_meta_from_doc(doc))
        except Exception:
            continue
    return out


def load_snapshot(snapshots_dir: str, snap_id: str) -> dict:
    """Load and return a full snapshot dict by safe ID."""
    sid = _validate_id(snap_id)
    path = pathlib.Path(snapshots_dir) / f"{sid}.json"
    if not path.is_file():
        raise FileNotFoundError(f"Snapshot not found: {sid}")
    doc = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or not isinstance(doc.get("config"), dict):
        raise ValueError(f"Corrupt snapshot: {sid}")
    return doc


def delete_snapshot(snapshots_dir: str, snap_id: str) -> bool:
    """Delete a snapshot by safe ID. Returns True if removed."""
    sid = _validate_id(snap_id)
    path = pathlib.Path(snapshots_dir) / f"{sid}.json"
    if not path.is_file():
        return False
    os.unlink(path)
    return True
