#!/usr/bin/env python3
"""Generate dark-mode VKB diagram PNGs with a compact matte hardware cutout.

Keeps the original light PNGs intact (used for printing) and produces:
  * vkb-gladiator-dark.png
  * vkb-stecs-dark.png
"""
from __future__ import annotations

import pathlib
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Rounded hardware card bounding boxes (x0, y0, x1, y1) inside 1650x1275 PNGs,
# sized tightly around the hardware photos without overlapping surrounding tables.
SPECS = (
    ("vkb-gladiator.png", "vkb-gladiator-dark.png", (558, 290, 1112, 982), 22),
    ("vkb-stecs.png", "vkb-stecs-dark.png", (582, 412, 1086, 920), 18),
    ("vkb-gladiator-lh.png", "vkb-gladiator-lh-dark.png", (551, 282, 1096, 981), 22),
    ("vkb-gunfighter-mcg.png", "vkb-gunfighter-mcg-dark.png", (659, 461, 956, 992), 18),
    ("vkb-ota-lh.png", "vkb-ota-lh-dark.png", (544, 295, 1104, 991), 22),
    ("vkb-stecs-stem.png", "vkb-stecs-stem-dark.png", (580, 437, 1077, 857), 18),
    ("vkb-stecs-atem.png", "vkb-stecs-atem-dark.png", (560, 548, 1082, 793), 18),
    ("vkb-gnx-thq.png", "vkb-gnx-thq-dark.png", (544, 395, 1104, 898), 18),
    ("vkb-gnx-sem.png", "vkb-gnx-sem-dark.png", (542, 369, 1106, 864), 18),
    ("vkb-gnx-fsm-ga.png", "vkb-gnx-fsm-ga-dark.png", (544, 496, 1106, 934), 18),
    ("vkb-gnx-thq-ww2.png", "vkb-gnx-thq-ww2-dark.png", [(89, 176, 423, 665), (544, 395, 1106, 898)], 18),
    ("vkb-gladiator-f14.png", "vkb-gladiator-f14-dark.png", (558, 286, 1092, 958), 22),
    ("vkb-gunfighter-f14.png", "vkb-gunfighter-f14-dark.png", (558, 286, 1092, 958), 22),
    ("vkb-gladiator-kg12.png", "vkb-gladiator-kg12-dark.png", (558, 286, 1092, 958), 22),
    ("vkb-gunfighter-kg12.png", "vkb-gunfighter-kg12-dark.png", (558, 286, 1092, 958), 22),
    ("vkb-stecs-stg-lh.png", "vkb-stecs-stg-lh-dark.png", (582, 353, 1060, 990), 18),
)

BG = (13, 19, 32)       # #0d1320
ROW_ALT = (19, 28, 46)  # #131c2e
HDR_BG = (27, 39, 61)   # #1b273d
FG = (230, 237, 246)    # #e6edf6
DIM = (140, 155, 176)   # #8c9bb0
MID = (148, 163, 184)   # #94a3b8
CORAL = (248, 113, 113) # #f87171
CYAN = (56, 189, 248)   # #38bdf8
MATTE_WHITE = (223, 230, 240)  # #dfe6f0
CARD_BORDER = (43, 59, 84)     # #2b3b54


def _lerp_rgb(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
    return (
        int(round(a[0] + (b[0] - a[0]) * t)),
        int(round(a[1] + (b[1] - a[1]) * t)),
        int(round(a[2] + (b[2] - a[2]) * t)),
    )


def _build_neutral_lut() -> list[tuple[int, int, int]]:
    lut: list[tuple[int, int, int]] = []
    for luma in range(256):
        if luma >= 248:
            lut.append(BG)
        elif luma >= 220:
            lut.append(ROW_ALT)
        elif luma >= 185:
            lut.append(HDR_BG)
        elif luma >= 140:
            lut.append(_lerp_rgb(MID, HDR_BG, (luma - 140) / 45.0))
        else:
            lut.append(_lerp_rgb(FG, DIM, luma / 140.0))
    return lut


NEUTRAL_LUT = _build_neutral_lut()


def make_dark(src_path: pathlib.Path, dst_path: pathlib.Path,
              box, radius: int) -> None:
    src = Image.open(src_path).convert("RGB")
    w, h = src.size
    boxes = box if isinstance(box, list) else [box]

    # Build rounded spotlight mask for the center hardware photo(s)
    mask = Image.new("L", (w, h), 0)
    mdraw = ImageDraw.Draw(mask)
    for b in boxes:
        mdraw.rounded_rectangle(b, radius=radius, fill=255)

    dark_img = Image.new("RGB", (w, h))
    card_img = Image.new("RGB", (w, h))

    src_data = src.get_flattened_data() if hasattr(src, "get_flattened_data") else src.getdata()
    dark_out = []
    card_out = []
    lut = NEUTRAL_LUT

    for r, g, b in src_data:
        mx = r if r >= g and r >= b else (g if g >= b else b)
        mn = r if r <= g and r <= b else (g if g <= b else b)
        chroma = mx - mn
        luma = (r * 77 + g * 150 + b * 29) >> 8

        # 1. Center card: preserve natural hardware colors, soften glare on pure white
        if luma > 220 and chroma < 18:
            t = (luma - 220) / 35.0
            card_out.append(_lerp_rgb((r, g, b), MATTE_WHITE, t))
        else:
            card_out.append((r, g, b))

        # 2. Outer dark theme: preserve red leader lines and blue links, remap neutrals
        if r - (g if g > b else b) > 25:
            t = min(1.0, (r - (g if g > b else b)) / 180.0)
            dark_out.append(_lerp_rgb(BG, CORAL, t))
        elif b - (r if r > g else g) > 15 and b > r + 20:
            t = min(1.0, (b - r) / 140.0)
            dark_out.append(_lerp_rgb(BG, CYAN, t))
        else:
            dark_out.append(lut[luma])

    dark_img.putdata(dark_out)
    card_img.putdata(card_out)

    combined = Image.composite(card_img, dark_img, mask)
    cdraw = ImageDraw.Draw(combined)
    for b in boxes:
        cdraw.rounded_rectangle(b, radius=radius, outline=CARD_BORDER, width=2)
    combined.save(dst_path, optimize=True)
    print(f"wrote {dst_path.name} ({w}x{h})")


def main() -> int:
    import sys
    only = set(sys.argv[1:])
    for src_name, dst_name, box, radius in SPECS:
        if only and dst_name not in only and src_name not in only:
            continue
        make_dark(ROOT / src_name, ROOT / dst_name, box, radius)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
