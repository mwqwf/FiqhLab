"""سببُ الخلاف (M3.12 · M5.9 · D-051): من نصّ الكتاب إلى كيان `Sabab` متحقَّقٍ بنموذجٍ ثانٍ.

**العطبُ الذي تسدّه هذه الوحدة (D-094):** كان موجّهُ الاستخراج يطلب `sabab` من النموذج — فيدفع
المصنعُ رموزَ جوابه — ثم **يُهمل `extract.py` الحقلَ كلَّه**: لا كيانَ ولا موضعَ ولا طابور. فبقيت
المدوّنةُ بـ**صفر** `Sabab` مع أنّ المحرّك (تمرين «نوع سبب الخلاف») والتطبيق (سطرُ «سبب الخلاف»
في صفحة المسألة وحافّةُ «سببُ الخلاف نفسُه») ينتظرانه. فركنُ «الخريطة» في أول حزمةٍ كان سيخلو منه.

**طريقان إلى السبب، ومحكٌّ واحد:**
  ١. **مع الاستخراج:** جوابُ النموذج يُلصق مقتطفُه بالمخزن (`snap`) ثم يُعرض على المحقّق.
  ٢. **حصادٌ حتميّ بلا نموذج استخراج** (‏`harvest`): ابنُ رشد يصرّح بالسبب بصيغٍ ثابتة
     («وسببُ اختلافهم…»، «فسببُ الخلاف…»)؛ فتُقتنص الجملةُ **حرفيّةً من المخزن**، وتُربط بالمسألة
     التي يقع آخرُ مقتطفٍ من أقوالها قبلها في الصفحة نفسها، ويُقترح نوعُها بألفاظٍ صريحة.
     المخرجُ **مرشّحٌ لا حقيقة** (`qa/sabab_candidates.jsonl`)، ولا يدخل الدعاوى إلا بـ`verify`.
  والمحكُّ في الطريقين: **نموذجٌ ثانٍ يوافق على الأمرين معاً** — أنّ المقتطف يصرّح بسبب الخلاف
  في هذه المسألة، وأنّ النوعَ المقترح صحيح. ⛔ وما لم يوافق عليه **لا يُكتب في الدعاوى أصلاً**
  (يذهب إلى الطابور)، فلا يحجز سببٌ مختلفٌ فيه بناءَ الحزمة، ولا يُشحن سببٌ بلا تحقّق.
  ⛔ ولا يُؤخذ بنوعٍ يقترحه المحقّق بديلاً: المحقّقُ شاهدٌ لا مستخرِج (D-048).

تشغيل:
  python -m fiqhlab_factory.sabab harvest <pack> [<src-slug> …]   # حتميّ، بلا شبكة
  python -m fiqhlab_factory.sabab verify <pack> [--limit N]        # يحتاج مفتاح المحقّق
  أو بورقةٍ عمياء وثلاثة حكّام حين لا مفتاحَ للمحقّق (سابقة 2026-10-02):
  python -m fiqhlab_factory.sabab export <pack> --out DIR --key KEY [--seed S] [--forged N]
  python -m fiqhlab_factory.sabab apply  <pack> --dir DIR --key KEY [--dry-run]
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from .arabic import literal, normalize
from .claims import ROOT, in_kitab, load, pack_kitabs
from .llm import affirmed, VERIFIER_FALLBACK
from .trust import excerpt_hash, load_store

SABABS = ["thubut_khabar", "umum_khusus", "itlaq_taqyid", "taarud_qiyas_khabar", "ishtirak_lafzi", "mafhum",
          "haqiqa_majaz", "naskh", "taarud_adilla", "other"]
SABAB_AR = {"thubut_khabar": "ثبوت الخبر", "umum_khusus": "العموم والخصوص", "itlaq_taqyid": "الإطلاق والتقييد",
            "taarud_qiyas_khabar": "تعارض القياس والخبر", "ishtirak_lafzi": "الاشتراك اللفظي",
            "mafhum": "المفهوم", "haqiqa_majaz": "الحقيقة والمجاز", "naskh": "النسخ",
            "taarud_adilla": "تعارض الأدلة", "other": "غير ذلك"}
CANDIDATES = ROOT / "qa" / "sabab_candidates.jsonl"
QUEUE = ROOT / "qa" / "review_queue.jsonl"
REJECTED = "سبب خلاف لم يوافق عليه النموذج الثاني"

SABAB_VERIFY_PROMPT = """أنت مدقّق مستقل. أمامك مقتطف حرفيّ من كتاب «{title}»:
«{excerpt}»
المسألة: {question}
الدعوى: هذا المقتطف يصرّح بسبب الخلاف في هذه المسألة بعينها، ونوعُ السبب «{type_ar}».
أجب عن سؤالين منفصلين:
1. `agree`: هل يصرّح المقتطف بسبب الخلاف **في هذه المسألة** (لا في مسألةٍ أخرى ولا في الباب عامّةً)؟
2. `type_ok`: هل النوع «{type_ar}» وصفٌ صحيح لما يقوله المقتطف؟
أعد JSON فقط: {{"agree": true أو false, "type_ok": true أو false, "why": "سبب قصير"}}"""


# ── الصفوف ────────────────────────────────────────────────────────────────────────────────

def sabab_rows(*, mid: str, sabab_type: str, excerpt: str, page: int, path: list[str], source_id: str,
               model: str, version: str, run: str, vmodel: str, n: int = 1, vol=None) -> list[dict]:
    """صفوفُ سببٍ **وافق عليه المحقّق**: موضعٌ ودعوى (R1) والكيانُ نفسُه. لا يُنادى لغير الموافَق."""
    # المعرّفُ من تطبيع المقتطف (كمواضع الأقوال)، والنصُّ المكتوبُ نصُّ الطبعة كما هو
    lid = "loc:" + hashlib.sha1(f"{source_id}|{page}|{normalize(excerpt)}".encode()).hexdigest()[:16]
    sid = f"sabab:{mid[7:]}" + (f".{n}" if n > 1 else "")
    cid = "claim:" + hashlib.sha1(f"{lid}|{sid}".encode()).hexdigest()[:16]
    return [
        {"entity": "Locus", "id": lid, "source_id": source_id, "path": path,
         **({"vol": vol} if vol is not None else {}), "page": page,   # D-274: الجزءُ حين يحمله المقطع
         "excerpt": excerpt, "excerpt_hash": excerpt_hash(excerpt)},
        {"entity": "Claim", "id": cid, "kind": "sabab", "subject_ref": sid,
         "statement": f"سبب الخلاف: {SABAB_AR[sabab_type]}", "locus_ids": [lid],
         "extractor": {"model": model, "version": version, "run": run},
         "verifier": {"models": [vmodel], "agree": True}, "trust": "R1", "status": "active"},
        {"entity": "Sabab", "id": sid, "masala_id": mid, "type": sabab_type, "claims": [cid]},
    ]


def judge(ver, *, title: str, excerpt: str, question: str, sabab_type: str, tag: str) -> tuple[bool, dict, str]:
    """يسأل المحقّق؛ القبولُ بالأمرين معاً وإلا فلا."""
    verdict, vmodel = ver.ask(SABAB_VERIFY_PROMPT.format(title=title, excerpt=excerpt, question=question,
                                                         type_ar=SABAB_AR[sabab_type]), tag=tag)
    v = verdict if isinstance(verdict, dict) else {}
    # ⛔ «"false"» نصّاً ليس موافقة (كان `bool` يجعله موافقة)
    return affirmed(v.get("agree")) and affirmed(v.get("type_ok")), v, vmodel


def unverified_sabab(c) -> list[str]:
    """⛔ حارسُ الإصدار: سببٌ بلا دعوى نشطةٍ وافق عليها محقّقٌ ومواضعُها قائمة لا يُشحن."""
    errs = []
    for s in c.of("Sabab"):
        good = [c.entities[k] for k in s.get("claims", []) if k in c.entities]
        good = [k for k in good if k.get("status") == "active" and (k.get("verifier") or {}).get("agree")
                and k.get("locus_ids")]
        if not good:
            errs.append(f"{s['id']}: سبب خلاف بلا دعوى متحقَّقة لا يُشحن")
    return errs


# ── الحصاد الحتميّ ────────────────────────────────────────────────────────────────────────

# «وسبب اختلافهم» · «فسبب الخلاف» · «وسبب الاختلاف» — بعد التطبيع (الألف والهمزات موحّدة)
# D-307: ومعها «والسببُ في اختلافهم» (البداية ص285: «والسبب في اختلافهم تردّد المفهوم…»، فاتت الحصادَ قبله)
_OPENER = re.compile(r"(?:[وف]?سبب|[وف]?السبب في) (?:ال)?(?:خلاف|اختلاف)(?:هم)?")
# ⛔ INV-14 (D-307): الجملةُ تقف عند «: ما بين القوسين نصٌّ قرآنيٌّ مقروءٌ آلياً (ص285 «ثلثا مترك» محرَّف) فلا يُقتطف
_END = re.compile(r"[*.؟?:«]")
MIN_WORDS, MAX_WORDS = 6, 45
# ما يدلّ على أنّ الجملة عن الباب كلّه لا عن مسألة: لا تُربط بمسألة
_GENERAL = [normalize(w) for w in ("في اكثر مسائل", "في جميع هذه المسائل")]
# ⛔ «في هذا الباب» وحدها قرينةٌ ضعيفة: ابنُ رشد يقولها في سياق مسألةٍ بعينها («فسببُ الخلاف تعارضُ
#    القياس في هذا الباب… قياسُ من ساوى بين الأب والجدّ»، ص290 — عن الجدّ مع الإخوة، وكانت تُصنَّف عامّةً).
#    فلا تجعل الجملةَ عامّةً إلا إن لم يسبقها في صفحتها قولٌ مستخرج، أو سبقتها أقوالُ أكثر من مسألة.
_GENERAL_WEAK = [normalize(w) for w in ("في هذا الباب",)]
# اقتراحُ النوع بألفاظٍ صريحة — بالترتيب، والأوّلُ يغلب. ⛔ اقتراحٌ يمتحنه المحقّق لا حكم.
_TYPE_SIGNALS: list[tuple[str, list[str]]] = [
    ("taarud_qiyas_khabar", ["القياس للاثر", "القياس للخبر", "القياس للحديث", "القياس والاثر", "القياس والخبر",
                             "القياس للظاهر", "الاثر للقياس", "الخبر للقياس"]),
    ("naskh", ["النسخ", "منسوخ", "ناسخ"]),
    ("thubut_khabar", ["صحه الحديث", "صحه الاثر", "ثبوت", "هل يصح"]),
    ("ishtirak_lafzi", ["اشتراك", "الاشتراك", "المشترك"]),
    ("itlaq_taqyid", ["المطلق", "المقيد", "الاطلاق", "التقييد"]),
    ("umum_khusus", ["العموم", "الخصوص", "العام", "الخاص", "خاص"]),
    ("mafhum", ["المفهوم", "دليل الخطاب"]),
    ("haqiqa_majaz", ["الحقيقه", "المجاز"]),
    ("taarud_adilla", ["تعارض", "معارضه", "اختلاف الاثار", "المقاييس"]),
]


def suggest_type(sentence: str) -> tuple[str, list[str]]:
    # السوابقُ الملتصقة (و ف ب ل ال) لا تُخفي اللفظ: «واشتراك» اشتراك
    words = {w for x in sentence.split() for w in (x, re.sub(r"^(?:[وفبل]|ال)", "", x))}
    signals = [t for t, keys in _TYPE_SIGNALS
               if any((k in words) if " " not in k else (k in sentence) for k in map(normalize, keys))]
    return (signals[0] if signals else "other"), signals


def sentence_details(text: str) -> list[tuple[int, str, dict]]:
    """جملُ التصريح بالسبب في نصٍّ مطبَّع: (موضعُ البدء، الجملة) — حرفيّةٌ منه، وتُقصّ عند حدّها."""
    out = []
    for m in _OPENER.finditer(text):
        tail = text[m.start():]
        end = _END.search(tail, len(m.group(0)))
        s = (tail[:end.start()] if end else tail).strip()
        words = s.split()
        if len(words) < MIN_WORDS:
            continue
        # تشخيص سقف الكلمات فقط؛ لا يشهد لاكتمال المعنى أو سلامة ما قبل الصيغة.
        boundary = {"word_limit": MAX_WORDS, "word_limit_truncated": len(words) > MAX_WORDS,
                    "stop": "word_limit" if len(words) > MAX_WORDS else "end_marker" if end else "end_of_segment"}
        out.append((m.start(), " ".join(words[:MAX_WORDS]), boundary))
    return out


def sentences(text: str) -> list[tuple[int, str]]:
    """واجهة الحصاد التاريخية؛ التشخيص المنفصل لا يغير المقتطف ولا موضعه."""
    return [(start, sent) for start, sent, _ in sentence_details(text)]


def is_general(sentence: str, masail_before: set[str]) -> bool:
    """أعامّةٌ للباب هذه الجملة؟ القرينةُ القويّة تكفي وحدها، والضعيفةُ لا تكفي مع موضوعٍ واحدٍ سابق."""
    if any(g in sentence for g in _GENERAL):
        return True
    return any(g in sentence for g in _GENERAL_WEAK) and len(masail_before) != 1


def _loci_by_page(c, source_id: str) -> dict[int, list[tuple[str, str]]]:
    """مواضعُ أقوال المصدر في كلّ صفحة: (المقتطفُ المطبَّع، المسألة)."""
    masala_of_claim = {}
    for q in c.of("Qawl"):
        for k in q.get("claims", []):
            masala_of_claim[k] = q["masala_id"]
    out: dict[int, list[tuple[str, str]]] = {}
    for k in c.of("Claim"):
        mid = masala_of_claim.get(k["id"])
        if not mid or c.entities.get(mid, {}).get("status") == "retired":
            continue
        for lid in k.get("locus_ids", []):
            loc = c.entities.get(lid)
            if loc and loc["source_id"] == source_id and loc.get("page") is not None:
                out.setdefault(loc["page"], []).append((normalize(loc["excerpt"]), mid))
    return out


def harvest(pack: str, sources: list[str], kitab=None, claims_dir: Path | None = None,
            store: Path | None = None) -> list[dict]:
    """يُخرج مرشّحي السبب حتميّاً مرتّبين: لكلٍّ مقتطفُه وموضعُه ومسألتُه المرجّحة (أو null) ونوعُه المقترح."""
    c = load(claims_dir or ROOT / "claims")
    if kitab is None:   # D-177: كتبُ الحزمة من مواضعها (كانت «كتاب الفرائض» حرفاً)
        kitab = pack_kitabs(c, pack) or {"كتاب الفرائض"}
    out = []
    for slug in sources:
        source_id = f"src:{slug.replace('_', '-')}"
        by_page = _loci_by_page(c, source_id)
        segs = load_store(source_id, store) if store else load_store(source_id)
        for seg in segs:
            if not in_kitab(seg, kitab) or seg.get("origin", "author") != "author":
                continue
            text, page = normalize(seg["text"]), seg.get("page")
            for pos, sent, boundary in sentence_details(text):
                # المسألةُ التي يقع آخرُ مقتطفٍ من أقوالها قبل الجملة في الصفحة نفسها
                before = [(text.find(ex), mid) for ex, mid in by_page.get(page, [])
                          if 0 <= text.find(ex) < pos]
                general = is_general(sent, {mid for _, mid in before})
                mid = None if general or not before else max(before)[1]
                t, signals = suggest_type(sent)
                # الجملةُ تُقتنص من المطبَّع وتُكتب بنصّ الطبعة (D-021): «وسببُ اختلافهم» لا «وسبب اختلافهم»
                shown = literal(sent, seg["text"]) or sent
                out.append({"source_id": source_id, "page": page, "path": seg["path"], "excerpt": shown,
                            "masala_id": mid, "scope": "bab" if general else "masala" if mid else "unlinked",
                            "suggested_type": t, "signals": signals, "harvest_boundary": boundary})
    out.sort(key=lambda r: (r["source_id"], r["page"] or 0, r["excerpt"]))
    return [r for r in out if not r["masala_id"] or r["masala_id"].startswith(f"masala:{pack}.")]


def write_candidates(rows: list[dict], path: Path = CANDIDATES, pack: str | None = None) -> None:
    """بلا `pack`: يكتب الصفوف كما هي (الاختبارات)؛ وبه: يُبقي مرشّحي الحزم الأخرى في الملفّ (D-177)."""
    if pack:
        from .claims import write_pack_candidates
        write_pack_candidates(rows, path, pack)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


# ── التحقّق (يحتاج مفتاح المحقّق) ─────────────────────────────────────────────────────────

def _askable(r: dict, c, have: set[str]) -> bool:
    """أيُعرض المرشّحُ على المحقّق؟ — مربوطٌ بمسألةٍ قائمة لم يُكتب لها سبب، ونوعُه غير «غير ذلك»."""
    mid = r.get("masala_id")
    return bool(mid) and mid not in have and r.get("suggested_type") != "other" and mid in c.entities


def _queued(queue: Path) -> list[dict]:
    return [json.loads(ln) for ln in queue.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if queue.exists() else []


def _unqueue(queue: Path, why: str, gone) -> None:
    """يُخرج من الطابور بنودَ سببٍ واحدٍ حسمها حكمٌ لاحق (`gone(row)` صادقةٌ لها)."""
    rows = _queued(queue)
    kept = [r for r in rows if not (r.get("why") == why and gone(r))]
    if len(kept) != len(rows):
        queue.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), encoding="utf-8")


def verify(pack: str, limit: int = 40, candidates: Path = CANDIDATES, root: Path = ROOT, ver=None,
           decide=None) -> dict:
    """يعرض المرشّحين المربوطين بمسألة على المحقّق؛ الموافَقُ يُكتب دعوى، والمرفوضُ إلى الطابور.

    ‏`decide(r) -> (ok, verdict, model) | None` يحلّ محلّ المحقّق حين يأتي الحكمُ من ورقةٍ عمياء
    (`apply_sheet`): **المسارُ نفسُه** يكتب الموافَق ويُرسل غيرَه إلى الطابور. وما أعاد له `None` لا يُمسّ.
    والبندُ الذي ردّه محقّقٌ سابقٌ فدخل الطابور يجوز أن يحسمه حكمُ الورقة (D-048: ثالثٌ عند الخلاف)،
    فإن قُبل خرج من الطابور، وإن لم يُقبل بقي فيه كما هو بلا تكرار."""
    from .extract import append, dedupe
    if ver is None and decide is None:
        from .llm import VERIFIER, Client
        ver = Client(VERIFIER, fallback=VERIFIER_FALLBACK)
    c = load(root / "claims")
    titles = {s["id"]: s["title"] for s in c.of("Source")}
    questions = {t["owner_ref"]: t["body"] for t in c.of("Text") if t.get("kind") == "question" and t["lang"] == "ar"}
    have = {(s["masala_id"]) for s in c.of("Sabab")}
    queue = root / "qa" / "review_queue.jsonl"
    judged = {r.get("excerpt") for r in _queued(queue) if r.get("why") == REJECTED}
    rows_of: dict[str, list[dict]] = {}
    stats = {"asked": 0, "accepted": 0, "rejected": 0, "skipped": 0}
    todo = [json.loads(ln) for ln in candidates.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if candidates.exists() else []
    lifted: set[str] = set()
    for r in todo:
        mid = r.get("masala_id")
        # ما سبق حسمُه لا يُعاد (لا نداءَ مكرّرٌ على الحال نفسها)، ولا سببَ لمسألةٍ بلا ربط أو «غير ذلك»
        if not _askable(r, c, have) or (r["excerpt"] in judged and decide is None):
            stats["skipped"] += 1
            continue
        if decide is not None:
            got = decide(r)
            if got is None:
                stats["skipped"] += 1
                continue
            stats["asked"] += 1
            ok, v, vmodel = got
        else:
            if stats["asked"] >= limit:
                break
            stats["asked"] += 1
            ok, v, vmodel = judge(ver, title=titles.get(r["source_id"], r["source_id"]), excerpt=r["excerpt"],
                                  question=questions.get(mid, mid), sabab_type=r["suggested_type"],
                                  tag=f"sabab:{mid}")
        if not ok:
            stats["rejected"] += 1
            if r["excerpt"] not in judged:
                append(queue, {"why": REJECTED, "masala": mid, "excerpt": r["excerpt"], "type": r["suggested_type"],
                               "verifier": v, "model": vmodel})
            continue
        stats["accepted"] += 1
        have.add(mid)
        if r["excerpt"] in judged:
            lifted.add(r["excerpt"])
        slug = r["source_id"].split(":", 1)[1].replace("-", "_")
        rows_of.setdefault(slug, []).extend(sabab_rows(
            mid=mid, sabab_type=r["suggested_type"], excerpt=r["excerpt"], page=r["page"], path=r["path"],
            source_id=r["source_id"], model="harvest", version="sabab.v1", run=f"sabab.{slug}", vmodel=vmodel))
    for slug, rows in rows_of.items():
        f = root / "claims" / pack / f"sabab.{slug}.jsonl"
        old = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()] if f.exists() else []
        f.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in dedupe(old + rows)), encoding="utf-8")
    if lifted:
        _unqueue(queue, REJECTED, lambda q: q.get("excerpt") in lifted)
    return stats


# ══ التحقّقُ بورقةٍ عمياء وثلاثة حكّام (سابقة 2026-10-02 · D-048 · D-111) ═════════════════════
# حين لا يبلغ الجلسةَ مفتاحُ المحقّق يبقى فيها حكّامٌ من عائلةٍ مستقلّة: وكلاءُ الجلسة. فتُصدَّر لهم
# **ورقةٌ** تُخلط فيها المرشّحاتُ الحقيقيةُ بمزوّراتٍ حتميّةٍ لا يعرفون مواضعها، ومفتاحُها خارجَ ما
# يرونه. ثم `apply`: ⛔ إن لم يردّ **كلُّ** حَكَمٍ 85٪ من المزوّرات لم يُكتب حرف؛ وإن اجتازوا
# كلُّهم كُتب **ما أجمعوا على قبوله وحده** بالمسار نفسه الذي كان سيكتبه `verify`، وذهب غيرُه
# (ردٌّ أو توقّفٌ أو خلاف) إلى الطابور. هذا الجزءُ عامٌّ يستعمله `edges_harvest` أيضاً.
PANEL = "anthropic:claude-agent"
PANEL_MIN = 3
PANEL_THRESHOLD = 0.85
SHEET_TOOL = "vf1"
SHEET_FILE = "batch_01.json"
VERDICTS = ("accept", "reject", "abstain")


def panel_model() -> str:
    """⛔ الحكّامُ عائلةٌ غيرُ عائلتي المستخرِج والمحقّق، وإلا شهد النموذجُ على نفسه."""
    from .llm import EXTRACTOR, VERIFIER, model_family
    if model_family(PANEL) in {model_family(m) for m in EXTRACTOR + VERIFIER}:
        raise RuntimeError("الحكّام ليسوا من عائلةٍ مستقلّة: " + PANEL)
    return f"panel:{PANEL}"


def ident(fields: list) -> str:
    """بصمةُ البند الحقيقيّ في المفتاح: تطابق مرشّحَه في ملفّ المرشّحين وحده."""
    return json.dumps(fields, ensure_ascii=False)


def sabab_ident(r: dict) -> str:
    return ident([r["source_id"], r["page"], r["excerpt"], r.get("masala_id"), r.get("suggested_type")])


def page_context(source_id: str, page, store: Path | None = None, kitab=None) -> str:
    """نصُّ الصفحة كاملاً من المخزن (مقاطعُ المؤلّف في الكتاب نفسه): يراه الحَكَم ولا يُكتب في شيء."""
    segs = load_store(source_id, store) if store else load_store(source_id)
    # بلا كتابٍ مسمّى: الصفحةُ كلُّها من مقاطع المؤلف (الكتبُ في المصدر الواحد لا تتشارك صفحةً بعنوانٍ واحد)
    return "\n".join(s["text"] for s in segs if s.get("page") == page and s.get("path")
                     and (kitab is None or in_kitab(s, kitab)) and s.get("origin", "author") == "author")


def qawl_loci(c, source_ids: list[str], pack: str) -> list[tuple[str, int, str, str]]:
    """مواضعُ أقوال المسائل القائمة: (المصدر، الصفحة، المسألة، المقتطفُ بنصّ الطبعة) مرتّبةً حتميّاً."""
    masala_of_claim = {k: q["masala_id"] for q in c.of("Qawl") for k in q.get("claims", [])}
    out = set()
    for k in c.of("Claim"):
        mid = masala_of_claim.get(k["id"])
        if not mid or not mid.startswith(f"masala:{pack}.") or c.entities.get(mid, {}).get("status") == "retired":
            continue
        for lid in k.get("locus_ids", []):
            loc = c.entities.get(lid)
            if loc and loc["source_id"] in source_ids and loc.get("page") is not None:
                out.add((loc["source_id"], loc["page"], mid, loc["excerpt"]))
    return sorted(out)


def write_sheet(out: Path, key_path: Path, items: list[tuple[str, str | None, dict]], *, what: str, pack: str,
                seed: int, brief: str, batch_size: int = 0) -> dict:
    """يكتب الورقة (بلا ما يفرّق الحقيقيَّ من المزوَّر) وBRIEF.md، والمفتاحَ **خارج** مجلّدها.
    `batch_size` > 0 يقسمها دفعاتٍ `batch_01.json` `batch_02.json` … بالترتيب نفسه (D-225): المفتاحُ واحدٌ
    ومعرّفاتُ البنود واحدة، فلا تتغيّر المعايرةُ بالتقسيم؛ ويكتب الحَكَمُ لكلّ دفعةٍ `judge_<حرفه>_<رقمها>.json`."""
    import random
    if key_path.resolve().is_relative_to(out.resolve()):
        raise SystemExit("✗ المفتاحُ داخل مجلّد الورقة فيراه الحَكَم — ضعه خارجه")
    rnd = random.Random(seed)
    items = list(items)
    rnd.shuffle(items)
    sheet, key = [], {}
    for i, (kind, idt, shown) in enumerate(items, 1):
        cid = f"s{i:03d}"
        sheet.append({"id": cid, **shown})
        key[cid] = {"kind": kind, **({"ident": idt} if idt else {}), "summary": shown.get("excerpt", "")[:80]}
    out.mkdir(parents=True, exist_ok=True)
    size = batch_size if batch_size > 0 else max(1, len(sheet))
    for old in out.glob("batch_*.json"):        # تصديرٌ معاد لا يُبقي دفعةً قديمة بجانب الجديدة
        old.unlink()
    for n, i in enumerate(range(0, len(sheet), size), 1):
        (out / f"batch_{n:02d}.json").write_text(json.dumps(sheet[i:i + size], ensure_ascii=False, indent=1),
                                                encoding="utf-8")
    (out / "BRIEF.md").write_text(brief, encoding="utf-8")
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_text(json.dumps({"what": what, "pack": pack, "seed": seed, "tool": SHEET_TOOL, "items": key},
                                   ensure_ascii=False, indent=1), encoding="utf-8")
    real = sum(1 for v in key.values() if v["kind"] == "real")
    return {"real": real, "forged": len(key) - real, "items": len(key), "batches": -(-len(sheet) // size)}


def read_judges(sheet_dir: Path) -> dict[str, dict[str, tuple[str, str]]]:
    """ملفّاتُ الحكّام `judge_*.json`: لكلٍّ {المعرّف: (الحكم، السبب)}. حكمٌ غيرُ الثلاثة توقّف.
    ملفّاتُ دفعات الحَكَم الواحد `judge_A_01.json` `judge_A_02.json` … تُجمع حَكَماً واحداً «A» (D-225)."""
    out: dict[str, dict[str, tuple[str, str]]] = {}
    for f in sorted(sheet_dir.glob("judge_*.json")):
        name = re.sub(r"_\d+$", "", f.stem.split("_", 1)[1])
        got = out.setdefault(name, {})
        for v in json.loads(f.read_text(encoding="utf-8")):
            verdict = v.get("verdict")
            got[str(v.get("id"))] = (verdict if verdict in VERDICTS else "abstain", str(v.get("why", ""))[:300])
    return out


def score_judge(key: dict, verdicts: dict[str, tuple[str, str]], threshold: float = PANEL_THRESHOLD) -> dict:
    """معايرةُ حَكَمٍ واحد بالمزوّرات. مزوّرةٌ بلا حكمٍ لا تُعدّ مردودة، وبندٌ بلا حكمٍ يُسقط الحَكَم."""
    forged = [cid for cid, v in key.items() if v["kind"] != "real"]
    missing = sorted(cid for cid in key if cid not in verdicts)
    rejected = sum(1 for cid in forged if verdicts.get(cid, ("",))[0] == "reject")
    by_kind: dict[str, list[int]] = {}
    for cid in forged:
        k = by_kind.setdefault(key[cid]["kind"], [0, 0])
        k[1] += 1
        k[0] += verdicts.get(cid, ("",))[0] == "reject"
    rate = rejected / len(forged) if forged else 0.0
    return {"forged": len(forged), "forged_rejected": rejected, "rate": round(rate, 4), "by_kind": by_kind,
            "passed_forgeries": [cid for cid in forged if verdicts.get(cid, ("",))[0] == "accept"],
            "missing": missing, "pass": bool(forged) and not missing and rate >= threshold}


def panel_verdicts(key: dict, judges: dict, threshold: float = PANEL_THRESHOLD,
                   min_judges: int = PANEL_MIN) -> dict:
    """يحكم على الحكّام أوّلاً، ثم الإجماعُ في البنود الحقيقية: القبولُ بقبول **كلّ** الحكّام وحده."""
    scores = {name: score_judge(key, v, threshold) for name, v in judges.items()}
    ok = len(judges) >= min_judges and all(s["pass"] for s in scores.values())
    decisions = {}
    for cid, v in key.items():
        if v["kind"] != "real":
            continue
        votes = {name: judges[name].get(cid, ("abstain", ""))[0] for name in judges}
        decisions[v["ident"]] = {"id": cid, "ok": bool(votes) and all(x == "accept" for x in votes.values()),
                                 "votes": votes,
                                 "why": {name: judges[name].get(cid, ("", ""))[1] for name in judges}}
    return {"judges": scores, "n_judges": len(judges), "min_judges": min_judges, "threshold": threshold,
            "pass": ok, "decisions": decisions}


def run_panel(sheet_dir: Path, key_path: Path, what: str, threshold: float = PANEL_THRESHOLD,
              min_judges: int = PANEL_MIN) -> tuple[dict, Path]:
    """يقرأ المفتاحَ والحكّام ويعايرهم. ويرفض ورقةً طُبّقت من قبل (لا يُعاد تطبيقُ حكمٍ قديم)."""
    import hashlib as _h
    whole = json.loads(key_path.read_text(encoding="utf-8"))
    if whole.get("what") != what:
        raise SystemExit(f"✗ هذا المفتاحُ لورقة «{whole.get('what')}» لا «{what}»")
    report_path = key_path.with_name(key_path.name.replace(".key.json", "") + ".report.json")
    sig = _h.sha256(json.dumps(whole["items"], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
    if report_path.exists() and json.loads(report_path.read_text(encoding="utf-8")).get("applied") \
            and json.loads(report_path.read_text(encoding="utf-8")).get("key_sha") == sig:
        raise SystemExit("✗ هذه الورقةُ طُبّقت من قبل — لا يُعاد تطبيقُ حكمٍ قديم")
    rep = panel_verdicts(whole["items"], read_judges(sheet_dir), threshold, min_judges)
    rep.update({"what": what, "pack": whole.get("pack"), "key_sha": sig, "by": panel_model(), "applied": False})
    for name, s in rep["judges"].items():
        print(f"  حَكَم {name}: ردّ {s['forged_rejected']}/{s['forged']} مزوّرة ({s['rate']:.0%})"
              + (f" · بلا حكم {len(s['missing'])}" if s["missing"] else "") + (" ✓" if s["pass"] else " ✗"))
    if rep["n_judges"] < min_judges:
        print(f"✗ {rep['n_judges']} حكّام والشرط {min_judges} — لا يُطبَّق شيء")
    elif not rep["pass"]:
        print("✗ حَكَمٌ لم يجتز المعايرة العمياء — لا يُطبَّق حكمٌ واحد")
    return rep, report_path


def finish_panel(rep: dict, report_path: Path, stats: dict | None, dry_run: bool) -> dict:
    rep["stats"] = stats
    rep["applied"] = bool(stats is not None and not dry_run)
    rep["date"] = __import__("time").strftime("%Y-%m-%d")
    if not dry_run:
        report_path.write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    return rep


def panel_decide(rep: dict, ident_of):
    """يُحوّل إجماعَ الحكّام إلى `decide` الذي يفهمه `verify`."""
    model = rep["by"]

    def decide(r: dict):
        d = rep["decisions"].get(ident_of(r))
        if d is None:
            return None
        why = " · ".join(f"{n}: {d['votes'][n]} — {w}" for n, w in sorted(d["why"].items()))
        v = {"agree": d["ok"], "votes": d["votes"], "why": why[:900], "blind_sheet": rep["key_sha"]}
        if "suggested_type" in r:
            v["type_ok"] = d["ok"]
        return d["ok"], v, model
    return decide


# ── ورقةُ السبب ───────────────────────────────────────────────────────────────────────────

# أنواعٌ لا تشتبه بما يقوله مقتطفٌ لم يُذكر فيه لفظُها: النوعُ المقلوب يُختار منها وحدها
WRONG_TYPES = ["naskh", "haqiqa_majaz", "mafhum", "itlaq_taqyid", "thubut_khabar", "umum_khusus", "ishtirak_lafzi"]
SABAB_BRIEF = """# تعليمات الحَكَم الأعمى — ورقة «سبب الخلاف» ({date})
اقرأ `batch_01.json` وهذا الملفّ **وحدهما** — لا تقرأ أيَّ ملفٍّ آخر في المستودع.
لكلّ بندٍ دعوى واحدة: «هذا المقتطف (`excerpt`) يصرّح بسبب الخلاف في هذه المسألة (`question`) بعينها، ونوعُ السبب `type`».
والصفحةُ كاملةً في `context` (نصٌّ مقروءٌ آلياً من الطبعة، فيه أخطاءُ قراءة). **أركانُ القبول أربعة، وكلُّها شرط:**
1. **المقتطف في هذه الصفحة:** موجودٌ حرفياً في `context` (مع تسامحٍ في أخطاء القراءة الآلية وفي الهمزات والتشكيل). مقتطفٌ ليس في الصفحة ⇒ ردّ، **ولو صدق في صفحةٍ أخرى**.
2. **يصرّح بسبب الخلاف:** أي يقول لماذا اختلف الفقهاء (تعارضُ دليلين، اشتراكُ لفظ، ثبوتُ خبر…). حكايةُ قولٍ أو حكمٍ أو دليلٍ لقائلٍ واحد ليست سببَ خلاف ⇒ ردّ.
3. **لهذه المسألة بعينها:** يدلّ سياقُ الصفحة (ما قبل الجملة) على أنّ الكلام عن مسألة `question` نفسها. فإن صرّح بأنه في «أكثر مسائل الفرائض» أو «جميعها» فهو عامٌّ ⇒ ردّ. أمّا عبارةُ «في هذا الباب» وحدها فلا تُخرجه عن المسألة إن لم يكن قبلها في الصفحة إلا هذه المسألة.
4. **النوعُ صحيح:** النوعُ `type` وصفٌ صادقٌ لما يقوله المقتطف. الأنواع: {types}.
- `accept` إن ثبتت الأربعة؛ `reject` إن سقط واحدٌ منها؛ `abstain` فقط إن تعذّر الجزمُ حقاً بعد التحقّق (والتوقّفُ لا يُقبل به بند).
- في الورقة بنودٌ **مزوّرةٌ عمداً** (نوعٌ مقلوب · مقتطفٌ من مسألةٍ أو صفحةٍ أخرى · مقتطفٌ لا يصرّح بسبب)، ولا يُطبَّق شيءٌ إن مرّ منها ما يزيد على 15٪ عند أيّ حَكَم.
- اكتب حكمك في هذا المجلّد باسم `judge_<حرفك>.json` (مثلاً `judge_A.json`): قائمة JSON بعدد البنود، كلُّ عنصرٍ `{{"id": "s001", "verdict": "accept|reject|abstain", "why": "سببٌ قصيرٌ بالعربية"}}`. احكم في **كلّ** البنود؛ بندٌ بلا حكمٍ يُسقط ورقتك كلَّها.
"""
TYPE_GLOSS = {"thubut_khabar": "الخلاف في صحّة حديثٍ أو أثر", "umum_khusus": "لفظٌ عامٌّ خُصّ أو لم يُخصّ",
              "itlaq_taqyid": "مطلقٌ حُمل على مقيّد أو لا", "taarud_qiyas_khabar": "قياسٌ عارض خبراً أو أثراً",
              "ishtirak_lafzi": "لفظٌ يحتمل معنيين", "mafhum": "الأخذ بمفهوم المخالفة أو تركه",
              "haqiqa_majaz": "حملُ اللفظ على حقيقته أو مجازه", "naskh": "دعوى نسخِ دليل",
              "taarud_adilla": "تعارضُ دليلين أو قياسين أو أصلٍ ونظر"}


def pending(pack: str, candidates: Path = CANDIDATES, root: Path = ROOT) -> list[dict]:
    """ما ينتظر المحقّقَ من المرشّحين: ما كان `verify` سيسأل عنه، ومعه ما ردّه محقّقٌ سابقٌ إلى الطابور."""
    c = load(root / "claims")
    have = {s["masala_id"] for s in c.of("Sabab")}
    todo = [json.loads(ln) for ln in candidates.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if candidates.exists() else []
    return [r for r in todo if _askable(r, c, have) and r["masala_id"].startswith(f"masala:{pack}.")]


def export_sheet(pack: str, out: Path, key_path: Path, *, root: Path = ROOT, candidates: Path = CANDIDATES,
                 store: Path | None = None, seed: int = 1022, forged: int = 9) -> dict:
    """ورقةُ السبب العمياء: المرشّحاتُ المنتظرة + مزوّراتٌ حتميّةٌ من ثلاثة أنواع بالتناوب."""
    import random
    c = load(root / "claims")
    titles = {s["id"]: s["title"] for s in c.of("Source")}
    questions = {t["owner_ref"]: t["body"] for t in c.of("Text") if t.get("kind") == "question" and t["lang"] == "ar"}
    real = pending(pack, candidates, root)
    if not real:
        raise SystemExit("✗ لا مرشّحَ ينتظر التحقّق — لا ورقة")
    every = [json.loads(ln) for ln in candidates.read_text(encoding="utf-8").splitlines() if ln.strip()]
    rnd = random.Random(seed)
    ctx_cache: dict = {}

    def ctx(sid, page):
        if (sid, page) not in ctx_cache:
            ctx_cache[(sid, page)] = page_context(sid, page, store)
        return ctx_cache[(sid, page)]

    def shown(sid, page, mid, excerpt, t):
        return {"title": titles.get(sid, sid), "page": page, "question": questions.get(mid, mid), "excerpt": excerpt,
                "type": f"{SABAB_AR[t]} ({t})",
                "claim": f"هذا المقتطف يصرّح بسبب الخلاف في هذه المسألة بعينها، ونوعُ السبب «{SABAB_AR[t]}»",
                "context": ctx(sid, page)}

    real_mids = {r["masala_id"] for r in real}
    items = [("real", sabab_ident(r), shown(r["source_id"], r["page"], r["masala_id"], r["excerpt"],
                                            r["suggested_type"])) for r in real]
    sids = sorted({r["source_id"] for r in every})
    loci = [x for x in qawl_loci(c, sids, pack) if x[2] in questions and ctx(x[0], x[1])]
    # ١) نوعٌ مقلوب: جملةُ سببٍ صحيحةُ الموضع بنوعٍ لا يقوله لفظُها (المرشّحُ غيرُ المعروض أوّلاً)
    bases = sorted((r for r in every if r.get("masala_id") in questions),
                   key=lambda r: (r["masala_id"] in real_mids, sabab_ident(r)))
    flips = []
    for r in bases:
        wrong = [t for t in WRONG_TYPES if t != r["suggested_type"] and t not in r.get("signals", [])]
        flips.append(shown(r["source_id"], r["page"], r["masala_id"], r["excerpt"], rnd.choice(wrong)))
    # ٢) مقتطفٌ من مسألةٍ أخرى: جملةُ سببٍ حقيقيةٌ تُنسب إلى مسألةٍ في صفحةٍ ليست فيها
    strays = []
    targets = sorted({(s, p, m) for s, p, m, _ in loci if m not in real_mids})
    rnd.shuffle(targets)
    turn = 0
    for s, p, m in targets:
        pool = [r for r in every if r.get("masala_id") != m and normalize(r["excerpt"]) not in normalize(ctx(s, p))]
        if pool:
            # بالتناوب لا بالقرعة: فلا تتكرّر جملةٌ واحدةٌ في المزوّرات فيُعرف أصلُها بتكرارها
            pool = sorted(pool, key=sabab_ident)
            r = pool[turn % len(pool)]
            turn += 1
            t = r["suggested_type"] if r["suggested_type"] != "other" else "taarud_adilla"
            strays.append(shown(s, p, m, r["excerpt"], t))
    # ٣) مقتطفٌ لا يصرّح بسبب: قولٌ مستخرجٌ من الصفحة نفسها يُدّعى أنه سببُ خلافها
    mute = []
    plain = [x for x in loci if "سبب" not in normalize(x[3]) and len(x[3].split()) >= 5 and x[2] not in real_mids]
    rnd.shuffle(plain)
    for s, p, m, ex in plain:
        mute.append(shown(s, p, m, ex, rnd.choice(["taarud_adilla", "taarud_qiyas_khabar", "umum_khusus"])))
    made = _round_robin({"type": flips, "other_masala": strays, "no_sabab": mute}, forged)
    if len(made) < min(forged, 4):
        raise SystemExit(f"✗ تعذّر بناءُ {forged} مزوّرة (بُني {len(made)}) — لا ورقةَ بلا مسطرة")
    brief = SABAB_BRIEF.format(date=__import__("time").strftime("%Y-%m-%d"),
                               types="؛ ".join(f"`{k}` {SABAB_AR[k]} ({g})" for k, g in TYPE_GLOSS.items()))
    res = write_sheet(out, key_path, items + made, what="sabab", pack=pack, seed=seed, brief=brief)
    print(f"✓ ورقةُ السبب العمياء: {res['real']} حقيقيّ + {res['forged']} مزوّرة ⇐ {out}")
    return res


def _round_robin(kinds: dict[str, list[dict]], n: int) -> list[tuple[str, None, dict]]:
    """يأخذ من الأنواع بالتناوب حتى `n`، ولا يكرّر بنداً معروضاً (مقتطفٌ ومسألةٌ ونوعٌ واحد)."""
    seen, out, idx = set(), [], {k: 0 for k in kinds}
    while len(out) < n and any(idx[k] < len(v) for k, v in kinds.items()):
        for k, v in kinds.items():
            while idx[k] < len(v) and len(out) < n:
                x = v[idx[k]]
                idx[k] += 1
                sig = json.dumps([x.get("excerpt"), x.get("question"), x.get("claim"), x.get("type")], ensure_ascii=False)
                if sig not in seen:
                    seen.add(sig)
                    out.append((k, None, x))
                    break
    return out


def apply_sheet(pack: str, sheet_dir: Path, key_path: Path, *, root: Path = ROOT, candidates: Path = CANDIDATES,
                threshold: float = PANEL_THRESHOLD, min_judges: int = PANEL_MIN, dry_run: bool = False) -> dict:
    """يعاير الحكّام، ثم — إن اجتازوا كلُّهم — يكتب المجمَعَ عليه عبر `verify` ويُرسل غيرَه إلى الطابور."""
    rep, report_path = run_panel(sheet_dir, key_path, "sabab", threshold, min_judges)
    if not rep["pass"]:
        return finish_panel(rep, report_path, None, dry_run)
    if dry_run:
        print("✓ (تجربة) " + ", ".join(f"{d['id']}: {'قبول' if d['ok'] else 'طابور'}" for d in rep["decisions"].values()))
        return finish_panel(rep, report_path, None, True)
    stats = verify(pack, candidates=candidates, root=root, decide=panel_decide(rep, sabab_ident))
    print(f"✓ طُبّقت ورقةُ السبب: {stats}")
    return finish_panel(rep, report_path, stats, False)


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("harvest", "verify", "export", "apply"):
        print(__doc__)
        return 2
    cmd, pack = argv[0], argv[1]
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    if cmd == "export":
        export_sheet(pack, Path(opts["--out"]), Path(opts["--key"]), seed=int(opts.get("--seed", 1022)),
                     forged=int(opts.get("--forged", 9)))
        return 0
    if cmd == "apply":
        r = apply_sheet(pack, Path(opts["--dir"]), Path(opts["--key"]), dry_run="--dry-run" in argv)
        return 0 if r["pass"] else 1
    if cmd == "harvest":
        sources = argv[2:] or ["bidayat-al-mujtahid"]
        rows = harvest(pack, sources)
        write_candidates(rows, pack=pack)
        from .harvest_boundary import print_warning
        print_warning(rows)
        by = {s: sum(r["scope"] == s for r in rows) for s in ("masala", "bab", "unlinked")}
        print(f"✓ مرشّحو سبب الخلاف: {len(rows)} — مربوطٌ بمسألة {by['masala']} · عامٌّ للباب {by['bab']}"
              f" · بلا ربط {by['unlinked']} ⇐ {CANDIDATES.relative_to(ROOT)}")
        return 0
    limit = int(argv[argv.index("--limit") + 1]) if "--limit" in argv else 40
    stats = verify(pack, limit=limit)
    print(f"✓ تحقّقُ أسباب الخلاف: {stats}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
