"""«الشرح الكبير» مصدراً مستقلاً (D-148 · P-012 §«الشرح الكبير») — مخزنٌ مشتقٌّ حتمياً واستعادةُ دعاواه.

**العلّة:** طبعةُ المنار تطبع «المغني» أعلى الصفحة و«الشرح الكبير» تحت خطٍّ فاصل، ونصُّ الشرح محفوظٌ في
`store/al-mughni.jsonl` موسوماً `other_work` (D-014 · D-131). فلمّا أُعيد وسمُه تقاعدت دعاوى مقتطفُها منه
(«المقتطف من الشرح الكبير لا من متن المغني»)، وسقط بذلك معسكراتٌ كاملة (التشريكُ في المشتركة، D-133).
والمقتطفُ صحيحٌ نصّاً، والخطأُ في **نسبته إلى المغني** وحدها: فهو يُنسب إلى كتابه.

**`build`:** المخزنُ `store/al-sharh-al-kabir.jsonl` = مقاطعُ `other_work` من مخزن المغني **بعد** تطبيق
مواصفة إعادة الوسم (‏`qa/store_retag.jsonl`، المشتقّة من قرارات `qa/store_retag/decide.json`)، موسومةً
`author` (فهي متنُ مؤلّفها)، بمسارها وصفحتها وورقتها ونصّها كما هي حرفاً. ⛔ وتُستبعد:
  ١. الصفحاتُ المعكوسة (‏`qa/store_retag/reverse.json`): متنُ المغني فيها موسومٌ `other_work`؛
  ٢. الصفحاتُ متأخّرةُ الحدّ (صفوفُ المواصفة التي كان فيها `other_work` قبل الإصلاح بعد الخطّ الحقيقيّ):
     حدُّها مُصلَحٌ بمرسى واحد، ولا يُؤمن ما حوله؛
  ٣. الصفحاتُ التي حدُّها وسطَ السطر (قرارُها في `decide.json` مرسىً نصّيّ `@…`: ص65 وص177)؛
  ٤. ما قبل الصفحة 1 (المقدّمة والفهارس).
⛔ وقبل البناء تُفحص اتّساقاتُ الملفّات الثلاثة (الكلُّ أو لا شيء): كلُّ صفٍّ في المواصفة قرارُه حدٌّ أو مرسى،
وكلُّ قرارِ حدٍّ له صفّ، والمعكوسُ في القرارات هو المعكوسُ في `reverse.json` ورقةً بورقة.

**`check`:** حارسٌ (يجري في `trust`): المخزنُ على القرص يساوي الاشتقاقَ من جديد بايتاً ببايت.

**`restore`:** لكلّ دعوى تقاعدت بسبب الشرح الكبير (صنفُ `sharh_kabir` في `camps.CAUSES`): موضعٌ جديدٌ على
`src:al-sharh-al-kabir` **بالمقتطف نفسه وبصمته** والمسارِ والصفحة نفسيهما، ومعرّفُه كما يكتبه الاستخراج
(‏`sha1(المصدر|الصفحة|المقتطف المطبَّع)`)، ودعوى جديدةٌ على **القول نفسه** بمعرّفٍ من موضعها وقولها،
حالتُها `active` ورتبتُها `R0` (لم يُحكم عليها بصرياً بعد، D-141)، ومدقّقُها مدقّقُ الأصل منسوخاً لأنّ
الجملةَ والمقتطفَ هما هما (سابقةُ `curate rehome`). والمتقاعدُ يبقى كما هو (INV-08).
⛔ ولا يُستعاد: موضعٌ لا يتحقّق في المخزن الجديد (صفحةٌ مستبعدة، أو مقتطفٌ يعبر الخطّ) · قولٌ مسألتُه
متقاعدة · قولٌ له خَلَفٌ حيٌّ أو ردَّه حَكَمٌ أو إنسان · دعوى أصلُها لم يوافق مدقّقُها. والسببُ مسجَّلٌ لكلٍّ.
ثم تُحسب رتبُ الأقوال الملموسة بـ`trust.compute_rank` وحده (D-025)، وتُكتب صفوفُ جدول القرار الناقصة
(‏`review.restore_tables`)، والمدوّنةُ تُحمَّل بعد الكتابة فإن فسدت رُدّت الملفّات. معادٌ بلا أثر.

تشغيل: python -m fiqhlab_factory.sharh_store build
       python -m fiqhlab_factory.sharh_store check
       python -m fiqhlab_factory.sharh_store restore [--dry-run] [--masala M ...]
       ثم: python -m fiqhlab_factory.claims --lock
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

from .arabic import normalize
from .claims import ROOT, load

SOURCE = "src:al-sharh-al-kabir"
PARENT = "src:al-mughni"
NAME = SOURCE.split(":", 1)[1]
PARENT_NAME = PARENT.split(":", 1)[1]
STORE = Path(__file__).resolve().parents[1] / "store"
SPEC = ROOT / "qa" / "store_retag.jsonl"
DECIDE = ROOT / "qa" / "store_retag" / "decide.json"
REVERSE = ROOT / "qa" / "store_retag" / "reverse.json"
LOG = ROOT / "qa" / "sharh_restore_log.jsonl"
VERSION = "sharh_store.v1"
BORN = "وُلدت من"   # علامةُ الدعوى المستعادة في `history` (ومنها تُعرف الإعادة فلا تتكرّر)


def _rows(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if path.exists() else []


# ══ الاشتقاق ═════════════════════════════════════════════════════════════════════════════════

def excluded_pages(spec: list[dict], decide: dict, reverse: list[dict]) -> dict[int, str]:
    """{الصفحة: سببُ استبعادها} — بعد فحص اتّساق الملفّات الثلاثة (يرفع `ValueError` عند أيّ خُلف)."""
    errs: list[str] = []
    by_leaf = {int(k): v for k, v in decide.items()}
    rev_decide = {leaf for leaf, v in by_leaf.items() if isinstance(v, str) and v.startswith("rev")}
    rev_file = {int(r["leaf"]) for r in reverse}
    if rev_decide != rev_file:
        errs.append(f"المعكوسُ في decide.json {sorted(rev_decide)} ≠ reverse.json {sorted(rev_file)}")
    cut = {leaf for leaf, v in by_leaf.items() if isinstance(v, int) or (isinstance(v, str) and v.startswith("@"))}
    spec_leaves = {int(r["leaf"]) for r in spec}
    if cut != spec_leaves:
        errs.append(f"قراراتُ الحدّ بلا صفّ مواصفة {sorted(cut - spec_leaves)} · وصفوفٌ بلا قرار {sorted(spec_leaves - cut)}")
    if errs:
        raise ValueError("؛ ".join(errs))
    out: dict[int, str] = {}
    for r in reverse:
        out[int(r["page"])] = "معكوسة: متنُ المغني موسومٌ other_work (reverse.json)"
    for r in spec:
        v = by_leaf[int(r["leaf"])]
        if isinstance(v, str) and v.startswith("@"):
            out.setdefault(int(r["page"]), "الحدُّ وسطَ السطر (decide.json: مرسىً نصّيّ)")
        elif r.get("store_first_other_work_line") is not None:
            out.setdefault(int(r["page"]), "متأخّرةُ الحدّ قبل الإصلاح (store_retag.jsonl)")
    return out


def derive(store_dir: Path = STORE, spec_path: Path = SPEC, decide_path: Path = DECIDE,
           reverse_path: Path = REVERSE) -> tuple[list[dict], dict]:
    """(مقاطعُ المخزن المشتقّ، إحصاءٌ) — حتميٌّ: المدخلاتُ نفسُها تعطي الناتجَ نفسَه بايتاً ببايت."""
    from .retag import plan
    spec = [r for r in _rows(spec_path) if r.get("store") == PARENT_NAME]
    decide = json.loads(decide_path.read_text(encoding="utf-8"))
    reverse = json.loads(reverse_path.read_text(encoding="utf-8"))
    skip = excluded_pages(spec, decide, reverse)
    # «بعد قرارات decide.json»: المواصفةُ تُطبَّق في الذاكرة (لا يُكتب شيء)؛ ومخزنٌ طُبّقت عليه لا يتغيّر
    stores, _ = plan(spec, store_dir) if spec else ({}, [])
    segs = stores.get(PARENT_NAME) or _rows(store_dir / f"{PARENT_NAME}.jsonl")
    out: list[dict] = []
    stats = {"pages": set(), "skipped_pages": {}, "chars": 0}
    for s in segs:
        if s.get("origin") != "other_work" or s.get("page") is None or s["page"] < 1:
            continue
        if s["page"] in skip:
            stats["skipped_pages"][s["page"]] = skip[s["page"]]
            continue
        seg = {"path": s["path"], "page": s["page"], "leaf": s.get("leaf"), "origin": "author", "text": s["text"]}
        if s.get("vol") is not None:
            seg["vol"] = s["vol"]
        out.append(seg)
        stats["pages"].add(s["page"])
        stats["chars"] += len(s["text"])
    # D-292: مقاطعُ صفٍّ مسجَّلٍ في `dalail_books.json` (نصُّ دلائل 1153 للطبعة نفسها، ‏`dalail_store ingest`) ليست من
    #   مخزن المغني فلا تُشتقّ منه، وتبقى كما أدخلها مُدخِلُها بعد المشتقّ وبترتيبها — ولا يُقبل منها إلا ما يحمل شاهدَه.
    out += [r for r in _rows(store_dir / f"{NAME}.jsonl") if r.get("dalail")]
    return out, {"segments": len(out), "pages": len(stats["pages"]), "chars": stats["chars"],
                 "skipped_pages": dict(sorted(stats["skipped_pages"].items())), "excluded": dict(sorted(skip.items()))}


def _dump(rows: list[dict]) -> str:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def build(store_dir: Path = STORE, **kw) -> dict:
    segs, stats = derive(store_dir, **kw)
    (store_dir / f"{NAME}.jsonl").write_text(_dump(segs), encoding="utf-8")
    return stats


def check(store_dir: Path = STORE, **kw) -> list[str]:
    """حارسُ الاشتقاق: المخزنُ على القرص هو اشتقاقُ اليوم (لا تحريرَ يدويّاً ولا مخزنَ قديماً)."""
    f = store_dir / f"{NAME}.jsonl"
    if not f.exists():
        return [f"{f.name}: المخزنُ المشتقّ غائب — شغّل: python -m fiqhlab_factory.sharh_store build (D-148)"]
    try:
        segs, _ = derive(store_dir, **kw)
    except (ValueError, SystemExit) as e:
        return [f"{f.name}: لا يُشتقّ — {e}"]
    if f.read_text(encoding="utf-8") != _dump(segs):
        return [f"{f.name}: لا يساوي اشتقاقَه من مخزن المغني وقرارات الوسم — شغّل build (D-147)"]
    return []


# ══ الاستعادة ════════════════════════════════════════════════════════════════════════════════

def known_defects(qa: Path = ROOT / "qa") -> dict[str, str]:
    """{دعوى: عيبٌ مسجَّلٌ فيها} — ⛔ التقاعدُ بالشرح «أزال» عيوباً في المضمون لا في النسبة، فإحياؤها يُحييها:
    دعوى أعادها مسحٌ إلى الصياغة (‏`recast_requeue.jsonl`، فحسمها `finalize` بـ«زال العيب بإصلاحٍ آخر»)، أو حكم
    عليها مدقّقٌ بصريٌّ حكماً غيرَ `correct` في ورقةٍ حقيقيّة (لا مزوّرة) من `qa/audits/*.jsonl`."""
    out: dict[str, str] = {}
    for r in _rows(qa / "recast_requeue.jsonl"):
        if r.get("claim"):
            out.setdefault(r["claim"], f"أعادها مسحٌ إلى الصياغة: {str(r.get('why', ''))[:80]}")
    for f in sorted((qa / "audits").glob("*.jsonl")):
        if f.name == "log.jsonl":
            continue
        for r in _rows(f):
            if r.get("_forge") or r.get("withdrawn") or not r.get("claim") or "verdict" not in r:
                continue
            if r["verdict"] not in ("correct", None, ""):
                out.setdefault(r["claim"], f"حكمٌ بصريّ «{r['verdict']}» في {f.stem}: {str(r.get('note') or '')[:60]}")
    return out


def _sharh_pat():
    from .camps import CAUSES
    return dict(CAUSES)["sharh_kabir"]


def _blocked_qawl(c, q: dict) -> str | None:
    """سببٌ يمنع إحياءَ القول، أو None."""
    from .camps import CAUSES, SUCCEEDED, successors
    m = c.entities.get(q.get("masala_id"), {})
    if m.get("status") == "retired":
        return f"مسألتُه متقاعدة ({', '.join(t for t in m.get('tags', []) if str(t).startswith('merged_into:')) or 'retired'})"
    for cid in q.get("claims", []):
        k = c.entities.get(cid, {})
        for h in k.get("history", []):
            for kind, pat in CAUSES:
                if not pat.search(h):
                    continue
                if kind in ("arbiter_reject", "human_reject"):
                    return f"ردّه حكمٌ ({kind}) في {cid}"
                if kind in SUCCEEDED and successors(kind, h):
                    return f"له خَلَفٌ ({kind}) في {cid}"
    return None


def plan_restore(c, store_dir: Path = STORE, masail: set[str] | None = None,
                 defects: dict[str, str] | None = None, exclude=()) -> tuple[list[dict], list[dict]]:
    """(المستعادُ، المتروكُ بسببه) — لا يكتب شيئاً. و`exclude` مسائلُ تحجبها بوّابةُ الحرّاس (‏`gated_plan`)،
    قائمةً أو {مسألة: أسباب}."""
    from .trust import excerpt_hash, load_store, verify_locus
    pat = _sharh_pat()
    defects = known_defects() if defects is None else defects
    mughni = load_store(PARENT, store_dir)
    sharh = load_store(SOURCE, store_dir)
    if not sharh:
        raise SystemExit(f"✗ لا مخزن {NAME}.jsonl — شغّل build أوّلاً")
    born = {h.split(BORN, 1)[1].split()[0] for k in c.of("Claim") for h in k.get("history", []) if BORN in h}
    todo, left = [], []
    for k in sorted(c.of("Claim"), key=lambda x: x["id"]):
        if k.get("status") != "retired" or not any(pat.search(h) for h in k.get("history", [])):
            continue
        q = c.entities.get(k["subject_ref"])
        mid = (q or {}).get("masala_id", "")
        if masail is not None and mid not in masail:
            continue
        base = {"claim": k["id"], "qawl": k["subject_ref"], "masala": mid}
        if k["id"] in born:
            continue   # استُعيدت من قبل: لا أثر
        if q is None or c.types.get(k["subject_ref"]) != "Qawl":
            left.append({**base, "why": "صاحبُها ليس قولاً"})
            continue
        if not (k.get("verifier") or {}).get("agree"):
            left.append({**base, "why": "مدقّقُ الأصل لم يوافق"})
            continue
        if mid in exclude:
            why = sorted(exclude[mid])[0] if isinstance(exclude, dict) and exclude[mid] else "حارسُ إصدار"
            left.append({**base, "why": f"إحياؤها يُحمِر حارسَ إصدار — تنتظر صياغتَها أوّلاً ({why})"})
            continue
        if k["id"] in defects:
            left.append({**base, "why": f"عيبٌ مسجَّل: {defects[k['id']]}"})
            continue
        why = _blocked_qawl(c, q)
        if why:
            left.append({**base, "why": why})
            continue
        new_loci, ids, moved, bad = [], [], 0, None
        for li in k["locus_ids"]:
            loc = c.entities[li]
            if loc["source_id"] != PARENT:
                if verify_locus(loc, load_store(loc["source_id"], store_dir)) is not None:
                    bad = f"{li}: موضعٌ من مصدرٍ آخر لا يتحقّق"
                    break
                ids.append(li)
                continue
            r = verify_locus(loc, mughni)
            if r is None:
                ids.append(li)          # بقي في متن المغني: يُحمل كما هو
                continue
            if excerpt_hash(loc["excerpt"]) != loc["excerpt_hash"]:
                bad = f"{li}: بصمةُ المقتطف لا تطابق نصّه"
                break
            nl = {"entity": "Locus", "id": "loc:" + hashlib.sha1(
                      f"{SOURCE}|{loc.get('page')}|{normalize(loc['excerpt'])}".encode()).hexdigest()[:16],
                  "source_id": SOURCE, "path": loc["path"],
                  **({"vol": loc["vol"]} if "vol" in loc else {}), **({"page": loc["page"]} if "page" in loc else {}),
                  "excerpt": loc["excerpt"], "excerpt_hash": loc["excerpt_hash"]}
            r2 = verify_locus(nl, sharh)
            if r2 is not None:
                bad = f"{li} (ص{loc.get('page')}): لا يتحقّق في الشرح — {r2}"
                break
            new_loci.append((li, nl))
            ids.append(nl["id"])
            moved += 1
        if bad or not moved:
            left.append({**base, "why": bad or "لا موضعَ ينتقل إلى الشرح"})
            continue
        first = new_loci[0][1]["id"]
        ncid = "claim:" + hashlib.sha1(f"{first}|{k['subject_ref']}".encode()).hexdigest()[:16]
        if ncid in c.entities:
            left.append({**base, "why": f"المعرّف {ncid} مستعملٌ من قبل"})
            continue
        todo.append({**base, "new_claim": ncid, "loci": new_loci, "locus_ids": ids,
                     "page": new_loci[0][1].get("page")})
    return todo, left


def _claim_row(k: dict, t: dict, stamp: str) -> dict:
    row = {"entity": "Claim", "id": t["new_claim"], "kind": k["kind"], "subject_ref": k["subject_ref"],
           "statement": k["statement"], "locus_ids": t["locus_ids"]}
    for f in ("extractor", "verifier", "min_lens"):
        if f in k:
            row[f] = k[f]
    row.update({"trust": "R0", "status": "active",
                "history": [f"{stamp} {BORN} {k['id']} (تقاعدت: مقتطفُها من الشرح الكبير): الموضعُ نفسُه منسوباً "
                            f"إلى {SOURCE} بالمقتطف نفسه وبصمته، والجملةُ والمدقّقُ من الأصل (`sharh_store restore`، "
                            f"D-147) — تنتظر التعدادَ البصريّ (D-141)"]})
    return row


def restore(base: Path | None = None, store_dir: Path = STORE, pack: str = "faraid", masail: set[str] | None = None,
            log: Path | None = LOG, stamp: str | None = None, defects: dict[str, str] | None = None,
            exclude=()) -> dict:
    from .review import restore_tables
    from .trust import compute_rank, guard, verified_loci
    base = base or ROOT / "claims"
    stamp = stamp or time.strftime("%Y-%m-%d")
    c = load(base)
    if c.errors:
        raise SystemExit("✗ مدوّنة معطوبة:\n" + "\n".join(c.errors[:10]))
    todo, left = plan_restore(c, store_dir, masail, defects, exclude)
    before_errs = set(guard(c, store_dir))
    files = sorted((base / pack).glob("*.jsonl"))
    before = {f: f.read_text(encoding="utf-8") for f in files}
    by_claim = {t["claim"]: t for t in todo}
    for f in files:
        rows = _rows(f)
        out, touched = [], False
        for r in rows:
            if r.get("entity") == "Qawl":
                add = [t["new_claim"] for t in todo if t["qawl"] == r["id"]]
                if add:
                    r = dict(r, claims=r["claims"] + [x for x in add if x not in r["claims"]])
                    touched = True
            out.append(r)
            t = by_claim.get(r.get("id")) if r.get("entity") == "Claim" else None
            if t:
                have = {x.get("id") for x in out}
                out += [nl for _, nl in t["loci"] if nl["id"] not in have]
                out.append(_claim_row(r, t, stamp))
                touched = True
        if touched:
            f.write_text(_dump(out), encoding="utf-8")

    def undo(why: list[str]):
        for f, text in before.items():
            f.write_text(text, encoding="utf-8")
        raise SystemExit("✗ فسدت المدوّنة فرُدّت الملفّات:\n" + "\n".join(why[:10]))

    c2 = load(base)
    if c2.errors:
        undo(c2.errors)
    touched_q = {t["qawl"] for t in todo}
    ok = verified_loci(c2, store_dir)
    ranks = {}
    for f in files:
        rows = _rows(f)
        changed = False
        for r in rows:
            if r.get("entity") == "Qawl" and r["id"] in touched_q:
                old = r["trust"]
                r["trust"] = compute_rank(c2, c2.entities[r["id"]], ok)
                ranks[r["id"]] = (old, r["trust"])
                changed |= old != r["trust"]
        if changed:
            f.write_text(_dump(rows), encoding="utf-8")
    tables = restore_tables(pack, base) if todo else 0
    c3 = load(base)
    new_errs = [e for e in (c3.errors or guard(c3, store_dir)) if e not in before_errs]
    if new_errs:
        undo(new_errs)
    if log is not None and todo:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            for t in todo:
                fh.write(json.dumps({"date": stamp, "op": "restore", "from": t["claim"], "claim": t["new_claim"],
                                     "qawl": t["qawl"], "masala": t["masala"], "page": t["page"],
                                     "loci": [nl["id"] for _, nl in t["loci"]],
                                     "rank": list(ranks.get(t["qawl"], ("", "")))}, ensure_ascii=False) + "\n")
    return {"restored": todo, "left": left, "ranks": ranks, "tables": tables}


# ══ بوّابةُ حرّاس الإصدار ══════════════════════════════════════════════════════════════════════

_ID = re.compile(r"\b(masala|qawl|claim):[A-Za-z0-9_.\-]+")
GATE_SKIP = ("audit_gate",)   # بوّابةُ التدقيق تحمرّ بكلّ دعوى جديدة عمداً (D-141): ذاك التعدادُ البصريّ لا عطب


def release_findings(base: Path, pack: str = "faraid") -> dict[str, set[str]]:
    """{مسألة: أسبابٌ} من حرّاس الإصدار على مدوّنة الحزمة (عدا بوّابة التدقيق) ومن وهم الاتفاق بلا وسم
    (‏`camps.findings`: مسألةٌ بقي فيها حكمٌ واحد وسقط منها معسكرٌ ولا وسم — INV-12)."""
    import io
    from contextlib import redirect_stdout

    from .camps import findings
    from .pack import release_checks, shippable_corpus
    with redirect_stdout(io.StringIO()):
        c = shippable_corpus(pack, base)
        checks = release_checks(pack, c)
        lost = findings(c)
    full = load(base)

    def masala_of(ref: str) -> str:
        e = full.entities.get(ref, {})
        t = full.types.get(ref)
        if t == "Masala":
            return ref
        if t == "Qawl":
            return e.get("masala_id", "")
        if t == "Claim":
            return masala_of(e.get("subject_ref", ""))
        return ""

    out: dict[str, set[str]] = {}
    for key, msgs in checks.items():
        if key in GATE_SKIP:
            continue
        for msg in msgs:
            ms = {masala_of(m.group(0)) for m in _ID.finditer(msg)} - {""}
            for m in ms or {"?"}:
                out.setdefault(m, set()).add(f"{key}: {msg[:160]}")
    for x in lost:
        if x["consensus"] and not x["tagged"]:
            out.setdefault(x["masala"], set()).add("camps: توهم الاتفاق بلا وسم (INV-12)")
    return out


def gated_plan(base: Path, store_dir: Path = STORE, pack: str = "faraid", masail: set[str] | None = None,
               defects: dict[str, str] | None = None, rounds: int = 6) -> tuple[set[str], dict[str, set[str]]]:
    """المسائلُ التي تُستثنى لأنّ إحياءَ دعاواها يُحمِرُ حارسَ إصدارٍ لم يكن أحمرَ (عدا التعداد البصريّ) —
    حتميٌّ بتكرارٍ حتى الثبات، كلُّه على نسخةٍ مؤقّتة. ⛔ لا يُصلح هنا شيءٌ في المسألة (الصياغةُ لأدواتها:
    `curate reframe/hold` · `recast`): ما يحتاج صياغةً لا يُحيا قبلها."""
    before = release_findings(base, pack)
    blocked: dict[str, set[str]] = {}
    for _ in range(rounds):
        with tempfile.TemporaryDirectory() as tmp:
            b = Path(tmp) / "claims"
            shutil.copytree(base, b)
            keep = None if masail is None else set(masail)
            st = restore(b, store_dir, pack, masail=keep, log=None, defects=defects, exclude=set(blocked))
            if not st["restored"]:
                return set(blocked), blocked
            after = release_findings(b, pack)
        fresh = {m: why - before.get(m, set()) for m, why in after.items()}
        fresh = {m: w for m, w in fresh.items() if w}
        if not fresh:
            return set(blocked), blocked
        if "?" in fresh:
            raise SystemExit("✗ حارسٌ احمرّ بلا مسألةٍ تُعرف: " + "؛ ".join(sorted(fresh["?"]))[:400])
        for m, w in fresh.items():
            blocked.setdefault(m, set()).update(w)
    raise SystemExit("✗ بوّابةُ الحرّاس لم تثبت بعد عدّة أشواط")


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else ""
    if cmd == "build":
        st = build()
        print(f"✓ {NAME}.jsonl: {st['segments']} مقطعاً في {st['pages']} صفحة ({st['chars']} حرفاً)؛ "
              f"واستُبعدت {len(st['skipped_pages'])} صفحةً فيها نصٌّ للشرح:")
        for p, why in st["skipped_pages"].items():
            print(f"  ص{p}: {why}")
        return 0
    if cmd == "check":
        errs = check()
        for e in errs:
            print(f"✗ {e}")
        if not errs:
            print(f"✓ {NAME}.jsonl يساوي اشتقاقَه")
        return 1 if errs else 0
    if cmd == "restore":
        masail = {a for a in argv[argv.index("--masala") + 1:] if not a.startswith("--")} if "--masala" in argv else None
        blocked: dict[str, set[str]] = {}
        if "--no-gate" not in argv:
            _, blocked = gated_plan(ROOT / "claims", masail=masail)
            for m, why in sorted(blocked.items()):
                print(f"  ⛔ {m}: {' · '.join(sorted(why))[:300]}")
        if "--dry-run" in argv:
            with tempfile.TemporaryDirectory() as tmp:
                b = Path(tmp) / "claims"
                shutil.copytree(ROOT / "claims", b)
                st = restore(b, masail=masail, log=None, exclude=blocked)
        else:
            st = restore(masail=masail, exclude=blocked)
        for t in st["restored"]:
            o, n = st["ranks"].get(t["qawl"], ("", ""))
            print(f"  + {t['new_claim']} ⇐ {t['claim']} ص{t['page']} {t['qawl']} ({o}→{n})")
        for t in st["left"]:
            print(f"  · {t['claim']} {t['qawl']}: {t['why']}")
        print(f"✓ {'(تجربة) ' if '--dry-run' in argv else ''}استُعيدت {len(st['restored'])} دعوى، وتُركت "
              f"{len(st['left'])}، وأُضيف {st['tables']} صفَّ جدول — ثم: python -m fiqhlab_factory.claims --lock")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
