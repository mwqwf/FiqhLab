"""مولّد أصول المتجر المصوَّرة (M7.4) — حتميّ بلا شبكة.

يُخرج إلى `store_assets/`:
  icon_512.png            أيقونة المتجر 512×512
  feature_1024x500.png    صورة الغلاف
  ic_launcher_*.png       أيقونة التطبيق لكل كثافة (mipmap)

القواعد (docs/STORE_LISTING.md):
  • رمزٌ مجرّد (ميزانٌ فوق سطر) بلا نصٍّ عربيٍّ صغيرٍ لا يُقرأ داخل الأيقونة.
  • الغلاف يحمل الاسم + «كل قول بموضعه».
  • لا شبكة: الخطوط من النظام، والرسم بـPillow وحدها.

التشغيل:  python scripts/gen_store_assets.py
"""

from __future__ import annotations

import os
import sys

from PIL import Image, ImageDraw, ImageFont

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
except ImportError:  # pragma: no cover - بيئة بلا المكتبتين
    arabic_reshaper = None
    get_display = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "store_assets")

INK = (18, 49, 46)          # خلفية داكنة هادئة
INK_DEEP = (10, 31, 29)
GOLD = (200, 162, 73)       # الرمز
PAPER = (244, 239, 228)     # النص
MUTED = (150, 173, 168)

SS = 4  # تكبير ثم تصغير لحواف ناعمة


def _font(names: list[str], size: int) -> ImageFont.FreeTypeFont:
    for name in names:
        for base in (r"C:\Windows\Fonts", "/usr/share/fonts/truetype/dejavu"):
            path = os.path.join(base, name)
            if os.path.exists(path):
                return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def ar(text: str) -> str:
    """تشكيل العربية للرسم النقطيّ (وصلُ الحروف واتجاهُ السطر)."""
    if arabic_reshaper is None:
        return text
    return get_display(arabic_reshaper.reshape(text))


def _balance(d: ImageDraw.ImageDraw, cx: int, cy: int, unit: float, color) -> None:
    """ميزانٌ مجرّد فوق سطر — رمزُ «الأقوال توزن، وكلٌّ يرجع إلى سطره»."""
    w = max(2, int(unit * 0.085))          # سُمك الخطوط
    beam = unit * 1.55                      # عرض العارضة
    drop = unit * 0.62                      # ارتفاع حبال الكفّتين
    pan = unit * 0.52                       # نصف عرض الكفّة

    # العمود ينزل حتى سطر المصدر: الميزانُ قائمٌ على السطر لا على قاعدةٍ مبهمة
    d.line([(cx, cy - unit * 0.95), (cx, cy + unit * 1.1)], fill=color, width=w)
    # العارضة
    top = cy - unit * 0.95
    d.line([(cx - beam / 2, top), (cx + beam / 2, top)], fill=color, width=w)
    # الكفّتان
    for sx in (-1, 1):
        x = cx + sx * beam / 2
        d.line([(x, top), (x, top + drop)], fill=color, width=w)
        d.arc([x - pan, top + drop - pan * 0.75, x + pan, top + drop + pan * 0.9],
              start=0, end=180, fill=color, width=w)
    # سطرا المصدر تحت الميزان: السطر الذي يرجع إليه كل قول
    y = cy + unit * 1.1
    d.line([(cx - beam / 2, y), (cx + beam / 2, y)], fill=color, width=w)
    d.line([(cx - beam / 2, y + unit * 0.34), (cx + unit * 0.05, y + unit * 0.34)],
           fill=color, width=w)


def icon(size: int, bleed: bool = True) -> Image.Image:
    s = size * SS
    img = Image.new("RGB", (s, s), INK)
    d = ImageDraw.Draw(img)
    # تدرّجٌ قطريّ خفيف يمنع التسطّح
    for i in range(s):
        t = i / s
        c = tuple(int(INK[k] + (INK_DEEP[k] - INK[k]) * t) for k in range(3))
        d.line([(0, i), (s, i)], fill=c)
    if not bleed:  # نسخةُ mipmap: هامشٌ آمنٌ للقصّ الدائريّ
        pass
    _balance(d, s // 2, int(s * 0.47), unit=s * 0.2, color=GOLD)
    return img.resize((size, size), Image.LANCZOS)


def feature(width: int = 1024, height: int = 500) -> Image.Image:
    w, h = width * SS, height * SS
    img = Image.new("RGB", (w, h), INK)
    d = ImageDraw.Draw(img)
    for i in range(h):
        t = i / h
        c = tuple(int(INK[k] + (INK_DEEP[k] - INK[k]) * t) for k in range(3))
        d.line([(0, i), (w, i)], fill=c)

    # الرمز على اليمين (الاتجاه عربيّ)
    _balance(d, int(w * 0.80), int(h * 0.46), unit=h * 0.19, color=GOLD)

    f_name = _font(["arialbd.ttf", "DejaVuSans-Bold.ttf"], int(h * 0.17))
    f_tag = _font(["arial.ttf", "DejaVuSans.ttf"], int(h * 0.095))

    x = int(w * 0.62)
    name = ar("لباب العلم")
    nb = d.textbbox((0, 0), name, font=f_name)
    d.text((x - (nb[2] - nb[0]), int(h * 0.30)), name, font=f_name, fill=PAPER)

    tag = ar("كل قول بموضعه")
    tb = d.textbbox((0, 0), tag, font=f_tag)
    d.text((x - (tb[2] - tb[0]), int(h * 0.53)), tag, font=f_tag, fill=GOLD)

    sub = ar("مرجع فقهي مقارن ومختبر تدريب — يعمل بلا إنترنت")
    size = int(h * 0.062)
    f_sub = _font(["arial.ttf", "DejaVuSans.ttf"], size)
    sb = d.textbbox((0, 0), sub, font=f_sub)
    while sb[2] - sb[0] > x - int(w * 0.04) and size > 12:   # خطٌّ أعرض من Arial يُصغَّر ولا يُقصّ
        size -= 1
        f_sub = _font(["arial.ttf", "DejaVuSans.ttf"], size)
        sb = d.textbbox((0, 0), sub, font=f_sub)
    d.text((x - (sb[2] - sb[0]), int(h * 0.70)), sub, font=f_sub, fill=MUTED)

    return img.resize((width, height), Image.LANCZOS)


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    icon(512).save(os.path.join(OUT, "icon_512.png"))
    feature().save(os.path.join(OUT, "feature_1024x500.png"))
    # أيقونة التطبيق لكل كثافة
    for dens, px in (("mdpi", 48), ("hdpi", 72), ("xhdpi", 96),
                     ("xxhdpi", 144), ("xxxhdpi", 192)):
        path = os.path.join(ROOT, "app", "src", "main", "res", f"mipmap-{dens}")
        os.makedirs(path, exist_ok=True)
        icon(px).save(os.path.join(path, "ic_launcher.png"))
    print(f"أصول المتجر في {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
