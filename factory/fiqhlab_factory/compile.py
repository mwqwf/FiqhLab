"""مُصرِّف الدعاوى إلى حزمة SQLite + FTS5 (M1.4). الحزمة ناتج لا يُعدَّل يدوياً (D-006).

الجداول: entity(id, type, json) · text(id, key, owner, kind, lang, level, body) ·
decision(masala_id, scope, json) · search(fts5: norm, lang, ref).
البحث يطبّع الاستعلام بالمطبِّع نفسه، فيطابق المشكولُ غيرَه (arabic.normalize).
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .arabic import normalize
from .claims import Corpus

SCHEMA_SQL = """
CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE entity(id TEXT PRIMARY KEY, type TEXT NOT NULL, json TEXT NOT NULL);
CREATE INDEX entity_type ON entity(type);
CREATE TABLE text(id TEXT PRIMARY KEY, key TEXT NOT NULL, owner TEXT NOT NULL, kind TEXT NOT NULL,
                  lang TEXT NOT NULL, level TEXT NOT NULL, body TEXT NOT NULL);
CREATE INDEX text_key ON text(key, lang, level);
CREATE TABLE decision(masala_id TEXT NOT NULL, scope TEXT NOT NULL, json TEXT NOT NULL,
                      PRIMARY KEY(masala_id, scope));
CREATE VIRTUAL TABLE search USING fts5(norm, lang UNINDEXED, ref UNINDEXED, tokenize='unicode61 remove_diacritics 2');
"""


def compile_corpus(c: Corpus, out: Path, schema_version: int = 1) -> dict:
    if c.errors:
        raise ValueError("لا تُصرَّف مدوّنة فيها أخطاء:\n" + "\n".join(c.errors))
    out.unlink(missing_ok=True)
    db = sqlite3.connect(out)
    db.executescript(SCHEMA_SQL)
    counts: dict[str, int] = {}
    for k, t in sorted(c.types.items()):
        e = c.entities[k]
        if t == "Locus" and not c.entities.get(e["source_id"], {}).get("shippable_text"):
            e = {x: y for x, y in e.items() if x != "excerpt"}  # INV-09: الموضع والبصمة يُشحنان، والنص لا
        counts[t] = counts.get(t, 0) + 1
        db.execute("INSERT INTO entity VALUES(?,?,?)", (k, t, json.dumps(e, ensure_ascii=False, sort_keys=True)))
        if t == "Text":
            db.execute("INSERT INTO text VALUES(?,?,?,?,?,?,?)",
                       (e["id"], e["key"], e["owner_ref"], e["kind"], e["lang"], e["level"], e["body"]))
            db.execute("INSERT INTO search VALUES(?,?,?)", (normalize(e["body"]), e["lang"], e["owner_ref"]))
        elif t == "DecisionTable":
            db.execute("INSERT INTO decision VALUES(?,?,?)",
                       (e["masala_id"], e["source_scope"], json.dumps(e, ensure_ascii=False, sort_keys=True)))
        elif t == "Term" and not k.startswith("term:camp."):
            # معجمُ المعسكرات أسماءُ عرضٍ لا تُبحث (D-143، ومثلُه فهرسُ المحرك)
            # المصطلح يُبحث بعربيّه وبكل حروفه اللاتينية وبمعانيه، ويردّ إلى معرّفه
            for form in [e["ar"], *e["translit"]]:
                db.execute("INSERT INTO search VALUES(?,?,?)", (normalize(form), "*", k))
            for lang, gloss in e.get("gloss", {}).items():
                db.execute("INSERT INTO search VALUES(?,?,?)", (normalize(gloss), lang, k))
    trust = {}
    for q in c.of("Qawl") + c.of("Claim"):
        trust[q["trust"]] = trust.get(q["trust"], 0) + 1
    manifest = {"schema_version": schema_version, "counts": counts, "trust_histogram": trust}
    db.execute("INSERT INTO meta VALUES('manifest', ?)", (json.dumps(manifest, ensure_ascii=False, sort_keys=True),))
    db.commit()
    db.close()
    return manifest


def search(db: sqlite3.Connection, query: str, lang: str | None = None) -> list[str]:
    """يعيد المعرّفات المطابقة (مالك النص أو المصطلح) بلا تكرار، بترتيب الصلة."""
    tokens = [f'"{t}"*' for t in normalize(query).split() if t]
    if not tokens:
        return []
    sql = "SELECT ref FROM search WHERE search MATCH ?"
    args: list = [" ".join(tokens)]
    if lang:
        sql += " AND lang IN (?, '*')"
        args.append(lang)
    seen: dict[str, None] = {}
    for (ref,) in db.execute(sql + " ORDER BY rank", args):
        seen.setdefault(ref)
    return list(seen)


def text_for(db: sqlite3.Connection, key: str, lang: str, level: str = "student") -> str | None:
    """النص بالمفتاح واللغة، مع النزول إلى أقرب مستوى متاح إن غاب المطلوب."""
    order = ["simple", "student", "advanced", "expert"]
    for lv in [level] + [x for x in order if x != level]:
        row = db.execute("SELECT body FROM text WHERE key=? AND lang=? AND level=?", (key, lang, lv)).fetchone()
        if row:
            return row[0]
    return None

