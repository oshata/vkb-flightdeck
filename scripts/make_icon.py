#!/usr/bin/env python3
"""Generate VKB FlightDeck 256x256 PNG and SVG application icons."""
from __future__ import annotations

import pathlib
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"


def build_icons() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)

    # 1. Clean scalable SVG
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#111a2b"/>
      <stop offset="100%" stop-color="#0a0f18"/>
    </linearGradient>
    <linearGradient id="wing" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="100%" stop-color="#0284c7"/>
    </linearGradient>
  </defs>
  <rect x="12" y="12" width="232" height="232" rx="48" fill="url(#bg)" stroke="#26354d" stroke-width="6"/>
  <circle cx="128" cy="128" r="82" fill="none" stroke="#1e293b" stroke-width="4"/>
  <circle cx="128" cy="128" r="64" fill="none" stroke="#38bdf8" stroke-width="4" stroke-dasharray="28 16"/>
  <line x1="128" y1="28" x2="128" y2="56" stroke="#38bdf8" stroke-width="5" stroke-linecap="round"/>
  <line x1="128" y1="200" x2="128" y2="228" stroke="#38bdf8" stroke-width="5" stroke-linecap="round"/>
  <line x1="28" y1="128" x2="56" y2="128" stroke="#38bdf8" stroke-width="5" stroke-linecap="round"/>
  <line x1="200" y1="128" x2="228" y2="128" stroke="#38bdf8" stroke-width="5" stroke-linecap="round"/>
  <path d="M128 64 L168 158 L128 140 L88 158 Z" fill="url(#wing)" stroke="#e0f2fe" stroke-width="3" stroke-linejoin="round"/>
  <circle cx="128" cy="128" r="10" fill="#fde047"/>
</svg>
"""
    (ASSETS / "vkb-flightdeck.svg").write_text(svg, encoding="utf-8")

    # 2. Anti-aliased 256x256 PNG (rendered 4x supersampled)
    S = 1024
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    d.rounded_rectangle((48, 48, S - 48, S - 48), radius=192, fill=(10, 15, 24, 255), outline=(38, 53, 77, 255), width=24)
    d.ellipse((184, 184, S - 184, S - 184), outline=(30, 41, 59, 255), width=14)
    for start in (18, 108, 198, 288):
        d.arc((256, 256, S - 256, S - 256), start=start, end=start + 54, fill=(56, 189, 248, 255), width=16)

    # Reticle ticks
    d.line((512, 112, 512, 224), fill=(56, 189, 248, 255), width=20)
    d.line((512, 800, 512, 912), fill=(56, 189, 248, 255), width=20)
    d.line((112, 512, 224, 512), fill=(56, 189, 248, 255), width=20)
    d.line((800, 512, 912, 512), fill=(56, 189, 248, 255), width=20)

    # Stylized delta jet / HUD chevron
    jet = [(512, 256), (672, 632), (512, 560), (352, 632)]
    d.polygon(jet, fill=(56, 189, 248, 255), outline=(224, 242, 254, 255), width=12)
    d.ellipse((472, 472, 552, 552), fill=(253, 224, 71, 255))

    png = im.resize((256, 256), Image.Resampling.LANCZOS)
    png_path = ASSETS / "vkb-flightdeck.png"
    png.save(png_path, optimize=True)
    print(f"wrote {png_path} and {ASSETS / 'vkb-flightdeck.svg'}")


if __name__ == "__main__":
    build_icons()
