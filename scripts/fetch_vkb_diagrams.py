#!/usr/bin/env python3
"""Download official VKB fillable PDF templates, rasterize 1650x1275 PNGs,
and extract AcroForm overlay widget boxes into vkb-diagram-boxes.json.

Raw PDFs are stored only in a temporary directory and removed on exit.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import tempfile
import urllib.request
import zlib

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
BOXES_OUT = ROOT / "vkb-diagram-boxes.json"

PDF_W = 792.0
PDF_H = 612.0

PDF_SOURCES = {
    "gladiator-lh": (
        "https://cdn.shopify.com/s/files/1/0808/7827/2731/files/"
        "VKB-Gladiator-SCG-LH-v1.0_7b163c32-85ad-493a-ad90-2d281f285b9e.pdf"
    ),
    "gunfighter-mcg": (
        "https://cdn.shopify.com/s/files/1/0808/7827/2731/files/"
        "VKB-Gunfighter-MCGU-v1.2_c3f70829-8f40-4db1-b9d0-0a92706b5194.pdf"
    ),
    "ota-lh": (
        "https://cdn.shopify.com/s/files/1/0808/7827/2731/files/"
        "VKB-Gladiator-SCG-OTA-LH-v1.0_bf7bdf6c-2162-4c44-aa6a-34af80c25c34.pdf"
    ),
    "stecs-stem": (
        "https://cdn.shopify.com/s/files/1/0808/7827/2731/files/"
        "VKB-STECS-STEM-v1.0_1d344eed-eb3d-4326-bff2-541f981d4e2a.pdf"
    ),
    "stecs-atem": (
        "https://cdn.shopify.com/s/files/1/0808/7827/2731/files/"
        "VKB-STECS-ATEM-v1.0.pdf"
    ),
    "gnx-thq": (
        "https://cdn.shopify.com/s/files/1/0808/7827/2731/files/"
        "VKB-THQ-v1.0.pdf"
    ),
    "gnx-sem": (
        "https://cdn.shopify.com/s/files/1/0808/7827/2731/files/"
        "VKB-SEM-v1.0.pdf"
    ),
    "gnx-fsm-ga": (
        "https://cdn.shopify.com/s/files/1/0808/7827/2731/files/"
        "VKB-FSM-GA-v1.0.pdf"
    ),
    "gnx-thq-ww2": (
        "https://cdn.shopify.com/s/files/1/0808/7827/2731/files/"
        "VKB-THQ-WW2-v1.0.pdf"
    ),
    "stecs-stg-lh": (
        "https://cdn.shopify.com/s/files/1/0808/7827/2731/files/"
        "VKB-STECS-SpaceThrottleGrip-LH-v1.0.pdf"
    ),
}


def extract_widgets(pdf_bytes: bytes) -> list[tuple[str, tuple[float, float, float, float]]]:
    """Return all AcroForm (name, (x0, y0, x1, y1)) widgets from raw + deflated streams."""
    chunks = [pdf_bytes]
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", pdf_bytes, re.S):
        try:
            chunks.append(zlib.decompress(m.group(1)))
        except Exception:
            pass
    blob = b"\n".join(chunks)

    out: list[tuple[str, tuple[float, float, float, float]]] = []
    i = 0
    n = len(blob)
    while i < n:
        idx = blob.find(b"<<", i)
        if idx < 0:
            break
        depth = 0
        j = idx
        while j < n - 1:
            if blob[j : j + 2] == b"<<":
                depth += 1
                j += 2
            elif blob[j : j + 2] == b">>":
                depth -= 1
                j += 2
                if depth == 0:
                    break
            else:
                j += 1
        d = blob[idx:j]
        i = j
        if b"/Widget" not in d:
            continue
        tm = re.search(rb"/T\s*\(([^)]+)\)", d)
        rm = re.search(rb"/Rect\s*\[\s*([0-9.\s-]+)\]", d)
        if tm and rm:
            coords = [float(x) for x in rm.group(1).split()]
            if len(coords) == 4:
                x0, y0, x1, y1 = coords
                if x1 < x0:
                    x0, x1 = x1, x0
                if y1 < y0:
                    y0, y1 = y1, y0
                out.append((tm.group(1).decode("latin1"), (x0, y0, x1, y1)))
    return out


def canonical_slot_id(wide_name: str) -> str:
    if wide_name.endswith("_2") or wide_name.endswith("_B"):
        return wide_name[:-2]
    return wide_name


def pair_widgets(widgets: list[tuple[str, tuple[float, float, float, float]]]) -> tuple[list[list], int, int]:
    """Convert raw PDF widgets into [slotId, x, y, w, h, bx, bw] percent tuples."""
    badges = []
    wides = []
    for name, rect in widgets:
        if name in ("USER1", "USER2"):
            continue
        x0, y0, x1, y1 = rect
        width = x1 - x0
        if width < 35.0:
            badges.append((name, rect))
        elif width >= 80.0:
            wides.append((name, rect))

    used_badges: set[int] = set()
    rows: list[tuple[float, float, list]] = []
    unpaired_wides = 0

    for w_name, (wx0, wy0, wx1, wy1) in wides:
        w_cy = (wy0 + wy1) * 0.5
        best_idx = None
        best_score = 1e9
        for bi, (_b_name, (bx0, by0, bx1, by1)) in enumerate(badges):
            if bi in used_badges:
                continue
            b_cy = (by0 + by1) * 0.5
            dy = abs(w_cy - b_cy)
            gap = wx0 - bx1
            if dy <= 2.5 and -1.0 <= gap <= 10.0:
                score = dy + abs(gap) * 0.1
                if score < best_score:
                    best_score = score
                    best_idx = bi

        x_pct = round((wx0 / PDF_W) * 100.0, 2)
        y_pct = round(((PDF_H - wy1) / PDF_H) * 100.0, 2)
        w_pct = round(((wx1 - wx0) / PDF_W) * 100.0, 2)
        h_pct = round(((wy1 - wy0) / PDF_H) * 100.0, 2)

        if best_idx is not None:
            used_badges.add(best_idx)
            b_name, (bx0, _by0, bx1, _by1) = badges[best_idx]
            bx_pct = round((bx0 / PDF_W) * 100.0, 2)
            bw_pct = round(((bx1 - bx0) / PDF_W) * 100.0, 2)
            slot_id = canonical_slot_id(w_name)
            if b_name.endswith("_1") and b_name[:-2] != slot_id:
                slot_id = b_name[:-2]
        else:
            unpaired_wides += 1
            bx_pct = None
            bw_pct = 0
            slot_id = w_name

        # Bucket y to 0.5% so columns read cleanly top-to-bottom within left/center/right zones
        col_bucket = 0 if x_pct < 28 else (1 if x_pct < 60 else 2)
        rows.append((col_bucket, y_pct, [slot_id, x_pct, y_pct, w_pct, h_pct, bx_pct, bw_pct]))

    rows.sort(key=lambda r: (r[0], r[1], r[2][0]))
    unpaired_badges = len(badges) - len(used_badges)
    return [r[2] for r in rows], unpaired_wides, unpaired_badges


def estimate_hardware_crop(png_path: pathlib.Path, widgets: list[tuple[str, tuple[float, float, float, float]]]) -> tuple[int, int, int, int]:
    """Estimate tight rounded crop rectangle around center hardware artwork in a 1650x1275 PNG."""
    im = Image.open(png_path).convert("RGB")
    w, h = im.size
    sx = w / PDF_W
    sy = h / PDF_H
    # Ignore any pixel overlapping a form widget (with small margin) so table headers/borders aren't matched
    masked_rects = [
        (int(x0 * sx) - 8, int((PDF_H - y1) * sy) - 8, int(x1 * sx) + 8, int((PDF_H - y0) * sy) + 8)
        for name, (x0, y0, x1, y1) in widgets
        if name not in ("USER1", "USER2")
    ]
    px = im.load()
    # Focus on center hardware corridor x in [480, 1170], y in [180, 1020]
    min_x, min_y = w, h
    max_x, max_y = 0, 0
    for y in range(180, 1020):
        for x in range(480, 1170):
            r, g, b = px[x, y]
            # Ignore pure white and bright red leader lines
            if r > 245 and g > 245 and b > 245:
                continue
            if r - max(g, b) > 35:
                continue
            if any(rx0 <= x <= rx1 and ry0 <= y <= ry1 for rx0, ry0, rx1, ry1 in masked_rects):
                continue
            if x < min_x:
                min_x = x
            if x > max_x:
                max_x = x
            if y < min_y:
                min_y = y
            if y > max_y:
                max_y = y
    if max_x <= min_x or max_y <= min_y:
        return (560, 290, 1100, 960)
    pad = 14
    return (max(0, min_x - pad), max(0, min_y - pad), min(w, max_x + pad), min(h, max_y + pad))


def main() -> int:
    import sys
    only = set(a for a in sys.argv[1:] if not a.startswith("-"))
    all_boxes: dict[str, list[list]] = (
        json.loads(BOXES_OUT.read_text(encoding="utf-8")) if BOXES_OUT.exists() else {}
    )
    suggested_crops: dict[str, tuple[int, int, int, int]] = {}

    with tempfile.TemporaryDirectory(prefix="vkb_pdfs_") as tmp:
        tmp_dir = pathlib.Path(tmp)
        for key, url in PDF_SOURCES.items():
            if only and key not in only:
                continue
            pdf_path = tmp_dir / f"{key}.pdf"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            pdf_bytes = urllib.request.urlopen(req, timeout=20).read()
            pdf_path.write_bytes(pdf_bytes)

            out_prefix = ROOT / f"vkb-{key}"
            subprocess.run(
                ["pdftoppm", "-png", "-r", "150", "-singlefile", str(pdf_path), str(out_prefix)],
                check=True,
            )
            png_path = ROOT / f"vkb-{key}.png"
            im = Image.open(png_path)
            assert im.size == (1650, 1275), f"{png_path.name} unexpected size {im.size}"

            widgets = extract_widgets(pdf_bytes)
            boxes, unpaired_wides, unpaired_badges = pair_widgets(widgets)
            all_boxes[key] = boxes
            crop = estimate_hardware_crop(png_path, widgets)
            suggested_crops[key] = crop
            print(
                f"{key:16s} -> {png_path.name} ({im.size[0]}x{im.size[1]}), "
                f"slots={len(boxes):2d} (unpaired_axis={unpaired_wides}, orphan_badges={unpaired_badges}), "
                f"crop={crop}"
            )

    BOXES_OUT.write_text(json.dumps(all_boxes, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {BOXES_OUT.name}")
    print("\nSuggested make_dark_diagrams.py SPECS:")
    for key, crop in suggested_crops.items():
        print(f'    ("vkb-{key}.png", "vkb-{key}-dark.png", {crop}, 18),')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
