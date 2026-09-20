"""مسحُ طبعةٍ مقروءة واقتراحُ سطرها في `books.json` (نصفُ M2.7 الحتميّ).

**أين الصعوبة في إدخال كتابٍ جديد؟** لا في القراءة بل في **ثلاثة أرقامٍ يخطئها الإنسانُ بسهولة**:
إزاحةُ الترقيم بين ورقة المصوَّرة والصفحة المطبوعة، وتخطيطُ الصفحة (أكتابان في صفحةٍ واحدة؟)،
ومدى أوراق الباب. وكلُّها **مستنبَطةٌ من نصٍّ نملكه** — فلا تحتاج نموذجاً ولا شبكة.

وما يحتاج نموذجاً وشبكةً (صفحةُ العنوان، وقراءةُ الفهرس لتعيين الباب ابتداءً) يبقى للمسار الذي
يملكهما؛ وهذه الأداةُ تعمل على **ما قُرئ فعلاً** وتقول ما تعرفه وتسكت عمّا لا تعرفه.

⛔ **ولا تُدخل هذه الأداةُ كتاباً ولا تكتب في `books.json`**: تقترح سطراً يُقرأ ويُراجَع. فإدخالُ
كتابٍ بمدىً خاطئ يعني باباً مبتوراً لا يُكتشف إلا بعد استخراجٍ كامل.

تشغيل: python -m fiqhlab_factory.survey <ocr.jsonl> [--bab 'كتاب الفرائض']
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from .arabic import normalize
from .ingest import heading, page_number

# صفحةٌ يبلغ هامشُها هذه النسبةَ من متنها في أكثر الأوراق ليست هامشاً بل **كتاباً ثانياً**
TOP_BOTTOM_RATIO = 0.40
TOP_BOTTOM_PAGES = 0.50


def load_ocr(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def offset(pages: list[dict]) -> dict:
    """إزاحةُ الترقيم: (الصفحةُ المطبوعة − رقمُ الورقة)، بالمنوال لا بالمتوسّط.

    ⛔ والمتوسّطُ يكذب هنا: ورقةٌ واحدةٌ قرأ فيها النموذجُ «٦٠٦» رقماً في ترويسةٍ تزيح الحسابَ
    كلَّه. والمنوالُ يُهمل الشاذَّ وحدَه. ويُقال مع الإزاحة **كم ورقةً تؤيّدها** فيُعرف أتُوثق أم لا.
    """
    diffs = Counter()
    for p in pages:
        n = page_number(p.get("page_label", ""))
        leaf = p.get("leaf")
        if n is not None and leaf is not None and 0 < n < 5000:
            diffs[n - int(leaf)] += 1
    if not diffs:
        return {"offset": None, "why": "لا ورقةَ تحمل رقماً مطبوعاً مقروءاً"}
    off, votes = diffs.most_common(1)[0]
    labelled = sum(diffs.values())
    return {"offset": off, "votes": votes, "labelled": labelled,
            "confidence": round(votes / labelled, 2)}


def layout(pages: list[dict]) -> dict:
    """`top-bottom` (كتابان في الصفحة) أم `margin` (متنٌ وحاشية)؟ — **والاستدلالُ من طرفٍ واحد.**

    ⛔⛔ **مزلقٌ كُشف بالقياس قبل أن يُكتب هذا السطر:** «المغني» تخطيطُه `top-bottom` بنصّ
    `books.json`، ومع ذلك أخرج هذا الفحصُ على أوراقه المقروءة `margin` بثقةٍ عالية — لأن قراءتَها
    جرت **بتعليمة الهامش** أصلاً (‏`OCR_LAYOUT` لم يكن مضبوطاً)، فلم يُكتب في `margin` شيء.
    فالمقيسُ إذَن **تعليمةُ القراءة لا تخطيطُ الصفحة**، والاستدلالُ دائريّ.

    ولذلك: **هامشٌ ثقيلٌ في أكثر الأوراق يُثبت `top-bottom`** (لا يكتب النموذجُ نصفَ صفحةٍ هامشاً
    من فراغ)، **وخفّتُه لا تنفيه** — بل تُقال «غيرُ محسوم» ويُحال إلى النظر في الصورة. وسكوتُ
    الأداة هنا أنفعُ من جوابٍ واثقٍ خاطئ: إدخالُ كتابٍ بتخطيطٍ مقلوب يخلط كتابَين في مدوّنتنا.
    """
    heavy = both = 0
    for p in pages:
        body, margin = p.get("body") or "", p.get("margin") or ""
        if not body:
            continue
        both += 1
        if len(margin) >= TOP_BOTTOM_RATIO * len(body):
            heavy += 1
    if not both:
        return {"layout": None, "why": "لا صفحةَ فيها متن"}
    share = heavy / both
    if share >= TOP_BOTTOM_PAGES:
        return {"layout": "top-bottom", "heavy_share": round(share, 2), "pages": both}
    return {"layout": None, "heavy_share": round(share, 2), "pages": both,
            "why": "هامشٌ خفيف — وهذا لا ينفي `top-bottom`: قد تكون القراءةُ جرت بتعليمة الهامش. "
                   "يُحسم بالنظر في صورة الورقة"}


def bab_leaves(pages: list[dict], bab: str) -> dict:
    """مدى أوراق البابِ من عناوين المتن نفسِه: من أوّل ورقةٍ عنوانُها الباب إلى ما قبل الكتاب التالي.

    ⛔ والمدى يُوسَّع بورقةٍ من الطرفين عمداً: **خطأُ الزيادة ورقةٌ تُقرأ بلا فائدة، وخطأُ النقص
    بابٌ مبتور** (وهو نصُّ ما في `books.json`).
    """
    want = normalize(bab)
    start = end = None
    for p in pages:
        leaf = p.get("leaf")
        if leaf is None:
            continue
        leaf = int(leaf)
        for line in (p.get("body") or "").splitlines():
            h = heading(line)
            if not h:
                continue
            kind, title = h
            t = normalize(title)
            if start is None and kind == "kitab" and want in t:
                start = leaf
            elif start is not None and kind == "kitab" and want not in t and leaf > start:
                end = leaf
                break
        if end is not None:
            break
    if start is None:
        return {"leaves": None, "why": f"لم يُعثر على عنوان «{bab}» في المقروء"}
    last = max(int(p["leaf"]) for p in pages if p.get("leaf") is not None)
    return {"leaves": [max(0, start - 1), (end if end is not None else last) + 1],
            "closed_by": "الكتاب التالي" if end is not None else "آخرُ ما قُرئ (المدى مفتوح)"}


def survey(path: Path, bab: str = "كتاب الفرائض") -> dict:
    pages = load_ocr(path)
    read = [p for p in pages if (p.get("body") or "").strip()]
    res = {"file": path.name, "pages_read": len(read), "pages_total": len(pages),
           "offset": offset(read), "layout": layout(read), "bab": bab_leaves(read, bab)}
    print(f"— مسحُ «{path.name}»: {len(read)} ورقةً فيها نصّ من {len(pages)} —")
    o = res["offset"]
    print(f"  الإزاحة: {o.get('offset')}" + (f" (تؤيّدها {o['votes']} من {o['labelled']} ورقةٍ مرقَّمة"
          f" · ثقة {o['confidence']})" if o.get("offset") is not None else f" — {o.get('why')}"))
    l = res["layout"]
    print(f"  التخطيط: {l.get('layout') or 'غيرُ محسوم'}"
          + (f" (هامشٌ ثقيلٌ في {l['heavy_share']:.0%} من {l['pages']} ورقة)" if l.get("layout")
             else f" — {l.get('why')}"))
    b = res["bab"]
    print(f"  أوراقُ «{bab}»: {b.get('leaves')}" + (f" (أُغلق بـ{b['closed_by']})" if b.get("leaves")
          else f" — {b.get('why')}"))
    if b.get("leaves") and l.get("layout"):
        print("  سطرٌ مقترَحٌ لـbooks.json (يُراجَع ولا يُودَع بلا نظر):")
        print("  " + json.dumps({"source_id": "src:<املأه>", "store": "<املأه>",
                                 "archive": "<معرّفُ العنصر>", "leaves": b["leaves"],
                                 "layout": l["layout"]}, ensure_ascii=False))
    return res


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    survey(Path(argv[0]), opts.get("--bab", "كتاب الفرائض"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
