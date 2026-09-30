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
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from .arabic import literal, normalize
from .claims import ROOT, load
from .llm import affirmed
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
               model: str, version: str, run: str, vmodel: str, n: int = 1) -> list[dict]:
    """صفوفُ سببٍ **وافق عليه المحقّق**: موضعٌ ودعوى (R1) والكيانُ نفسُه. لا يُنادى لغير الموافَق."""
    # المعرّفُ من تطبيع المقتطف (كمواضع الأقوال)، والنصُّ المكتوبُ نصُّ الطبعة كما هو
    lid = "loc:" + hashlib.sha1(f"{source_id}|{page}|{normalize(excerpt)}".encode()).hexdigest()[:16]
    sid = f"sabab:{mid[7:]}" + (f".{n}" if n > 1 else "")
    cid = "claim:" + hashlib.sha1(f"{lid}|{sid}".encode()).hexdigest()[:16]
    return [
        {"entity": "Locus", "id": lid, "source_id": source_id, "path": path, "page": page,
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
_OPENER = re.compile(r"[وف]?سبب (?:ال)?(?:خلاف|اختلاف)(?:هم)?")
_END = re.compile(r"[*.؟?:]")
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


def sentences(text: str) -> list[tuple[int, str]]:
    """جملُ التصريح بالسبب في نصٍّ مطبَّع: (موضعُ البدء، الجملة) — حرفيّةٌ منه، وتُقصّ عند حدّها."""
    out = []
    for m in _OPENER.finditer(text):
        tail = text[m.start():]
        end = _END.search(tail, len(m.group(0)))
        s = (tail[:end.start()] if end else tail).strip()
        words = s.split()
        if len(words) < MIN_WORDS:
            continue
        out.append((m.start(), " ".join(words[:MAX_WORDS])))
    return out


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


def harvest(pack: str, sources: list[str], kitab: str = "كتاب الفرائض", claims_dir: Path | None = None,
            store: Path | None = None) -> list[dict]:
    """يُخرج مرشّحي السبب حتميّاً مرتّبين: لكلٍّ مقتطفُه وموضعُه ومسألتُه المرجّحة (أو null) ونوعُه المقترح."""
    c = load(claims_dir or ROOT / "claims")
    out = []
    for slug in sources:
        source_id = f"src:{slug.replace('_', '-')}"
        by_page = _loci_by_page(c, source_id)
        segs = load_store(source_id, store) if store else load_store(source_id)
        for seg in segs:
            if not seg.get("path") or seg["path"][0] != kitab or seg.get("origin", "author") != "author":
                continue
            text, page = normalize(seg["text"]), seg.get("page")
            for pos, sent in sentences(text):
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
                            "suggested_type": t, "signals": signals})
    out.sort(key=lambda r: (r["source_id"], r["page"] or 0, r["excerpt"]))
    return [r for r in out if not r["masala_id"] or r["masala_id"].startswith(f"masala:{pack}.")]


def write_candidates(rows: list[dict], path: Path = CANDIDATES) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


# ── التحقّق (يحتاج مفتاح المحقّق) ─────────────────────────────────────────────────────────

def verify(pack: str, limit: int = 40, candidates: Path = CANDIDATES, root: Path = ROOT, ver=None) -> dict:
    """يعرض المرشّحين المربوطين بمسألة على المحقّق؛ الموافَقُ يُكتب دعوى، والمرفوضُ إلى الطابور."""
    from .extract import append, dedupe
    if ver is None:
        from .llm import VERIFIER, Client
        ver = Client(VERIFIER)
    c = load(root / "claims")
    titles = {s["id"]: s["title"] for s in c.of("Source")}
    questions = {t["owner_ref"]: t["body"] for t in c.of("Text") if t.get("kind") == "question" and t["lang"] == "ar"}
    have = {(s["masala_id"]) for s in c.of("Sabab")}
    queue = root / "qa" / "review_queue.jsonl"
    judged = {r.get("excerpt") for r in (json.loads(ln) for ln in queue.read_text(encoding="utf-8").splitlines()
                                         if ln.strip()) if r.get("why") == REJECTED} if queue.exists() else set()
    rows_of: dict[str, list[dict]] = {}
    stats = {"asked": 0, "accepted": 0, "rejected": 0, "skipped": 0}
    todo = [json.loads(ln) for ln in candidates.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if candidates.exists() else []
    for r in todo:
        mid = r.get("masala_id")
        # ما سبق حسمُه لا يُعاد (لا نداءَ مكرّرٌ على الحال نفسها)، ولا سببَ لمسألةٍ بلا ربط أو «غير ذلك»
        if not mid or mid in have or r["excerpt"] in judged or r["suggested_type"] == "other" or mid not in c.entities:
            stats["skipped"] += 1
            continue
        if stats["asked"] >= limit:
            break
        stats["asked"] += 1
        ok, v, vmodel = judge(ver, title=titles.get(r["source_id"], r["source_id"]), excerpt=r["excerpt"],
                              question=questions.get(mid, mid), sabab_type=r["suggested_type"],
                              tag=f"sabab:{mid}")
        if not ok:
            stats["rejected"] += 1
            append(queue, {"why": REJECTED, "masala": mid, "excerpt": r["excerpt"], "type": r["suggested_type"],
                           "verifier": v, "model": vmodel})
            continue
        stats["accepted"] += 1
        have.add(mid)
        slug = r["source_id"].split(":", 1)[1].replace("-", "_")
        rows_of.setdefault(slug, []).extend(sabab_rows(
            mid=mid, sabab_type=r["suggested_type"], excerpt=r["excerpt"], page=r["page"], path=r["path"],
            source_id=r["source_id"], model="harvest", version="sabab.v1", run=f"sabab.{slug}", vmodel=vmodel))
    for slug, rows in rows_of.items():
        f = root / "claims" / pack / f"sabab.{slug}.jsonl"
        old = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()] if f.exists() else []
        f.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in dedupe(old + rows)), encoding="utf-8")
    return stats


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("harvest", "verify"):
        print(__doc__)
        return 2
    cmd, pack = argv[0], argv[1]
    if cmd == "harvest":
        sources = argv[2:] or ["bidayat-al-mujtahid"]
        rows = harvest(pack, sources)
        write_candidates(rows)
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
