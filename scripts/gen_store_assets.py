"""تصدير الشعار الذي اعتمده المالك في 2026-10-04، بلا إعادة رسم أو كتابة.

التشغيل: python scripts/gen_store_assets.py
المصدر الأصلي محفوظ في store_assets/branding/lubab-approved.png.
تُولَّد الأيقونات العادية والمتكيّفة والأحادية وغلاف المتجر من المصدر نفسه.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageMath

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "store_assets"
BRAND = OUT / "branding"
SOURCE = BRAND / "lubab-approved.png"
SOURCE_SHA256 = "78d65d868e928a0442263a9e987be58e675b7bc2eb40d3b5ee1279c44cb7b7c9"
BACKGROUND = (16, 53, 50)
DENSITIES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}


def foreground() -> Image.Image:
    """فصل خلفية التصدير فقط؛ يُحفظ شكل الشعار وتدرّج حوافه من المصدر المعتمد."""
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise SystemExit("المصدر لا يطابق الشعار المعتمد؛ لا تُصدّر أصولاً من صورة بديلة.")
    image = Image.open(SOURCE).convert("RGB")
    red, green, blue = image.split()
    # نسبة الأزرق إلى الأحمر تميّز العاجي من الذهبي، بما فيه الحواف الممزوجة بالخلفية.
    ivory = ImageMath.lambda_eval(lambda a: a["convert"](((a["b"] - 50) * 2 > (a["r"] - 16)) * 255, "L"), b=blue, r=red)
    alpha_gold = red.point(lambda v: min(255, max(0, round((v - 16) * 255 / 202))))
    alpha_ivory = red.point(lambda v: min(255, max(0, round((v - 16) * 255 / 233))))
    alpha = Image.composite(alpha_ivory, alpha_gold, ivory)
    alpha = ImageChops.multiply(alpha, red.point(lambda v: 255 if v > 42 else 0))
    channels = []
    for channel, bg in zip((red, green, blue), BACKGROUND):
        channels.append(ImageMath.lambda_eval(
            lambda a: a["convert"]((a["c"] * 255 - (255 - a["a"]) * bg) / (a["a"] + (a["a"] == 0)), "L"),
            c=channel, a=alpha))
    return Image.merge("RGBA", (*channels, alpha))


def icon(size: int, mark: Image.Image, *, adaptive: bool = False) -> Image.Image:
    """66dp الدائرة الآمنة للأيقونة المتكيّفة؛ الطبقة كاملة 108dp."""
    layer = Image.new("RGBA", (size, size))
    extent = round(size * (0.60 if adaptive else 0.85))
    resized = mark.resize((extent, extent), Image.Resampling.LANCZOS)
    layer.alpha_composite(resized, ((size - extent) // 2, (size - extent) // 2))
    if adaptive:
        return layer
    canvas = Image.new("RGBA", (size, size), (*BACKGROUND, 255))
    canvas.alpha_composite(layer)
    return canvas


def feature(mark: Image.Image) -> Image.Image:
    """غلاف واحد بلا كتابة، صالح لكل لغة، بشروط Play: 1024×500 وRGB."""
    canvas = Image.new("RGBA", (1024, 500), (*BACKGROUND, 255))
    symbol = mark.crop(mark.getbbox())
    symbol.thumbnail((390, 390), Image.Resampling.LANCZOS)
    canvas.alpha_composite(symbol, ((1024 - symbol.width) // 2, (500 - symbol.height) // 2))
    return canvas.convert("RGB")


def main() -> int:
    BRAND.mkdir(parents=True, exist_ok=True)
    mark = foreground()
    mark.save(BRAND / "lubab-foreground.png", optimize=True)
    icon(1024, mark).save(BRAND / "lubab-icon-1024.png", optimize=True)
    store_icon = icon(512, mark)
    store_icon.convert("RGB").save(OUT / "icon_512.png", optimize=True)
    store_icon.save(OUT / "icon_512_rgba.png", optimize=True)
    feature(mark).save(OUT / "feature_1024x500.png", optimize=True)
    for density, size in DENSITIES.items():
        folder = ROOT / "app/src/main/res" / f"mipmap-{density}"
        folder.mkdir(parents=True, exist_ok=True)
        icon(size, mark).save(folder / "ic_launcher.png", optimize=True)
    drawable = ROOT / "app/src/main/res/drawable-nodpi"
    drawable.mkdir(parents=True, exist_ok=True)
    adaptive = icon(432, mark, adaptive=True)
    adaptive.save(drawable / "lubab_logo.png", optimize=True)
    mono = Image.new("RGBA", adaptive.size, (255, 255, 255, 0))
    mono.putalpha(adaptive.getchannel("A"))
    mono.save(drawable / "lubab_logo_monochrome.png", optimize=True)
    langs = sorted(p.stem for p in (ROOT / "ops/play/listings").glob("*.json"))
    manifest = {
        "approved_at": "2026-10-04", "source": SOURCE.name,
        "source_sha256": SOURCE_SHA256,
        "icon": {"file": "icon_512_rgba.png", "width": 512, "height": 512, "mode": "RGBA"},
        "feature": {"file": "feature_1024x500.png", "width": 1024, "height": 500, "mode": "RGB"},
        "launcher_sizes": DENSITIES,
        "adaptive": {"size": 432, "viewport_dp": 108, "safe_circle_dp": 66},
        "locales": {lang: {"icon": "icon_512_rgba.png", "feature": "feature_1024x500.png"} for lang in langs},
    }
    (BRAND / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"تصدير الشعار المعتمد: خمس كثافات وطبقتان متكيّفتان وأصول {len(langs)} لغة.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
