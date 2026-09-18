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
