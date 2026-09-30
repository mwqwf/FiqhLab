"""المطبِّع العربي الموحَّد للبحث (M1.4، ويُكمَّل في M2.3).

يُطبَّق على النص المفهرس وعلى الاستعلام معاً، فيتطابق المشكول وغيره.
"""
from __future__ import annotations

import re
import unicodedata

_DIACRITICS = re.compile("[ؐ-ًؚ-ٰٟۖ-ۭـ]")  # تشكيل وتطويل وعلامات قرآنية
_MAP = str.maketrans({
    "آ": "ا", "أ": "ا", "إ": "ا", "ٱ": "ا",  # آ أ إ ٱ ← ا
    "ى": "ي",  # ى ← ي
    "ة": "ه",  # ة ← ه
    "ؤ": "و",  # ؤ ← و
    "ئ": "ي",  # ئ ← ي
})


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = _DIACRITICS.sub("", text).translate(_MAP)
    # الحروف اللاتينية: صغيرة وبلا علامات (ṣalāh ← salah)
    text = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))
    text = re.sub("[ʿʾ']", "", text).replace("ı", "i")  # ʿ ʾ ' والـı التركية
    return re.sub(r"\s+", " ", text).strip()


def literal(needle: str, text: str) -> str | None:
    """النصُّ الأصليّ من `text` الذي تطبيعُه `needle` — بتشكيله وهمزاته وتائه المربوطة.

    ⛔ **لماذا:** اللصقُ (`extract.snap`) يطابق بعد التطبيع، فكان يكتب في الموضع **الصيغةَ
    المطبَّعة** («ابو حنيفه» بلا همزٍ ولا تاءٍ مربوطة) ويعرضها التطبيقُ بين قوسين على أنها «المقتطف
    العربي الأصلي»، وD-021 يقول إن كلّ مقتطفٍ مشحون «جزءٌ حرفيٌّ من نص الطبعة». فهذه الدالّةُ
    تردّ المطبَّعَ إلى أصله: تبني خريطةً من كلّ حرفٍ مطبَّعٍ إلى موضعه في الأصل، ثم تقتطع. وبصمةُ
    المقتطف لا تتغيّر (تُحسب على التطبيع)، فلا يتبدّل موضعٌ ولا معرّف.
    ⛔ ولا تخمين: إن لم يُعثر على المطبَّع حرفاً في الأصل، أو لم يعد تطبيعُ المقتطَع يساويه، فـ`None`.
    """
    needle = normalize(needle or "")
    if not needle or not text:
        return None
    src = unicodedata.normalize("NFC", text)
    chars: list[str] = []
    where: list[int] = []
    for i, ch in enumerate(src):
        if ch.isspace():
            if chars and chars[-1] != " ":
                chars.append(" ")
                where.append(i)
            continue
        for c in normalize(ch):
            chars.append(c)
            where.append(i)
    pos = "".join(chars).find(needle)
    if pos < 0:
        return None
    start, end = where[pos], where[pos + len(needle) - 1] + 1
    # تشكيلُ الحرف الأخير وتطويلُه منه: يلحقان به ولا يُقطعان عنه
    while end < len(src) and not src[end].isspace() and normalize(src[end]) == "":
        end += 1
    # فواصلُ الأسطر من قراءة الصورة ليست من النصّ: تُوحَّد مسافةً ولا يُمسّ حرف
    out = re.sub(r"\s+", " ", src[start:end])
    return out if normalize(out) == needle else None
