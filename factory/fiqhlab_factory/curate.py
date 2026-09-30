"""تصحيحُ المدوّنة الحتميّ بلا نموذج (D-105 ← D-107): نقلُ قولٍ وتقاعدُ مكرَّرٍ ودمجُ مسألتين وفكُّ متغيّرٍ مشترك.

**لماذا أداة:** كلُّ تصحيحٍ هنا يلمس معرّفاتٍ دخلت `claims/ids.lock`، وINV-08 يمنع محوَها أو تغييرها.
فالتصحيحُ لا يكون إلا بآليّات المخطط نفسه، وهذه هي، في موضعٍ واحدٍ مختبَر:

- **نقلُ قول** (‏`rehome`): إلى مذهبٍ آخر (D-021: «الخرقي» من الأصحاب ⇐ `other`) أو إلى مسألةٍ أخرى
  (دمج). القولُ لا حالةَ له في المخطط (D-101)، فيُكتب **قولٌ جديدٌ بمعرّفٍ جديد** ودعوى جديدة على
  الموضع نفسه، وتُقاعَد دعوى القديم (‏`retired`) بسطرٍ في `history` — فيصير القديمُ R0 كلُّ دعاواه
  متقاعدة، ويُخرجه `pack.drop_rejected` من الحزمة، ويبقى في `claims/` للتاريخ.
- **تقاعدُ مكرَّر** (‏`duplicate`): قولٌ هو نفسُه قولٌ آخرُ بموضعٍ مكرَّرٍ في الطبعة ⇐ تُقاعَد دعاواه.
- **تقاعدُ مسألة** (‏`retire_masala`): `status: retired` ووسمُ `merged_into:<الباقية>`، ولا يُقبل
  ما دام لها قولٌ حيّ. و`pack.drop_unshippable_masail` يُخرجها من الحزمة.
- **رتبةٌ في المذهب** (‏`rank`): `riwaya`/`wajh` وحدهما، حين يقولهما نصُّ المقتطف (لا `mashhur` ولا
  `mutamad`: تلك لا تُقال إلا لقول R3+).
- **فكُّ متغيّرٍ مشترك** (‏`split_var`): مسألةٌ قرأت تعريفَ متغيّرِ مسألةٍ أخرى لتصادم المفتاح في القطعة
  (انظر `extract.run`) ⇐ متغيّرٌ خاصٌّ بها بالمعرّف الذي يكتبه الاستخراجُ اليوم، وتُعاد شروطُها إليه.

⛔ **والرتبةُ لا تُكتب باليد:** بعد كل تطبيقٍ تُحسب للأقوال الملموسة بـ`trust.compute_rank` وحده
(لا تُرفع رتبةُ غيرها)، ويُكتب صفُّ جدول القرار للقول الجديد الذي فوق R0.
⛔ **وإن فسدت المدوّنة رُدّت الملفّات كما كانت.** والتطبيقُ معادٌ بلا أثر (idempotent).

تشغيل: python -m fiqhlab_factory.curate apply [<pack>]     # يقرأ qa/curation.jsonl
        ثم: python -m fiqhlab_factory.claims --lock
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

from .claims import ROOT, expr_vars, load

PLAN = ROOT / "qa" / "curation.jsonl"
QUEUE = ROOT / "qa" / "review_queue.jsonl"
RETIRED_ITEM = "بند متقاعد: قولُه مكرَّرٌ دُمج في غيره (D-107)"
RANKS_FROM_TEXT = ("riwaya", "wajh", "qawl")  # «qawl»: قولا الإمام نصّاً («أحد قولي الشافعي») — لا رواية ولا وجه


class Store:
    """ملفّاتُ باب بصفوفها وترتيبها، وفهرسٌ بالمعرّف."""

    def __init__(self, base: Path, pack: str):
        self.base, self.pack = base, pack
        self.files: dict[Path, list[dict]] = {
            f: [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
            for f in sorted((base / pack).glob("*.jsonl"))}
        lock = base / "ids.lock"
        self.taken = set(lock.read_text(encoding="utf-8").split()) if lock.exists() else set()
        self.taken |= {r["id"] for rows in self.files.values() for r in rows if r.get("id")}

    def find(self, id_: str, entity: str | None = None) -> tuple[Path, dict]:
        for f, rows in self.files.items():
            for r in rows:
                if r.get("id") == id_ and (entity is None or r.get("entity") == entity):
                    return f, r
        raise SystemExit(f"لا كيان {id_} في claims/{self.pack}")

    def all(self, entity: str):
        return [r for rows in self.files.values() for r in rows if r.get("entity") == entity]

    def fresh_qawl_id(self, masala_id: str, madhhab: str) -> str:
        """معرّفٌ جديدٌ لم يُستعمل قطّ (ولا في ids.lock): INV-08 يمنع إعادة معرّفٍ متقاعد."""
        base = f"qawl:{masala_id[len('masala:'):]}.{madhhab}"
        n, qid = 1, base
        while qid in self.taken:
            n += 1
            qid = f"{base}.{n}"
        self.taken.add(qid)
        return qid

    def drop_table_rows(self, qid: str) -> None:
        for f, rows in self.files.items():
            out = []
            for r in rows:
                if r.get("entity") == "DecisionTable" and any(x.get("qawl_id") == qid for x in r.get("rows", [])):
                    r = dict(r, rows=[x for x in r["rows"] if x.get("qawl_id") != qid])
                    if not r["rows"]:
                        continue
                out.append(r)
            self.files[f] = out


def _live(store: Store, q: dict) -> list[dict]:
    """دعاوى القول غيرُ المتقاعدة (نشطةً كانت أو مختلفاً فيها)."""
    claims = [store.find(cid, "Claim")[1] for cid in q.get("claims", [])]
    return [k for k in claims if k.get("status") != "retired"]


def rehome(store: Store, op: dict, stamp: str, queue: list[dict]) -> str | None:
    """قولٌ جديدٌ بمذهبه أو مسألته الصحيحة، ودعوى جديدةٌ على المواضع نفسها؛ والقديمُ تُقاعَد دعاواه."""
    _, q = store.find(op["qawl"], "Qawl")
    live = _live(store, q)
    if not live:
        return None  # طُبّق من قبل
    if q.get("rationale_key"):
        raise SystemExit(f"{q['id']}: للقول نصُّ تعليلٍ — نقلُه يحتاج مفتاحاً جديداً، ولا تفعله هذه الأداة")
    target = op.get("masala", q["masala_id"])
    tf, tm = store.find(target, "Masala")
    if tm.get("status") == "retired":
        raise SystemExit(f"{target}: لا يُنقل قولٌ إلى مسألةٍ متقاعدة")
    madhhab = op.get("madhhab", q["madhhab"])
    new_qid = store.fresh_qawl_id(target, madhhab)
    why = op.get("why", "")
    new_claims = []
    for k in live:
        lid = k["locus_ids"][0]
        ncid = "claim:" + hashlib.sha1(f"{lid}|{new_qid}".encode()).hexdigest()[:16]   # كما في `claim_rows`
        new_claims.append(dict(k, id=ncid, subject_ref=new_qid,
                               history=k.get("history", []) + [f"{stamp} نُقل من {q['id']}: {why}"]))
        k["status"] = "retired"
        k["history"] = k.get("history", []) + [f"{stamp} تقاعد: نُقل إلى {new_qid} — {why}"]
        store.taken.add(ncid)
    nq = dict(q, id=new_qid, masala_id=target, madhhab=madhhab, claims=[k["id"] for k in new_claims], trust="R0")
    need = expr_vars(q["ruling"]["conditions"]) - set(tm.get("variables", []))
    if need:  # شرطُ القول يقرأ متغيّرَ مسألته الأولى: يصير من متغيّرات الباقية
        tm["variables"] = sorted(set(tm.get("variables", [])) | need)
    store.files[tf] += new_claims + [nq]
    store.drop_table_rows(q["id"])
    for r in queue:  # بندُ النزاع يتبع القولَ بسبب اعتراضه، فلا يصير يتيماً ولا يُعاد بلا سبب
        if r.get("qawl") == q["id"] and r.get("why") == "النموذج الثاني لم يوافق":
            r["qawl"], r["moved_from"] = new_qid, q["id"]
    return new_qid


def duplicate(store: Store, op: dict, stamp: str, queue: list[dict]) -> bool:
    _, q = store.find(op["qawl"], "Qawl")
    store.find(op["of"], "Qawl")
    live = _live(store, q)
    for k in live:
        k["status"] = "retired"
        k["history"] = k.get("history", []) + [f"{stamp} تقاعد: مكرَّرٌ لـ{op['of']} — {op.get('why', '')}"]
    store.drop_table_rows(q["id"])
    for r in queue:
        if r.get("qawl") == q["id"] and r.get("why") == "النموذج الثاني لم يوافق":
            r.update(why=RETIRED_ITEM, was="النموذج الثاني لم يوافق", of=op["of"])
    return bool(live)


def retire_masala(store: Store, op: dict, stamp: str) -> bool:
    _, m = store.find(op["masala"], "Masala")
    _, into = store.find(op["into"], "Masala")
    if m.get("status") == "retired":
        return False
    if into.get("status") == "retired":
        raise SystemExit(f"{op['into']}: لا دمجَ في مسألةٍ متقاعدة")
    alive = [q["id"] for q in store.all("Qawl") if q["masala_id"] == m["id"] and _live(store, q)]
    if alive:
        raise SystemExit(f"{m['id']}: لا تُقاعَد مسألةٌ لها قولٌ حيّ — انقله أو قاعده أولاً: {alive}")
    m["status"] = "retired"
    m["tags"] = sorted(set(m.get("tags", [])) | {f"merged_into:{op['into']}"})
    return True


def set_rank(store: Store, op: dict) -> bool:
    if op["rank"] not in RANKS_FROM_TEXT:
        raise SystemExit(f"الرتبةُ في المذهب من نصّ المقتطف: {RANKS_FROM_TEXT} وحدها (لا {op['rank']})")
    _, q = store.find(op["qawl"], "Qawl")
    changed = q.get("rank_in_madhhab") != op["rank"]
    q["rank_in_madhhab"] = op["rank"]
    return changed


def _text(owner: str, key: str, lang: str, body: str) -> dict:
    # ⛔ `machine` لا `machine+verified`: هذا نصٌّ مشتقٌّ من نصّ المسألة نفسها ولم يشهد عليه محقّق
    return {"entity": "Text", "id": f"{key}.{lang}", "key": key, "owner_ref": owner, "kind": "name",
            "lang": lang, "level": "student", "body": body, "provenance": "machine", "source_lang": "ar"}


def split_var(store: Store, op: dict) -> bool:
    new = op["new_var"]
    if new in store.taken:
        return False
    mf, m = store.find(op["masala"], "Masala")
    _, old = store.find(op["var"], "Variable")
    if op["var"] not in m.get("variables", []):
        raise SystemExit(f"{m['id']}: لا تقرأ {op['var']}")
    key = f"text:{new[len('var:'):]}.name"
    v = {"entity": "Variable", "id": new, "name_key": key, "type": op["type"],
         **({"values": op["values"]} if op.get("values") else {}), **({"role": old["role"]} if old.get("role") else {})}
    rows = [v, _text(new, key, "ar", op["name_ar"]), _text(new, key, "en", op["name_en"])]
    for val in op.get("values", []):
        rows += [_text(new, f"{key}.value.{val}", "ar", op["values_ar"][val]),
                 _text(new, f"{key}.value.{val}", "en", op["values_en"][val])]
    store.taken |= {r["id"] for r in rows}

    def swap(e):
        if isinstance(e, dict) and e.get("var") == op["var"]:
            return dict(e, var=new)
        if isinstance(e, dict):
            return {k: ([swap(x) for x in x_] if isinstance(x_, list) else swap(x_) if isinstance(x_, dict) else x_)
                    for k, x_ in e.items()}
        return e

    m["variables"] = sorted((set(m["variables"]) - {op["var"]}) | {new})
    for q in store.all("Qawl"):
        if q["masala_id"] == m["id"]:
            q["ruling"] = dict(q["ruling"], conditions=swap(q["ruling"]["conditions"]))
    for t in store.all("DecisionTable"):
        if t["masala_id"] == m["id"]:
            t["rows"] = [dict(r, when=swap(r["when"])) for r in t["rows"]]
    i = store.files[mf].index(m)
    store.files[mf][i + 1:i + 1] = rows
    return True


def apply(ops: list[dict], pack: str = "faraid", base: Path | None = None, queue_path: Path | None = None,
          stamp: str | None = None) -> dict:
    from .review import _rows, _with_table
    from .trust import compute_rank, verified_loci
    base, qpath = base or ROOT / "claims", queue_path or QUEUE
    stamp = stamp or time.strftime("%Y-%m-%d")
    store = Store(base, pack)
    queue = _rows(qpath)
    before = {f: f.read_text(encoding="utf-8") for f in store.files}
    q_before = qpath.read_text(encoding="utf-8") if qpath.exists() else None
    stats = {"rehomed": [], "duplicates": 0, "retired_masail": 0, "ranks": 0, "split_vars": 0}
    touched: set[str] = set()
    for op in ops:
        kind = op["op"]
        if kind == "rehome":
            new = rehome(store, op, stamp, queue)
            if new:
                stats["rehomed"].append((op["qawl"], new))
                touched |= {op["qawl"], new}
        elif kind == "duplicate":
            if duplicate(store, op, stamp, queue):
                stats["duplicates"] += 1
                touched.add(op["qawl"])
        elif kind == "retire_masala":
            stats["retired_masail"] += retire_masala(store, op, stamp)
        elif kind == "rank":
            stats["ranks"] += set_rank(store, op)
        elif kind == "split_var":
            stats["split_vars"] += split_var(store, op)
        else:
            raise SystemExit(f"عمليةٌ مجهولة: {kind}")

    def write():
        for f, rows in store.files.items():
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

    def restore(why: list[str]):
        for f, text in before.items():
            f.write_text(text, encoding="utf-8")
        if q_before is not None:
            qpath.write_text(q_before, encoding="utf-8")
        raise SystemExit("✗ فسدت المدوّنة فرُدّت الملفّات:\n" + "\n".join(why[:10]))

    write()
    c = load(base)
    if c.errors:
        restore(c.errors)
    # الرتبةُ المحسوبة للأقوال الملموسة وحدها، ثم صفُّ جدول القرار للجديد فوق R0
    ok = verified_loci(c)
    for f, rows in store.files.items():
        for r in rows:
            if r.get("entity") == "Qawl" and r["id"] in touched:
                r["trust"] = compute_rank(c, c.entities[r["id"]], ok)
    for f in store.files:
        for new in (n for _, n in stats["rehomed"]):
            q = next((r for r in store.files[f] if r.get("id") == new), None)
            if q is not None and q["trust"] != "R0":
                store.files[f] = _with_table(store.files[f], new)
    write()
    c = load(base)
    if c.errors:
        restore(c.errors)
    qpath.parent.mkdir(parents=True, exist_ok=True)
    qpath.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in queue), encoding="utf-8")
    stats["ranks_now"] = {q: c.entities[q]["trust"] for q in sorted(touched) if q in c.entities}
    return stats


def main(argv: list[str]) -> int:
    if not argv or argv[0] != "apply":
        print(__doc__)
        return 2
    pack = argv[1] if len(argv) > 1 else "faraid"
    ops = [json.loads(ln) for ln in PLAN.read_text(encoding="utf-8").splitlines() if ln.strip()]
    stats = apply(ops, pack)
    for old, new in stats["rehomed"]:
        print(f"  نُقل {old} ⇐ {new}")
    print(f"✓ التصحيح: نُقل {len(stats['rehomed'])} قولاً · تقاعد {stats['duplicates']} مكرَّراً · "
          f"{stats['retired_masail']} مسألةً مدموجة · {stats['ranks']} رتبةً في المذهب · {stats['split_vars']} متغيّراً مفكوكاً")
    for q, r in stats["ranks_now"].items():
        print(f"  {r}  {q}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
