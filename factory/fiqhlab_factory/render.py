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


def render_qawl(db: sqlite3.Connection, qawl_id: str, lang: str, level: str = "student") -> str:
    q = _entity(db, qawl_id)
    m = _entity(db, q["masala_id"])
    pattern = _entity(db, f"tpl:qawl.{lang}")["pattern"]
    return pattern.format(
        madhhab=term(db, f"term:madhhab.{q['madhhab']}", lang),
        hukm=term(db, f"term:hukm.{q['ruling']['hukm'].lower()}", lang),
        question=text_for(db, m["question_key"], lang, level),
    )
