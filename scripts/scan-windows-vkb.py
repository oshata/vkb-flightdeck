#!/usr/bin/env python3
"""Read-only Windows drive scanner for VKB Phase 2 artifacts (zconfig*.ini, .cfg, .pcap/.pcapng)."""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DEFAULT_WIN_UUID = "0470EC5170EC4ACE"


def _find_mounted_roots(explicit_root: str | None = None) -> tuple[list[pathlib.Path], str]:
    if explicit_root:
        p = pathlib.Path(explicit_root)
        return ([p] if p.is_dir() else []), str(p)
    user = os.environ.get("USER") or os.path.basename(os.path.expanduser("~"))
    cands = [pathlib.Path(f"/run/media/{user}/{DEFAULT_WIN_UUID}")]
    media_dir = pathlib.Path(f"/run/media/{user}")
    if media_dir.is_dir():
        for child in sorted(media_dir.iterdir()):
            if child.is_dir() and child not in cands:
                cands.append(child)
    mounted = [c for c in cands if c.is_dir()]
    dev_link = pathlib.Path(f"/dev/disk/by-uuid/{DEFAULT_WIN_UUID}")
    dev_real = os.path.realpath(str(dev_link)) if dev_link.exists() else "/dev/sda3"
    return mounted, dev_real


def scan_windows_vkb_artifacts(root: pathlib.Path, max_depth: int = 8) -> dict:
    from port.capture import parse_usbpcap_bytes
    from port.firmware_vkb import parse_vkb_firmware_bytes
    from port.zconfig import parse_zconfig_ini

    zconfigs: list[dict] = []
    pcaps: list[dict] = []
    cfgs: list[str] = []
    fw_files: list[str] = []
    fw_parsed: list[dict] = []
    exes: list[dict] = []
    base_parts = len(root.parts)

    for dirpath, dirnames, filenames in os.walk(root):
        cur = pathlib.Path(dirpath)
        depth = len(cur.parts) - base_parts
        if depth >= max_depth:
            dirnames[:] = []
        else:
            dirnames[:] = [
                d for d in dirnames
                if d not in ("Windows", "$Recycle.Bin", "System Volume Information", "WinSxS", "node_modules", ".git")
            ]
        for fname in filenames:
            low = fname.lower()
            fpath = cur / fname
            if low.startswith("zconfig") and low.endswith(".ini"):
                try:
                    txt = fpath.read_text(encoding="utf-8", errors="replace")
                    parsed = parse_zconfig_ini(txt)
                    zconfigs.append({
                        "path": str(fpath),
                        "suggested_cfg": parsed.get("suggested_cfg", {}),
                        "device": parsed.get("device", {}),
                        "cmd_count": len(parsed.get("commands", {})),
                        "text": txt[:65536],
                    })
                except Exception as exc:
                    zconfigs.append({"path": str(fpath), "error": str(exc)})
            elif low.endswith((".pcap", ".pcapng")) and any(k in str(fpath).lower() for k in ("vkb", "usb", "hid", "capture", "stick", "stecs", "njoy")):
                try:
                    raw = fpath.read_bytes()
                    frames = parse_usbpcap_bytes(raw)
                    pcaps.append({"path": str(fpath), "size": len(raw), "hid_feature_frames": len(frames)})
                except Exception as exc:
                    pcaps.append({"path": str(fpath), "error": str(exc)})
            elif low.endswith(".cfg") and any(k in str(fpath).lower() for k in ("vkb", "gladiator", "stecs", "njoy")):
                cfgs.append(str(fpath))
            elif low.endswith(".vkb"):
                fw_files.append(str(fpath))
                try:
                    info = parse_vkb_firmware_bytes(fpath.read_bytes(), filename=fpath.name)
                    info["path"] = str(fpath)
                    fw_parsed.append(info)
                except Exception:
                    pass
            elif low.startswith("vkbdevcfg") and low.endswith(".exe"):
                try:
                    exes.append({"path": str(fpath), "size": fpath.stat().st_size})
                except OSError:
                    exes.append({"path": str(fpath), "size": 0})
    return {
        "root": str(root),
        "zconfig_files": zconfigs,
        "pcap_files": pcaps,
        "vkb_cfg_files": cfgs,
        "vkb_firmware_files": sorted(fw_files),
        "vkb_firmware_parsed": sorted(fw_parsed, key=lambda x: (x.get("family_tag", ""), x.get("filename", ""))),
        "vkbdevcfg_exes": exes,
    }


def build_windows_scan_report(explicit_root: str | None = None, *, dry_run: bool = False) -> dict:
    mounted, dev_real = _find_mounted_roots(explicit_root)
    report: dict = {
        "uuid": DEFAULT_WIN_UUID,
        "device": dev_real,
        "mounted": bool(mounted),
        "mount_points": [str(m) for m in mounted],
        "mount_hint": f"udisksctl mount -b {dev_real} -o ro",
        "scans": [],
    }
    if not dry_run:
        for m in mounted:
            report["scans"].append(scan_windows_vkb_artifacts(m))
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Read-only Windows drive scanner for VKB zconfig*.ini / .cfg / .vkb / .pcapng files.")
    ap.add_argument("--root", default=None, help="Explicit directory to scan")
    ap.add_argument("--json", action="store_true", help="Emit JSON output")
    ap.add_argument("--dry-run", action="store_true", help="Check mount status without walking filesystems")
    args = ap.parse_args(argv)

    report = build_windows_scan_report(args.root, dry_run=args.dry_run)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Windows NTFS Device: {report['device']} (UUID={DEFAULT_WIN_UUID})")
        if not report["mounted"]:
            print(f"Status: NOT MOUNTED — click the drive in Dolphin or run: {report['mount_hint']}")
        else:
            print(f"Status: MOUNTED at {report['mount_points']}")
            for sc in report["scans"]:
                print(
                    f"  {sc['root']}: {len(sc['zconfig_files'])} zconfig*.ini, "
                    f"{len(sc['vkb_firmware_files'])} .vkb firmware, "
                    f"{len(sc['vkbdevcfg_exes'])} VKBDevCfg.exe, "
                    f"{len(sc['pcap_files'])} .pcap/.pcapng, {len(sc['vkb_cfg_files'])} VKB .cfg"
                )
    return 0


if __name__ == "__main__":
    sys.exit(main())
