"""محورُ الحديث (MH · P-016 · D-175): الحديثُ **بلفظ المؤلف** دليلاً تحت القول — بحصادٍ حتميّ ثم ورقةٍ عمياء.

**ما تسدّه هذه الوحدة:** في مخزن الفرائض مئاتُ مواضع «قال رسول الله ﷺ» و«روى فلان» و«حديث فلان»، ومدوّنةُ
الفرائض بصفر `Dalil{kind: hadith}` وصفر `Istidlal`. فيُحصد **ما ساقه المؤلفُ نفسُه** حديثاً أو أثراً:
جملتُه حرفيّةً من المخزن (INV-01)، ومتنُه كما نقله المؤلف (حكايةٌ عن الكتاب، INV-03)، وراويه إن سمّاه،
ويُربط بالمسألة والقول الذي ساقه المؤلفُ له — **مرشّحاً لا حقيقة** (`qa/hadith_candidates.jsonl`)،
حتى يحكم فيه حكّامٌ عُمي (`export`/`apply`) فيُكتب `Dalil` و`Istidlal` ودعوى `dalil` برتبة R1.

⛔ لا حكمَ على الحديث صحّةً وضعفاً من نموذجٍ ولا من هنا: الحكمُ لكتب التخريج المتقدّمة حين تدخل المخزنَ
(MH.3)، وإلى ذلك «لم يُنصّ على حكمه في المصادر المدخلة» (INV-06). ⛔ ولا نصَّ قرآنيّاً: المتنُ يُقصّ
عند أوّل قوسٍ يلي «قوله تعالى» (حارسُ INV-14 يسري على الحزمة كلّها).

**الصيغ المعتمدة** (على النصّ المطبَّع): «قال رسول الله/النبي ﷺ» · «قوله ﷺ/عليه السلام» · «روى/روي/وروى/
لما روى فلانٌ … أنّ/عن النبيَّ ﷺ (قال)» · «عن فلانٍ … قال رسول الله ﷺ» · «حديثُ فلان» (إحالةٌ بالاسم بلا متن).
والمتنُ: ما بين القوسين إن وُجدا بعد الصيغة، وإلا إلى أوّل علامةِ وقفٍ أو أربعين كلمة.

**الربط:** المسألةُ والقولُ اللذان يقع آخرُ مقتطفٍ من دعاواهما قبل الصيغة في الصفحة نفسها؛ وإن سبقتها «ولنا»
في الجملة فالقولُ قولُ مذهب الكتاب في المسألة (المغني: الحنابلة). والحكّامُ يحكمون في الربط نفسِه.

تشغيل:
  python -m fiqhlab_factory.hadith harvest <pack> [<src-slug> …]           # حتميّ، بلا شبكة
  python -m fiqhlab_factory.hadith export <pack> --out DIR --key KEY [--seed S] [--forged N] [--batch N]
  python -m fiqhlab_factory.hadith apply  <pack> --dir DIR --key KEY [--dry-run]
  python -m fiqhlab_factory.hadith rematn                                   # D-277: qa/hadith_rematn.jsonl
  python -m fiqhlab_factory.hadith index                                    # MH.5 (D-284): qa/hadith_index.jsonl
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from . import sabab as _sb
from .arabic import literal, normalize
from .claims import ROOT, load, in_kitab, pack_kitabs
from .trust import excerpt_hash, load_store

CANDIDATES = ROOT / "qa" / "hadith_candidates.jsonl"
REJECTED = "حديثٌ ساقه المؤلف لم يوافق عليه الحكّام"
VERSION = "hadith.v1"


class Spec:
    """مواصفةُ نوع الدليل: الحديثُ هنا، والقرآنُ في `quran_dalil.py` — الورقةُ والتطبيقُ والصفوفُ واحدة."""
    name = "hadith"                     # اسمُ الملفّ والمعرّف: claims/<pack>/hadith.<src>.jsonl · dalil:<pack>.hadith.…
    dalil_kind = "hadith"
    candidates = CANDIDATES
    rejected = REJECTED
    version = VERSION
    forged_what = "hadith"
    not_dalil_marker: str = ""          # يُملأ بعد تعريف _SALLA

    @staticmethod
    def ref(r: dict) -> str:
        return f"{r['source_id']}#p{r['page']}"

    @staticmethod
    def statement(r: dict) -> str:
        return (f"استدلّ المؤلف لهذا القول بحديثٍ ساقه: {KIND_AR[r['kind']]}"
                + (f" — عن {r['narrator']}" if r.get("narrator") else ""))

    @staticmethod
    def brief() -> str:
        return HADITH_BRIEF.format(date=__import__("time").strftime("%Y-%m-%d"))

    @staticmethod
    def shown_claim() -> str:
        return "ساق المؤلفُ هذا الحديثَ أو الأثرَ دليلاً للقول المذكور في هذه المسألة بعينها"


HADITH = Spec()

# ── الصيغ (بعد التطبيع: الهمزات والتاء المربوطة والألف المقصورة موحّدة) ──────────────────────
_SALLA = r"(?:صلى الله عليه وسلم|صلي الله عليه وسلم|ﷺ|عليه السلام|عليه الصلاه والسلام)"
_NABI = r"(?:رسول الله|النبي|نبي الله)"
_OPENERS = {
    # «قال رسول الله ﷺ …» · «قال النبي ﷺ …»
    "qala": re.compile(rf"(?<!\S)(?:[وف]?قال|يقول|لقول|وقول|بقول|قول) {_NABI} {_SALLA}"),
    # «قوله ﷺ …» · «لقوله عليه السلام …»
    "qawluhu": re.compile(rf"(?<!\S)(?:[وفلب]?قوله|قول النبي) {_SALLA}"),
    # «روى فلانٌ … أنّ/عن النبيّ ﷺ (قال)» — الراوي بين الفعل والنبي (حتى ثماني كلمات)
    "rawa": re.compile(rf"(?<!\S)(?:[وف]?(?:ل?ما )?رو[يى]|يرو[يى]|وروي|رواه|بما رو[يى]) (?P<narrator>(?:\S+ ){{0,8}}?)"
                       rf"(?:ان|عن|قال) {_NABI} {_SALLA}(?: (?:قال|انه قال|انه))?"),
    # «عن فلانٍ … قال رسول الله ﷺ» (سلسلةٌ قصيرة)
    "an": re.compile(rf"(?<!\S)عن (?P<narrator>(?:\S+ ){{1,8}}?)(?:قال|انه قال|انه سمع) {_NABI} {_SALLA}(?: (?:قال|يقول))?"),
    # «حديث فلان» إحالةٌ بالاسم (بلا متن)
    "ref": re.compile(r"(?<!\S)(?:[وفلب]?حديث) (?P<narrator>(?:ابن |ابي |ام |ابو |بن )?\S+(?: بن \S+)?)(?!\S)"),
}
# حدُّ المتن: علامةُ وقف، أو قوسٌ مغلق، أو بدايةُ تعليق المؤلف
_END = re.compile(r"[*.؟?؛;:()،,«»]")
# تعليلُ المؤلف بعد المتن يُقصّ: «ولأنّ» «فدلّ» «وهذا» … لا تُنسب إلى النبي ﷺ
_REASON = re.compile(r"\s(?:ولان|ولانه|ولانها|فلان|فدل|ودل|وهذا|فهذا|ولهذا|فكذلك|وقال|فقال|ومن مسايل|وفي رواي[ةه]|ولو|فان|وان|فلم|ولم|رواه|روا[ةه]|اخرجه|نحوه|مرسلا|متفق|ثم قال|اي|وكانهم|وهذه|وهذا التاويل)\s")
# «حديث حسن/صحيح/…» تصحيحٌ لا إحالةٌ بالاسم
_NOT_NARRATOR = {"النبي", "رسول", "الذي", "اخر", "هذا", "ذلك", "صحيح", "اصح", "حسن", "ضعيف", "مرسل", "منقطع", "غريب",
                 "متفق", "ثابت", "مشهور", "اخر", "واحد", "علي", "في", "عن", "من", "اذا", "ان", "لا"}
_QURAN = re.compile(r"قوله تعال[يى]|قال الله تعال[يى]|قال تعال[يى]|لقوله تعال[يى]")
MAX_MATN_WORDS = 40
MIN_MATN_WORDS = 2
# أسماءُ الكتب كما في `Source.madhhab`: قولُ «ولنا» في المغني قولُ الحنابلة
_WA_LANA = re.compile(r"(?<!\S)ولنا(?!\S)")
HADITH.not_dalil_marker = _SALLA + r"|رو[يى]|حديث"

KIND_AR = {"qala": "قال رسول الله ﷺ", "qawluhu": "قوله ﷺ", "rawa": "روى فلانٌ عن النبي ﷺ", "an": "عن فلانٍ عن النبي ﷺ",
           "ref": "حديثُ فلانٍ (إحالةٌ بالاسم)"}


def _h(*parts, n: int = 16) -> str:
    return hashlib.sha1("|".join(str(p) for p in parts).encode()).hexdigest()[:n]


def _matn(text: str, start: int) -> tuple[str, int]:
    """المتنُ بعد الصيغة: ما بين قوسين إن تلتها، وإلا إلى أوّل علامة وقف أو `MAX_MATN_WORDS` كلمة. يعيد (المتن، نهايته)."""
    rest = text[start:]
    m = re.match(r"\s*[:]?\s*([(«])", rest)
    if m:
        close = rest.find(")" if m.group(1) == "(" else "»", m.end())
        if close > m.end():
            inner = rest[m.end():close].strip(" .،")
            return inner, start + close + 1
    stop = _END.search(rest)
    chunk = rest[:stop.start()] if stop else rest
    cut = _REASON.search(chunk)
    if cut and cut.start() > 0:
        chunk = chunk[:cut.start()]
    words = chunk.split()
    if len(words) > MAX_MATN_WORDS:
        chunk = " ".join(words[:MAX_MATN_WORDS])
    return chunk.strip(" :"), start + len(chunk)


def citations(text: str) -> list[dict]:
    """كلُّ إحالةِ حديثٍ في نصٍّ مطبَّعٍ واحد: نوعُها وموضعُها وجملتُها ومتنُها وراويها."""
    out = []
    taken: list[tuple[int, int]] = []
    for kind in ("rawa", "an", "qala", "qawluhu", "ref"):
        for m in _OPENERS[kind].finditer(text):
            if any(a <= m.start() < b for a, b in taken):
                continue
            narrator = (m.groupdict().get("narrator") or "").strip()
            if kind == "ref" and (not narrator or narrator.split()[0] in _NOT_NARRATOR):
                continue
            matn, end = ("", m.end()) if kind == "ref" else _matn(text, m.end())
            if kind != "ref":
                if _QURAN.search(matn):
                    matn = matn[:_QURAN.search(matn).start()].strip()
                if len(matn.split()) < MIN_MATN_WORDS:
                    continue
            # الجملةُ: من بداية الصيغة إلى نهاية المتن (أو الإحالة)؛ وهي المقتطفُ الحرفيّ للموضع
            s0 = m.start()
            sent = text[s0:end].strip()
            taken.append((s0, end))
            out.append({"kind": kind, "pos": s0, "sentence": sent, "matn": matn, "narrator": narrator,
                        "wa_lana": bool(_WA_LANA.search(text[max(0, s0 - 220):s0]))})
    return sorted(out, key=lambda r: r["pos"])


def _claims_by_page(c, source_id: str) -> dict[int, list[tuple[str, str, str]]]:
    """مواضعُ أقوال المصدر في كلّ صفحة: (المقتطفُ المطبَّع، القول، المسألة) — للأقوال والمسائل الحيّة."""
    qawl_of_claim = {k: q for q in c.of("Qawl") if q.get("status", "active") == "active" for k in q.get("claims", [])}
    out: dict[int, list[tuple[str, str, str]]] = {}
    for k in c.of("Claim"):
        q = qawl_of_claim.get(k["id"])
        if not q or k.get("status") == "retired" or c.entities.get(q["masala_id"], {}).get("status") == "retired":
            continue
        for lid in k.get("locus_ids", []):
            loc = c.entities.get(lid)
            if loc and loc["source_id"] == source_id and loc.get("page") is not None:
                out.setdefault(loc["page"], []).append((normalize(loc["excerpt"]), q["id"], q["masala_id"]))
    return out


# ── الربط بالقول (D-256) ─────────────────────────────────────────────────────────────────────
# الأصل: آخرُ موضعِ قولٍ قبل الدليل في الصفحة. وله عِلّتان قيستا في الزكاة (D-255) فتُعالجان هنا للحزم كلّها:
# (١) موضعٌ واحدٌ يشترك فيه قولان متضادّا الحكم («اختلفوا في إيجاب الزكاة في التين أوَلا إيجابها»): كان يُفضّ التعادلُ
#     بترتيب المعرّف هجائيّاً — أي اعتباطاً. الآن يُفضّ بنفي الكلام بين ذلك الموضع والدليل أو إثباته («وذهب بعضهم إلى أنّ
#     الزكاة تجب… لقوله سبحانه» ⇐ القولُ الموجب)، فإن لم يتعيّن فريقٌ واحدٌ تُرك الدليلُ بلا قول (لا ربطَ بالتخمين).
# (٢) دليلٌ يسوقه المؤلف «معارضاً» لما قبله («وأما الكتاب المعارض لهذه الآثار فقوله تعالى…»): هو حجّةُ الفريق المخالف
#     لصاحب أقرب موضع، لا حجّتُه. فيُربط بأقوال المسألة التي يخالف حكمُها حكمَه، إن كانت فريقاً واحداً، وإلا تُرك بلا قول.
_POSITIVE = {"WAJIB", "JAIZ", "MUBAH", "MANDUB", "SAHIH", "THABIT"}
_NEGATIVE = {"HARAM", "LA_YAJUZ", "MUNTAFI", "BATIL", "FASID"}
_NEGATION = re.compile(r"(?<!\S)(?:[وف]?(?:لا|ليس|ليست|لم|لن)|[وف]?منع(?:وا|ه)?|[وف]?يمنع|[وف]?اسقط(?:ها|ه)?|عدم)(?!\S)")
# «الكتابُ/الحديثُ المعارضُ لهذه الآثار» — صفةٌ بلام (لا «ما يعارض الآثار» في جملة السبب، فتلك تحكي الخلاف)
_OPPOSED = re.compile(r"(?<!\S)ال(?:معارض|معارضه|مخالف|مخالفه) ل")
_CLAUSE_END = re.compile(r"[.*•؛?؟]")
# جملةُ سبب الخلاف تحكي الخلافَ ولا تنصر فريقاً: نصٌّ بعدها لا يُنسب بنفيٍ ولا إثبات
_SABAB = re.compile(r"(?<!\S)(?:[وف]?(?:ال)?سبب)(?!\S)")


def _polarity(hukm: str) -> str | None:
    h = (hukm or "").upper()
    return "+" if h in _POSITIVE else "-" if h in _NEGATIVE else None


def link_qawl(c, text: str, pos: int, loci: list[tuple[str, str, str]]) -> tuple[str | None, str | None, str]:
    """القولُ الذي ساق المؤلفُ له الدليلَ الواقعَ عند `pos` من نصّ الصفحة المطبَّع: (القول، المسألة، أساسُ الربط).
    `loci` مواضعُ أقوال الصفحة (المقتطف المطبَّع، القول، المسألة). أساسُ الربط: `nearest` آخرُ موضعٍ قبله ·
    `polarity` تعادلٌ فضّه نفيُ الكلام أو إثباتُه · `opposed` دليلٌ معارضٌ لما قبله · `ambiguous` لم يتعيّن قولٌ (فلا ربط)."""
    before = [(text.find(ex), qid, mid, ex) for ex, qid, mid in loci if 0 <= text.find(ex) < pos]
    if not before:
        return None, None, "nearest"
    p, _, mid, ex = max(before)                            # كالسابق: أقربُ موضع، ومسألتُه مسألةُ أكبر معرّفٍ فيه
    tied = sorted({qid for p2, qid, m2, _ in before if p2 == p and m2 == mid})
    hukm = {q: ((c.entities.get(q) or {}).get("ruling") or {}).get("hukm") for q in tied}
    lead = text[p + len(ex):pos]                           # ما بين أقرب موضعٍ والدليل
    clause = lead[max((m.end() for m in _CLAUSE_END.finditer(lead)), default=0):]
    if _OPPOSED.search(clause):
        mine = set(hukm.values())
        rivals = [q for q in c.of("Qawl") if q["masala_id"] == mid and q.get("status", "active") == "active"
                  and (q.get("ruling") or {}).get("hukm") not in mine]
        theirs = {(q.get("ruling") or {}).get("hukm") for q in rivals}
        # المعارِضُ حجّةُ الحكم المقابل: فريقٌ واحدٌ حكمُه نقيضُ حكم صاحب أقرب موضع (موجبٌ وسالب)، وإلا فلا ربط
        ours = {_polarity(h) for h in mine}
        if len(theirs) == 1 and len(ours) == 1 and None not in ours and _polarity(next(iter(theirs))) not in ours | {None}:
            return max(q["id"] for q in rivals), mid, "opposed"
        return None, mid, "ambiguous"
    if len(set(hukm.values())) <= 1:
        return tied[-1], mid, "nearest"
    # الفضُّ بنفي الكلام وإثباته في جملةٍ واحدةٍ تصل الموضعَ بالدليل، لا عبر حدّ جملةٍ ولا من جملة السبب
    if _CLAUSE_END.search(lead) or _SABAB.search(lead):
        return None, mid, "ambiguous"
    want = "-" if _NEGATION.search(lead) else "+"
    pols = {q: _polarity(h) for q, h in hukm.items()}
    if None in pols.values():
        return None, mid, "ambiguous"
    side = [q for q in tied if pols[q] == want]
    if side and len({hukm[q] for q in side}) == 1:
        return side[-1], mid, "polarity"
    return None, mid, "ambiguous"


def harvest(pack: str, sources: list[str], kitab=None, claims_dir: Path | None = None,
            store: Path | None = None) -> list[dict]:
    """مرشّحو الأحاديث حتميّاً مرتّبين: لكلٍّ نوعُه وجملتُه ومتنُه وراويه وموضعُه ومسألتُه وقولُه (أو null)."""
    c = load(claims_dir or ROOT / "claims")
    if kitab is None:   # D-177: كتبُ الحزمة من مواضعها
        kitab = pack_kitabs(c, pack) or {"كتاب الفرائض"}
    madhhab_of_src = {s["id"]: s.get("madhhab") for s in c.of("Source")}
    out = []
    for slug in sources:
        source_id = f"src:{slug.replace('_', '-')}"
        by_page = _claims_by_page(c, source_id)
        segs = load_store(source_id, store) if store else load_store(source_id)
        for seg in segs:
            if not in_kitab(seg, kitab) or seg.get("origin", "author") != "author":
                continue
            text, page = normalize(seg["text"]), seg.get("page")
            for cit in citations(text):
                qid, mid, basis = link_qawl(c, text, cit["pos"], by_page.get(page, []))
                if cit["wa_lana"] and mid and madhhab_of_src.get(source_id):
                    mine = [q for q in c.of("Qawl") if q["masala_id"] == mid and q.get("status", "active") == "active"
                            and q.get("madhhab") == madhhab_of_src[source_id]]
                    if len(mine) == 1:
                        qid, basis = mine[0]["id"], "wa_lana"
                shown = literal(cit["sentence"], seg["text"]) or cit["sentence"]
                row = {"kind": cit["kind"], "source_id": source_id, "page": page, "path": seg["path"],
                       "excerpt": cit["sentence"], "shown": shown, "matn": cit["matn"],
                       "matn_shown": (literal(cit["matn"], seg["text"]) or cit["matn"]) if cit["matn"] else "",
                       "narrator": cit["narrator"], "masala_id": mid, "qawl_id": qid, "link": basis,
                       "scope": "qawl" if qid else "unlinked"}
                out.append(row)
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


def summary(rows: list[dict]) -> dict:
    out: dict = {"all": len(rows), "linked": sum(r["scope"] == "qawl" for r in rows), "by_kind": {},
                 "with_matn": sum(bool(r["matn"]) for r in rows), "by_source": {}}
    for r in rows:
        out["by_kind"][r["kind"]] = out["by_kind"].get(r["kind"], 0) + 1
        out["by_source"][r["source_id"]] = out["by_source"].get(r["source_id"], 0) + 1
    return out


# ── الصفوف المكتوبة بعد القبول ─────────────────────────────────────────────────────────────

def hadith_ident(r: dict) -> str:
    return _sb.ident([r["kind"], r["source_id"], r["page"], r["excerpt"], r.get("qawl_id")])


def hadith_rows(r: dict, *, pack: str, vmodel: str, run: str, verdict: dict | None = None,
                spec: Spec = HADITH) -> list[dict]:
    """صفوفُ دليلٍ **أجمع الحكّامُ عليه**: موضعٌ (جملةُ المؤلف) ودليلٌ ومتنٌ نصّاً واستدلالٌ ودعوى R1."""
    source_id, excerpt, page = r["source_id"], r["excerpt"], r["page"]
    lid = "loc:" + _h(source_id, page, excerpt)
    shown = r.get("shown") or excerpt
    did = f"dalil:{pack}.{spec.name}.{_h(source_id, page, excerpt, n=12)}"
    iid = f"istidlal:{r['qawl_id'].split(':', 1)[1]}.{_h(did, n=8)}"
    cid = "claim:" + _h(lid, "dalil", r["qawl_id"], did)
    wajh = f"text:wajh.{did.split(':', 1)[1]}"
    # المتنُ كما نقله المؤلف هو «وجهُ الاستدلال» المعروض تحت القول (نصٌّ من المخزن لا من نموذج)
    rows: list[dict] = [
        {"entity": "Locus", "id": lid, "source_id": source_id, "path": r["path"], "page": page,
         "excerpt": shown, "excerpt_hash": excerpt_hash(shown)},
        {"entity": "Dalil", "id": did, "kind": spec.dalil_kind, "ref": spec.ref(r), "text_locus": lid},
        {"entity": "Text", "id": f"{wajh}.ar", "key": wajh, "owner_ref": did, "kind": "wajh", "lang": "ar",
         "level": "student", "body": r.get("matn_shown") or r["matn"], "provenance": "machine+verified",
         "source_lang": "ar", **({"quran_spans": r["matn_spans"]} if r.get("matn_spans") else {})},
        {"entity": "Claim", "id": cid, "kind": "dalil", "subject_ref": iid,
         "statement": spec.statement(r),
         "locus_ids": [lid], "extractor": {"model": "harvest", "version": spec.version, "run": run},
         "verifier": {"models": [vmodel], "agree": True}, "trust": "R1", "status": "active"},
        {"entity": "Istidlal", "id": iid, "qawl_id": r["qawl_id"], "dalil_id": did, "wajh_key": wajh, "claims": [cid]},
    ]
    return rows


def _have(c) -> set[str]:
    """ما كُتب من قبل: معرّفاتُ الاستدلال القائمة بدليلٍ حديثيّ."""
    return {i["id"] for i in c.of("Istidlal")}


def _askable(r: dict, c, have: set[str], spec: Spec = HADITH) -> bool:
    if r["scope"] != "qawl" or not r.get("matn"):
        return False
    did = f"dalil:{r['masala_id'].split(':', 1)[1].split('.', 1)[0]}.{spec.name}.{_h(r['source_id'], r['page'], r['excerpt'], n=12)}"
    iid = f"istidlal:{r['qawl_id'].split(':', 1)[1]}.{_h(did, n=8)}"
    return iid not in have and c.entities.get(r["qawl_id"], {}).get("status", "active") == "active"


def pending(pack: str, candidates: Path = CANDIDATES, root: Path = ROOT, spec: Spec = HADITH) -> list[dict]:
    c = load(root / "claims")
    have = _have(c)
    todo = [json.loads(ln) for ln in candidates.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if candidates.exists() else []
    return [r for r in todo if _askable(r, c, have, spec) and r["masala_id"].startswith(f"masala:{pack}.")]


HADITH_BRIEF = """# تعليمات الحَكَم الأعمى — ورقة «الحديث دليلاً» ({date})

في هذا المجلّد دفعةٌ أو أكثر `batch_01.json` `batch_02.json` …؛ ويُسمّى لك في تكليفك أيُّها عليك (وإلا فكلُّها).
كلُّ بندٍ دعوى واحدة: أنّ المؤلف في هذه الصفحة (`context`، نصٌّ مقروءٌ آلياً من الطبعة فيه أخطاءُ قراءة) **ساق الحديثَ أو الأثرَ**
الذي في `excerpt` (ومتنُه كما نقله المؤلف في `matn`) **دليلاً للقول** المذكور في `qawl` («القائل: الحكم») جواباً عن سؤال المسألة `question`.
احكم على كلّ بندٍ **بالصفحة المعروضة وحدها** (`context`).

## أركانُ القبول — وكلُّها شرطٌ للقبول
1. **الجملةُ في هذه الصفحة:** `excerpt` موجودٌ حرفياً في `context` (مع تسامحٍ في أخطاء القراءة الآلية: همزٌ وإعجامٌ ووصلُ
   كلمتين وحرفٌ مصحَّف). جملةٌ ليست في الصفحة ⇒ ردّ، **ولو صدقت الدعوى في صفحةٍ أخرى**.
2. **حديثٌ أو أثرٌ ساقه المؤلف:** الجملةُ تنسب قولاً أو فعلاً إلى النبيّ ﷺ، أو تحكي روايةً عن صحابيٍّ أو تابعيّ، **ويسوقها المؤلفُ
   في معرض الاستدلال** — لا مجرّدَ ذكرِ اسم راوٍ، ولا قولَ فقيهٍ، ولا حكايةَ مذهب. قولُ فقيهٍ يُدّعى حديثاً ⇒ ردّ.
3. **للقول المذكور بعينه:** سياقُ الصفحة يدلّ على أنّ المؤلف ساقه حجّةً **لهذا القول** (قائلِه وحكمِه في `qawl`) في مسألة
   `question` — لا لقولٍ مخالفٍ في المسألة نفسها، ولا لمسألةٍ أخرى في الصفحة.
   - «واحتجّ فلانٌ بـ…» · «وعمدةُ من قال كذا…» · «فمن أخذ بحديث كذا قال…» = حجّةُ ذلك القائل وحده.
   - «وسببُ اختلافهم تعارضُ الآثار…» ثم نصّان: كلٌّ منهما حجّةٌ للفريق الذي تنسبه الصفحةُ إليه؛ نصٌّ لا تنسبه الصفحةُ
     إلى فريقٍ بعينه ⇒ ردّ (المؤلفُ ساقه سبباً للخلاف لا حجّةً لهذا القول).
   - في «زاد المعاد» يقرّر ابنُ القيّم هديَ النبيّ ﷺ ويسوق النصوصَ حجّةً لما يقرّره؛ فإن كان القائلُ «ابن القيّم» فالنصُّ
     المسوقُ لتقرير ذلك الحكم نفسِه حجّةٌ له، وما ساقه لمسألةٍ أخرى في الصفحة ليس حجّةً له هنا.
   - حكمٌ في `qawl` يخالف ما يستدلّ له النصُّ في الصفحة (المؤلفُ ساقه للجواز والقولُ «لا يجوز» مثلاً) ⇒ ردّ.

## الحكم
- `accept` إن ثبتت الأركانُ الثلاثة؛ `reject` إن سقط واحدٌ منها؛ `abstain` **فقط** إن تعذّر الجزمُ حقاً بعد التحقّق (والتوقّفُ لا يُقبل به بند).
- ⛔ لا تحكم على الحديث صحّةً وضعفاً، ولا على صواب الاستدلال: السؤالُ **هل ساقه المؤلف لهذا القول** فحسب.
- ⛔ لا تستعمل معرفتك بالفقه ولا بكتب الحديث لتكميل الصفحة: السؤالُ عن **دلالة هذا النصّ** وحده.
- `claim` في كلّ البنود عبارةٌ واحدةٌ محايدة، لا تدلّ على شيء.
- في الورقة بنودٌ **مزوّرةٌ عمداً** من أنواعٍ منها: حديثٌ نُسب إلى القول المخالف · جملةٌ من صفحةٍ أخرى · جملةٌ ليست حديثاً بل كلامُ فقيه.
  لا تُعرف مواضعُها ولا عددُ كلّ نوع. ⛔ لا تقرأ أيَّ ملفٍّ غير دفعات هذا المجلّد وهذا الملفّ، ولا تبحث عن مفتاحٍ أو سجلّ.

## الإخراج
لكلّ دفعةٍ كُلّفتَ بها ملفٌّ **JSON وحده** (بلا نصٍّ قبله ولا بعده): قائمةٌ بكلّ بنود الدفعة، لكلٍّ
`{{"id": "s001", "verdict": "accept|reject|abstain", "why": "سببٌ قصيرٌ بالعربية يسمّي ما في الصفحة"}}`.
ويُحفظ في هذا المجلّد باسم `judge_<حرفك>_<رقم الدفعة>.json` (مثلاً `judge_A_02.json`)، لا باسم `verdicts_*`.
بندٌ بلا حكمٍ يُسقط الورقةَ كلَّها (لا يُطبَّق حكمٌ واحد)، ومعايرةٌ دون 85٪ من ردّ المزوّرات تُسقطها كذلك.
"""


def _terms(c, prefix: str) -> dict[str, str]:
    """`term:<prefix>.<key>` ⇒ اسمُه العربيّ (الأحكامُ والمذاهب من `claims/common/terms_core.jsonl`)."""
    return {t["id"].split(".", 1)[1]: t["ar"] for t in c.of("Term") if t["id"].startswith(f"term:{prefix}.")}


def _qawl_label(c, qid: str, holders: dict[str, str], hukm_ar: dict[str, str]) -> str:
    """«القائل: الحكم» كما يراه الحَكَم: صاحبُ القول (أو مذهبُه) وحكمُه بالعربية."""
    q = c.entities.get(qid, {})
    who = q.get("holder") or holders.get(q.get("madhhab", ""), q.get("madhhab", ""))
    h = (q.get("ruling") or {}).get("hukm", "")
    return f"{who}: {hukm_ar.get(h.lower(), h)}"


def forgery_pool(every: list[dict], pack: str) -> list[dict]:
    """مادّةُ المزوّرات (القولُ المقلوب والصفحةُ الأخرى): مرشّحو **هذه الحزمة** وحدها بشكل البند الحقيقيّ — مربوطٌ بقولٍ
    وله متن. ملفُّ المرشّحين يجمع حزماً (D-177)، فبلا هذا الحدّ تدخل ورقةَ الصلاة آياتُ الكلالة وأحاديثُ الميراث مزوّراتٍ
    يكشفها موضوعُها لا ركنُ القبول، وتدخلها «حديثُ فلان» بلا متن يكشفها شكلُها؛ فتسهل المعايرةُ ولا تقيس شيئاً (D-225)."""
    from .claims import row_pack
    return [r for r in every if (row_pack(r) or "faraid") == pack and r.get("scope") == "qawl"
            and r.get("qawl_id") and r.get("matn")]


def export_sheet(pack: str, out: Path, key_path: Path, *, root: Path = ROOT, candidates: Path = CANDIDATES,
                 store: Path | None = None, seed: int = 2310, forged: int = 12, limit: int = 0,
                 batch_size: int = 0, spec: Spec = HADITH) -> dict:
    """ورقةُ الحديث العمياء: المرشّحاتُ المنتظرة + مزوّراتٌ حتميّةٌ من ثلاثة أنواع بالتناوب.
    `batch_size` يقسمها دفعاتٍ بمفتاحٍ واحد (D-225)، و`apply` يجمع ملفّاتِ دفعات الحَكَم الواحد."""
    import random
    c = load(root / "claims")
    titles = {s["id"]: s["title"] for s in c.of("Source")}
    questions = {t["owner_ref"]: t["body"] for t in c.of("Text") if t.get("kind") == "question" and t["lang"] == "ar"}
    holders, hukm_ar = _terms(c, "madhhab"), _terms(c, "hukm")
    real = pending(pack, candidates, root, spec)
    if limit:
        real = real[:limit]
    if not real:
        raise SystemExit("✗ لا مرشّحَ ينتظر التحقّق — لا ورقة")
    every = forgery_pool([json.loads(ln) for ln in candidates.read_text(encoding="utf-8").splitlines() if ln.strip()],
                         pack)
    rnd = random.Random(seed)
    ctx_cache: dict = {}

    def ctx(sid, page):
        if (sid, page) not in ctx_cache:
            ctx_cache[(sid, page)] = _sb.page_context(sid, page, store)
        return ctx_cache[(sid, page)]

    def shown(r):
        return {"title": titles.get(r["source_id"], r["source_id"]), "page": r["page"],
                "question": questions.get(r["masala_id"], r["masala_id"]),
                "qawl": _qawl_label(c, r["qawl_id"], holders, hukm_ar),
                "excerpt": r.get("shown") or r["excerpt"], "matn": r.get("matn_shown") or r.get("matn", ""),
                **({"ref": r["ref"]} if r.get("ref") else {}),
                "claim": spec.shown_claim(),
                "context": ctx(r["source_id"], r["page"])}

    real_ids = {hadith_ident(r) for r in real}
    items = [("real", hadith_ident(r), shown(r)) for r in real]
    # ١) قولٌ مقلوب: الحديثُ نفسُه يُنسب إلى قولٍ آخر في المسألة نفسها حكمُه مختلف
    flips = []
    for r in every:
        if not r.get("qawl_id") or r["masala_id"] not in questions:
            continue
        mine = c.entities.get(r["qawl_id"], {})
        others = [q for q in c.of("Qawl") if q["masala_id"] == r["masala_id"] and q["id"] != r["qawl_id"]
                  and q.get("status", "active") == "active"
                  and (q.get("ruling") or {}).get("hukm") != (mine.get("ruling") or {}).get("hukm")]
        if others:
            flips.append(shown(dict(r, qawl_id=sorted(others, key=lambda q: q["id"])[0]["id"])))
    rnd.shuffle(flips)
    # ٢) جملةٌ من صفحةٍ أخرى: حديثٌ حقيقيّ يُنسب إلى مسألةٍ في صفحةٍ ليس فيها
    sids = sorted({r["source_id"] for r in every})
    loci = [x for x in _sb.qawl_loci(c, sids, pack) if x[2] in questions and ctx(x[0], x[1])]
    donors = [r for r in every if r.get("matn") and r.get("qawl_id")]
    strays, turn = [], 0
    targets = sorted({(s, p, m) for s, p, m, _ in loci if m not in {r["masala_id"] for r in real}})
    rnd.shuffle(targets)
    qawl_of_m = {}
    for q in c.of("Qawl"):
        if q.get("status", "active") == "active":
            qawl_of_m.setdefault(q["masala_id"], q["id"])
    for s, p, m in targets:
        pool = [r for r in donors if r["masala_id"] != m and normalize(r["excerpt"]) not in normalize(ctx(s, p))]
        if pool and m in qawl_of_m:
            r = pool[turn % len(pool)]
            turn += 1
            strays.append(shown(dict(r, source_id=s, page=p, masala_id=m, qawl_id=qawl_of_m[m])))
    # ٣) ليس حديثاً: قولُ فقيهٍ من الصفحة نفسها يُدّعى حديثاً ساقه المؤلف
    plain = [x for x in loci if len(x[3].split()) >= 5 and not re.search(spec.not_dalil_marker, normalize(x[3]))]
    rnd.shuffle(plain)
    mute = [shown({"source_id": s, "page": p, "masala_id": m, "qawl_id": qawl_of_m.get(m, ""), "excerpt": ex,
                   "shown": ex, "matn": ex, "matn_shown": ex}) for s, p, m, ex in plain if m in qawl_of_m]
    made = _sb._round_robin({"flip": flips, "other_page": strays, f"not_{spec.forged_what}": mute}, forged)
    if len(made) < min(forged, 4):
        raise SystemExit(f"✗ تعذّر بناءُ {forged} مزوّرة (بُني {len(made)}) — لا ورقةَ بلا مسطرة")
    res = _sb.write_sheet(out, key_path, items + made, what=spec.name, pack=pack, seed=seed, brief=spec.brief(),
                          batch_size=batch_size)
    print(f"✓ ورقةُ {spec.name} العمياء: {res['real']} حقيقيّ + {res['forged']} مزوّرة في {res['batches']} دفعة ⇐ {out}")
    return res


def apply_decisions(pack: str, decide, *, candidates: Path = CANDIDATES, root: Path = ROOT,
                    spec: Spec = HADITH) -> dict:
    """يكتب المجمَعَ عليه (Dalil · Text · Istidlal · Claim) في `claims/<pack>/<spec>.<slug>.jsonl`، وغيرَه إلى الطابور."""
    from .extract import append, dedupe
    c = load(root / "claims")
    have = _have(c)
    queue = root / "qa" / "review_queue.jsonl"
    judged = {q.get("excerpt") for q in _sb._queued(queue) if q.get("why") == spec.rejected}
    rows_of: dict[str, list[dict]] = {}
    stats = {"asked": 0, "accepted": 0, "rejected": 0, "skipped": 0}
    todo = [json.loads(ln) for ln in candidates.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if candidates.exists() else []
    lifted: set[str] = set()
    for r in todo:
        if not _askable(r, c, have, spec):
            stats["skipped"] += 1
            continue
        got = decide(r)
        if got is None:
            stats["skipped"] += 1
            continue
        stats["asked"] += 1
        ok, v, vmodel = got
        if not ok:
            stats["rejected"] += 1
            if r["excerpt"] not in judged:
                append(queue, {"why": spec.rejected, "masala": r["masala_id"], "qawl": r["qawl_id"], "excerpt": r["excerpt"],
                               "verifier": v, "model": vmodel})
            continue
        stats["accepted"] += 1
        if r["excerpt"] in judged:
            lifted.add(r["excerpt"])
        slug = r["source_id"].split(":", 1)[1].replace("-", "_")
        rows = hadith_rows(r, pack=pack, vmodel=vmodel, run=f"{spec.name}.{slug}", verdict=v, spec=spec)
        have.add(rows[-1]["id"])
        rows_of.setdefault(slug, []).extend(rows)
    for slug, rows in rows_of.items():
        f = root / "claims" / pack / f"{spec.name}.{slug}.jsonl"
        old = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()] if f.exists() else []
        f.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in dedupe(old + rows)), encoding="utf-8")
    if lifted:
        _sb._unqueue(queue, spec.rejected, lambda q: q.get("excerpt") in lifted)
    # ⛔ المدوّنةُ تُفحص بعد الكتابة: خطأٌ جديدٌ يُردّ ويُرفع
    c2 = load(root / "claims")
    if c2.errors:
        for slug in rows_of:
            f = root / "claims" / pack / f"{spec.name}.{slug}.jsonl"
            keep = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
            new_ids = {x.get("id") for x in rows_of[slug]}
            f.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in keep if x.get("id") not in new_ids),
                         encoding="utf-8")
        raise SystemExit("✗ ظهر في المدوّنة خطأٌ بعد الكتابة فرُدّت الصفوف:\n  " + "\n  ".join(c2.errors[:8]))
    return stats


def apply_sheet(pack: str, sheet_dir: Path, key_path: Path, *, root: Path = ROOT, candidates: Path = CANDIDATES,
                threshold: float = _sb.PANEL_THRESHOLD, min_judges: int = _sb.PANEL_MIN, dry_run: bool = False,
                spec: Spec = HADITH) -> dict:
    rep, report_path = _sb.run_panel(sheet_dir, key_path, spec.name, threshold, min_judges)
    if not rep["pass"] or dry_run:
        if rep["pass"]:
            print("✓ (تجربة) " + ", ".join(f"{d['id']}: {'قبول' if d['ok'] else 'طابور'}" for d in rep["decisions"].values()))
        return _sb.finish_panel(rep, report_path, None, dry_run)
    stats = apply_decisions(pack, _sb.panel_decide(rep, hadith_ident), candidates=candidates, root=root, spec=spec)
    print(f"✓ طُبّقت ورقةُ {spec.name}: {stats}")
    return _sb.finish_panel(rep, report_path, stats, False)


# ── تصحيحُ متنٍ قصّه الحصاد خطأً (D-277) ─────────────────────────────────────────────────────
# `_matn` يقف عند أوّل «:»، فإذا فصلت الصيغةَ عن الحديث صلةٌ قصيرة («قوله ﷺ وقد سئل أيّ الأعمال أفضل قال: …»)
# صارت الصلةُ متناً؛ وقد يجري بلا وقفٍ في تعليل المؤلف («فمن ذهب…»، «قال أبو حفص…»). فلا يُعاد الحصاد (يتبدّل
# المعرّفُ بتبدّل المقتطف)، بل يُصحَّح الدليلُ المقبولُ في موضعه بسطرٍ مراجَعٍ بقراءة الصفحة: المتنُ الصحيح
# **مطبَّعاً كما في المخزن**، والأداةُ تتحقّق أنه حرفٌ في صفحة الموضع يبدأ داخل المقتطف أو بُعيده، ثم تمدّ المقتطفَ
# أو تقصّه إلى نهاية المتن (من بدايته نفسها) وتكتب الأصلَ بتشكيله وهمزاته (`literal`) — بلا نصٍّ من نموذج (INV-02)،
# والمعرّفاتُ باقية (INV-08). وما بعد المتن لا يُمدّ إليه، فخطأُ قراءةٍ آليّةٍ فيه يُقصّ قبله ولا يُصحَّح.
REMATN = ROOT / "qa" / "hadith_rematn.jsonl"
REMATN_REACH = 60      # المتنُ يبدأ داخل المقتطف أو في أقلَّ من هذا بعده (صلةٌ قصيرةٌ لا فقرةٌ أخرى)


def rematn(rows: list[dict], claims_dir: Path | None = None, store: Path | None = None) -> list[dict]:
    """يطبّق سطورَ التصحيح على ملفّات `claims/<pack>/hadith.*.jsonl` ⇐ ما تغيّر. ⛔ أيُّ سطرٍ لا يثبت يوقف الكلّ."""
    root = claims_dir or ROOT / "claims"
    files = {f: [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
             for f in sorted(root.glob("*/hadith.*.jsonl"))}
    ent = {e["id"]: (f, e) for f, es in files.items() for e in es}
    done, dirty = [], set()
    for r in rows:
        did, want = r["dalil_id"], normalize(r["matn"])
        if did not in ent or not r.get("why"):
            raise SystemExit(f"✗ {did}: دليلٌ غيرُ موجود أو سطرٌ بلا علّة")
        f, dalil = ent[did]
        loc = ent[dalil["text_locus"]][1]
        text = next(e for e in files[f] if e.get("entity") == "Text" and e.get("owner_ref") == did)
        segs = [s for s in (load_store(loc["source_id"], store) if store else load_store(loc["source_id"]))
                if s["path"][:len(loc["path"])] == loc["path"] and s.get("page") == loc["page"]
                and s.get("origin", "author") == "author"]
        old = normalize(loc["excerpt"])
        hit = None
        for s in segs:
            n = normalize(s["text"])
            k = n.find(old)
            if k < 0:
                continue
            m = n.find(want, k)
            if m < 0 or m > k + len(old) + REMATN_REACH or len(want.split()) < MIN_MATN_WORDS:
                raise SystemExit(f"✗ {did}: المتنُ ليس حرفاً بعد صيغة المقتطف في صفحته")
            hit = (s["text"], n[k:m + len(want)])
            break
        if not hit:
            raise SystemExit(f"✗ {did}: المقتطفُ غيرُ موجودٍ في متن المؤلف بصفحته")
        excerpt, body = literal(hit[1], hit[0]), literal(want, hit[0])
        if not excerpt or not body:
            raise SystemExit(f"✗ {did}: تعذّر ردُّ المطبَّع إلى أصله حرفاً")
        if (excerpt, body) == (loc["excerpt"], text["body"]):
            continue
        done.append({"dalil_id": did, "excerpt": [loc["excerpt"], excerpt], "body": [text["body"], body]})
        loc.update(excerpt=excerpt, excerpt_hash=excerpt_hash(excerpt))
        text["body"] = body
        dirty |= {f, ent[dalil["text_locus"]][0]}
    for f in sorted(dirty):
        f.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in files[f]), encoding="utf-8")
    return done


# ── MH.5 (D-284): الفهرسُ العكسيّ «من الحديث إلى مسائله» ─────────────────────────────────────────
# المتنُ الواحدُ المسوقُ في مواضع يُجمع بمطابقةٍ مطبَّعةٍ **تامّة** لا بنموذجٍ ولا بتشابه: إزالةُ التشكيل، وتوحيدُ
# الهمزات والتاء والألف (`normalize`)، وحذفُ الهمزة المفردة والصلاة على النبي ﷺ وكلِّ ما ليس حرفاً عربيّاً. ⛔ ولا
# احتواءَ ولا تشاركَ عبارة: «من ترك مالا فلورثته» صدرُ حديثين مختلفين (أبي هريرة «ومن ترك كلّاً فإليّ»، والمقدام
# «وأنا وارث من لا وارث له»)، و«لا يرث الكافر المسلم» غيرُ «لا يرث المسلم الكافر» بكلماتها نفسها.
INDEX = ROOT / "qa" / "hadith_index.jsonl"
INDEX_FILE = "hadith_index.jsonl"      # اسمُه في الحزمة، وبصمتُه `hadith_index` في بيانها
MIN_KEY_WORDS = 3                      # متنٌ أقصرُ لا يميّز حديثاً («التصفيق للنساء») فلا يُجمع مع غيره
_NOT_LETTER = re.compile(r"[^آ-ي]+")   # الحروفُ العربيّة بلا الهمزة المفردة (ء = U+0621)


def matn_key(text: str) -> str:
    """صيغةُ المطابقة للمتن: مطبَّعٌ، بلا صلاةٍ على النبي ﷺ ولا همزةٍ مفردة ولا ما ليس حرفاً عربيّاً."""
    n = re.sub(_SALLA, " ", normalize(text or ""))
    return " ".join(_NOT_LETTER.sub(" ", n).split())


def _verified_claim(ents: dict[str, dict], claim_ids: list[str]) -> bool:
    """مرآةُ `citedAdilla` في التطبيق: دعوى نشطةٌ وافق عليها المحقّق ولها موضعٌ قائم."""
    for k in claim_ids:
        cl = ents.get(k) or {}
        if (cl.get("status") == "active" and (cl.get("verifier") or {}).get("agree") is True
                and any(l in ents for l in cl.get("locus_ids", []))):
            return True
    return False


def matn_index(claims_dir: Path | None = None) -> list[dict]:
    """كلُّ متنٍ مقبولٍ دليلاً ⇐ مواضعُه (الحزمة · الدليل · القول · المسألة) عبر الحزم، بترتيبٍ ثابت.

    الدليلُ يدخل إن كان له استدلالٌ بدعوى `dalil` متحقَّقة (كما يعرضه التطبيق)؛ ومتنٌ دون `MIN_KEY_WORDS`
    كلماتٍ يبقى صفّاً وحده (مفتاحُه من معرّف دليله) فلا يُجمع مع غيره.
    """
    root = claims_dir or ROOT / "claims"
    groups: dict[str, dict] = {}
    for pack_dir in sorted(p for p in root.iterdir() if p.is_dir() and any(p.glob("hadith.*.jsonl"))):
        c = load(pack_dir)
        ents = c.entities
        texts = {e.get("owner_ref"): e.get("body", "") for e in c.of("Text")
                 if e.get("kind") == "wajh" and e.get("lang") == "ar"}
        for ist in sorted(c.of("Istidlal"), key=lambda e: e["id"]):
            d = ents.get(ist.get("dalil_id"))
            q = ents.get(ist.get("qawl_id"))
            if not d or d.get("kind") != "hadith" or not q or not _verified_claim(ents, ist.get("claims", [])):
                continue
            body = matn_key(texts.get(d["id"], ""))
            if not body:
                continue
            solo = len(body.split()) < MIN_KEY_WORDS
            key = "matn:" + (_h("solo", d["id"], n=12) if solo else _h(body, n=12))
            g = groups.setdefault(key, {"key": key, "matn": body, "members": []})
            m = {"pack": pack_dir.name, "dalil_id": d["id"], "qawl_id": q["id"], "masala_id": q.get("masala_id")}
            if m not in g["members"]:
                g["members"].append(m)
    for g in groups.values():
        g["members"].sort(key=lambda m: (m["pack"], m["masala_id"] or "", m["dalil_id"], m["qawl_id"]))
    return sorted(groups.values(), key=lambda g: g["key"])


def index_summary(rows: list[dict]) -> dict:
    masail = lambda g: {m["masala_id"] for m in g["members"]}
    return {"matns": len(rows),
            "grouped": sum(len({m["dalil_id"] for m in g["members"]}) > 1 for g in rows),
            "cross_masail": sum(len(masail(g)) > 1 for g in rows),
            "masail": len(set().union(*map(masail, rows))) if rows else 0,
            "masail_in_cross": len(set().union(*(masail(g) for g in rows if len(masail(g)) > 1)))}


def write_index(rows: list[dict], path: Path = INDEX) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows), encoding="utf-8")


def ship_index(pack_id: str, c, out_dir: Path, rows: list[dict] | None = None) -> str | None:
    """يكتب `<pack>/hadith_index.jsonl` في الحزمة ويُرجع بصمته: صفوفُ المتون التي لها دليلٌ **مشحونٌ** في هذه الحزمة
    ومسألتان مختلفتان فأكثر عبر الحزم (وإلا فلا «مسائل أخرى» تُعرض). أعضاءُ هذه الحزمة ما بقي في نسختها وحده؛
    وأعضاءُ غيرها كما في المدوّنة، والتطبيقُ لا يعرض منها إلا ما في الرسم المدمج. وبلا صفٍّ يُزال أيُّ ملفٍّ قديم."""
    rows = matn_index() if rows is None else rows
    out = []
    for g in rows:
        mine = [m for m in g["members"] if m["pack"] == pack_id
                and m["dalil_id"] in c.entities and m["masala_id"] in c.entities]
        if not mine:
            continue
        members = sorted(mine + [m for m in g["members"] if m["pack"] != pack_id],
                         key=lambda m: (m["pack"], m["masala_id"] or "", m["dalil_id"], m["qawl_id"]))
        if len({m["masala_id"] for m in members}) > 1:
            out.append({"key": g["key"], "members": members})
    dst = out_dir / INDEX_FILE
    if not out:
        dst.unlink(missing_ok=True)
        return None
    body = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in out)
    dst.write_text(body, encoding="utf-8", newline="\n")
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    cmd, pack = argv[0], argv[1] if len(argv) > 1 else "faraid"
    if cmd == "harvest":
        srcs = [a for a in argv[2:] if not a.startswith("--")] or ["al_mughni", "bidayat_al_mujtahid"]
        rows = harvest(pack, srcs)
        write_candidates(rows, pack=pack)
        print("✓ مرشّحو الحديث:", json.dumps(summary(rows), ensure_ascii=False), "⇐", CANDIDATES.relative_to(ROOT))
        return 0
    if cmd == "export":
        export_sheet(pack, Path(opts["--out"]), Path(opts["--key"]), seed=int(opts.get("--seed", 2310)),
                     forged=int(opts.get("--forged", 12)), limit=int(opts.get("--limit", 0)),
                     batch_size=int(opts.get("--batch", 0)))
        return 0
    if cmd == "index":
        rows = matn_index()
        write_index(rows)
        print("✓ الفهرسُ العكسيّ:", json.dumps(index_summary(rows), ensure_ascii=False), "⇐", INDEX.relative_to(ROOT))
        return 0
    if cmd == "rematn":
        rows = [json.loads(l) for l in REMATN.read_text(encoding="utf-8").splitlines() if l.strip()]
        for d in rematn(rows):
            print("✓", d["dalil_id"], "|", d["body"][0], "⇐", d["body"][1])
        return 0
    if cmd == "apply":
        r = apply_sheet(pack, Path(opts["--dir"]), Path(opts["--key"]), dry_run="--dry-run" in argv)
        return 0 if r.get("pass") else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
