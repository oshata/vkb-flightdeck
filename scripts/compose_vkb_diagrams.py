#!/usr/bin/env python3
"""Compose VKB-style 1650x1275 light PNG diagrams and overlay box JSON
for VKB F-14 Combat Edition and WWII Combat Edition (KG12) grips
on Gladiator EVO and Gunfighter Mk.III/IV bases.

Product WebP photos are downloaded to a temporary directory and never saved to git.
"""
from __future__ import annotations

import io
import json
import pathlib
import urllib.request

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
BOXES_OUT = ROOT / "vkb-diagram-boxes.json"

W, H = 1650, 1275
HDR_BG = (188, 188, 188)
ROW_BG = (229, 229, 229)
WHITE = (255, 255, 255)
BLACK = (17, 17, 17)
MUTED = (70, 80, 95)
RED = (217, 38, 38)

FONT_BOLD = "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Regular.ttf"

CARD_BOX = (558, 286, 1092, 958)

MODELS = {
    "gladiator-f14": {
        "title": "VKB Gladiator EVO F-14 Combat",
        "subtitle": "F-14 Tomcat Combat Grip + Gladiator EVO Base",
        "photo_url": "https://cdn.shopify.com/s/files/1/0808/7827/2731/files/GNE_F-14_02.webp?v=1769353848",
        "left": [
            ("Trim Hat (4-Way + Push)", [
                ("A1_A", "O"), ("A1_B", "^"), ("A1_C", "v"), ("A1_D", "<"), ("A1_E", ">"),
            ]),
            ("Weapon Selector & Grip", [
                ("WPN_OFF", "OFF"), ("WPN_GUN", "GUN"), ("WPN_SW", "SW"), ("WPN_SP", "SP"), ("WPN_PUSH", "O"),
            ]),
            ("Base Buttons & Switch", [
                ("BASE_B", "F1"), ("BASE_A", "F2"), ("BASE_C", "F3"), ("SW1_A", "^"), ("SW1_B", "v"),
            ]),
        ],
        "right": [
            ("Main Trigger (Dual-Stage)", [
                ("MT_A", "1"), ("MT_B", "2"),
            ]),
            ("Grip Switches & Paddle", [
                ("WPN_REL", "REL"), ("DLC_PUSH", "DLC"), ("PADDLE", "PDL"), ("NWS", "NWS"), ("STEP", "STP"),
            ]),
            ("Encoder (Base Right)", [
                ("EN1_A", "^"), ("EN1_B", "v"),
            ]),
        ],
        "axes": [
            ("AX_X", "Roll (X)"),
            ("AX_Y", "Pitch (Y)"),
            ("AX_TWIST", "Z-Twist"),
            ("AX_DLC", "DLC Wheel"),
            ("AX_THROTTLE", "Base Thr"),
        ],
    },
    "gunfighter-f14": {
        "title": "VKB Gunfighter F-14 Combat",
        "subtitle": "F-14 Tomcat Combat Grip + Gunfighter Mk.III / Mk.IV",
        "photo_url": "https://cdn.shopify.com/s/files/1/0808/7827/2731/files/GF_MKIV_F-14_1200_03.webp?v=1769357878",
        "left": [
            ("Trim Hat (4-Way + Push)", [
                ("A1_A", "O"), ("A1_B", "^"), ("A1_C", "v"), ("A1_D", "<"), ("A1_E", ">"),
            ]),
            ("Weapon Selector", [
                ("WPN_OFF", "OFF"), ("WPN_GUN", "GUN"), ("WPN_SW", "SW"), ("WPN_SP", "SP"), ("WPN_PUSH", "O"),
            ]),
        ],
        "right": [
            ("Main Trigger (Dual-Stage)", [
                ("MT_A", "1"), ("MT_B", "2"),
            ]),
            ("Grip Switches & Paddle", [
                ("WPN_REL", "REL"), ("DLC_PUSH", "DLC"), ("PADDLE", "PDL"), ("NWS", "NWS"), ("STEP", "STP"),
            ]),
        ],
        "axes": [
            ("AX_X", "Roll (X)"),
            ("AX_Y", "Pitch (Y)"),
            ("AX_TWIST", "Twist (Z)"),
            ("AX_DLC", "DLC Wheel"),
        ],
    },
    "gladiator-kg12": {
        "title": "VKB Gladiator EVO WWII Combat",
        "subtitle": "KG12 (Gen.2) WWII Grip + Gladiator EVO Base",
        "photo_url": "https://cdn.shopify.com/s/files/1/0808/7827/2731/files/GNE_SCG-KG12_02.webp?v=1769353753",
        "left": [
            ("8-Way Hat Switch", [
                ("A1_A", "O"), ("A1_B", "^"), ("A1_C", "v"), ("A1_D", "<"), ("A1_E", ">"),
            ]),
            ("Base Buttons & Switch", [
                ("BASE_B", "F1"), ("BASE_A", "F2"), ("BASE_C", "F3"), ("SW1_A", "^"), ("SW1_B", "v"),
            ]),
        ],
        "right": [
            ("Folding Trigger", [
                ("KG_TRIG", "1"), ("KG_SAFE", "SF"),
            ]),
            ("KG12 Grip Buttons", [
                ("KG_BOMB", "BMB"), ("KG_SIDE", "SD"), ("KG_PINKY", "PK"),
            ]),
            ("Encoder (Base Right)", [
                ("EN1_A", "^"), ("EN1_B", "v"),
            ]),
        ],
        "axes": [
            ("AX_X", "Roll (X)"),
            ("AX_Y", "Pitch (Y)"),
            ("AX_TWIST", "Z-Twist"),
            ("AX_THROTTLE", "Base Thr"),
        ],
    },
    "gunfighter-kg12": {
        "title": "VKB Gunfighter WWII Combat",
        "subtitle": "KG12 (Gen.2) WWII Grip + Gunfighter Mk.III / Mk.IV",
        "photo_url": "https://cdn.shopify.com/s/files/1/0808/7827/2731/files/GF_MKIV_KG12_1200_03.webp?v=1769357781",
        "left": [
            ("8-Way Hat Switch", [
                ("A1_A", "O"), ("A1_B", "^"), ("A1_C", "v"), ("A1_D", "<"), ("A1_E", ">"),
            ]),
        ],
        "right": [
            ("Folding Trigger", [
                ("KG_TRIG", "1"), ("KG_SAFE", "SF"),
            ]),
            ("KG12 Grip Buttons", [
                ("KG_BOMB", "BMB"), ("KG_SIDE", "SD"), ("KG_PINKY", "PK"),
            ]),
        ],
        "axes": [
            ("AX_X", "Roll (X)"),
            ("AX_Y", "Pitch (Y)"),
            ("AX_TWIST", "Twist (Z)"),
        ],
    },
}


def _font(path: str, size: int):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def _trim_and_fit(raw_bytes: bytes, box: tuple[int, int, int, int]) -> Image.Image:
    im = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
    bg = Image.new("RGB", im.size, WHITE)
    bg.paste(im, mask=im.split()[3])
    w, h = bg.size
    px = bg.load()
    x0, y0, x1, y1 = w, h, 0, 0
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if r < 245 or g < 245 or b < 245:
                if x < x0: x0 = x
                if x > x1: x1 = x
                if y < y0: y0 = y
                if y > y1: y1 = y
    if x1 > x0 and y1 > y0:
        bg = bg.crop((max(0, x0 - 4), max(0, y0 - 4), min(w, x1 + 4), min(h, y1 + 4)))

    bw = (box[2] - box[0]) - 28
    bh = (box[3] - box[1]) - 28
    scale = min(bw / bg.width, bh / bg.height)
    nw, nh = max(1, int(round(bg.width * scale))), max(1, int(round(bg.height * scale)))
    return bg.resize((nw, nh), Image.Resampling.LANCZOS)


def _draw_table_group(
    draw: ImageDraw.ImageDraw,
    x0: int,
    x1: int,
    y_top: int,
    title: str,
    rows: list[tuple[str, str]],
    f_hdr,
    f_lbl,
    side: str,
    out_boxes: list[list],
) -> int:
    hdr_h = 34
    row_h = 33
    gap = 2
    lbl_w = 48

    draw.rectangle((x0, y_top, x1, y_top + hdr_h), fill=HDR_BG)
    tb = draw.textbbox((0, 0), title, font=f_hdr)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    draw.text((x0 + (x1 - x0 - tw) // 2, y_top + (hdr_h - th) // 2 - 2), title, fill=BLACK, font=f_hdr)

    cy = y_top + hdr_h + gap
    badge_w = 45
    sel_x = x0 + lbl_w + badge_w + 4
    sel_w = x1 - sel_x - 2
    bx = x0 + lbl_w + 2

    # Red leader line from table edge cleanly into hardware card edge
    line_y = y_top + hdr_h // 2
    if side == "left":
        draw.line((x1, line_y, CARD_BOX[0] + 4, line_y), fill=RED, width=2)
    else:
        draw.line((CARD_BOX[2] - 4, line_y, x0, line_y), fill=RED, width=2)

    for slot_id, badge_lbl in rows:
        draw.rectangle((x0, cy, x0 + lbl_w, cy + row_h), fill=HDR_BG)
        draw.rectangle((x0 + lbl_w + 2, cy, x1, cy + row_h), fill=ROW_BG)
        lb = draw.textbbox((0, 0), badge_lbl, font=f_lbl)
        lw, lh = lb[2] - lb[0], lb[3] - lb[1]
        draw.text((x0 + (lbl_w - lw) // 2, cy + (row_h - lh) // 2 - 2), badge_lbl, fill=BLACK, font=f_lbl)

        out_boxes.append([
            slot_id,
            round((sel_x / W) * 100.0, 2),
            round((cy / H) * 100.0, 2),
            round((sel_w / W) * 100.0, 2),
            round((row_h / H) * 100.0, 2),
            round((bx / W) * 100.0, 2),
            round((badge_w / W) * 100.0, 2),
        ])
        cy += row_h + gap

    return cy + 28


def _draw_axes_group(
    draw: ImageDraw.ImageDraw,
    rows: list[tuple[str, str]],
    f_hdr,
    f_lbl,
    out_boxes: list[list],
) -> None:
    x0, x1 = 588, 1062
    hdr_h = 34
    row_h = 33
    gap = 2
    lbl_w = 104
    total_h = hdr_h + gap + len(rows) * (row_h + gap)
    y_top = 1208 - total_h

    draw.rectangle((x0, y_top, x1, y_top + hdr_h), fill=HDR_BG)
    title = "Axes"
    tb = draw.textbbox((0, 0), title, font=f_hdr)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    draw.text((x0 + (x1 - x0 - tw) // 2, y_top + (hdr_h - th) // 2 - 2), title, fill=BLACK, font=f_hdr)

    cy = y_top + hdr_h + gap
    sel_x = x0 + lbl_w + 2
    sel_w = x1 - sel_x - 2
    for slot_id, lbl in rows:
        draw.rectangle((x0, cy, x0 + lbl_w, cy + row_h), fill=HDR_BG)
        draw.rectangle((sel_x, cy, x1, cy + row_h), fill=ROW_BG)
        lb = draw.textbbox((0, 0), lbl, font=f_lbl)
        lw, lh = lb[2] - lb[0], lb[3] - lb[1]
        draw.text((x0 + (lbl_w - lw) // 2, cy + (row_h - lh) // 2 - 2), lbl, fill=BLACK, font=f_lbl)
        out_boxes.append([
            slot_id,
            round((sel_x / W) * 100.0, 2),
            round((cy / H) * 100.0, 2),
            round((sel_w / W) * 100.0, 2),
            round((row_h / H) * 100.0, 2),
            None,
            0,
        ])
        cy += row_h + gap


def main() -> int:
    f_title = _font(FONT_BOLD, 56)
    f_sub = _font(FONT_BOLD, 20)
    f_hdr = _font(FONT_BOLD, 20)
    f_lbl = _font(FONT_BOLD, 17)

    existing = json.loads(BOXES_OUT.read_text(encoding="utf-8")) if BOXES_OUT.exists() else {}

    for key, spec in MODELS.items():
        req = urllib.request.Request(spec["photo_url"], headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=20).read()
        photo = _trim_and_fit(raw, CARD_BOX)

        canvas = Image.new("RGB", (W, H), WHITE)
        px = CARD_BOX[0] + (CARD_BOX[2] - CARD_BOX[0] - photo.width) // 2
        py = CARD_BOX[1] + (CARD_BOX[3] - CARD_BOX[1] - photo.height) // 2
        canvas.paste(photo, (px, py))

        draw = ImageDraw.Draw(canvas)
        draw.text((76, 62), spec["title"], fill=BLACK, font=f_title)
        draw.text((78, 134), spec["subtitle"], fill=MUTED, font=f_sub)

        boxes: list[list] = []
        y_left = 200
        for g_title, g_rows in spec["left"]:
            y_left = _draw_table_group(draw, 76, 538, y_left, g_title, g_rows, f_hdr, f_lbl, "left", boxes)

        y_right = 200
        for g_title, g_rows in spec["right"]:
            y_right = _draw_table_group(draw, 1112, 1574, y_right, g_title, g_rows, f_hdr, f_lbl, "right", boxes)

        _draw_axes_group(draw, spec["axes"], f_hdr, f_lbl, boxes)

        out_png = ROOT / f"vkb-{key}.png"
        canvas.save(out_png, optimize=True)
        existing[key] = boxes
        print(f"composed {out_png.name} ({W}x{H}), slots={len(boxes)}")

    BOXES_OUT.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8")
    print(f"Updated {BOXES_OUT.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
