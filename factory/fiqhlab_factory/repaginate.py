"""تصحيحُ رقم الصفحة المطبوع لأوراقٍ بعينها في المخزن ومواضعه (D-154) — حتميٌّ، والمقتطفاتُ لا تُمسّ.

**العلّة:** `ingest.segments` يرقّم الصفحةَ بإزاحة الأغلبية بين الورقة والصفحة في الجوار، ويُسقط قراءةَ
الرقم المطبوع إذا خالفتها. فإذا كرّر المسحُ ورقةً وأسقط أخرى (مسحُ المغني ج7: الورقتان 126 و128 نسختان
من ص124، و127 و129 من ص125، وص122 وص123 غائبتان) صارت القراءةُ الصحيحة («١٢٤» و«١٢٥») «خطأَ قراءة»
تُصحَّح بالإزاحة إلى ص122 وص123 — صفحتين لا وجود لهما في المسح. فيرى المستخدمُ رقمَ صفحةٍ خاطئاً.

**المواصفة** `qa/repaginate.jsonl`: لكلّ ورقةٍ صفٌّ `{store, leaf, from, to, why, verified}` — والتحقّقُ
بصريٌّ من صورة الورقة (`qa/audits/leaves/<store>/<leaf>.jpg`) وليس من الإزاحة.

**`apply`** (الكلُّ أو لا شيء، ومعادٌ بلا أثر):
  ١. مقاطعُ الورقة في المخزن: صفحتُها `from` ⇐ `to` (ولا يُقبل مقطعٌ بصفحةٍ ثالثة).
  ٢. المخازنُ المشتقّة منه (‏«الشرح الكبير» من مقاطع `other_work` في المغني، D-148) تُعاد بنفس الاشتقاق.
  ٣. صفوفُ مواصفة إعادة الوسم (`qa/store_retag.jsonl`) المفتاحُ فيها (الصفحة، الورقة) ⇐ الصفحةُ الجديدة.
  ٤. كلُّ موضعٍ على المصدر أو مشتقّه صفحتُه `from` ومقتطفُه **في مقاطع تلك الورقة وحدها** ⇐ `page: to`.
     ⛔ المعرّفُ لا يتغيّر (INV-08) ولو كان أصلُه بصمةً فيها الصفحة؛ والمقتطفُ وبصمتُه لا يُمسّان؛ ويُشترط أن
     يتحقّق الموضعُ (`trust.verify_locus`) على المخزن الجديد كما كان يتحقّق على القديم.
  ٥. سطرٌ لكلّ تغييرٍ في `qa/repaginate_log.jsonl` (إلحاقيّ) بسببه من المواصفة.
**`check`** (يجري في `trust`): لا مقطعَ لورقةٍ في المواصفة بغير صفحتها المصحَّحة، ولا موضعَ بقي على
صفحتها القديمة ومقتطفُه فيها — فإعادةُ الإدخال بلا المواصفة تُرى ولا تمرّ.

تشغيل: python -m fiqhlab_factory.repaginate apply [--dry-run]
       python -m fiqhlab_factory.repaginate check
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from .arabic import normalize
from .claims import ROOT

STORE = Path(__file__).resolve().parents[1] / "store"
SPEC = ROOT / "qa" / "repaginate.jsonl"
LOG = ROOT / "qa" / "repaginate_log.jsonl"
RETAG_SPEC = ROOT / "qa" / "store_retag.jsonl"
CLAIMS = ROOT / "claims"
# المخزنُ ⇐ المخازنُ المشتقّة منه حتمياً (ورقتُها وصفحتُها من مقاطعه)
DERIVED = {"al-mughni": ("al-sharh-al-kabir",)}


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
    seen = set()
    for r in spec:
        miss = [k for k in ("store", "leaf", "from", "to", "why", "verified") if r.get(k) in (None, "")]
        if miss:
            errs.append(f"صفّ المواصفة {r.get('store')}/{r.get('leaf')} بلا {', '.join(miss)}")
        if (r.get("store"), r.get("leaf")) in seen:
            errs.append(f"الورقة {r.get('leaf')} مكرّرة في المواصفة")
        seen.add((r.get("store"), r.get("leaf")))
    if errs:
        raise ValueError("؛ ".join(errs))
    return spec


def pins(name: str, path: Path = SPEC) -> dict[int, int]:
    """{الورقة: الصفحةُ المطبوعة} لمخزنٍ — يقرؤها `ingest` فلا تُصحَّح القراءةُ الصحيحة بالإزاحة من جديد."""
    return {int(r["leaf"]): int(r["to"]) for r in _rows(path) if r.get("store") == name}


def _sources(name: str) -> dict[str, str]:
    """{معرّفُ المصدر: اسمُ مخزنه} للمخزن ومشتقّاته."""
    return {f"src:{n}": n for n in (name, *DERIVED.get(name, ()))}


def _excerpt_leaves(locus: dict, segs: list[dict]) -> set:
    """الأوراقُ التي يقع فيها مقتطفُ الموضع على صفحته ومساره."""
    needle = normalize(locus["excerpt"])
    return {s.get("leaf") for s in segs
            if s.get("page") == locus.get("page") and s["path"][:len(locus["path"])] == locus["path"]
            and needle in normalize(s["text"])}


def plan(spec: list[dict], store_dir: Path = STORE, claims_dir: Path = CLAIMS,
         retag_spec: Path = RETAG_SPEC) -> dict:
    """ما سيُكتب — يرفع `ValueError` قبل أيّ كتابة إن لم تنطبق المواصفة."""
    from .sharh_store import derive
    from .trust import verify_locus

    errs: list[str] = []
    stores: dict[str, list[dict]] = {}
    old: dict[str, list[dict]] = {}
    changes: list[dict] = []
    for row in spec:
        name, leaf, a, b = row["store"], int(row["leaf"]), int(row["from"]), int(row["to"])
        segs = stores.setdefault(name, [dict(s) for s in _rows(store_dir / f"{name}.jsonl")])
        old.setdefault(name, _rows(store_dir / f"{name}.jsonl"))
        mine = [s for s in segs if s.get("leaf") == leaf]
        if not mine:
            errs.append(f"{name}: لا مقاطع للورقة {leaf} في المخزن")
            continue
        odd = sorted({s.get("page") for s in mine} - {a, b}, key=str)
        if odd:
            errs.append(f"{name}: الورقة {leaf} على الصفحة {odd} لا على {a} ولا {b} — المواصفةُ لا تنطبق")
            continue
        n = sum(1 for s in mine if s.get("page") == a)
        for s in mine:
            s["page"] = b
        if n:
            changes.append({"op": "store", "store": name, "leaf": leaf, "from": a, "to": b, "segments": n,
                            "why": row["why"]})
    if errs:
        raise ValueError("؛ ".join(errs))

    # ٢. المخازنُ المشتقّة: الاشتقاقُ نفسُه على المخزن الجديد (في مجلّدٍ مؤقّتٍ لا يُكتب فيه المخزنُ الحقيقيّ)
    derived: dict[str, list[dict]] = {}
    import tempfile
    for name, segs in stores.items():
        for dn in DERIVED.get(name, ()):
            with tempfile.TemporaryDirectory() as tmp:
                Path(tmp, f"{name}.jsonl").write_text(_dump(segs), encoding="utf-8")
                got, _ = derive(Path(tmp), spec_path=_retag_tmp(retag_spec, spec, Path(tmp)))
            derived[dn] = got
            before = _rows(store_dir / f"{dn}.jsonl")
            for row in spec:
                if row["store"] != name:
                    continue
                n = sum(1 for s in before if s.get("leaf") == int(row["leaf"]) and s.get("page") == int(row["from"]))
                if n:
                    changes.append({"op": "store", "store": dn, "leaf": int(row["leaf"]), "from": int(row["from"]),
                                    "to": int(row["to"]), "segments": n, "derived_from": name, "why": row["why"]})

    # ٣. مواصفةُ إعادة الوسم
    retag_rows = _rows(retag_spec)
    retag_new = [dict(r) for r in retag_rows]
    for r in retag_new:
        for row in spec:
            if r.get("store") == row["store"] and r.get("leaf") == int(row["leaf"]) and r.get("page") == int(row["from"]):
                r["page"] = int(row["to"])
                changes.append({"op": "retag_spec", "store": row["store"], "leaf": int(row["leaf"]),
                                "from": int(row["from"]), "to": int(row["to"]), "why": row["why"]})

    # ٤. المواضع
    old_by = {**{n: old[n] for n in old}, **{dn: _rows(store_dir / f"{dn}.jsonl") for dn in derived}}
    new_by = {**stores, **derived}
    files: dict[Path, list[dict]] = {}
    claims_of: dict[str, list[str]] = {}
    all_rows = {f: _rows(f) for f in sorted(claims_dir.rglob("*.jsonl"))}
    for rows in all_rows.values():
        for r in rows:
            if r.get("entity") == "Claim":
                for lid in r.get("locus_ids", []):
                    claims_of.setdefault(lid, []).append(r["id"])
    for f, rows in all_rows.items():
        for r in rows:
            if r.get("entity") != "Locus":
                continue
            for row in spec:
                srcs = _sources(row["store"])
                if r.get("source_id") not in srcs or r.get("page") != int(row["from"]):
                    continue
                sname = srcs[r["source_id"]]
                leaves = _excerpt_leaves(r, old_by.get(sname, []))
                if int(row["leaf"]) not in leaves:
                    continue
                if leaves - {int(x["leaf"]) for x in spec if x["store"] == row["store"] and int(x["from"]) == r["page"]}:
                    errs.append(f"{r['id']}: مقتطفُه على ص{r['page']} في أوراقٍ أخرى {sorted(leaves, key=str)} — يُحسم بيد")
                    continue
                was = verify_locus(r, old_by.get(sname, []))
                moved = dict(r, page=int(row["to"]))
                now = verify_locus(moved, new_by.get(sname, []))
                if now is not None and was is None:
                    errs.append(f"{r['id']}: يتحقّق على ص{row['from']} ولا يتحقّق على ص{row['to']}: {now}")
                    continue
                r["page"] = int(row["to"])
                files[f] = rows
                changes.append({"op": "locus", "locus": r["id"], "source": r["source_id"], "leaf": int(row["leaf"]),
                                "from": int(row["from"]), "to": int(row["to"]),
                                "claims": sorted(claims_of.get(r["id"], [])), "why": row["why"]})
                break
    if errs:
        raise ValueError("؛ ".join(errs))
    return {"stores": {**stores, **derived}, "retag": retag_new if retag_new != retag_rows else None,
            "files": files, "changes": changes}


def _retag_tmp(retag_spec: Path, spec: list[dict], tmp: Path) -> Path:
    """نسخةٌ مؤقّتةٌ من مواصفة إعادة الوسم بالصفحات المصحَّحة — ليشتقّ `derive` على المخزن الجديد."""
    rows = [dict(r) for r in _rows(retag_spec)]
    for r in rows:
        for row in spec:
            if r.get("store") == row["store"] and r.get("leaf") == int(row["leaf"]) and r.get("page") == int(row["from"]):
                r["page"] = int(row["to"])
    p = tmp / "store_retag.jsonl"
    p.write_text(_dump(rows), encoding="utf-8")
    return p


def apply(spec_path: Path = SPEC, store_dir: Path = STORE, claims_dir: Path = CLAIMS,
          retag_spec: Path = RETAG_SPEC, log: Path | None = LOG, dry_run: bool = False,
          stamp: str | None = None) -> list[dict]:
    spec = load_spec(spec_path)
    got = plan(spec, store_dir, claims_dir, retag_spec)
    changes = got["changes"]
    if dry_run or not changes:
        return changes
    for name, segs in got["stores"].items():
        text = _dump(segs)
        p = store_dir / f"{name}.jsonl"
        if not p.exists() or p.read_text(encoding="utf-8") != text:
            _write_atomic(p, text)
    if got["retag"] is not None:
        _write_atomic(retag_spec, _dump(got["retag"]))
    for f, rows in got["files"].items():
        _write_atomic(f, _dump(rows))
    if log is not None:
        stamp = stamp or time.strftime("%Y-%m-%d")
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            for c in changes:
                fh.write(json.dumps({"date": stamp, **c}, ensure_ascii=False) + "\n")
    return changes


def check(spec_path: Path = SPEC, store_dir: Path = STORE, claims_dir: Path = CLAIMS) -> list[str]:
    """حارسُ الرجوع: المواصفةُ منطبقةٌ على المخزن ومشتقّاته ومواضعه."""
    try:
        spec = load_spec(spec_path)
    except ValueError as e:
        return [f"repaginate: {e}"]
    errs: list[str] = []
    cache: dict[str, list[dict]] = {}
    for row in spec:
        for name in (row["store"], *DERIVED.get(row["store"], ())):
            segs = cache.setdefault(name, _rows(store_dir / f"{name}.jsonl"))
            bad = sorted({s.get("page") for s in segs if s.get("leaf") == int(row["leaf"])} - {int(row["to"])}, key=str)
            if bad:
                errs.append(f"{name}: الورقة {row['leaf']} على ص{bad} والمطبوعُ فيها ص{row['to']} "
                            f"(D-154) — شغّل: python -m fiqhlab_factory.repaginate apply")
    if errs:
        return errs
    try:
        left = [c for c in plan(spec, store_dir, claims_dir)["changes"] if c["op"] == "locus"]
    except ValueError as e:
        return [f"repaginate: {e}"]
    return [f"{c['locus']}: على ص{c['from']} ومقتطفُه في الورقة {c['leaf']} المطبوعِ فيها ص{c['to']} (D-154)"
            for c in left]


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "check"
    if cmd == "apply":
        try:
            changes = apply(dry_run="--dry-run" in argv)
        except ValueError as e:
            print(f"✗ لا يُكتب شيء: {e}", file=sys.stderr)
            return 2
        by = {}
        for c in changes:
            by[c["op"]] = by.get(c["op"], 0) + 1
        print(f"✓ repaginate{' (جافّ)' if '--dry-run' in argv else ''}: {by or 'لا تغيير'}")
        for c in changes:
            print("  ", json.dumps({k: v for k, v in c.items() if k != "why"}, ensure_ascii=False))
        return 0
    errs = check()
    for e in errs:
        print(f"✗ {e}")
    if not errs:
        print("✓ ترقيمُ الأوراق المصحَّحة منطبقٌ على المخزن ومواضعه (D-154)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
