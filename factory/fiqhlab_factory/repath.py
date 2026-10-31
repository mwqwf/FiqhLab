"""إعادةُ بناء مسارات المخزن بقاعدة العناوين المصحَّحة في `ingest` — حتميٌّ، والمقتطفاتُ والمعرّفاتُ لا تُمسّ.

**العلّة (2026-10-23، ص7 من الشرح الكبير):** المتنُ المشروح يُطبع بين قوسين ويلتفّ على أسطر، فكان
`ingest.heading` يعدّ سطرَ تتمّته القصيرَ المنتهيَ بـ«)» عنواناً «مؤطّراً»: فيبتر المقطعَ عند آخر السطر
السابق («… وهي مع ذكور»)، ويُسقط سطرَ التتمّة من النصّ، ويجعله `path` لكلّ ما يليه حتى العنوان التالي.
وأُصلحت القاعدة (`ingest.continues_quote`)؛ وهذه الأداةُ تعيد المخازنَ القائمةَ بها بلا إعادة قراءة.

**والعلّةُ الثانية (2026-10-23، لقطة المسألة):** رأسُ الصفحة الجاري «(المغني والشرح الكبير) <موضوع>» كان
عنوانَ باب، فصار مسارَ ~60 موضعاً («كتاب الفرائض > المغني والشرح الكبير · 11»). والقاعدةُ `ingest.running_header`
تطويه كما كان وتُبقي المسارَ آخرَ عنوانٍ حقيقيّ قبله؛ والنصُّ لا يتغيّر حرفاً (الرأسُ كان مطويّاً من قبل).
**والثالثة (2026-10-23، ص63 من المغني):** سطرُ متنٍ فيه آيةٌ مقوَّسة («والزوجة ثبت بقوله تعالى ( ولهن الربع
مما تركتم )») كان باباً؛ والقاعدةُ `ingest.inline_quote` تردّه إلى النصّ (فيُسترجع سطرُه كأسطر التتمّة).
وكلُّ قاعدةٍ أُصلحت لها وصفةٌ قديمة في `LEGACY`: أوّلُ وصفةٍ تعيد المخزنَ القائم تثبت أنه بُني بأداته.

**والرابعة (2026-10-23):** رأسُ الصفحة الطويل (موضوعُه فوق 70 حرفاً أو 10 كلمات، أو فيه رقمُ الصفحة) لم يكن
يُطوى فبقي سطرُه في النصّ (107 أسطر في متن المغني)؛ والقاعدةُ `ingest.long_running_header` تطويه، فينقص النصُّ
بهذه الأسطر وحدها (‏`text_problem`) والمساراتُ والمقتطفاتُ كما هي.

**`apply`** (الكلُّ أو لا شيء، ومعادٌ بلا أثر)، لكلّ مخزنٍ في `RECIPES`:
  ١. الوصفةُ (ملفّاتُ القراءة الخام + وسمُ الهامش + الصفحاتُ المثبّتة `repaginate.pins` + مواصفةُ إعادة الوسم
     `retag.plan`) **بإحدى القواعد القديمة** (`LEGACY`) تعيد المخزنَ القائم بايتاً ببايت — وإلا رُفض
     (فلا يُستبدل مخزنٌ حُرّر بعد إدخاله بغير أداته).
  ٢. الوصفةُ نفسُها بالقاعدة الجديدة = المخزنُ الجديد. ⛔ ويُشترط أنّ نصّه هو نصُّ القديم حرفاً مضافاً إليه
     أسطرُ التتمّة المسترجَعة وحدها (كلُّ سطرٍ مضافٍ يعدّه `heading` عنواناً، وبترتيبه)، والصفحاتُ والأوراقُ
     والأصولُ لكلّ سطرٍ قديمٍ كما كانت.
  ٣. المخازنُ المشتقّة (‏«الشرح الكبير» من `other_work` المغني، D-148) تُعاد بـ`sharh_store.derive`.
  ٣ب. مقطعُ مخزنٍ منسوخٍ باليد (‏`FOLLOWERS`: ص122 من المغني، D-157) مسارُه لم يعد في أصله ⇐ مسارُ آخر مقطعٍ
     من الأصل قبل صفحته — فقد أخذه من جواره يومَ نُسخ.
  ٤. كلُّ موضعٍ (‏`Locus` في `claims/` وموضعُ الذهبيّة `locus`/`attribution` في `qa/fixtures/faraid_golden`)
     على أحد هذه المصادر مسارُه لم يعد في المخزن الجديد ⇐ مسارُ المقطع الوحيد الذي فيه مقتطفُه على صفحته.
     ⛔ المعرّفُ والمقتطفُ وبصمتُه والصفحةُ لا تُمسّ (INV-08)؛ ومسارٌ ملتبسٌ أو مفقودٌ ⇐ رفض؛ وموضعٌ كان
     يتحقّق (`trust.verify_locus`) يجب أن يتحقّق بعد.
  ٥. سطرٌ لكلّ تغييرٍ في `qa/repath_log.jsonl` (إلحاقيّ).

**`check`** (يجري في `trust`): `plan` لا يجد ما يغيّره.

تشغيل: python -m fiqhlab_factory.repath apply [--dry-run]
       python -m fiqhlab_factory.repath check
"""
from __future__ import annotations

import glob
import json
import os
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

from .arabic import normalize
from .claims import ROOT

STORE = Path(__file__).resolve().parents[1] / "store"
CLAIMS = ROOT / "claims"
GOLDEN = ROOT / "qa" / "fixtures" / "faraid_golden" / "cases.jsonl"
LOG = ROOT / "qa" / "repath_log.jsonl"
# المخزنُ ⇐ (أنماطُ القراءة الخام نسبةً إلى STORE، وسمُ الهامش) — كما أُدخل (docs/LOCAL_TASKS.md · D-148)
RECIPES = {
    "al-mughni": (("raw/mughni7_split_*.jsonl",), "other_work"),
    "bidayat-al-mujtahid": (("raw/bidaya1909_gemini_*.jsonl",), "modern_addition"),
}
DERIVED = {"al-mughni": ("al-sharh-al-kabir",)}
# القاعدةُ الجارية، والقواعدُ القديمة (الأحدثُ أوّلاً) وعلّةُ كلٍّ منها في السجلّ
RULES = {"quote_guard": True, "header_guard": True, "aside_guard": True, "long_header_guard": True, "lemma_guard": True}
WHY_LEMMA = "لمّةُ شرحٍ «(قوله …)» أو بيتُ شعرٍ قُرئ عنواناً (ingest.LEMMA_RE · D-189)"
WHY_HEADER = "رأسُ الصفحة الجاري قُرئ عنواناً (ingest.running_header)"
WHY_QUOTE = "تتمّةُ قوسٍ قُرئت عنواناً (ingest.continues_quote)"
WHY_ASIDE = "سطرُ متنٍ فيه اقتباسٌ مقوَّسٌ قُرئ عنواناً (ingest.inline_quote)"
WHY_LONG = "رأسُ الصفحة الجاري الطويلُ بقي في النصّ (ingest.long_running_header)"
# (الأقلُّ اختلافاً عن الجارية أوّلاً: فعلّةُ السجلّ أضيقُ ما يفسّر المخزنَ القائم). وكلُّ قاعدةٍ قبل الرأس الطويل
# بوجهيه: مخزنٌ لا رأسَ طويلاً فيه تعيده القاعدتان، فيُقدَّم وجهُه الأضيق (بلا WHY_LONG)
_OLD = (({"quote_guard": True, "header_guard": True, "aside_guard": False}, WHY_ASIDE),
        ({"quote_guard": True, "header_guard": False, "aside_guard": True}, WHY_HEADER),
        ({"quote_guard": True, "header_guard": False, "aside_guard": False}, f"{WHY_HEADER}؛ و{WHY_ASIDE}"),
        ({"quote_guard": False, "header_guard": False, "aside_guard": False},
         f"{WHY_QUOTE}؛ و{WHY_HEADER}؛ و{WHY_ASIDE}"))
_LEGACY4 = (
    [({**RULES, "long_header_guard": False}, WHY_LONG)]
    + [({**r, "long_header_guard": True}, w) for r, w in _OLD]
    + [({**r, "long_header_guard": False}, f"{w}؛ و{WHY_LONG}") for r, w in _OLD])
# وكلُّ قاعدةٍ قبل D-189 بوجهيها: مخزنٌ لا لمّةَ فيه تعيده القاعدتان فيُقدَّم وجهُه الأضيق (بلا WHY_LEMMA)
LEGACY = tuple(sorted(
    [({**RULES, "lemma_guard": False}, WHY_LEMMA)]
    + [({**r, "lemma_guard": True}, w) for r, w in _LEGACY4]
    + [({**r, "lemma_guard": False}, f"{w}؛ و{WHY_LEMMA}") for r, w in _LEGACY4],
    key=lambda rw: sum(rw[0][k] != RULES[k] for k in RULES)))
# مخزنٌ منسوخٌ باليد ⇐ أصلُه الذي أخذ مسارَه من جواره فيه (D-157)
FOLLOWERS = {"al-mughni-supp": "al-mughni"}


def _rows(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if path.exists() else []


def _dump(rows: list[dict]) -> str:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _pages(store_dir: Path, patterns: tuple[str, ...]) -> list[dict]:
    from .ocr_gemini import shape
    pages = [json.loads(ln) for pat in patterns for f in sorted(glob.glob(str(store_dir / pat)))
             for ln in Path(f).read_text(encoding="utf-8").splitlines() if ln.strip()]
    return [{**p, **shape(p)} for p in pages]


def rebuild(name: str, pages: list[dict], margin: str, rules: dict, store_dir: Path,
            retag_spec: Path | None = None) -> list[dict]:
    """المخزنُ كما تبنيه أدواتُه: `ingest.segments` ثم مواصفةُ إعادة الوسم (في مجلّدٍ مؤقّت)."""
    from . import ingest, retag
    from .repaginate import pins
    from .readings import fix_segments
    # وتصحيحاتُ القراءة المؤكَّدة كما يطبّقها `ingest` (D-271)
    segs = fix_segments(name, ingest.segments(pages, margin, pins(name), **rules))
    spec =[r for r in _rows(retag_spec or retag.SPEC) if r.get("store") == name]
    if not spec:
        return segs
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, f"{name}.jsonl").write_text(_dump(segs), encoding="utf-8")
        stores, _ = retag.plan(spec, Path(tmp))
    return stores.get(name) or segs


def _lines(segs: list[dict]) -> list[tuple]:
    return [(s.get("page"), s.get("leaf"), s.get("origin"), ln) for s in segs for ln in s["text"].split("\n")]


def text_problem(old: list[dict], new: list[dict]) -> str | None:
    """None إن كان نصُّ الجديد = نصَّ القديم + أسطرَ عناوينَ مسترجَعةً − أسطرَ رؤوسٍ طويلةٍ مطويّة، وحدها (الشرط ٢).

    ⛔ السطرُ الساقطُ من القديم لا يُقبل إلا رأسَ صفحةٍ طويلاً لم يكن يُطوى (`ingest.long_running_header` وكان
    `heading` بالقاعدة القديمة لا يعدّه عنواناً) — فلا يُغطّي سقوطَ سطرِ متنٍ ولا سطرٍ آخرَ من الرأس."""
    from .ingest import heading
    a, b = _lines(old), _lines(new)

    def folded(ln: tuple) -> bool:
        return _folded(ln[3])

    i = 0
    for ln in b:
        while i < len(a) and ln != a[i] and folded(a[i]):
            i += 1
        if i < len(a) and ln == a[i]:
            i += 1
        elif not heading(ln[3], aside_guard=False, long_header=False, lemma_guard=False):   # العنوانُ بالقاعدة القديمة
            return f"سطرٌ جديدٌ ليس سطرَ عنوانٍ مسترجَعاً: ص{ln[0]} «{ln[3][:60]}»"
    while i < len(a) and folded(a[i]):
        i += 1
    return None if i == len(a) else f"سقط من النصّ القديم سطرٌ: ص{a[i][0]} «{a[i][3][:60]}»"


def _folded(text: str) -> bool:
    """سطرُ رأسٍ على طرفه اسمُ الطبعة (`ingest.long_running_header`) — يُطوى بالقاعدة الجارية، فإن كان في النصّ
    القديم فلأنّ القديمة لم تطوه: طويلاً، أو قصيراً عدّه `continues_quote` تتمّةَ قوس (ص207 من المغني)."""
    from .ingest import long_running_header
    return long_running_header(text)


def _prefix(path: list, segs: list[dict]) -> bool:
    return any(s["path"][:len(path)] == path for s in segs)


def new_path(locus: dict, segs: list[dict]) -> list | None:
    """مسارُ المقطع الوحيد (متنُ المؤلّف أوّلاً) الذي فيه المقتطفُ على صفحة الموضع، وإلا None."""
    needle = normalize(locus["excerpt"])
    hits = [s for s in segs if s.get("page") == locus.get("page") and needle in normalize(s["text"])]
    for pool in ([s for s in hits if s.get("origin", "author") == "author"], hits):
        paths = {tuple(s["path"]) for s in pool}
        if len(paths) == 1:
            return list(next(iter(paths)))
        if len(paths) > 1:
            return None
    return None


def page_path(locus: dict, segs: list[dict]) -> list | None:
    """مسارُ صفحة الموضع إن كان واحداً (متنُ المؤلّف أوّلاً) — لموضعٍ لا يتحقّق مقتطفُه فلا يُعرف مقطعُه."""
    on = [s for s in segs if s.get("page") == locus.get("page")]
    for pool in ([s for s in on if s.get("origin", "author") == "author"], on):
        paths = {tuple(s["path"]) for s in pool}
        if paths:
            return list(next(iter(paths))) if len(paths) == 1 else None
    return None


def plan(store_dir: Path = STORE, claims_dir: Path = CLAIMS, golden: Path = GOLDEN,
         retag_spec: Path | None = None, recipes: dict = RECIPES, followers: dict = FOLLOWERS) -> dict:
    """ما سيُكتب — يرفع `ValueError` قبل أيّ كتابة إن لم تنطبق الشروط."""
    from .sharh_store import derive
    from .trust import verify_locus

    errs: list[str] = []
    old_by: dict[str, list[dict]] = {}
    new_by: dict[str, list[dict]] = {}
    changes: list[dict] = []
    why_by: dict[str, str] = {}
    for name, (patterns, margin) in recipes.items():
        cur = _rows(store_dir / f"{name}.jsonl")
        pages = _pages(store_dir, patterns)
        if not pages:
            errs.append(f"{name}: لا قراءةَ خامّ في {patterns}")
            continue
        new = rebuild(name, pages, margin, RULES, store_dir, retag_spec)
        if _dump(new) == _dump(cur):
            old_by[name] = new_by[name] = cur   # أُعيد من قبل: لا تغيير في المخزن، وتُفحص المواضعُ وحدها
            for dn in DERIVED.get(name, ()):
                old_by[dn] = new_by[dn] = _rows(store_dir / f"{dn}.jsonl")
            continue
        why = next((w for rules, w in LEGACY
                    if _dump(rebuild(name, pages, margin, rules, store_dir, retag_spec)) == _dump(cur)), None)
        if why is None:
            errs.append(f"{name}: لا قاعدةَ قديمةٌ تعيد المخزنَ القائم بوصفته — حُرّر بغير أداته؟ لا يُستبدل")
            continue
        if p := text_problem(cur, new):
            errs.append(f"{name}: {p}")
            continue
        old_by[name], new_by[name] = cur, new
        why_by[name] = why
        gone = sorted({tuple(s["path"]) for s in cur} - {tuple(s["path"]) for s in new})
        # أسطرُ الرأس الطويل المطويّة: نقصُ النصّ وحده تغييرٌ يُكتب ويُسجَّل وإن لم يسقط مسار
        folded = sum(n for ln, n in (Counter(_lines(cur)) - Counter(_lines(new))).items() if _folded(ln[3]))
        if gone or folded:
            changes.append({"op": "store", "why": why, "store": name, "segments": [len(cur), len(new)],
                            **({"false_headings": [" > ".join(g) for g in gone]} if gone else {}),
                            **({"folded_headers": folded} if folded else {})})
        for dn in DERIVED.get(name, ()):
            with tempfile.TemporaryDirectory() as tmp:
                Path(tmp, f"{name}.jsonl").write_text(_dump(new), encoding="utf-8")
                kw = {"spec_path": retag_spec} if retag_spec else {}
                got, _ = derive(Path(tmp), **kw)
            old_by[dn], new_by[dn] = _rows(store_dir / f"{dn}.jsonl"), got
            why_by[dn] = why
            if _dump(got) != _dump(old_by[dn]):
                changes.append({"op": "store", "why": why, "store": dn, "derived_from": name,
                                "segments": [len(old_by[dn]), len(got)]})
    if errs:
        raise ValueError("؛ ".join(errs))

    # ٣ب. المخازنُ المنسوخةُ باليد لصفحاتٍ غابت من مسح أصلها (D-157: ص122 من المغني) أخذت مسارَها من جوارها في
    #     الأصل يومَ نُسخت؛ فمسارٌ لم يعد في الأصل ⇐ مسارُ آخر مقطعٍ من الأصل قبل صفحته (ونصُّه لا يُمسّ).
    for fn, parent in followers.items():
        if parent not in new_by:
            continue
        rows = _rows(store_dir / f"{fn}.jsonl")
        paths = {tuple(s["path"]) for s in new_by[parent]}
        out = [dict(s) for s in rows]
        for s in out:
            # رأسُ الصفحة الطويل في نصّ المنسوخ (‏«١٢٢ أحكام ميراث ابن الملاعنة (المغني والشرح الكبير)») يُطوى كما في أصله
            keep = [ln for ln in s["text"].split("\n") if not _folded(ln)]
            if keep and len(keep) < len(s["text"].split("\n")):
                changes.append({"op": "store", "why": WHY_LONG, "store": fn, "follows": parent, "page": s["page"],
                                "folded_headers": len(s["text"].split("\n")) - len(keep)})
                s["text"] = "\n".join(keep)
            if tuple(s["path"]) in paths or s.get("page") is None:
                continue
            before = [p for p in new_by[parent] if p.get("page") is not None and p["page"] < s["page"]]
            if not before:
                errs.append(f"{fn}: ص{s['page']} بمسارٍ ليس في {parent} ولا مقطعَ قبلها فيه")
                continue
            to = max(before, key=lambda p: (p["page"], p.get("leaf") or 0))["path"]
            changes.append({"op": "store", "why": why_by.get(parent, WHY_HEADER), "store": fn, "follows": parent, "page": s["page"],
                            "from": s["path"], "to": to})
            s["path"] = list(to)
        old_by[fn], new_by[fn] = rows, out
        why_by[fn] = why_by.get(parent, WHY_HEADER)
    if errs:
        raise ValueError("؛ ".join(errs))

    def migrate(where: str, loc: dict) -> bool:
        name = (loc.get("source_id") or "").split(":", 1)[-1]
        if name not in new_by or not loc.get("path") or _prefix(loc["path"], new_by[name]):
            return False
        was = verify_locus(loc, old_by[name])
        to = new_path(loc, new_by[name])
        if to is None and was is not None:
            # موضعٌ لم يكن يتحقّق (مقتطفٌ يعبر حدَّ الصفحة مثلاً: المغني ص177): مسارُ صفحته إن كان واحداً
            to = page_path(loc, new_by[name])
        if to is None:
            errs.append(f"{where}: مسارُه «{' > '.join(loc['path'])}» سقط ولا مقطعَ وحيدٌ فيه مقتطفُه على ص{loc.get('page')}")
            return False
        now = verify_locus({**loc, "path": to}, new_by[name])
        if was is None and now is not None:
            errs.append(f"{where}: كان يتحقّق ولا يتحقّق بالمسار الجديد: {now}")
            return False
        changes.append({"op": "locus", "why": why_by.get(name, WHY_HEADER), "where": where, "source": loc["source_id"], "page": loc.get("page"),
                        "from": loc["path"], "to": to, "verified": now is None})
        loc["path"] = to
        return True

    files: dict[Path, list[dict]] = {}
    for f in sorted(claims_dir.rglob("*.jsonl")):
        rows = _rows(f)
        hit = False
        for r in rows:
            if r.get("entity") == "Locus":
                hit |= migrate(r["id"], r)
        if hit:
            files[f] = rows
    rows = _rows(golden)
    hit = False
    for r in rows:
        for key in ("locus", "attribution"):
            if isinstance(r.get(key), dict) and r[key].get("excerpt"):
                hit |= migrate(f"{r.get('id')}.{key}", r[key])
    if hit:
        files[golden] = rows
    if errs:
        raise ValueError("؛ ".join(errs))
    return {"stores": {n: s for n, s in new_by.items() if _dump(s) != _dump(old_by[n])}, "files": files,
            "changes": changes}


def apply(store_dir: Path = STORE, claims_dir: Path = CLAIMS, golden: Path = GOLDEN, log: Path | None = LOG,
          dry_run: bool = False, stamp: str | None = None, **kw) -> list[dict]:
    got = plan(store_dir, claims_dir, golden, **kw)
    if dry_run or not got["changes"]:
        return got["changes"]
    for name, segs in got["stores"].items():
        _write_atomic(store_dir / f"{name}.jsonl", _dump(segs))
    for f, rows in got["files"].items():
        _write_atomic(f, _dump(rows))
    if log is not None:
        stamp = stamp or time.strftime("%Y-%m-%d")
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            for c in got["changes"]:
                fh.write(json.dumps({"date": stamp, "why": c.get("why", WHY_HEADER),
                                     **{k: v for k, v in c.items() if k != "why"}}, ensure_ascii=False) + "\n")
    return got["changes"]


def check(store_dir: Path = STORE, claims_dir: Path = CLAIMS, golden: Path = GOLDEN) -> list[str]:
    """حارسُ الرجوع (يجري في `trust`): المخازنُ ومواضعُها كما تبنيها القاعدةُ المصحَّحة — فإعادةُ إدخالٍ بقاعدةٍ
    قديمة (تتمّةُ قوسٍ أو رأسُ صفحةٍ عنواناً)، أو موضعٌ جديدٌ بمسار عنوانٍ زائف، تُرى ولا تمرّ."""
    try:
        changes = plan(store_dir, claims_dir, golden)["changes"]
    except ValueError as e:
        return [f"repath: {e}"]
    return [f"repath: {c.get('store') or c.get('where')}: {c.get('why', WHY_HEADER)} — شغّل: python -m fiqhlab_factory.repath apply"
            for c in changes]


def main(argv: list[str]) -> int:
    if argv and argv[0] == "check":
        errs = check()
        for e in errs:
            print(f"✗ {e}")
        print("✓ repath: المساراتُ بالقاعدة المصحَّحة" if not errs else "")
        return 1 if errs else 0
    if not argv or argv[0] != "apply":
        print(__doc__)
        return 2
    try:
        changes = apply(dry_run="--dry-run" in argv)
    except ValueError as e:
        print(f"✗ لا يُكتب شيء: {e}", file=sys.stderr)
        return 1
    for c in changes:
        if c["op"] == "store" and c.get("follows") and c.get("folded_headers"):
            print(f"• {c['store']} ص{c['page']}: رؤوسٌ طويلةٌ طُويت {c['folded_headers']}")
        elif c["op"] == "store" and c.get("follows"):
            print(f"• {c['store']} ص{c['page']}: «{' > '.join(c['from'])}» ⇐ «{' > '.join(c['to'])}»")
        elif c["op"] == "store":
            print(f"• {c['store']}: مقاطع {c['segments'][0]} ⇐ {c['segments'][1]}"
                  + (f" · عناوينُ زائفة {len(c['false_headings'])}" if c.get("false_headings") else "")
                  + (f" · رؤوسٌ طويلةٌ طُويت {c['folded_headers']}" if c.get("folded_headers") else ""))
            for h in c.get("false_headings", []):
                print(f"    − {h}")
    loci = [c for c in changes if c["op"] == "locus"]
    print(f"• مواضعُ أُعيد مسارُها: {len(loci)} (متحقَّقٌ منها {sum(c['verified'] for c in loci)})")
    print("(تجربة — لم يُكتب شيء)" if "--dry-run" in argv else "✓ كُتب")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
