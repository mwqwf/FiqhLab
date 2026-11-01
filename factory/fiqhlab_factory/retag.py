"""إعادةُ وسم مقاطع المخزن الحتميّة (D-014): نصُّ كتابٍ آخر مطبوعٍ مع المصدر وُسم `author`.

**العطب (قيس 2026-09-30):** طبعةُ المنار تطبع «المغني» أعلى الصفحة و«الشرح الكبير» تحت خطٍّ أفقيٍّ
مزدوج («وضعنا كتاب المغني في أعلى الصحائف والشرح الكبير في أدناها مفصولاً بينهما بخطٍّ عرضيٍّ
مزدوج» — تنبيه الناشر، ص1). والقراءةُ الآليّة لم تفصل القسمين في عشرات الصفحات، فدخل نصُّ الشرح
المخزنَ موسوماً `author` (متن المغني)، فمرّ مقتطفُه من `trust.verify_locus` ونُسب إلى المغني ما ليس
فيه. والتدقيقُ البصريّ لا يلتقطه: النصُّ مطبوعٌ في الصورة نفسها.

**المواصفة** (‏`qa/store_retag.jsonl`، سطرٌ لكلّ صفحة، على نسق `qa/curation.jsonl`):
`{store, page, leaf, anchor, before, origin, why, verified}` — `anchor` أوّلُ نصّ الشرح كما هو في المخزن
حرفاً (أوّلُ ما تحت الخطّ الفاصل في صورة الورقة)، و`before` آخرُ ما فوقه (حارسٌ على موضع القطع).
كلُّ ما في الصفحة من المرسى فصاعداً يصير `origin` (افتراضاً `other_work`)؛ والمقطعُ الذي يقع المرسى
في وسطه يُقسم قسمين. **والاتجاهُ المعاكس (D-283):** صفٌّ `origin: author` ومعه `from` و`last` يعيد مقطعاً
**كاملاً** يبدأ بالمرسى وينتهي بـ`last` من `from` إلى `author` (كلامُ المؤلّف موسومٌ خطأً، كوسم الخرشي المقلوب D-268).
ومعه `split: true` (D-289) يعود الرأسُ من المرسى إلى آخر `last` وحده، ويبقى الذيلُ (حاشيةٌ ملصقةٌ بلا فاصل) على وسمه. ⛔ ولا يُمسّ `path` ولا `page` ولا `leaf`: المواضعُ القائمة تطابق بها.

**الأثرُ المتتابع** (‏`cascade`): دعوى غيرُ متقاعدة صار مقتطفُها في الشرح لا في متن المؤلف ⇐ تُقاعَد
بسببها (INV-08: لا حذف)، ويُحذف صفُّ جدول القرار لقولٍ تقاعدت دعاواه كلُّها؛ ثم `trust --reindex`.

⛔ **حتميٌّ ومعادٌ بلا أثر:** لا نموذج؛ الكلُّ أو لا شيء (مرسى مفقودٌ أو ملتبس ⇐ لا يُكتب شيء)؛ والتشغيلُ
الثاني لا يغيّر شيئاً. وكلُّ تغييرٍ فعليّ سطرٌ في `qa/store_retag_log.jsonl` (إلحاقيّ).

تشغيل: python -m fiqhlab_factory.retag apply   [--dry-run] [--spec F]   # المخزن
       python -m fiqhlab_factory.retag cascade [--dry-run] [--spec F]   # الدعاوى (بعد apply)
       python -m fiqhlab_factory.retag check                            # حارس الشكل (يجري في trust)
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

from .arabic import normalize
from .claims import ROOT

EXPLAIN_FIELDS = ("explain_simple_key", "explain_expert_key")

STORE = Path(__file__).resolve().parents[1] / "store"
SPEC = ROOT / "qa" / "store_retag.jsonl"
LOG = ROOT / "qa" / "store_retag_log.jsonl"
BOOKS = Path(__file__).resolve().parents[1] / "books.json"
ORIGINS = ("other_work", "modern_addition")
D014 = "D-014"
# ⚖️ أقلُّ نصٍّ «للكتاب الأسفل» يُعدّ به الفصلُ قائماً: تذييلُ الصفحة («(المغني والشرح الكبير) (٢٣)
#    (الجزء السابع)») وحده نحو 30–45 حرفاً، وكان يُخفي صفحاتٍ بلا فصلٍ حقيقيّ (ص60 وص118 وص169 وص193).
MIN_LOWER = 120


def _rows(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if path.exists() else []


def _load(store_dir: Path, name: str) -> list[dict]:
    return _rows(store_dir / f"{name}.jsonl")


def _page_idx(segs: list[dict], row: dict) -> list[int]:
    return [i for i, s in enumerate(segs) if s.get("page") == row["page"] and s.get("leaf") == row["leaf"]]


def _sha(segs: list[dict], idx: list[int]) -> str:
    blob = json.dumps([segs[i] for i in idx], ensure_ascii=False, sort_keys=True)
    return "sha256:" + hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def _find(text: str, needle: str) -> list[int]:
    out, i = [], text.find(needle)
    while i >= 0:
        out.append(i)
        i = text.find(needle, i + 1)
    return out


def plan_page(segs: list[dict], row: dict) -> tuple[list[dict], dict] | None:
    """مقاطعُ الصفحة بعد إعادة الوسم، ووصفُ التغيير — أو None إن كانت على الحال المطلوبة.

    يرفع `ValueError` إن لم يوجد المرسى، أو التبس، أو خالف ما قبله `before` (قطعٌ في غير موضعه).
    """
    origin = row.get("origin", "other_work")
    if origin == "author":
        return _plan_restore(segs, row)
    if origin not in ORIGINS:
        raise ValueError(f"ص{row['page']}: وسمٌ غير معتمد {origin}")
    idx = _page_idx(segs, row)
    if not idx:
        raise ValueError(f"ص{row['page']} (ورقة {row['leaf']}): لا مقاطع لهذه الصفحة في المخزن")
    anchor = row["anchor"]
    hits = [(i, p) for i in idx for p in _find(segs[i]["text"], anchor)]
    mine = [(i, p) for i, p in hits if segs[i].get("origin", "author") == "author"]
    if len(mine) > 1:
        raise ValueError(f"ص{row['page']}: المرسى «{anchor[:30]}» ملتبسٌ في متن المؤلف ({len(mine)} مواضع)")
    if not mine:
        done = [(i, p) for i, p in hits if segs[i].get("origin") == origin]
        if not done:
            raise ValueError(f"ص{row['page']}: المرسى «{anchor[:30]}» غير موجود في الصفحة (أُعيد الإدخال؟)")
        at, p = done[0]
    else:
        at, p = mine[0]
    # ⛔ حارسُ الموضع: آخرُ ما فوق الخطّ في الصورة يسبق المرسى مباشرة (ولو في المقطع السابق)
    if row.get("before"):
        pre = "\n".join(segs[i]["text"] for i in idx if i < at) + "\n" + segs[at]["text"][:p]
        if normalize(row["before"]) not in normalize(pre[-(len(row["before"]) + 60):]):
            raise ValueError(f"ص{row['page']}: ما قبل المرسى لا يطابق «{row['before'][:30]}» — القطعُ في غير موضعه")
    out = [dict(segs[i]) for i in idx]
    k = idx.index(at)
    change = {"split": False, "retagged": 0, "chars": 0}
    head, tail = out[k]["text"][:p], out[k]["text"][p:]
    if out[k].get("origin", "author") == "author":
        if head.strip():
            out[k]["text"] = head.rstrip()
            out.insert(k + 1, dict(out[k], origin=origin, text=tail))
            change["split"] = True
            change["chars"] += len(tail)
            k += 1
        else:
            out[k]["origin"] = origin
            change["retagged"] += 1
            change["chars"] += len(out[k]["text"])
    for s in out[k + 1:]:
        if s.get("origin", "author") == "author":
            s["origin"] = origin
            change["retagged"] += 1
            change["chars"] += len(s["text"])
    if not change["split"] and not change["retagged"]:
        return None
    return out, change


def _plan_restore(segs: list[dict], row: dict) -> tuple[list[dict], dict] | None:
    """⛔ D-283 — الاتجاهُ المعاكس: **مقطعٌ كاملٌ** من كلام المؤلّف وُسم `from` (‏`modern_addition`/`other_work`) خطأً
    يعود `author` (وسمُ الخرشي المقلوب، D-268: شرحُ الخرشي موسومٌ `modern_addition` في صفحاتٍ منه).

    لا قسمةَ هنا: يُعاد وسمُ المقطع الذي يقع فيه المرسى **كلِّه**، ويُشترط أن يبدأ بالمرسى وأن ينتهي بـ`last` حرفاً
    (المقطعُ كلُّه هو المشهود له بالصورة أو بنصّ الطبعة نفسها)، وألّا يلتبس. وصفٌّ بلا `from` أو `last` لا يُقبل.
    """
    src = row.get("from")
    if src not in ORIGINS or not row.get("last"):
        raise ValueError(f"ص{row['page']}: إعادةُ الوسم إلى author تلزمها `from` من {ORIGINS} و`last` (D-283)")
    idx = _page_idx(segs, row)
    if not idx:
        raise ValueError(f"ص{row['page']} (ورقة {row['leaf']}): لا مقاطع لهذه الصفحة في المخزن")
    hits = [i for i in idx if segs[i]["text"].startswith(row["anchor"])]
    todo = [i for i in hits if segs[i].get("origin") == src]
    done = [i for i in hits if segs[i].get("origin", "author") == "author"]
    if len(todo) > 1 or (todo and done):
        raise ValueError(f"ص{row['page']}: المرسى «{row['anchor'][:30]}» ملتبسٌ ({len(hits)} مقاطع)")
    if not todo:
        if not done:
            raise ValueError(f"ص{row['page']}: لا مقطعَ يبدأ بالمرسى «{row['anchor'][:30]}» (أُعيد الإدخال؟)")
        return None
    at = todo[0]
    out = [dict(segs[i]) for i in idx]
    if row.get("split"):
        # ⛔ D-289: مقطعٌ قرأته الآلةُ شرحاً ثم حاشيةً بلا فاصل (الخرشي ص225 وص226): يعود رأسُه **من المرسى إلى آخر
        #    `last`** وحده `author`، ويبقى ذيلُه على وسمه. و`last` واحدٌ في المقطع لا يلتبس، ولا يكون آخرَه (فذاك بلا `split`).
        text = segs[at]["text"]
        hits = _find(text, row["last"])
        if len(hits) != 1:
            raise ValueError(f"ص{row['page']}: آخرُ الرأس «{row['last'][:30]}» في المقطع {len(hits)} مرّة — لا قسمةَ بلا موضعٍ واحد")
        end = hits[0] + len(row["last"])
        head, tail = text[:end], text[end:].lstrip()
        if not tail:
            raise ValueError(f"ص{row['page']}: «{row['last'][:30]}» آخرُ المقطع — صفٌّ بلا `split`")
        k = idx.index(at)
        out[k]["text"], out[k]["origin"] = head, "author"
        out.insert(k + 1, dict(segs[at], text=tail))
        return out, {"split": True, "retagged": 1, "chars": len(head), "restored": True}
    if not segs[at]["text"].rstrip().endswith(row["last"]):
        raise ValueError(f"ص{row['page']}: المقطعُ لا ينتهي بـ«{row['last'][:30]}» — ليس المقطعَ المشهود له")
    out[idx.index(at)]["origin"] = "author"
    return out, {"split": False, "retagged": 1, "chars": len(segs[at]["text"]), "restored": True}


def plan(spec: list[dict], store_dir: Path = STORE) -> tuple[dict[str, list[dict]], list[dict]]:
    """المخازنُ بعد إعادة الوسم وقائمةُ التغييرات — **الكلُّ أو لا شيء**: أيُّ خطأ يرفع قبل أن يُكتب شيء."""
    stores: dict[str, list[dict]] = {}
    changes: list[dict] = []
    errors: list[str] = []
    for row in spec:
        name = row["store"]
        segs = stores.setdefault(name, _load(store_dir, name))
        try:
            got = plan_page(segs, row)
        except ValueError as e:
            errors.append(str(e))
            continue
        if got is None:
            continue
        new, change = got
        idx = _page_idx(segs, row)
        before = _sha(segs, idx)
        segs[idx[0]:idx[-1] + 1] = new
        after = _sha(segs, _page_idx(segs, row))
        changes.append({"store": name, "page": row["page"], "leaf": row["leaf"], "anchor": row["anchor"][:40],
                        **change, "sha_before": before, "sha_after": after})
    if errors:
        raise SystemExit("✗ لا يُكتب شيء — المواصفةُ لا تنطبق على المخزن:\n" + "\n".join(errors[:20]))
    return stores, changes


def _write_atomic(path: Path, rows: list[dict]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    os.replace(tmp, path)


def apply(spec: list[dict], store_dir: Path = STORE, log: Path | None = LOG, dry_run: bool = False,
          stamp: str | None = None) -> list[dict]:
    stores, changes = plan(spec, store_dir)
    if dry_run or not changes:
        return changes
    touched = {c["store"] for c in changes}
    for name in touched:
        _write_atomic(store_dir / f"{name}.jsonl", stores[name])
    if log is not None:
        stamp = stamp or time.strftime("%Y-%m-%d")
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            for c in changes:
                fh.write(json.dumps({"date": stamp, "op": "retag", **c}, ensure_ascii=False) + "\n")
    return changes


# ══ حارسُ الشكل ══════════════════════════════════════════════════════════════════════════════

def shape_errors(store_dir: Path = STORE, books: Path = BOOKS, spec: list[dict] | None = None) -> list[str]:
    """حارسُ المخزن (يجري في `trust`):

    ١. كتابٌ تخطيطُه `top-bottom` (كتابان في الصفحة): كلُّ صفحةٍ فيها متنُ المؤلف فيها أيضاً نصُّ الكتاب
       الأسفل (‏`other_work`) بما يزيد على تذييل الصفحة — وإلا فالقراءةُ لم تفصل القسمين (هذا العطبُ نفسه).
    ٢. كلُّ صفحةٍ في المواصفة على حالها المطلوبة: لا نصَّ `author` من مرساها فصاعداً (إعادةُ إدخالٍ
       أو استخراجٌ جديدٌ يعيد الشرحَ متناً يُمسك هنا لا بعد أن يُنسب إلى المؤلف).
    """
    errs: list[str] = []
    cfg = json.loads(books.read_text(encoding="utf-8")) if books.exists() else {"books": []}
    for b in cfg.get("books", []):
        if b.get("layout") != "top-bottom":
            continue
        name = b.get("store") or b["source_id"].split(":", 1)[1]
        pages: dict[tuple, dict] = {}
        for s in _load(store_dir, name):
            if s.get("page") is None or s["page"] < 1:
                continue
            p = pages.setdefault((s["page"], s.get("leaf")), {"author": 0, "lower": 0})
            p["author" if s.get("origin", "author") == "author" else "lower"] += len(s["text"])
        for (page, leaf), n in sorted(pages.items(), key=lambda kv: (kv[0][0], kv[0][1] or 0)):
            if n["author"] and n["lower"] < MIN_LOWER:
                errs.append(f"{name} ص{page} (ورقة {leaf}): كتابان في الصفحة (top-bottom) ولا نصَّ للكتاب الأسفل "
                            f"— نصُّ الشرح موسومٌ متناً للمؤلف؟ ({D014}؛ `retag`)")
    for row in (spec if spec is not None else _rows(SPEC)):
        segs = _load(store_dir, row["store"])
        try:
            if plan_page(segs, row) is not None:
                errs.append(f"{row['store']} ص{row['page']}: نصُّ ما تحت الخطّ الفاصل عاد موسوماً author "
                            f"— شغّل `retag apply` ({D014})")
        except ValueError as e:
            errs.append(f"{row['store']}: {e}")
    return errs


# ══ الأثرُ المتتابع على الدعاوى ══════════════════════════════════════════════════════════════

REASON_SHARH = "المقتطف من الشرح الكبير لا من متن المغني — D-014"
REASON_CROSS = "المقتطف يعبر الخطّ الفاصل إلى الشرح الكبير فلا يثبت في متن المغني وحده — D-014"
REASON_MODERN = "المقتطف من نصٍّ في المخزن لا يشهد له المطبوع (modern_addition) — D-014"


def affected(base: Path, store_after: Path, spec: list[dict]) -> list[dict]:
    """الدعاوى غيرُ المتقاعدة التي يُسقطها إعادةُ الوسم: موضعٌ من صفحات المواصفة لا يتحقّق على المخزن
    بعد تطبيقها. (‏يُقاس على المخزن «بعد» وحده، فيصحّ قبل `apply` وبعده سواء.)"""
    from .claims import load
    from .trust import verified_loci
    c = load(base)
    if c.errors:
        raise SystemExit("✗ مدوّنة معطوبة:\n" + "\n".join(c.errors[:10]))
    pages = {(f"src:{r['store']}", r["page"]) for r in spec}
    # صفحةٌ وُسمت `modern_addition` (نصٌّ لا يشهد له المطبوع، D-273) سببُها سببُ صفّها لا «الشرح الكبير»
    modern = {(f"src:{r['store']}", r["page"]): r.get("why") or "" for r in spec
              if r.get("origin") == "modern_addition"}
    ok = verified_loci(c, store_after)
    out = []
    for k in c.of("Claim"):
        if k.get("status") == "retired":
            continue
        bad = [li for li in k.get("locus_ids", []) if ok.get(li)
               and (c.entities[li]["source_id"], c.entities[li].get("page")) in pages]
        if not bad:
            continue
        loc = c.entities[bad[0]]
        where = (loc["source_id"], loc.get("page"))
        if modern.get(where):
            why = f"{REASON_MODERN}: {modern[where]}"
        else:
            why = REASON_SHARH if D014 in (ok[bad[0]] or "") else REASON_CROSS
        out.append({"claim": k["id"], "qawl": k.get("subject_ref"), "status": k.get("status"),
                    "locus": bad[0], "page": loc.get("page"), "why": why, "verify": ok[bad[0]]})
    return out


def _retire(k: dict, stamp: str, reason: str) -> None:
    """كما في `curate._retire` (منسوخٌ هنا عمداً: لا اعتمادَ على دالّةٍ خاصّة في وحدةٍ أخرى)."""
    k["status"] = "retired"
    k["history"] = k.get("history", []) + [f"{stamp} تقاعد: {reason}"]


def retire(hits: list[dict], base: Path, pack: str = "faraid", log: Path | None = LOG,
           stamp: str | None = None, store_dir: Path = STORE) -> dict:
    """يقاعد الدعاوى بسببها (سطرٌ في `history`، ولا حذف — INV-08)، ويحذف صفَّ جدول القرار لقولٍ لم يبقَ له
    دعوى حيّة، ويكتب للأقوال الملموسة رتبتَها **المحسوبة** بـ`trust.compute_rank` على `store_dir` (D-025،
    كما يفعل `curate`). معادٌ بلا أثر: المتقاعدُ لا يُمسّ."""
    from .claims import load
    from .curate import Store
    stamp = stamp or time.strftime("%Y-%m-%d")
    store = Store(base, pack)
    before = {f: f.read_text(encoding="utf-8") for f in store.files}
    by_claim = {h["claim"]: h for h in hits}
    done, emptied = [], []
    for f, rows in store.files.items():
        for r in rows:
            h = by_claim.get(r.get("id"))
            if h and r.get("entity") == "Claim" and r.get("status") != "retired":
                _retire(r, stamp, f"{h['why']} (ص{h['page']}، `retag`)")
                done.append(h)
    for q in {h["qawl"] for h in done}:
        _, qr = store.find(q, "Qawl")
        live = [store.find(cid, "Claim")[1] for cid in qr.get("claims", [])]
        if all(k.get("status") == "retired" for k in live):
            store.drop_table_rows(q)
            emptied.append(q)
    # الشرحُ المربوطُ الذي تُسند جملُه إلى دعوى تقاعدت بُني على حقائقَ سقطت: يُفكّ ربطُه ويبقى نصُّه للتاريخ
    # (كما يفعل `curate reframe`)، فلا يُشحن (‏`explain.drop_unverified_explanations`) ولا يمسكه `drift_guard`.
    gone = {h["claim"] for h in done}
    texts: dict[str, list[dict]] = {}
    for t in store.all("Text"):
        texts.setdefault(t.get("key"), []).append(t)
    unlinked = []
    for m in store.all("Masala"):
        keys = [m[f] for f in EXPLAIN_FIELDS if m.get(f)]
        if any(i in gone for k in keys for t in texts.get(k, []) for ids in t.get("sentence_claims") or [] for i in ids):
            for f in EXPLAIN_FIELDS:
                if m.pop(f, None):
                    unlinked.append((m["id"], f))
    def write():
        for f, rows in store.files.items():
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

    def restore(why: list[str]):
        for f, text in before.items():
            f.write_text(text, encoding="utf-8")
        raise SystemExit("✗ فسدت المدوّنة فرُدّت الملفّات:\n" + "\n".join(why[:10]))

    write()
    c = load(base)
    if c.errors:
        restore(c.errors)
    touched = {h["qawl"] for h in done}
    if touched:
        from .trust import compute_rank, verified_loci
        ok = verified_loci(c, store_dir)
        for rows in store.files.values():
            for r in rows:
                if r.get("entity") == "Qawl" and r.get("id") in touched:
                    r["trust"] = compute_rank(c, c.entities[r["id"]], ok)
        write()
        c = load(base)
        if c.errors:
            restore(c.errors)
    if log is not None and done:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            for h in done:
                fh.write(json.dumps({"date": stamp, "op": "retire_claim", **{k: h[k] for k in
                                     ("claim", "qawl", "locus", "page", "why")}}, ensure_ascii=False) + "\n")
        with log.open("a", encoding="utf-8") as fh:
            for m, f in unlinked:
                fh.write(json.dumps({"date": stamp, "op": "unlink_explain", "masala": m, "field": f,
                                     "why": "شرحٌ يُسند إلى دعوى تقاعدت (D-014)"}, ensure_ascii=False) + "\n")
    return {"retired": len(done), "qawls_emptied": sorted(emptied), "unlinked": unlinked}


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else ""
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    spec_path = Path(opts["--spec"]) if "--spec" in opts else SPEC
    dry = "--dry-run" in argv
    if cmd == "check":
        errs = shape_errors(spec=_rows(spec_path))
        for e in errs[:60]:
            print(f"✗ {e}")
        if not errs:
            print("✓ شكلُ المخزن: كلُّ صفحةٍ من كتابين مفصولةٌ، والمواصفةُ مطبَّقة")
        return 1 if errs else 0
    spec = _rows(spec_path)
    if not spec:
        print(f"✗ لا مواصفة في {spec_path}")
        return 2
    if cmd == "apply":
        changes = apply(spec, dry_run=dry)
        for ch in changes:
            print(f"  {ch['store']} ص{ch['page']}: {'قُسم مقطعٌ و' if ch['split'] else ''}"
                  f"أُعيد وسمُ {ch['retagged']} مقطعاً ({ch['chars']} حرفاً) ⇐ "
                  f"{'author' if ch.get('restored') else 'other_work/modern_addition'}")
        print(f"✓ {'(تجربة) ' if dry else ''}إعادة الوسم: {len(changes)} صفحةً تتغيّر من {len(spec)} في المواصفة"
              + ("" if dry or not changes else f" — والسجلّ {LOG.relative_to(ROOT)}"))
        return 0
    if cmd == "cascade":
        # «بعد» = المخزنُ وقد طُبّقت عليه المواصفةُ في نسخةٍ مؤقّتة (فيصحّ قبل `apply` وبعده)
        with tempfile.TemporaryDirectory() as tmp:
            after = Path(tmp) / "store"
            shutil.copytree(STORE, after, ignore=shutil.ignore_patterns("raw", "llm_usage.jsonl"))
            apply(spec, store_dir=after, log=None)
            hits = affected(ROOT / "claims", after, spec)
            if dry:
                base = Path(tmp) / "claims"
                shutil.copytree(ROOT / "claims", base)
                stats = retire(hits, base, log=None, store_dir=after)
            else:
                stats = retire(hits, ROOT / "claims", store_dir=after)
        for h in hits:
            print(f"  {h['claim']} ({h['status']}) ص{h['page']} {h['qawl']}: {h['why']}")
        for m, f in stats["unlinked"]:
            print(f"  فُكّ ربطُ {f} عن {m}")
        print(f"✓ {'(تجربة) ' if dry else ''}الأثر: {stats['retired']} دعوى تقاعدت، و{len(stats['qawls_emptied'])} قولاً "
              f"لم تبقَ له دعوى حيّة، و{len(stats['unlinked'])} ربطَ شرحٍ فُكّ — ثم: python -m fiqhlab_factory.trust --reindex")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
