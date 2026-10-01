#!/usr/bin/env python3
"""حارسُ قوائم متجر Play في ops/play/listings/ (بايثون قياسيّ بلا شبكة).

يفحص كلَّ ملفٍّ بصيغة مورد Listing في Android Publisher v3 (edits.listings):
- مجموعةُ اللغات هي المعتمدة بالضبط: لا ناقصة ولا زائدة، ولا he/iw/IL إطلاقاً.
- الحقول: language (يطابق اسم الملف) وtitle وshortDescription وfullDescription، نصوصٌ غير فارغة،
  ولا حقلَ غير معروف.
- الأطوال: العنوان ≤ 30، والقصير ≤ 80، والكامل ≤ 4000 (بنقاط الترميز كما يعدّها Play).
- العنوان يبدأ باسم التطبيق («لباب العلم» بالخطّ العربيّ و«Lubab al-Ilm» باللاتينيّ وبحرف الروسية والهندية والبنغالية، D-145) ولا رموزَ تعبيريّة فيه ولا في غيره.
- لا كلمات ترتيبٍ أو مبالغة («الأفضل»، «رقم 1»، best، #1…)، ولا ألفاظ إفتاء (فتوى، مفتي، fatwa…)،
  ولا وعدَ بما لم يُشحن (الحلّال، التصدير — انظر Feature.shipped في Capabilities.kt)،
  ولا حرفاً عبريّاً.
يخرج بـ1 عند أوّل مخالفةٍ مع سردها كلّها.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIR = ROOT / "ops" / "play" / "listings"

LANGS = {
    "ar", "en-US", "fr-FR", "tr-TR", "id", "ms", "ur", "fa", "bn-BD", "es-ES", "de-DE",
    "ru-RU", "hi-IN", "sw", "ha", "uz", "az-AZ", "so", "zh-CN", "pt-BR", "it-IT", "nl-NL",
}
LIMITS = {"title": 30, "shortDescription": 80, "fullDescription": 4000}
FIELDS = {"language", *LIMITS}

# ⛔ لا لغة ولا منطقة «إسرائيل» بأيّ رمز
BANNED_LANG = re.compile(r"(^|[-_])(he|iw|IL)($|[-_])", re.I)
HEBREW = re.compile(r"[֐-׿יִ-ﭏ]")
EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF"
    "⬀-⯿️‍⌀-⏿←-⇿™®©]"
)

# كلمات الترتيب والمبالغة الشائعة بلغات القوائم (سياسة البيانات الوصفية في Play)
RANKING = [
    r"\bbest\b", r"#\s*1\b", r"\bno\.?\s*1\b", r"\bnumber\s+one\b", r"\btop[\s-]?(rated|ranked|\d+)\b",
    r"\bbestsell", r"\baward", r"\bfree\s+download", r"\bmost\s+(popular|downloaded)\b",
    r"الأفضل", r"أفضل", r"رقم\s*(1|١|واحد)", r"الأول\s+في", r"الأكثر\s+(تحميلاً|شهرة)",
    r"\bmeilleure?s?\b", r"\bmejor(es)?\b", r"\bmelhor(es)?\b", r"\bmiglior[ei]?\b",
    r"\bbester?\b", r"\bbeste[nrs]?\b", r"\bnummer\s*(1|één|eins)\b",
    r"\bлучш", r"\bномер\s*1\b", r"\ben\s+iyi\b", r"\ben\s+popüler\b", r"\bnumara\s*1\b",
    r"\bterbaik\b", r"\bnomor\s*1\b", r"\bnombor\s*1\b", r"\bbora\s+zaidi\b", r"\bmafi\s+kyau\b",
    r"\beng\s+yaxshi\b", r"\bən\s+yaxşı\b", r"\bugu\s+fiican\b",
    r"بہترین", r"بهترین", r"सर्वश्रेष्ठ", r"सबसे\s+अच्छा", r"নম্বর\s*১", r"সেরা", r"সর্বশ্রেষ্ঠ",
    r"最好", r"最佳", r"第一名", r"排名第一", r"第一款",
]
# ألفاظُ الإفتاء: التطبيق حكايةُ أقوالٍ للتعلّم لا فتوى (INV-04)
FATWA = [
    r"فتو[ىیا]", r"فتاو", r"مفت[يی]\b", r"حكم\s+الله", r"\bfatw", r"\bfetva", r"\bfatua", r"\bmufti",
    r"\bфетв", r"\bмуфти", r"फ़तवा|फतवा", r"ফতোয়া", r"法特瓦", r"教令", r"God's\s+ruling",
]
# ما ليس في الإصدار (Feature.shipped = false): الحلّال، والتصدير، والمركّبة، وإحالة الخطوات
UNSHIPPED = [
    r"حلّال", r"الحلال\s+(الحسابي|للمواريث)", r"\bsolver\b", r"\bcalculat", r"\bexport", r"\bPDF\b",
    r"تصدير", r"\bsync", r"مزامنة",
]


def scan(text, patterns):
    return [p for p in patterns if re.search(p, text, re.I)]


# اسم التطبيق بحرف كلّ لغة (D-145): اللاتينيّ اسمُ علمٍ لا يُترجم، وذوات الخطّ الخاص بحرفها.
NAME_BY_LANG = {"ar": "لباب العلم", "fa": "لباب العلم", "ur": "لباب العلم",
                "ru-RU": "Лубаб аль-Ильм", "hi-IN": "लुबाब अल-इल्म", "bn-BD": "লুবাব আল-ইলম"}


def main():
    errs = []
    if not DIR.is_dir():
        print(f"✗ لا مجلد {DIR}")
        return 1
    files = {p.stem: p for p in DIR.glob("*.json")}
    for stem in files:
        if BANNED_LANG.search(stem):
            errs.append(f"{stem}: رمز لغةٍ محظور (he/iw/IL)")
    missing, extra = LANGS - files.keys(), files.keys() - LANGS
    if missing:
        errs.append(f"لغاتٌ ناقصة: {sorted(missing)}")
    if extra:
        errs.append(f"ملفّاتٌ زائدة غير معتمدة: {sorted(extra)}")
    for stem, path in sorted(files.items()):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            errs.append(f"{stem}: JSON غير صالح: {e}")
            continue
        if not isinstance(doc, dict):
            errs.append(f"{stem}: ليس كائناً")
            continue
        if set(doc) != FIELDS:
            errs.append(f"{stem}: الحقول {sorted(doc)} لا {sorted(FIELDS)}")
        lang = doc.get("language")
        if lang != stem:
            errs.append(f"{stem}: language={lang!r} لا يطابق اسم الملف")
        if isinstance(lang, str) and BANNED_LANG.search(lang):
            errs.append(f"{stem}: language محظور")
        for field, limit in LIMITS.items():
            val = doc.get(field)
            if not isinstance(val, str) or not val.strip():
                errs.append(f"{stem}.{field}: فارغ أو ليس نصاً")
                continue
            if len(val) > limit:
                errs.append(f"{stem}.{field}: {len(val)} > {limit}")
            if val != val.strip():
                errs.append(f"{stem}.{field}: فراغٌ في الطرفين")
            if HEBREW.search(val):
                errs.append(f"{stem}.{field}: حرفٌ عبريّ")
            if EMOJI.search(val):
                errs.append(f"{stem}.{field}: رمزٌ تعبيريّ")
            for name, pats in (("ترتيب/مبالغة", RANKING), ("إفتاء", FATWA), ("غير مشحون", UNSHIPPED)):
                hit = scan(val, pats)
                if hit:
                    errs.append(f"{stem}.{field}: كلمة ممنوعة ({name}): {hit}")
        title = doc.get("title") or ""
        want = NAME_BY_LANG.get(stem, "Lubab al-Ilm")
        if not title.startswith(want):
            errs.append(f"{stem}.title: لا يبدأ باسم التطبيق «{want}»")
    if errs:
        print("✗ قوائم المتجر:")
        for e in errs:
            print("  -", e)
        return 1
    print(f"✓ قوائم المتجر: {len(files)} لغة سليمة الحقول والأطوال والألفاظ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
