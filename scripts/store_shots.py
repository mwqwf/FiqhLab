#!/usr/bin/env python3
"""احتياطُ لقطات المتجر: يعيد كتابةَ كلّ لقطةٍ فيها قناةُ شفافية RGB بلا فقد — يلزمه Pillow (`pip install pillow`).

  python scripts/store_shots.py rgb   على store_assets/screenshots وstore_assets/screenshots_en

اللقطاتُ نفسُها يصنعها `StoreShotsTest` (العربيةُ والإنجليزيةُ من الحزمة المشحونة faraid) ويكتبها RGB:
  FIQHLAB_RECORD=1 ./gradlew :app:testDebugUnitTest --tests app.fiqhlab.StoreShotsTest
⛔ لا تُصنع لقطةُ متجرٍ من qa/screenshots: تلك من حزمة dev، وPlay لا يُعرض فيه ما لا يُشحن.
والشفافيةُ تُرفض إن لم تكن معتمةً كلُّها، فالتسطيحُ لا يغيّر بكسلاً.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

STORE = Path(__file__).resolve().parents[1] / "store_assets"


def opaque(im: Image.Image, name: str) -> Image.Image:
    if im.mode in ("RGBA", "LA") or "transparency" in im.info:
        im = im.convert("RGBA")
        if im.getextrema()[3][0] < 255:
            raise SystemExit(f"⛔ {name}: فيها شفافيةٌ حقيقية، فالتسطيحُ يغيّرها")
    return im.convert("RGB")


def flatten() -> None:
    for folder in ("screenshots", "screenshots_en"):
        for f in sorted((STORE / folder).glob("*.png")):
            im = Image.open(f)
            if im.mode != "RGB":
                opaque(im, f.name).save(f, optimize=True)
                print(f"✓ {folder}/{f.name}: صار RGB (كان {im.mode})")


if __name__ == "__main__":
    if sys.argv[1:] != ["rgb"]:
        raise SystemExit(__doc__)
    flatten()
