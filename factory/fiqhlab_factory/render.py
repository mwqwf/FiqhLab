"""توليد جمل العرض من L0 بالقوالب والمصطلحات (L3، D-008). الحكم يُقرأ من رمزه لا من ترجمة.

يعمل على الحزمة المُصرَّفة وحدها، كما سيعمل المحرك في التطبيق.
"""
from __future__ import annotations

import json
import sqlite3

from .compile import text_for


def _entity(db: sqlite3.Connection, id_: str) -> dict:
    row = db.execute("SELECT json FROM entity WHERE id=?", (id_,)).fetchone()
    if not row:
        raise KeyError(id_)
    return json.loads(row[0])


def term(db: sqlite3.Connection, id_: str, lang: str) -> str:
    t = _entity(db, id_)
    return t["ar"] if lang == "ar" else t.get("gloss", {}).get(lang, t["ar"])  # العربي متاح دائماً (INV-11)


def value_text(db: sqlite3.Connection, ruling: dict, lang: str, level: str = "student") -> str | None:
    """لفظُ قيمة الجواب (P-012 · D-147) من نصّ قيمتها `<name_key>.value.<key>` — أو None بلا قيمة.
    ⛔ ولا يُعرض مفتاحُها اللاتينيّ بدلاً من نصٍّ غائب (INV-11): غيابُه عطبُ حزمةٍ يكشفه حارسُها."""
    v = ruling.get("value")
    if not isinstance(v, dict):
        return None
    var = _entity(db, v["var"])
    return text_for(db, f"{var['name_key']}.value.{v['value']}", lang, level)


def render_qawl(db: sqlite3.Connection, qawl_id: str, lang: str, level: str = "student") -> str:
    q = _entity(db, qawl_id)
    m = _entity(db, q["masala_id"])
    pattern = _entity(db, f"tpl:qawl.{lang}")["pattern"]
    hukm = term(db, f"term:hukm.{q['ruling']['hukm'].lower()}", lang)
    val = value_text(db, q["ruling"], lang, level)
    if val is None and isinstance(q["ruling"].get("value"), dict):
        raise KeyError(f"{qawl_id}: نصُّ قيمة الجواب غائبٌ في الحزمة بلغة {lang}")
    fields = {"madhhab": term(db, f"term:madhhab.{q['madhhab']}", lang), "hukm": hukm,
              "question": text_for(db, m["question_key"], lang, level), "value": val or ""}
    if val and "{value}" not in pattern:
        # قالبٌ قديمٌ بلا خانة القيمة: الجوابُ يلي الحكمَ بين قوسين — «واجب (نصيب أربعة)» — ولا يسقط
        fields["hukm"] = f"{hukm} ({val})"
    return pattern.format(**fields)
