"""«حاشية العدوي» مصدراً مستقلاً (D-271، على منوال D-148) — مخزنٌ مشتقٌّ حتمياً ونقلُ النسبة.

**العلّة:** طبعةُ بولاق 1317 لشرح الخرشي تطبع الشرحَ داخل إطارٍ وحاشيةَ العدوي (ت 1189) فوقه وتحته وبجانبه،
والقراءةُ الآليّة لم تفصلهما: مقاطعُ `store/al-kharshi.jsonl` تخلط الكتابين، ووسمُ `origin` فيها مقلوبٌ في أكثر
الصفحات (D-268). فنُسب إلى الخرشي كلامُ العدوي (خلافُ D-014). والمقتطفُ صحيحٌ لفظاً، والخطأُ في **نسبته**.
والفاصلُ الصريح في نصّ دلائل 91 — الطبعةُ نفسها بترقيمها — بعد «ــ» `[حاشية العدوي]` (توجيه المالك 2026-10-31).

**المواصفة** `qa/hashiya_adawi.jsonl`: لكلّ موضعٍ قُرئ في صفحة دلائل صفٌّ
`{locus, page, leaf, excerpt, region, dalail, note, statements?}` — و`region` ‏`hashiya` (في الحاشية بعد الفاصل) أو
`matn` (في الشرح، يبقى للخرشي ويُسجَّل حكمُه). و`statements` ‏{دعوى: جملتُها} لدعوى سمّت الخرشيَّ قائلاً لكلامٍ
هو للعدوي («أقول والظاهر…»): تصير «تقريرُ المؤلّف في المذهب» كأخواتها على المقتطف نفسه.

**`build`:** المخزنُ `store/hashiyat-al-adawi.jsonl` = لكلّ صفّ `hashiya` **لفظُ مقتطفه كما هو في مخزن الخرشي**
(‏`trust.literal_excerpt`) بمساره وصفحته وورقته، موسوماً `author` (فهو متنُ مؤلّفه)، والمتداخلُ في الصفحة يُدمج في
أطوله. ⛔ لا يدخله حرفٌ من نصّ الشاملة (INV-09 · D-268): الشاملةُ شاهدُ الفصل لا مصدرُ اللفظ. وهو جزئيٌّ عمداً:
ما شهد له الفاصلُ موضعاً موضعاً، لا الحاشيةُ كلُّها.
**`check`** (يجري في `trust`): المخزنُ يساوي اشتقاقَه بايتاً ببايت، ولا دعوى حيّة على موضعٍ `hashiya` من مصدر
الخرشي (فلا تعود النسبةُ بإعادة استخراجٍ أو بيد).
**`move`:** لكلّ دعوى حيّة على موضعٍ `hashiya`: موضعٌ جديدٌ على `src:hashiyat-al-adawi` **بالمقتطف نفسه وبصمته**
ومساره وصفحته، ودعوى جديدة على **القول نفسه** رتبتُها `R0` حتى يحكم التعدادُ البصريّ (D-141)، ومدقّقُها مدقّقُ
الأصل (سابقةُ `sharh_store restore`)، والقديمةُ تُقاعَد بسطرٍ يسمّي خَلَفها (INV-08). ثم تُحسب الرتب بـ`compute_rank`،
والمدوّنةُ تُحمَّل بعد الكتابة فإن فسدت أو احمرّ حارسٌ رُدّت الملفّات (‏`readings.write_successors`). معادٌ بلا أثر.

تشغيل: python -m fiqhlab_factory.hashiya build
       python -m fiqhlab_factory.hashiya check
       python -m fiqhlab_factory.hashiya move [--dry-run]
       ثم: python -m fiqhlab_factory.claims --lock
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from .arabic import normalize
from .claims import ROOT, load

SOURCE = "src:hashiyat-al-adawi"
PARENT = "src:al-kharshi"
NAME = SOURCE.split(":", 1)[1]
STORE = Path(__file__).resolve().parents[1] / "store"
SPEC = ROOT / "qa" / "hashiya_adawi.jsonl"
LOG = ROOT / "qa" / "hashiya_adawi_log.jsonl"
CLAIMS = ROOT / "claims"
REGIONS = ("hashiya", "matn")
RETIRE = "المقتطفُ من حاشية العدوي لا من شرح الخرشي (D-014، D-271)"


def _rows(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if path.exists() else []


def _dump(rows: list[dict]) -> str:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def load_spec(path: Path = SPEC) -> list[dict]:
    spec = _rows(path)
    errs, seen = [], set()
    for r in spec:
        miss = [k for k in ("locus", "page", "leaf", "excerpt", "region", "dalail") if r.get(k) in (None, "")]
        if miss:
            errs.append(f"صفّ {r.get('locus')} بلا {', '.join(miss)}")
        elif r["region"] not in REGIONS:
            errs.append(f"صفّ {r['locus']}: region «{r['region']}» ليس من {REGIONS}")
        if r.get("locus") in seen:
            errs.append(f"{r.get('locus')} مكرَّرٌ في المواصفة")
        seen.add(r.get("locus"))
    if errs:
        raise ValueError("؛ ".join(errs))
    return spec


def derive(store_dir: Path = STORE, spec_path: Path = SPEC) -> list[dict]:
    """مقاطعُ المخزن المشتقّ — حتميٌّ: المدخلاتُ نفسُها تعطي الناتجَ نفسَه بايتاً ببايت."""
    from .trust import literal_excerpt, load_store
    parent = load_store(PARENT, store_dir)
    spans: dict[tuple, list[tuple[int, str, dict]]] = {}
    errs = []
    for r in load_spec(spec_path):
        if r["region"] != "hashiya":
            continue
        probe = {"excerpt": r["excerpt"], "excerpt_hash": None, "path": None, "page": int(r["page"])}
        segs = [s for s in parent if s.get("page") == int(r["page"]) and s.get("leaf") == int(r["leaf"])
                and normalize(r["excerpt"]) in normalize(s["text"])]
        if not segs:
            errs.append(f"{r['locus']}: مقتطفُه ليس في مخزن الخرشي على ص{r['page']} (الورقة {r['leaf']})")
            continue
        seg = segs[0]
        from .trust import excerpt_hash
        probe.update(excerpt_hash=excerpt_hash(r["excerpt"]), path=seg["path"])
        lit = literal_excerpt(probe, [seg])
        if not lit:
            errs.append(f"{r['locus']}: لا يُستخرج لفظُه من مخزن الخرشي")
            continue
        pos = normalize(seg["text"]).find(normalize(lit))
        spans.setdefault((int(r["page"]), int(r["leaf"])), []).append((pos, lit, seg))
    if errs:
        raise ValueError("؛ ".join(errs))
    out = []
    for (page, leaf) in sorted(spans):
        items = sorted(spans[(page, leaf)], key=lambda x: (x[0], -len(x[1])))
        kept: list[tuple[int, str, dict]] = []
        for pos, lit, seg in items:
            if any(normalize(lit) in normalize(k[1]) for k in kept):
                continue
            kept = [k for k in kept if normalize(k[1]) not in normalize(lit)] + [(pos, lit, seg)]
        for pos, lit, seg in sorted(kept, key=lambda x: x[0]):
            row = {"path": seg["path"], "page": page, "leaf": leaf, "origin": "author", "text": lit}
            if seg.get("vol") is not None:
                row["vol"] = seg["vol"]
            out.append(row)
    return out


def build(store_dir: Path = STORE, spec_path: Path = SPEC) -> int:
    segs = derive(store_dir, spec_path)
    (store_dir / f"{NAME}.jsonl").write_text(_dump(segs), encoding="utf-8")
    return len(segs)


def check(store_dir: Path = STORE, spec_path: Path = SPEC, base: Path = CLAIMS) -> list[str]:
    """حارسُ الاشتقاق والنسبة."""
    spec = _rows(spec_path)
    if not spec:
        return []
    f = store_dir / f"{NAME}.jsonl"
    if not f.exists():
        return [f"{f.name}: المخزنُ المشتقّ غائب — شغّل: python -m fiqhlab_factory.hashiya build (D-271)"]
    try:
        segs = derive(store_dir, spec_path)
    except ValueError as e:
        return [f"{f.name}: لا يُشتقّ — {e}"]
    errs = []
    if f.read_text(encoding="utf-8") != _dump(segs):
        errs.append(f"{f.name}: لا يساوي اشتقاقَه من مخزن الخرشي ومواصفة الحاشية — شغّل build (D-271)")
    hashiya = {r["locus"] for r in spec if r.get("region") == "hashiya"}
    c = load(base)
    for k in c.of("Claim"):
        bad = sorted(hashiya & set(k.get("locus_ids", [])))
        if k.get("status") == "active" and bad:
            errs.append(f"{k['id']}: حيّةٌ على موضعٍ من حاشية العدوي منسوبٍ إلى الخرشي {bad} (D-014، D-271)")
    return errs


def plan_move(c, store_dir: Path = STORE, spec_path: Path = SPEC) -> tuple[list[dict], list[dict]]:
    """(المنقول، المتروكُ بسببه) — لا يكتب شيئاً."""
    from .readings import new_locus
    from .trust import load_store, verify_locus
    adawi = load_store(SOURCE, store_dir)
    if not adawi:
        raise SystemExit(f"✗ لا مخزن {NAME}.jsonl — شغّل build أوّلاً")
    todo, left = [], []
    for r in load_spec(spec_path):
        if r["region"] != "hashiya":
            continue
        loc = c.entities.get(r["locus"])
        if not loc or loc.get("source_id") != PARENT:
            left.append({"locus": r["locus"], "why": "ليس موضعاً على الخرشي"})
            continue
        if loc["excerpt"] != r["excerpt"]:
            left.append({"locus": r["locus"], "why": "مقتطفُ المواصفة غيرُ مقتطف الموضع"})
            continue
        nl = new_locus(loc, loc["excerpt"], SOURCE)
        why = verify_locus(nl, adawi)
        if why is not None:
            left.append({"locus": r["locus"], "why": f"لا يتحقّق في الحاشية — {why}"})
            continue
        for k in sorted(c.of("Claim"), key=lambda x: x["id"]):
            if k.get("status") != "active" or r["locus"] not in k.get("locus_ids", []):
                continue
            ids = [nl["id"] if x == r["locus"] else x for x in k["locus_ids"]]
            todo.append({"claim": k["id"], "qawl": k["subject_ref"], "new_loci": [nl], "locus_ids": ids,
                         "statement": (r.get("statements") or {}).get(k["id"]),
                         "why": f"الموضعُ نفسُه منسوباً إلى {SOURCE} بالمقتطف نفسه وبصمته، والفاصلُ {r['dalail']} "
                                f"(`hashiya move`، D-271)",
                         "retire": RETIRE, "page": loc.get("page"), "old_locus": r["locus"], "new_locus": nl["id"]})
    return todo, left


def move(base: Path = CLAIMS, store_dir: Path = STORE, spec_path: Path = SPEC, log: Path | None = LOG,
         stamp: str | None = None) -> dict:
    from .readings import write_successors
    c = load(base)
    if c.errors:
        raise SystemExit("✗ مدوّنة معطوبة:\n" + "\n".join(c.errors[:10]))
    todo, left = plan_move(c, store_dir, spec_path)
    stamp = stamp or time.strftime("%Y-%m-%d")
    res = write_successors(base, todo, stamp, store_dir) if todo else {"born": {}, "ranks": {}}
    if log is not None and todo:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            for t in todo:
                fh.write(json.dumps({"date": stamp, "op": "move", "from": t["claim"], "claim": res["born"][t["claim"]],
                                     "qawl": t["qawl"], "old_locus": t["old_locus"], "locus": t["new_locus"],
                                     "statement": t.get("statement"),
                                     "rank": list(res["ranks"].get(t["qawl"], ("", "")))}, ensure_ascii=False) + "\n")
    return {"moved": todo, "left": left, **res}


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else ""
    if cmd == "build":
        n = build()
        print(f"✓ {NAME}.jsonl: {n} مقطعاً")
        return 0
    if cmd == "check":
        errs = check()
        for e in errs:
            print(f"✗ {e}")
        if not errs:
            print(f"✓ {NAME}.jsonl يساوي اشتقاقَه، ولا دعوى حيّة على الحاشية منسوبةً إلى الخرشي")
        return 1 if errs else 0
    if cmd == "move":
        if "--dry-run" in argv:
            todo, left = plan_move(load(CLAIMS))
            st = {"moved": todo, "left": left, "born": {}, "ranks": {}}
        else:
            st = move()
        for t in st["moved"]:
            o, n = st["ranks"].get(t["qawl"], ("", ""))
            print(f"  + {st['born'].get(t['claim'], '…')} ⇐ {t['claim']} ص{t['page']} {t['qawl']} {o}→{n}"
                  + (f" «{t['statement']}»" if t.get("statement") else ""))
        for t in st["left"]:
            print(f"  · {t['locus']}: {t['why']}")
        print(f"✓ {'(تجربة) ' if '--dry-run' in argv else ''}نُقلت {len(st['moved'])} دعوى، وتُرك {len(st['left'])} موضعاً"
              f" — ثم: python -m fiqhlab_factory.claims --lock")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
