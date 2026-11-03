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
  أو بورقةٍ عمياء وثلاثة حكّام حين لا مفتاحَ للمحقّق (سابقة 2026-10-02، والآليةُ في `sabab.py`):
  python -m fiqhlab_factory.edges_harvest export <pack> --out DIR --key KEY [--seed S] [--forged N]
  python -m fiqhlab_factory.edges_harvest apply  <pack> --dir DIR --key KEY [--dry-run]
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from .arabic import literal, normalize
from .claims import ROOT, Corpus, load, in_kitab, pack_kitabs
from . import sabab as _sb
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

def sentence_details(kind: str, text: str) -> list[tuple[int, int, str, dict]]:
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
        # تشخيص سقف الكلمات فقط؛ لا يشهد لاكتمال المعنى أو سلامة ما قبل الصيغة.
        boundary = {"word_limit": MAX_WORDS, "word_limit_truncated": len(words) > MAX_WORDS,
                    "stop": "word_limit" if len(words) > MAX_WORDS else "end_marker" if end else "end_of_segment"}
        out.append((start, m.end(), s, boundary))
    return out


def sentences(kind: str, text: str) -> list[tuple[int, int, str]]:
    """واجهة الحصاد التاريخية؛ التشخيص المنفصل لا يغير المقتطف ولا موضعه."""
    return [(start, end, sent) for start, end, sent, _ in sentence_details(kind, text)]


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


def harvest(pack: str, sources: list[str], kitab=None, claims_dir: Path | None = None,
            store: Path | None = None) -> list[dict]:
    """مرشّحو الحوافّ حتميّاً مرتّبين: لكلٍّ نوعُه ومقتطفُه وموضعُه ومسألتُه (أو null) وطرفُ الاستثناء."""
    c = load(claims_dir or ROOT / "claims")
    if kitab is None:   # D-177: كتبُ الحزمة من مواضعها
        kitab = pack_kitabs(c, pack) or {"كتاب الفرائض"}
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
            if not in_kitab(seg, kitab) or seg.get("origin", "author") != "author":
                continue
            text, page = normalize(seg["text"]), seg.get("page")
            for kind in KINDS:
                for pos, _, sent, boundary in sentence_details(kind, text):
                    before = [(text.find(ex), mid) for ex, mid in by_page.get(page, [])
                              if 0 <= text.find(ex) < pos]
                    mid = max(before)[1] if before else None
                    # `excerpt` مطبَّعٌ للمطابقة والمعرّفات، و`shown` نصُّ الطبعة بحروفه وتشكيله للعرض (D-021)
                    row = {"kind": kind, "source_id": source_id, "page": page, "path": seg["path"],
                           "excerpt": sent, "shown": literal(sent, seg["text"]) or sent, "masala_id": mid,
                           "harvest_boundary": boundary}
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


def write_candidates(rows: list[dict], path: Path = CANDIDATES, pack: str | None = None) -> None:
    """بلا `pack`: يكتب الصفوف كما هي (الاختبارات)؛ وبه: يُبقي مرشّحي الحزم الأخرى في الملفّ (D-177)."""
    if pack:
        from .claims import write_pack_candidates
        write_pack_candidates(rows, path, pack)
        return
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


def _askable(r: dict, c: Corpus, have: set) -> bool:
    """أيُعرض المرشّحُ على المحقّق؟ — مربوطٌ بطرفين قائمين ولم تُكتب حافّتُه في موضعه."""
    ends = [r.get("masala_id")] + ([r.get("target")] if r["kind"] == "exception" else [])
    return r.get("scope") == "masala" and (r["source_id"], r["page"], r["excerpt"]) not in have \
        and all(e and e in c.entities for e in ends)


def _have(c: Corpus) -> set:
    # الحسمُ بالموضع لا بالنصّ وحده: القاعدةُ نفسُها في صفحتين حافّتان لمسألتين
    return {(loc["source_id"], loc.get("page"), normalize(loc["excerpt"])) for e in c.of("Edge")
            if e.get("origin") != "computed" for k in e.get("claims", [])
            for loc in (c.entities.get(i) for i in c.entities.get(k, {}).get("locus_ids", [])) if loc}


def verify(pack: str, limit: int = 40, candidates: Path = CANDIDATES, root: Path = ROOT, ver=None,
           store: Path | None = None, decide=None) -> dict:
    """يعرض المرشّحين المربوطين على المحقّق؛ الموافَقُ يُكتب دعوى وحافّة، والمرفوضُ إلى الطابور.

    ‏`decide(r) -> (ok, verdict, model) | None` يحلّ محلّ المحقّق حين يأتي الحكمُ من ورقةٍ عمياء
    (`apply_sheet`) — **والمسارُ نفسُه** يكتب ويُرسل إلى الطابور؛ وما أعاد له `None` لا يُمسّ."""
    from .extract import append
    if ver is None and decide is None:
        from .llm import VERIFIER, Client, VERIFIER_FALLBACK
        ver = Client(VERIFIER, fallback=VERIFIER_FALLBACK)
    c = load(root / "claims")
    titles = {s["id"]: s["title"] for s in c.of("Source")}
    questions = {t["owner_ref"]: t["body"] for t in c.of("Text") if t.get("kind") == "question" and t["lang"] == "ar"}
    have = _have(c)
    queue = root / "qa" / "review_queue.jsonl"
    judged = {(r.get("source_id"), r.get("page"), r.get("excerpt")) for r in _sb._queued(queue)
              if r.get("why") == REJECTED}
    new: list[dict] = []
    stats = {"asked": 0, "accepted": 0, "rejected": 0, "skipped": 0}
    todo = [json.loads(ln) for ln in candidates.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if candidates.exists() else []
    lifted: set = set()
    for r in todo:
        mid = r.get("masala_id")
        at = (r["source_id"], r["page"], r["excerpt"])
        # ما سبق حسمُه لا يُعاد (لا نداءَ مكرّرٌ على الحال نفسها)، ولا حافّةَ بلا طرفين قائمين
        if not _askable(r, c, have) or (at in judged and decide is None):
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
            prompt = PROMPTS[r["kind"]].format(
                title=titles.get(r["source_id"], r["source_id"]), excerpt=r["excerpt"], context=_context(r, store),
                question=questions.get(mid, mid), target_question=questions.get(r.get("target") or "", r.get("target")),
                dalil_ar=DALIL_AR[r.get("dalil_kind", "other")])
            verdict, vmodel = ver.ask(prompt, tag=f"edge:{r['kind']}:{mid}")
            v = verdict if isinstance(verdict, dict) else {}
            ok = v.get("agree") is True
        if not ok:
            stats["rejected"] += 1
            if at not in judged:
                append(queue, {"why": REJECTED, "kind": r["kind"], "masala": mid, "target": r.get("target"),
                               "source_id": r["source_id"], "page": r["page"], "excerpt": r["excerpt"],
                               "verifier": v, "model": vmodel})
                judged.add(at)
            continue
        stats["accepted"] += 1
        have.add(at)
        if at in judged:
            lifted.add(at)
        slug = r["source_id"].split(":", 1)[1].replace("-", "_")
        new.extend(edge_rows(r, pack=pack, vmodel=vmodel, run=f"edges.{slug}"))
    if new:
        # ملفٌّ واحدٌ للباب لا لكلّ مصدر: القاعدةُ نفسُها من كتابين كيانٌ واحدٌ بدعاويهما، لا معرّفٌ بمضمونين
        f = root / "claims" / pack / "edges.jsonl"
        old = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()] if f.exists() else []
        f.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in _merge(old, new)), encoding="utf-8")
    if lifted:
        _sb._unqueue(queue, REJECTED, lambda q: (q.get("source_id"), q.get("page"), q.get("excerpt")) in lifted)
    return stats


# ── الورقةُ العمياء (الآليةُ العامّة في `sabab.py`) ───────────────────────────────────────

REL_AR = {"qaida": "قاعدة بُني عليها الحكم", "asl": "أصلُ الحكم (دليله)", "exception": "استثناء"}
FLIP_DALIL = {"quran": "ijma", "hadith": "ijma", "ijma": "quran", "other": "ijma"}
EDGE_BRIEF = """# تعليمات الحَكَم الأعمى — ورقة «حوافّ الخريطة» ({date})
اقرأ `batch_01.json` وهذا الملفّ **وحدهما** — لا تقرأ أيَّ ملفٍّ آخر في المستودع.
لكلّ بندٍ دعوى واحدة في `claim` عن علاقةٍ (`relation`) ينصّ عليها المقتطف (`excerpt`) في المسألة (`question`)،
والصفحةُ كاملةً في `context` (نصٌّ مقروءٌ آلياً من الطبعة، فيه أخطاءُ قراءة؛ وقد يُقصّ المقتطفُ قبل نصٍّ مقتبسٍ يليه في الصفحة). **أركانُ القبول ثلاثة، وكلُّها شرط:**
1. **المقتطف في هذه الصفحة:** موجودٌ حرفياً في `context` (مع تسامحٍ في أخطاء القراءة الآلية وفي الهمزات والتشكيل). مقتطفٌ ليس في الصفحة ⇒ ردّ، **ولو صدقت الدعوى في صفحةٍ أخرى**.
2. **في هذه المسألة بعينها:** سياقُ الصفحة حول المقتطف يدلّ على أنّه في مسألة `question` نفسها (وفي الاستثناء: الحكمُ العامّ في `question` والمستثنى `target_question`).
3. **العلاقةُ كما تقولها الدعوى بنوعها واتّجاهها:**
   - **قاعدة:** المقتطف ينصّ على قاعدةٍ أو أصلٍ عامّ (استصحابُ العدم أو البقاء، «الأصلُ أن لا…») بُني عليه الحكم. حكايةُ قولٍ أو حكمٍ جزئيّ ليست قاعدة ⇒ ردّ.
   - **أصلُ الحكم:** المقتطف يصرّح بأنّ أصل الحكم هو الدليل الذي يليه في الصفحة، **ونوعُ الدليل المذكور في الدعوى صحيح** (آية · حديث أو أثر · إجماع). آيةٌ وُصفت إجماعاً ⇒ ردّ.
   - **استثناء:** المقتطف يصرّح بأنّ مسألة `target_question` مستثناةٌ من الحكم العامّ في مسألة `question`، **بهذا الاتّجاه**؛ فإن كانت الأولى هي المستثناة من الثانية ⇒ ردّ.
- `accept` إن ثبتت الثلاثة؛ `reject` إن سقط واحدٌ منها؛ `abstain` فقط إن تعذّر الجزمُ حقاً بعد التحقّق (والتوقّفُ لا يُقبل به بند).
- في الورقة بنودٌ **مزوّرةٌ عمداً** (نوعٌ أو اتّجاهٌ مقلوب · مقتطفٌ من مسألةٍ أو صفحةٍ أخرى · مقتطفٌ لا يصرّح بعلاقة)، ولا يُطبَّق شيءٌ إن مرّ منها ما يزيد على 15٪ عند أيّ حَكَم.
- اكتب حكمك في هذا المجلّد باسم `judge_<حرفك>.json` (مثلاً `judge_A.json`): قائمة JSON بعدد البنود، كلُّ عنصرٍ `{{"id": "s001", "verdict": "accept|reject|abstain", "why": "سببٌ قصيرٌ بالعربية"}}`. احكم في **كلّ** البنود؛ بندٌ بلا حكمٍ يُسقط ورقتك كلَّها.
"""


def edge_ident(r: dict) -> str:
    return _sb.ident([r["kind"], r["source_id"], r["page"], r["excerpt"], r.get("masala_id"), r.get("target"),
                      r.get("dalil_kind")])


def pending(pack: str, candidates: Path = CANDIDATES, root: Path = ROOT) -> list[dict]:
    """ما كان `verify` سيسأل عنه — ومعه ما ردّه محقّقٌ سابقٌ إلى الطابور (يحسمه الحكّام حسمَ ثالث)."""
    c = load(root / "claims")
    have = _have(c)
    todo = [json.loads(ln) for ln in candidates.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if candidates.exists() else []
    return [r for r in todo if _askable(r, c, have) and r["masala_id"].startswith(f"masala:{pack}.")]


def _claim(kind: str, dalil: str | None) -> str:
    if kind == "qaida":
        return "المقتطف ينصّ على قاعدةٍ أو أصلٍ عامّ (كاستصحاب العدم أو البقاء) بُني عليه الحكم في هذه المسألة بعينها"
    if kind == "asl":
        return (f"المقتطف يصرّح بأنّ أصلَ الحكم في هذه المسألة بعينها هو الدليلُ المذكور بعده، ونوعُه: "
                f"{DALIL_AR[dalil or 'other']} — لا أصلُ الكلمة في اللغة ولا أصلُ المسألة الحسابيّ")
    return "المقتطف يصرّح بأنّ مسألةَ `target_question` مستثناةٌ من الحكم العامّ في مسألة `question` — لا أنّها قولٌ مخالف"


def export_sheet(pack: str, out: Path, key_path: Path, *, root: Path = ROOT, candidates: Path = CANDIDATES,
                 store: Path | None = None, seed: int = 2210, forged: int = 12) -> dict:
    """ورقةُ الحوافّ العمياء: المرشّحاتُ المنتظرة + مزوّراتٌ حتميّةٌ من ثلاثة أنواع بالتناوب."""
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
            ctx_cache[(sid, page)] = _sb.page_context(sid, page, store)
        return ctx_cache[(sid, page)]

    def shown(kind, sid, page, mid, excerpt, dalil=None, target=None):
        x = {"title": titles.get(sid, sid), "page": page, "relation": REL_AR[kind],
             "question": questions.get(mid, mid)}
        if kind == "exception":
            x["target_question"] = questions.get(target, target)
        x.update({"excerpt": excerpt, "claim": _claim(kind, dalil), "context": ctx(sid, page)})
        return x

    def of(r, **over):
        r = dict(r, **over)
        return shown(r["kind"], r["source_id"], r["page"], r["masala_id"], r.get("shown") or r["excerpt"],
                     r.get("dalil_kind"), r.get("target"))

    real_ids = {edge_ident(r) for r in real}
    real_mids = {r["masala_id"] for r in real}
    items = [("real", edge_ident(r), of(r)) for r in real]
    # ١) نوعٌ أو اتّجاهٌ مقلوب: أصلٌ بنوع دليلٍ غيرِ نوعه · استثناءٌ معكوس · قاعدةٌ تُدّعى إجماعاً
    linked = sorted((r for r in every if r.get("masala_id") in questions and r.get("scope") == "masala"),
                    key=lambda r: (edge_ident(r) in real_ids, edge_ident(r)))
    flips = []
    for r in linked:
        if r["kind"] == "asl":
            flips.append(of(r, dalil_kind=FLIP_DALIL[r.get("dalil_kind", "other")]))
        elif r["kind"] == "exception" and r.get("target") in questions:
            flips.append(of(r, masala_id=r["target"], target=r["masala_id"]))
        elif r["kind"] == "qaida" and "اجماع" not in r["excerpt"]:
            flips.append(of(r, kind="asl", dalil_kind="ijma"))
    rnd.shuffle(flips)
    # ٢) مقتطفٌ من مسألةٍ أخرى: نصُّ قاعدةٍ أو أصلٍ حقيقيٌّ يُنسب إلى مسألةٍ في صفحةٍ ليس فيها
    sids = sorted({r["source_id"] for r in every})
    loci = [x for x in _sb.qawl_loci(c, sids, pack) if x[2] in questions and ctx(x[0], x[1])]
    donors = sorted((r for r in every if r["kind"] in ("qaida", "asl")), key=lambda r: (r["kind"] != "qaida", edge_ident(r)))
    strays, turn = [], 0
    targets = sorted({(s, p, m) for s, p, m, _ in loci if m not in real_mids})
    rnd.shuffle(targets)
    for s, p, m in targets:
        pool = [r for r in donors if r.get("masala_id") != m and r["excerpt"] not in normalize(ctx(s, p))]
        if pool:
            r = pool[turn % len(pool)]
            turn += 1
            strays.append(of(r, source_id=s, page=p, masala_id=m))
    # ٣) مقتطفٌ لا يصرّح بعلاقة: قولٌ مستخرجٌ من الصفحة نفسها يُدّعى قاعدةً بُني عليها الحكم
    plain = [x for x in loci if x[2] not in real_mids and len(x[3].split()) >= 5
             and not any(w in normalize(x[3]).split() for w in ("الاصل", "الا", "لان", "قاعده", "والاصل"))]
    rnd.shuffle(plain)
    mute = [shown("qaida", s, p, m, ex) for s, p, m, ex in plain]
    made = _sb._round_robin({"type": flips, "other_masala": strays, "no_relation": mute}, forged)
    if len(made) < min(forged, 4):
        raise SystemExit(f"✗ تعذّر بناءُ {forged} مزوّرة (بُني {len(made)}) — لا ورقةَ بلا مسطرة")
    brief = EDGE_BRIEF.format(date=__import__("time").strftime("%Y-%m-%d"))
    res = _sb.write_sheet(out, key_path, items + made, what="edges", pack=pack, seed=seed, brief=brief)
    print(f"✓ ورقةُ الحوافّ العمياء: {res['real']} حقيقيّ + {res['forged']} مزوّرة ⇐ {out}")
    return res


def apply_sheet(pack: str, sheet_dir: Path, key_path: Path, *, root: Path = ROOT, candidates: Path = CANDIDATES,
                threshold: float = _sb.PANEL_THRESHOLD, min_judges: int = _sb.PANEL_MIN,
                dry_run: bool = False) -> dict:
    """يعاير الحكّام، ثم — إن اجتازوا كلُّهم — يكتب المجمَعَ عليه عبر `verify` ويُرسل غيرَه إلى الطابور."""
    rep, report_path = _sb.run_panel(sheet_dir, key_path, "edges", threshold, min_judges)
    if not rep["pass"] or dry_run:
        if rep["pass"]:
            print("✓ (تجربة) " + ", ".join(f"{d['id']}: {'قبول' if d['ok'] else 'طابور'}"
                                           for d in rep["decisions"].values()))
        return _sb.finish_panel(rep, report_path, None, dry_run)
    stats = verify(pack, candidates=candidates, root=root, decide=_sb.panel_decide(rep, edge_ident))
    print(f"✓ طُبّقت ورقةُ الحوافّ: {stats}")
    return _sb.finish_panel(rep, report_path, stats, False)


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
    if len(argv) < 2 or argv[0] not in ("harvest", "verify", "export", "apply"):
        print(__doc__)
        return 2
    cmd, pack = argv[0], argv[1]
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    if cmd == "export":
        export_sheet(pack, Path(opts["--out"]), Path(opts["--key"]), seed=int(opts.get("--seed", 2210)),
                     forged=int(opts.get("--forged", 12)))
        return 0
    if cmd == "apply":
        r = apply_sheet(pack, Path(opts["--dir"]), Path(opts["--key"]), dry_run="--dry-run" in argv)
        return 0 if r["pass"] else 1
    if cmd == "harvest":
        sources = argv[2:] or ["bidayat-al-mujtahid", "al-mughni"]
        rows = harvest(pack, sources)
        write_candidates(rows, pack=pack)
        from .harvest_boundary import print_warning
        print_warning(rows)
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
