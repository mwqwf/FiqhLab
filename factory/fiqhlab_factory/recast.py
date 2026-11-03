"""إعادةُ صياغةِ الأقوال المتوقَّف فيها من نصّ المخزن (D-114 ← D-123 ← D-124) — حتميٌّ بلا نموذج.

**العلّة:** بقي في حزمة faraid أقوالٌ R0 توقّف فيها كلُّ حَكَمٍ عُرضت عليه، لا لأنّ المقتطف باطل،
بل لأنّ **الاستخراج ناقصُ الصياغة**: قائلٌ مبهم (‏«other» بلا صاحب)، أو رمزُ حكمٍ واحدٌ لسؤالٍ ذي
شقّين، أو قولان خُلطا في قولٍ واحد (‏b134: «يُورَث بجزئه الحرّ ولا يرث»). وهذه لا يعالجها حَكَمٌ آخر
ولا `reextract` (فهو يمنع تبديل النسبة والحكم عمداً)، بل **صياغةٌ جديدةٌ من نصّ الصفحة نفسها**.

**الطريق (بلا نموذجٍ داخل الأداة):**
1. `export` يكتب لكلّ قولٍ R0 متوقَّفٍ فيه ملفَّ حقائق: المسألةَ وسؤالها ومتغيّراتِها، والقولَ الحاليّ،
   ونصَّ صفحته كاملاً من المخزن مقاطعَ مرقّمة (والمجاورةَ إن كان المقتطف عند حدّها)، والقيمَ المسموحة.
   ووكلاءُ الجلسة يكتبون الأجوبة (‏`out_<…>.json`) بحسب `README.txt`.
2. `ingest` يتحقّق حتمياً من كلّ جواب — المقتطفُ حرفيٌّ في مقطعٍ واحدٍ من متن المؤلف (‏`trust.verify_locus`،
   INV-01)، والمذهبُ والحكمُ من القيم المسموحة، والقيدُ يمرّ بمحلّل الشروط (‏`extract.bind` ثم
   `bind_to_masala`) ولا يقرأ إلا متغيّرات مسألته — ثم يكتب لكلّ قولٍ جديدٍ `Qawl` **بمعرّفٍ جديدٍ بعد
   أعلى لاحقةٍ** في المدوّنة و`ids.lock` (INV-08)، رتبتُه R0 ودعواه `disputed` بلا مدقّقٍ بعد،
   وبندَ طابورٍ «النموذج الثاني لم يوافق» فيلتقطه `adjudicate export` في ورقةٍ عمياء عادية.
   ويُقاعد دعاوى القديم بسببٍ صريح (كما يفعل `curate`) فيُخرجه `pack.drop_rejected`، ويُخرج بندَه.

⛔ لا يُمسّ قولٌ ليس R0 متوقَّفاً فيه (بندُ نزاعٍ في الطابور + دعوى `disputed` + آخرُ حكمٍ عليه في
   `qa/adjudication/*` توقّف). ⛔ ولا يُقاعَد قديمٌ إلا ببديلٍ صحيحٍ أو `drop` مسبَّب.
⛔ الكلُّ أو لا شيء: جوابٌ واحدٌ معطوبٌ يوقف الشوط قبل أيّ كتابة. والمدوّنةُ تُفحص قبل الكتابة وبعدها
   (‏`claims.load` + `trust.guard`)، فإن ظهر خطأٌ جديدٌ رُدّت الملفّاتُ والطابورُ والقفل.
⛔ والتكرارُ بلا أثر: قولٌ أُعيدت صياغتُه يُتخطّى، فلا معرّفَ جديد ولا سطرَ سجلّ.
⚠️ **إفصاح (D-123 · D-266):** الكاتبُ التاريخيّ `claude`، ويُختار كاتبُ المقترح الجديد صراحةً بـ
   `--proposal-model` (مثل `openai:gpt-session`). يُسجَّل في `extractor.model` وعائلته على الدعوى،
   ولا يُؤخذ من JSON المقترح ولا يُعاد وسم القديم؛ والمعايرةُ بالمزوّرات وعتبتُها لا تُمسّان.

تشغيل: python -m fiqhlab_factory.recast requeue <pack> --from qa/scan/…/requeue_ranked.json --tier 1,3 [--dry-run]
        python -m fiqhlab_factory.recast export <pack> --out DIR
        python -m fiqhlab_factory.recast ingest <pack> --dir DIR [--proposal-model MODEL] [--dry-run]
        python -m fiqhlab_factory.recast finalize <pack> [--dry-run]   # المولودُ المتوقَّفُ فيه ثانيةً ⇐ إسقاطٌ نهائيّ
        python -m fiqhlab_factory.recast unlink-explain <pack> [--dry-run]   # فكُّ شرحٍ يُسند إلى دعوى متقاعدة

⛔ `drop` يَسِم المسألةَ `unformulated:<القول القديم>` في `tags` (كـ`merged_into:` في `curate`): إسقاطُ قولٍ
   من مسألةٍ خلافية يوهم الاتفاق (INV-12). ⛔ وحارسُ الحلقة: المولودُ من إعادة صياغةٍ أو ترميز لا يُعاد صياغتُه —
   المولودُ من recast بسجلّه، والمولودُ من `curate reframe` (D-128) بعلامته المسجّلة في دعواه (‏`born`).
⛔ وكلُّ دعوى يقاعدها `_write` تفكّ ربطَ شرحِ مسألتها المربوطِ الذي تُسند جملُه إليها (‏`_unlink_explain`،
   كما في `retag cascade`): يُرفع المفتاحان عن المسألة ويبقى النصُّ تاريخاً، والسببُ في `qa/explain_log.jsonl`.

**الإعادةُ المسبَّبة (‏`requeue`، بعد مسح D-128):** قولٌ **مقبول** (R1+) كشف مسحٌ خطأه يُسجَّل في
`qa/recast_requeue.jsonl` بسببه («كشفه مسحُ D-128: …») فيصير مؤهّلاً لـ`export`/`ingest` — ولا تُمسّ رتبتُه
ولا دعواه. بديلُه يُكتب R0 ويُحكَّم أعمى، والقديمُ **باقٍ** حتى يحسمه `finalize`: بديلٌ قُبل ⇐ تُقاعَد
دعوى القديم المسمّاةُ وحدها (موضعُ التعاضد يُفكّ ويبقى القولُ بدعاواه الأخرى)؛ ورُدّت البدائلُ كلُّها ⇐
يُسقط بسببه ويُوسَم؛ و`drop` من الكاتب ⇐ يُسقط فوراً بسببه ويُوسَم. ⛔ وما دام فيه مُعادٌ لم يُحسم
فالحزمةُ محجوزة (‏`held` في `ready` و`pack.build`): لا يُشحن ما ثبت خطؤه، ولا يُقاعَد قبل بديله.
وإن زال العيبُ بإصلاحٍ آخر قبل الحسم (تقاعدت الدعوى المسمّاةُ بـ`retag` أو `curate reframe`…، أو لم تبقَ
للقول دعوى حيّة) حسمه `finalize` **بسطر سجلٍّ وحده بلا مسٍّ للمدوّنة ولا وسم**: «زال العيب بإصلاحٍ آخر: …».
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

from .arabic import normalize
from .claims import ROOT, VALUE_HUKMS, expr_vars, load, write_lock
from .curate import ADD_VAR_VERSION, REFRAME_MARK, REFRAME_VERSION, REVALUE_VERSION
from .extract import HUKMS, MADHHABS, bind, bind_to_masala, claim_rows, extractor_family, slug
from .reextract import pages_of
from .review import DISPUTE, _rows
from .trust import STORE, load_store, verify_locus

WRITER = "anthropic:claude-agent"
VERSION = "recast.v1"
MARK = "أُعيدت صياغته"          # علامةُ التقاعد في `history`: بها يُعرف المطبَّق فيُتخطّى
UNFORMULATED = "unformulated:"  # وسمُ المسألة التي أُسقط منها قولٌ لم يُصَغ (INV-12: لا يُوهم الاتفاق)
FINAL_WHY = "توقّف فيه الحكّام بعد إعادة الصياغة"
FINAL_WHY_REFRAME = "توقّف فيه الحكّام بعد إعادة الترميز (‏`curate reframe`)"
CURED = "زال العيب بإصلاحٍ آخر"    # حسمُ المُعاد الذي تقاعدت دعواه المسمّاةُ بغير recast (سطرُ سجلٍّ وحده)
EXPLAIN_FIELDS = ("explain_simple_key", "explain_expert_key")   # كما في `retag` و`curate`
ADD_VERSION = "recast.add.v1"   # كاتبُ المعسكر الساقط الذي لم يُكتب قطّ (‏`_plan_add`)
ADD_MARK = "أُضيف معسكراً ساقطاً"  # سطرُ التاريخ في دعواه
EXPLAIN_KINDS = ("explain_simple", "explain_expert")
EDGE = 300                       # قربُ المقتطف من حدّ الصفحة (بأحرف النصّ المطبَّع) الذي تُضمّ له المجاورة
OPS = ("eq", "ne", "in", "lt", "le", "gt", "ge", "has")


class Paths:
    """مواضعُ القراءة والكتابة — افتراضُها المدوّنةُ الحقيقية، وتُمرَّر غيرَها في الاختبار."""

    def __init__(self, base: Path | None = None, queue: Path | None = None, log: Path | None = None,
                 adjudication: Path | None = None, store: Path | None = None, requeue: Path | None = None,
                 explain_log: Path | None = None):
        self.base = base or ROOT / "claims"
        self.queue = queue or ROOT / "qa" / "review_queue.jsonl"
        self.log = log or ROOT / "qa" / "recast_log.jsonl"
        self.adjudication = adjudication or ROOT / "qa" / "adjudication"
        self.store = store or STORE
        # سجلُّ الإعادة المسبَّبة (‏`requeue`): قولٌ مقبولٌ كشف مسحٌ خطأه — في ملفٍّ مستقلّ عن طابور النزاع
        # فلا يعدّه `adjudicate` ولا `reconcile_rows` بنداً للحَكَم (فلا حكمَ أعمى على ما لم يُكتب بديلُه)
        self.requeue = requeue or (self.log.parent / "recast_requeue.jsonl" if log else
                                   ROOT / "qa" / "recast_requeue.jsonl")
        # سجلُّ الشروح (‏`explain`): فيه سببُ كلِّ شرحٍ فُكّ ربطُه لأنّ دعوى يُسند إليها تقاعدت هنا
        self.explain_log = explain_log or (self.log.parent / "explain_log.jsonl" if log else
                                           ROOT / "qa" / "explain_log.jsonl")


def _dump(rows: list[dict]) -> str:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def _pack_rows(p: Paths, pack: str) -> dict[Path, list[dict]]:
    return {f: _rows(f) for f in sorted((p.base / pack).glob("*.jsonl"))}


def _index(files: dict[Path, list[dict]]) -> dict[str, tuple[Path, dict]]:
    return {r["id"]: (f, r) for f, rows in files.items() for r in rows if r.get("id")}


def last_verdicts(p: Paths) -> dict[str, tuple[str, str, str]]:
    """آخرُ حكمٍ للحكّام على كلّ قولٍ **حقيقيّ** في الأوراق العمياء: قول ← (الورقة، الحكم، السبب)."""
    from .camps import sheet_verdicts   # الصيغتان: المفتاحُ في المجلّد أو بجواره (‏`<d>.key.json`)
    out: dict[str, tuple[str, str, str]] = {}
    for d in sorted(x for x in p.adjudication.glob("*") if x.is_dir()):
        sheet = sheet_verdicts(d)
        if sheet is None:
            continue
        key, got = sheet[0], {v["id"]: v for v in sheet[1]}
        for cid, item in key.items():
            if item.get("kind") == "real" and cid in got:
                out[item["qawl"]] = (d.name, got[cid].get("verdict", ""), str(got[cid].get("why", "")))
    return out


def _reframe_born(k: dict) -> bool:
    """أهذه دعوى كتبها `curate reframe` لقولٍ جديد؟ بعلامتيه المسجّلتين لا بمعرّف القول: نسخةُ الكاتب في
    `extractor.version`، أو سطرُ التاريخ «<التاريخ> أُعيد ترميزه من <القديم> …» (أمّا دعوى القديم المتقاعدة
    فسطرُها «تقاعد: أُعيد ترميزه: …» فلا تُعدّ)."""
    # ومثلُه المولودُ من `curate add_var` بنسخة كاتبه: إن توقّف فيه الحكّامُ أسقطه `finalize` ولم يبقَ R0 أبداً
    return (k.get("extractor") or {}).get("version") in (REFRAME_VERSION, REVALUE_VERSION, ADD_VAR_VERSION) or any(
        str(h).split(" ", 1)[-1].startswith(f"{REFRAME_MARK} من ") for h in k.get("history", []))


def born(p: Paths, files: dict[Path, list[dict]] | None = None) -> set[str]:
    """الأقوالُ المولودةُ من إعادة صياغةٍ أو ترميز: لا تُعاد صياغتُها ثانيةً — حارسُ الحلقة.

    - المولودُ من recast: من سجلّه (‏`qa/recast_log.jsonl`، حقل `new`).
    - المولودُ من `curate reframe` (إعادة صوغ أسئلة القيمة، D-128): من علامته في دعاواه (‏`_reframe_born`).
      ⛔ بلا هذا كان المولودُ من reframe إن توقّف فيه الحكّامُ يبقى R0 أبداً: لا يُسقطه `finalize`.
    `files` صفوفُ الحزمة (‏`_pack_rows`)؛ وإن غابت قُرئت الحزمُ كلُّها من `p.base`."""
    out = {n for r in _rows(p.log) for n in r.get("new", [])}
    if files is None:
        files = {f: _rows(f) for f in sorted(p.base.glob("*/*.jsonl"))}
    out |= {r["subject_ref"] for rows in files.values() for r in rows
            if r.get("entity") == "Claim" and r.get("subject_ref") and _reframe_born(r)}
    return out


def _requeue_log(p: Paths) -> tuple[dict[str, dict], set[str]]:
    """من سجلّ recast: (قولٌ مُعادٌ كُتب بديلُه وينتظر التحكيم ← سطرُه، الأقوالُ المُعادةُ التي حُسمت).

    الحسمُ سطرٌ `requeue` فيه `drop` (إسقاطٌ مسبَّبٌ من الكاتب) أو `settled` (‏`finalize` بعد التحكيم)."""
    pending: dict[str, dict] = {}
    settled: set[str] = set()
    for r in _rows(p.log):
        if not r.get("requeue"):
            continue
        if r.get("drop") or r.get("settled"):
            settled.add(r["old"])
            pending.pop(r["old"], None)
        elif r.get("new"):
            pending[r["old"]] = r
    return pending, settled


def held(pack: str, p: Paths | None = None) -> list[dict]:
    """الأقوالُ المقبولةُ التي أُعيدت بسببٍ مسجَّل ولم تُحسم بعد (لا بديلٌ حُكِّم ولا إسقاطٌ مسبَّب).

    ⛔ **مانعٌ للشحن** في `ready` و`pack.build`: القولُ القديمُ باقٍ في المدوّنة برتبته (لا يُنزَل قبل
    البديل)، لكنّ الحزمة لا تُبنى وفيها ما ثبت خطؤه. وبهذا لا يُحتاج إلى تقاعدٍ مبكّرٍ يوهم الاتفاق."""
    p = p or Paths()
    _, settled = _requeue_log(p)
    return [r for r in _rows(p.requeue)
            if r.get("qawl", "").startswith(f"qawl:{pack}.") and r["qawl"] not in settled]


def _recast_done(ix: dict, q: dict) -> bool:
    """قولٌ طُبّقت عليه إعادةُ الصياغة: كلُّ دعاواه متقاعدةٌ وفي تاريخها علامةُ هذه الأداة."""
    claims = [ix[c][1] for c in q.get("claims", []) if c in ix]
    return bool(claims) and all(k.get("status") == "retired" and any(MARK in h for h in k.get("history", []))
                                for k in claims)


def eligible(p: Paths, pack: str, files: dict | None = None) -> dict[str, dict]:
    """الأقوالُ R0 المتوقَّفُ فيها: قول ← {بند الطابور، القول، دعواه المختلف فيها، آخر حكم}."""
    files = files if files is not None else _pack_rows(p, pack)
    ix = _index(files)
    verdicts = last_verdicts(p)
    out = {}
    for r in _rows(p.queue):
        qid = r.get("qawl", "")
        if r.get("why") != DISPUTE or not qid.startswith(f"qawl:{pack}.") or qid not in ix:
            continue
        q = ix[qid][1]
        disputed = [ix[c][1] for c in q.get("claims", []) if c in ix and ix[c][1].get("status") == "disputed"]
        last = verdicts.get(qid)
        if q.get("entity") == "Qawl" and q.get("trust") == "R0" and disputed and last and last[1] == "abstain":
            out[qid] = {"item": r, "qawl": q, "claim": disputed[0], "verdict": last}
    # ومعه القولُ المقبولُ (R1+) الذي أُعيد بسببٍ مسجَّل (‏`requeue`): دعواه المسمّاةُ ما زالت نشطة
    pending, _ = _requeue_log(p)
    for rec in held(pack, p):
        qid, q, k = rec["qawl"], ix.get(rec["qawl"], (None, {}))[1], ix.get(rec["claim"], (None, {}))[1]
        if q.get("entity") == "Qawl" and k.get("status") == "active" and qid not in out:
            out[qid] = {"item": {}, "qawl": q, "claim": k, "verdict": ("scan", "requeue", rec["why"]),
                        "requeue": rec, "pending": pending.get(qid)}
    return out


def requeue(pack: str, src: Path, tiers: list[str], p: Paths | None = None, dry_run: bool = False,
            stamp: str | None = None, decision: str = "D-128") -> dict:
    """يُعيد أقوالاً **مقبولة** كشف مسحٌ خطأها إلى مسار recast بسببٍ مسجَّل — ولا يمسّ المدوّنة.

    يقرأ من ملفّ المسح المرتَّب (‏`qa/scan/…/requeue_ranked.json`) بنودَ الطبقات المطلوبة (مفتاحٌ يبدأ
    بـ`tier<N>_`، وكلُّ بندٍ `{claim, why}`)، ويحلّ الدعوى (معرّفاً كاملاً أو بادئةً فريدة) إلى قولها،
    ويكتب سطراً في `qa/recast_requeue.jsonl`: «كشفه مسحُ <القرار>: <السبب>». ⛔ لا تُمسّ رتبةٌ ولا حالةُ
    دعوى: القديمُ باقٍ حتى يُحكَّم بديلُه أو يُسقَط بسبب (‏`finalize`/`ingest`)، والحزمةُ محجوزةٌ به (‏`held`).
    ⛔ الكلُّ أو لا شيء، والتكرارُ بلا أثر، والمولودُ من recast لا يُعاد، والمتقاعدُ والـR0 لا يُعادان."""
    p = p or Paths()
    stamp = stamp or time.strftime("%Y-%m-%d")
    raw = src.read_bytes()
    ranked = json.loads(raw.decode("utf-8"))
    files = _pack_rows(p, pack)
    ix = _index(files)
    claims = sorted(k for k, (_, r) in ix.items() if r.get("entity") == "Claim")
    kids = born(p, files)
    have = {r.get("qawl") for r in _rows(p.requeue)}
    errors, recs, skipped, seen = [], [], [], set()
    for tier in tiers:
        keys = [k for k in ranked if k.startswith(f"tier{tier}_")]
        if not keys:
            errors.append(f"الطبقة {tier}: لا مفتاحَ `tier{tier}_…` في {src.name}")
        for key in keys:
            items = ranked[key] if isinstance(ranked[key], list) else [ranked[key]]
            for it in items:
                if not isinstance(it, dict) or not it.get("claim") or not str(it.get("why") or "").strip():
                    errors.append(f"{key}: بندٌ بلا دعوى مسمّاةٍ أو بلا سبب — {str(it)[:60]}")
                    continue
                want = it["claim"] if it["claim"].startswith("claim:") else f"claim:{it['claim']}"
                hits = [want] if want in ix else [k for k in claims if k.startswith(want)]
                if len(hits) != 1:
                    errors.append(f"{key}: {want} {'لا دعوى بها' if not hits else f'بادئةٌ غامضة ({len(hits)})'}"
                                  f" في حزمة {pack}")
                    continue
                cid = hits[0]
                k = ix[cid][1]
                qid = k.get("subject_ref", "")
                q = ix.get(qid, (None, {}))[1]
                where = f"{key}: {cid} ⇐ {qid or '؟'}"
                if q.get("entity") != "Qawl":
                    errors.append(f"{where}: ليست دعوى قول")
                elif qid in kids:
                    errors.append(f"{where}: وُلد من إعادة صياغةٍ أو ترميزٍ سابق فلا يُعاد صياغتُه ثانيةً")
                elif qid in have and (k.get("status") != "active" or _recast_done(ix, q)):
                    skipped.append(qid)            # أُعيد ثم حُسم: التكرارُ بلا أثر
                elif q.get("trust") == "R0" or k.get("status") == "disputed":
                    errors.append(f"{where}: R0 مسارُه التحكيمُ المعتاد لا الإعادة")
                elif k.get("status") != "active" or _recast_done(ix, q):
                    errors.append(f"{where}: الدعوى ليست نشطة ({k.get('status')}) — لا يُعاد ما تقاعد")
                elif qid in have:
                    skipped.append(qid)
                elif qid in seen:
                    errors.append(f"{where}: القولُ مسمّىً مرّتين في المسح")
                else:
                    seen.add(qid)
                    recs.append({"date": stamp, "pack": pack, "qawl": qid, "claim": cid, "tier": key,
                                 "trust": q.get("trust"), "why": f"كشفه مسحُ {decision}: {str(it['why']).strip()}",
                                 "scan": "qa/" + src.as_posix().split("qa/", 1)[-1] if "qa/" in src.as_posix() else src.name,
                                 "scan_sha": hashlib.sha256(raw).hexdigest()[:16], "by": "recast-requeue"})
    stats = {"requeued": [r["qawl"] for r in recs], "skipped": sorted(set(skipped)), "errors": errors,
             "applied": False}
    if errors:
        print("✗ لم يُكتب شيء:\n  " + "\n  ".join(errors))
        return stats
    say = "".join(f"\n  {r['qawl']} ({r['trust']}) — {r['why']}" for r in recs)
    if dry_run or not recs:
        print(f"✓ ({'تجربة' if dry_run else 'لا جديد'}) يُعاد {len(recs)} · أُعيد من قبل {len(stats['skipped'])}{say}")
        return stats
    p.requeue.parent.mkdir(parents=True, exist_ok=True)
    with p.requeue.open("a", encoding="utf-8") as fh:
        fh.write(_dump(recs))
    stats["applied"] = True
    print(f"✓ أُعيد {len(recs)} قولاً مقبولاً إلى recast بسببٍ مسجَّل (الرتبةُ باقية، والحزمةُ محجوزة){say}")
    return stats


def _sources(p: Paths) -> dict[str, dict]:
    f = p.base / "common" / "sources.jsonl"
    return {s["id"]: s for s in _rows(f) if s.get("entity") == "Source"} if f.exists() else {}


def page_window(locus: dict, pages: dict[int, list[dict]]) -> list[int]:
    """صفحةُ المقتطف، ومعها السابقةُ إن كان في أوّلها والتاليةُ إن كان في آخرها (سياقٌ مبتور)."""
    pg = locus["page"]
    segs = pages.get(pg) or []
    text = normalize("\n".join(s["text"] for s in segs))
    needle = normalize(locus["excerpt"])
    at = text.find(needle)
    hit = next((i for i, s in enumerate(segs) if needle in normalize(s["text"])), None)
    out = [pg]
    if pg - 1 in pages and (at < 0 or at <= EDGE or hit == 0):
        out.insert(0, pg - 1)
    if pg + 1 in pages and (at < 0 or len(text) - (at + len(needle)) <= EDGE or hit == len(segs) - 1):
        out.append(pg + 1)
    return out


def _claim_window(ix: dict, claim: dict, pages: dict[int, list[dict]]) -> list[int]:
    """صفحاتُ الدعوى: نافذةُ موضعها الأوّل، ومعها صفحةُ الشطر الثاني إن كانت زوجَ حدّ (P-012 المرحلة 2) —
    لا الأوّلُ وحده، فيرى الكاتبُ القائلَ الذي في أوّل التالية."""
    first = ix[claim["locus_ids"][0]][1]
    out = page_window(first, pages)
    for li in claim.get("locus_ids", [])[1:2]:
        lo = ix.get(li, (None, {}))[1]
        if lo.get("source_id") == first.get("source_id") and lo.get("page") in pages and lo["page"] not in out:
            out.append(lo["page"])
    return sorted(out)


def _stem(qid: str) -> str:
    return slug(qid[len("qawl:"):].replace(".", "_"))


def _vardefs(ix: dict, masala: dict) -> list[dict]:
    texts = {r["key"]: r["body"] for _, r in ix.values() if r.get("entity") == "Text" and r.get("lang") == "ar"}
    out = []
    for vid in masala.get("variables", []):
        v = ix.get(vid, (None, {}))[1]
        nk = v.get("name_key", "")
        d = {"key": vid.rsplit(".", 1)[-1], "id": vid, "type": v.get("type"), "ar": texts.get(nk, "")}
        if v.get("role"):
            d["role"] = v["role"]   # `jawab`: متغيّرُ الجواب في مسألة القيمة — قيمتُه في `value` لا في القيد
        if v.get("values"):
            d["values"] = {k: texts.get(f"{nk}.value.{k}", k) for k in v["values"]}
        out.append(d)
    return out


README = """تعليماتُ الكاتب — إعادةُ صياغة الأقوال المتوقَّف فيها (recast)

في هذا المجلّد ملفُّ حقائق لكلّ قولٍ توقّف فيه كلُّ الحكّام لأن صياغته ناقصة: قائلٌ مبهم، أو حكمٌ
واحدٌ لسؤالٍ ذي شقّين، أو قولان خُلطا في قولٍ واحد. وسببُ التوقّف في `stuck_why`.

المطلوب: اقرأ `pages` (نصُّ الصفحة كاملاً مقاطعَ مرقّمة، ومعه المجاورةُ إن كان المقتطف عند حدّها)،
ثم اكتب لكلّ ملفّ حقائق جواباً في هذا المجلّد باسم `answer_file` المذكور فيه، بواحدةٍ من صيغتين:

1) أقوالٌ صحيحةٌ في النصّ تحلّ محلّ القول المعيب (واحدٌ، أو أكثرُ إن كان الأصلُ خلطاً):
{"qawl": "<معرّف القول القديم كما في ملفّ الحقائق>",
 "aqwal": [{"who": "القائلُ كما يسمّيه النصّ", "madhhab": "<من allowed.madhhab>",
            "hukm": "<من allowed.hukm>", "conditions": {"const": true},
            "excerpt": "نصٌّ منقولٌ حرفاً بحرف من مقطعٍ واحد"}]}

2) أو لا قولَ ثابتاً في النصّ بهذه الصفة:
{"qawl": "<معرّف القول القديم>", "drop": true, "why": "سببٌ صريحٌ بالعربية"}

الشروط (والأداةُ ترفض الشوطَ كلَّه إن خالفها جوابٌ واحد):
- `excerpt` حرفيٌّ من **مقطعٍ واحد** في `pages` (نحو 6 إلى 40 كلمة؛ ويُرفض أقلُّ من 3 وأكثرُ من 60)، بلا تصحيحٍ إملائيّ ولا حذفٍ في
  وسطه ولا جمعٍ بين مقطعين أو صفحتين؛ فالنصُّ قراءةٌ بصريّةٌ بسقط همزاتٍ ورسمٍ قديم، وهكذا يُنقل.
- `who` إلزاميٌّ غيرُ فارغ: القائلُ كما يسمّيه النصُّ (‏«الشافعي في الجديد»، «عامة أهل العلم»…)،
  ولا يُكتب قائلٌ لا يسمّيه النصُّ ولا يدلّ عليه سياقُه الظاهر.
- `madhhab`: مذهبُ القائل إن كان إماماً أو من أصحابه، وإلا `other`.
- `hukm` جوابُ **سؤال المسألة كما صيغ** في `masala.question`. فإن كان موقفُ القائل لا يُقال برمزٍ واحد
  (مثل: «لا يثبت النسبُ ويجب الميراث» لسؤالٍ يجمعهما) ولم يمكن فصلُه بقيدٍ من متغيّرات المسألة،
  فالجوابُ `drop` بسببه — لا رمزٌ يُفرض فيتوقّف فيه الحكّامُ مرّةً أخرى.
- ⛔ قولان لمذهبٍ واحدٍ **بقيدٍ واحد** وحكمين مختلفين تناقضٌ يرفضه الحارس: افصلهما بقيدٍ من متغيّرات
  المسألة إن كان النصُّ يفصلهما، وإلا فـ`drop` بسببه.
- `conditions`: `{"const": true}` بلا قيد، أو `{"var": "<key من masala.variables>", "op": "eq", "value": …}`
  وقيمتُه من قيم المتغيّر، ويُجمع بـ`{"all": [...]}` و`{"any": [...]}` و`{"not": {...}}`.
  ⛔ ولا متغيّرَ من خارج `masala.variables`.
- **مسألةُ القيمة** (متغيّرٌ دورُه `role: jawab` في `masala.variables`): الجوابُ في `"value": "<من قيمه>"` في القول
  نفسه، ولا يُكتب متغيّرُ الجواب في `conditions` (القيودُ للوقائع وحدها).
- ⛔ لا تستعمل معرفتك بالفقه لتكميل الكتاب: الصياغةُ لما في **هذا النصّ** وحده.
- ما تكتبه لا يُقبل بكتابتك: كلُّ قولٍ جديدٍ يدخل ورقةَ تحكيمٍ عمياء عادية بمزوّراتها قبل أن يُرفع.
- هويةُ كاتب المقترح يختارها المشغّل عند `ingest --proposal-model`، لا أيُّ حقلٍ داخل هذا الجواب.

⚠️ **أقوالٌ مقبولةٌ كشف المسحُ خطأها** (في ملفّ الحقائق `scan_why` و`requeue`): القولُ الحاليّ مقبولٌ
(‏`current.trust` R1 فأعلى) لكنّ مسحاً لاحقاً وجد فيه عيباً مسمّىً في `scan_why` — اقرأه أوّلاً، ثم
تحقّق منه في `pages` بنفسك: فإن لم يصدق على النصّ فأعِد القولَ كما هو (نفسَ القائل والحكم والقيد) بمقتطفه
الحرفيّ، ولا تُصلح ما ليس معيباً. وأنواعُ العيب:
- **قيدٌ ناقص / قطبيّةٌ مقلوبة** (‏«إن لاعنت لم ترث وإلا ورثت»، «ولا ميراث لهن» رُمّزت ثابتاً): قُل ما يقوله
  النصُّ بقيدٍ من متغيّرات المسألة، أو `drop` بسببه إن لم يسعه متغيّر.
- **سؤالٌ ذو شقّين** (النكاحُ والتوارث، العقلُ والولاية): الحكمُ جوابُ السؤال كما صيغ؛ فإن كان النصُّ في
  شقٍّ واحدٍ فقط أو يفرّق بين الشقّين ولا يسعه رمزٌ واحد فـ`drop` بسببه (‏وتُوسَم المسألةُ لتُفصَل).
- **القائلُ أوسعُ من المقتطف**: `who` هو ما يسمّيه **مقتطفُك** وحده، لا القائمةُ الأوسع في `current.who`.
  وإن كانت في `requeue.other_claims` دعاوى أخرى للقول نفسه فهي باقيةٌ له، وبديلُك يحلّ محلَّ هذا الموضع وحده.
- القديمُ لا يُقاعَد بكتابتك: يبقى حتى يُحكَّم بديلُك (فإن قُبل حلّ محلّه، وإن رُدّ أُسقط القديمُ ووُسمت مسألتُه).
"""


def export(pack: str, out: Path, p: Paths | None = None, kitab: str | None = None) -> list[Path]:
    """ملفّاتُ الحقائق وREADME؛ لا يكتب في المدوّنة ولا في الطابور شيئاً."""
    from .audit_visual import say_expr
    p = p or Paths()
    files = _pack_rows(p, pack)
    ix = _index(files)
    kids = born(p, files)
    # المولودُ مسارُه finalize، والمُعادُ الذي كُتب بديلُه ينتظر تحكيمَه فلا يُصدَّر ثانيةً
    todo = {q: t for q, t in eligible(p, pack, files).items() if q not in kids and not t.get("pending")}
    sources = _sources(p)
    # ألفاظُ الأحكام العربية من مصطلحات المدوّنة (INV-11): الكاتبُ يقرأ عربيةً لا رموزاً
    hukm_ar = {r["id"].rsplit(".", 1)[1].upper(): r.get("ar", "") for f in sorted((p.base / "common").glob("*.jsonl"))
               for r in _rows(f) if r.get("entity") == "Term" and r.get("id", "").startswith("term:hukm.")}
    texts = {r["key"]: r["body"] for _, r in ix.values() if r.get("entity") == "Text" and r.get("lang") == "ar"}
    out.mkdir(parents=True, exist_ok=True)
    written, stores = [], {}
    for qid, t in sorted(todo.items()):
        q, claim = t["qawl"], t["claim"]
        locus = ix[claim["locus_ids"][0]][1]
        segs = stores.setdefault(locus["source_id"], load_store(locus["source_id"], p.store))
        pages = pages_of(segs, kitab or locus["path"][0])
        window = _claim_window(ix, claim, pages)
        masala = ix[q["masala_id"]][1]
        vardefs = _vardefs(ix, masala)
        ar = {"hukm": hukm_ar, "var": {v["id"]: v["ar"] for v in vardefs},
              "val": {(v["id"], k): w for v in vardefs for k, w in (v.get("values") or {}).items()}}
        stem = _stem(qid)
        facts = {
            "qawl": qid, "pack": pack, "answer_file": f"out_{stem}.json",
            "stuck_why": [t["verdict"][2]] + ([t["item"]["verifier"]["why"]]
                                              if (t["item"].get("verifier") or {}).get("why") else []),
            "masala": {"id": masala["id"], "question": texts.get(masala.get("question_key", ""), ""),
                       "title": texts.get(masala.get("title_key", ""), ""), "variables": vardefs},
            "current": {"madhhab": q["madhhab"], "who": q.get("holder", ""), "hukm": q["ruling"]["hukm"],
                        "hukm_ar": hukm_ar.get(q["ruling"]["hukm"], ""), "conditions": q["ruling"]["conditions"],
                        "conditions_ar": say_expr(q["ruling"]["conditions"], ar) or "بلا قيد",
                        "excerpt": locus["excerpt"], "page": locus["page"],
                        **({"value": q["ruling"]["value"]["value"]} if isinstance(q["ruling"].get("value"), dict) else {})},
            "source": {"id": locus["source_id"], "title": sources.get(locus["source_id"], {}).get("title", ""),
                       "kitab": locus["path"][0]},
            "pages": {str(pg): [{"n": i, "text": s["text"]} for i, s in enumerate(pages[pg])] for pg in window},
            "allowed": {"hukm": {h: hukm_ar.get(h, "") for h in HUKMS}, "madhhab": MADHHABS, "ops": list(OPS)},
        }
        rec = t.get("requeue")
        if rec:
            # قولٌ مقبولٌ كشف المسحُ خطأه: السببُ للكاتب صريحاً، ودعاواه الأخرى (إن كان الموضعُ تعاضداً)
            others = [c for c in q.get("claims", []) if c != claim["id"] and ix.get(c, (0, {}))[1].get("status") == "active"]
            facts["scan_why"] = rec["why"]
            facts["current"]["trust"] = q.get("trust")
            facts["requeue"] = {"claim": claim["id"], "tier": rec.get("tier", ""), "scan": rec.get("scan", ""),
                                "other_claims": [
                                    {"claim": c, "excerpt": ix[ix[c][1]["locus_ids"][0]][1]["excerpt"],
                                     "page": ix[ix[c][1]["locus_ids"][0]][1]["page"],
                                     "source": ix[ix[c][1]["locus_ids"][0]][1]["source_id"]} for c in others]}
            if len(claim.get("locus_ids", [])) > 1:
                facts["requeue"]["other_loci"] = [
                    {"page": ix[li][1]["page"], "excerpt": ix[li][1]["excerpt"]}
                    for li in claim["locus_ids"][1:] if li in ix]
        f = out / f"facts_{stem}.json"
        f.write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf-8")
        written.append(f)
    (out / "README.txt").write_text(README, encoding="utf-8")
    print(f"✓ ملفّاتُ حقائق: {len(written)} قولاً (متوقَّفٌ فيه أو مُعادٌ بمسح) ⇐ {out}")
    return written


# ══ ingest ═══════════════════════════════════════════════════════════════════════════════

def _resolve_cond(raw, masala: dict, ix: dict) -> tuple[dict | None, str]:
    """القيدُ بمحلّل الاستخراج نفسه، ثم التحقّقُ من أنه لا يقرأ إلا متغيّرات مسألته وبقيمها."""
    if not isinstance(raw, dict):
        return None, "القيدُ مفقودٌ أو ليس كائناً (‏{\"const\": true} بلا قيد)"
    mid = masala["id"][len("masala:"):].split(".")
    cond = bind(raw, f"{mid[0]}.{mid[1]}")
    if cond is None:
        return None, f"قيدٌ لا يمرّ بمحلّل الشروط: {json.dumps(raw, ensure_ascii=False)}"
    cond = bind_to_masala(cond, masala)
    mine = set(masala.get("variables", []))
    # متغيّرٌ نُقل مع قولٍ من مسألةٍ مدموجة (‏`curate`) نطاقُه غيرُ نطاق المسألة: يُعرف بمفتاحه إن تفرّد
    by_key: dict[str, list[str]] = {}
    for v in mine:
        by_key.setdefault(v.rsplit(".", 1)[-1], []).append(v)

    def fix(e):
        if isinstance(e, dict) and "var" in e and e["var"] not in mine:
            hit = by_key.get(e["var"].rsplit(".", 1)[-1], [])
            return dict(e, var=hit[0]) if len(hit) == 1 else e
        if isinstance(e, dict):
            return {k: ([fix(x) for x in x_] if isinstance(x_, list) else fix(x_) if isinstance(x_, dict) else x_)
                    for k, x_ in e.items()}
        return e
    cond = fix(cond)
    stray = expr_vars(cond) - mine
    if stray:
        return None, f"قيدٌ يقرأ متغيّراً ليس من المسألة: {sorted(stray)}"

    def values_ok(e) -> str:
        if "var" in e:
            v = ix.get(e["var"], (None, {}))[1]
            if v.get("role") == "jawab":
                return f"متغيّرُ الجواب {e['var']} يُكتب في `value` ولا يُقرأ في القيد"
            vals = e["value"] if e["op"] == "in" and isinstance(e["value"], list) else [e["value"]]
            if v.get("type") == "enum" and any(x not in v.get("values", []) for x in vals):
                return f"قيمةٌ ليست من قيم {e['var']}: {e['value']!r} (المسموح {v.get('values')})"
            if v.get("type") == "bool" and any(not isinstance(x, bool) for x in vals):
                return f"{e['var']} نعم/لا فقيمتُه true أو false لا {e['value']!r}"
            return ""
        for k in ("all", "any"):
            if k in e:
                return next((m for m in (values_ok(x) for x in e[k]) if m), "")
        return values_ok(e["not"]) if "not" in e else ""
    bad = values_ok(cond)
    return (None, bad) if bad else (cond, "")


def _find_segment(excerpt: str, pages: dict[int, list[dict]], window: list[int],
                  home: int) -> tuple[int, dict] | None:
    """المقطعُ الذي فيه المقتطفُ **حرفياً بعد التطبيع** (لا تقريبَ كـ`snap`)، وصفحةُ القول الأصل أوّلاً."""
    needle = normalize(excerpt)
    for pg in sorted(window, key=lambda x: x != home):
        for s in pages.get(pg, []):
            if needle in normalize(s["text"]):
                return pg, s
    return None


def _signature(madhhab: str, holder: str, hukm: str, cond: dict) -> tuple:
    """بصمةُ القول للمقارنة: المذهب، والقائلُ مطبَّعاً (بلا تشكيلٍ ولا همزاتٍ ولا فراغاتٍ زائدة)، والحكم، والقيد."""
    return (madhhab, " ".join(normalize(holder or "").split()), hukm, json.dumps(cond, ensure_ascii=False, sort_keys=True))


def _active_signatures(ix: dict, masala_id: str, skip: str = "") -> list[tuple[str, tuple]]:
    """بصماتُ الأقوال النشطة في المسألة (قولٌ له دعوى غيرُ متقاعدة)، عدا القولَ الذي يُعاد صياغتُه."""
    out = []
    for _, r in ix.values():
        if r.get("entity") != "Qawl" or r.get("masala_id") != masala_id or r["id"] == skip:
            continue
        if any(ix.get(c, (None, {}))[1].get("status") not in (None, "retired") for c in r.get("claims", [])):
            out.append((r["id"], _signature(r["madhhab"], r.get("holder", ""), r["ruling"]["hukm"],
                                            r["ruling"]["conditions"])))
    return out


def fresh_id(base_id: str, taken: set[str]) -> str:
    """معرّفٌ **بعد أعلى لاحقةٍ** استُعملت لهذا الأساس في المدوّنة والقفل — لا أوّلُ فراغ (INV-08)."""
    n = 0
    for x in taken:
        if x == base_id:
            n = max(n, 1)
        elif x.startswith(base_id + ".") and x[len(base_id) + 1:].isdigit():
            n = max(n, int(x[len(base_id) + 1:]))
    new = base_id if n == 0 else f"{base_id}.{n + 1}"
    taken.add(new)
    return new


def _contradictions(p: Paths, plan: list[dict]) -> list[str]:
    """تناقضٌ لا يظهر إلا بعد القبول: حارسُ الاتّساق يتخطّى R0، فقولان جديدان لمذهبٍ واحدٍ بقيدٍ واحدٍ
    وحكمين مختلفين (قسمةُ قولٍ مخلوطٍ كـb134) يمرّان الآن، ثم يرفعهما التحكيمُ R1 فيحمرّ الحارس ولا رادّ.
    فيُمتحن الجديدُ هنا **كأنه قُبل**، ويُرفض الشوطُ إن ظهر تناقضٌ لم يكن."""
    from .trust import consistency
    c = load(p.base)
    now = set(consistency(c))
    for x in plan:
        # القديمُ المُعادُ الذي سيخرج بحسمه (دعواه المسمّاةُ وحدها نشطة) لا يُعدّ خصماً لبديله: البديلُ
        # المعاكسُ له هو الإصلاحُ نفسُه (‏«ولا ميراث لهن» ثابتاً ⇐ منتفياً)، لا تناقضٌ في المذهب
        if x.get("claim") and x["old"] in c.entities and _leaves(c.entities, c.entities[x["old"]], x["claim"]):
            c.entities[x["old"]] = dict(c.entities[x["old"]], trust="R0")
        for r in x["rows"]:
            r = dict(r)
            t = r.pop("entity")
            if t == "Qawl":
                r["trust"] = "R1"
            c.entities[r["id"]], c.types[r["id"]] = r, t
    return [f"{x} — افصلهما بقيدٍ من متغيّرات المسألة أو أسقطه (drop)" for x in consistency(c) if x not in now]


def _leaves(ents: dict, q: dict, claim_id: str) -> bool:
    """أيخرج القولُ بتقاعد هذه الدعوى؟ (لا دعوى أخرى له نشطةٌ أو مختلفٌ فيها). `ents`: معرّف ← كيان."""
    return not [c for c in q.get("claims", []) if c != claim_id
                and (ents.get(c) or {}).get("status") in ("active", "disputed")]


def _rerank(p: Paths, qids: set[str]) -> dict[str, str]:
    """رتبةُ القول المستحقّةُ بعد تقاعد دعوى منه (‏`trust.compute_rank`)، ولا تُرفع فوق المعلنة أبداً.
    ⛔ بلا هذا يقول حارسُ الثقة «الرتبة المعلنة R1 أعلى من المستحقة R0» فيُردّ الشوطُ كلُّه؛ وR0 هو ما
    يُخرج به `pack.drop_rejected` القولَ من الحزمة ويُبقيه في `claims/` للتاريخ (INV-08)."""
    from .trust import RANKS, compute_rank, verified_loci
    c = load(p.base)
    ok = verified_loci(c, p.store)
    out = {}
    for q in qids:
        e = c.entities[q]
        got = compute_rank(c, e, ok)
        out[q] = got if RANKS.index(got) < RANKS.index(e.get("trust", "R0")) else e.get("trust", "R0")
    return out


def _guard_errors(p: Paths, with_lock: bool = False) -> list[str]:
    """ما يقوله فحصُ المدوّنة (‏`claims`): أخطاءُ التحميل والإحالات، وحارسُ الثقة، وقفلُ المعرّفات."""
    from .claims import check_id_lock
    from .trust import guard
    c = load(p.base)
    out = c.errors + ([] if c.errors else guard(c, p.store))
    return out + (check_id_lock(c, p.base / "ids.lock") if with_lock else [])


ADD_HELD = ("camp_lost:held", "value_question:held")   # المسألةُ التي يُضاف إليها قولٌ ساقطٌ لم يُكتب قطّ
BRIDGE_ENTITY = "KhilafLink"    # صفُّ جسر الخلاف (‏`faraid_khilaf`) — يُقرأ من ملفّات الحزمة نفسها
BRIDGE_MARK = "أُضيف لوجهٍ غير مربوط في جسر الخلاف"   # سطرُ التاريخ في دعوى القول المكتوب لوجه جسر (D-233)


def _bridge_gap(bridges: dict, bridge: str, mid: str) -> tuple[dict | None, str]:
    """**الاستخراجُ الموجَّه لوجه الجسر** (D-201 · D-233): `bridge` = «khilaf:<رمز>@<مذهب>» وجهٌ في جسر الخلاف
    **غيرُ مربوط** (لا `links` له)، والمسألةُ من `masail` صفّه. فهذا وحده يجيز إضافةَ قولٍ R0 إلى مسألةٍ **نشطة**:
    الوجهُ يمنع عرضَ الحساب بلا مصدر (A8)، والقولُ لا يُشحن مقبولاً قبل ورقةٍ عمياء. ⛔ لا وجهَ مربوطاً ولا مسألةَ
    خارج الصفّ: ذاك قولٌ لا يطلبه الجسرُ فمسارُه الاستخراج."""
    code, _, madhhab = str(bridge).rpartition("@")
    hit = bridges.get(code)
    if not code or hit is None:
        return None, f"لا صفَّ في جسر الخلاف بالرمز {code or bridge!r}"
    row = hit[1]
    if row.get("kind") != "khilaf" or madhhab not in (row.get("madhahib") or []):
        return None, f"{bridge}: ليس وجهاً يُخرجه الحلّالُ في صفّه"
    if (row.get("links") or {}).get(madhhab):
        return None, f"{bridge}: مربوطٌ من قبل — لا يُكتب له قولٌ موجَّه"
    if mid not in (row.get("masail") or []):
        return None, f"{bridge}: المسألةُ {mid} ليست من مسائل صفّه"
    return {"code": code, "madhhab": madhhab}, ""


def _jawab_var(ix: dict, m: dict) -> dict | None:
    """متغيّرُ الجواب في مسألة القيمة (‏`role: jawab`)، أو لا شيء في مسألة «هل»."""
    vs = [ix[v][1] for v in m.get("variables", []) if ix.get(v, (None, {}))[1].get("role") == "jawab"]
    return vs[0] if len(vs) == 1 else None


def _kitab_of(ix: dict, masala_id: str, source_id: str) -> str | None:
    """كتابُ المسألة في هذا المصدر: من مواضع أقوالها القائمة (‏`path[0]`)، إن اتّفقت على واحد."""
    books = {ix[li][1]["path"][0] for _, r in ix.values() if r.get("entity") == "Claim"
             and ix.get(r.get("subject_ref"), (None, {}))[1].get("masala_id") == masala_id
             for li in r.get("locus_ids", []) if li in ix and ix[li][1].get("source_id") == source_id
             and ix[li][1].get("path")}
    return books.pop() if len(books) == 1 else None


def _plan_add(p: Paths, ans: dict, where: str, ix: dict, taken: set[str], stores: dict, born_here: list,
              sha: str, queue: list[dict], stamp: str, kitab: str | None = None,
              bridges: dict | None = None, proposal_model: str = WRITER) -> tuple[dict | None, list[str]]:
    """**إضافةُ معسكرٍ ساقطٍ لم يُكتب قطّ** (P-012 المرحلة 2): مسألةٌ محجوبةٌ (‏`ADD_HELD`) سقط منها قولٌ عند
    الاستخراج نفسِه (رُفض مقتطفُه فلم يُكتب له قولٌ يُعاد صياغتُه)، فيُكتب قولُه الآن **قولاً جديداً R0** من نصّ
    المخزن بالشروط نفسِها (مقتطفٌ حرفيٌّ من متن المؤلف، والقيدُ بمحلّل الشروط، ولا تكرار) — ولا يُقاعَد شيء.

    الجواب: `{"masala": …, "add": true, "source": "src:…", "page": N, "why": "…", "resolves": [<قول المسودّة في الطابور>],
    "aqwal": [{who, madhhab, hukm, conditions, excerpt}]}`، وفي القول `excerpts: [آخرُ ص N، أوّلُ ص N+1]` بدل `excerpt`
    حين تعبر الجملةُ الحدّ (زوجُ حدٍّ يحرسه `trust.pair_problem`). و`resolves` بنودُ مسودّاتٍ في الطابور رُفضت عند
    الاستخراج لهذا المعسكر نفسِه: تخرج من الطابور إلى سجلّ recast بنصّها كاملاً (لا يُمحى أثر).

    **ووجهُ الجسر** (D-233): `"bridge": "khilaf:<رمز>@<مذهب>"` يجيز المسألةَ النشطة بشروط `_bridge_gap`، وكلُّ قولٍ
    فيه بمذهب الوجه نفسه، وفي مسألة القيمة يحمل `value` من قيم متغيّر جوابها (وإلا رُفض)؛ ويُضاف القولُ الجديدُ
    مرشّحاً (‏`candidates`) في صفّ الوجه في الكتابة نفسها، فيرقّيه `faraid_khilaf relink` إن قُبل وبلغ ≥R2.
    وللزكاة (D-226) يحمل كلّ قول `bridge_value` صريحةً من قيم الوجه وتطابق قيمةَ المذهب في المحرّك؛
    وهي مقابلةٌ محرَّرة مستقلة عن `value` الداخلية لمتغيّر الجواب، فلا تُخمَّن من رمزها."""
    from .trust import pair_problem
    errors: list[str] = []
    mid = ans.get("masala", "")
    m = ix.get(mid, (None, {}))[1]
    why = str(ans.get("why") or "").strip()
    if m.get("entity") != "Masala" or m.get("status") == "retired":
        return None, [f"{where}: لا مسألةَ حيّةً بهذا المعرّف"]
    if not mid.startswith(f"masala:{ans.get('_pack')}."):
        return None, [f"{where}: المسألةُ ليست من حزمة {ans.get('_pack')}"]
    gap = None
    if ans.get("bridge") is not None:
        gap, gwhy = _bridge_gap(bridges or {}, ans["bridge"], mid)
        if gap is None:
            return None, [f"{where}: {gwhy}"]
    elif not set(m.get("tags", [])) & set(ADD_HELD):
        return None, [f"{where}: لا يُضاف قولٌ إلا لمسألةٍ محجوبة ({' أو '.join(ADD_HELD)}) أو لوجهٍ غير مربوط في جسر"
                      " الخلاف (‏`bridge`) — وغيرُها مسارُه الاستخراج"]
    from .source_question import verified_origin, MARK as SOURCE_MARK
    try:
        source_origin = verified_origin(p.base, m, ix, p.store)
    except SystemExit as exc:
        return None, [f"{where}: {exc}"]
    jv = _jawab_var(ix, m)
    bridge_values = {}
    if gap and ans.get("_pack") == "zakat":
        from .zakat_khilaf import engine
        try:
            values, table = engine()
        except OSError as e:
            return None, [f"{where}: تعذّر قراءة مصدر قيم محرّك الزكاة: {e}"]
        allowed = values.get(gap["code"], ())
        wanted = (table.get(gap["code"]) or {}).get(gap["madhhab"])
    if not why:
        return None, [f"{where}: إضافةٌ بلا سببٍ صريح"]
    sid, page = ans.get("source", ""), ans.get("page")
    if not isinstance(page, int) or not sid.startswith("src:"):
        return None, [f"{where}: `source` و`page` (عدد) إلزاميّان"]
    segs = stores.setdefault(sid, load_store(sid, p.store))
    book = kitab or ans.get("kitab") or _kitab_of(ix, mid, sid)
    if not book:
        return None, [f"{where}: لا يُعرف كتابُ المسألة في {sid} — اذكر `kitab`"]
    pages = pages_of(segs, book)
    if page not in pages:
        return None, [f"{where}: لا متنَ للمؤلف في ص{page} من «{book}»"]
    aqwal = ans.get("aqwal")
    if not isinstance(aqwal, list) or not aqwal:
        return None, [f"{where}: لا أقوال"]
    rows, new_ids, items = [], [], []
    for i, a in enumerate(aqwal, 1):
        tag = f"{where} القول {i}"
        bad: list[str] = []
        if not isinstance(a, dict):
            errors.append(f"{tag}: ليس كائناً")
            continue
        who = str(a.get("who") or "").strip()
        madhhab, hukm = a.get("madhhab"), a.get("hukm")
        parts = a.get("excerpts") if a.get("excerpts") is not None else [a.get("excerpt")]
        if not who:
            bad.append(f"{tag}: قائلٌ فارغ")
        if madhhab not in MADHHABS:
            bad.append(f"{tag}: مذهبٌ غيرُ مسموح {madhhab!r}")
        if hukm not in HUKMS:
            bad.append(f"{tag}: حكمٌ غيرُ مسموح {hukm!r}")
        if gap and madhhab != gap["madhhab"]:
            bad.append(f"{tag}: مذهبُه {madhhab!r} غيرُ مذهب الوجه {gap['madhhab']!r}")
        if jv is not None and a.get("value") not in (jv.get("values") or []):
            bad.append(f"{tag}: مسألةُ قيمة — `value` من {jv.get('values')} إلزاميّ، لا {a.get('value')!r}")
        if jv is not None and (not isinstance(hukm, str) or hukm not in VALUE_HUKMS):
            bad.append(f"{tag}: جوابُ القيمة يحتاج حكمًا موجبًا، لا {hukm!r}")
        if jv is None and a.get("value") is not None:
            bad.append(f"{tag}: `value` في مسألةٍ لا متغيّرَ جوابٍ لها")
        if gap and ans.get("_pack") == "zakat":
            bridge_value = a.get("bridge_value")
            if bridge_value is None:
                bad.append(f"{tag}: `bridge_value` صريحة إلزاميّة لمرشّح الزكاة، مستقلة عن `value`")
            elif bridge_value not in allowed:
                bad.append(f"{tag}: `bridge_value` {bridge_value!r} ليست من قيم الوجه {allowed}")
            elif wanted is None:
                bad.append(f"{tag}: المحرّك لا يُسند لهذا المذهب قيمةً (null) — لا مرشّحَ قبل تصحيح الجدول")
            elif bridge_value != wanted:
                bad.append(f"{tag}: المرشّح يشهد لـ{bridge_value} والمحرّك يحسب {wanted}")
        cond, cwhy = _resolve_cond(a.get("conditions"), m, ix)
        if cond is None:
            bad.append(f"{tag}: {cwhy}")
        if not isinstance(parts, list) or len(parts) not in (1, 2) or not all(isinstance(x, str) for x in parts):
            bad.append(f"{tag}: `excerpt` نصٌّ واحد، أو `excerpts` شطرا جملةٍ تعبر الحدّ (اثنان)")
            parts = []
        hits = []
        for j, ex in enumerate(parts):
            pg = page + j
            words = len(normalize(ex).split())
            # الشطرُ الثاني تمامُ جملةٍ عند رأس الصفحة («من فقهاء الأمصار مالك…»): ثلاثُ كلماتٍ تكفيه
            if not 3 <= words <= 60:
                bad.append(f"{tag}: المقتطف {words} كلمةً — المقبول من 3 إلى 60")
                continue
            hit = _find_segment(ex, pages, [pg], pg)
            if hit is None:
                bad.append(f"{tag}: المقتطف ليس حرفياً في مقطعٍ واحدٍ من متن المؤلف في ص{pg} (INV-01)")
                continue
            hits.append((ex, hit))
        if bad:
            errors += bad
            continue
        sig = _signature(madhhab, who, hukm, cond)
        twin = next((x for x, sg in _active_signatures(ix, mid) if sg == sig), None) \
            or next((x[0] for x, sg in born_here if sg == sig and x[1] == mid), None)
        if twin:
            errors.append(f"{tag}: يطابق قولاً نشطاً في المسألة نفسها ({twin}) — مكرَّرٌ لا معسكرٌ ساقط")
            continue
        born_here.append(((f"{mid} القول {i}", mid), sig))
        nq = fresh_id(f"qawl:{mid[len('masala:'):]}.{madhhab}", taken)
        loci = []
        for ex, (pg, seg) in hits:
            loc, cl, qw = claim_rows(qid=nq, mid=mid, madhhab=madhhab, holder=who, hukm=hukm, cond=cond,
                                     excerpt=normalize(ex), page=pg, seg=seg, source_id=sid, model=proposal_model,
                                     run=f"recast:{stamp}", vmodel="", verdict=None, version=ADD_VERSION)[:3]
            if (why_loc := verify_locus(loc, segs)):
                errors.append(f"{tag}: {why_loc} (INV-01)")
                break
            loci.append(loc)
            if len(loci) == 1:
                claim, qawl = cl, qw
                if jv is not None:
                    qawl["ruling"]["value"] = {"var": jv["id"], "value": a["value"]}
        else:
            claim["locus_ids"] = [x["id"] for x in loci]
            if len(loci) == 2:
                from .claims import Corpus
                probe = Corpus()
                for x in loci:
                    probe.entities[x["id"]], probe.types[x["id"]] = x, "Locus"
                if (pwhy := pair_problem(probe, claim, p.store, {sid: segs})):
                    errors.append(f"{tag}: {pwhy}")
                    taken.discard(nq)
                    continue
            if claim["id"] in taken:
                errors.append(f"{tag}: معرّفُ الدعوى {claim['id']} مستعملٌ من قبل (INV-08)")
                continue
            taken.add(claim["id"])
            claim["verifier"] = {"models": [], "agree": False}
            mark = f"{BRIDGE_MARK} {ans['bridge']}" if gap else (SOURCE_MARK if source_origin else ADD_MARK)
            claim["history"] = [f"{stamp} {mark} في {mid} ({proposal_model}، {ADD_VERSION}) — {why} — ينتظر تحكيماً أعمى"]
            have = set(ix) | {r["id"] for r in rows}
            rows += [x for x in loci if x["id"] not in have] + [claim, qawl]
            new_ids.append(nq)
            if gap and ans.get("_pack") == "zakat":
                bridge_values[nq] = a["bridge_value"]
            items.append({"why": DISPUTE, "qawl": nq, "excerpt": " … ".join(x["excerpt"] for x in loci),
                          "added_to": mid, "model": proposal_model,
                          "verifier": {"agree": False,
                                       "why": (SOURCE_MARK + " ولم يُدقَّق بعد — يُحكَّم بورقةٍ عمياء" if source_origin else
                                               "معسكرٌ ساقطٌ كُتب من نصّ المخزن ولم يُدقَّق بعد — يُحكَّم بورقةٍ عمياء")}})
            continue
        taken.discard(nq)
    drafts = []
    for d in ans.get("resolves") or []:
        hit = [r for r in queue if r.get("qawl") == d and r.get("why") != DISPUTE and isinstance(r.get("draft"), dict)]
        if not hit or not d.startswith(f"qawl:{mid[len('masala:'):]}."):
            errors.append(f"{where}: `resolves` {d}: لا مسودّةَ مرفوضةً بهذا القول من هذه المسألة في الطابور")
            continue
        drafts += hit
    if errors:
        return None, errors
    return {"old": mid, "add": True, "drop": False, "why": why, "rows": rows, "new": new_ids, "items": items,
            "file": ix[mid][0], "sha": sha, "drafts": drafts, "by": proposal_model,
            **({"bridge": gap} if gap else {}), **({"bridge_values": bridge_values} if bridge_values else {})}, []


def ingest(pack: str, answers: Path, p: Paths | None = None, dry_run: bool = False,
           stamp: str | None = None, kitab: str | None = None, proposal_model: str = WRITER) -> dict:
    # الهويةُ من استدعاء المشغّل وحده، لا من حقول جواب النموذج، وبلا تغييرٍ لهوية الصفوف القديمة.
    if not isinstance(proposal_model, str) or not proposal_model or any(c.isspace() for c in proposal_model) \
            or extractor_family(proposal_model) is None:
        raise ValueError("`proposal_model` يجب أن يحدّد كاتب جلسة معروفاً من Claude أو GPT")
    p = p or Paths()
    stamp = stamp or time.strftime("%Y-%m-%d")
    files = _pack_rows(p, pack)
    ix = _index(files)
    bridges = {r["code"]: (f, r) for f, rows in files.items() for r in rows
               if r.get("entity") == BRIDGE_ENTITY and r.get("code")}
    todo = eligible(p, pack, files)
    kids = born(p, files)
    pending, _ = _requeue_log(p)
    lock = p.base / "ids.lock"
    taken = set(lock.read_text(encoding="utf-8").split()) if lock.exists() else set()
    taken |= set(ix)
    errors: list[str] = []
    plan: list[dict] = []
    skipped: list[str] = []
    stores: dict[str, list[dict]] = {}
    seen: set[str] = set()
    born_here: list[tuple[tuple[str, str], tuple]] = []   # الأقوالُ المولودةُ في هذا الشوط نفسه: لا يتكرّر اثنان منها
    for af in sorted(answers.glob("out_*.json")):
        try:
            ans = json.loads(af.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(f"{af.name}: JSON معطوب ({e})")
            continue
        qid = ans.get("qawl", "") if isinstance(ans, dict) else ""
        sha = hashlib.sha256(af.read_bytes()).hexdigest()[:16]   # بصمةُ الجواب كما كتبه الكاتب، للمراجعة
        if isinstance(ans, dict) and ans.get("add") is True:
            where = f"{af.name} ({ans.get('masala') or '؟'})"
            done = [x for x in _rows(p.log) if x.get("add") and x.get("answer_sha") == sha]
            if done:
                skipped.append(ans.get("masala", ""))     # طُبّق من قبل بالجواب نفسِه: التكرارُ بلا أثر
                continue
            # وجوهُ الجسر المختلفة في المسألة الواحدة (الأكدريّةُ للمالكيّة والحنابلة) أجوبةٌ مختلفة: كتبُها مختلفة
            key = f"{ans.get('masala')}@{ans['bridge']}" if ans.get("bridge") else ans.get("masala")
            if key in seen:
                errors.append(f"{where}: جوابا إضافةٍ للمسألة نفسها — اجمعهما في جوابٍ واحد")
                continue
            seen.add(key)
            x, bad = _plan_add(p, dict(ans, _pack=pack), where, ix, taken, stores, born_here, sha, _rows(p.queue),
                               stamp, kitab, bridges=bridges, proposal_model=proposal_model)
            errors += bad
            if x:
                plan.append(x)
            continue
        where = f"{af.name} ({qid or '؟'})"
        if qid in seen:
            errors.append(f"{where}: جوابان للقول نفسه")
            continue
        seen.add(qid)
        if qid in ix and ix[qid][1].get("entity") == "Qawl" and _recast_done(ix, ix[qid][1]):
            skipped.append(qid)            # طُبّق من قبل: التكرارُ بلا أثر
            continue
        if qid in pending:
            skipped.append(qid)            # مُعادٌ كُتب بديلُه وينتظر تحكيمَه: التكرارُ بلا أثر
            continue
        if qid in kids:
            errors.append(f"{where}: وُلد من إعادة صياغةٍ أو ترميزٍ سابق فلا يُعاد صياغتُه ثانيةً — مسارُه `recast finalize`")
            continue
        if qid not in todo:
            errors.append(f"{where}: ليس قولاً R0 متوقَّفاً فيه (بندُ نزاع + دعوى مختلفٌ فيها + آخرُ حكمٍ توقّف)"
                          " ولا قولاً أُعيد بسببٍ مسجَّل (‏`recast requeue`) — لا يُمسّ")
            continue
        t = todo[qid]
        # المُعادُ بمسح: القديمُ يبقى حتى يُحكَّم البديل (‏`keep_old`)، ولا يُقاعَد منه إلا دعواه المسمّاة
        req = {"requeue": t["requeue"], "claim": t["claim"]["id"]} if t.get("requeue") else {}
        if ans.get("drop") is True:
            why = str(ans.get("why") or "").strip()
            if not why:
                errors.append(f"{where}: `drop` بلا سبب — لا يُقاعَد قولٌ بلا سببٍ صريح")
                continue
            plan.append({"old": qid, "drop": True, "why": why, "rows": [], "new": [], "items": [], "file": ix[qid][0],
                         "sha": sha, "by": proposal_model, **req})
            continue
        aqwal = ans.get("aqwal")
        if not isinstance(aqwal, list) or not aqwal:
            errors.append(f"{where}: لا أقوالَ ولا `drop` مسبَّب — لا يُقاعَد قديمٌ بلا بديل")
            continue
        q, claim = t["qawl"], t["claim"]
        old_locus = ix[claim["locus_ids"][0]][1]
        sid = old_locus["source_id"]
        segs = stores.setdefault(sid, load_store(sid, p.store))
        pages = pages_of(segs, kitab or old_locus["path"][0])
        window = _claim_window(ix, claim, pages)
        masala = ix[q["masala_id"]][1]
        rows, new_ids, bad, items = [], [], [], []
        for i, a in enumerate(aqwal, 1):
            tag = f"{where} القول {i}"
            if not isinstance(a, dict):
                bad.append(f"{tag}: ليس كائناً")
                continue
            who = str(a.get("who") or "").strip()
            madhhab, hukm, excerpt = a.get("madhhab"), a.get("hukm"), str(a.get("excerpt") or "")
            if not who:
                bad.append(f"{tag}: قائلٌ فارغ — القائلُ المبهمُ علّةُ التوقّف نفسُها")
            if madhhab not in MADHHABS:
                bad.append(f"{tag}: مذهبٌ غيرُ مسموح {madhhab!r} (المسموح {MADHHABS})")
            if hukm not in HUKMS:
                bad.append(f"{tag}: حكمٌ غيرُ مسموح {hukm!r}")
            cond, why = _resolve_cond(a.get("conditions"), masala, ix)
            if cond is None:
                bad.append(f"{tag}: {why}")
            # مسألةٌ جوابُها قيمة (P-012): القيمةُ في `value` لا في القيد (القيودُ للوقائع)، وإلا عُرض حكمٌ بلا جواب (D-273)
            jv = _jawab_var(ix, masala)
            if jv is not None and a.get("value") not in (jv.get("values") or []):
                bad.append(f"{tag}: مسألةُ قيمة — `value` من {jv.get('values')} إلزاميّ، لا {a.get('value')!r}")
            if jv is None and a.get("value") is not None:
                bad.append(f"{tag}: `value` في مسألةٍ لا متغيّرَ جوابٍ لها")
            words = len(normalize(excerpt).split())
            if not 3 <= words <= 60:
                bad.append(f"{tag}: المقتطف {words} كلمةً — المقبول من 3 إلى 60")
            hit = _find_segment(excerpt, pages, window, old_locus["page"]) if words >= 3 else None
            if hit is None:
                bad.append(f"{tag}: المقتطف ليس حرفياً في مقطعٍ واحدٍ من متن المؤلف في الصفحات {window} (INV-01)")
            if bad:
                continue
            # ⛔ ولا قولٌ جديدٌ هو قولٌ نشطٌ في المسألة نفسها (المذهب، والقائل بعد التطبيع، والحكم، والقيد):
            #    قِيس 2026-09-30 — «أهل العراق» في b174 وُلد مكرَّراً من recast فظهر في المسألة مرّتين
            sig = _signature(madhhab, who, hukm, cond)
            twin = next((x for x, sg in _active_signatures(ix, q["masala_id"], skip=qid) if sg == sig), None) \
                or next((x for x, sg in born_here if sg == sig and x[1] == q["masala_id"]), None)
            if twin:
                bad.append(f"{tag}: يطابق قولاً نشطاً في المسألة نفسها ({twin if isinstance(twin, str) else twin[0]}) — "
                           "مكرَّرٌ لا صياغةٌ جديدة")
                continue
            born_here.append(((f"{qid} القول {i}", q["masala_id"]), sig))
            pg, seg = hit
            nq = fresh_id(f"qawl:{q['masala_id'][len('masala:'):]}.{madhhab}", taken)
            new = claim_rows(qid=nq, mid=q["masala_id"], madhhab=madhhab, holder=who, hukm=hukm, cond=cond,
                             excerpt=normalize(excerpt), page=pg, seg=seg, source_id=sid, model=proposal_model,
                             run=f"recast:{stamp}", vmodel="", verdict=None, version=VERSION)
            loc, cl, qw = new
            if jv is not None:
                qw["ruling"]["value"] = {"var": jv["id"], "value": a["value"]}
            why_loc = verify_locus(loc, segs)
            if why_loc:
                bad.append(f"{tag}: {why_loc} (INV-01)")
                taken.discard(nq)
                continue
            if cl["id"] in taken:
                bad.append(f"{tag}: معرّفُ الدعوى {cl['id']} مستعملٌ من قبل (INV-08)")
                continue
            taken.add(cl["id"])
            # ⛔ لا مدقّقَ شهد بعد: `models` فارغة و`agree: false`، والدعوى `disputed` حتى تحكّمها ورقةٌ عمياء
            cl["verifier"] = {"models": [], "agree": False}
            cl["history"] = [f"{stamp} {MARK} من {qid} ({proposal_model}، {VERSION}) — ينتظر تحكيماً أعمى"]
            rows += ([loc] if loc["id"] not in ix and loc["id"] not in {r["id"] for r in rows} else []) + [cl, qw]
            new_ids.append(nq)
            items.append({"why": DISPUTE, "qawl": nq, "excerpt": loc["excerpt"], "recast_from": qid,
                          "verifier": {"agree": False,
                                       "why": "أُعيدت صياغتُه من نصّ المخزن ولم يُدقَّق بعد — يُحكَّم بورقةٍ عمياء"},
                          "model": proposal_model, **({"requeue": True} if req else {})})
        if bad:
            errors += bad
            continue
        plan.append({"old": qid, "drop": False, "why": "", "rows": rows, "new": new_ids, "items": items,
                     "file": ix[qid][0], "sha": sha, "by": proposal_model, **req, **({"keep_old": True} if req else {})})

    if not errors and plan:
        errors += _contradictions(p, plan)
    stats = {"recast": [(x["old"], x["new"]) for x in plan if not x["drop"] and not x.get("add")],
             "added": [(x["old"], x["new"]) for x in plan if x.get("add")],
             "dropped": [x["old"] for x in plan if x["drop"]], "skipped": skipped, "errors": errors,
             "pending": sorted(set(todo) - seen - kids), "applied": False}
    if errors:
        print("✗ لم يُكتب شيء — أجوبةٌ مرفوضة:\n  " + "\n  ".join(errors))
        return stats
    if dry_run or not plan:
        print(f"✓ ({'تجربة' if dry_run else 'لا جديد'}) {_say(stats)}")
        return stats

    _write(p, pack, files, plan, stamp)
    stats["applied"] = True
    print(f"✓ {_say(stats)}")
    return stats


def _targets(x: dict, old: dict) -> set[str]:
    """الدعاوى التي يقاعدها بندُ الخطّة: المُعادُ بمسح تُقاعَد دعواه المسمّاةُ وحدها، ولا شيءَ منه قبل حسم
    بديله (‏`keep_old`)؛ وغيرُه كلُّ دعاواه."""
    return set() if x.get("keep_old") else {x["claim"]} if x.get("claim") else set(old["claims"])


def _unlink_explain(files: dict[Path, list[dict]], gone: set[str]) -> list[dict]:
    """شرحٌ مربوطٌ تُسند جملُه (‏`sentence_claims`) إلى دعوى من `gone` بُني على حقائقَ سقطت: يُرفع مفتاحا
    الشرح عن مسألته ويبقى نصُّه تاريخاً (كما في `retag cascade` و`curate reframe`)، فلا يُشحن
    (‏`explain.drop_unverified_explanations`) ولا يُحمِّر `corpus_guard` ولا `drift_guard`.
    يعدّل صفوفَ المسائل في `files` مكانها، ويعيد لكلّ مفتاحٍ فُكّ `{masala, field, key, claims}`.
    ⛔ المسألةُ المتقاعدة لا تُمسّ: شرحُها تاريخٌ لا يُشحن أصلاً (‏`corpus_guard` يتخطّاها)."""
    if not gone:
        return []
    refs: dict[str, set[str]] = {}
    for rows in files.values():
        for t in rows:
            if t.get("entity") == "Text" and t.get("kind") in EXPLAIN_KINDS:
                hit = {i for ids in t.get("sentence_claims") or [] for i in ids} & gone
                if hit:
                    refs.setdefault(t["key"], set()).update(hit)
    out = []
    for rows in files.values():
        for m in rows:
            if m.get("entity") != "Masala" or m.get("status") == "retired":
                continue
            hit = sorted({i for f in EXPLAIN_FIELDS if m.get(f) for i in refs.get(m[f], ())})
            if not hit:
                continue
            for f in EXPLAIN_FIELDS:   # المفتاحان معاً: الشرحان كُتبا وحُكّما على حقائقَ واحدة
                if m.get(f):
                    out.append({"masala": m["id"], "field": f, "key": m.pop(f), "claims": hit})
    return out


def _log(p: Paths, pack: str, plan: list[dict], stamp: str) -> None:
    """سطرُ سجلّ recast لكلّ بندٍ من الخطّة (إلحاقيّ)."""
    p.log.parent.mkdir(parents=True, exist_ok=True)
    with p.log.open("a", encoding="utf-8") as fh:
        for x in plan:
            fh.write(json.dumps({"date": stamp, "pack": pack, "old": x["old"], "new": x["new"], "drop": x["drop"],
                                 "why": x["why"], "by": x.get("by", WRITER), "version": VERSION, "machine": True,
                                 "answer_sha": x.get("sha", ""),
                                 **({"masala": x["masala"], "tag": x["tag"]} if x.get("tag") else {}),
                                 **({"requeue": True, "claim": x["claim"], "scan_why": x["requeue"]["why"]}
                                    if x.get("requeue") else {}),
                                 **({"settled": True, "accepted": x.get("accepted", [])} if x.get("settle") else {}),
                                 **({"cured": True} if x.get("cured") else {}),
                                 **({"final": True} if x.get("final") else {}),
                                 **({"unlinked": x["unlinked"]} if x.get("unlinked") else {}),
                                 **({"add": True, "resolved_drafts": x.get("drafts", [])} if x.get("add") else {}),
                                 **({"bridge": f"{x['bridge']['code']}@{x['bridge']['madhhab']}"}
                                    if x.get("bridge") else {})},
                                ensure_ascii=False) + "\n")


def _explain_log(p: Paths, unlinked: list[dict], stamp: str, why: str, by: str) -> None:
    """سببُ كلِّ شرحٍ فُكّ ربطُه في `qa/explain_log.jsonl` (إلحاقيّ؛ سطرٌ بـ`op` لا بـ`key_sha`)."""
    if not unlinked:
        return
    p.explain_log.parent.mkdir(parents=True, exist_ok=True)
    with p.explain_log.open("a", encoding="utf-8") as fh:
        for u in unlinked:
            fh.write(json.dumps({"date": stamp, "op": "unlink_explain", "masala": u["masala"], "field": u["field"],
                                 "key": u["key"], "claims": u["claims"],
                                 "why": f"{why} ({'، '.join(u['claims'])})", "by": by}, ensure_ascii=False) + "\n")


UNLINK_WHY = "شرحٌ يُسند إلى دعوى تقاعدت بـ`recast` — بُني على حقائقَ سقطت، ويبقى نصُّه تاريخاً"


def _write(p: Paths, pack: str, files: dict[Path, list[dict]], plan: list[dict], stamp: str) -> list[dict]:
    """الكتابة: لقطةٌ، ففحصٌ قبل، فكتابة، ففحصٌ بعد، فردٌّ عند خطأٍ جديد، فقفلٌ، فسطرُ سجلّ.
    يعيد ما فُكّ من ربط الشروح (‏`_unlink_explain`)."""
    lock = p.base / "ids.lock"
    snap_files = {f: f.read_text(encoding="utf-8") for f in files}
    q_before = p.queue.read_text(encoding="utf-8") if p.queue.exists() else None
    lock_before = lock.read_text(encoding="utf-8") if lock.exists() else None
    before = set(_guard_errors(p, with_lock=True))
    queue = _rows(p.queue)
    olds = {x["old"] for x in plan}
    rerank: set[str] = set()
    retired_now: dict[str, str] = {}   # دعوى تقاعدت في هذا الشوط ← قولُها القديم
    for x in plan:
        rows = files[x["file"]]
        if x.get("add"):
            rows += x["rows"]      # ⛔ الإضافةُ لا تُقاعد شيئاً: قولٌ جديدٌ بجوار أقوال مسألته
            if x.get("bridge"):    # D-233: القولُ الموجَّه مرشّحٌ في صفّ وجهه، يرقّيه `relink` إن قُبل وبلغ ≥R2
                b = x["bridge"]
                row = next(r for rs in files.values() for r in rs
                           if r.get("entity") == BRIDGE_ENTITY and r.get("code") == b["code"])
                have = {c.get("qawl_id") for c in row.get("candidates") or []}
                row["candidates"] = (row.get("candidates") or []) + [
                    {"madhhab": b["madhhab"], "masala_id": x["old"], "qawl_id": q,
                     **({"value": x["bridge_values"][q]} if "bridge_values" in x else {}),
                     "why": f"مكتوبٌ لهذا الوجه من نصّ المخزن ({stamp}، D-233): {x['why']}"}
                    for q in x["new"] if q not in have]
            continue
        scan = f" — {x['requeue']['why']}" if x.get("requeue") else ""
        reason = (f"{MARK}: {'، '.join(x.get('accepted') or x['new'])}{scan}" if not x["drop"]
                  else f"{x.get('mark', MARK)} ثم أُسقط نهائياً: {x['why']}" if x.get("final")
                  else f"{MARK}: لا قولَ ثابتاً في النصّ — {x['why']}{scan}")
        old = next(r for r in rows if r.get("id") == x["old"])
        targets = _targets(x, old)
        for r in rows:
            if r.get("entity") == "Claim" and r.get("id") in targets and r.get("status") != "retired":
                r["status"] = "retired"
                r["history"] = r.get("history", []) + [f"{stamp} تقاعد: {reason}"]
                retired_now[r["id"]] = x["old"]
        if x.get("claim") and targets:
            rerank.add(x["old"])
        rows += x["rows"]
        ents = {r["id"]: r for rs in files.values() for r in rs if r.get("id")}
        # ⛔ الوسمُ حين يخرج القولُ من مسألته بلا بديلٍ مقبول؛ أمّا فكُّ موضع تعاضدٍ عن قولٍ باقٍ فلا يُسقط قولاً
        if x["drop"] and (not x.get("claim") or _leaves(ents, old, x["claim"])):
            # ⛔ INV-12: إسقاطُ قولٍ من مسألةٍ خلافية يوهم الاتفاق — فتُوسَم المسألةُ بأنّ فيها قولاً لم يُصَغ
            mid = old["masala_id"]
            m = next(r for rs in files.values() for r in rs if r.get("id") == mid and r.get("entity") == "Masala")
            tag = f"{UNFORMULATED}{x['old']}"
            if tag not in m.get("tags", []):
                m["tags"] = sorted(set(m.get("tags", [])) | {tag})
            x["masala"], x["tag"] = mid, tag
    # ⛔ والشرحُ المربوطُ الذي تُسند جملُه إلى دعوى تقاعدت الآن: يُفكّ ربطُه (وإلا احمرّ `corpus_guard`
    #    و`drift_guard` بإحالةٍ إلى دعوى ليست نشطة — قِيس 2026-09-30 في b283 بعد حسم other.2)
    unlinked = _unlink_explain(files, set(retired_now))
    for x in plan:
        mine = {c for c, o in retired_now.items() if o == x["old"]}
        x["unlinked"] = [f"{u['masala']}:{u['field']}" for u in unlinked if mine & set(u["claims"])]
    queue = [r for r in queue if not (r.get("why") == DISPUTE and r.get("qawl") in olds)]
    # مسودّاتُ المعسكر المضاف (رُفضت عند الاستخراج) تخرج من الطابور، ونصُّها كاملاً في سطر السجلّ (‏`_log`)
    gone_drafts = [json.dumps(d, ensure_ascii=False, sort_keys=True) for x in plan for d in x.get("drafts", [])]
    queue = [r for r in queue if json.dumps(r, ensure_ascii=False, sort_keys=True) not in gone_drafts]
    queue += [it for x in plan for it in x["items"]]   # يلتقطها `adjudicate export` في ورقةٍ عمياء عادية

    def restore(why: list[str]):
        for f, text in snap_files.items():
            f.write_text(text, encoding="utf-8")
        for path, text in ((p.queue, q_before), (lock, lock_before)):
            if text is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(text, encoding="utf-8")
        raise SystemExit("✗ ظهر في المدوّنة خطأٌ جديد فرُدّت الملفّات:\n  " + "\n  ".join(why[:10]))

    def flush():
        for f in files:   # الملفّاتُ كلُّها: المسألةُ الموسومة قد تكون في غير ملفّ القول
            if _dump(files[f]) != snap_files[f]:
                f.write_text(_dump(files[f]), encoding="utf-8")
    flush()
    if rerank:
        ranks = _rerank(p, rerank)
        for rs in files.values():
            for r in rs:
                if r.get("id") in ranks:
                    r["trust"] = ranks[r["id"]]
        flush()
    p.queue.parent.mkdir(parents=True, exist_ok=True)
    p.queue.write_text(_dump(queue), encoding="utf-8")
    fresh = [e for e in _guard_errors(p) if e not in before]
    if fresh:
        restore(fresh)
    write_lock(load(p.base), lock)            # = claims --lock: المعرّفاتُ الجديدة تدخل القفل ولا تخرج
    fresh = [e for e in _guard_errors(p, with_lock=True) if e not in before]
    if fresh:
        restore(fresh)
    _log(p, pack, plan, stamp)
    _explain_log(p, unlinked, stamp, UNLINK_WHY, "recast")
    return unlinked


def _cured(ix: dict, rec: dict) -> str:
    """سببُ زوال العيب المسمّى في بند الإعادة بإصلاحٍ آخر، أو "" إن بقي.

    زال إن تقاعدت الدعوى المسمّاة (‏`retag` أو `curate reframe`…) أو لم تبقَ للقول دعوى حيّة (نشطةٌ أو
    مختلفٌ فيها). والسببُ من آخر سطر «تقاعد:» في تاريخ الدعوى المسمّاة. ⛔ ولا يُحكم بالزوال على غائب:
    قولٌ أو دعوى ليسا في المدوّنة يبقيان محجوزين."""
    q = ix.get(rec.get("qawl"), (None, {}))[1]
    k = ix.get(rec.get("claim"), (None, {}))[1]
    if q.get("entity") != "Qawl" or k.get("entity") != "Claim":
        return ""
    live = [c for c in q.get("claims", []) if ix.get(c, (None, {}))[1].get("status") in ("active", "disputed")]
    if k.get("status") == "retired":
        last = next((h.split("تقاعد:", 1)[1].strip() for h in reversed(k.get("history", []))
                     if "تقاعد:" in str(h)), "") or "بلا سببٍ مسجَّلٍ في تاريخها"
        return (f"{CURED}: الدعوى المسمّاة تقاعدت ({last})"
                + ("" if live else "؛ ولم تبقَ للقول دعوى حيّة"))
    return "" if live else f"{CURED}: لم تبقَ للقول دعوى حيّة"


def settle_plan(p: Paths, pack: str, files: dict, gone: set[str] = frozenset()) -> tuple[list[dict], list[str]]:
    """حسمُ القديم المُعاد: (الخطّة، المنتظَر).

    - ⭐ زال العيبُ بإصلاحٍ آخر (‏`_cured`: تقاعدت الدعوى المسمّاةُ بغير recast، أو لم تبقَ للقول دعوى حيّة)
      ⇐ يُحسم **بسطر سجلٍّ وحده** (‏`cured`)، بلا مسٍّ للمدوّنة ولا وسم؛ ويسبق ما بعده ولو كُتب له بديلٌ
      ينتظر (فذاك قولٌ R0 يُحكَّم لذاته، وإن توقّف فيه أسقطه `finalize` كسائر المولود).
    - بديلٌ واحدٌ على الأقلّ قُبل (رتبةٌ فوق R0 ودعوى نشطة) وحُسم الباقي ⇐ تُقاعَد دعوى القديم المسمّاةُ
      «أُعيدت صياغته: <المقبول>» (ويخرج القولُ إن لم تبقَ له دعوى، أو تُحسب رتبتُه من الباقي).
    - رُدّت البدائلُ كلُّها أو أُسقطت (‏`gone`) ⇐ ثبت خطأ القديم ولا بديل: يُسقط بسبب المسح **ويُوسَم**
      مسألتُه `unformulated:` إن خرج — فلا يُشحن ما ثبت خطؤه ولا يُوهم الاتفاق (INV-12).
    - بديلٌ ما زال مختلفاً فيه ⇐ ينتظر، والقديمُ باقٍ برتبته والحزمةُ محجوزة (‏`held`)."""
    ix = _index(files)
    pending, _ = _requeue_log(p)
    open_ = {r["qawl"]: r for r in held(pack, p)}
    plan, waiting = [], []
    for old, rec in sorted(open_.items()):
        why = _cured(ix, rec)
        if why:
            plan.append({"old": old, "claim": rec["claim"], "requeue": rec, "settle": True, "cured": True,
                         "drop": False, "accepted": [], "new": [], "rows": [], "items": [],
                         "file": ix[old][0], "why": why, "by": "recast-finalize"})
    cured = {x["old"] for x in plan}
    for old, line in sorted(pending.items()):
        if old not in open_ or old not in ix or old in cured:
            continue
        acc, wait = [], False
        for n in line["new"]:
            q = ix.get(n, (None, {}))[1]
            sts = [ix.get(c, (None, {}))[1].get("status") for c in q.get("claims", [])]
            if n in gone or not sts or all(x == "retired" for x in sts):
                continue
            if "disputed" in sts or q.get("trust", "R0") == "R0":
                wait = True
            else:
                acc.append(n)
        if wait:
            waiting.append(old)
            continue
        rec = open_[old]
        plan.append({"old": old, "claim": line.get("claim") or rec["claim"], "requeue": rec, "settle": True,
                     "drop": not acc, "accepted": acc, "new": [], "rows": [], "items": [], "file": ix[old][0],
                     "why": "" if acc else f"ردّ الحكّامُ بدائلَه كلَّها ({'، '.join(line['new'])})",
                     "by": "recast-finalize"})
    return plan, waiting


def _would_unlink(files: dict[Path, list[dict]], plan: list[dict]) -> list[dict]:
    """للتجربة: ما يفكّه `_write` من ربط الشروح لو طُبّقت الخطّة — على نسخةٍ من الصفوف، بلا كتابة."""
    import copy
    files = copy.deepcopy(files)
    ix = _index(files)
    gone = {c for x in plan if not x.get("cured") for c in _targets(x, ix[x["old"]][1])
            if ix.get(c, (None, {}))[1].get("status") != "retired"}
    return _unlink_explain(files, gone)


def _short(s: str, n: int = 220) -> str:
    return s if len(s) <= n else s[:n] + "…"


def finalize(pack: str, p: Paths | None = None, dry_run: bool = False, stamp: str | None = None) -> dict:
    """حارسُ الحلقة: قولٌ وُلد من إعادة صياغةٍ أو ترميز (‏`born`) ثم توقّف فيه الحكّام **يُسقط نهائياً بوسم
    مسألته**، فلا يُعاد صياغتُه أبداً ولا يبقى R0 يحجب التدقيق. ثم **يُحسم القديمُ المُعاد** (‏`settle_plan`):
    بزوال عيبه بإصلاحٍ آخر (سطرُ سجلٍّ وحده)، أو بحسب تحكيم بدائله. حتميٌّ بلا جواب كاتب، وتكرارُه بلا
    أثر. يُشغَّل بعد كلّ ورقة تحكيم."""
    p = p or Paths()
    stamp = stamp or time.strftime("%Y-%m-%d")
    files = _pack_rows(p, pack)
    ix = _index(files)
    todo = eligible(p, pack, files)
    kids = born(p, files)
    reframed = {k[1]["subject_ref"] for k in ix.values() if k[1].get("entity") == "Claim" and _reframe_born(k[1])}
    plan = [{"old": q, "drop": True, "rows": [], "new": [], "items": [], "file": ix[q][0], "final": True,
             "by": "recast-finalize",
             **({"why": FINAL_WHY_REFRAME, "mark": REFRAME_MARK} if q in reframed else {"why": FINAL_WHY})}
            for q in sorted(set(todo) & kids)]
    stats = {"recast": [], "dropped": [x["old"] for x in plan], "skipped": [], "errors": [], "pending": [],
             "settled": [], "cured": [], "unlinked": [], "applied": False}
    unlinked = _would_unlink(files, plan) if dry_run else []
    if plan and not dry_run:
        unlinked += _write(p, pack, files, plan, stamp)
        stats["applied"] = True
        files = _pack_rows(p, pack)
    settle, waiting = settle_plan(p, pack, files, gone=set() if stats["applied"] else set(stats["dropped"]))
    cured = [x for x in settle if x.get("cured")]
    settle = [x for x in settle if not x.get("cured")]
    stats["settled"] = [(x["old"], x["accepted"]) for x in settle]
    stats["cured"] = [(x["old"], x["why"]) for x in cured]
    stats["pending"] = waiting
    if dry_run:
        unlinked += _would_unlink(files, settle)

    def say() -> str:
        un = sorted({f"{u['masala']}:{u['field']}" for u in unlinked})
        return (f"إسقاطٌ نهائيّ: {len(plan)}" + "".join(f"\n  {x['old']}" for x in plan)
                + f"\nحسمُ المُعاد بتحكيم بديله: {len(settle)} · ينتظر تحكيمَ بديله {len(waiting)}"
                + "".join(f"\n  {x['old']} ⇐ " + ("، ".join(x["accepted"]) if x["accepted"]
                                                   else f"أُسقط ويُوسَم {UNFORMULATED}{x['old']} إن خرج") for x in settle)
                + f"\nحسمُ المُعاد بزوال العيب (سطرُ سجلٍّ وحده، بلا مسٍّ للمدوّنة): {len(cured)}"
                + "".join(f"\n  {x['old']} ⇐ {_short(x['why'])}" for x in cured)
                + f"\nفكُّ ربط شرحٍ يُسند إلى دعوى تقاعدت: {len(un)}" + "".join(f"\n  {u}" for u in un))
    if dry_run:
        stats["unlinked"] = sorted({f"{u['masala']}:{u['field']}" for u in unlinked})
        print(f"✓ (تجربة) {say()}")
        return stats
    if cured:
        _log(p, pack, cured, stamp)       # ⛔ لا `_write`: لا مسَّ للمدوّنة ولا للطابور ولا للقفل
        stats["applied"] = True
    if settle:
        unlinked += _write(p, pack, files, settle, stamp)
        stats["applied"] = True
    stats["unlinked"] = sorted({f"{u['masala']}:{u['field']}" for u in unlinked})
    print(f"✓ ({'تمّ' if stats['applied'] else 'لا جديد'}) {say()}")
    return stats


def unlink_stale(pack: str, p: Paths | None = None, dry_run: bool = False, stamp: str | None = None) -> list[dict]:
    """إصلاحُ ما فات قبل `_unlink_explain`: كلُّ شرحٍ مربوطٍ في الحزمة تُسند جملُه إلى دعوى **متقاعدة** يُفكّ
    ربطُه (المفتاحان عن المسألة، والنصُّ باقٍ تاريخاً، والسببُ في `qa/explain_log.jsonl`).
    ⛔ لا يمسّ غيرَ مفاتيح الشرح في صفوف المسائل: لا دعوى ولا طابور ولا قفل. ويُفحص قبل الكتابة وبعدها،
    فإن ظهر خطأٌ جديد رُدّت الملفّات. وتكرارُه بلا أثر."""
    p = p or Paths()
    stamp = stamp or time.strftime("%Y-%m-%d")
    files = _pack_rows(p, pack)
    snap = {f: f.read_text(encoding="utf-8") for f in files}
    gone = {r["id"] for rows in files.values() for r in rows
            if r.get("entity") == "Claim" and r.get("status") == "retired"}
    unlinked = _unlink_explain(files, gone)
    say = "".join(f"\n  {u['masala']}: {u['field']} = {u['key']} ⇐ يُسند إلى {'، '.join(u['claims'])}"
                  for u in unlinked)
    if dry_run or not unlinked:
        print(f"✓ ({'تجربة' if dry_run else 'لا جديد'}) فكُّ ربط شرحٍ يُسند إلى دعوى متقاعدة: {len(unlinked)}{say}")
        return unlinked
    before = set(_guard_errors(p, with_lock=True))
    changed = [f for f in files if _dump(files[f]) != snap[f]]
    for f in changed:
        f.write_text(_dump(files[f]), encoding="utf-8")
    fresh = [e for e in _guard_errors(p, with_lock=True) if e not in before]
    if fresh:
        for f in changed:
            f.write_text(snap[f], encoding="utf-8")
        raise SystemExit("✗ ظهر في المدوّنة خطأٌ جديد فرُدّت الملفّات:\n  " + "\n  ".join(fresh[:10]))
    _explain_log(p, unlinked, stamp, "شرحٌ يُسند إلى دعوى تقاعدت — بُني على حقائقَ سقطت، ويبقى نصُّه تاريخاً",
                 "recast-unlink-explain")
    print(f"✓ فُكّ ربطُ {len(unlinked)} شرحاً يُسند إلى دعوى متقاعدة{say}")
    return unlinked


def _say(s: dict) -> str:
    lines = [f"أُعيدت صياغةُ {len(s['recast'])} · أُسقط {len(s['dropped'])} · طُبّق من قبل {len(s['skipped'])}"
             f" · بلا جواب {len(s['pending'])}"]
    lines += [f"  {old} ⇐ {'، '.join(new)}" for old, new in s["recast"]]
    lines += [f"  {old} ⇐ أُسقط، وتُوسَم مسألتُه {UNFORMULATED}{old}" for old in s["dropped"]]
    lines += [f"  أُضيف إلى {m}: {'، '.join(new)} (R0 إلى الطابور)" for m, new in s.get("added", [])]
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("export", "ingest", "finalize", "requeue", "unlink-explain"):
        print(__doc__)
        return 2
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    # مواضعُ بديلة (نسخةٌ مؤقّتة للتجربة): الطابور وسجلُّ الإعادة وسجلُّ recast وسجلُّ الشروح
    p = Paths(**{k.replace("-", "_"): Path(opts[f"--{k}"]) for k in ("queue", "requeue", "log", "explain-log")
                 if f"--{k}" in opts})
    if argv[0] == "requeue":
        if "--from" not in opts:
            print("✗ requeue يحتاج --from FILE [--tier 1,3] [--decision D-128]")
            return 2
        s = requeue(argv[1], Path(opts["--from"]), [t.strip() for t in opts.get("--tier", "1").split(",") if t.strip()],
                    p, dry_run="--dry-run" in argv, decision=opts.get("--decision", "D-128"))
        return 1 if s["errors"] else 0
    if argv[0] == "export":
        if "--out" not in opts:
            print("✗ export يحتاج --out DIR")
            return 2
        export(argv[1], Path(opts["--out"]), p)
        return 0
    if argv[0] == "finalize":
        finalize(argv[1], p, dry_run="--dry-run" in argv)
        return 0
    if argv[0] == "unlink-explain":
        unlink_stale(argv[1], p, dry_run="--dry-run" in argv)
        return 0
    if "--dir" not in opts:
        print("✗ ingest يحتاج --dir DIR")
        return 2
    if "--proposal-model" in argv and ("--proposal-model" not in opts
                                       or opts["--proposal-model"].startswith("--")):
        print("✗ --proposal-model يحتاج هويةَ الكاتب")
        return 2
    try:
        s = ingest(argv[1], Path(opts["--dir"]), p, dry_run="--dry-run" in argv,
                   proposal_model=opts.get("--proposal-model", WRITER))
    except ValueError as e:
        print(f"✗ {e}")
        return 2
    if s["applied"]:
        print("  ثم: python -m fiqhlab_factory.adjudicate export", argv[1], "--out <DIR> --key <KEY خارجه>")
    return 1 if s["errors"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
