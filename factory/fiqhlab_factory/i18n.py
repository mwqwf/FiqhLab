"""حرّاس الترجمة الحتميّون (الشطر غير الاحتمالي من M3.9).

الترجمة **لا تكون مصدر حكم** (D-008): العربية أصل، وكل نص غير عربي مشتقّ موسوم. وهذه الحرّاس
تُشغَّل في `check.sh` على كل المدوّنة، وتكشف ما لا يكشفه نموذجٌ ثانٍ ولا ترجمةٌ عكسية:

1. **لا ترجمة بلا أصل:** لكل مفتاح نصّ، نسخةُ لغته الأصل (`source_lang`) موجودة.
2. **الأصل لا يُسمّى مترجماً:** لا تتضارب `source_lang` لمفتاحٍ واحد بين نسخه.
   ⛔ وأما وسمُ المصدر (‏`human` مقابل `machine`) فلا يُتحقَّق منه هنا: لا شاهد في البيانات على
   مَن كتب النصّ، والحارس لا يدّعي ما لا يقيس. وضبطه في طبقة النماذج (بقيّة M3.9): كل ترجمةٍ
   يكتبها المصنع تُوسم `machine`، ولا تصير `machine+verified` إلا بترجمةٍ عكسيةٍ أو نموذجٍ ثانٍ.
3. **قفل المعجم:** المصطلح المقفل في `Term` إذا ورد في الأصل العربي، فترجمته في النص المقابل
   هي المقفلة (`gloss.<lang>`) أو حرفنته (`translit`) — لا مرادف يخترعه النموذج.
4. **رمز الحكم يطابق النص المترجم:** نصّ يملكه قول لا يحوي لفظ حكمٍ يخالف رمز القول
   (‏«مكروه» لا تُترجم forbidden، و«مندوب» لا تصير obligatory) — بالعربية والإنجليزية معاً.

تشغيل: `python -m fiqhlab_factory.i18n` (‏0 إن سلمت).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from .arabic import normalize
from .claims import ROOT, Corpus, load

# معجمُ المعسكرات (D-143): أسماءُ أصحاب الأقوال الثابتة («الجمهور»، «الشافعي») بلغاتها — أسماءُ عرضٍ
# تُطابَق بقائل القول، لا مصطلحاتٌ تُلزم ترجمةَ النصوص (‏`locked: false` دائماً، ويحرسه `camp_lexicon`)
CAMP = "term:camp."

# ألفاظ كل رمز حكم: ما دلّ على الرمز صراحةً في نص عرض (عربيّها وإنجليزيّها)
HUKM_WORDS: dict[str, tuple[str, ...]] = {
    "WAJIB": ("واجب", "فرض", "obligatory", "obligation", "mandatory", "required"),
    "MANDUB": ("مندوب", "مستحب", "سنه", "recommended", "encouraged", "sunnah"),
    "MUBAH": ("مباح", "permissible", "neutral", "indifferent"),
    "MAKRUH": ("مكروه", "disliked", "discouraged", "reprehensible"),
    "HARAM": ("حرام", "محرم", "forbidden", "prohibited", "unlawful"),
    "SAHIH": ("صحيح", "valid"),
    "BATIL": ("باطل", "void", "invalid"),
    "FASID": ("فاسد", "defective", "irregular"),
    "JAIZ": ("جايز", "يجوز", "allowed", "permitted"),
    "LA_YAJUZ": ("لا يجوز", "not allowed", "impermissible"),
    "SHART": ("شرط", "condition"),
    "MANI": ("مانع", "impediment"),
    "SABAB": ("سبب", "cause"),
    "THABIT": ("يثبت", "ثابت", "established"),
    "MUNTAFI": ("لا يثبت", "منتف", "not established"),
}
# أزواج لا تتنافى: رمزٌ ولفظٌ من رمز آخر يجوز اجتماعهما في نص واحد
COMPATIBLE: set[tuple[str, str]] = {
    ("JAIZ", "MUBAH"), ("MUBAH", "JAIZ"), ("LA_YAJUZ", "HARAM"), ("HARAM", "LA_YAJUZ"),
    ("BATIL", "FASID"), ("FASID", "BATIL"), ("WAJIB", "SHART"), ("SHART", "WAJIB"),
    ("MANI", "HARAM"), ("SABAB", "SHART"), ("MUNTAFI", "BATIL"),
}
_WORD = {h: [normalize(w) for w in ws] for h, ws in HUKM_WORDS.items()}


def _has(text: str, word: str) -> bool:
    return re.search(rf"(?<![\w]){re.escape(word)}(?![\w])", text) is not None


def by_key(c: Corpus) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for t in c.of("Text"):
        out.setdefault(t["key"], []).append(t)
    return out


def check_originals(c: Corpus) -> list[str]:
    errors = []
    for key, texts in sorted(by_key(c).items()):
        langs = {t["lang"] for t in texts}
        srcs = {t["source_lang"] for t in texts}
        if len(srcs) > 1:
            errors.append(f"{key}: لغة أصل متضاربة {sorted(srcs)}")
        src = sorted(srcs)[0]
        if src not in langs:
            errors.append(f"{key}: ترجمة بلا أصل ({src} مفقودة، والموجود {sorted(langs)})")
    return errors


def check_glossary(c: Corpus) -> list[str]:
    """المصطلح المقفل يُترجم بقفله أو بحرفنته."""
    terms = c.of("Term")
    errors = []
    for key, texts in sorted(by_key(c).items()):
        origin = next((t for t in texts if t["lang"] == t["source_lang"]), None)
        if origin is None or origin["lang"] != "ar":
            continue
        body = normalize(origin["body"])
        for term in terms:
            # القفل فعلٌ مقصود: مصطلحٌ أُدخل معجمه قبل مراجعة ترجمات نصوصه يُعلَن `locked: false`
            # ولا يُلزم بعدُ — ولا يُقفل إلا بعد أن تُراجَع ترجماته (D-026/D-034).
            if term.get("locked") is False:
                continue
            if not _has(body, normalize(term["ar"])):
                continue
            allowed = [normalize(g) for g in list(term.get("gloss", {}).values()) + term.get("translit", [])]
            for t in texts:
                if t["lang"] == origin["lang"]:
                    continue
                locked = normalize(term.get("gloss", {}).get(t["lang"], "")) or None
                want = [locked] if locked else allowed
                if want and not any(w and _has(normalize(t["body"]), w) for w in want):
                    errors.append(f"{t['id']}: المصطلح «{term['ar']}» لم يُترجم بقفله "
                                  f"({term.get('gloss', {}).get(t['lang']) or term['translit'][0]})")
    return errors


def check_hukm_words(c: Corpus) -> list[str]:
    """نصّ يملكه قول لا يحمل لفظ حكم يخالف رمزه."""
    errors = []
    for t in c.of("Text"):
        owner = c.entities.get(t["owner_ref"], {})
        if not t["owner_ref"].startswith("qawl:") or not owner:
            continue
        hukm = (owner.get("ruling") or {}).get("hukm")
        body = normalize(t["body"])
        for other, wordlist in _WORD.items():
            if other == hukm or (hukm, other) in COMPATIBLE:
                continue
            hit = next((w for w in wordlist if _has(body, w)), None)
            if hit and not any(_has(body, w) for w in _WORD.get(hukm, ())):
                errors.append(f"{t['id']}: نص قولٍ حكمه {hukm} يقول «{hit}» (لفظ {other}) — INV-03")
    return errors


_ARABIC = re.compile(r"[؀-ۿݐ-ݿࢠ-ࣿﭐ-﷿ﹰ-﻿]")


def camp_lexicon(c: Corpus) -> list[str]:
    """حارسُ معجم المعسكرات (D-143): الاسمُ الإنجليزيّ يُعرض وسط جملةٍ إنجليزية، فلا حرفَ عربيّاً فيه؛
    ولا اسمان كتابيّان يتطابقان بعد التطبيع (فيُختار أحدُهما صامتاً)؛ ولا قفلَ (اسمُ عرضٍ لا مصطلحٌ يُلزم)."""
    errors, seen = [], {}
    for t in c.of("Term"):
        if not t["id"].startswith(CAMP):
            continue
        if t.get("locked") is not False:
            errors.append(f"{t['id']}: معجمُ المعسكرات لا يُقفل (locked: false)")
        if not t.get("gloss", {}).get("en"):
            errors.append(f"{t['id']}: بلا اسمٍ إنجليزيّ")
        for lang, g in t.get("gloss", {}).items():
            if lang != "ar" and _ARABIC.search(g):
                errors.append(f"{t['id']}: الاسمُ بلغة {lang} فيه حرفٌ عربيّ «{g}»")
        k = normalize(t["ar"])
        if k in seen:
            errors.append(f"{t['id']}: «{t['ar']}» يطابق {seen[k]} بعد التطبيع")
        seen.setdefault(k, t["id"])
    return errors


def guard(c: Corpus) -> list[str]:
    # ومعها حارسُ الشروح (D-120): كلُّ جملةِ شرحٍ مربوطةٌ بدعاوى مسألتها النشطة (INV-12).
    # استيرادٌ متأخّر: وحدةُ الشروح تستورد ألفاظَ الأحكام من هنا.
    from .explain import corpus_guard
    return check_originals(c) + check_glossary(c) + check_hukm_words(c) + camp_lexicon(c) + corpus_guard(c)


def main(base: Path | None = None) -> int:
    c = load(base or ROOT / "claims")
    errors = c.errors + guard(c)
    for e in errors:
        print(f"✗ {e}")
    if not errors:
        print("✓ حراس الترجمة: الأصل موجود، والمعجم مقفل، ورمز الحكم يطابق النص")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
