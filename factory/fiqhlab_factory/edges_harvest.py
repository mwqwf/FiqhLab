"""حوافُّ الرسم المحكيّة (M3.12 · M5.9 · D-051 §١): القاعدة · الأصل · الاستثناء — بحصادٍ حتميّ ثم محقّق.

**ما تسدّه هذه الوحدة:** نصّ D-051 أن يُحصد مع كلّ باب «ما ينصّ عليه المصدرُ نفسه» من قاعدةٍ وأصلٍ
واستثناءٍ وفرع، بدعاوى `qaida_link`/`asl_link`/`exception` بمواضعها. وكانت المدوّنة بصفر `Edge`
محكيّة، فحوافُّ «مسائل مشابهة» بوجه «القاعدة» (`edges.similar_edges`) لا تجد ما تتغذّى به.

**على نمط `sabab.py` (D-094) حرفاً بحرف:**
  ١. `harvest` حتميّ بلا شبكة: صيغٌ ثابتة الصياغة في الكتابين تُقتنص جملتُها **حرفيّةً من المخزن**،
     وتُربط بالمسألة التي يقع آخرُ مقتطفٍ من أقوالها قبلها في الصفحة نفسها. المخرجُ **مرشّحٌ لا حقيقة**
     (`qa/edge_candidates.jsonl`).
  ٢. `verify`: محقّقٌ ثانٍ (`VERIFIER`) يُسأل عن الحافّة بعينها. الموافَقُ يُكتب موضعاً ودعوى (R1)
     وحافّةً `origin: claim` (ومعها كيانُ القاعدة أو الدليل)؛ و⛔ **المرفوضُ لا يُكتب في الدعاوى أصلاً**
     بل إلى الطابور بسببٍ مستقلّ لا يخلط طابور التحكيم.

**الصيغُ المعتمدة وحدها** (قيست على باب الفرائض في الكتابين — الأرقام في `MEASURED`):
  - **القاعدة** (`applies_qaida` · `qaida_link`): «الأصلُ أن لا…/الأصلُ عدمُ…/بقاءُ…/براءةُ…/حياتُه».
  - **الأصل** الذي بُني عليه الحكم (`takhrij_on` · `asl_link`): «والأصلُ في هذا/فيه قولُ الله…/ما رُوي…/الإجماع».
  - **الاستثناء** (`exception_of` · `exception`): «…إلا في موضعٍ واحد/الأكدرية/المشرّكة/ثلاثة أشياء».
  ⛔ **والمرفوضةُ لضجيجها:** «فرع/أصل» في الفرائض **قرابةٌ لا أصول** (الفروع = الأولاد، والأصل = الآباء)،
  و«هذا الأصل» = **أصلُ المسألة الحسابيّ**، و«إلا أن» شرطٌ لا استثناءٌ في الغالب، و«إلا في قول فلان»
  حكايةُ خلافٍ لا استثناء، و«بخلاف» موازنةٌ طرفُها الآخر مفهومٌ لا مسألة، و«ضابط» عنوانٌ أو ردّ.

**حمايةُ نصّ القرآن (أمر المالك: لا تحريف):** المقتطفُ يُقصّ عند أوّل قوس، فلا يدخل الدعاوى نصُّ آيةٍ
قرأه الحاسوبُ من الورق؛ والمحقّقُ يرى ما يلي الجملة من المخزن سياقاً وقت السؤال، ولا يُكتب ذلك في شيء.

تشغيل:
  python -m fiqhlab_factory.edges_harvest harvest <pack> [<src-slug> …]   # حتميّ، بلا شبكة
  python -m fiqhlab_factory.edges_harvest verify <pack> [--limit N]        # يحتاج مفتاح المحقّق
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from .arabic import literal, normalize
from .claims import ROOT, Corpus, load
from .sabab import _loci_by_page
from .trust import TARJIH_WORDS, excerpt_hash, load_store

CANDIDATES = ROOT / "qa" / "edge_candidates.jsonl"
REJECTED = "حافّة محكيّة لم يوافق عليها النموذج الثاني"

# النوعُ ⇐ (نوعُ الدعوى، نوعُ الحافّة). ⛔ لا يُقبل في حافّةٍ محكيّةٍ دعوى من نوعٍ غير نوعها.
KINDS = {"qaida": ("qaida_link", "applies_qaida"), "asl": ("asl_link", "takhrij_on"),
         "exception": ("exception", "exception_of")}
CLAIM_OF_EDGE = {edge: claim for claim, edge in KINDS.values()}

# القياسُ على باب الفرائض (بداية المجتهد 32 مقطعاً ~9.2 ألف كلمة · المغني 274 مقطعاً ~68.5 ألف كلمة):
# (الإصابات في البداية، في المغني، الدقيقُ منها بالعين) — يُعاد قياسُه بـ`measure()` إن تغيّر المخزن.
MEASURED = {
    "qaida:الاصل ان لا/عدم/بقاء/حياته": (3, 3, 6),
    "asl:والاصل في هذا/فيه + قول/ما روي/الاجماع": (0, 5, 5),
    "exception:الا في + موضع/الاكدريه/المشركه/ثلاثه اشياء": (2, 2, 4),
    "⛔ الا في (عامّةً)": (4, 17, 8),
    "⛔ الا ان": (12, 40, None),
    "⛔ فرع (كلمة)": (4, 3, 2),
    "⛔ هذا الاصل (أصل المسألة الحسابيّ)": (0, 8, 0),
    "⛔ بخلاف": (3, 14, None),
    "⛔ ضابط": (0, 3, 0),
    "⛔ يتخرج/تخريج": (1, 1, None),
    "⛔ والقاعدة · ويستثنى": (0, 0, 0),
}

# ── الصيغ (بعد التطبيع: الهمزات والتاء المربوطة والألف المقصورة موحّدة) ─────────────────────
_OPENERS = {
    "qaida": re.compile(r"(?<!\S)(?:لان |[وف])?الاصل (?=(?:ان لا|عدم|بقاء|براءه|حياته|حياه)(?!\S))"),
    "asl": re.compile(r"(?<!\S)[وف]?الاصل (?:في (?:هذا|ذلك|هذه الجمله|هذه المساله|هذا الباب)|فيه) "
                      r"(?=(?:قول|قوله|ما روي|حديث|الاجماع|السنه)(?!\S))"),
    "exception": re.compile(r"(?<!\S)الا في (?=(?:موضع واحد|الا ?كدريه|المشركه|المشتركه|العمريتين"
                            r"|ثلاثه اشياء|\S+ مواضع|\S+ مسايل)(?!\S))"),
}
# حدُّ الجملة: علامةُ وقفٍ أو قوسٌ (⛔ ما بعد القوس نصٌّ مقتبس، وقد يكون آيةً قرأها الحاسوب)
_END = re.compile(r"[*.؟?:()،,]|(?<!\S)ولان(?!\S)")
_BACK = re.compile(r"[*.؟?:()،,]")
MIN_WORDS = {"qaida": 4, "asl": 5, "exception": 8}
MAX_WORDS = 30
BACK_WORDS = 20        # الاستثناءُ يحتاج قاعدتَه قبله: يُرجع إليها إلى حدّ الجملة وبحدٍّ أقصى
# المسائلُ المسمّاة التي يُستثنى بها في الفرائض: اسمُها في الجملة ⇐ مفتاحٌ يُطلب في عنوان المسألة
_NAMED = [("كدري", ["كدري"]), ("مشرك", ["مشترك", "مشرك"]), ("مشترك", ["مشترك", "مشرك"]),
          ("عمري", ["عمري", "غراوين"])]
_DALIL_KIND = [("quran", ["قول الله", "قوله تعالي", "قوله سبحانه"]),
               ("hadith", ["ما روي", "حديث", "النبي", "رسول الله", "السنه"]),
               ("ijma", ["الاجماع"])]

PROMPTS = {
    "qaida": """أنت مدقّق مستقل. أمامك مقتطف حرفيّ من كتاب «{title}»:
«{excerpt}»
وما يليه في الكتاب (سياقٌ لا دعوى): «{context}»
المسألة: {question}
الدعوى: المقتطف ينصّ على **قاعدةٍ أو أصلٍ عامّ** (مثل استصحاب العدم أو البقاء) **بُني عليه الحكم في هذه المسألة بعينها**.
أعد JSON فقط: {{"agree": true أو false, "why": "سبب قصير"}}""",
    "asl": """أنت مدقّق مستقل. أمامك مقتطف حرفيّ من كتاب «{title}»:
«{excerpt}»
وما يليه في الكتاب (سياقٌ لا دعوى): «{context}»
المسألة: {question}
الدعوى: المقتطف يصرّح بأنّ **أصلَ الحكم في هذه المسألة بعينها** هو الدليل المذكور بعده (نوعه: {dalil_ar})، لا أصلُ الكلمة في اللغة ولا أصلُ المسألة الحسابيّ.
أعد JSON فقط: {{"agree": true أو false, "why": "سبب قصير"}}""",
    "exception": """أنت مدقّق مستقل. أمامك مقتطف حرفيّ من كتاب «{title}»:
«{excerpt}»
المسألة ذات الحكم العامّ: {question}
المسألة المستثناة: {target_question}
الدعوى: المقتطف يصرّح بأنّ **المسألةَ المستثناة مستثناةٌ من الحكم العامّ في المسألة الأولى** — لا أنّها قولٌ مخالف ولا مسألةٌ أخرى.
أعد JSON فقط: {{"agree": true أو false, "why": "سبب قصير"}}""",
}
DALIL_AR = {"quran": "آية", "hadith": "حديث أو أثر", "ijma": "إجماع", "other": "دليل"}


# ── الحصاد الحتميّ ────────────────────────────────────────────────────────────────────────

def sentences(kind: str, text: str) -> list[tuple[int, int, str]]:
    """جملُ الصيغة في نصٍّ مطبَّع: (البدء، النهاية، الجملة) — حرفيّةٌ منه وتُقصّ عند حدّها.

    الاستثناءُ وحده يُرجَع فيه إلى أوّل جملته، لأنّ «إلا في كذا» بلا الحكم المستثنى منه لا تدلّ على شيء.
    """
    out = []
    for m in _OPENERS[kind].finditer(text):
        start = m.start()
        if kind == "exception":
            cut = max((x.end() for x in _BACK.finditer(text, 0, start)), default=0)
            back = list(re.finditer(r"\S+", text[cut:start]))[-BACK_WORDS:]
            start = cut + back[0].start() if back else start
        tail = text[start:]
        end = _END.search(tail, m.end() - start)
        s = (tail[:end.start()] if end else tail).strip()
        words = s.split()
        if len(words) < MIN_WORDS[kind]:
            continue
        s = " ".join(words[:MAX_WORDS])
        if s not in text:            # ⛔ المسافاتُ المزدوجة تُفسد الحرفيّة: لا يُقبل إلا ما في المخزن حرفاً
            continue
        if any(w in s for w in TARJIH_WORDS):
            continue                 # لفظُ ترجيحٍ لا يُحمل في نصّ قاعدة (INV-03): يُترك لا يُقصّ
        out.append((start, m.end(), s))
    return out


def dalil_kind(sentence: str) -> str:
    return next((k for k, keys in _DALIL_KIND if any(normalize(x) in sentence for x in keys)), "other")


def _titles(c: Corpus) -> dict[str, str]:
    return {t["owner_ref"]: normalize(t["body"]) for t in c.of("Text")
            if t.get("kind") == "title" and t.get("lang") == "ar"}


def _named_target(c: Corpus, sentence: str, source_id: str, page: int, titles: dict[str, str],
                  pages_of: dict[str, list[int]]) -> str | None:
    """المسألةُ المسمّاة في جملة الاستثناء (الأكدرية · المشرّكة · العمريّتان) من مسائل المصدر نفسه، أقربُها صفحةً."""
    for hit, keys in _NAMED:
        if hit not in sentence.replace(" ", ""):
            continue
        cands = [mid for mid, t in titles.items() if any(k in t for k in keys) and pages_of.get(mid)]
        if cands:
            return min(cands, key=lambda mid: (min(abs(p - page) for p in pages_of[mid]), mid))
    return None


def harvest(pack: str, sources: list[str], kitab: str = "كتاب الفرائض", claims_dir: Path | None = None,
            store: Path | None = None) -> list[dict]:
    """مرشّحو الحوافّ حتميّاً مرتّبين: لكلٍّ نوعُه ومقتطفُه وموضعُه ومسألتُه (أو null) وطرفُ الاستثناء."""
    c = load(claims_dir or ROOT / "claims")
    titles = _titles(c)
    out = []
    for slug in sources:
        source_id = f"src:{slug.replace('_', '-')}"
        by_page = _loci_by_page(c, source_id)
        pages_of: dict[str, list[int]] = {}
        for pg, items in by_page.items():
            for _, mid in items:
                pages_of.setdefault(mid, []).append(pg)
        segs = load_store(source_id, store) if store else load_store(source_id)
        for seg in segs:
            if not seg.get("path") or seg["path"][0] != kitab or seg.get("origin", "author") != "author":
                continue
            text, page = normalize(seg["text"]), seg.get("page")
            for kind in KINDS:
                for pos, _, sent in sentences(kind, text):
                    before = [(text.find(ex), mid) for ex, mid in by_page.get(page, [])
                              if 0 <= text.find(ex) < pos]
                    mid = max(before)[1] if before else None
                    # `excerpt` مطبَّعٌ للمطابقة والمعرّفات، و`shown` نصُّ الطبعة بحروفه وتشكيله للعرض (D-021)
                    row = {"kind": kind, "source_id": source_id, "page": page, "path": seg["path"],
                           "excerpt": sent, "shown": literal(sent, seg["text"]) or sent, "masala_id": mid}
                    if kind == "asl":
                        row["dalil_kind"] = dalil_kind(sent)
                    if kind == "exception":
                        tgt = _named_target(c, sent, source_id, page, titles, pages_of)
                        row["target"] = tgt if tgt != mid else None
                    linked = bool(mid) and (kind != "exception" or bool(row["target"]))
                    row["scope"] = "masala" if linked else "unlinked"
                    out.append(row)
    out.sort(key=lambda r: (r["source_id"], r["page"] or 0, r["kind"], r["excerpt"]))
    return [r for r in out if not r["masala_id"] or r["masala_id"].startswith(f"masala:{pack}.")]


def write_candidates(rows: list[dict], path: Path = CANDIDATES) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


# ── الصفوف ────────────────────────────────────────────────────────────────────────────────

def _h(*parts: str, n: int = 16) -> str:
    return hashlib.sha1("|".join(parts).encode()).hexdigest()[:n]


def edge_rows(r: dict, *, pack: str, vmodel: str, run: str) -> list[dict]:
    """صفوفُ حافّةٍ **وافق عليها المحقّق**: موضعٌ ودعوى (R1) وحافّةٌ محكيّة وكيانُ طرفها. لا يُنادى لغير الموافَق."""
    kind, excerpt, source_id = r["kind"], r["excerpt"], r["source_id"]
    claim_kind, edge_type = KINDS[kind]
    lid = "loc:" + _h(source_id, str(r["page"]), excerpt)
    shown = r.get("shown") or excerpt   # البصمةُ على التطبيع فلا تتغيّر بين الصيغتين
    rows: list[dict] = [{"entity": "Locus", "id": lid, "source_id": source_id, "path": r["path"],
                         "page": r["page"], "excerpt": shown, "excerpt_hash": excerpt_hash(shown)}]
    if kind == "qaida":
        # ⭐ المعرّفُ من نصّ القاعدة لا من موضعها: القاعدةُ نفسُها في موضعين كيانٌ واحد فتلتقي عندها المسائل
        qid = f"qaida:{pack}.{_h(excerpt, n=12)}"
        frm, to, subject, statement = r["masala_id"], qid, qid, "تُطبَّق في المسألة قاعدةٌ نصّ عليها الكتاب"
    elif kind == "asl":
        did = f"dalil:{pack}.{_h(source_id, str(r['page']), excerpt, n=12)}"
        frm, to, subject = r["masala_id"], did, did
        statement = f"أصلُ الحكم في المسألة: {DALIL_AR[r.get('dalil_kind', 'other')]}"
    else:
        frm, to, subject, statement = r["target"], r["masala_id"], r["target"], "مسألةٌ مستثناةٌ من حكمٍ عامّ"
    cid = "claim:" + _h(lid, edge_type, frm, to)
    rows.append({"entity": "Claim", "id": cid, "kind": claim_kind, "subject_ref": subject, "statement": statement,
                 "locus_ids": [lid], "extractor": {"model": "harvest", "version": "edges.v1", "run": run},
                 "verifier": {"models": [vmodel], "agree": True}, "trust": "R1", "status": "active"})
    if kind == "qaida":
        key = f"text:qaida.{to.split(':', 1)[1]}"
        rows.append({"entity": "Text", "id": f"{key}.ar", "key": key, "owner_ref": to, "kind": "qaida",
                     "lang": "ar", "level": "student", "body": shown, "provenance": "machine+verified",
                     "source_lang": "ar"})
        rows.append({"entity": "Qaida", "id": to, "kind": "fiqhiyya", "text_key": key, "claims": [cid]})
    elif kind == "asl":
        # ⛔ `ref` موضعُ الدليل في الكتاب لا معرّفُ آيةٍ مخترع: المقتطفُ قُصّ قبل النصّ المقتبس عمداً
        rows.append({"entity": "Dalil", "id": to, "kind": r.get("dalil_kind", "other"),
                     "ref": f"{source_id}#p{r['page']}", "text_locus": lid})
    rows.append({"entity": "Edge", "from": frm, "to": to, "type": edge_type, "claims": [cid], "origin": "claim"})
    return rows


def _merge(old: list[dict], new: list[dict]) -> list[dict]:
    """يُلحق بلا تكرار؛ والقاعدةُ المكرّرة تضمّ دعاواها بدل أن تتصادم (معرّفٌ واحدٌ بمضمونين عطب)."""
    out: dict[str, dict] = {}
    for x in old + new:
        k = x.get("id") or f"edge:{x['from']}>{x['type']}>{x['to']}"
        if k in out and x["entity"] in ("Qaida", "Edge"):
            out[k]["claims"] = sorted(set(out[k]["claims"]) | set(x["claims"]))
        else:
            out.setdefault(k, x)
    return list(out.values())


# ── التحقّق (يحتاج مفتاح المحقّق) ─────────────────────────────────────────────────────────

def _context(r: dict, store: Path | None, n: int = 40) -> str:
    """ما يلي المقتطف في المخزن: يراه المحقّق ولا يُكتب في شيء (قد يكون آيةً بقراءة الحاسوب)."""
    try:
        segs = load_store(r["source_id"], store) if store else load_store(r["source_id"])
    except (OSError, ValueError):
        return ""
    for seg in segs:
        if seg.get("page") != r["page"]:
            continue
        text = normalize(seg.get("text", ""))
        i = text.find(r["excerpt"])
        if i >= 0:
            return " ".join(text[i + len(r["excerpt"]):].split()[:n])
    return ""


def verify(pack: str, limit: int = 40, candidates: Path = CANDIDATES, root: Path = ROOT, ver=None,
           store: Path | None = None) -> dict:
    """يعرض المرشّحين المربوطين على المحقّق؛ الموافَقُ يُكتب دعوى وحافّة، والمرفوضُ إلى الطابور."""
    from .extract import append
    if ver is None:
        from .llm import VERIFIER, Client
        ver = Client(VERIFIER)
    c = load(root / "claims")
    titles = {s["id"]: s["title"] for s in c.of("Source")}
    questions = {t["owner_ref"]: t["body"] for t in c.of("Text") if t.get("kind") == "question" and t["lang"] == "ar"}
    # الحسمُ بالموضع لا بالنصّ وحده: القاعدةُ نفسُها في صفحتين حافّتان لمسألتين
    have = {(loc["source_id"], loc.get("page"), normalize(loc["excerpt"])) for e in c.of("Edge")
            if e.get("origin") != "computed" for k in e.get("claims", [])
            for loc in (c.entities.get(i) for i in c.entities.get(k, {}).get("locus_ids", [])) if loc}
    queue = root / "qa" / "review_queue.jsonl"
    judged = {(r.get("source_id"), r.get("page"), r.get("excerpt")) for r in (json.loads(ln) for ln in queue.read_text(encoding="utf-8").splitlines()
                                         if ln.strip()) if r.get("why") == REJECTED} if queue.exists() else set()
    new: list[dict] = []
    stats = {"asked": 0, "accepted": 0, "rejected": 0, "skipped": 0}
    todo = [json.loads(ln) for ln in candidates.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if candidates.exists() else []
    for r in todo:
        mid = r.get("masala_id")
        # ما سبق حسمُه لا يُعاد (لا نداءَ مكرّرٌ على الحال نفسها)، ولا حافّةَ بلا طرفين قائمين
        ends = [mid] + ([r.get("target")] if r["kind"] == "exception" else [])
        at = (r["source_id"], r["page"], r["excerpt"])
        if r.get("scope") != "masala" or at in have or at in judged \
                or any(not e or e not in c.entities for e in ends):
            stats["skipped"] += 1
            continue
        if stats["asked"] >= limit:
            break
        stats["asked"] += 1
        prompt = PROMPTS[r["kind"]].format(
            title=titles.get(r["source_id"], r["source_id"]), excerpt=r["excerpt"], context=_context(r, store),
            question=questions.get(mid, mid), target_question=questions.get(r.get("target") or "", r.get("target")),
            dalil_ar=DALIL_AR[r.get("dalil_kind", "other")])
        verdict, vmodel = ver.ask(prompt, tag=f"edge:{r['kind']}:{mid}")
        v = verdict if isinstance(verdict, dict) else {}
        if v.get("agree") is not True:
            stats["rejected"] += 1
            append(queue, {"why": REJECTED, "kind": r["kind"], "masala": mid, "target": r.get("target"),
                           "source_id": r["source_id"], "page": r["page"], "excerpt": r["excerpt"],
                           "verifier": v, "model": vmodel})
            judged.add(at)
            continue
        stats["accepted"] += 1
        have.add(at)
        slug = r["source_id"].split(":", 1)[1].replace("-", "_")
        new.extend(edge_rows(r, pack=pack, vmodel=vmodel, run=f"edges.{slug}"))
    if new:
        # ملفٌّ واحدٌ للباب لا لكلّ مصدر: القاعدةُ نفسُها من كتابين كيانٌ واحدٌ بدعاويهما، لا معرّفٌ بمضمونين
        f = root / "claims" / pack / "edges.jsonl"
        old = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()] if f.exists() else []
        f.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in _merge(old, new)), encoding="utf-8")
    return stats


# ── حارس الإصدار ──────────────────────────────────────────────────────────────────────────

def _good(c: Corpus, claim_ids: list[str], kind: str | None = None) -> list[dict]:
    good = [c.entities[k] for k in claim_ids if k in c.entities and c.types.get(k) == "Claim"]
    return [k for k in good if k.get("status") == "active" and (k.get("verifier") or {}).get("agree")
            and k.get("locus_ids") and (kind is None or k.get("kind") == kind)]


def unverified_edges(c: Corpus) -> list[str]:
    """⛔ حارسُ الإصدار: لا حافّةَ محكيّة ولا قاعدةَ بلا دعوى **من نوعها** نشطةٍ وافق عليها محقّقٌ ومواضعُها قائمة.

    ‏`edges.guard` يرفض المحكيّةَ **بلا** دعوى؛ وهذا يرفضها **بدعوى لم تُتحقَّق** أو بدعوى من غير نوعها
    (دعوى نسبةِ قولٍ لا تشهد لقاعدة)."""
    errs = []
    for e in c.of("Edge"):
        if e.get("origin") == "computed":
            continue
        if not _good(c, e.get("claims", []), CLAIM_OF_EDGE.get(e.get("type"))):
            errs.append(f"edge {e['from']}>{e['type']}>{e['to']}: حافّةٌ محكيّةٌ بلا دعوى متحقَّقةٍ من نوعها لا تُشحن")
    for q in c.of("Qaida"):
        if not _good(c, q.get("claims", []), "qaida_link"):
            errs.append(f"{q['id']}: قاعدةٌ بلا دعوى متحقَّقة لا تُشحن")
    return errs


def summary(rows: list[dict]) -> dict:
    out: dict[str, dict] = {}
    for r in rows:
        s = out.setdefault(r["kind"], {"all": 0, "masala": 0, "unlinked": 0})
        s["all"] += 1
        s[r["scope"]] += 1
    return out


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("harvest", "verify"):
        print(__doc__)
        return 2
    cmd, pack = argv[0], argv[1]
    if cmd == "harvest":
        sources = argv[2:] or ["bidayat-al-mujtahid", "al-mughni"]
        rows = harvest(pack, sources)
        write_candidates(rows)
        by = summary(rows)
        print(f"✓ مرشّحو الحوافّ المحكيّة: {len(rows)} ⇐ {CANDIDATES.relative_to(ROOT)}")
        for k in KINDS:
            s = by.get(k, {"all": 0, "masala": 0, "unlinked": 0})
            print(f"  - {k}: {s['all']} — مربوطٌ {s['masala']} · بلا ربط {s['unlinked']}")
        return 0
    limit = int(argv[argv.index("--limit") + 1]) if "--limit" in argv else 40
    stats = verify(pack, limit=limit)
    print(f"✓ تحقّقُ الحوافّ المحكيّة: {stats}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
