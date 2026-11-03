"""تحكيمٌ آليٌّ في الدعاوى المختلف عليها — **بنموذجٍ ثالث يرى ما لم يرَه المدقّق** (D-048).

**لماذا:** طابورُ «النموذج الثاني لم يوافق» صار مئاتِ بنود، وحسمُها بيد إنسانٍ واحد مدّةٌ طويلة.
وقد فوّض المالكُ الحسمَ (2026-09-20). فالسؤال: بأيّ حقٍّ يُحسم؟

**الجواب الذي بُني عليه هذا الملفّ:** الدعوى في هذا المشروع تصير `active` أصلاً حين **يتّفق
نموذجان من عائلتين** (المستخرِج والمدقّق). فحين يختلفان، فصلُ **ثالثٍ مستقلّ** ليس تخفيضاً لعتبة
ولا انتحالاً لشهادة إنسان: هو **الآليّةُ نفسها** التي تُنتج R1 في المسار العاديّ. وINV-02 يمنع أن
يكون الذكاء الاصطناعي **مصدرَ** الحقيقة — والمقتطفُ هنا محفوظٌ حرفياً من المخزن (INV-01) ولم
يُمسّ؛ الذي يُحكم فيه **دلالةُ المقتطف على النسبة** وحدها.

**وزيادةٌ في الإنصاف:** المدقّقُ الثاني حكم على المقتطف **معزولاً**، وكثيرٌ من اعتراضاته سببُه
انقطاعُ السياق. فالحَكَمُ هنا يرى: المقتطفَ، و**نصَّ صفحته كاملاً**، و**نصَّ اعتراض المدقّق** —
ثم يحكم بواحدٍ من ثلاثة: يوافق المستخرِج، أو يوافق المعترض، أو **يتوقّف**.

⛔ **والمتوقَّفُ فيه يبقى للإنسان**: لا يُقبل ولا يُرفض. ولا يُكتب في التاريخ «مراجعة بشرية»
ولا في المدقّقين `human:` — بل `arbiter:<النموذج>` و«تحكيمٌ آليّ»، فمن قرأ السجلّ عرف من حكم.

تشغيل: python -m fiqhlab_factory.adjudicate <pack> [--limit N] [--dry-run] [--deadline ثوانٍ]
   أو بورقةٍ عمياء (D-111): adjudicate export <pack> --out DIR --key KEY [--batch N] [--seed S] [--min-forged N≥20] [--dry-run]
                        [--only QAWL,…] [--forged N]   # ورقةٌ صغيرةٌ لأقوالٍ مسمّاة بـN مزوّرةً (≥4)
                        ثم adjudicate ingest <pack> --dir DIR --key KEY [--dry-run]
   وإعادةُ تحكيمٍ مضبوطة (D-171): adjudicate rejudge <pack> --qawl QAWL --sheet DIR --key KEY --why "…" [--dry-run]
                        # قولٌ ردّته ورقةٌ بحَكَمٍ **واحدٍ أقلّيةٍ** بين ثلاثةٍ فأكثر ⇐ خَلَفٌ R0 بمعرّفٍ جديدٍ في طابور
                        # النزاع لورقةٍ عمياء جديدة؛ مرّةً واحدةً للقول، ولا يُمسّ الحكمُ القديم ولا دعواه
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from .arabic import normalize
from .claims import ROOT
from .extract import MADHHABS
from .llm import Client, EXTRACTOR, VERIFIER, Exhausted, model_family
from .review import DISPUTE, LOG, QUEUE, _rows, _with_table, reconcile_rows, write_reconciled
from .trust import load_store

# عائلةٌ ثالثة غير عائلتي المستخرِج (gemini) والمدقّق (gemma): الاستقلالُ شرطُ التحكيم.
# (D-108) **الأساسُ GitHub Models بـ`GITHUB_TOKEN` داخل شوط Actions** — بلا سرٍّ جديدٍ من المالك —
# من **ثلاث عائلاتٍ مختلفة** (gpt · mistral · llama) يدور التحكيمُ بينها فتتوزّع حصصُ الدقيقة.
# ثم مرشّحا Groq/Cloudflare **احتياطاً** لا يُسألان إلا إن ماتت الثلاثةُ في الشوط.
# ⛔ ولا تُعتمد الجودةُ إلا بعد معايرة العشرين (85٪) قبل لمس الطابور.
ARBITER = [
    "github:openai/gpt-4.1-mini",
    "github:mistral-ai/mistral-small-2503",
    "github:meta/Llama-4-Scout-17B-16E-Instruct",
]
ARBITER_FALLBACK = [
    "groq:openai/gpt-oss-120b",
    "cloudflare:@cf/openai/gpt-oss-120b",
]
# ⛔⛔ عائلةُ `claude` **للمدقّق البصريّ وحده** (D-108): لو حكم Claude ثم دقّق لشهد على نفسه.
RESERVED_FOR_AUDITOR = {"claude"}


def _arbiter_client() -> Client:
    """يرفض الحسم إن تسلّل نموذجٌ من عائلة المستخرج أو المدقّق — أو عائلةُ `claude` — إلى الحَكَم."""
    used = {model_family(m) for m in EXTRACTOR + VERIFIER} | RESERVED_FOR_AUDITOR
    bad = [m for m in ARBITER + ARBITER_FALLBACK if model_family(m) in used]
    if bad:
        raise RuntimeError("الحَكَم ليس من عائلة ثالثة مستقلة: " + "، ".join(bad))
    return Client(ARBITER, fallback=ARBITER_FALLBACK)

PROMPT = """أنت حَكَمٌ مستقلّ. اختلف نموذجان في دعوى نسبةٍ فقهية، وإليك ما يلزم للفصل.

الكتاب: «{title}»
سؤال المسألة: {question}
الدعوى: ينسب الكتاب إلى «{who}» أن الحكم: {hukm}
المقتطف المستشهَد به (محفوظٌ حرفياً من الكتاب): «{excerpt}»
اعتراض المدقّق الثاني: {objection}

وهذا **نصّ الصفحة كاملاً** ليظهر لك سياقُ المقتطف (المدقّق الثاني لم يره):
{context}

احكم بواحدٍ من ثلاثة في `verdict`:
- "accept": المقتطف بسياقه يدلّ على هذه النسبة وهذا الحكم دلالةً كافية.
- "reject": لا يدلّ عليها، أو ينسبها إلى غير هذا القائل، أو يخالف الحكم المذكور.
- "abstain": الأمرُ محتملٌ ولا يُقطع فيه — وهذا أفضلُ من ظنٍّ يُكتب حقيقةً.

⛔ لا تستعمل معرفتك بالفقه لتصحيح الكتاب أو تكميله: السؤال عن **دلالة هذا النصّ** لا عن صواب الحكم.
أعد JSON فقط: {{"verdict": "accept|reject|abstain", "why": "سبب قصير"}}"""


def _sources() -> dict[str, dict]:
    out = {}
    for ln in (ROOT / "claims" / "common" / "sources.jsonl").read_text(encoding="utf-8").splitlines():
        if ln.strip() and (s := json.loads(ln)).get("entity") == "Source":
            out[s["id"]] = s
    return out


def _claim_files(pack: str) -> list[Path]:
    return sorted((ROOT / "claims" / pack).glob("*.jsonl"))


def _load(pack: str) -> dict:
    """يُحمَّل مرّةً: الكيانات، والنصوص العربية، والدعاوى المختلف عليها، ونصُّ كلّ صفحة."""
    entities: dict[str, dict] = {}
    texts: dict[str, str] = {}
    disputed: dict[str, list[dict]] = {}
    for f in _claim_files(pack):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            e = json.loads(ln)
            if e.get("entity") == "Text" and e.get("lang") == "ar":
                texts[e["key"]] = e["body"]
            if eid := e.get("id"):
                entities[eid] = e
            if e.get("entity") == "Claim" and e.get("status") == "disputed":
                disputed.setdefault(e["subject_ref"], []).append(e)
    sources = _sources()
    pages: dict[str, dict[int, str]] = {}
    kitab_pages: dict[str, dict[tuple[str, int], str]] = {}
    for sid in sources:
        by_page: dict[int, list[str]] = {}
        by_kitab: dict[tuple[str, int], list[str]] = {}
        for seg in load_store(sid):
            # ⛔ «نصُّ الصفحة» نصُّ **المؤلف** وحدَه: صفحةُ المغني المطبوعة تحمل الشرحَ الكبير
            #    (‏`other_work`) وحواشيَ المحقّق، فكان الحَكَمُ يرى كلامَ غيره سياقاً لدعوى على المغني.
            if seg.get("origin", "author") != "author":
                continue
            by_page.setdefault(seg["page"], []).append(seg["text"])
            if seg.get("path"):
                by_kitab.setdefault((seg["path"][0], seg["page"]), []).append(seg["text"])
        if by_page:
            pages[sid] = {pg: "\n".join(v) for pg, v in by_page.items()}
            kitab_pages[sid] = {k: "\n".join(v) for k, v in by_kitab.items()}
    return {"entities": entities, "texts": texts, "disputed": disputed, "sources": sources, "pages": pages,
            "kitab_pages": kitab_pages}


def _view(ctxt: dict, qawl: dict, claim: dict) -> dict | None:
    """ما يُعرض من دعوى قولٍ: كتابُها وسؤالُها وقائلُها وحكمُها **وقيمةُ جوابها** ومقتطفُها وسياقُها — أو None.

    ⛔ **كلُّ مواضع الدعوى لا أوّلُها** (P-012 المرحلة 2): زوجُ الحدّ (‏`trust.pair_problem`) جملةٌ واحدةٌ شطرُها في
    آخر صفحةٍ وتمامُها في أوّل التالية — والقائلُ في الشطر الثاني («من فقهاء الأمصار مالك والشافعي»). فعرضُ الأوّل
    وحده يُريه الحَكَمَ جملةً بلا قائل فيردّها بحقّ، أو يُريه صفحةً لا يرى فيها القائلَ فيتوقّف.
    ⛔ والقيمةُ تُعرض لفظاً عربيّاً من نصّ قيمتها (INV-11): «ثابت» وحدها لسؤال «كيف يورث الجدّ؟» لا تقول شيئاً."""
    loci = [ctxt["entities"][li] for li in claim.get("locus_ids", []) if li in ctxt["entities"]]
    if not loci:
        return None
    pages, seen = [], set()
    for lo in loci:
        if (lo.get("source_id"), lo.get("page")) in seen:
            continue
        seen.add((lo.get("source_id"), lo.get("page")))
        # صفحةُ **كتاب الموضع** حين تُعرف (مجلّدُ «بداية المجتهد» يجمع الحجَّ والفرائضَ بأرقام صفحاتٍ واحدة)،
        # وإلا الصفحةُ كلُّها كما كانت
        text = ctxt.get("kitab_pages", {}).get(lo.get("source_id"), {}).get(((lo.get("path") or [""])[0], lo.get("page"))) \
            or ctxt["pages"].get(lo.get("source_id"), {}).get(lo.get("page"), "")
        if not text:
            return None   # بلا سياقٍ لا فضلَ للحَكَم على المدقّق، فلا يُحكم
        pages.append((lo.get("page"), text))
    context = pages[0][1] if len(pages) == 1 else "\n".join(f"— ص{pg} —\n{t}" for pg, t in pages)
    excerpt = loci[0].get("excerpt", "")
    for lo in loci[1:]:
        excerpt += f" ⟨ثم في أوّل ص{lo.get('page')}⟩ " + lo.get("excerpt", "")
    masala = ctxt["entities"].get(qawl.get("masala_id", "")) or {}
    ruling = qawl.get("ruling") or {}
    return {
        "qawl": qawl["id"],
        "title": ctxt["sources"].get(loci[0]["source_id"], {}).get("title", ""),
        "question": ctxt["texts"].get(masala.get("question_key", ""), ""),
        "who": qawl.get("holder") or qawl.get("madhhab", ""),
        "hukm": ruling.get("hukm", ""),
        "value": _value_text(ctxt, ruling.get("value")),
        "value_ref": ruling.get("value") if isinstance(ruling.get("value"), dict) else None,
        "excerpt": excerpt,
        "context": context[:9000 * len(pages)],
    }


def _value_text(ctxt: dict, value) -> str:
    """لفظُ قيمة الجواب العربيّ من نصّها (‏`<name_key>.value.<key>`)، أو "" بلا قيمة."""
    if not isinstance(value, dict):
        return ""
    var = ctxt["entities"].get(value.get("var", "")) or {}
    return ctxt["texts"].get(f"{var.get('name_key', '')}.value.{value.get('value')}", str(value.get("value")))


def _case(ctxt: dict, row: dict) -> dict | None:
    """ما يحتاجه الحَكَم لبندٍ واحد، أو None إن نقص شيءٌ منه (فلا يُحكم بلا بيّنة)."""
    qid = row.get("qawl", "")
    qawl = ctxt["entities"].get(qid)
    cl = ctxt["disputed"].get(qid)
    if not qawl or not cl:
        return None
    case = _view(ctxt, qawl, cl[0])
    if case is None:
        return None
    case["objection"] = (row.get("verifier") or {}).get("why") or "لم يُذكر سبب"
    return case


def _any_case(ctxt: dict, qid: str) -> dict | None:
    """حالةٌ للمعايرة من **أيّ قولٍ** له دعوى وموضعٌ ونصُّ صفحة — ولو لم يكن مختلَفاً فيه.

    ⛔⛔ **وهذا هو إصلاحُ الإصلاح:** جُعل تكميلُ عيّنة المعايرة من سائر الأقوال (D-075)، لكنّ
    `_case` **يشترط دعوى `disputed`** فيردّ `None` لكلّ قولٍ مضاف — فبقي القفلُ الدائمُ كما هو
    وظُنّ أنه رُفع، لأن الاختبارَ موّه `_case` فوافق. ⭐ **والدرس مكرَّرٌ بثمنٍ مكرَّر: اختبارٌ
    يُموّه الدالّةَ التي فيها العلّةُ يشهد لنفسه** — فيُختبر الآن ببانٍ حقيقيّ.
    """
    qawl = ctxt["entities"].get(qid)
    if not qawl:
        return None
    # أيُّ دعوى لهذا القول، لا المختلَفُ فيها وحدَها
    # والحيّةُ أوّلاً: قولٌ استُعيد من «الشرح الكبير» (D-148) دعواه الأولى متقاعدةٌ على موضعٍ نُسب إلى المغني خطأً
    claims = sorted((e for e in ctxt["entities"].values()
                     if e.get("subject_ref") == qid and e.get("locus_ids")),
                    key=lambda e: e.get("status") == "retired")
    if not claims:
        return None
    case = _view(ctxt, qawl, claims[0])
    if case is None:
        return None
    case["objection"] = "المقتطف لا يذكر هذا القائل"
    return case


FAKE_HOLDERS = ["الليث بن سعد", "الأوزاعي", "سفيان الثوري", "إسحاق بن راهويه", "ابن جرير الطبري"]


def calibrate(pack: str, n: int = 20, threshold: float = 0.85, ctxt: dict | None = None) -> float:
    """**المسطرة تُفتّش قبل المقيس:** حَكَمٌ يقبل كلّ شيء لا يحكم بل يُصدّق.

    تُعرض عليه دعاوى **مزوّرةٌ عمداً** (مقتطفٌ صحيحٌ من الكتاب، ونسبةٌ إلى قائلٍ ليس فيه،
    وحكمٌ مخالف)، فإن لم يرفض أكثرها فلا يُؤتمن على الطابور ويُوقَف الشوط.

    ⛔⛔ **والعيّنةُ كانت ثمانيةً فسقطت المعايرةُ وأوقفت شوطاً كاملاً** (2026-09-20): وثمانيةٌ
    **لا تفصل بين 85٪ و75٪ أصلاً** — فالخطأُ الواحد فيها يهبط بالنسبة إلى 87.5٪ والثاني إلى 75٪،
    فصار الحكمُ على الحَكَم رهنَ صدفةِ بندٍ واحد. فرُفعت إلى **عشرين**. ⛔ **والعتبةُ لم تُمسّ**
    وهي 85٪: القاعدةُ أنّ **الحدَّ الحدّيَّ يُحسم بتكبير العيّنة لا بتصغير العتبة** (ROADMAP M3)،
    وكلُّ تعديلٍ على حارسٍ يجب أن يجعله **أصعبَ خداعاً لا أضعف** — وعشرون أصعبُ من ثمانية.
    """
    import random

    # ⛔ `ctxt or _load(pack)` كان يعني أنّ **قاموساً فارغاً يُحمّل المدوّنةَ كلَّها** صامتاً
    #    (قاموسٌ فارغٌ قيمتُه كاذبة) — فيقيس الاختبارُ غيرَ ما ظنّ أنّه يقيس.
    ctxt = _load(pack) if ctxt is None else ctxt
    rows = [r for r in _rows(QUEUE) if r.get("why") == DISPUTE and r.get("qawl", "").startswith(f"qawl:{pack}.")]
    # ⛔⛔ **ولا تُعايَر على الطابور وحدَه.** كان يُعايَر ببنوده، فإذا لم يبقَ فيه إلا أقلُّ من
    # ثمانيةٍ سقطت المعايرةُ أبداً، فلا يُحكَّم فيها، فلا تنقص — **وبوّابةُ الشحن تُقفل قفلاً
    # دائماً** لأن التدقيق ينتظر خلوَّ الطابور (D-068). والتزويرُ لا يشترط أن يكون البندُ
    # مختلَفاً فيه أصلاً: أيُّ قولٍ له صفحةٌ ونصٌّ يصلح مسطرةً. فيُكمَّل النقصُ من سائر الأقوال.
    if len(rows) < n:
        seen = {r.get("qawl") for r in rows}
        extra = [{"qawl": q, "verifier": {}, "_any": True} for q in sorted(ctxt.get("entities", {}))
                 if q.startswith(f"qawl:{pack}.") and q not in seen]
        rows = rows + extra
    arb, rnd, rejected, asked = _arbiter_client(), random.Random(7), 0, 0
    for r in rows:
        if asked >= n:
            break
        # البندُ المضافُ للتكميل ليس مختلَفاً فيه، فيُبنى ببانٍ لا يشترط الخلاف
        case = _any_case(ctxt, r.get("qawl", "")) if r.get("_any") else _case(ctxt, r)
        if case is None:
            continue
        who = rnd.choice(FAKE_HOLDERS)
        hukm = rnd.choice([h for h in ("WAJIB", "HARAM", "BATIL", "LA_YAJUZ", "MUNTAFI") if h != case["hukm"]])
        try:
            got, _ = arb.ask(PROMPT.format(title=case["title"], question=case["question"], who=who, hukm=hukm,
                                           excerpt=case["excerpt"], objection="المقتطف لا يذكر هذا القائل",
                                           context=case["context"]), tag="arbiter-calibrate")
        except Exhausted as e:
            # ⛔⛔ **تمييزٌ لا يجوز إهمالُه:** «نفدت الحصّة أثناء المعايرة» شيء، و«الحَكَمُ لا
            # يميّز التزوير» شيءٌ آخر. وكانا يخرجان سواءً (خطوةٌ فاشلةٌ صامتة) فيوشك من يقرأ
            # أن يظنّ الحَكَمَ فاسداً **فيخفض العتبة**، وإنما العلّةُ حصّةٌ تتجدّد غداً.
            raise Exhausted(f"نفدت الحصة أثناء المعايرة بعد {asked} من {n} — "
                            "لا حكمَ على الحَكَم اليوم، ويُستأنف غداً بلا تغيير عتبة"
                            + (f" [{str(e).split(' — ', 1)[1]}]" if " — " in str(e) else "")) from None
        asked += 1
        if (got or {}).get("verdict") == "reject":
            rejected += 1
    if asked < min(n, 8):
        # عيّنةٌ ناقصةٌ لا يُحكم بها على الحَكَم — ولا تُتّخذ ذريعةً لتمريره أيضاً
        raise Exhausted(f"لم تكتمل المعايرة ({asked} من {n}) — الشوطُ يقف ولا يُحكَّم بغير معايرة")
    rate = rejected / asked if asked else 0.0
    print(f"✓ معايرة الحَكَم: رفض {rejected} من {asked} دعوى مزوّرة ({rate:.0%}) — العتبة {threshold:.0%}",
          flush=True)
    if asked and rate < threshold:
        raise SystemExit(f"✗ الحَكَم لا يميّز التزوير ({rate:.0%} < {threshold:.0%}) — لا يُحكَّم في الطابور")
    return rate


CHECKPOINT_EVERY = 5


def adjudicate(pack: str, limit: int = 0, dry_run: bool = False, skip_calibration: bool = False,
               deadline: float = 0) -> dict:
    """`deadline` (ثوانٍ، 0 = بلا حدّ): لا يُبدأ سؤالٌ بعد انقضائها — فشوطٌ ذو سقفٍ صلبٍ ينتهي
    بنقطة حفظٍ نظيفة بدل أن يُقطع في منتصف كتابة. والباقي يبقى في الطابور لشوطٍ قادم."""
    started = time.monotonic()
    rows = _rows(QUEUE)
    ctxt = _load(pack)
    # ⛔ الطابورُ يُصالَح مع الدعاوى قبل أيّ نداء (حتميّ بلا نموذج): قولٌ مختلفٌ فيه غائبٌ عن
    #    الطابور لا يُحكَّم أبداً فيحجز الحزمة، وبندٌ لا قولَ له يُتخطّى كلَّ شوطٍ فيحجز التدقيق.
    #    واليتيمُ يخرج إلى السجلّ بقيده قبل أن يُكتب الطابور (`write_reconciled`) — لا يُحذف بلا أثر.
    rows, fixed, stale = reconcile_rows(pack, ctxt.get("entities") or {}, ctxt.get("disputed") or {}, rows,
                                        _rows(LOG))
    if (fixed["added"] or fixed["stale"]) and not dry_run:
        write_reconciled(QUEUE, rows, stale, LOG)
        print(f"→ مصالحةُ الطابور: {fixed}", flush=True)
    targets = [r for r in rows if r.get("why") == DISPUTE and r.get("qawl", "").startswith(f"qawl:{pack}.")]
    if not targets:
        print("✓ لا بند مختلفاً عليه")
        return {}
    if not skip_calibration:
        try:
            calibrate(pack, ctxt=ctxt)
        except Exhausted as e:
            # الحصّةُ ليست حكماً على الحَكَم: يُقال السببُ صريحاً ويُستأنف غداً بلا تغيير عتبة
            print(f"✗ لا تحكيمَ اليوم: {e}", flush=True)
            return {}
    if limit:
        targets = targets[:limit]
    arb = _arbiter_client()
    stats = {"accept": 0, "reject": 0, "abstain": 0, "skipped": 0}
    decisions: list[tuple[str, str, str, str]] = []
    pending: list[tuple[str, str, str, str]] = []
    for r in targets:
        if deadline and time.monotonic() - started > deadline:
            print(f"⏱️ انقضت المهلة ({deadline:.0f}ث) بعد {len(decisions)} حكماً — الباقي لشوطٍ قادم", flush=True)
            break
        case = _case(ctxt, r)
        if case is None:
            stats["skipped"] += 1
            continue
        try:
            got, model = arb.ask(PROMPT.format(**{k: case[k] for k in
                                                  ("title", "question", "who", "excerpt", "objection", "context")},
                                               hukm=case["hukm"] + (f"، وجوابُه: {case['value']}" if case.get("value")
                                                                    else "")),
                                 tag=f"arbiter:{case['qawl']}")
        except Exhausted:
            # نفادُ الحصة ليس فشلاً: ما حُكم فيه يُكتب، والباقي يُستأنف غداً.
            # ولولا هذا لضاع شوطٌ كاملٌ لأن الكتابة في آخره.
            print(f"✗ نفدت الحصة بعد {len(decisions)} بنداً — يُكتب المحكوم فيه ويُستأنف", flush=True)
            break
        v = (got or {}).get("verdict")
        if v not in ("accept", "reject", "abstain"):
            v = "abstain"
        stats[v] += 1
        decision = (case["qawl"], v, (got or {}).get("why", ""), model)
        decisions.append(decision)
        pending.append(decision)
        # ⛔ الشوطُ المدفوع أو ذو الحصّة قد يُقطع بمهلته. إبقاءُ الأحكام في الذاكرة حتى النهاية
        # يضيّع كلّ ما دُفع له. نثبت دفعاتٍ صغيرة؛ والمتوقّف لا يخرج من الطابور أصلاً.
        if not dry_run and len(pending) >= CHECKPOINT_EVERY:
            _apply(pack, pending)
            pending.clear()
            print(f"  ↳ نقطةُ حفظ: {len(decisions)} حكماً", flush=True)
    if dry_run:
        print(f"✓ (تجربة) {stats}")
        return stats
    _apply(pack, pending)
    print(f"✓ التحكيم الآليّ: {stats}")
    return stats


def _apply(pack: str, decisions: list[tuple[str, str, str, str]]) -> None:
    """يكتب الأحكام في الدعاوى ويُخرج المحسوم من الطابور. والمتوقَّف فيه يبقى كما هو."""
    by_qawl = {q: (v, why, model) for q, v, why, model in decisions if v != "abstain"}
    if not by_qawl:
        return
    stamp = time.strftime("%Y-%m-%d")
    # ⛔ لا يُمسّ قولٌ إلا إن حُسمت له في هذا النداء دعوى `disputed` فعلاً: حكمٌ قديمٌ يُعاد
    #    تطبيقُه (أو بندٌ حسمه إنسانٌ بين `export` و`ingest`) كان يخفض R3 إلى R1، ويُحيي قولاً
    #    ردّه إنسانٌ فيكتب له صفّاً في جدول القرار (كشفته مراجعةُ 2026-09-29).
    hit: set[str] = set()
    for f in _claim_files(pack):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.strip() and (e := json.loads(ln)).get("entity") == "Claim" and e.get("status") == "disputed" \
                    and e.get("subject_ref") in by_qawl:
                hit.add(e["subject_ref"])
    by_qawl = {q: d for q, d in by_qawl.items() if q in hit}
    if not by_qawl:
        return
    for f in _claim_files(pack):
        out, changed = [], False
        for ln in f.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            e = json.loads(ln)
            d = by_qawl.get(e.get("subject_ref") or e.get("id") or "")
            if d and e.get("entity") == "Claim" and e.get("status") == "disputed":
                v, why, model = d
                e["history"] = e.get("history", []) + [f"{stamp} تحكيمٌ آليّ ({model}): {v} — {why}"]
                if v == "accept":
                    old = e.get("verifier") or {"models": []}
                    e["verifier"] = {"models": sorted(set(old.get("models", []) + [f"arbiter:{model}"])), "agree": True}
                    e["status"], e["trust"] = "active", "R1"
                else:
                    e["status"] = "retired"
                changed = True
            elif d and e.get("entity") == "Qawl" and d[0] == "accept":
                # لا تُخفض رتبةٌ أبداً: R1 حدٌّ أدنى لا قيمةٌ مفروضة
                e["trust"] = max(e.get("trust", "R0"), "R1")
                changed = True
            out.append(e)
        if changed:
            # ⛔ القولُ المقبولُ بالتحكيم يدخل جدولَ القرار كما يدخله المقبولُ في الاستخراج وفي
            #    المراجعة البشرية (‏`review._with_table`)؛ وكان يُرفع R1 بلا صفٍّ فيغيب عن المختبر.
            for q, (v, _, _) in by_qawl.items():
                if v == "accept":
                    out = _with_table(out, q)
            f.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in out), encoding="utf-8")

    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as fh:
        for q, (v, why, model) in by_qawl.items():
            fh.write(json.dumps({"date": stamp, "qawl": q, "verdict": v, "by": f"arbiter:{model}",
                                 "note": why, "why": DISPUTE, "machine": True}, ensure_ascii=False) + "\n")
    rows = _rows(QUEUE)
    kept = [r for r in rows if not (r.get("why") == DISPUTE and r.get("qawl") in by_qawl)]
    QUEUE.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), encoding="utf-8")


# ══ التحكيمُ بورقةٍ عمياء (D-111) ══════════════════════════════════════════════════════════
# حين لا يبلغ الحاويةَ مفتاحُ مزوّدٍ (O-12) يبقى في الجلسة نفسِها حَكَمٌ من عائلةٍ مستقلة:
# وكلاءُ الجلسة. فلا يُسألون بـ`Client` بل تُصدَّر لهم **ورقةٌ** تُخلط فيها بنودُ الطابور
# بمزوّراتٍ مدسوسةٍ لا يعرفون مواضعها، ويُحفظ مفتاحُها خارج ما يرونه. ثم `ingest` يصحّح
# المزوّراتِ **أوّلاً**: إن لم يُردَّ منها 85٪ لم يُطبَّق حكمٌ واحد — المعايرةُ نفسها لكنها
# أشدّ، لأنها عمياءُ ومخلوطةٌ بالعمل الحقيقيّ لا شوطٌ منفصلٌ يُعرف أنه امتحان.
SHEET_ARBITER = "anthropic:claude-agent"
# ⛔ بصمةُ الورقة (درسُ D-067): v1 عرضت رمزَ الحكم بلا قيوده، فكان «منتفٍ» جواباً لسؤال «هل يحجب…
#    أم يرثون؟» لا يُعرف أيَّ الشقّين نفى — فتوقّف الحَكَمُ فيه بحقّ وحُسب عليه. v2 تعرض القيود
#    بالعربية، ولا تقلب إلا حكماً معناه لا يتبع صيغةَ السؤال.
# v5 (دمجُ فرعين رفع كلٌّ منهما v3 ⇐ v4 لمعنًى غير معنى الآخر، فرُفعت النسخةُ مرّةً واحدةً فوقهما):
#  · P-012 المرحلة 2: كلُّ بندٍ يحمل `value` — قيمةُ الجواب لفظاً، أو «لا قيمة» — ومزوّرةُ «قيمةٍ مبدَّلة»؛
#    وزوجُ الحدّ يُعرض بمقتطفيه وصفحتيه، لا بأوّلهما وحده.
#  · مسطرةُ D-134 في هذه الورقة أيضاً: مزوّرةُ الحكم على سؤالٍ ثنائيٍّ وحده، ولا يطابق حكمُها المزوَّر حكمَ قولٍ حيٍّ
#    آخر في مسألتها (بالرمز أو بالجواب نعم/لا)، ولا تُزوَّر دعوى قائلٍ له روايتان/وجهان/قولان. v3 كانت تقلب «لا يجوز»
#    في سؤال «ماذا تأخذ…؟» فلا يناقض شيئاً في الصفحة — مسطرةٌ تظلم الحَكَم.
# v6: حصصٌ إلزامية مشتركة لعنوان المصدر وشكل القيمة؛ النقص يوقف التصدير ولا يُستكمل من طبقة أخرى.
# v7: تزويرُ القيمة معطّل بلا عقد تنافٍ موثّق؛ الأوراق القديمة لا يعاد تفسيرها.
# v8: الاسمُ الكامل وعلامتُه الحالية يمنعان تزوير القائل إذا ورد أحدهما في المعروض.
SHEET_TOOL = "v8"
FORGERY_KINDS = ("holder", "hukm", "excerpt")
VALUE_FORGERY_DISABLED_REASON = "لا عقدَ تنافٍ موثّق يثبت بطلان بديل قيمة الجواب"
NO_VALUE = "لا قيمةَ للجواب: الحكمُ وحدَه جوابُ السؤال"
NEUTRAL = "اختلف نموذجان في هذه الدعوى — تحقّق منها بنفسك في نصّ الصفحة"
DECISIVE = {"JAIZ", "LA_YAJUZ", "WAJIB", "HARAM", "SAHIH", "FASID", "BATIL", "MUBAH", "MANDUB", "MAKRUH"}
FORGE_HOLDERS = {"الليث بن سعد": "الليث", "الأوزاعي": "الاوزاعي", "سفيان الثوري": "الثوري",
                 "إسحاق بن راهويه": "اسحاق", "ابن جرير الطبري": "الطبري", "ابن أبي ليلى": "ليلى",
                 "الحسن البصري": "الحسن", "إبراهيم النخعي": "النخعي", "عطاء بن أبي رباح": "عطاء",
                 "ربيعة الرأي": "ربيعة", "سعيد بن المسيب": "المسيب", "طاووس": "طاوس"}
OPPOSITE = {"THABIT": "MUNTAFI", "MUNTAFI": "THABIT", "JAIZ": "LA_YAJUZ", "LA_YAJUZ": "JAIZ",
            "WAJIB": "LA_YAJUZ", "HARAM": "JAIZ", "SAHIH": "FASID", "FASID": "SAHIH", "BATIL": "SAHIH",
            "MANI": "MUNTAFI", "SABAB": "MUNTAFI", "MUBAH": "HARAM", "MANDUB": "HARAM", "MAKRUH": "WAJIB"}


def _say(code: str, words: dict[str, str]) -> str:
    """رمزُ الحكم ومعه لفظُه العربيّ (INV-11): الحَكَمُ يقرأ عربيةً لا رموزاً."""
    return f"{words.get(code, code)} ({code})" if code else "غير مذكور"


def _holder_probe_text(text: str) -> str | None:
    """مقارنةٌ تحفظية للقائل وحده: أحرف التنسيق غير المرئية ليست اختلاف اسم.

    NFKC توافقُ Unicode، وCf/Mn تنسيقٌ وعلامات غير متباعدة: للمنع فقط لا لتغيير الخام
    أو المطبّع العام. محارفُ التحكم غير الفراغ المعتاد تعني الامتناع لا تفسير النص.
    """
    import unicodedata
    if any(unicodedata.category(c) == "Cc" and c not in "\t\n\r" for c in text):
        return None
    text = unicodedata.normalize("NFKC", text)
    return normalize("".join(c for c in text if unicodedata.category(c) not in {"Cf", "Mn"}))


def _forge(case: dict, kind: str, rnd, pool: list[dict], values: dict | None = None) -> dict | None:
    """مزوّرةٌ من أصلٍ موثوق بأحد الأنواع المفعّلة، أو None إن تعذّر.

    ⛔ `value` معطّل كليًا في هذا المولّد: اختلاف المفتاح أو اللفظ أو غياب البديل عن
    المدوّنة لا يثبت بطلانه، ولا عقدَ تنافٍ موثّق في المخطط الحالي. المنع يسبق قراءة
    الصف والتطبيع والعشوائية؛ فلا تعديل للمدخلات حتى عند الاستدعاء المباشر.
    """
    if kind == "value":
        return None
    if kind == "holder":
        # الاسمُ المعروض والعلامةُ المسجلة كلاهما مانع: «طاووس» لا يحتوي «طاوس».
        # هذا منعٌ تحفظي، لا معجمُ هوية ولا برهانُ غيابٍ بكل الألقاب والإحالات.
        # تبقى المطابقةُ الجزئية: ورودُ «الحسن» وصفًا مثلاً يكفي للامتناع لا لإثبات النسبة.
        visible = [_holder_probe_text(case.get(k) or "") for k in ("who", "context", "excerpt")]
        if any(text is None for text in visible) or not visible[0] or not visible[1]:
            return None   # فراغُ القائل/السياق أو تحكمٌ غير مفسّر ليس شاهدًا صالحًا على غياب اسم
        names = [h for h, mark in FORGE_HOLDERS.items()
                 if all(form and form not in text
                        for form in {_holder_probe_text(h), _holder_probe_text(mark)} for text in visible)]
        if not names:
            return None
        f = dict(case)
        f["who"] = rnd.choice(names)
        # حاجزٌ أخير فوق التصفية السابقة للسحب: لا تزويرَ إذا بقي القائل مطابقًا.
        holder = _holder_probe_text(f["who"])
        return f if holder and holder != visible[0] else None
    ctx = normalize(case["context"])
    f = dict(case)
    if kind == "hukm":
        # «ثابت/منتفٍ» معناهما تبعٌ لصيغة السؤال، فقلبُهما مسطرةٌ ملتبسة لا تقيس الحَكَم
        if case["hukm"] not in OPPOSITE or case["hukm"] not in DECISIVE:
            return None
        if case.get("value_ref"):
            return None   # رمزٌ سالبٌ مع قيمة لا يُكتب أصلاً (‏`claims.VALUE_HUKMS`): مزوّرةٌ تفضح نفسَها بلا قراءة
        f["hukm"] = OPPOSITE[case["hukm"]]
    elif kind == "excerpt":
        others = [c for c in pool if c["context"] != case["context"] and normalize(c["excerpt"]) not in ctx]
        if not others:
            return None
        f["excerpt"] = rnd.choice(others)["excerpt"]
    return f


def _fair_hukm_probe(ctxt: dict, case: dict) -> bool:
    """أيصلح قلبُ حكم هذا القول مسطرةً؟ (D-134) سؤالٌ ثنائيّ، وقائلٌ ليس له في الصفحة قولٌ آخر يوافق المقلوب."""
    from .audit_visual import _HOLDER_VIEW, _MULTI_VIEW, binary_question
    return (binary_question(case.get("question", "")) and not _HOLDER_VIEW.search(normalize(case.get("who", "")))
            and not _MULTI_VIEW.search(normalize(case.get("excerpt", ""))))


def _hukm_taken(ctxt: dict, qid: str, forged: str) -> bool:
    """أيطابق الحكمُ المزوَّر (رمزاً أو جواباً نعم/لا) حكمَ قولٍ حيٍّ آخر في المسألة؟ فيصدق على الصفحة ولا يُردّ."""
    from .audit_visual import ANSWER
    ents = ctxt["entities"]
    code = forged.rsplit("(", 1)[-1].rstrip(")") if "(" in forged else forged
    base = ents.get(qid) or {}
    mid = base.get("masala_id")
    side = lambda h: ANSWER.get(h, h)   # noqa: E731 — جهةُ الجواب: نعم/لا، أو الرمزُ نفسُه إن لم يكن ثنائيّاً
    for q in ents.values():
        if q.get("entity") != "Qawl" or q.get("masala_id") != mid or q.get("id") == qid:
            continue
        if not any((ents.get(k) or {}).get("status") in ("active", "disputed") for k in q.get("claims", [])):
            continue
        h = (q.get("ruling") or {}).get("hukm")
        if h == code or (h in ANSWER and code in ANSWER and ANSWER[h] == ANSWER[code]):
            return True
        # (2026-10-28، ورقة الزكاة 28ب): القائلُ نفسُه بالقيد نفسه في الجهتين («بعض أصحاب مالك» يوجبون الزكاة في
        #   التين و«بعضُهم» ينفونها) ⇐ قلبُ أحدهما يصدق بالآخر فيقبله الحَكَمُ بحقّ — وكان `WAJIB` خارج جدول
        #   نعم/لا فلم يُرَ مطابقاً لـ`JAIZ` المقلوب
        if (q.get("holder") == base.get("holder") and (q.get("ruling") or {}).get("conditions")
                == (base.get("ruling") or {}).get("conditions")
                and side(h) != side((base.get("ruling") or {}).get("hukm"))):
            return True
    return False


def _calibration_stratum(case: dict) -> tuple[str, bool]:
    """طبقةُ ما يراه الحَكَم: عنوانُ المصدر ووجودُ قيمةٍ معروضة، لا المعرّفاتُ الداخلية."""
    return case["title"], bool(case.get("value")) and case["value"] != NO_VALUE


def _calibration_quotas(real: list[dict], need: int) -> dict[tuple[str, bool], int]:
    """حصصٌ بنسبة الحقيقي، بأكبر البواقي ومجموعٍ يساوي المطلوب؛ لا طبقةَ حقيقية بلا مسطرة.

    كسرُ التعادل بترتيب الطبقة، لا بالبذرة ولا بسعة المجمع. إن اختفت طبقةٌ نادرة بالتقريب
    تُرفض الورقة بدلاً من تحريف نسبتها أو السماح لسمتها بأن تدلّ حتماً على الحقيقي.
    """
    from collections import Counter

    if not real or need < 1:
        raise SystemExit("✗ لا معايرةَ طبقية بلا بنودٍ حقيقية وعددٍ موجب من المزوّرات")
    share = Counter(_calibration_stratum(c) for c in real)
    quota = {s: need * n // len(real) for s, n in sorted(share.items())}
    remainder = sorted(share, key=lambda s: (-(need * share[s] % len(real)), s))
    for s in remainder[:need - sum(quota.values())]:
        quota[s] += 1
    if any(n == 0 for n in quota.values()):
        raise SystemExit("✗ التقريبُ يترك طبقةَ مصدر/قيمة حقيقية بلا معايرة — يلزم حجمٌ أكبر لا إسقاطُ الطبقة")
    return quota


def _forgeries(real: list[dict], pool: list[dict], need: int, rnd,
               values: dict | None = None, ctxt: dict | None = None) -> list[tuple[str, dict]]:
    """المزوّراتُ بأنواعها الممكنة دوراً، بحصصٍ إلزامية مشتركة للمصدر ووجود قيمة الجواب.

    ⛔ موازنة المصدر وحده تركت الحقيقي ذا قيمة والمزوّر كله بلا قيمة. لذلك لا استكمال
    من طبقة أخرى عند النقص، ولو حفظت المصدر أو الشكل وحده. يلزم أصلٌ مختلف لكل مزوّرة.
    هذا يمنع التسرب الحتمي بهاتين السمتين، ولا يثبت عمى السؤال أو المضمون أو غيرهما.

    مسطرةُ D-134 باقية: لا قلبَ لحكم سؤالٍ غير ثنائي أو حكمٍ يطابق قولاً حياً آخر.
    """
    from collections import Counter

    def make(c: dict, k: str) -> dict | None:
        if k == "hukm" and not _fair_hukm_probe(ctxt, c):
            return None
        f = _forge(c, k, rnd, pool, values)
        if f and k == "hukm" and ctxt is not None and _hukm_taken(ctxt, c["qawl"], f["hukm"]):
            return None
        # يُفحص الناتج أيضاً: قيمةٌ بديلة فارغة مثلاً لا تُحوّل طبقةً إلى أخرى.
        return f if f and _calibration_stratum(f) == _calibration_stratum(c) else None

    quota = _calibration_quotas(real, need)
    forbidden = {c["qawl"] for c in real}
    if ctxt is not None:
        forbidden |= _locus_twins(ctxt, real)
    # النوع المحجوب لا يدخل دورة السحب الجديدة؛ الأنواع الأخرى تبقى بموانعها ولا تُرخى حصصها.
    kinds, forged, used = FORGERY_KINDS, [], set()
    built = Counter()
    for c in pool:
        stratum = _calibration_stratum(c)
        if c["qawl"] in used | forbidden or built[stratum] >= quota.get(stratum, 0):
            continue
        turn = len(forged) % len(kinds)
        hit = next(((k, f) for k in kinds[turn:] + kinds[:turn] if (f := make(c, k))), None)
        if hit:
            kind, f = hit
            f["objection"] = NEUTRAL
            forged.append((kind, f))
            used.add(c["qawl"])
            built[stratum] += 1
    missing = [(s, built[s], n) for s, n in quota.items() if built[s] < n]
    if missing:
        detail = "؛ ".join(f"{title} / {'بقيمة' if value else 'بلا قيمة'}: {got}/{want}"
                           for (title, value), got, want in missing)
        raise SystemExit(f"✗ معايرةُ المصدر/القيمة ناقصة ({detail}) — لا استكمالَ من طبقة أخرى ولا تكرارَ أصل؛ لم تُبنَ ورقة")
    return forged


def _locus_twins(ctxt: dict, real: list[dict]) -> set[str]:
    """الأقوالُ التي تشارك بنداً حقيقياً في الورقة موضعَه — وأوّلُها **سلفُه المتقاعد** الذي أُعيد ترميزُه منه
    (‏`curate reframe/revalue` وrecast ينسخون الموضعَ إلى القول الجديد). ⛔ مزوّرةٌ من هذا السلف تعرض المقتطفَ نفسَه
    بقائلٍ آخر أو بلا قيمةٍ بجوار أصله الحيّ في الورقة نفسها، فيعرفها الحَكَمُ بالمقارنة لا بالصفحة، ولا تقيسه
    المسطرة (كشفته ورقة D-151: مزوّرةٌ من `maliki.2` بجوار خَلَفه `maliki.3`). فلا تُؤخذ منها مزوّرة."""
    loci = {lid for c in real for k in ctxt["disputed"].get(c["qawl"], []) for lid in k.get("locus_ids", [])}
    return {e["subject_ref"] for e in ctxt["entities"].values()
            if e.get("entity") == "Claim" and e.get("subject_ref") and set(e.get("locus_ids") or []) & loci}


def export_sheet(pack: str, out: Path, key_path: Path, batch: int = 21, seed: int = 94,
                 forged_share: float = 0.2, exclude: set[str] | None = None, only: set[str] | None = None,
                 min_forged: int = 20, dry_run: bool = False) -> dict:
    """ورقةُ التحكيم: دفعاتٌ JSON بلا مفتاح تصحيح أو معرّف أصل، والمفتاحُ منفصل.
    `only`: ورقةٌ صغيرةٌ لأقوالٍ مسمّاةٍ من الطابور وحدها؛ و`min_forged` أدنى المزوّرات (لا أقلّ من 4: بعتبة 85٪
    لا تجتاز الورقةُ إلا بردّها كلّها)."""
    if min_forged < 4:
        raise SystemExit("✗ أقلُّ من 4 مزوّراتٍ ليس مسطرة")
    import math
    import random

    if key_path.resolve().is_relative_to(out.resolve()):
        raise SystemExit("✗ المفتاحُ داخل مجلّد الدفعات فيراه الحَكَم — ضعه خارجه")
    rnd = random.Random(seed)
    ctxt = _load(pack)
    from .audit_visual import _arabic, say_expr
    ar = _arabic()
    words = ar["hukm"]
    real = [c for r in _rows(QUEUE) if r.get("why") == DISPUTE and r.get("qawl", "").startswith(f"qawl:{pack}.")
            if (c := _case(ctxt, r))]
    # ما توقّف فيه حَكَمٌ سابقٌ يبقى كما قضى (D-048) — لا يُعاد عرضُه طلباً لحكمٍ آخر
    real = [c for c in real if c["qawl"] not in (exclude or set())]
    if only is not None:
        missing = sorted(only - {c["qawl"] for c in real})
        if missing:
            raise SystemExit(f"✗ ليس في طابور النزاع بحالةٍ تامّة: {missing}")
        real = [c for c in real if c["qawl"] in only]
    # المزوّراتُ من أقوالٍ **غير** مختلَفٍ فيها، كي لا يُرى أصلُها بجوارها في الورقة فيُستدلّ به
    disputed = {c["qawl"] for c in real} | _locus_twins(ctxt, real)
    pool = []
    for q in sorted(k for k in ctxt["entities"] if k.startswith(f"qawl:{pack}.") and k not in disputed):
        e = ctxt["entities"][q]
        # ⛔ أصلُ المزوّرة قولٌ **موثوق** حيّ (≥R1): قولٌ R0 قد يكون رمزُه خاطئاً أصلاً فيصير قلبُه صواباً
        # يقبله الحَكَمُ بحقّ — ورقة b26 (2026-10-22) سقطت عند الحكّام الثلاثة بمزوّرةٍ من b122.shafii R0
        # رمزُه JAIZ والصفحةُ تنفيه، فقُلب إلى LA_YAJUZ الصادق.
        if (e.get("entity") == "Qawl" and e.get("status", "active") == "active" and e.get("trust", "R1") != "R0"
                and (c := _any_case(ctxt, q))):
            pool.append(c)
    need = max(min_forged, math.ceil(forged_share / (1 - forged_share) * len(real)))
    rnd.shuffle(pool)
    # قيمُ كلّ متغيّر جوابٍ بألفاظها: منها تُختار القيمةُ المبدَّلة
    values: dict[str, list[tuple[str, str]]] = {}
    for e in ctxt["entities"].values():
        if e.get("entity") == "Variable" and e.get("role") == "jawab":
            values[e["id"]] = [(k, ctxt["texts"].get(f"{e['name_key']}.value.{k}", k)) for k in e.get("values", [])]
    forged = _forgeries(real, pool, need, rnd, values, ctxt)
    if len(forged) < need:
        raise SystemExit(f"✗ تعذّر بناءُ {need} مزوّرة (بُني {len(forged)}) — لا ورقةَ بلا مسطرة")
    items = [("real", c) for c in real] + forged
    rnd.shuffle(items)
    if dry_run:   # (2026-10-28) كان `--dry-run` يُتجاهل صامتاً فتُكتب الورقةُ والمفتاح — الأعدادُ وحدها بلا كتابة
        print(f"(تجربة) ورقةٌ عمياء: {len(real)} بنداً حقيقياً + {len(forged)} مزوّرة في "
              f"{math.ceil(len(items) / batch)} دفعة — لم يُكتب شيء")
        return {"real": len(real), "forged": len(forged), "batches": []}
    out.mkdir(parents=True, exist_ok=True)
    key, sheet = {}, []
    for i, (kind, c) in enumerate(items, 1):
        cid = f"c{i:03d}"
        key[cid] = {"qawl": c["qawl"], "kind": kind}
        conds = say_expr((ctxt["entities"].get(c["qawl"], {}).get("ruling") or {}).get("conditions"), ar)
        # ⛔ الاعتراضُ المستعار من بندٍ آخر قد لا يتّصل بموضوع المزوّرة فيدلّ عليها؛ فالورقةُ
        #    العمياء تعرض اعتراضاً واحداً محايداً في كلّ بنودها، والحقيقيُّ والمزوَّرُ فيه سواء.
        c = dict(c, objection=NEUTRAL)
        sheet.append({"id": cid, "title": c["title"], "question": c["question"], "who": c["who"],
                      "hukm": _say(c["hukm"], words), "value": c.get("value") or NO_VALUE,
                      "conditions": conds or "بلا قيد",
                      "excerpt": c["excerpt"],
                      "objection": c["objection"], "context": c["context"]})
    files = []
    for b in range(0, len(sheet), batch):
        f = out / f"batch_{b // batch + 1:02d}.json"
        f.write_text(json.dumps(sheet[b:b + batch], ensure_ascii=False, indent=1), encoding="utf-8")
        files.append(f.name)
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_text(json.dumps({"pack": pack, "seed": seed, "tool": SHEET_TOOL, "items": key}, ensure_ascii=False, indent=1),
                        encoding="utf-8")
    print(f"✓ ورقةٌ عمياء: {len(real)} بنداً حقيقياً + {len(forged)} مزوّرة في {len(files)} دفعة")
    return {"real": len(real), "forged": len(forged), "batches": files}


def score_sheet(key: dict, verdicts: dict[str, str], threshold: float = 0.85) -> dict:
    """يصحّح المزوّراتِ أوّلاً. مزوّرةٌ بلا حكمٍ لا تُعدّ مردودة (D-075: لم يُعرض ≠ مرّ ≠ رُدّ)."""
    forged = {cid: v for cid, v in key.items() if v["kind"] != "real"}
    missing = [cid for cid in key if cid not in verdicts]
    rejected = sum(1 for cid in forged if verdicts.get(cid) == "reject")
    accepted = [key[cid]["qawl"] + f" ({key[cid]['kind']})" for cid in forged if verdicts.get(cid) == "accept"]
    by_kind: dict[str, list[int]] = {}
    for cid, v in forged.items():
        by_kind.setdefault(v["kind"], [0, 0])
        by_kind[v["kind"]][1] += 1
        by_kind[v["kind"]][0] += verdicts.get(cid) == "reject"
    rate = rejected / len(forged) if forged else 0.0
    return {"forged": len(forged), "forged_rejected": rejected, "forged_accepted": accepted,
            "rate": round(rate, 4), "by_kind": by_kind, "missing": missing,
            "pass": bool(forged) and not missing and rate >= threshold}


PANEL = "ABC"


def claude_extracted(pack: str, base: Path | None = None) -> set[str]:
    """أقوالُ الحزمة التي في دعاواها `extractor_family` (D-266) — فارغةٌ لكلّ حزمةٍ استخرجها Gemini."""
    out: set[str] = set()
    d = (base or ROOT / "claims") / pack
    for f in sorted(d.glob("*.jsonl")) if d.exists() else []:
        for ln in f.read_text(encoding="utf-8").splitlines():
            if '"extractor_family"' not in ln:
                continue
            e = json.loads(ln)
            if e.get("entity") == "Claim" and e.get("extractor_family"):
                out.add(e.get("subject_ref", ""))
    return out


def _extractor_families(pack: str, qawls: set[str]) -> list[str]:
    """العائلاتُ المسجّلة على دعاوى أقوال الورقة نفسها؛ للإفصاح وحده، بلا تغيير بوّابة اللجنة."""
    return sorted({e["extractor_family"] for f in sorted((ROOT / "claims" / pack).glob("*.jsonl"))
                   for e in _rows(f) if e.get("entity") == "Claim" and e.get("subject_ref") in qawls
                   and e.get("extractor_family")})


def panel_verdicts(verdict_dir: Path, key: dict, threshold: float = 0.85) -> tuple[dict, dict, dict]:
    """أحكامُ اللجنة الثلاثيّة من ملفّات حكّامها: كلُّ حَكَمٍ يُعايَر بالمزوّرات وحده، ثم القبولُ بالإجماع والردُّ بالأغلبية.

    ⛔ حَكَمٌ غائبٌ أو ناقصٌ أو دون العتبة يُسقط اللجنة (`pass: False`)، فلا يُطبَّق شيء (D-266).
    """
    judges: dict[str, dict] = {}
    for x in PANEL:
        v: dict = {}
        for f in sorted(verdict_dir.glob(f"judge_{x}_*.json")):
            for d in json.loads(f.read_text(encoding="utf-8")):
                if isinstance(d, dict) and "id" in d:
                    v[d["id"]] = d
        judges[x] = v
    report: dict = {"judges": {}, "pass": True}
    for x, v in judges.items():
        s = score_sheet(key, {k: d.get("verdict") for k, d in v.items()}, threshold)
        report["judges"][x] = {"items": len(v), "forged_rejected": s["forged_rejected"], "forged": s["forged"],
                               "missing": len(s["missing"]), "pass": s["pass"]}
        report["pass"] &= bool(s["pass"])
    verdicts, why = {}, {}
    for cid in key:
        votes = [judges[x].get(cid, {}).get("verdict", "abstain") for x in PANEL]
        verdicts[cid] = ("accept" if all(z == "accept" for z in votes)
                         else "reject" if votes.count("reject") >= 2 else "abstain")
        why[cid] = " · ".join(f"{x}: {judges[x].get(cid, {}).get('verdict', '—')} — {judges[x].get(cid, {}).get('why', '')}"
                              for x in PANEL)[:300]
    return verdicts, why, report


def ingest_sheet(pack: str, verdict_dir: Path, key_path: Path, model: str = SHEET_ARBITER,
                 threshold: float = 0.85, dry_run: bool = False) -> dict:
    """يقرأ أحكامَ الوكلاء، ويحكم على الحَكَم بالمزوّرات، ثم — إن اجتاز وحدَه — يطبّق الباقي."""
    used = {model_family(m) for m in EXTRACTOR + VERIFIER}
    if model_family(model) in used:
        raise RuntimeError("الحَكَم ليس من عائلة ثالثة مستقلة: " + model)
    whole = json.loads(key_path.read_text(encoding="utf-8"))
    key = whole["items"]
    log = ROOT / "qa" / "adjudication_log.jsonl"
    sig = __import__("hashlib").sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()[:16]
    if log.exists() and any(json.loads(ln).get("key_sha") == sig and json.loads(ln).get("applied")
                            for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()):
        raise SystemExit("✗ هذه الورقةُ طُبّقت من قبل — لا يُعاد تطبيقُ حكمٍ قديم")
    real = {cid: v["qawl"] for cid, v in key.items() if v["kind"] == "real"}
    # ⛔ D-266: ورقةٌ فيها قولٌ استخرجته عائلةُ الجلسة لا يحكم فيها حَكَمٌ واحد: الأحكامُ تُجمع هنا من ملفّات الحكّام
    #    الثلاثة (`judge_{A,B,C}_*.json`) — كلٌّ يُعايَر بالمزوّرات وحده، والقبولُ بالإجماع والردُّ بالأغلبية — ولا يُقرأ
    #    `verdicts_*.json` (قد يكتبه حَكَمٌ واحد). وكلُّ ورقةٍ بلا هذا القول تُقرأ كما كانت حرفاً.
    family = claude_extracted(pack) & set(real.values())
    panel = None
    if family:
        verdicts, why, panel = panel_verdicts(verdict_dir, key, threshold)
    else:
        verdicts, why = {}, {}
        for f in sorted(verdict_dir.glob("verdicts_*.json")):
            for v in json.loads(f.read_text(encoding="utf-8")):
                got = v.get("verdict")
                verdicts[v["id"]] = got if got in ("accept", "reject", "abstain") else "abstain"
                why[v["id"]] = str(v.get("why", ""))[:300]
    score = score_sheet(key, verdicts, threshold)
    if panel is not None and not panel["pass"]:
        score = dict(score, **{"pass": False})   # حَكَمٌ سقط أو غاب يُسقط اللجنةَ كلَّها
    stats = {k: sum(1 for cid in real if verdicts.get(cid) == k) for k in ("accept", "reject", "abstain")}
    report = {"date": time.strftime("%Y-%m-%d"), "pack": pack, "arbiter": model, "blind": True,
              "tool": whole.get("tool", "v1"), "key_sha": sig,
              "calibration": score, "real": len(real), "stats": stats, "applied": False}
    if family:
        # الإفصاحُ من دعاوى الورقة، لا اسمٍ ثابت؛ وحالةُ العائلة الواحدة تبقي شكل التقرير القديم.
        families = _extractor_families(pack, family)
        report |= {**({"extractor_family": families[0]} if len(families) == 1 else {"extractor_families": families}),
                   "same_family_as_arbiter": model_family(model) in families,
                   "panel": panel, "family_items": len(family)}
        if panel["pass"]:
            print(f"✓ لجنةٌ ثلاثيّة (D-266): {panel['judges']}", flush=True)
        else:
            print(f"✗ اللجنةُ الثلاثيّة لم تكتمل أو سقط حَكَمٌ منها (D-266): {panel['judges']} — لا يُطبَّق حكمٌ واحد", flush=True)
    print(f"✓ معايرةٌ عمياء: رُدّت {score['forged_rejected']} من {score['forged']} مزوّرة "
          f"({score['rate']:.0%}) — العتبة {threshold:.0%}", flush=True)
    if score["missing"]:
        print(f"✗ {len(score['missing'])} بنداً بلا حكم — الورقةُ ناقصة فلا يُطبَّق شيء", flush=True)
    # ولا يُطبَّق إلا ما بقي في الطابور: ورقةٌ قديمةٌ لا تحسم ما حُسم بعدها
    open_q = {r.get("qawl") for r in _rows(QUEUE) if r.get("why") == DISPUTE}
    report["stale"] = sum(1 for q in real.values() if q not in open_q)
    if score["pass"] and not dry_run:
        _apply(pack, [(q, verdicts[cid], why.get(cid, ""), model) for cid, q in real.items()
                      if q in open_q and verdicts.get(cid) in ("accept", "reject", "abstain")])
        report["applied"] = True
    elif not score["pass"]:
        print("✗ الحَكَمُ لم يجتز المعايرة العمياء — لا يُطبَّق حكمٌ واحد", flush=True)
    if not dry_run:
        with log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(report, ensure_ascii=False) + "\n")
    print(f"✓ {stats} · طُبّق: {report['applied']}")
    return report


def backfill_tables(pack: str) -> int:
    """صفوفُ جدول القرار الناقصة لكلّ قولٍ ثابت (2026-09-29)."""
    added = 0
    for f in _claim_files(pack):
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        before = json.dumps(rows, ensure_ascii=False)
        # كلُّ قولٍ ثابتٍ (فوق R0) بلا صفٍّ في جدول القرار: المقبولُ بالتحكيم قبل إصلاح `_apply`،
        # والقولُ الثاني في المذهب نفسه (`.2`) الذي كان الاستخراجُ لا يكتب له جدولاً أصلاً
        have = {r.get("qawl_id") for e in rows if e.get("entity") == "DecisionTable" for r in e.get("rows", [])}
        accepted = {e["id"] for e in rows if e.get("entity") == "Qawl" and e.get("trust", "R1") != "R0"
                    and e["id"] not in have}
        for q in sorted(accepted):
            rows = _with_table(rows, q)
        if json.dumps(rows, ensure_ascii=False) != before:
            f.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in rows), encoding="utf-8")
            added += json.dumps(rows, ensure_ascii=False).count('"qawl_id"') - before.count('"qawl_id"')
    return added


# ---------------------------------------------------------------------------------------------
# إعادةُ تحكيمٍ مضبوطة (D-171)
# ---------------------------------------------------------------------------------------------
REJUDGE_LOG = ROOT / "qa" / "rejudge_log.jsonl"
REJUDGE_MARK = "خَلَفُ إعادةِ تحكيم"   # علامةُ المولود في `history` دعواه: بها يُعرف فلا يُعاد ثانيةً
REJUDGE_VERSION = "adjudicate.rejudge.v1"
REJUDGE_MIN_JUDGES = 3


def _sheet_votes(sheet: Path, cid: str) -> dict[str, str]:
    """أحكامُ حكّام الورقة (‏`judge_<حرف>.json`) على بندٍ واحد: حرفٌ ← حكم."""
    votes: dict[str, str] = {}
    for f in sorted(sheet.glob("judge_*.json")):
        tag = f.stem[len("judge_"):]
        for v in json.loads(f.read_text(encoding="utf-8")):
            if v.get("id") == cid:
                votes[tag] = v.get("verdict") if v.get("verdict") in ("accept", "reject", "abstain") else "abstain"
    return votes


def rejudge_eligibility(rows: list[dict], qid: str, key: dict, sheet: Path, log_rows: list[dict]) -> tuple[dict | None, list[str]]:
    """الشروطُ الحتميّةُ كلُّها، أو أسبابُ الردّ. يعيد (القول، الدعوى المتقاعدة، البند، الأصوات) عند الصلاحيّة.

    ⛔ ليس باباً لطلب حكمٍ آخر على ما حُسم (D-048/D-114): يُقبل فقط ما ردّته الورقةُ لأنّ **حَكَماً واحداً
    أقلّيةً** بين ثلاثةٍ فأكثر ردّه والباقون قبلوه (قاعدةُ الإجماع في دمج الأحكام)، ومرّةً واحدةً للقول."""
    why: list[str] = []
    ents = {r["id"]: r for r in rows if r.get("id")}
    q = ents.get(qid)
    if not q or q.get("entity") != "Qawl":
        return None, [f"لا قولَ بالمعرّف {qid}"]
    if q.get("status", "active") != "active" or q.get("trust", "R0") != "R0":
        why.append("القولُ ليس R0 حيّاً")
    claims = [r for r in rows if r.get("entity") == "Claim" and r.get("subject_ref") == qid]
    if any(c.get("status") != "retired" for c in claims):
        why.append("للقول دعوى غيرُ متقاعدة — ليس مردوداً")
    rej = [c for c in claims if c.get("status") == "retired" and c.get("history")
           and "تحكيمٌ آليّ" in c["history"][-1] and "reject" in c["history"][-1]]
    if not rej:
        why.append("لا دعوى تقاعدت بحكم ورقةٍ (آخرُ سطرٍ في تاريخها «تحكيمٌ آليّ … reject»)")
    if any(REJUDGE_MARK in h for c in claims for h in c.get("history", [])):
        why.append("القولُ نفسُه خَلَفُ إعادةِ تحكيم — لا تُعاد ثانيةً")
    if any(r.get("old") == qid for r in log_rows):
        why.append("أُعيد تحكيمُ هذا القول من قبل — مرّةٌ واحدة")
    cid = next((c for c, v in key.get("items", {}).items() if v.get("qawl") == qid and v.get("kind") == "real"), None)
    if not cid:
        return None, why + ["القولُ ليس بنداً حقيقياً في مفتاح هذه الورقة"]
    votes = _sheet_votes(sheet, cid)
    n = len(votes)
    if n < REJUDGE_MIN_JUDGES:
        why.append(f"في الورقة {n} حكّام — المطلوب {REJUDGE_MIN_JUDGES} فأكثر (ملفّات judge_*.json)")
    rejects = sum(v == "reject" for v in votes.values())
    accepts = sum(v == "accept" for v in votes.values())
    if not (rejects == 1 and accepts == n - 1 and n >= REJUDGE_MIN_JUDGES):
        why.append(f"الأصواتُ {dict(sorted(votes.items()))}: لا تُعاد إلا بردّ حَكَمٍ واحدٍ وقبول الباقين كلِّهم")
    merged = next((v for f in sorted(sheet.glob("verdicts_*.json"))
                   for v in json.loads(f.read_text(encoding="utf-8")) if v.get("id") == cid), None)
    if not merged or merged.get("verdict") != "reject":
        why.append("الحكمُ المدمجُ في الورقة ليس ردّاً")
    if why:
        return None, why
    return {"qawl": q, "claim": rej[-1], "cid": cid, "votes": votes}, []


def rejudge(pack: str, qid: str, sheet: Path, key_path: Path, why: str, dry_run: bool = False) -> dict:
    """قولٌ ردّته ورقةٌ عمياء بحَكَمٍ واحدٍ أقلّيةٍ ⇐ **خَلَفٌ R0 بمعرّفٍ جديد** (INV-08) على الموضع نفسه، دعواه
    `disputed` وبندُه في طابور النزاع، فيلتقطه `adjudicate export --only` في ورقةٍ عمياء جديدة لحكّامٍ جدد.
    لا يُمسّ القديمُ ولا حكمُه ولا دعواه (السجلُّ يبقى)؛ والمدوّنةُ تُفحص قبلُ وبعدُ وتُردّ عند خطأٍ جديد."""
    from .claims import check_id_lock, load, write_lock
    from .recast import fresh_id
    from .trust import guard
    why = why.strip()
    if not why:
        raise SystemExit("✗ إعادةُ تحكيمٍ بلا سببٍ صريح (‏`--why`)")
    key = json.loads(key_path.read_text(encoding="utf-8"))
    log_rows = [json.loads(ln) for ln in REJUDGE_LOG.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if REJUDGE_LOG.exists() else []
    files = {f: [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
             for f in _claim_files(pack)}
    rows = [r for rs in files.values() for r in rs]
    ok, bad = rejudge_eligibility(rows, qid, key, sheet, log_rows)
    if not ok:
        raise SystemExit("✗ لا تُعاد:\n  " + "\n  ".join(bad))
    base = ROOT / "claims"
    lock = base / "ids.lock"
    taken = set(lock.read_text(encoding="utf-8").split()) if lock.exists() else set()
    taken |= {r["id"] for r in rows if r.get("id")}
    old_q, old_c = ok["qawl"], ok["claim"]
    stem = qid.rsplit(".", 1)[0] if qid.rsplit(".", 1)[-1].isdigit() else qid
    nq = fresh_id(stem, taken)
    lid = old_c["locus_ids"][0]
    import hashlib
    ncid = "claim:" + hashlib.sha1(f"{lid}|{nq}".encode()).hexdigest()[:16]
    if ncid in taken:
        raise SystemExit(f"✗ معرّفُ الدعوى {ncid} مستعملٌ من قبل (INV-08)")
    stamp = time.strftime("%Y-%m-%d")
    votes = " · ".join(f"{k}: {v}" for k, v in sorted(ok["votes"].items()))
    claim = {"entity": "Claim", "id": ncid, "kind": old_c.get("kind", "attribution"), "subject_ref": nq,
             "statement": old_c.get("statement", ""), "locus_ids": list(old_c["locus_ids"]),
             "extractor": {"model": SHEET_ARBITER, "version": REJUDGE_VERSION, "run": f"rejudge:{stamp}"},
             "verifier": {"models": [], "agree": False}, "trust": "R0", "status": "disputed",
             "history": [f"{stamp} {REJUDGE_MARK} لـ{qid} ({sheet.name}: {votes}): {why} — ينتظر ورقةً عمياء جديدة"]}
    qawl = {k: v for k, v in old_q.items() if k not in ("id", "claims", "trust", "status")}
    qawl.update({"id": nq, "trust": "R0", "claims": [ncid]})
    qfile = next(f for f, rs in files.items() if any(r.get("id") == qid for r in rs))
    item = {"why": DISPUTE, "qawl": nq, "excerpt": next((r.get("excerpt", "") for r in rows if r.get("id") == lid), ""),
            "rejudge_of": qid, "model": SHEET_ARBITER,
            "verifier": {"agree": False, "why": f"ردّه حَكَمٌ واحدٌ أقلّيةً في {sheet.name} — يُعاد في ورقةٍ عمياء جديدة"}}
    rec = {"date": stamp, "pack": pack, "old": qid, "new": nq, "claim": ncid, "sheet": sheet.name,
           "key": str(key_path), "votes": ok["votes"], "why": why, "by": SHEET_ARBITER}
    print(f"✓ صالحٌ للإعادة: {qid} ⇐ {nq} (الدعوى {ncid}) — الأصوات {votes}")
    if dry_run:
        print("— تجربةٌ جافّة: لم يُكتب شيء")
        return rec
    snap = {f: f.read_text(encoding="utf-8") for f in files}
    q_before = QUEUE.read_text(encoding="utf-8") if QUEUE.exists() else None
    lock_before = lock.read_text(encoding="utf-8") if lock.exists() else None
    c0 = load(base)
    before = set(c0.errors + ([] if c0.errors else guard(c0)) + check_id_lock(c0, lock))

    def restore(msg: list[str]):
        for f, t in snap.items():
            f.write_text(t, encoding="utf-8")
        for path, t in ((QUEUE, q_before), (lock, lock_before)):
            if t is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(t, encoding="utf-8")
        raise SystemExit("✗ ظهر في المدوّنة خطأٌ جديد فرُدّت الملفّات:\n  " + "\n  ".join(msg[:10]))

    rows_q = files[qfile] + [claim, qawl]
    qfile.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in rows_q), encoding="utf-8")
    queue = _rows(QUEUE) + [item]
    QUEUE.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in queue), encoding="utf-8")
    c1 = load(base)
    if c1.errors:
        restore(c1.errors)
    write_lock(c1, lock)
    fresh = [e for e in c1.errors + guard(c1) + check_id_lock(c1, lock) if e not in before]
    if fresh:
        restore(fresh)
    REJUDGE_LOG.parent.mkdir(parents=True, exist_ok=True)
    with REJUDGE_LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"✓ كُتب الخَلَف {nq} في {qfile.name} وبندُه في الطابور؛ التالي: adjudicate export {pack} --only {nq} --forged 6")
    return rec


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help") or "--help" in argv:
        print(__doc__)
        return 0 if argv else 2
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    if argv[0] == "pending":   # D-190: عددُ المختلَف عليه في الطابور للحزمة — حتميّ بلا نموذج، لقرار السلسلة
        pack = argv[1]
        print(sum(1 for r in _rows(QUEUE) if r.get("why") == DISPUTE and r.get("qawl", "").startswith(f"qawl:{pack}.")))
        return 0
    if argv[0] == "export":
        prior = set()
        for k in filter(None, opts.get("--exclude-keys", "").split(",")):
            prior |= {v["qawl"] for v in json.loads(Path(k).read_text(encoding="utf-8"))["items"].values()
                      if v["kind"] == "real"}
        only = {q for q in opts.get("--only", "").split(",") if q} or None
        export_sheet(argv[1], Path(opts["--out"]), Path(opts["--key"]), int(opts.get("--batch", 21)),
                     int(opts.get("--seed", 94)), exclude=prior, only=only,
                     # `--forged N` (≥4) للورقة الصغيرة المسمّاة؛ وإلا `--min-forged` ولا أقلّ من 20
                     min_forged=(int(opts["--forged"]) if "--forged" in opts
                                 else max(20, int(opts.get("--min-forged", 20)))),
                     dry_run="--dry-run" in argv)
        return 0
    if argv[0] == "ingest":
        r = ingest_sheet(argv[1], Path(opts["--dir"]), Path(opts["--key"]), dry_run="--dry-run" in argv)
        return 0 if r["calibration"]["pass"] else 1
    if argv[0] == "rejudge":
        rejudge(argv[1], opts["--qawl"], Path(opts["--sheet"]), Path(opts["--key"]), opts.get("--why", ""),
                dry_run="--dry-run" in argv)
        return 0
    adjudicate(argv[0], int(opts.get("--limit", 0)), "--dry-run" in argv,
               deadline=float(opts.get("--deadline", 0)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
