#!/usr/bin/env python3
"""لقطاتُ المتجر بشروط Play (1080×1920 · RGB بلا قناة شفافية) — يلزمها Pillow (`pip install pillow`).

  python scripts/store_shots.py en    يبني store_assets/screenshots_en/ من لقطات qa/screenshots/*_en.png
  python scripts/store_shots.py rgb   يعيد كتابةَ كلّ لقطةٍ بشفافية في المجلّدين RGB (احتياطٌ؛ StoreShotsTest يكتب RGB)

لقطاتُ qa بأبعاد 822×1782 (نسبةٌ 2.17 يرفضها Play)، فتُصغَّر على الارتفاع 1920 وتُحشى جانباها بلون
خلفيتها نفسِه (ركنُها الأعلى) — لا قصَّ ولا مطّ، فلا يضيع شيءٌ من الشاشة. والشفافيةُ تُرفض إن لم تكن معتمةً كلُّها.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "qa/screenshots"
STORE = ROOT / "store_assets"
SIZE = (1080, 1920)
# المقابلُ الإنجليزيُّ لكلّ لقطةٍ عربية في store_assets/screenshots، بالترتيب نفسِه
EN = {"01-reference": "reference_en", "02-masala": "masala_en", "03-lab": "lab_en",
      "04-level-map": "level_map_en", "05-settings": "settings_en", "06-onboarding": "onboarding_en"}


def opaque(im: Image.Image, name: str) -> Image.Image:
    if im.mode in ("RGBA", "LA") or "transparency" in im.info:
        im = im.convert("RGBA")
        if im.getextrema()[3][0] < 255:
            raise SystemExit(f"⛔ {name}: فيها شفافيةٌ حقيقية، فالتسطيحُ يغيّرها")
    return im.convert("RGB")


def fit(im: Image.Image) -> Image.Image:
    w, h = im.size
    scale = min(SIZE[0] / w, SIZE[1] / h)
    small = im.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", SIZE, im.getpixel((0, 0)))
    canvas.paste(small, ((SIZE[0] - small.width) // 2, (SIZE[1] - small.height) // 2))
    return canvas


def build_en() -> None:
    out = STORE / "screenshots_en"
    out.mkdir(exist_ok=True)
    for dst, src in EN.items():
        im = opaque(Image.open(QA / f"{src}.png"), src)
        if im.size != SIZE:
            im = fit(im)
        im.save(out / f"{dst}.png", optimize=True)
        print(f"✓ {dst}.png ← {src}.png")


def flatten() -> None:
    for folder in ("screenshots", "screenshots_en"):
        for f in sorted((STORE / folder).glob("*.png")):
            im = Image.open(f)
            if im.mode != "RGB":
                opaque(im, f.name).save(f, optimize=True)
                print(f"✓ {folder}/{f.name}: صار RGB (كان {im.mode})")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "en":
        build_en()
    elif cmd == "rgb":
        flatten()
    else:
        raise SystemExit(__doc__)
