"""تحميل ملفات الدعاوى والتحقق منها (مصدر الحقيقة، D-006) وحارس المعرّفات الثابتة (M1.2، INV-08).

الصيغة: `*.jsonl` كل سطر كيان واحد وفيه `"entity": "<اسم الكيان في المخطط>"`.
سجل المعرّفات `ids.lock` إلحاقيّ: كل معرّف دخله لا يخرج منه، ولا يُمحى كيانه (يُعلَّم retired).
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

from .schema import validate

ROOT = Path(__file__).resolve().parents[2]
# الكيانات بلا id خاص بها تُفهرس بمفتاح مشتق (لا تدخل سجل المعرّفات)
_DERIVED = {"DecisionTable": lambda e: f"table:{e['masala_id']}@{e['source_scope']}",
            "Edge": lambda e: f"edge:{e['from']}>{e['type']}>{e['to']}"}
# صفوفُ جسورٍ تسكن مجلّد الدعاوى وليست كياناتِ رسمٍ تُشحن: يحرسها حارسُها لا المخطط
# (‏`KhilafLink` في `claims/faraid/khilaf_map.jsonl` ← `faraid_khilaf`، MW.0 · D-144)
BRIDGE_ENTITIES = {"KhilafLink"}


@dataclass
class Corpus:
    entities: dict[str, dict] = field(default_factory=dict)  # id ← الكيان (بلا type)
    types: dict[str, str] = field(default_factory=dict)      # id ← النوع
    errors: list[str] = field(default_factory=list)
    # مسائلُ حُجبت من الحزمة بوسم `value_question:held` (يملؤها `pack.pack_corpus`؛ عدّادُها في البيان)
    held: list[str] = field(default_factory=list)
    # ومسائلُ حُجبت بوسم `camp_lost:held` (معسكرٌ ساقطٌ يوهم الاتفاق، `camps`) — عدّادُها في البيان أيضاً
    camp_held: list[str] = field(default_factory=list)
    # المدوّنةُ **قبل** إسقاطات الحزمة (لقطةٌ سطحية يملؤها `pack.pack_corpus`): منها يُعرف ما سقط من كلّ
    # مسألة، فيحكم `camps.guard` على المشحون بما أُسقط منه (INV-12). ‏None لمدوّنةٍ لم تُبنَ حزمةً.
    origin: "Corpus | None" = None

    def of(self, type_: str) -> list[dict]:
        return [self.entities[i] for i, t in self.types.items() if t == type_]


def key_of(type_: str, entity: dict) -> str:
    return _DERIVED[type_](entity) if type_ in _DERIVED else entity.get("id", "")


def load(directory: Path) -> Corpus:
    c = Corpus()
    for f in sorted(directory.rglob("*.jsonl")):
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            where = f"{f.relative_to(directory)}:{n}"
            try:
                raw = json.loads(line)
            except json.JSONDecodeError as e:
                c.errors.append(f"{where}: JSON معطوب ({e})")
                continue
            if raw.get("entity") in BRIDGE_ENTITIES:
                continue
            type_ = raw.pop("entity", None)
            errs = validate(type_, raw) if type_ else ["لا حقل entity"]
            if errs:
                c.errors += [f"{where}: {e}" for e in errs]
                continue
            k = key_of(type_, raw)
            if k in c.entities:
                if c.entities[k] != raw:  # التكرار المطابق حرفياً (متغيّر مشترك بين قطعتين) مقبول
                    c.errors.append(f"{where}: المعرّف {k} مكرر بمضمون مختلف")
                continue
            c.entities[k], c.types[k] = raw, type_
    c.errors += check_references(c)
    return c


def _refs(type_: str, e: dict) -> list[str]:
    """كل إحالة إلى كيان آخر يجب أن تُحلّ داخل المدوّنة."""
    out: list[str] = []
    for k, v in e.items():
        if k in ("id", "subject_ref", "owner_ref", "from", "to") or k.endswith(("_id", "_key", "_ids")) \
                or k in ("claims", "variables", "parents", "children", "exceptions", "prerequisites", "masail",
                         "remedy_skill", "text_locus"):
            if k == "id":
                continue
            out += v if isinstance(v, list) else [v]
    if type_ == "DecisionTable":
        for row in e["rows"]:
            out.append(row["qawl_id"])
    return [r for r in out if isinstance(r, str) and ":" in r]


def expr_vars(expr: dict) -> set[str]:
    if "var" in expr:
        return {expr["var"]}
    if "not" in expr:
        return expr_vars(expr["not"])
    return set().union(*(expr_vars(x) for x in expr.get("all", expr.get("any", []))))


def check_references(c: Corpus) -> list[str]:
    errors: list[str] = []
    text_keys = {t["key"] for t in c.of("Text")}
    for k, t in c.types.items():
        e = c.entities[k]
        for r in _refs(t, e):
            if r.startswith("text:"):
                if r not in text_keys and r not in c.entities:
                    errors.append(f"{k}: مفتاح نص بلا أي نص {r}")
            elif r.split(":", 1)[0] in ("src", "loc", "var", "masala", "qawl", "claim", "bab", "dalil",
                                      "skill", "term", "qaida", "sabab", "istidlal",
                                      "alim", "ikhtiyar") and r not in c.entities:
                errors.append(f"{k}: إحالة معلّقة إلى {r}")
    # شروط القول والجدول لا تقرأ إلا متغيّرات مسألتها
    for t, cond_of in (("Qawl", lambda e: [e["ruling"]["conditions"]]),
                       ("DecisionTable", lambda e: [r["when"] for r in e["rows"]])):
        for e in c.of(t):
            m = c.entities.get(e["masala_id"])
            if not m:
                continue
            for cond in cond_of(e):
                stray = expr_vars(cond) - set(m["variables"])
                if stray:
                    errors.append(f"{key_of(t, e)}: متغيّرات ليست من المسألة {sorted(stray)}")
    return errors


def check_id_lock(c: Corpus, lock_path: Path) -> list[str]:
    locked = set(lock_path.read_text(encoding="utf-8").split()) if lock_path.exists() else set()
    present = {k for k, t in c.types.items() if t not in _DERIVED}
    errors = [f"المعرّف {i} في ids.lock اختفى من الدعاوى (INV-08: يُعلَّم retired ولا يُمحى)"
              for i in sorted(locked - present)]
    errors += [f"معرّف جديد غير مسجَّل {i} — شغّل: python -m fiqhlab_factory.claims --lock"
               for i in sorted(present - locked)]
    return errors


def write_lock(c: Corpus, lock_path: Path) -> None:
    locked = set(lock_path.read_text(encoding="utf-8").split()) if lock_path.exists() else set()
    present = {k for k, t in c.types.items() if t not in _DERIVED}
    lock_path.write_text("\n".join(sorted(locked | present)) + "\n", encoding="utf-8")


def main(argv: list[str]) -> int:
    d = ROOT / "claims"
    c = load(d)
    if "--lock" in argv and not c.errors:
        write_lock(c, d / "ids.lock")
    from .trust import guard as trust_guard  # استيراد متأخر: trust يعتمد على claims
    errors = c.errors + check_id_lock(c, d / "ids.lock") + (trust_guard(c) if not c.errors else [])
    for e in errors:
        print(f"✗ {e}")
    if not errors:
        print(f"✓ الدعاوى: {len(c.entities)} كياناً صحيحاً، والمعرّفات ثابتة")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
