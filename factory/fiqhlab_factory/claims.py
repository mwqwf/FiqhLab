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
# P-012 · D-147: الرموزُ التي تصحّ مع قيمة الجواب (‏`Ruling.value`) — جهةٌ موجبةٌ يُقال معها «بكذا»:
# «يجب وقفُ نصيب أربعة»، «يثبت له كذا». ⛔ ولا يصحّ رمزٌ سالب (لا يجوز/منتفٍ/حرام/باطل/فاسد/مكروه) ولا
# رمزُ علاقة (شرط/مانع/سبب) ولا المجهول: «لا يجب نصيبُ أربعة» نفيٌ لا جواب، فلا يُقرن بقيمة.
VALUE_HUKMS = frozenset({"WAJIB", "MANDUB", "MUBAH", "JAIZ", "SAHIH", "THABIT"})
JAWAB = "jawab"   # دورُ متغيّر الجواب: يُكتب في `Ruling.value` ولا يُقرأ في قيد (القيودُ للوقائع وحدها)


def ruling_key(ruling: dict | None) -> str:
    """مفتاحُ الحكم المركّب (P-012): الرمزُ والقيمة معاً — قولان بـWAJIB وقيمتين مختلفتين ليسا متّفقين."""
    r = ruling or {}
    v = r.get("value")
    return str(r.get("hukm")) + (f"={v.get('var')}:{v.get('value')}" if isinstance(v, dict) else "")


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
        relative = None
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            if relative is None:
                relative = f.relative_to(directory)
            where = f"{relative}:{n}"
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
    return errors + check_values(c)


def _live_qawl(c: Corpus, q: dict) -> bool:
    """قولٌ حيّ: له دعوى غيرُ متقاعدة، أو لا دعوى له أصلاً (مثبّتات). المتقاعدُ تاريخٌ لا يُمتحن بالبنية الجديدة."""
    ks = [c.entities.get(k) for k in q.get("claims", [])]
    return not ks or any(k is None or k.get("status") != "retired" for k in ks)


def check_values(c: Corpus) -> list[str]:
    """التحقّقُ البنيويّ لقيمة الجواب (P-012 · D-147) — خطأُ تحميلٍ لا حارسُ شحن:
    القيمةُ من متغيّرٍ معدودٍ دورُه `jawab` من متغيّرات المسألة، ومن `values`، برمزٍ من `VALUE_HUKMS`؛
    ومتغيّرُ الجواب لا يقرؤه قيدُ قولٍ حيٍّ ولا صفُّ جدول قرار (القيودُ للوقائع، والجوابُ ليس واقعة)."""
    errors: list[str] = []
    jawab = {k for k, t in c.types.items() if t == "Variable" and c.entities[k].get("role") == JAWAB}
    for q in c.of("Qawl"):
        r = q.get("ruling") or {}
        v = r.get("value")
        m = c.entities.get(q.get("masala_id", "")) or {}
        if isinstance(v, dict):
            var, val = v.get("var"), v.get("value")
            ent = c.entities.get(var) if c.types.get(var) == "Variable" else None
            if ent is None:
                errors.append(f"{q['id']}: قيمةُ الجواب على متغيّرٍ غائب {var}")
            else:
                if var not in m.get("variables", []):
                    errors.append(f"{q['id']}: قيمةُ الجواب على {var} وليس من متغيّرات مسألته")
                if ent.get("role") != JAWAB or ent.get("type") != "enum":
                    errors.append(f"{q['id']}: قيمةُ الجواب على {var} ودورُه ليس {JAWAB} أو نوعُه ليس enum")
                if val not in (ent.get("values") or []):
                    errors.append(f"{q['id']}: قيمةُ الجواب «{val}» ليست من قيم {var} {ent.get('values')}")
            if r.get("hukm") not in VALUE_HUKMS:
                errors.append(f"{q['id']}: الرمز {r.get('hukm')} لا يُقرن بقيمة جواب (المسموح: {'/'.join(sorted(VALUE_HUKMS))})")
        if jawab and _live_qawl(c, q) and (read := expr_vars(r.get("conditions") or {"const": True}) & jawab):
            errors.append(f"{q['id']}: قيدُه يقرأ متغيّرَ الجواب {sorted(read)} — القيودُ للوقائع وحدها (P-012)")
    for tb in c.of("DecisionTable"):
        live = {r["qawl_id"] for r in tb["rows"] if r.get("qawl_id") in c.entities
                and _live_qawl(c, c.entities[r["qawl_id"]])}
        for row in tb["rows"]:
            if row.get("qawl_id") in live and (read := expr_vars(row["when"]) & jawab):
                errors.append(f"{key_of('DecisionTable', tb)}: صفٌّ يقرأ متغيّرَ الجواب {sorted(read)} (P-012)")
    return errors


def purged_ids(lock_path: Path) -> set[str]:
    """`claims/ids.purged`: معرّفاتٌ نُقّيت من القفل بحادثةٍ موثَّقة (استثناءُ INV-08 الضيّق — D-179): صفوفٌ محيت
    بإعادة كتابةٍ أو مسوّدةٌ فارغة لم تُشحن قطّ ولا سبيلَ إلى تعليمها retired. تُقرأ هنا لا تُحذف من القفل
    يدويّاً وحده: شوطٌ جُلب قبل التنقية كان يُعيدها إلى القفل عند الدمج فيحمرّ الفحصُ إلى الأبد.
    الأسطرُ التي تبدأ بـ# تعليقٌ يُحيل إلى ملفّ الحادثة."""
    p = lock_path.with_name("ids.purged")
    return {ln.strip() for ln in p.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#")} if p.exists() else set()


def check_id_lock(c: Corpus, lock_path: Path) -> list[str]:
    locked = set(lock_path.read_text(encoding="utf-8").split()) if lock_path.exists() else set()
    locked -= purged_ids(lock_path)
    present = {k for k, t in c.types.items() if t not in _DERIVED}
    errors = [f"المعرّف {i} في ids.lock اختفى من الدعاوى (INV-08: يُعلَّم retired ولا يُمحى)"
              for i in sorted(locked - present)]
    errors += [f"معرّف جديد غير مسجَّل {i} — شغّل: python -m fiqhlab_factory.claims --lock"
               for i in sorted(present - locked)]
    return errors


def write_lock(c: Corpus, lock_path: Path) -> None:
    locked = set(lock_path.read_text(encoding="utf-8").split()) if lock_path.exists() else set()
    present = {k for k, t in c.types.items() if t not in _DERIVED}
    lock_path.write_text("\n".join(sorted((locked | present) - purged_ids(lock_path))) + "\n", encoding="utf-8")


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


def pack_kitabs(c: "Corpus", pack: str) -> set[str]:
    """كتبُ الحزمة كما تشهد بها مواضعُ أقوالها (`Locus.path[0]`) — لا اسمٌ مكتوبٌ حرفاً (D-177: حزمةٌ تجمع كتباً).
    حزمةٌ بلا مواضع بعدُ ⇐ مجموعةٌ فارغة، فلا يُحصد شيءٌ خطأً من كتابٍ آخر."""
    masail = {m["id"] for m in c.of("Masala") if m.get("bab_id") == f"bab:{pack}"}
    claims = {k for q in c.of("Qawl") if q.get("masala_id") in masail for k in q.get("claims", [])}
    out: set[str] = set()
    for k in claims:
        for lid in c.entities.get(k, {}).get("locus_ids", []):
            loc = c.entities.get(lid)
            if loc and loc.get("path"):
                out.add(loc["path"][0])
    return out


def in_kitab(seg: dict, kitab) -> bool:
    """هل المقطعُ من الكتاب (اسمٌ) أو من أحد الكتب (مجموعة)؟ ولا يُقبل مقطعٌ بلا مسار."""
    if not seg.get("path"):
        return False
    return seg["path"][0] in kitab if isinstance(kitab, (set, frozenset, list, tuple)) else seg["path"][0] == kitab


def row_pack(r: dict) -> str | None:
    """حزمةُ صفّ مرشّح: حقل `pack` إن وُجد، وإلا من معرّف مسألته، وإلا None (صفوفٌ قديمة بلا نسبة = الفرائض)."""
    if r.get("pack"):
        return r["pack"]
    mid = r.get("masala_id") or r.get("masala") or ""
    return mid.split(":", 1)[1].split(".", 1)[0] if mid.startswith("masala:") else None


def write_pack_candidates(rows: list[dict], path: Path, pack: str) -> None:
    """يكتب مرشّحي `pack` في `path` ويُبقي مرشّحي الحزم الأخرى (D-177: ملفٌّ واحد لحزمٍ عدّة).
    الصفوفُ القديمة بلا نسبةٍ تُعدّ للفرائض فلا يمحوها حصادُ حزمةٍ أخرى."""
    import json as _json
    old = [_json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()] if path.exists() else []
    keep = [r for r in old if (row_pack(r) or "faraid") != pack]
    mine = [dict(r, pack=pack) for r in rows]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(_json.dumps(r, ensure_ascii=False) + "\n" for r in keep + mine), encoding="utf-8")
