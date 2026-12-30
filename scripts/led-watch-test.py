#!/usr/bin/env python3
"""Interactive RAM-only visual RGB LED sweep for connected VKB controllers.

Strictly RAM-only (0xA5 0x0A ProfileIDChange) — zero flash/NVRAM writes!
Cycles PURE RED -> PURE GREEN -> PURE BLUE -> AMBER FAST BLINK -> IDLE DIM BLUE
across all connected 0x231D controllers so you can visually verify LED IDs and
R/G/B channel bit packing on your desk.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from port.config import Config
from port.hid_link import HidLink, probe_hidraw_feature_geometry
from port.led import LED_MODES, pack_led_entry, restore_factory_leds_from_nvram, send_led_test

STEPS = [
    ("PURE RED", (7, 0, 0), "constant"),
    ("PURE GREEN", (0, 7, 0), "constant"),
    ("PURE BLUE", (0, 0, 7), "constant"),
    ("AMBER FAST BLINK", (7, 4, 0), "fast_blink"),
]


def _parse_ids(raw: str) -> list[int]:
    out = []
    for tok in str(raw or "").split(","):
        tok = tok.strip()
        if tok.isdigit():
            val = int(tok)
            if 0 <= val <= 127 and val not in out:
                out.append(val)
    return out[:12] if out else [0, 1, 10, 11]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="RAM-only visual RGB LED sweep for VKB controllers (zero flash writes).")
    ap.add_argument("--dry-run", action="store_true", help="Print planned sequence without opening HID devices")
    ap.add_argument("--restore", action="store_true", help="Immediately restore LEDs to steady non-blinking dim blue and exit")
    ap.add_argument("--factory-restore", action="store_true", help="Read each controller's saved NVRAM LED table (read-only) and restore factory LEDs in RAM")
    ap.add_argument("--off", action="store_true", help="Immediately turn the target LED IDs off (led_mode=0) and exit")
    ap.add_argument("--hold", type=float, default=2.5, help="Seconds to hold each color step (default: 2.5)")
    ap.add_argument("--ids", default="0,1,10,11", help="Comma-separated LED IDs to test (default: 0,1,10,11)")
    args = ap.parse_args(argv)

    led_ids = _parse_ids(args.ids)
    hold_s = max(0.2, min(10.0, float(args.hold)))

    if args.dry_run:
        if args.factory_restore:
            print("[dry-run] Read-only NVRAM LED table decode + RAM-only factory LED restore (zero flash writes)")
            return 0
        if args.restore:
            print(f"[dry-run] RAM-only 0xA5 0x0A LED restore (steady dim blue) on IDs={led_ids}")
            return 0
        if args.off:
            print(f"[dry-run] RAM-only 0xA5 0x0A LED off on IDs={led_ids}")
            return 0
        print(f"[dry-run] RAM-only 0xA5 0x0A LED sweep on IDs={led_ids}, hold={hold_s:.1f}s/step (zero flash writes)")
        for idx, (label, rgb, mode) in enumerate(STEPS, 1):
            print(f"  [{idx}/{len(STEPS)}] {label} rgb={rgb} mode={mode}")
        print("  [restore] IDLE DIM BLUE rgb=(0, 1, 4) mode=constant")
        return 0

    if args.factory_restore:
        res = restore_factory_leds_from_nvram()
        print(f"[factory-restore] devices_updated={res.get('devices_updated', 0)} devices={res.get('devices', [])}")
        for name, items in (res.get("restored") or {}).items():
            print(f"  {name}: {items}")
        print("LED_FACTORY_RESTORE_DONE")
        return 0

    import hid  # type: ignore

    opened: list[tuple[str, HidLink, Config]] = []
    seen = set()
    for d in (hid.enumerate() or []):
        if int(d.get("vendor_id") or 0) != 0x231D:
            continue
        path = d.get("path")
        if path in seen:
            continue
        seen.add(path)
        pid = int(d.get("product_id") or 0)
        geom = probe_hidraw_feature_geometry(path)
        rid, rsize = geom if geom else (0x59, 129)
        cfg = Config(vid=0x231D, pid=pid, path=path, report_id=rid, report_size=rsize)
        name = str(d.get("product_string") or f"0x231d:0x{pid:04x}").strip()
        opened.append((name, HidLink.open(cfg), cfg))

    if not opened:
        print("No VKB controllers (VID 0x231D) found via hidapi.", file=sys.stderr)
        return 2

    print(f"Running RAM-only 0xA5 0x0A LED watch test on {len(opened)} controller(s): {[n for n, _, _ in opened]}")
    print(f"LED IDs: {led_ids} | Hold: {hold_s:.1f}s/step | Zero flash writes")
    try:
        if args.off:
            entries = [pack_led_entry(lid, 0, 0, 0, color_mode=0, led_mode=LED_MODES["off"]) for lid in led_ids]
            print("[off] LEDS OFF rgb=(0,0,0) mode=off", flush=True)
            for _name, lnk, cfg in opened:
                send_led_test(lnk, cfg, entries)
            print("LED_OFF_DONE")
            return 0
        if args.restore:
            entries = [pack_led_entry(lid, 0, 1, 4, color_mode=0, led_mode=LED_MODES["constant"]) for lid in led_ids]
            print("[restore] STEADY IDLE DIM BLUE rgb=(0,1,4) mode=constant", flush=True)
            for _name, lnk, cfg in opened:
                send_led_test(lnk, cfg, entries)
            print("LED_RESTORE_DONE")
            return 0

        for idx, (label, (r, g, b), mode) in enumerate(STEPS, 1):
            lm = LED_MODES[mode]
            entries = [pack_led_entry(lid, r, g, b, color_mode=0, led_mode=lm) for lid in led_ids]
            print(f"[{idx}/{len(STEPS)}] {label} rgb=({r},{g},{b}) mode={mode} ...", flush=True)
            for _name, lnk, cfg in opened:
                send_led_test(lnk, cfg, entries)
            time.sleep(hold_s)

        entries = [pack_led_entry(lid, 0, 1, 4, color_mode=0, led_mode=LED_MODES["constant"]) for lid in led_ids]
        print("[restore] IDLE DIM BLUE rgb=(0,1,4) mode=constant", flush=True)
        for _name, lnk, cfg in opened:
            send_led_test(lnk, cfg, entries)
    finally:
        for _name, lnk, _cfg in opened:
            try:
                lnk.close()
            except Exception:
                pass
    print("LED_WATCH_TEST_DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
