"""تعاضدُ المصدرين بورقةٍ عمياء — **غيرُ هادمٍ** (D-118، يخلف `corroborate.run` الذي يخرق INV-08).

**لماذا أداةٌ جديدة:** `corroborate.run` حين يطابق مسألتين **يحذف مسألة المصدر الثاني وينقل أقوالها
بمعرّفاتٍ جديدة** — وقد صارت المعرّفاتُ مقفلةً في `claims/ids.lock` فذلك محوٌ لمعرّفٍ مقفل. ثم إنه
يطابق القولين **برمز الحكم وحده**، و«ثابت/منتفٍ» جوابٌ لصيغة السؤال: قد يتّفق الرمزُ والمعنى متعاكس.

**ما تفعله هذه الأداة:**
- `export`: لكلّ قولٍ R1 فما فوق في «بداية المجتهد» (المصدر أ) يُرشَّح **حتمياً** (`match.score`/`_idf`)
  أقربُ مسائل «المغني» (المصدر ب)، ثم كلُّ قولٍ فيها **بالمذهب نفسه** (وبالقائل نفسه إن كان `other`)
  له دعوى متحقَّقة. كلُّ زوجٍ بندٌ في ورقةٍ عمياء يسأل الحَكَم: «هل القولان حكمٌ واحدٌ للقائل نفسه في
  المسألة نفسها؟» ⇐ `same | different | abstain`. وتُدسّ **مزوّراتٌ ≥ 20٪** جوابُها `different` قطعاً،
  والمفتاحُ خارج مجلّد الدفعات.
- `ingest`: تُصحَّح المزوّراتُ أوّلاً (85٪ بـ`different`؛ المتوقَّفُ فيه والناقصُ ليسا ردّاً)؛ فإن اجتاز
  الحَكَمُ أُضيفت لكلّ زوجٍ حُكم `same` **دعوى جديدة** إلى قول أ مواضعُها مواضعُ قول ب المتحقَّقة، ثم
  تُحسب رتبةُ قول أ بـ`compute_rank` ولا تُخفض. ⛔ لا يُحذف كيانٌ ولا يُغيَّر معرّف، وقول ب كما هو.

**لماذا الاتجاهُ من «بداية المجتهد» إلى «المغني»:** (١) «المغني» كتابُ مذهبٍ حنبليّ في السجلّ
(`madhhab_text`)، فقولُ الحنابلة في البداية يبلغ به R3 وغيرُه R2 — وهذا مثالُ TRUST_MODEL نفسُه
(«كتاب مقارن + كتاب من المذهب»)؛ أمّا العكس فأقوالُ الحنابلة في المغني R3 أصلاً فلا يزيدها شيء.
(٢) البدايةُ أقلُّ أقوالاً (≈150 مقابل ≈500) فالورقةُ محدودةٌ ويُعرض لكلّ قولٍ أوسعُ ترشيح.

⛔ **لا نداءَ نموذجٍ في هذا الملفّ:** الحكمُ لأسطول وكلاءٍ خارجيّ يقرأ الدفعات (D-111).

تشغيل: python -m fiqhlab_factory.corroborate_sheet export <pack> --out DIR --key KEY [--seed S] [--batch N] [--exclude-keys K1,K2] [--a-src SRC] [--b-src SRC]
       python -m fiqhlab_factory.corroborate_sheet export-all <pack> --out DIR --key KEY [--seed S] [--batch N] [--exclude-keys K1,K2] [--max-real N]
       python -m fiqhlab_factory.corroborate_sheet export-bridge <pack> --out DIR --key KEY [--seed S] [--batch N] [--exclude-keys K1,K2] [--b-src SRC …]
       python -m fiqhlab_factory.corroborate_sheet ingest <pack> --dir DIR --key KEY [--dry-run]
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sys
import time
from pathlib import Path

from .adjudicate import DECISIVE, OPPOSITE, SHEET_ARBITER, score_sheet
from .arabic import normalize
from .claims import ROOT, check_id_lock, load, write_lock
from .llm import EXTRACTOR, VERIFIER, model_family
from .match import _idf, score, words
from .trust import RANKS, STORE, compute_rank, good_claims, guard, load_store, verified_loci

A_SRC = "src:bidayat-al-mujtahid"
B_SRC = "src:al-mughni"
TOOL = "cs-v1"
SHORTLIST = 3        # أقربُ ثلاثِ مسائل من المصدر ب لكلّ قول
NEAR = 6             # المرتبةُ بعدها (4…9) تُستعمل أصلاً لمزوّرات القلب فلا تتكرّر مع البنود الحقيقية
MIN_SCORE = 0.2      # دون هذا تشابهٌ عابر: قيس أنّ ما تحته أسئلةٌ متباعدة («ولاء السائبة» ↔ «ميراث العبد»)
FAR_SCORE = 0.03     # مسألتان دون هذا بعيدتان بعداً يُعلم به أنهما ليستا واحدة
CONTEXT = 2400       # سياقُ الصفحة مقتطعاً حول المقتطف
VERDICTS = ("same", "different", "abstain")
ASK = "هل القولان حكمٌ واحدٌ للقائل نفسه في المسألة نفسها؟ أجب same أو different أو abstain."
# ألفاظٌ جامعةٌ لا تعيّن قائلاً: لا يكفي اشتراكُ القائلَين فيها
GENERIC = {normalize(w) for w in ("ابن", "ابو", "ابي", "بن", "اهل", "بعض", "قول", "احد", "الوجهين", "روايه",
                                    "سائر", "جماعه", "العلماء", "علماء", "فقهاء", "الفقهاء", "من", "اصحاب",
                                    "وغيره", "غيره", "عامه", "اكثر", "جل", "ومن", "بعدهم", "المسلمين")}


def _tok(w: str) -> str:
    w = w[1:] if w.startswith("و") and len(w) > 3 else w
    return w[2:] if w.startswith("ال") and len(w) > 4 else w


def holder_tokens(holder: str) -> set[str]:
    return {_tok(w) for w in words(holder or "")} - {_tok(g) for g in GENERIC} - {""}


def same_holder(a: dict, b: dict) -> bool:
    """المذهبُ نفسه، وإن كان `other` فقائلٌ مشترك باسمٍ معيَّن (لا بلفظٍ جامع)."""
    if a.get("madhhab") != b.get("madhhab"):
        return False
    if a.get("madhhab") != "other":
        return True
    return bool(holder_tokens(a.get("holder", "")) & holder_tokens(b.get("holder", "")))


def shared_holder(qa: dict, qb: dict) -> str | None:
    """P-013 (D-306): القائلُ المشترك المسمّى الذي قام عليه ترشيحُ الزوج، لقول أ `other` **مركّب** (علَمان فأكثر):
    أعلامُ أ التي يشترك لفظُها المعيِّن مع قائل ب (‏`same_holder`)، برسمها في قائل أ — ولقولٍ غيرِ مركّبٍ None
    (فالعبارةُ قائلُ أ كلُّه كما كانت). ⛔ وإن كانت أعلامُ أ كلُّها مشتركةً فالقائمةُ كلُّها (لا بعضٌ يُحذف بلا سبب)."""
    from .lint_claims import holder_span, split_holder
    if qa.get("madhhab") != "other" or qb.get("madhhab") != "other":
        return None
    names = split_holder(qa.get("holder", ""))
    if len(names) < 2:
        return None
    theirs = holder_tokens(qb.get("holder", ""))
    mine = [n for n in names if holder_tokens(n) & theirs]
    if not mine or len(mine) == len(names):
        return None
    spans = [holder_span(qa["holder"], n) for n in mine]
    return "، ".join(s or n for s, n in zip(spans, mine))


def _sources_of(c, q: dict) -> set[str]:
    return {c.entities[li]["source_id"] for k in q.get("claims", []) if k in c.entities
            for li in c.entities[k].get("locus_ids", []) if li in c.entities}


def _text(c, key: str) -> str:
    return (c.entities.get(f"{key}.ar") or {}).get("body", "")


def _context(corpus, store: Path) -> dict:
    from .audit_visual import _arabic
    ok = verified_loci(corpus, store)
    pages: dict[str, dict[int, list[str]]] = {}
    for sid in {loc["source_id"] for loc in corpus.of("Locus")}:
        by_page: dict[int, list[str]] = {}
        for seg in load_store(sid, store):
            by_page.setdefault(seg.get("page"), []).append(seg["text"])
        pages[sid] = by_page
    # «سبب/شرط/مانع» لا مصطلحَ لها في المدوّنة بعد، فلا يُعرض رمزُها وحده
    ar = {"SABAB": "سبب", "SHART": "شرط", "MANI": "مانع"}
    ar |= {t["id"].rsplit(".", 1)[1].upper(): t["ar"] for t in corpus.of("Term") if t["id"].startswith("term:hukm.")}
    mad = {t["id"].rsplit(".", 1)[1]: t["ar"] for t in corpus.of("Term") if t["id"].startswith("term:madhhab.")}
    return {"c": corpus, "ok": ok, "pages": pages, "hukm_ar": ar, "madhhab_ar": mad, "ar": _arabic(corpus)}


def _window(segments: list[str], excerpt: str) -> str:
    """سياقُ المقتطف من صفحته مقتطعاً حوله (لا الصفحة كلّها)."""
    needle = normalize(excerpt)
    for seg in segments:
        n = normalize(seg)
        at = n.find(needle)
        if at < 0:
            continue
        if len(seg) <= CONTEXT:
            return seg
        mid = int((at + len(needle) / 2) / max(len(n), 1) * len(seg))
        lo = max(0, min(mid - CONTEXT // 2, len(seg) - CONTEXT))
        return ("…" if lo else "") + seg[lo:lo + CONTEXT] + ("…" if lo + CONTEXT < len(seg) else "")
    return "\n".join(segments)[:CONTEXT]


def _side(ctx: dict, q: dict, hukm: str | None = None) -> dict | None:
    """ما يُعرض عن قولٍ واحد: كتابُه وسؤالُ مسألته وقائلُه وحكمُه بقيوده ومقتطفُه وسياقُه."""
    from .audit_visual import say_expr
    c = ctx["c"]
    good = good_claims(c, q, ctx["ok"])
    if not good:
        return None
    loc = c.entities[good[0]["locus_ids"][0]]
    src = c.entities.get(loc["source_id"], {})
    masala = c.entities.get(q.get("masala_id", ""), {})
    code = hukm or (q.get("ruling") or {}).get("hukm", "")
    who = ctx["madhhab_ar"].get(q.get("madhhab", ""), q.get("madhhab", ""))
    if q.get("holder"):
        who = f"{who} — {q['holder']}" if q.get("madhhab") != "other" else q["holder"]
    ar = ctx["ar"]
    # ⛔ زوجُ الحدّ (P-012 المرحلة 2): الشطرُ الثاني يُعرض مع الأوّل بمقتطفه وسياقه — والقائلُ فيه غالباً
    from .trust import _is_corroboration   # مواضعُ التعاضد شواهدُ مستقلّة: أوّلُها وحده كما كان
    loci = [c.entities[li] for li in good[0]["locus_ids"] if li in c.entities][:1 if _is_corroboration(good[0]) else 2]
    excerpt = " ⟨ثم في أوّل الصفحة التالية⟩ ".join(lo["excerpt"] for lo in loci)
    context = "\n…\n".join(_window(ctx["pages"].get(lo["source_id"], {}).get(lo.get("page"), []), lo["excerpt"])
                            for lo in loci)
    value = (q.get("ruling") or {}).get("value")
    return {"title": src.get("title", ""), "question": _text(c, masala.get("question_key", "")),
            "who": who, "hukm": f"{ctx['hukm_ar'].get(code, code)} ({code})"
            + (f"، وجوابُه: «{ar.get('val', {}).get((value['var'], value['value']), value['value'])}»"
               if isinstance(value, dict) and hukm is None else ""),
            "conditions": say_expr((q.get("ruling") or {}).get("conditions"), ar) or "بلا قيد",
            "excerpt": excerpt, "context": context}


def _eligible(c, ok, src: str, strict_trust: bool) -> list[dict]:
    """أقوالُ مصدرٍ واحد لها دعوى متحقَّقة وليست مختلَفاً فيها (وR1 فما فوق لقول أ)."""
    out = []
    for q in c.of("Qawl"):
        if _sources_of(c, q) != {src} or (strict_trust and q.get("trust", "R0") == "R0"):
            continue
        if any(c.entities[k]["status"] == "disputed" for k in q["claims"] if k in c.entities):
            continue
        if good_claims(c, q, ok):
            out.append(q)
    return sorted(out, key=lambda q: q["id"])


def candidates(c, ok, a_src: str = A_SRC, b_src: str = B_SRC) -> dict:
    """الترشيحُ الحتميّ: لكلّ قول أ ترتيبُ مسائل ب بالتشابه، ثم أقوالُها بالمذهب (والقائل) نفسه.

    ويُجمع معه ما تُبنى منه المزوّرات، ولا يتقاطع مع البنود الحقيقية أبداً:
    `near` (المرتبة بعد الترشيح) و`far` (مسائل بعيدة) و`other` (مسألةٌ مرشَّحة بقائلٍ من مذهبٍ آخر).
    """
    A = _eligible(c, ok, a_src, strict_trust=True)
    B = _eligible(c, ok, b_src, strict_trust=True)
    b_by_masala: dict[str, list[dict]] = {}
    for q in B:
        b_by_masala.setdefault(q["masala_id"], []).append(q)
    masail = sorted(b_by_masala)

    def qtext(mid: str) -> str:
        m = c.entities.get(mid, {})
        return _text(c, m.get("question_key", "")) + " " + _text(c, m.get("title_key", ""))

    idf = _idf([{"text": qtext(m)} for m in masail])
    bw = {m: words(qtext(m)) for m in masail}
    out: dict[str, list[tuple[str, str, float]]] = {"real": [], "near": [], "far": [], "other": []}
    for a in A:
        qw = words(qtext(a["masala_id"]))
        ranked = sorted(((score(qw, bw[m], idf), m) for m in masail), key=lambda x: (-x[0], x[1]))
        for rank, (s, m) in enumerate(ranked):
            top = rank < SHORTLIST and s >= MIN_SCORE
            bucket = "real" if top else "near" if rank < SHORTLIST + NEAR else "far" if s < FAR_SCORE else None
            if bucket is None:
                continue
            for b in b_by_masala[m]:
                if same_holder(a, b):
                    out[bucket].append((a["id"], b["id"], round(s, 4)))
                elif top and "other" not in (a["madhhab"], b["madhhab"]):
                    # مذهبان معيَّنان مختلفان: قائلان مختلفان يقيناً (لا «الجمهور» الذي قد يضمّ مالكاً)
                    out["other"].append((a["id"], b["id"], round(s, 4)))
    return out


FAR_KEEP = 200       # D-299: مجمعُ مزوّرات «far» لكلّ زوجِ كتابين يُختصر حتمياً (ملايينُ الأزواج البعيدة لا تلزم)


def _rank_with(c, q: dict, b_src: str, ok: dict) -> str:
    """الرتبةُ التي يبلغها قولٌ وحيدُ المصدر لو عاضده كتابُ `b_src` (حسابُ `trust._rank_before_cap` نفسُه).

    ⛔ D-308: من مصادر دعاواه **المحتسبة** (`good_claims`) وحدها. كانت تُعدّ مصادرُ كلِّ دعاواه ولو تقاعدت: فقولُ
    الشافعيّ الذي تقاعدت دعوى تعاضده من «المهذّب» عُدّ في مذهبه، فوُعد شاهدُ «الشرح الكبير» بـR3 وهو عند `compute_rank`
    R1 (الشرحُ الكبير أسرةُ المغني، `AUTHOR_FAMILY`) — فكُتبت أربعُ دعاوى لا ترفع شيئاً ثم رُدّت قبل الإيداع."""
    from .trust import author_of
    srcs = {c.entities[li]["source_id"] for k in good_claims(c, q, ok) for li in k["locus_ids"]} | {b_src}
    in_madhhab = [s for s in srcs if "madhhab_text" in (c.entities[s].get("role") or [])
                  and c.entities[s].get("madhhab") == q["madhhab"]]
    if in_madhhab and q["madhhab"] != "other":
        return "R3"
    return "R2" if len({author_of(c, s) for s in srcs}) >= 2 else "R1"


def pair_claim(c, ok, qa: dict, qb: dict) -> tuple[str, list[str], list[dict]] | None:
    """دعوى التعاضد التي يكتبها `apply_pairs` لزوج (أ، ب): (معرّفُها، مواضعُها، دعاوى ب المحتسبة) — أو None.
    والمعرّفُ حتميّ (`sha1(مواضع|القول)`)، فدعوى سابقةٌ تقاعدت بالمعرّف نفسه يعرفها `export-all` فلا يعرض زوجها."""
    gb = good_claims(c, qb, ok)
    have = {li for k in qa["claims"] if k in c.entities for li in c.entities[k]["locus_ids"]}
    lids = sorted({li for k in gb for li in k["locus_ids"]} - have)
    if not lids:
        return None
    return "claim:" + hashlib.sha1(f"{'|'.join(lids)}|{qa['id']}".encode()).hexdigest()[:16], lids, gb


def candidates_all(c, ok, pack: str) -> dict:
    """D-299: ترشيحُ `candidates` نفسُه لكلّ قولٍ R1 وحيدِ المصدر في الحزمة، مقابَلاً بمسائل **كلّ كتابٍ آخر**
    في المخزن لمؤلّفٍ آخر (‏`author_of`؛ فالشرحُ الكبير والصفحتان المكمّلتان «المغني» نفسُه، والعدويُّ الخرشيُّ).

    الضماناتُ كلُّها من `candidates`: المذهبُ نفسُه، والقائلُ المعيَّنُ المشترك في `other`، وأقربُ ثلاثِ مسائل
    بتشابه ≥ MIN_SCORE، ومجامعُ المزوّرات لا تتقاطع مع البنود الحقيقية. ويُضاف لكلّ بندٍ حقيقيّ الكتابان
    والرتبةُ التي يبلغها قولُ أ لو قُبل (`gain`) ليُرتَّب ما يرفع إلى R3 أوّلاً.
    """
    from .trust import author_of
    pre = f"qawl:{pack}."
    a_srcs = sorted({next(iter(s)) for q in c.of("Qawl") if q["id"].startswith(pre) and q.get("trust") == "R1"
                     and len(s := _sources_of(c, q)) == 1})
    b_srcs = sorted({loc["source_id"] for loc in c.of("Locus")})
    out: dict[str, list] = {"real": [], "near": [], "far": [], "other": []}
    seen: set[tuple[str, str]] = set()
    for a_src in a_srcs:
        for b_src in b_srcs:
            if b_src == a_src or b_src not in c.entities or author_of(c, a_src) == author_of(c, b_src):
                continue
            got = candidates(c, ok, a_src, b_src)
            for a, b, s in got["real"]:
                qa = c.entities[a]
                if not a.startswith(pre) or qa.get("trust") != "R1" or (a, b) in seen:
                    continue
                gain = _rank_with(c, qa, b_src, ok)
                if RANKS.index(gain) <= RANKS.index("R1"):
                    continue
                seen.add((a, b))
                out["real"].append((a, b, s, a_src, b_src, gain))
            for k in ("near", "other"):
                out[k] += [x for x in got[k] if x[0].startswith(pre)]
            far = [x for x in got["far"] if x[0].startswith(pre)]
            out["far"] += far[::max(1, len(far) // FAR_KEEP)]
    # ⛔ زوجٌ حقيقيٌّ في أيّ ترشيحٍ لا يكون مزوّرةً في ترشيحٍ آخر
    real = {(a, b) for a, b, *_ in out["real"]}
    for k in ("near", "far", "other"):
        out[k] = sorted({x for x in out[k] if (x[0], x[1]) not in real})
    return out


def holder_missing(c, lstore: dict, who: str, lids: list[str]) -> list[str]:
    """أعلامُ `who` التي لا يُثبتها حارسُ القائل (D-134) في صفحة مواضع الدعوى ولا جارتيها: حسابُ `lint_claims.holders`
    نفسُه (صحيحٌ في الصفحة، أو في المجاورة وحدها؛ والغائبُ والملتبسُ بلا قرينةٍ وعطبُ القراءة يُمسكها)."""
    from .lint_claims import _page, _pages, _src, attest, split_holder
    loci = [c.entities[li] for li in lids if li in c.entities]
    if not any(_page(lstore, _src(L), L["page"]).strip() for L in loci):
        return []   # لا نصَّ للورقة في المخزن فلا حكم — كما في الحارس نفسه
    out = []
    for n in split_holder(who):
        if not any(attest(n, _page(lstore, _src(L), L["page"])) == "ok"
                   or attest(n, _pages(lstore, _src(L), L["page"]), fuzzy=False) == "ok" for L in loci):
            out.append(n)
    return out


def export_all(pack: str, out: Path, key_path: Path, batch: int = 20, seed: int = 299, forged_share: float = 0.2,
               base: Path = ROOT, store: Path = STORE, exclude: set[tuple[str, str]] | None = None,
               max_real: int = 0) -> dict:
    """D-299: ورقةُ تعاضدٍ عمياء لأقوال R1 في الحزمة مقابَلةً بكلّ كتابٍ آخر (‏`candidates_all`).

    الصيغةُ والمفتاحُ والمزوّراتُ (≥ 20٪) و`ingest`/`mirror` كما في `export` بلا فرق. وما يرفع إلى R3 أوّلاً، ثم
    بمعرّف القول. `max_real` يقسم المجتمعَ أوراقاً: الورقةُ التالية تُصدَّر بـ`--exclude-keys` مفتاحِ السابقة.
    ويُستثنى زوجٌ دعواه بمعرّفها موجودةٌ (ولو متقاعدة): حُكم فيها من قبل فلا تُعرض لحكمٍ آخر (D-048 · D-287).
    """
    if key_path.resolve().is_relative_to(out.resolve()):
        raise SystemExit("✗ المفتاحُ داخل مجلّد الدفعات فيراه الحَكَم — ضعه خارجه")
    rnd = random.Random(seed)
    c = load(base / "claims")
    if c.errors:
        raise SystemExit("✗ مدوّنة معطوبة:\n" + "\n".join(c.errors[:5]))
    ctx = _context(c, store)
    cands = candidates_all(c, ctx["ok"], pack)
    from .lint_claims import load_store as lint_store
    from .quran_guard import find as quran_find
    lstore = lint_store(store)
    real = []
    # P-013 (D-306): يُقاس حارسُ القائل D-134 على الدعوى التي ستُكتب، قبل العبارة المشتركة وبعدها؛ وما يبقى محجوباً بعدها
    #   لا يُعرض على الحَكَم (يُردّ عند البناء أيّاً كان حكمُه)
    d134 = {"blocked_before": 0, "blocked_after": 0, "freed": [], "compound": 0}
    for a, b, s, a_src, b_src, gain in cands["real"]:
        if (a, b) in (exclude or set()):
            continue
        qa, qb = c.entities[a], c.entities[b]
        pc = pair_claim(c, ctx["ok"], qa, qb)
        if pc is None or pc[0] in c.entities:
            continue
        shared = shared_holder(qa, qb)
        d134["compound"] += bool(shared)
        before = bool(qa.get("holder")) and bool(holder_missing(c, lstore, qa["holder"], pc[1]))
        after = bool(qa.get("holder")) and bool(holder_missing(c, lstore, shared or qa["holder"], pc[1]))
        d134["blocked_before"] += before
        d134["blocked_after"] += after
        if before and not after:
            d134["freed"].append((a, b))
        if after:
            continue
        # INV-14 (D-306): زوجٌ في أحد مقتطفيه لفظٌ قرآنيّ (ولو بقراءةٍ معطوبةٍ دون عتبة الإبدال) لا يُعرض: دعوى التعاضد
        #   تحمل مواضعَ الطرف الآخر بالاتجاهين (`mirror`)، ولا يُقبل نصٌّ قرآنيٌّ محرَّفٌ في دعوى جديدة
        if any(quran_find(c.entities[li]["excerpt"]) for q in (qa, qb) for k in good_claims(c, q, ctx["ok"])
               for li in k["locus_ids"] if li in c.entities):
            d134.setdefault("quran", []).append((a, b))
            continue
        real.append((gain, a, b))
    real.sort(key=lambda x: (-RANKS.index(x[0]), x[1], x[2]))
    if max_real:
        real = real[:max_real]
    if not real:
        raise SystemExit("✗ لا زوجَ جديداً لم يُحكم فيه")
    need = max(20, math.ceil(forged_share / (1 - forged_share) * len(real)))
    forged = _forgeries(c, cands, need, rnd)
    if len(forged) < need:
        raise SystemExit(f"✗ تعذّر بناءُ {need} مزوّرة (بُني {len(forged)}) — لا ورقةَ بلا مسطرة")
    items = [("real", a, b, None) for _, a, b in real] + forged
    rnd.shuffle(items)
    key, files = write_sheet(ctx, items, out, key_path, batch,
                             {"pack": pack, "seed": seed, "tool": TOOL, "a_src": "*", "b_src": "*", "mode": "all"})
    n_real = sum(1 for v in key.values() if v["kind"] == "real")
    n_forged = len(key) - n_real
    gains = {}
    for g, a, b in real:
        gains[g] = gains.get(g, 0) + 1
    print(f"✓ ورقةُ تعاضدٍ عمياء (كلُّ الكتب): {n_real} زوجاً حقيقياً + {n_forged} مزوّرة "
          f"({n_forged / max(len(key), 1):.0%}) في {len(files)} دفعة · الرتبةُ المرجوّة {gains}")
    print(f"✓ حارسُ القائل D-134 على الأزواج الجديدة: يحجب {d134['blocked_before']} بالقائمة كلّها ⇐ "
          f"{d134['blocked_after']} بالقائل المشترك (P-013؛ مركّبٌ {d134['compound']}) — صار صالحاً {len(d134['freed'])}")
    for a, b in d134["freed"]:
        print(f"   {a} ⇐ {b}")
    for a, b in d134.get("quran", []):
        print(f"   ✗ INV-14 (لفظٌ قرآنيّ في مقتطف): {a} ⇐ {b}")
    return {"real": n_real, "forged": n_forged, "batches": files, "gain": gains, "d134": d134,
            "by_kind": {k: sum(1 for v in key.values() if v["kind"] == k) for k in ("real",) + KINDS}}


KINDS = ("flip", "holder", "far")


def _forgeries(c, cands: dict, need: int, rnd: random.Random) -> list[tuple[str, str, str, str | None]]:
    """مزوّراتٌ جوابُها `different` قطعاً، بثلاثة أنواع تتناوب (وما نفد نوعُه أكمله غيرُه):
    - `flip`: زوجٌ من المرتبة القريبة (لا يُعرض حقيقياً) حكماهما **واحدٌ حاسم** (`DECISIVE`)، ويُعرض حكمُ
      قول ب **مقلوباً** — فالحكمان المعروضان متعاكسان في معنىً لا يتبع صيغةَ السؤال.
    - `holder`: مسألةٌ مرشَّحة، وقولُ ب فيها **لمذهبٍ معيَّنٍ آخر** — فالقائلُ غيرُ القائل.
    - `far`: قولان بالمذهب نفسه من مسألتين **بعيدتين** بالتشابه (< FAR_SCORE).
    """
    def hukm(q):
        return (c.entities[q].get("ruling") or {}).get("hukm", "")
    pools = {"flip": [(a, b) for a, b, _ in cands["near"]
                      if hukm(a) == hukm(b) and hukm(a) in DECISIVE and hukm(b) in OPPOSITE],
             "holder": [(a, b) for a, b, _ in cands["other"]],
             "far": [(a, b) for a, b, _ in cands["far"]]}
    for p in pools.values():
        rnd.shuffle(p)
    out, used, turn = [], set(), 0
    while len(out) < need and any(pools.values()):
        kind = next(k for k in (KINDS[(turn + i) % 3] for i in range(3)) if pools[k])
        turn += 1
        a, b = pools[kind].pop()
        if (a, b) in used:
            continue
        used.add((a, b))
        out.append((kind, a, b, OPPOSITE[hukm(b)] if kind == "flip" else None))
    return out


def export_sheet(pack: str, out: Path, key_path: Path, batch: int = 20, seed: int = 101,
                 forged_share: float = 0.2, base: Path = ROOT, store: Path = STORE,
                 a_src: str = A_SRC, b_src: str = B_SRC, exclude: set[tuple[str, str]] | None = None) -> dict:
    """ورقةُ التعاضد العمياء: دفعاتٌ لا يفرّق فيها شيءٌ الحقيقيَّ من المزوَّر، ومفتاحٌ منفصل.
    `exclude`: أزواجُ (أ، ب) حُكم فيها في أوراقٍ سابقة (‏`--exclude-keys`) — لا تُعرض ثانيةً طلباً لحكمٍ آخر (D-048)."""
    if key_path.resolve().is_relative_to(out.resolve()):
        raise SystemExit("✗ المفتاحُ داخل مجلّد الدفعات فيراه الحَكَم — ضعه خارجه")
    rnd = random.Random(seed)
    c = load(base / "claims")
    if c.errors:
        raise SystemExit("✗ مدوّنة معطوبة:\n" + "\n".join(c.errors[:5]))
    ctx = _context(c, store)
    cands = candidates(c, ctx["ok"], a_src, b_src)
    real = [("real", a, b, None) for a, b, _ in cands["real"] if a.startswith(f"qawl:{pack}.")
            and (a, b) not in (exclude or set())]
    if not real:
        raise SystemExit("✗ لا زوجَ جديداً لم يُحكم فيه")
    # ⛔ «≥ 20٪ من الورقة» لا «20٪ من الحقيقيّ»: المزوّرات/(الحقيقيّ+المزوّرات) ≥ forged_share
    need = max(20, math.ceil(forged_share / (1 - forged_share) * len(real)))
    forged = _forgeries(c, {k: [x for x in v if x[0].startswith(f"qawl:{pack}.")] for k, v in cands.items()},
                        need, rnd)
    if len(forged) < need:
        raise SystemExit(f"✗ تعذّر بناءُ {need} مزوّرة (بُني {len(forged)}) — لا ورقةَ بلا مسطرة")
    items = real + forged
    rnd.shuffle(items)
    key, files = write_sheet(ctx, items, out, key_path, batch,
                             {"pack": pack, "seed": seed, "tool": TOOL, "a_src": a_src, "b_src": b_src})
    n_real = sum(1 for v in key.values() if v["kind"] == "real")
    n_forged = len(key) - n_real
    print(f"✓ ورقةُ تعاضدٍ عمياء: {n_real} زوجاً حقيقياً + {n_forged} مزوّرة "
          f"({n_forged / max(len(key), 1):.0%}) في {len(files)} دفعة")
    return {"real": n_real, "forged": n_forged, "batches": files,
            "by_kind": {k: sum(1 for v in key.values() if v["kind"] == k) for k in ("real",) + KINDS}}


def write_sheet(ctx: dict, items: list[tuple[str, str, str, str | None]], out: Path, key_path: Path,
                batch: int, header: dict, extra: dict | None = None) -> tuple[dict, list[str]]:
    """يكتب الدفعاتِ العمياء والمفتاحَ المنفصل بصيغةٍ واحدةٍ يقرؤها `ingest_sheet` (‏`export` و`export-bridge`).
    `items` مخلوطةٌ سلفاً: (النوع، قول أ، قول ب، الحكمُ المقلوبُ أو None). و`extra` حقولٌ في المفتاح بعد `items`."""
    c = ctx["c"]
    out.mkdir(parents=True, exist_ok=True)
    key, sheet = {}, []
    for kind, a, b, flipped in items:
        sa, sb = _side(ctx, c.entities[a]), _side(ctx, c.entities[b], flipped)
        if sa is None or sb is None:
            continue
        cid = f"p{len(sheet) + 1:03d}"
        key[cid] = {"kind": kind, "qawl": a, "a": a, "b": b}
        # ⛔ صياغةٌ واحدةٌ لكلّ البنود: لا حقلَ ولا لفظَ يختصّ به المزوَّر
        sheet.append({"id": cid, "ask": ASK, "a": sa, "b": sb})
    files = []
    for i in range(0, len(sheet), batch):
        f = out / f"batch_{i // batch + 1:02d}.json"
        f.write_text(json.dumps(sheet[i:i + batch], ensure_ascii=False, indent=1), encoding="utf-8")
        files.append(f.name)
    (out / "README.txt").write_text(
        "لكلّ بند: قولٌ من كتابٍ (a) وقولٌ من كتابٍ آخر (b).\n" + ASK + "\n"
        "same: الحكمُ واحدٌ للقائل نفسه في المسألة نفسها (ولو اختلف اللفظ).\n"
        "different: مسألتان مختلفتان، أو قائلان مختلفان، أو حكمان مختلفان.\n"
        "abstain: لا يُقطع فيه.\n"
        "اكتب الأحكام في verdicts_<رقم>.json: [{\"id\": \"p001\", \"verdict\": \"same\", \"why\": \"…\"}]\n",
        encoding="utf-8")
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_text(json.dumps({**header, "items": key, **(extra or {})}, ensure_ascii=False, indent=1),
                        encoding="utf-8")
    return key, files


def key_sha(items: dict) -> str:
    return hashlib.sha256(json.dumps(items, sort_keys=True).encode()).hexdigest()[:16]


def read_verdicts(verdict_dir: Path) -> tuple[dict[str, str], dict[str, str]]:
    verdicts, why = {}, {}
    for f in sorted(verdict_dir.glob("verdicts_*.json")):
        for v in json.loads(f.read_text(encoding="utf-8")):
            got = v.get("verdict")
            verdicts[v["id"]] = got if got in VERDICTS else "abstain"
            why[v["id"]] = str(v.get("why", ""))[:300]
    return verdicts, why


def score_verdicts(key: dict, verdicts: dict[str, str], threshold: float = 0.85) -> dict:
    """تصحيحُ المزوّرات بالمسطرة نفسها التي في التحكيم (`adjudicate.score_sheet`):
    `different` ردٌّ، و`same` قبولٌ، والمتوقَّفُ فيه والغائبُ ليسا ردّاً."""
    mapped = {cid: {"same": "accept", "different": "reject"}.get(v, "abstain") for cid, v in verdicts.items()}
    return score_sheet(key, mapped, threshold)


def _files_of(base: Path, pack: str) -> list[Path]:
    return sorted((base / "claims" / pack).glob("*.jsonl"))


def apply_pairs(pack: str, pairs: list[tuple[str, str, str]], sig: str, base: Path = ROOT,
                store: Path = STORE, model: str = SHEET_ARBITER) -> list[dict]:
    """يضيف لكلّ زوجٍ `same` دعوى جديدة لقول أ بمواضع قول ب المتحقَّقة، ثم يرفع رتبته إن استحقّ.

    ⛔ إلحاقٌ فقط: لا يُحذف كيانٌ ولا يُغيَّر معرّف، وقول ب لا يُمسّ. وإن فسدت المدوّنة أو سقط
    حارسٌ بعد الكتابة رُدّت الملفّات والقفلُ كما كانت.
    """
    claims_dir = base / "claims"
    c = load(claims_dir)
    if c.errors:
        raise SystemExit("✗ مدوّنة معطوبة قبل التعاضد:\n" + "\n".join(c.errors[:5]))
    ok = verified_loci(c, store)
    stamp = time.strftime("%Y-%m-%d")
    new: dict[str, list[dict]] = {}
    done = []
    for a, b, why in pairs:
        qa, qb = c.entities.get(a), c.entities.get(b)
        if c.types.get(a) != "Qawl" or c.types.get(b) != "Qawl":
            continue
        if qa.get("trust", "R0") == "R0" or any(
                c.entities[k]["status"] == "disputed" for k in qa["claims"] if k in c.entities):
            continue
        # ما عند قول أ من مواضع لا يُعاد في دعوى التعاضد: الدعوى شاهدُ المصدر الآخر وحده.
        # والمعرّفُ بطريقة المشروع (`extract`): sha1 للموضع والقول — فالتكرارُ يُنتج المعرّفَ نفسه فيُتخطّى
        pc = pair_claim(c, ok, qa, qb)
        if pc is None:
            continue
        cid, lids, gb = pc
        if cid in c.entities or any(x["id"] == cid for x in new.get(a, [])):
            continue
        models = sorted({m for k in gb for m in (k.get("verifier") or {}).get("models", [])} | {f"arbiter:{model}"})
        # P-013 (D-306): قولٌ `other` مركّبٌ يُعاضَد بالقائل المشترك المسمّى في الموضع الآخر لا بالقائمة كلّها
        who = shared_holder(qa, qb) or qa.get("holder") or qa["madhhab"]
        # ⛔ D-299 (سقفُ D-266): شاهدُ ب استخرجته عائلةٌ موسومةٌ واحدة ⇐ الدعوى تحمل وسمَها، فلا يرفع تعاضدُ
        #    عائلةٍ لنفسها قولاً فوق R1 بدعوى بلا وسم. وشاهدٌ غيرُ موسوم (Gemini) يبقى بلا وسمٍ كما كان.
        fams = {k.get("extractor_family") for k in gb}
        fam = next(iter(fams)) if len(fams) == 1 else None
        new.setdefault(a, []).append({
            "entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": a,
            **({"extractor_family": fam} if fam else {}),
            "statement": f"{who}: {qa['ruling']['hukm']}", "locus_ids": lids,
            "extractor": {"model": "deterministic:corroborate_sheet", "version": TOOL, "run": f"corroborate:{sig}"},
            "verifier": {"models": models, "agree": True}, "trust": "R1", "status": "active",
            "history": [f"{stamp} تعاضدٌ آليّ ({model}): same — {why or 'بلا سبب مكتوب'} — "
                        f"بمواضع {', '.join(k['id'] for k in gb)} من {b} (ورقة {sig})"]})
        done.append({"a": a, "b": b, "claim": cid, "before": qa.get("trust")})
    if not new:
        return []
    files = _files_of(base, pack)
    lock = claims_dir / "ids.lock"
    backup = {f: f.read_text(encoding="utf-8") for f in files}
    lock_before = lock.read_text(encoding="utf-8") if lock.exists() else None

    def restore(why: list[str]):
        for f, text in backup.items():
            f.write_text(text, encoding="utf-8")
        if lock_before is None:
            lock.unlink(missing_ok=True)
        else:
            lock.write_text(lock_before, encoding="utf-8")
        raise SystemExit("✗ التعاضد أفسد المدوّنة فرُدّت كما كانت:\n" + "\n".join(why[:10]))

    for f in files:
        rows = [json.loads(ln) for ln in backup[f].splitlines() if ln.strip()]
        out, changed = [], False
        for r in rows:
            out.append(r)
            if r.get("entity") == "Qawl" and r.get("id") in new:
                r["claims"] = r["claims"] + [x["id"] for x in new[r["id"]]]
                out += new[r["id"]]
                changed = True
        if changed:
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out), encoding="utf-8")
    c2 = load(claims_dir)
    if c2.errors:
        restore(c2.errors)
    # معرّفاتٌ جديدةٌ تُضاف إلى القفل (إلحاقيّ)، ولا يخرج منه شيء
    write_lock(c2, lock)
    ok2 = verified_loci(c2, store)
    want = {}
    for d in done:
        if d["a"] in new:
            got = compute_rank(c2, c2.entities[d["a"]], ok2)
            old = c2.entities[d["a"]].get("trust", "R0")
            want[d["a"]] = got if RANKS.index(got) > RANKS.index(old) else old   # لا تُخفض رتبةٌ أبداً
            d["after"] = want[d["a"]]
    for f in files:
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        hit = False
        for r in rows:
            if r.get("entity") == "Qawl" and r.get("id") in want and r.get("trust") != want[r["id"]]:
                r["trust"] = want[r["id"]]
                hit = True
        if hit:
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    c3 = load(claims_dir)
    errors = c3.errors + check_id_lock(c3, lock) + (guard(c3, store) if not c3.errors else [])
    if errors:
        restore(errors)
    # حارسا البناء D-139 (التفصيل) وD-134 (القائل) على صفحات الدعاوى الجديدة (D-306، كما في `corroborate_witness`):
    #   زوجٌ يوقظ أحدَهما على قول أ يُسقط وحده (لا الورقةُ كلُّها) ويُعاد التطبيقُ بغيره — فلا تُكتب دعوى يردّها البناء
    from .lint_claims import guard as holder_guard, load_store as lint_store, split_rulings_guard
    lstore = lint_store(store)
    loud = (set(split_rulings_guard(c3, lstore)) | set(holder_guard(c3, lstore))) - \
        (set(split_rulings_guard(c, lstore)) | set(holder_guard(c, lstore)))
    if loud:
        bad = {ln.split(": ", 1)[0] for ln in loud} & set(new)
        for f, text in backup.items():
            f.write_text(text, encoding="utf-8")
        if lock_before is None:
            lock.unlink(missing_ok=True)
        else:
            lock.write_text(lock_before, encoding="utf-8")
        if not bad:
            raise SystemExit("✗ التعاضد أيقظ حارساً على غير أقواله فرُدّت المدوّنة:\n" + "\n".join(sorted(loud)[:10]))
        for ln in sorted(loud):
            print(f"  ✗ أُسقط زوجٌ يوقظ حارساً: {ln}", flush=True)
        return apply_pairs(pack, [p for p in pairs if p[0] not in bad], sig, base, store, model)
    return [d for d in done if d["a"] in new]


def ingest_sheet(pack: str, verdict_dir: Path, key_path: Path, base: Path = ROOT, store: Path = STORE,
                 model: str = SHEET_ARBITER, threshold: float = 0.85, dry_run: bool = False) -> dict:
    """يصحّح المزوّراتِ أوّلاً، ثم — إن اجتاز الحَكَمُ وحدَه وكانت الورقةُ تامّة — يطبّق أزواج `same`."""
    used = {model_family(m) for m in EXTRACTOR + VERIFIER}
    if model_family(model) in used:
        raise RuntimeError("الحَكَم ليس من عائلةٍ مستقلة عن المستخرج والمدقّق: " + model)
    if key_path.resolve().is_relative_to(verdict_dir.resolve()):
        raise SystemExit("✗ المفتاحُ داخل مجلّد الأحكام فرآه الحَكَم — ورقةٌ مكشوفة لا تُطبَّق")
    whole = json.loads(key_path.read_text(encoding="utf-8"))
    key = whole["items"]
    sig = key_sha(key)
    log = base / "qa" / "corroboration_log.jsonl"
    if log.exists() and any(json.loads(ln).get("key_sha") == sig and json.loads(ln).get("applied")
                            for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()):
        raise SystemExit("✗ هذه الورقةُ طُبّقت من قبل — لا يُعاد تطبيقُها")
    verdicts, why = read_verdicts(verdict_dir)
    s = score_verdicts(key, verdicts, threshold)
    real = {cid: v for cid, v in key.items() if v["kind"] == "real"}
    stats = {k: sum(1 for cid in real if verdicts.get(cid) == k) for k in VERDICTS}
    report = {"date": time.strftime("%Y-%m-%d"), "pack": pack, "arbiter": model, "blind": True,
              "tool": whole.get("tool", TOOL), "key_sha": sig, "calibration": s, "real": len(real),
              "stats": stats, "applied": False, "added": []}
    print(f"✓ معايرةٌ عمياء: رُدّت {s['forged_rejected']} من {s['forged']} مزوّرة ({s['rate']:.0%}) — "
          f"العتبة {threshold:.0%}", flush=True)
    if s["missing"]:
        print(f"✗ {len(s['missing'])} بنداً بلا حكم — الورقةُ ناقصة فلا يُطبَّق شيء", flush=True)
    if s["pass"] and not dry_run:
        pairs = [(v["a"], v["b"], why.get(cid, "")) for cid, v in sorted(real.items()) if verdicts.get(cid) == "same"]
        report["added"] = apply_pairs(pack, pairs, sig, base, store, model)
        report["applied"] = True
    elif not s["pass"]:
        print("✗ الحَكَمُ لم يجتز المعايرة العمياء — لا يُطبَّق شيء", flush=True)
    if not dry_run:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(report, ensure_ascii=False) + "\n")
    ranks: dict[str, int] = {}
    for d in report["added"]:
        ranks[d["after"]] = ranks.get(d["after"], 0) + 1
    print(f"✓ {stats} · طُبّق: {report['applied']} · دعاوى مضافة: {len(report['added'])} · الرتب بعدها: {ranks}")
    return report


def mirror_sheet(pack: str, verdict_dir: Path, key_path: Path, base: Path = ROOT, store: Path = STORE,
                 model: str = SHEET_ARBITER) -> dict:
    """الزوجُ المحكومُ «حكمٌ واحد» يعاضد القولين معاً: فيُضاف لقول ب مواضعُ قول أ بالحكم نفسه.

    ⛔ لا حكمَ جديد هنا ولا معايرةَ ثانية: يُقرأ السجلُّ فلا يعمل إلا لورقةٍ **اجتازت وطُبّقت**،
    ولا يُطبَّق عكسُها مرّتين. والإلحاقُ والردُّ عند الفساد بـ`apply_pairs` نفسها.
    """
    key = json.loads(key_path.read_text(encoding="utf-8"))["items"]
    sig = key_sha(key)
    log = base / "qa" / "corroboration_log.jsonl"
    rows = [json.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()] if log.exists() else []
    if not any(r.get("key_sha") == sig and r.get("applied") and r.get("calibration", {}).get("pass")
               and r.get("direction", "forward") == "forward" for r in rows):
        raise SystemExit("✗ لا عكسَ لورقةٍ لم تجتز ولم تُطبَّق")
    if any(r.get("key_sha") == sig and r.get("direction") == "mirror" for r in rows):
        raise SystemExit("✗ عكسُ هذه الورقة طُبّق من قبل")
    verdicts, why = read_verdicts(verdict_dir)
    pairs = [(v["b"], v["a"], why.get(cid, "")) for cid, v in sorted(key.items())
             if v["kind"] == "real" and verdicts.get(cid) == "same"]
    added = apply_pairs(pack, pairs, sig, base, store, model)
    report = {"date": time.strftime("%Y-%m-%d"), "pack": pack, "arbiter": model, "key_sha": sig,
              "direction": "mirror", "applied": True, "added": added}
    with log.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(report, ensure_ascii=False) + "\n")
    ranks: dict[str, int] = {}
    for d in added:
        ranks[d["after"]] = ranks.get(d["after"], 0) + 1
    print(f"✓ عكسُ التعاضد: دعاوى مضافة {len(added)} · الرتب بعدها: {ranks}")
    return report


def main(argv: list[str]) -> int:
    if len(argv) >= 2 and argv[0] == "mirror":
        opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
        mirror_sheet(argv[1], Path(opts["--dir"]), Path(opts["--key"]))
        return 0
    if len(argv) < 2 or argv[0] not in ("export", "export-all", "export-bridge", "ingest"):
        print(__doc__)
        return 2
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    prior: set[tuple[str, str]] = set()
    for k in filter(None, opts.get("--exclude-keys", "").split(",")):
        prior |= {(v["a"], v["b"]) for v in json.loads(Path(k).read_text(encoding="utf-8"))["items"].values()
                  if v["kind"] == "real"}
    if argv[0] == "export-bridge":
        # D-201: الورقةُ الموجَّهةُ لفجوات جسر خلاف المواريث (`corroborate_bridge`)؛ `--b-src` يتكرّر
        from .corroborate_bridge import BOOKS, export_bridge
        books = tuple(x for i, a in enumerate(argv[:-1]) if a == "--b-src" for x in argv[i + 1].split(",") if x)
        export_bridge(argv[1], Path(opts["--out"]), Path(opts["--key"]), int(opts.get("--batch", 20)),
                      int(opts.get("--seed", 101)), exclude=prior, books=books or BOOKS)
        return 0
    if argv[0] == "export-all":
        # D-299: كلُّ قولٍ R1 وحيدِ المصدر مقابَلاً بكلّ كتابٍ آخر؛ `--max-real` يقسم الورقة
        export_all(argv[1], Path(opts["--out"]), Path(opts["--key"]), int(opts.get("--batch", 20)),
                   int(opts.get("--seed", 299)), exclude=prior, max_real=int(opts.get("--max-real", 0)))
        return 0
    if argv[0] == "export":
        # D-200: `--b-src` كتابُ مذهبٍ غيرُ المغني (التبيين · الخرشي · المهذّب · الباجوري) ليبلغ قولُ مذهبه R2
        export_sheet(argv[1], Path(opts["--out"]), Path(opts["--key"]), int(opts.get("--batch", 20)),
                     int(opts.get("--seed", 101)), exclude=prior,
                     a_src=opts.get("--a-src", A_SRC), b_src=opts.get("--b-src", B_SRC))
        return 0
    r = ingest_sheet(argv[1], Path(opts["--dir"]), Path(opts["--key"]), dry_run="--dry-run" in argv)
    return 0 if r["calibration"]["pass"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
