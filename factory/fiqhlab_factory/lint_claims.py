"""كواشفُ حتميّةٌ بلا نموذج على الدعاوى النشطة كلّها (D-134 §١) — لا عائلةَ لها.

**العلّة:** التدقيقُ البصريّ الثاني (`faraid.v2`) كشف ~5٪ خطأً حقيقياً في أنواعٍ لا يراها مسحُ D-128، وقد
قبلها الحكّامُ العميان من قبل؛ والمستخرِجُ والحكّامُ والمدقّقُ كلُّهم من عائلة Claude — نقطةُ عمى مشتركة لا
يسدّها إلا فحصٌ حتميّ. فهذه ثلاثةُ كواشف، كلٌّ يقرأ الدعوى وموضعَها ونصَّ الطبعة في المخزن (مقاطع `author`
وحدها: ‏`other_work` في المغني هو «الشرح الكبير» غالباً، ونسبتُه إلى المتن عطبُ D-014):

١. **إثباتُ القائل** (‏`holders`): كلُّ علَمٍ في حقل `holder` يرد في نصّ صفحة الموضع أو المجاورة لها (±1).
   يُقسَّم القائلُ أعلاماً (على «و» و«،» والأقواس)، وتُنزع القيودُ («في رواية…»، «ومعه»، «قياس قول»…)،
   وتُستثنى الأوصافُ الجماعية (الجمهور، أهل العراق، عامة الفقهاء، المنزلون…). وصيغُ العلَم من `explain.FIGURES`
   (لا يُعدَّل هنا — عليه يقوم ستر الأعلام في `explain`) ومن جدولٍ محلّيٍّ للألقاب والكنى.
   ⚠️ **الأسماءُ الملتبسة بعد التطبيع** («علي» = «على»، «مالك»، «الحسن»، «عطاء»، «شريك»…) لا تُثبَت بمجرّد
   ورودها: تلزمها قرينةُ علَم (قال/عن/مذهب/قول قبلها، أو «بن»/«رضي» بعدها، أو علَمٌ مجاورٌ في سردٍ بالواو).
   **قاعدةُ المذهب (تُطبَّق على الجميع):** قولٌ حنبليٌّ قائلُه «أحمد» في المغني يُثبَت بألقابه
   (أحمد، أبو عبد الله، إمامنا، ابن حنبل) وحدها — «ولنا» و«المذهب» لا تُثبت علَماً، فيُعلَّم ويُصنَّف باليد.
   وهو وحده يصير **حارسَ بناء** (‏`guard`) بعد التنظيف.
٢. **الاستثناءُ المقطوع** (‏`cut_exceptions`): المقتطفُ يتبعه في نصّ المخزن خلال خمس كلماتٍ «إلا/إلا أن/إلا ما/
   غير/سوى/لكن/خلافاً/ما عدا/خلا» — فيُنسب الحكمُ إلى من استُثني منه (‏`7a6b8b8f`: «في قول الجميع» ← «إلا الثوري»).
   تُفحص كلُّ مواضع المقتطف في الصفحة (القصيرُ يتكرّر)، والصفحةُ التالية تُوصل بها لحدّ الصفحة.
٣. **السؤالُ غيرُ الثنائيّ بحكمٍ ثنائيّ** (‏`nonbinary`): سؤالٌ لا يُجاب بنعم/لا («كيف/كم/بكم/ما مقدار/ما فرض/لمن/
   من يستحق…») بلا «هل»، وأقوالُه برمزٍ ثنائيٍّ — فتعرض الواجهةُ «جواب السؤال: نعم» لسؤال «كيف يُقسم؟».
   الأساسيُّ: THABIT/MUNTAFI/JAIZ/LA_YAJUZ؛ وما سواها من الأحكام يُعدّ ثانوياً ولا يُخفى. و«ما حكم…» في سلّةٍ
   مستقلّة (لفظُ الحكم هو الجواب)، و«أم» من شأن `value_questions`.

تشغيل: python -m fiqhlab_factory.lint_claims [<pack>] [--json DIR]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from .arabic import normalize
from .claims import ROOT, Corpus, load
from .explain import FIGURES

STORE = ROOT / "factory" / "store"
HEADER = re.compile(r"المغني والشرح الكبير")
SOURCES = ("al-mughni", "bidayat-al-mujtahid")

# ─────────────────────────────── المخزن ───────────────────────────────


def load_store(base: Path | None = None) -> dict[tuple[str, int], list[str]]:
    """(المصدر، الصفحة) ← نصوصُ مقاطع المؤلّف مطبَّعةً. ‏`other_work`/`modern_addition` لا تُثبت شيئاً."""
    base = base or STORE
    out: dict[tuple[str, int], list[str]] = {}
    for s in SOURCES:
        f = base / f"{s}.jsonl"
        if not f.exists():
            continue
        for ln in f.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            d = json.loads(ln)
            if d.get("origin", "author") != "author":
                continue
            # ترويسةُ الصفحة («١٠ تعصيب … (المغني والشرح الكبير)») تفصل «ابن» آخرَ الصفحة عن «مسعود» أوّلَ التالية
            lines = [x for x in d["text"].splitlines() if not HEADER.search(x) or len(x) > 160]
            out.setdefault((s, d["page"]), []).append(normalize("\n".join(lines)))
    return out


def _src(locus: dict) -> str:
    return locus["source_id"].split(":", 1)[1]


def _page(store: dict, src: str, page: int) -> str:
    return " ".join(store.get((src, page), []))


def _pages(store: dict, src: str, page: int) -> str:
    """الصفحةُ والمجاورتان متّصلةً بترتيبها — العلَمُ قد ينقسم على حدّ الصفحة."""
    return " ".join(_page(store, src, p) for p in (page - 1, page, page + 1))


# ─────────────────────────────── الأعلام ───────────────────────────────

# أوصافٌ جماعيّة: لا علَمَ فيها يُثبَت (تُطابَق على الجزء المطبَّع بعد نزع الواو)
COLLECTIVE = re.compile(
    r"(?:^|\s)(?:الجمهور|جمهور|الجميع|جميع|الجماعه|جماعه|سائر|ساير|عامه|عموم|اكثر|الاكثرون|الاقل|اهل|اصحاب|اصحابه|"
    r"اصحابنا|واصحابه|صاحباه|صاحبا|موافقوه|وموافقوه|تابعه|تبعه|غيرهم|غيره|اخرون|وهم|قوم|طايفه|طائفه|بعض|الصحابه|"
    r"الفقهاء|فقهاء|العلماء|علماء|المنزلين|المنزلون|الكوفيون|الكوفيين|البصريين|البصريون|الشيعه|الخوارج|العبادله|"
    r"التابعين|الامصار|اجماع|الاجماع|اتفاق|المورثين|من|احد|الوجه|الوجهين|الحنفيه|المالكيه|الشافعيه|الحنابله|"
    r"الظاهريه|ظاهر|النص)(?:\s|$)")
# المؤلفُ نفسُه («صاحب المغني»، «المؤلف» في استدلاله «ولنا»): قائلٌ يُثبته الكتابُ بكونه كلامَه، لا علَمٌ يُطلب في الصفحة
AUTHOR = re.compile(r"(?:^|\s)(?:المولف|المصنف|صاحب (?:المغني|الكتاب|البدايه|بدايه المجتهد))(?:\s|$)")
# قيودٌ تُنزع من طرف الجزء: ما بعدها ليس قائلاً
QUAL_TAIL = re.compile(r"\s+(?:في|فى|قبل|بعد)\s.*$")
QUAL_HEAD = re.compile(r"^(?:روايه عن|قياس قول|اختاره|اختيار|ومعه|معه|رضي الله عنه)\s+")
# ما في الأقواس: قيدٌ (رواية/موضع) يُحذف كلُّه، وإلا فهو أعلامٌ مضافة
PAREN_QUAL = re.compile(r"روايه|روايتين|(?:^|\s)في\s|ظاهر|المشهور|الصحيح|المنصوص|احتمال|القديم|ولنا|شاذ|اجماع|حكاه|"
                        r"(?:^|\s)عن\s|لا نعلم|خلاف|القايلون")

# ألقابٌ وكنًى (محلّيّة؛ ‏`explain.FIGURES` لا يُمسّ): كلُّ مجموعةٍ صيغٌ لعلَمٍ واحد
TITLES: list[tuple[str, ...]] = [
    ("احمد", "ابن حنبل", "احمد بن حنبل", "ابو عبد الله", "ابي عبد الله", "ابا عبد الله", "امامنا",
     "ابو عبد الله احمد بن حنبل"),
    ("الخرقي", "ابو القاسم", "ابي القاسم"),
    ("ابو بكر", "ابي بكر", "ابا بكر", "الصديق", "ابو بكر الصديق"),
    ("ابراهيم", "النخعي", "ابراهيم النخعي"),
    ("داود", "الظاهري", "اهل الظاهر"),
    ("ابن سيرين", "محمد بن سيرين"),
    ("اللولوي", "الاولوي", "الحسن بن زياد"),
    ("سعيد بن جبير", "ابن جبير"),
    ("ابن جرير", "الطبري"),
    ("ابن مسعود", "عبد الله بن مسعود", "عبد الله"),
    ("ابن عباس", "عبد الله بن عباس"),
    ("زيد", "زيد بن ثابت"),
    ("علي", "علي بن ابي طالب"),
    ("عمر", "عمر بن الخطاب"),
    ("عثمان", "عثمان بن عفان"),
    ("معاذ", "معاذ بن جبل"),
    ("الحسن", "الحسن البصري"),
    ("ابن شهاب", "الزهري"),
    ("ضرار", "ضرار بن صرد"),          # فرضيّو الكوفة كما يسمّيهم المغني في باب ذوي الأرحام
    ("نعيم", "نعيم بن حماد"),
    ("يحيي بن ادم", "ابن ادم"),
]
# بعد التطبيع تلتبس بلفظٍ عامّ («على» ← «علي»، «مالك» المالك، «الحكم»…): لا تُثبَت بلا قرينة
AMBIGUOUS = {"علي", "مالك", "الحكم", "شريك", "عطاء", "الحسن", "صالح", "محمد", "عبد الله", "عبدالله", "زيد",
             "حماد", "سعيد", "ابراهيم", "عمر", "القاضي", "معاذ", "جابر", "حميد", "نعيم", "ضرار", "عثمان"}
# اصطلاحُ المغني: المتنُ «( مسألة ) قال ( … )» كلامُ الخرقي وإن لم يسمّه — يُثبَت إن سبقت المقتطفَ في 400 حرف
MATN = re.compile(r"مس[اي]له\s*\)?\s*[:،]?\s*قال")
CUE_BEFORE = {"قال", "وقال", "فقال", "قول", "وقول", "عن", "وعن", "مذهب", "ومذهب", "ذهب", "روي", "وروي", "به",
              "وبه", "اختاره", "اختيار", "حكي", "وحكي", "حكاه", "رواه", "ورواه", "قاله", "كقول", "ان", "كان", "وكان", "فكان",
              "منهم", "ومنهم", "الا"}
CUE_AFTER = {"بن", "رضي", "رحمه", "وابن"}
_PFX = "[وفبلك]?"


def _groups() -> list[set[str]]:
    gs = [set(normalize(f) for f in ar) for ar, _en, _m in FIGURES]
    gs += [set(normalize(f) for f in t) for t in TITLES]
    return gs


GROUPS = _groups()


def _kunya(n: str) -> set[str]:
    out = {n}
    for a in ("ابو ", "ابي ", "ابا "):
        if n.startswith(a):
            out |= {b + n[len(a):] for b in ("ابو ", "ابي ", "ابا ")}
    return out


def _covered(n: str, g: set[str]) -> bool:
    """«ابن جرير الطبري» = «ابن جرير» + «الطبري» من مجموعةٍ واحدة: الاسمُ كلُّه صيغٌ لعلَمٍ واحد."""
    rest = f" {n} "
    for f in sorted(g, key=len, reverse=True):
        rest = rest.replace(f" {f} ", " ")
    return rest.strip() == "" and n not in g


def variants(name: str) -> set[str]:
    """صيغُ العلَم المقبولة في النصّ: هو، ومجموعتُه، وكناه، و«X بن Y» ⇐ X و«ابن Y»، و«ابن Y» ⇐ «بن Y»."""
    n = normalize(name)
    out = _kunya(n)
    for g in GROUPS:
        if out & g or _covered(n, g):
            out |= g
    for v in list(out):
        if " بن " in v:
            head, tail = v.split(" بن ", 1)
            out.add("ابن " + tail)
            # الاسمُ المجرّدُ («زيد» من «زيد بن ثابت») صيغةٌ مقبولةٌ حين يكون العلَمُ كلُّه في جدول الأعلام وحده —
            # وإلا أثبت «والحسن» (البصري) «الحسنَ بن صالح»، و«وعمر» «عمرَ بن عبد العزيز»
            if any(v in g for g in GROUPS):
                out.add(head)
        if v.startswith("ابن "):
            out.add("بن " + v[4:])
    # إملاءُ الطبعة: «اسحق»، «ابرهيم»، «عبدالله»، «ابوثور»
    for v in list(out):
        out |= {v.replace("عبد ", "عبد"), v.replace("اسحاق", "اسحق"), v.replace("ابراهيم", "ابرهيم"),
                re.sub(r"^(ابو|ابي|ابا) ", r"\1", v)}
    return {x for v in out for x in _kunya(v) if len(x) >= 2}


_NAME_TOKENS: set[str] = {x for g in GROUPS for f in g for x in f.split() if len(x) >= 3} - {"ابن", "ابو", "ابي", "ابا", "عبد"}


def _conj(tok: str) -> bool:
    """هل الواوُ أوّلَ الكلمة عطفٌ؟ (‏«وأبو»، «وعمر») — لا («وكيع»)."""
    rest = tok[1:]
    return len(rest) >= 2 and (rest.startswith(("ابو", "ابي", "ابن", "ال", "عبد")) or rest in _NAME_TOKENS)


def split_holder(holder: str) -> list[str]:
    """أجزاءُ القائل الأعلامُ وحدها: بلا القيود ولا الأوصاف الجماعية."""
    h = normalize(holder or "")
    extra = []
    for inner in re.findall(r"\(([^)]*)\)", h):
        if not PAREN_QUAL.search(inner):
            extra.append(inner)
    h = re.sub(r"\([^)]*\)", " ", h)
    parts: list[str] = []
    for seg in [h] + extra:
        for piece in re.split(r"[،,/؛]", seg):
            toks = piece.split()
            cur: list[str] = []
            if toks and toks[0].startswith("و") and _conj(toks[0]):
                toks[0] = toks[0][1:]   # «، وأبو عبيد» و«(وأبو ثور…)»: واوُ العطف أوّلَ الجزء
            for i, t in enumerate(toks):
                if i and t.startswith("و") and len(t) > 2 and toks[i - 1] not in {"ابن", "بن", "ابو", "ابي", "ابا", "عبد"}:
                    parts.append(" ".join(cur))
                    cur = [t[1:]]
                else:
                    cur.append(t)
            parts.append(" ".join(cur))
    out = []
    for p in parts:
        p = QUAL_TAIL.sub("", p.strip())
        p = QUAL_HEAD.sub("", p).strip()
        if " عن " in f" {p} ":          # «أبو طالب عن أحمد»: الناقل والإمام — يُثبَتان كلاهما
            out += [x.strip() for x in re.split(r"\sعن\s", p) if x.strip()]
            continue
        if not p or COLLECTIVE.search(p) or AUTHOR.search(p) or len(p) < 2:
            continue
        out.append(p)
    return [p for p in out if not COLLECTIVE.search(p)]



def _is_name(tok: str) -> bool:
    t = tok[1:] if tok[:1] in "وف" and len(tok) > 3 else tok
    return t in _NAME_TOKENS and t not in AMBIGUOUS


def _cued(text: str, start: int, end: int) -> bool:
    """قرينةُ العلَم حول موضع الاسم الملتبس."""
    before = text[:start].split()[-2:]
    after = text[end:].split()[:1]
    if any(b in CUE_BEFORE for b in before) or (after and after[0] in CUE_AFTER):
        return True
    if before and _is_name(before[-1]):
        return True
    # في سرد الأعلام بالواو («وعطاء»، «ونعيم») قرينةٌ كافية — إلا «علي» («وعلى هذا»)
    if text[start:start + 1] == "و" and not text[start:end].endswith("علي"):
        return True
    return bool(after and after[0].startswith("و") and _is_name(after[0]))


def _ed1(a: str, b: str) -> bool:
    """مسافةُ تحريرٍ ≤ 1 (حرفٌ زائدٌ أو ناقصٌ أو مبدَل)."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    if len(a) > len(b):
        a, b = b, a
    return any(b[:i] + b[i + 1:] == a for i in range(len(b)))


_KNOWN = {f for g in GROUPS for f in g}


def attest(name: str, text: str, fuzzy: bool = True) -> str | None:
    """«ok» إن ورد العلَمُ في النصّ، و«weak» إن لم يرد إلا صيغةٌ ملتبسةٌ بلا قرينة، و«ocr» إن لم يرد إلا
    بحرفٍ واحدٍ مختلف (عطبُ قراءةٍ كـ«لزهري»، «ابو ثر») — وإلا None."""
    weak = False
    vs = sorted(variants(name), key=len, reverse=True)
    for v in vs:
        for m in re.finditer(rf"(?<![\w]){_PFX}{re.escape(v)}(?![\w])", text):
            if v not in AMBIGUOUS or _cued(text, m.start(), m.end()):
                return "ok"
            weak = True
    if weak:
        return "weak"
    if not fuzzy:
        return None
    toks = text.split()
    # التقريبُ بصيغة القائل نفسها وكناها لا بألقاب مجموعته (‏«ابن جرير» ≠ «ابن جبير»)، ولا يقبل علَماً آخرَ معروفاً
    for v in sorted({x for x in _kunya(normalize(name))}, key=len, reverse=True):
        if len(v) < 5 or v in AMBIGUOUS:
            continue
        k = len(v.split())
        for i in range(len(toks) - k + 1):
            w = " ".join(toks[i:i + k]).strip("،,.:؛()«»")
            for x in {w, w[1:] if w[:1] in "وفبل" else w}:
                if x not in _KNOWN and _ed1(v, x):
                    return "ocr"
    return None


def _matn(store: dict, locus: dict) -> bool:
    """المقتطفُ من متن الخرقي في المغني: «( مسألة ) قال» قبله في الصفحة (أو آخر السابقة)."""
    if _src(locus) != "al-mughni":
        return False
    t = _page(store, "al-mughni", locus["page"] - 1)[-400:] + " " + _page(store, "al-mughni", locus["page"])
    n = normalize(locus["excerpt"])
    return any(MATN.search(t[max(0, m.start() - 400):m.start()]) for m in re.finditer(re.escape(n), t))


# ─────────────────────────────── ١. إثباتُ القائل ───────────────────────────────


def _active_attributions(c: Corpus, pack: str | None):
    for k in c.of("Claim"):
        if k.get("status") != "active":
            continue
        q = c.entities.get(k.get("subject_ref"))
        if c.types.get(k.get("subject_ref")) != "Qawl" or not q:
            continue
        if pack and not q["id"].startswith(f"qawl:{pack}."):
            continue
        yield k, q


def holders(c: Corpus, store: dict, pack: str | None = None) -> list[dict]:
    """كلُّ دعوى نشطةٍ في قائلها علَمٌ لا يرد (أو لا يرد إلا ملتبساً) في صفحة موضعها ولا المجاورة."""
    out = []
    for k, q in _active_attributions(c, pack):
        names = split_holder(q.get("holder") or "")
        if not names:
            continue
        loci = [c.entities[li] for li in k["locus_ids"] if li in c.entities]
        missing, weak, adjacent, ocr = [], [], [], []
        rank = {"ok": 0, "adjacent": 1, "ocr": 2, "weak": 3, None: 4}
        for n in names:
            best = None
            for L in loci:
                s, p = _src(L), L["page"]
                here = attest(n, _page(store, s, p))
                if here == "ok" or (n == "الخرقي" and _matn(store, L)):
                    best = "ok"
                    break
                near = attest(n, _pages(store, s, p), fuzzy=False)
                got = "adjacent" if near == "ok" else (here or near)
                if rank[got] < rank[best]:
                    best = got
            {None: missing, "weak": weak, "adjacent": adjacent, "ocr": ocr}.get(best, []).append(n)
        if missing or weak or ocr:
            L = loci[0] if loci else {}
            out.append({"claim": k["id"], "qawl": q["id"], "masala": q["masala_id"], "holder": q.get("holder"),
                        "madhhab": q.get("madhhab"), "hukm": q["ruling"]["hukm"], "trust": q.get("trust"),
                        "source": L.get("source_id"), "page": L.get("page"), "excerpt": L.get("excerpt"),
                        "missing": missing, "weak": weak, "ocr": ocr, "adjacent_only": adjacent})
    return out


EXEMPT = ROOT / "qa" / "lint" / "holder_exempt.jsonl"


def exemptions(path: Path | None = None) -> set[tuple[str, str]]:
    """(الدعوى، العلَم المطبَّع) ممّا صُنّف باليد عطبَ قراءةٍ في المخزن والعلَمُ ظاهرٌ في صورة الورقة.
    كلُّ سطرٍ `{claim, name, leaf, why}` — ولا إعفاءَ بلا سبب."""
    path = path or EXEMPT
    if not path.exists():
        return set()
    out = set()
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            if str(r.get("why") or "").strip():
                out.add((r["claim"], normalize(r["name"])))
    return out


def guard(c: Corpus, store: dict | None = None, exempt: set[tuple[str, str]] | None = None) -> list[str]:
    """حارسُ البناء (D-134): لا يُشحن قولٌ قائلُه علَمٌ غائبٌ عن صفحة موضعه والمجاورة لها.

    يُربط في `pack.build` لغير dev بعد التنظيف: ‏`from .lint_claims import guard as holder_guard; errs += holder_guard(c)`.
    الملتبسُ بلا قرينة (‏`weak`) وعطبُ القراءة بحرفٍ (‏`ocr`) لا يُسقطان البناء — يُعرضان في التقرير؛ وعطبُ القراءة
    الأبعدُ يُعفى باسمه ودعواه في `qa/lint/holder_exempt.jsonl` بعد النظر في صورة الورقة."""
    store = load_store() if store is None else store
    exempt = exemptions() if exempt is None else exempt
    out = []
    for h in holders(c, store):
        if h["source"] and not _pages(store, h["source"].split(":", 1)[-1], h["page"]).strip():
            continue   # لا نصَّ للورقة في المخزن فلا حكم؛ والقولُ المشحون لا يكون كذلك لأنّ مقتطفه يُتحقَّق حرفياً من المخزن (INV-01)
        miss = [n for n in h["missing"] if (h["claim"], normalize(n)) not in exempt]
        if miss:
            out.append(f"{h['qawl']}: القائلُ «{'، '.join(miss)}» لا يرد في ص{h['page']} ولا المجاورة لها "
                       f"({h['claim']}) — ‏`recast requeue` (D-134)")
    return out


# ─────────────────────────────── ٢. الاستثناءُ المقطوع ───────────────────────────────

UNIVERSAL = re.compile(r"الجميع|جميعهم|كلهم|اجماع|اجمع|اتفق|لا خلاف|بلا خلاف|لا نعلم|لا اعلم|لا يختلف")
EXC = {"الا", "والا", "فالا", "غير", "سوي", "لكن", "ولكن", "لكنه", "ولكنه", "خلافا", "عدا", "خلا"}
WINDOW = 5


NEW_CLAUSE = {"وقيل", "وقال", "قال", "فقال", "واختلفوا", "وعنه", "فصل", "مساله", "وفيه", "ولنا", "لان", "ولان"}
NEG = {"لا", "لم", "ليس", "لن", "ولا", "فلا", "لايصار"}


def _exc_in(tokens: list[str], prev: str) -> str | None:
    """أوّلُ أداة استثناءٍ تتبع المقتطف قبل أن تبدأ جملةٌ جديدة (نقطةٌ، أو «وقيل/واختلفوا…»، أو نفيٌ يُنشئ حصراً)."""
    for i, t in enumerate(tokens):
        if t in NEW_CLAUSE or t in NEG or (i and "." in tokens[i - 1]):
            return None
        if t not in EXC:
            continue
        before = tokens[i - 1] if i else prev
        if t == "غير" and before in {"من", "بغير", "في"}:
            continue   # «من غير» إثباتٌ لا استثناء
        if t in {"عدا", "خلا"} and before not in {"ما", "فيما"}:
            continue
        nxt = tokens[i + 1] if i + 1 < len(tokens) else ""
        if t == "خلافا" and not nxt.startswith("ل"):
            continue   # «لا نعلم خلافاً» مفعولٌ لا «خلافاً لفلان»
        if t in {"الا", "والا", "فالا"} and len(nxt) == 1:
            continue   # عطبُ قراءةٍ يقسم الكلمة: «الا و زاعي»، «الا كدريه»
        if t == "سوي" and before in {"ما", "فيما", "في"}:
            continue   # «فيما سوى ذلك» وصفٌ لا استثناء
        return " ".join(tokens[: i + 2])
    return None


def cut_exceptions(c: Corpus, store: dict, pack: str | None = None) -> list[dict]:
    out = []
    for k, q in _active_attributions(c, pack):
        for li in k["locus_ids"]:
            L = c.entities.get(li)
            if not L:
                continue
            s, p = _src(L), L["page"]
            text = _page(store, s, p) + " " + _page(store, s, p + 1)
            n = normalize(L["excerpt"])
            if not n:
                continue
            ex_toks = n.split()
            hit = None
            if ex_toks and ex_toks[-1] in {"الا", "والا", "فالا", "لكن", "ولكن"}:
                hit = f"المقتطف ينتهي بـ«{ex_toks[-1]}»"
            for m in re.finditer(re.escape(n), text):
                if hit:
                    break
                tail = text[m.end():]
                toks = tail.split()[:WINDOW]
                # إن انتهى المقتطفُ في منتصف كلمة فبقيّتُها هي الكلمةُ الأولى
                w = _exc_in(toks, ex_toks[-1] if ex_toks else "")
                if w:
                    hit = f"يتبعه في الطبعة: «… {' '.join(ex_toks[-3:])} ⟨{w}⟩»"
            if hit:
                # الحدّة: القائلُ أو المقتطفُ يدّعي العموم («الجميع»، «أجمع»، «لا نعلم خلافاً») فيكذّبه الاستثناء
                wide = bool(UNIVERSAL.search(normalize(q.get("holder") or "")) or UNIVERSAL.search(n))
                out.append({"claim": k["id"], "qawl": q["id"], "masala": q["masala_id"], "holder": q.get("holder"),
                            "hukm": q["ruling"]["hukm"], "trust": q.get("trust"), "source": L["source_id"],
                            "page": p, "locus": li, "excerpt": L["excerpt"], "why": hit,
                            "severity": "high" if wide else "low"})
    return out


# ─────────────────────────────── ٣. سؤالٌ غيرُ ثنائيٍّ بحكمٍ ثنائيّ ───────────────────────────────

BINARY_HUKMS = {"THABIT", "MUNTAFI", "JAIZ", "LA_YAJUZ"}
WH = re.compile(r"(?:^|[\s،,؛:]|(?<=ف))(كيف|كم|بكم|ما مقدار|ما قدر|ما نصيب|ما فرض|ما ميراث|لمن|بمن|باي|من يستحق|"
                r"من المستحق|من يرث|من يعد|من الاحق|من احق|ماذا|ما الذي|ما هو|ما هي|ما حكم|ما الحكم|ما)(?=\s)")
HAL = re.compile(r"(?:^|[\s،,؛]|(?<=ف))هل(?=\s)|(?:^|\s)[وف]?هل\s")


def question_kind(q: str) -> str | None:
    """«wh» لسؤالٍ لا يُجاب بنعم/لا، و«hukm» لـ«ما حكم…»، وNone للثنائيّ («هل…») أو ما لا استفهام فيه."""
    n = normalize(q)
    if HAL.search(n) or n.startswith("هل"):
        return None
    m = WH.search(n)
    if not m:
        return None
    return "hukm" if m.group(1) in {"ما حكم", "ما الحكم"} else "wh"


def nonbinary(c: Corpus, pack: str | None = None) -> list[dict]:
    """مسائلُ حيّةٌ سؤالُها غيرُ ثنائيّ وأقوالُها النشطة برمزٍ حكميّ — مسألةً مسألة."""
    ar = {t["key"]: t["body"] for t in c.of("Text") if t.get("lang") == "ar"}
    by: dict[str, list[dict]] = {}
    for k, q in _active_attributions(c, pack):
        by.setdefault(q["masala_id"], [])
        if q not in by[q["masala_id"]]:
            by[q["masala_id"]].append(q)
    out = []
    for mid, qs in sorted(by.items()):
        m = c.entities.get(mid) or {}
        if m.get("status") == "retired":
            continue
        qt = ar.get(m.get("question_key", ""), "")
        kind = question_kind(qt)
        if not kind:
            continue
        hs = sorted({q["ruling"]["hukm"] for q in qs})
        tier = "primary" if kind == "wh" and set(hs) & BINARY_HUKMS else ("hukm" if kind == "hukm" else "secondary")
        out.append({"masala": mid, "question": qt, "kind": kind, "tier": tier, "hukms": hs,
                    "tags": list(m.get("tags") or []),
                    "aqwal": [{"qawl": q["id"], "holder": q.get("holder"), "hukm": q["ruling"]["hukm"],
                               "conditions": q["ruling"]["conditions"], "trust": q.get("trust")} for q in qs]})
    return out


# ─────────────────────────────── التشغيل ───────────────────────────────


def run(pack: str | None = "faraid", base: Path | None = None, store: dict | None = None) -> dict:
    c = load(base or ROOT / "claims")
    store = load_store() if store is None else store
    return {"holders": holders(c, store, pack), "cut_exceptions": cut_exceptions(c, store, pack),
            "nonbinary": nonbinary(c, pack)}


def main(argv: list[str]) -> int:
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    rest = [a for i, a in enumerate(argv) if not a.startswith("--") and not (i and argv[i - 1].startswith("--"))]
    pack = rest[0] if rest else "faraid"
    r = run(pack)
    h = r["holders"]
    print(f"١ إثباتُ القائل: {sum(bool(x['missing']) for x in h)} دعوى بعلَمٍ غائب · "
          f"{sum(not x['missing'] and bool(x['weak']) for x in h)} بعلَمٍ ملتبسٍ بلا قرينة · "
          f"{sum(not x['missing'] and not x['weak'] for x in h)} بعطب قراءةٍ وحده · "
          f"{sum(bool(x['adjacent_only']) for x in h)} منها فيها علَمٌ في الصفحة المجاورة وحدها")
    for x in h:
        print(f"   {x['claim']} ص{x['page']} «{x['holder']}» غائب={x['missing']} ملتبس={x['weak']} قراءة={x['ocr']}")
    ce = r["cut_exceptions"]
    print(f"٢ الاستثناءُ المقطوع: {len(ce)} (حادّ: {sum(x['severity'] == 'high' for x in ce)})")
    for x in ce:
        print(f"   [{x['severity']}] {x['claim']} ص{x['page']} «{x['holder']}» {x['why']}")
    nb = r["nonbinary"]
    print(f"٣ سؤالٌ غيرُ ثنائيّ: أساسيّ {sum(x['tier'] == 'primary' for x in nb)} · ثانويّ "
          f"{sum(x['tier'] == 'secondary' for x in nb)} · «ما حكم» {sum(x['tier'] == 'hukm' for x in nb)}")
    for x in nb:
        print(f"   [{x['tier']}] {x['masala']} {x['hukms']} {x['question'][:70]}")
    if "--json" in opts:
        d = Path(opts["--json"])
        d.mkdir(parents=True, exist_ok=True)
        for k, v in r.items():
            (d / f"{k}.json").write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
