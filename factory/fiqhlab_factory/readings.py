"""تصحيحُ خطأ قراءةٍ مؤكَّد في المخزن، وخَلَفٌ لكلّ دعوى قام موضعُها على اللفظ الخاطئ (D-271) — حتميّ.

**العلّة:** القراءةُ الآليّة تُخطئ في حرفٍ أو كلمة («أوالد دس» والمطبوع «أو السدس»، «للأعلى الزوجين» والمطبوع
«إلا على الزوجين»)، فيدخل الخطأُ المخزنَ ثم المقتطفَ ثم الحزمة. ولا يصحّ تحريرُ المقتطف في مكانه: بصمتُه
ومعرّفُ موضعه مقفلان (INV-08)، ودعواه حُكم عليها بصرياً بلفظه القديم.

**المواصفة** `qa/store_readings.jsonl`: لكلّ تصحيحٍ صفٌّ
`{store, leaf, page, from, to, n, why, verified, loci: {معرّفُ الموضع: المقتطفُ المصحَّح}, statements?}` — و`verified` يسمّي
شاهدَه: صورةُ الورقة (`qa/audits/leaves/…`) أو نصُّ دلائل **للطبعة نفسها** بترقيمها (D-268 · P-018 §٥)؛
و`n` عددُ مرّات `from` في مقاطع الورقة (المتنُ ولمّةُ الحاشية قد يقرآن الكلمةَ نفسها خطأً مرّتين)؛
و`statements` ‏{دعوى: جملتُها المصحَّحة} لدعوى قرأ مستخرجُها الخطأَ في القائل نفسه («شهب» والمطبوع «ولأشهب»).

**`apply`** (الكلُّ أو لا شيء، ومعادٌ بلا أثر):
  ١. مقاطعُ الورقة في المخزن: `from` ⇐ `to` (ويُشترط أن يقع `n` مرّةً بالضبط، وألّا يبقى بعده).
  ٢. كلُّ موضعٍ في `loci`: موضعٌ جديدٌ على المصدر والمسار والصفحة نفسها **بالمقتطف المصحَّح** وبصمته، ومعرّفُه كما
     يكتبه الاستخراج (`sha1(المصدر|الصفحة|المقتطف المطبَّع)`)، ويُشترط أن يتحقّق على المخزن الجديد.
  ٣. كلُّ دعوى حيّةٍ على الموضع القديم: تُقاعَد بسطرٍ في `history` يسمّي خَلَفَها، وخَلَفُها دعوى جديدة على
     **القول نفسه** وبالجملة نفسها، مواضعُها مواضعُ الأصل والقديمُ مستبدَلٌ بالجديد، ورتبتُها `R0` حتى يحكم
     عليها التعدادُ البصريّ (D-141)، ومدقّقُها مدقّقُ الأصل (سابقةُ `sharh_store restore`: الجملةُ هي هي).
     ⛔ والموضعُ القديم والدعوى القديمة يبقيان (INV-08).
  ٤. ⛔ ولا يُقبل: موضعٌ حيٌّ على تلك الورقة ينكسر بالتصحيح ولم يُسمَّ في `loci` · موضعٌ مسمّى لا يتحقّق بعده.
  ٥. سطرٌ لكلّ تغييرٍ في `qa/store_readings_log.jsonl`.
**`check`** (يجري في `trust`): لا يعود `from` إلى ورقته في المخزن (إعادةُ الإدخال تمرّ بـ`ingest` الذي يطبّق
المواصفة)، ولا دعوى حيّة على موضعٍ مسمّى في `loci`.

تشغيل: python -m fiqhlab_factory.readings apply [--dry-run]
       python -m fiqhlab_factory.readings check
       ثم: python -m fiqhlab_factory.claims --lock
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

from .arabic import normalize
from .claims import ROOT, load

STORE = Path(__file__).resolve().parents[1] / "store"
SPEC = ROOT / "qa" / "store_readings.jsonl"
LOG = ROOT / "qa" / "store_readings_log.jsonl"
CLAIMS = ROOT / "claims"
BORN = "وُلدت من"   # علامةُ الخَلَف في `history` (كما في `sharh_store`)


def _rows(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if path.exists() else []


def _dump(rows: list[dict]) -> str:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def load_spec(path: Path = SPEC) -> list[dict]:
    spec = _rows(path)
    errs = []
    for r in spec:
        miss = [k for k in ("store", "leaf", "page", "from", "to", "n", "why", "verified") if r.get(k) in (None, "")]
        if miss:
            errs.append(f"صفّ {r.get('store')}/{r.get('leaf')} بلا {', '.join(miss)}")
        elif r["from"] == r["to"] or r["from"] in r["to"]:
            errs.append(f"صفّ {r['store']}/{r['leaf']}: `to` يحوي `from` — لا يُعرف أطُبّق أم لا")
    if errs:
        raise ValueError("؛ ".join(errs))
    return spec


def fix_segments(name: str, segs: list[dict], spec: list[dict] | None = None) -> list[dict]:
    """يطبّق تصحيحاتِ المخزن على مقاطعه (يقرؤها `ingest` فلا تعود القراءةُ الخاطئة بإعادة الإدخال) —
    ومقطعٌ صُحّح من قبل لا يتغيّر. ⛔ يرفع `ValueError` إن لم ينطبق صفّ."""
    spec = load_spec() if spec is None else spec
    out = [dict(s) for s in segs]
    errs = []
    for r in spec:
        if r["store"] != name:
            continue
        mine = [s for s in out if s.get("leaf") == int(r["leaf"])]
        n = sum(s["text"].count(r["from"]) for s in mine)
        if n == 0 and sum(s["text"].count(r["to"]) for s in mine):
            continue    # مطبَّقٌ من قبل
        if n != int(r["n"]):
            errs.append(f"{name}: الورقة {r['leaf']} فيها «{r['from']}» {n} مرّة لا {r['n']}")
            continue
        for s in mine:
            s["text"] = s["text"].replace(r["from"], r["to"])
    if errs:
        raise ValueError("؛ ".join(errs))
    return out


def locus_id(source: str, page, excerpt: str) -> str:
    """معرّفُ الموضع كما يكتبه الاستخراج."""
    return "loc:" + hashlib.sha1(f"{source}|{page}|{normalize(excerpt)}".encode()).hexdigest()[:16]


def new_locus(old: dict, excerpt: str, source: str | None = None) -> dict:
    from .trust import excerpt_hash
    src = source or old["source_id"]
    return {"entity": "Locus", "id": locus_id(src, old.get("page"), excerpt), "source_id": src, "path": old["path"],
            **({"vol": old["vol"]} if "vol" in old else {}), **({"page": old["page"]} if "page" in old else {}),
            "excerpt": excerpt, "excerpt_hash": excerpt_hash(excerpt)}


def successor_claim(k: dict, locus_ids: list[str], stamp: str, why: str, statement: str | None = None) -> dict:
    """خَلَفُ الدعوى: القولُ نفسُه، والجملةُ نفسُها (إلا ما سمّته المواصفة)، ومدقّقُ الأصل، ورتبةُ R0 (D-141)."""
    first = next(li for li in locus_ids if li not in k["locus_ids"])
    row = {"entity": "Claim", "id": "claim:" + hashlib.sha1(f"{first}|{k['subject_ref']}".encode()).hexdigest()[:16],
           "kind": k["kind"], "subject_ref": k["subject_ref"], "statement": statement or k["statement"],
           "locus_ids": locus_ids}
    for f in ("extractor", "verifier", "min_lens"):
        if f in k:
            row[f] = k[f]
    note = f" — والجملةُ «{k['statement']}» ⇐ «{statement}»" if statement and statement != k["statement"] else ""
    row.update({"trust": "R0", "status": "active",
                "history": [f"{stamp} {BORN} {k['id']} ({why}){note} — تنتظر التعدادَ البصريّ (D-141)"]})
    return row


def write_successors(base: Path, todo: list[dict], stamp: str, store_dir: Path = STORE,
                     before_errs: set | None = None) -> dict:
    """يكتب الخَلَف: لكلّ عنصرٍ `{claim, new_loci: [موضع], locus_ids, why, retire, statement?}` — الموضعُ الجديد
    والدعوى الجديدة بعد القديمة في ملفّها، والقديمةُ متقاعدة بسطرها، ومعرّفُ الخَلَف في `claims` القول.
    ثم تُحسب رتبُ الأقوال الملموسة بـ`compute_rank` وحده (D-025)، والمدوّنةُ تُحمَّل بعد الكتابة: فإن فسدت أو
    احمرّ حارسٌ لم يكن أحمر رُدّت الملفّات كلُّها."""
    from .trust import compute_rank, guard, verified_loci
    files = sorted(base.rglob("*.jsonl"))
    before = {f: f.read_text(encoding="utf-8") for f in files}
    if before_errs is None:
        before_errs = set(guard(load(base), store_dir))
    by_claim = {t["claim"]: t for t in todo}
    born: dict[str, str] = {}
    for f in files:
        rows = _rows(f)
        out, touched = [], False
        for r in rows:
            t = by_claim.get(r.get("id")) if r.get("entity") == "Claim" else None
            if t:
                nk = successor_claim(r, t["locus_ids"], stamp, t["why"], t.get("statement"))
                born[r["id"]] = nk["id"]
                r = dict(r, status="retired", history=list(r.get("history", [])) + [
                    f"{stamp} تقاعد: {t['retire']} — خَلَفُها {nk['id']}"])
                out.append(r)
                have = {x.get("id") for x in out} | {x.get("id") for x in rows}
                out += [nl for nl in t["new_loci"] if nl["id"] not in have]
                out.append(nk)
                touched = True
                continue
            out.append(r)
        if touched:
            f.write_text(_dump(out), encoding="utf-8")
    qawls = {}
    for t in todo:
        qawls.setdefault(t["qawl"], []).append(born[t["claim"]])
    for f in files:
        rows = _rows(f)
        changed = False
        for i, r in enumerate(rows):
            if r.get("entity") == "Qawl" and r["id"] in qawls:
                rows[i] = dict(r, claims=r["claims"] + [x for x in qawls[r["id"]] if x not in r["claims"]])
                changed = True
        if changed:
            f.write_text(_dump(rows), encoding="utf-8")

    def undo(why: list[str]):
        for f, text in before.items():
            f.write_text(text, encoding="utf-8")
        raise SystemExit("✗ فسدت المدوّنة فرُدّت الملفّات:\n" + "\n".join(why[:10]))

    c2 = load(base)
    if c2.errors:
        undo(c2.errors)
    ok = verified_loci(c2, store_dir)
    ranks = {}
    for f in files:
        rows = _rows(f)
        changed = False
        for r in rows:
            if r.get("entity") == "Qawl" and r["id"] in qawls:
                old = r["trust"]
                r["trust"] = compute_rank(c2, c2.entities[r["id"]], ok)
                ranks[r["id"]] = (old, r["trust"])
                changed |= old != r["trust"]
        if changed:
            f.write_text(_dump(rows), encoding="utf-8")
    c3 = load(base)
    new_errs = [e for e in (c3.errors or guard(c3, store_dir)) if e not in before_errs]
    if new_errs:
        undo(new_errs)
    return {"born": born, "ranks": ranks}


def plan(spec: list[dict], store_dir: Path = STORE, base: Path = CLAIMS) -> dict:
    """ما سيُكتب — يرفع `ValueError` قبل أيّ كتابة إن لم تنطبق المواصفة."""
    from .trust import load_store, verify_locus
    c = load(base)
    if c.errors:
        raise ValueError("مدوّنة معطوبة: " + "؛ ".join(c.errors[:5]))
    errs: list[str] = []
    stores: dict[str, list[dict]] = {}
    changes: list[dict] = []
    for name in sorted({r["store"] for r in spec}):
        old = load_store(f"src:{name}", store_dir)
        try:
            stores[name] = fix_segments(name, old, spec)
        except ValueError as e:
            errs.append(str(e))
            continue
        for r in spec:
            if r["store"] == name and any(a["text"] != b["text"] for a, b in zip(old, stores[name])
                                          if a.get("leaf") == int(r["leaf"])):
                changes.append({"op": "store", "store": name, "leaf": int(r["leaf"]), "from": r["from"],
                                "to": r["to"], "why": r["why"]})
    if errs:
        raise ValueError("؛ ".join(errs))
    live = {li for k in c.of("Claim") if k.get("status") == "active" for li in k.get("locus_ids", [])}
    named = {li for r in spec for li in (r.get("loci") or {})}
    todo: list[dict] = []
    for r in spec:
        src = f"src:{r['store']}"
        segs = stores[r["store"]]
        # ٤. موضعٌ حيٌّ على الورقة ينكسر بالتصحيح ولم يُسمَّ
        for loc in c.of("Locus"):
            if loc["source_id"] != src or loc["id"] not in live or loc["id"] in named or loc.get("page") != int(r["page"]):
                continue
            if verify_locus(loc, segs) is not None:
                errs.append(f"{loc['id']}: حيٌّ على ص{r['page']} وينكسر بتصحيح «{r['from']}» ولم يُسمَّ في `loci`")
        for li, excerpt in sorted((r.get("loci") or {}).items()):
            loc = c.entities.get(li)
            if not loc or c.types.get(li) != "Locus" or loc["source_id"] != src:
                errs.append(f"{li}: ليس موضعاً على {src}")
                continue
            nl = new_locus(loc, excerpt)
            why = verify_locus(nl, segs)
            if why is not None:
                errs.append(f"{li} ⇐ {nl['id']}: المقتطفُ المصحَّح لا يتحقّق — {why}")
                continue
            for k in sorted(c.of("Claim"), key=lambda x: x["id"]):
                if k.get("status") != "active" or li not in k.get("locus_ids", []):
                    continue
                ids = [nl["id"] if x == li else x for x in k["locus_ids"]]
                todo.append({"claim": k["id"], "qawl": k["subject_ref"], "new_loci": [nl], "locus_ids": ids,
                             "statement": (r.get("statements") or {}).get(k["id"]),
                             "why": f"المقتطفُ بقراءةٍ مصحَّحة «{r['from']}» ⇐ «{r['to']}» (`readings`، D-271)",
                             "retire": f"خطأُ قراءةٍ في المقتطف «{r['from']}» والمطبوعُ «{r['to']}» (D-271)",
                             "page": loc.get("page"), "old_locus": li, "new_locus": nl["id"]})
    if errs:
        raise ValueError("؛ ".join(errs))
    return {"stores": stores, "todo": todo, "changes": changes}


def apply(spec_path: Path = SPEC, store_dir: Path = STORE, base: Path = CLAIMS, log: Path | None = LOG,
          dry_run: bool = False, stamp: str | None = None) -> dict:
    spec = load_spec(spec_path)
    got = plan(spec, store_dir, base)
    if dry_run or not (got["changes"] or got["todo"]):
        return got
    from .trust import guard
    stamp = stamp or time.strftime("%Y-%m-%d")
    before_errs = set(guard(load(base), store_dir))
    store_before = {n: (store_dir / f"{n}.jsonl").read_text(encoding="utf-8") for n in got["stores"]}
    for name, segs in got["stores"].items():
        _write_atomic(store_dir / f"{name}.jsonl", _dump(segs))
    try:
        res = write_successors(base, got["todo"], stamp, store_dir, before_errs) if got["todo"] else {"born": {}, "ranks": {}}
    except SystemExit:
        for n, text in store_before.items():
            _write_atomic(store_dir / f"{n}.jsonl", text)
        raise
    got.update(res)
    if log is not None:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            for ch in got["changes"]:
                fh.write(json.dumps({"date": stamp, **ch}, ensure_ascii=False) + "\n")
            for t in got["todo"]:
                fh.write(json.dumps({"date": stamp, "op": "succeed", "from": t["claim"], "claim": res["born"][t["claim"]],
                                     "qawl": t["qawl"], "old_locus": t["old_locus"], "locus": t["new_locus"],
                                     "rank": list(res["ranks"].get(t["qawl"], ("", "")))}, ensure_ascii=False) + "\n")
    return got


def check(spec_path: Path = SPEC, store_dir: Path = STORE, base: Path = CLAIMS) -> list[str]:
    """حارسُ الرجوع: لا يعود اللفظُ الخاطئ إلى ورقته، ولا دعوى حيّة على موضعٍ صُحّح."""
    try:
        spec = load_spec(spec_path)
    except ValueError as e:
        return [f"readings: {e}"]
    if not spec:
        return []
    from .trust import load_store
    errs: list[str] = []
    cache: dict[str, list[dict]] = {}
    for r in spec:
        segs = cache.setdefault(r["store"], load_store(f"src:{r['store']}", store_dir))
        n = sum(s["text"].count(r["from"]) for s in segs if s.get("leaf") == int(r["leaf"]))
        if n:
            errs.append(f"{r['store']}: الورقة {r['leaf']} عاد فيها «{r['from']}» والمطبوعُ «{r['to']}» (D-271) — "
                        f"شغّل: python -m fiqhlab_factory.readings apply")
    named = {li for r in spec for li in (r.get("loci") or {})}
    c = load(base)
    for k in c.of("Claim"):
        if k.get("status") == "active" and named & set(k.get("locus_ids", [])):
            errs.append(f"{k['id']}: حيّةٌ على موضعٍ مقتطفُه بقراءةٍ خاطئة {sorted(named & set(k['locus_ids']))} (D-271)")
    return errs


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "check"
    if cmd == "apply":
        try:
            got = apply(dry_run="--dry-run" in argv)
        except ValueError as e:
            print(f"✗ لا يُكتب شيء: {e}", file=sys.stderr)
            return 2
        for ch in got["changes"]:
            print(f"  ✎ {ch['store']} الورقة {ch['leaf']}: «{ch['from']}» ⇐ «{ch['to']}»")
        for t in got["todo"]:
            o, n = got.get("ranks", {}).get(t["qawl"], ("", ""))
            print(f"  + {got.get('born', {}).get(t['claim'], '…')} ⇐ {t['claim']} ص{t['page']} {t['qawl']} {o}→{n}")
        print(f"✓ readings{' (جافّ)' if '--dry-run' in argv else ''}: {len(got['changes'])} تصحيحاً في المخزن، "
              f"و{len(got['todo'])} دعوى لها خَلَف — ثم: python -m fiqhlab_factory.claims --lock")
        return 0
    errs = check()
    for e in errs:
        print(f"✗ {e}")
    if not errs:
        print("✓ تصحيحاتُ القراءة منطبقةٌ على المخزن، ولا دعوى حيّة على لفظٍ خاطئ (D-271)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
