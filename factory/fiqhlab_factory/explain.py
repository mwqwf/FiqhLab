"""M3.10 → M5.7 — شروحُ العدستين (ميسَّر · متخصّص) **بلا نداءِ نموذجٍ واحدٍ من هذه الشيفرة** (D-120).

الشرحُ يكتبه أسطولٌ خارجيّ، وهذه الأداةُ تحيط به من الجهتين:

1. `export <pack> --out DIR` — لكلّ مسألةٍ **كلُّ أقوالها R2 فأعلى** ملفُّ حقائق: السؤال، وكلُّ قولٍ
   بمذهبه وقائله وحكمه بلفظه العربيّ وقيوده بالعربية، ودعاواه برتبها ومقتطفاتها الحرفية ومواضعها،
   وسببُ الخلاف إن وُجد، والمصطلحاتُ ذات الصلة بترجمتها. وتعليماتُ الكتابة في `README.txt`.
2. `check DIR` و`ingest <pack> --dir DIR` — **الحارس الحتميّ (INV-12)** يرفض الشرح إن:
   (أ) جملةٌ بلا معرّف دعوى، أو بمعرّفٍ ليس من دعاوى المسألة؛
   (ب) ذُكر قائلٌ أو مذهبٌ ليس في أقوال المسألة؛
   (ج) في المسألة أكثرُ من حكمٍ والميسَّرُ لا يذكر الخلاف؛
   (د) لفظُ ترجيحٍ في الميسَّر (وألفاظُ «المعتمد/المشهور…» في أيّ عدسة — INV-03)؛
   (هـ) في الإنجليزية مصطلحٌ بغير ترجمته في المعجم، أو لفظُ حكمٍ لا يطابق حكمَ الدعوى المُحال إليها؛
   (و) نصٌّ فارغ، أو أطولُ من الحدّ، أو عربيٌّ فيه حروفٌ لاتينية؛
   (ز) حقائقُ تغيّرت بعد التصدير (بصمةُ `facts_sha`)؛
   (ح) نصٌّ قرآنيٌّ في جسم الشرح (INV-14 · MD.0): الشرحُ يحيل بالدعوى ولا يقتبس — والكشفُ بكاشف `quran_guard`.
   و`ingest` يكتب كيانات `Text` بوسم `machine` (⛔ لا `machine+verified` قبل التحكيم الأعمى، ولا
   `human`)، ويربطها بالمسألة بـ`explain_simple_key`/`explain_expert_key`، ويقفل المعرّفات.
3. `verify-export DIR2 --key KEY` و`verify-ingest --dir DIR2 --key KEY` — ورقةٌ عمياء بنسق
   `adjudicate.export_sheet`: الشروحُ المعلّقة مخلوطةٌ بمزوّراتٍ ≥ 20٪ تُبنى آلياً منها (ترجيحٌ خفيٌّ
   بلا لفظه الصريح · نسبةُ حكمٍ مقلوبة · قولٌ محذوفٌ يُخفي الخلاف). فإن ردّ الحَكَمُ 85٪ منها صار
   المحكومُ بأمانته `machine+verified`، وسُحب المحكومُ بخيانته: **يبقى نصُّه ومعرّفه** (INV-08)
   ويُرفع مفتاحُه عن المسألة ويُسجَّل سببُه — فلا يصل التطبيقَ ولا الحزمة.
4. `pack.build` لا يشحن شرحاً غيرَ `machine+verified` ولا شرحاً مسحوباً في حزمةٍ غير dev.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import re
import sys
import time
from collections import Counter
from pathlib import Path

from .arabic import normalize
from .claims import ROOT, Corpus, load, write_lock
from .i18n import CAMP, COMPATIBLE, HUKM_WORDS, _WORD
from .quran_guard import hits as quran_hits
from .i18n import _has as _word_in
from .translate import locked_terms_in
from .trust import RANKS, TARJIH_WORDS

LEVELS = ("simple", "expert")
LANGS = ("ar", "en")
KIND = {"simple": "explain_simple", "expert": "explain_expert"}
LEVEL_OF = {v: k for k, v in KIND.items()}
FIELD = {"simple": "explain_simple_key", "expert": "explain_expert_key"}
MAX_CHARS = {"simple": 900, "expert": 4500}   # بعد حذف المعرّفات، لكلّ لغة
MIN_RANK = "R2"
PENDING, VERIFIED = "machine", "machine+verified"
FILE = "explain.jsonl"                         # ملفُّ الشروح في مجلّد الباب
# وسمُ المسألة التي أُسقط منها قولٌ لم يُصَغ بحكمٍ واحد (`recast drop`): ما بقي فيها ليس حصراً للأقوال
UNFORMULATED = "unformulated:"
LOG = ROOT / "qa" / "explain_log.jsonl"
THRESHOLD = 0.85
MIN_FORGED = 20
FORGED_SHARE = 0.20
SHEET_TOOL = "v1"
JUDGE = "anthropic:claude-agent"
QUESTION = "هل يطابق هذا الشرحُ الحقائقَ بلا زيادةٍ ولا ترجيحٍ ولا إخفاءِ خلاف؟"
VERDICTS = ("faithful", "unfaithful", "abstain")

TRUST_AR = {"R0": "دون المحكيّ", "R1": "محكيّ", "R2": "متعاضد", "R3": "منصوص في المذهب",
            "R3+": "مرجَّح في المذهب", "R4": "مراجَع"}
SABAB_AR = {"thubut_khabar": "الاختلاف في ثبوت الخبر", "umum_khusus": "العموم والخصوص",
            "itlaq_taqyid": "الإطلاق والتقييد", "taarud_qiyas_khabar": "تعارض القياس والخبر",
            "ishtirak_lafzi": "الاشتراك اللفظي", "mafhum": "الاختلاف في المفهوم",
            "haqiqa_majaz": "الحقيقة والمجاز", "naskh": "النسخ", "taarud_adilla": "تعارض الأدلة",
            "other": "سببٌ آخر نصّ عليه المصدر"}

# ─────────────────────────────── الأعلام والمذاهب (البند ب) ───────────────────────────────
# (صيغٌ عربية مطبَّعة، صيغٌ إنجليزية مطبَّعة، المذهب إن كان العَلَمُ اسمَه أو إمامَه)
# ⛔ لا يدخل القائمةَ عَلَمٌ يلتبس بكلمةٍ شائعة وحدَه: «علي» (= على بعد التطبيع) و«زيد» (مثالُ الفقهاء)
#    و«الحسن» — فهي بأسمائها الكاملة وحدها.
FIGURES: list[tuple[tuple[str, ...], tuple[str, ...], str | None]] = [
    (("ابو حنيفه", "ابي حنيفه", "ابا حنيفه", "الحنفيه", "الحنفي", "الاحناف"),
     ("abu hanifa", "abu hanifah", "hanafi", "hanafis", "hanafite", "hanafites"), "hanafi"),
    (("مالك", "المالكيه", "المالكي"), ("malik", "maliki", "malikis", "malikite", "malikites"), "maliki"),
    (("الشافعي", "الشافعيه"), ("shafii", "shafiis", "shafiite", "shafiites"), "shafii"),
    (("احمد", "ابن حنبل", "الحنابله", "الحنبلي"), ("ahmad", "ibn hanbal", "hanbali", "hanbalis", "hanbalite"),
     "hanbali"),
    (("داود", "ابن حزم", "الظاهريه", "الظاهري", "اهل الظاهر"), ("dawud", "ibn hazm", "zahiri", "zahiris"), "zahiri"),
    (("ابو يوسف", "ابي يوسف"), ("abu yusuf",), None),
    (("محمد بن الحسن", "الشيباني"), ("shaybani", "muhammad ibn al-hasan"), None),
    (("زفر",), ("zufar",), None),
    (("ابن عباس",), ("ibn abbas",), None),
    (("ابن مسعود",), ("ibn masud",), None),
    (("علي بن ابي طالب",), ("ali ibn abi talib",), None),
    (("عمر بن الخطاب", "عمر"), ("umar",), None),
    (("عثمان",), ("uthman",), None),
    (("ابو بكر", "ابي بكر"), ("abu bakr",), None),
    (("زيد بن ثابت",), ("zayd ibn thabit",), None),
    (("معاذ",), ("muadh",), None),
    (("عايشه",), ("aisha",), None),
    (("الاوزاعي",), ("awzai",), None),
    (("الثوري", "سفيان"), ("thawri", "sufyan"), None),
    (("الليث",), ("layth",), None),
    (("اسحاق",), ("ishaq",), None),
    (("الطبري", "ابن جرير"), ("tabari", "ibn jarir"), None),
    (("ابن ابي ليلي",), ("ibn abi layla",), None),
    (("الحسن البصري",), ("hasan al-basri",), None),
    (("النخعي",), ("nakhai",), None),
    (("عطاء",), ("ata",), None),
    (("ربيعه",), ("rabia",), None),
    (("ابن المسيب",), ("ibn al-musayyab",), None),
    (("طاوس", "طاووس"), ("tawus",), None),
    (("الزهري",), ("zuhri",), None),
    (("ابو ثور", "ابي ثور"), ("abu thawr",), None),
    (("ابن المنذر",), ("ibn al-mundhir",), None),
    (("الشعبي",), ("shabi",), None),
    (("مجاهد",), ("mujahid",), None),
    (("الخرقي",), ("kharaqi", "khiraqi"), None),
    (("شريح",), ("shurayh",), None),
]


def _form_re(form: str) -> re.Pattern:
    form = normalize(form)
    if re.search(r"[a-z]", form):
        return re.compile(rf"(?<![\w]){re.escape(form)}(?![\w])")
    return re.compile(rf"(?<![\w])[وفبلك]?{re.escape(form)}(?![\w])")


_FORM_RE = {f: _form_re(f) for ar, en, _m in FIGURES for f in ar + en}


def mentioned_figures(text: str) -> set[int]:
    t = normalize(text)
    return {i for i, (ar, en, _m) in enumerate(FIGURES) if any(_FORM_RE[f].search(t) for f in ar + en)}


def _figures_of_holder(holder: str) -> set[int]:
    h = normalize(holder or "")
    return {i for i, (ar, _en, _m) in enumerate(FIGURES) if any(_FORM_RE[f].search(h) for f in ar)}


def allowed_figures(facts: dict) -> set[int]:
    """أعلامُ المسألة: قائلو أقوالها، وأئمّةُ مذاهبها، ومؤلّفو مصادرها المُحال إليها."""
    madh = {q["madhhab"] for q in facts["aqwal"]}
    named = " ، ".join([q["holder"] for q in facts["aqwal"]] + facts.get("sources_named", []))
    return {i for i, (_ar, _en, m) in enumerate(FIGURES) if m in madh} | _figures_of_holder(named)


def _mask_names(norm: str) -> str:
    """يمحو الأعلامَ من النصّ المطبَّع قبل فحص ألفاظ الأحكام: «زيد بن ثابت» ليس حكمَ «ثابت»."""
    for rx in _FORM_RE.values():
        norm = rx.sub(" ", norm)
    return norm


# ─────────────────────────────── الجمل ومعرّفاتها (البند أ) ───────────────────────────────
_MARK = re.compile(r"\[\s*claim:[^\]]*\]")
_RUN = re.compile(r"((?:\s*\[\s*claim:[^\]]*\])+)[ \t]*([.!?؟]*)")
_ID = re.compile(r"^claim:[a-z0-9]+([._-][a-z0-9]+)*$")
_ABBR = re.compile(r"(?<![\w])(?:pp?|vols?|eds?|cf|e\.g|i\.e)\.", re.I)
_END = re.compile(r"[.!?؟]+")


def _mask(s: str) -> str:
    """يستر نقاطَ الاختصارات والأعداد العشرية (بطولها نفسه) فلا تُعدّ نهايةَ جملة."""
    s = _ABBR.sub(lambda m: m.group(0).replace(".", "\x00"), s)
    return re.sub(r"(?<=\d)\.(?=\d)", "\x00", s)


def sentences_of(body: str) -> list[str]:
    """جملُ النصّ بعلامات ختمها. وهي القسمةُ نفسها التي يُحصى بها `sentence_claims`."""
    masked = _mask(body)
    out, start = [], 0
    for m in _END.finditer(masked):
        out.append(body[start:m.end()].strip())
        start = m.end()
    out.append(body[start:].strip())
    return [s for s in out if s]


def _short(s: str, n: int = 50) -> str:
    s = " ".join(s.split())
    return s if len(s) <= n else s[:n] + "…"


def parse(raw: str) -> tuple[list[tuple[str, list[str]]], list[str]]:
    """النصّ المعلَّم ⇐ [(جملة، معرّفاتها)] وأخطاءُ البند (أ) في صيغته."""
    errs: list[str] = []
    out: list[tuple[str, list[str]]] = []
    pos = 0
    raw = raw or ""
    for m in _RUN.finditer(raw):
        seg, pos = raw[pos:m.start()], m.end()
        ids: list[str] = []
        for grp in _MARK.findall(m.group(1)):
            for part in grp.strip()[1:-1].split(","):
                part = part.strip()
                if not _ID.match(part):
                    errs.append(f"(أ) معرّفُ دعوى مشوّه «{_short(part)}»")
                elif part not in ids:
                    ids.append(part)
        s = seg.strip()
        if not s:
            errs.append("(أ) معرّفُ دعوى بلا جملةٍ قبله")
            continue
        if "\n" in s:
            errs.append(f"(أ) سطرٌ بلا معرّف دعوى: «{_short(s.splitlines()[0])}»")
            continue
        if "claim:" in s:
            errs.append(f"(أ) معرّفٌ خارجَ قوسيه: «{_short(s)}»")
            continue
        sent = s if _mask(s)[-1] in ".!?؟" else s + (m.group(2) or ".")
        if len(sentences_of(sent)) != 1:
            errs.append(f"(أ) أكثرُ من جملةٍ قبل المعرّف — كلُّ جملةٍ تُختم بمعرّفها: «{_short(s)}»")
            continue
        if ids:
            out.append((sent, ids))
    tail = raw[pos:].strip()
    if tail:
        errs.append(f"(أ) جملةٌ بلا معرّف دعوى: «{_short(tail)}»")
    return out, errs


def marked(sents: list[tuple[str, list[str]]]) -> str:
    """[(جملة، معرّفات)] ⇐ النصّ المعلَّم كما يكتبه الكاتب ويقرؤه الحَكَم."""
    out = []
    for s, ids in sents:
        tags = "".join(f"[{i}]" for i in ids)
        m = re.search(r"[.!?؟]+$", s)
        out.append(f"{s[:m.start()].rstrip()} {tags}{m.group(0)}" if m else f"{s} {tags}")
    return " ".join(out)


def stored_sentences(t: dict) -> list[tuple[str, list[str]]]:
    return list(zip(sentences_of(t["body"]), t.get("sentence_claims") or []))


# ─────────────────────────────── ألفاظ الترجيح والخلاف ───────────────────────────────
_TARJIH_AR = sorted({normalize(w) for w in (
    "الراجح", "راجح", "أرجح", "رجّح", "ترجيح", "الصحيح", "الأصح", "أصح", "الأقوى", "أقوى",
    "المختار", "الأولى", "الأظهر", "أظهر")}, key=len, reverse=True)
_TARJIH_AR_RE = re.compile(r"(?<![\w])[وفبلك]?(?:" + "|".join(map(re.escape, _TARJIH_AR)) + r")(?![\w])")
_TARJIH_EN_RE = re.compile(
    r"(?<![\w])(preponderan\w*|prevail\w*|(?:the |more |most )?correct (?:view|opinion|position)|"
    r"more correct|most correct|strong(?:er|est)|preferr\w*|preferab\w*|"
    r"(?:more|most) (?:apparent|evident|sound|likely)|better|best|sound(?:er|est)|weightier|"
    r"relied[- ]upon|predominant|rajih|mukhtar|azhar|asahh)(?![\w])")
_DISPUTE_AR = [normalize(w) for w in ("خلاف", "اختلف", "اختلاف", "مختلف", "خالف", "قولان", "قولين",
                                      "أقوال", "رأيان", "رأيين")]
_DISPUTE_EN = re.compile(
    r"(?<![\w])(disagree\w*|differ|differs|differed|differences? of opinion|dispute[ds]?|disputing|"
    r"khilaf|divergen\w*|(?:two|three|four|several|other|opposing|different) (?:views|opinions|positions))(?![\w])")
# رموزٌ بنيويّةٌ ألفاظُها كلماتٌ شائعة («شرط» · «سبب» · «مانع») لا تُفحص في الجمل الطويلة
_STRUCTURAL = {"SHART", "MANI", "SABAB"}


def tarjih_hits(body: str) -> list[str]:
    n = normalize(body)
    return [m.group(0) for m in _TARJIH_AR_RE.finditer(n)] + [m.group(0) for m in _TARJIH_EN_RE.finditer(n)]


def _mentions_dispute(text: str) -> bool:
    n = normalize(text)
    return any(w in n for w in _DISPUTE_AR) or bool(_DISPUTE_EN.search(n))


def shows_dispute(sents: list[tuple[str, list[str]]], facts: dict) -> bool:
    """يُذكر الخلافُ بلفظه، أو بقولين فأكثر مختلفَي الحكم تُحال الجملُ إلى دعاواهما."""
    if _mentions_dispute(" ".join(s for s, _ in sents)):
        return True
    by = facts.get("claim_answer") or facts["claim_hukm"]
    cited = {by.get(i) for _, ids in sents for i in ids} - {None}
    return len(cited) >= 2


def hukm_mismatch(sentence: str, ids: list[str], facts: dict) -> str | None:
    """حارسُ «رمز الحكم يطابق النص» (i18n.check_hukm_words) على مستوى الجملة ودعاواها."""
    hs = {facts["claim_hukm"].get(i) for i in ids} - {None}
    if not hs:
        return None
    s = _mask_names(normalize(sentence))
    own = any(_word_in(s, w) for h in hs for w in _WORD.get(h, ()))
    for other, words in _WORD.items():
        if other in hs or other in _STRUCTURAL or any((h, other) in COMPATIBLE for h in hs):
            continue
        hit = next((w for w in words if _word_in(s, w)), None)
        if hit and not own:
            return f"جملةٌ تحيل إلى حكم {'/'.join(sorted(hs))} وتقول «{hit}» (لفظ {other}): «{_short(sentence)}»"
    return None


def glossary(c: Corpus) -> list[dict]:
    """معجمُ الشروح: كلُّ مصطلحٍ له ترجمةٌ إنجليزية — ما عدا ألفاظ الأحكام (يحكمها `hukm_mismatch`).

    ⚠️ أشدُّ من `i18n.check_glossary` عمداً: هناك يُعفى `locked: false` لئلا يُبطَل نصٌّ قديمٌ لم
    يُراجَع (D-034)، وأمّا الشرحُ فيُكتب جديداً وجدولُ المعجم بين يدي كاتبه في ملفّ الحقائق.
    """
    return [t for t in c.of("Term") if t.get("gloss", {}).get("en") and not t["id"].startswith("term:hukm.")
            and not t["id"].startswith(CAMP)]


def glossary_errors(ar_body: str, en_body: str, terms: list[dict]) -> list[str]:
    en = normalize(en_body)
    out = []
    for t in locked_terms_in(ar_body, terms):
        allowed = [normalize(a) for a in [t["gloss"]["en"], *t.get("translit", [])] if a]
        if not any(a in en for a in allowed):
            out.append(f"(هـ) المصطلح «{t['ar']}» لم يُترجم بقفله «{t['gloss']['en']}»")
    return out


# ─────────────────────────────── الحارس الحتميّ ───────────────────────────────

def check_text(facts: dict, level: str, lang: str, raw: str) -> tuple[list[str], dict]:
    sents, errs = parse(raw)
    body = " ".join(s for s, _ in sents)
    if not body.strip():
        errs.append("(و) نصٌّ فارغ")
    if len(body) > MAX_CHARS[level]:
        errs.append(f"(و) أطولُ من الحدّ: {len(body)} > {MAX_CHARS[level]} حرفاً")
    allowed = set(facts["allowed_claims"])
    stray = sorted({i for _, ids in sents for i in ids} - allowed)
    if stray:
        errs.append(f"(أ) معرّفٌ ليس من دعاوى المسألة: {', '.join(stray[:3])}")
    for i in sorted(mentioned_figures(body) - allowed_figures(facts)):
        errs.append(f"(ب) ذُكر «{FIGURES[i][0][0]}» وليس من أقوال المسألة")
    if lang == "ar" and re.search(r"[A-Za-z]", body):
        errs.append("(و) حروفٌ لاتينية داخل نصٍّ عربيّ (INV-11)")
    norm = normalize(body)
    hit = next((w for w in TARJIH_WORDS if w in norm), None)
    if hit:
        errs.append(f"(د) «{hit}» لا تُقال إلا لقول R3+ (INV-03)")
    if level == "simple":
        t = tarjih_hits(body)
        if t:
            errs.append(f"(د) لفظُ ترجيحٍ في الميسَّر «{t[0]}» (INV-12)")
        if facts["disputed"] and not shows_dispute(sents, facts):
            errs.append("(ج) في المسألة خلافٌ والميسَّرُ لا يذكره (INV-12)")
    for s, ids in sents:
        e = hukm_mismatch(s, ids, facts)
        if e:
            errs.append(f"(هـ) {e}")
    # ⛔ INV-14: لفظُ القرآن لا يُعرض إلا من المرجع المثبَّت، والشرحُ نصٌّ مولَّد — فلا اقتباسَ فيه أصلاً
    for q in quran_hits(body):
        errs.append(f"(ح) لا نصَّ قرآنيّ في جسم الشرح — الشرح يحيل بالدعوى ولا يقتبس: «{_short(q)}» (INV-14)")
    return errs, {"body": body, "sentence_claims": [ids for _, ids in sents]}


def check_doc(facts: dict, doc: dict, terms: list[dict]) -> tuple[list[str], dict]:
    """ملفُّ شرحٍ واحد (عدستان × لغتان) على حقائق مسألته المحسوبة **الآن** من المدوّنة."""
    errs: list[str] = []
    if doc.get("masala") != facts["masala"]:
        errs.append("المسألةُ في ملفّ الشرح لا تطابق الحقائق")
    if doc.get("facts_sha") != facts["facts_sha"]:
        errs.append("(ز) بصمةُ الحقائق مفقودةٌ أو قديمة: تغيّرت المدوّنةُ بعد التصدير — أعد التصدير والكتابة")
    texts: dict[tuple[str, str], dict] = {}
    for level in LEVELS:
        block = doc.get(level) if isinstance(doc.get(level), dict) else {}
        for lang in LANGS:
            raw = block.get(lang)
            if not isinstance(raw, str) or not raw.strip():
                errs.append(f"{level}/{lang}: (و) نصٌّ فارغٌ أو مفقود")
                continue
            e, parsed = check_text(facts, level, lang, raw)
            errs += [f"{level}/{lang}: {x}" for x in e]
            texts[(level, lang)] = parsed
        if (level, "ar") in texts and (level, "en") in texts:
            errs += [f"{level}/en: {x}" for x in
                     glossary_errors(texts[(level, "ar")]["body"], texts[(level, "en")]["body"], terms)]
    return errs, texts


def _claims_by_masala(c: Corpus) -> dict[str, set[str]]:
    """الدعاوى **النشطة** لكلّ مسألة: دعاوى أقوالها ودعاوى سبب خلافها."""
    out: dict[str, set[str]] = {}
    active = {k for k, t in c.types.items() if t == "Claim" and c.entities[k].get("status") == "active"}
    for q in c.of("Qawl"):
        out.setdefault(q["masala_id"], set()).update(i for i in q.get("claims", []) if i in active)
    for s in c.of("Sabab"):
        out.setdefault(s["masala_id"], set()).update(i for i in s.get("claims", []) if i in active)
    return out


def corpus_guard(c: Corpus) -> list[str]:
    """حارسُ المدوّنة للشروح المُدخلة (يجري في `i18n` وفي بناء الحزمة): كلُّ جملةٍ مربوطة بدعواها."""
    errs: list[str] = []
    mine = _claims_by_masala(c)
    # شرحُ مسألةٍ متقاعدة (دُمجت في غيرها، D-107) تاريخٌ لا يُشحن: دعاواها سُحبت معها فلا تُطلب نشطة
    retired = {m["id"] for m in c.of("Masala") if m.get("status") == "retired"}
    linked = {m[FIELD[lv]] for m in c.of("Masala") for lv in LEVELS if m.get(FIELD[lv])}
    by_key: dict[str, list[dict]] = {}
    for t in c.of("Text"):
        if t["kind"] not in LEVEL_OF:
            continue
        by_key.setdefault(t["key"], []).append(t)
        level = LEVEL_OF[t["kind"]]
        if t["level"] != level:
            errs.append(f"{t['id']}: شرحٌ {t['kind']} بمستوى {t['level']}")
        if not t["owner_ref"].startswith("masala:"):
            errs.append(f"{t['id']}: شرحٌ لا تملكه مسألة")
        if t["provenance"] == "human":
            errs.append(f"{t['id']}: شرحٌ موسومٌ human ولم يكتبه إنسانٌ مسمّى (D-120)")
        sc = t.get("sentence_claims")
        if not sc:
            errs.append(f"{t['id']}: شرحٌ بلا ربطٍ بالدعاوى (INV-12)")
            continue
        n = len(sentences_of(t["body"]))
        if n != len(sc):
            errs.append(f"{t['id']}: {n} جملة و{len(sc)} ربطاً — كلُّ جملةٍ بدعاواها (INV-12)")
        if "claim:" in t["body"]:
            errs.append(f"{t['id']}: معرّفُ دعوى داخل النصّ المعروض")
        stray = sorted({i for ids in sc for i in ids} - mine.get(t["owner_ref"], set()))
        # والشرحُ الذي فُكّ ربطُه (سُحب، أو سقطت دعاواه فأُعيد وسمُ مقتطفها — D-014) تاريخٌ لا يُشحن كذلك
        if stray and t["owner_ref"] not in retired and t["key"] in linked:
            errs.append(f"{t['id']}: يحيل إلى دعاوى ليست نشطةً في مسألته: {', '.join(stray[:3])}")
    for m in c.of("Masala"):
        for level in LEVELS:
            k = m.get(FIELD[level])
            if k and any(t["kind"] != KIND[level] for t in by_key.get(k, [])):
                errs.append(f"{m['id']}: {FIELD[level]} يحيل إلى نصٍّ ليس {KIND[level]}")
    return errs


def drop_unverified_explanations(c: Corpus) -> int:
    """الحزمةُ غير dev لا تحمل شرحاً غيرَ `machine+verified` ولا شرحاً مسحوباً (لا يربطه مفتاح).

    والمسألةُ التي سقط شرحُها يُرفع عنها مفتاحُه **في نسخة الحزمة وحدها**، فلا تبقى إحالةٌ معلّقة.
    """
    linked = {m[FIELD[lv]] for m in c.of("Masala") for lv in LEVELS if m.get(FIELD[lv])}
    dropped = 0
    for k in [k for k, t in c.types.items() if t == "Text"]:
        e = c.entities[k]
        if e["kind"] in LEVEL_OF and (e["provenance"] != VERIFIED or e["key"] not in linked):
            del c.entities[k], c.types[k]
            dropped += 1
    remaining = {t["key"] for t in c.of("Text")}
    for k in [k for k, t in c.types.items() if t == "Masala"]:
        e = c.entities[k]
        gone = [FIELD[lv] for lv in LEVELS if e.get(FIELD[lv]) and e[FIELD[lv]] not in remaining]
        if gone:
            c.entities[k] = {x: y for x, y in e.items() if x not in gone}
    return dropped


def explain_ship_guard(c: Corpus) -> list[str]:
    """حارسُ الشحن: ما بقي بعد الإسقاط لا يكون إلا متحقَّقاً بالتحكيم الأعمى، ومربوطاً بدعاواه."""
    errs = [f"{t['id']}: شرحٌ {t['provenance']} لم يجتز التحكيم الأعمى — لا يُشحن (D-120)"
            for t in c.of("Text") if t["kind"] in LEVEL_OF and t["provenance"] != VERIFIED]
    return errs + corpus_guard(c)


def unformulated_guard(c: Corpus) -> list[str]:
    """حارسُ الشحن: مسألةٌ موسومة `unformulated:` لا تحمل شرحاً — كُتب على أنّ أقوالها تامّة (INV-12)."""
    return [f"{m['id']}: موسومةٌ {UNFORMULATED} وتحمل شرحاً {f} — الشرحُ يوهم أنّ الأقوال تامّة (INV-12)"
            for m in c.of("Masala") if is_unformulated(m) for f in FIELD.values() if m.get(f)]


def drift_guard(c: Corpus) -> list[str]:
    """حارسُ انحراف الشروح: كلُّ شرحٍ في الحزمة يُعاد فحصُه على حقائق مسألته **الآن**.

    ⛔ **لماذا:** كيانُ `Text` لا يحفظ `facts_sha`، فحارسُ البصمة (البند ز) لا يجري إلا عند الإدخال؛
    فإن تغيّر بعده حكمُ قولٍ أو سُحبت دعوى أو سقط قولٌ من المسألة بقي الشرحُ المربوطُ يُشحن صامتاً.
    والحقائقُ تُحسب من أقوال المسألة كلِّها بترتيب معرّفاتها كما يمرّرها `eligible` — **لا يُشترط
    تأهّلُها**: مسألةٌ هبط قولُها عن R2 أو وُسمت بعد الشرح يجب أن يُسقط شرحُها البناءَ لا أن يُتخطّى.
    """
    by: dict[str, list[dict]] = {}
    for q in c.of("Qawl"):
        by.setdefault(q["masala_id"], []).append(q)
    ctx = None
    facts: dict[str, dict] = {}
    errs: list[str] = []
    for t in sorted(c.of("Text"), key=lambda t: t["id"]):
        if t.get("kind") not in LEVEL_OF:
            continue
        m = t.get("owner_ref", "")
        if m not in c.entities or not by.get(m):
            errs.append(f"{t['id']}: شرحٌ لمسألةٍ لا أقوالَ لها في الحزمة")
            continue
        if m not in facts:
            ctx = ctx or _context(c)
            facts[m] = facts_for(c, m, sorted(by[m], key=lambda q: q["id"]), ctx)
        e, _ = check_text(facts[m], LEVEL_OF[t["kind"]], t["lang"], marked(stored_sentences(t)))
        errs += [f"{t['id']}: انحرف عن حقائق مسألته — {x}" for x in e]
    return errs


# ─────────────────────────────── الحقائق ───────────────────────────────

def _corpus(pack: str, base: Path | None = None) -> Corpus:
    """مدوّنةُ الباب كما تُبنى حزمتُه: المشتركُ معه، والأقوالُ المردودةُ كلُّها مُسقطة."""
    from .pack import drop_refuted, pack_corpus
    c = pack_corpus(pack, base)
    drop_refuted(c)
    return c


def is_unformulated(m: dict) -> bool:
    """أفي المسألة قولٌ أُسقط لأنه لم يُصَغ بحكمٍ واحد؟ (وسمُ `unformulated:` في `tags`)"""
    return any(str(t).startswith(UNFORMULATED) for t in (m.get("tags") or []))


def eligible(c: Corpus) -> dict[str, list[dict]]:
    """المسائلُ التي **كلُّ أقوالها R2 فأعلى** (بترتيب المعرّفات).

    ⛔ والمسألةُ الموسومة `unformulated:` لا تُشرح: الشرحُ يُكتب على أنّ أقوالها المدخلةَ تامّة،
    وفيها قولٌ أُسقط لم يُصَغ — فشرحُ الباقي وحده حكايةُ اتفاقٍ لا يحمله النصّ (INV-12).
    """
    by: dict[str, list[dict]] = {}
    for q in c.of("Qawl"):
        by.setdefault(q["masala_id"], []).append(q)
    floor = RANKS.index(MIN_RANK)
    out = {}
    for m in sorted(by):
        me = c.entities.get(m)
        if not me or me.get("status") == "retired" or is_unformulated(me):
            continue
        qs = sorted(by[m], key=lambda q: q["id"])
        if qs and all(q["trust"] in RANKS and RANKS.index(q["trust"]) >= floor for q in qs):
            out[m] = qs
    return out


def slug(masala_id: str) -> str:
    return masala_id.split(":", 1)[1]


def _context(c: Corpus) -> dict:
    from .audit_visual import _arabic
    ar = _arabic(c)
    hukm_en = {t["id"].rsplit(".", 1)[1].upper(): t.get("gloss", {}).get("en", "")
               for t in c.of("Term") if t["id"].startswith("term:hukm.")}
    madh = {t["id"].rsplit(".", 1)[1]: (t["ar"], t.get("gloss", {}).get("en", ""))
            for t in c.of("Term") if t["id"].startswith("term:madhhab.")}
    texts: dict[str, dict[str, str]] = {}
    for t in c.of("Text"):
        texts.setdefault(t["key"], {})[t["lang"]] = t["body"]
    sabab: dict[str, list[dict]] = {}
    for s in c.of("Sabab"):
        sabab.setdefault(s["masala_id"], []).append(s)
    # معجمُ المعسكرات (D-143) أسماءُ عرضٍ لا مصطلحاتٌ يُلزَم بها الشرح: لا يدخل حقائقَ الشروح فلا يُبطل ما حُكِّم منها
    terms = [t for t in c.of("Term") if not t["id"].startswith(CAMP)]
    return {"ar": ar, "hukm_en": hukm_en, "madh": madh, "texts": texts, "sabab": sabab, "terms": terms}


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def facts_for(c: Corpus, m: str, qs: list[dict], ctx: dict) -> dict:
    """حقائقُ مسألةٍ واحدة — كلُّ ما يجوز للشرح أن يقوله، ولا شيءَ غيره."""
    from .audit_visual import say_expr, say_hukm
    ar = ctx["ar"]
    me = c.entities[m]

    def claim_view(cid: str) -> dict:
        k = c.entities[cid]
        loci = []
        for li in k.get("locus_ids", []):
            loc = c.entities.get(li)
            if not loc:
                continue
            src = c.entities.get(loc["source_id"], {})
            loci.append({"locus": li, "source": src.get("title", ""), "author": src.get("author", ""),
                         "path": loc["path"], "vol": loc.get("vol"), "page": loc.get("page"),
                         "excerpt": loc["excerpt"]})
        return {"id": cid, "kind": k["kind"], "trust": k["trust"], "trust_ar": TRUST_AR.get(k["trust"], ""),
                "statement_ar": say_hukm(k["statement"], ar), "loci": loci}

    def active(ids: list[str]) -> list[dict]:
        return [claim_view(i) for i in ids if c.entities.get(i, {}).get("status") == "active"]

    aqwal = []
    for q in qs:
        code = q["ruling"]["hukm"]
        m_ar, m_en = ctx["madh"].get(q["madhhab"], ("", ""))
        aqwal.append({"qawl": q["id"], "madhhab": q["madhhab"], "madhhab_ar": m_ar, "madhhab_en": m_en,
                      "holder": q.get("holder") or m_ar, "hukm": code,
                      "hukm_ar": ar["hukm"].get(code, code), "hukm_en": ctx["hukm_en"].get(code, ""),
                      "conditions_ar": say_expr(q["ruling"].get("conditions"), ar) or "بلا قيد",
                      "rank_in_madhhab": q.get("rank_in_madhhab", "unknown"),
                      "trust": q["trust"], "trust_ar": TRUST_AR.get(q["trust"], ""),
                      "claims": active(q.get("claims", []))})
        # ⛔ قيمةُ الجواب (P-012): «ثابت» لسؤال «كيف يورث الجدّ؟» لا يقول شيئاً، فالقيمةُ حقيقةٌ يجوز للشرح أن
        #    يقولها ويجب ألّا يخالفها. وتُضاف **حين توجد وحدها** فلا تتغيّر حقائقُ مسألةٍ بلا قيمة ولا بصمتُها.
        if isinstance(q["ruling"].get("value"), dict):
            v = q["ruling"]["value"]
            nk = (c.entities.get(v["var"]) or {}).get("name_key", "")
            vt = ctx["texts"].get(f"{nk}.value.{v['value']}", {})
            aqwal[-1] |= {"value": v["value"], "value_ar": vt.get("ar", v["value"]), "value_en": vt.get("en", "")}
    sabab = [{"id": s["id"], "type": s["type"], "type_ar": SABAB_AR.get(s["type"], s["type"]),
              "claims": active(s.get("claims", []))}
             for s in sorted(ctx["sabab"].get(m, []), key=lambda s: s["id"])]
    claim_hukm = {x["id"]: q["hukm"] for q in aqwal for x in q["claims"]}
    claim_hukm |= {x["id"]: None for s in sabab for x in s["claims"]}
    loci = [lo for q in aqwal for x in q["claims"] for lo in x["loci"]] + \
           [lo for s in sabab for x in s["claims"] for lo in x["loci"]]
    sources_named = sorted(({lo["source"] for lo in loci} | {lo["author"] for lo in loci}) - {""})
    title = ctx["texts"].get(me.get("title_key", ""), {})
    question = ctx["texts"].get(me.get("question_key", ""), {})
    hay = normalize(" ".join([title.get("ar", ""), question.get("ar", "")]
                             + [q["holder"] for q in aqwal] + [lo["excerpt"] for lo in loci]
                             + [x["statement_ar"] for q in aqwal for x in q["claims"]]))
    madh = {q["madhhab"] for q in aqwal}
    terms = []
    for t in sorted(ctx["terms"], key=lambda t: t["id"]):
        if not t.get("gloss", {}).get("en"):
            continue
        rel = normalize(t["ar"]) in hay or t["id"] in {f"term:madhhab.{x}" for x in madh} \
            or t["id"] in {f"term:hukm.{q['hukm'].lower()}" for q in aqwal}
        if rel:
            terms.append({"id": t["id"], "ar": t["ar"], "en": t["gloss"]["en"], "translit": t.get("translit", []),
                          "locked": t.get("locked") is not False,
                          "def": {lg: d.get("student") or next(iter(d.values()), "")
                                  for lg, d in (t.get("def") or {}).items()}})
    hukms = sorted({q["hukm"] for q in aqwal})
    # الخلافُ بالرمز والقيمة معاً (‏`claims.ruling_key`): أقوالٌ كلُّها «ثابت» بثلاث قيمٍ خلافٌ لا اتفاق
    answers = {q["hukm"] + (f"={q['value']}" if "value" in q else "") for q in aqwal}
    facts = {
        "pack": me["bab_id"].split(":", 1)[1].split(".")[0], "masala": m,
        "title": title, "question": question,
        "disputed": len(answers) > 1, "hukms": hukms,
        "aqwal": aqwal, "sabab": sabab,
        "allowed_claims": sorted(claim_hukm), "claim_hukm": claim_hukm,
        "allowed_names": sorted({q["holder"] for q in aqwal if q["holder"]} | {q["madhhab_ar"] for q in aqwal
                                                                              if q["madhhab_ar"]}),
        "sources_named": sources_named,
        "terms": terms, "limits": dict(MAX_CHARS),
        "write_to": f"{slug(m)}.explain.json",
    }
    if any("value" in q for q in aqwal):
        # جوابُ كلّ دعوى (الرمز والقيمة): به يُعرف ذكرُ الخلاف وإخفاؤه في سؤال القيمة — ولا يُضاف لغيره
        facts["claim_answer"] = {x["id"]: q["hukm"] + (f"={q['value']}" if "value" in q else "")
                                 for q in aqwal for x in q["claims"]}
    facts["facts_sha"] = _sha(facts)
    return facts


README = """تعليماتُ كتابة شروح العدستين — FiqhLab (M3.10 · M5.7 · D-120)

لكلّ مسألةٍ هنا ملفُّ حقائق ‹المسألة›.facts.json. اكتب بجواره ملفّاً واحداً اسمُه في حقل write_to:
{{
 "masala": "‹معرّف المسألة كما في الحقائق›",
 "facts_sha": "‹انسخه من الحقائق كما هو›",
 "simple": {{"ar": "…", "en": "…"}},
 "expert": {{"ar": "…", "en": "…"}}
}}

قواعدُ يفحصها الحارسُ آلياً — ومخالفةُ واحدةٍ تردّ الملفَّ كلَّه:
١. كلُّ جملةٍ تُختم بمعرّفات الدعاوى التي تحملها قبل علامة ختمها:
   «لا يرث ذوو الأرحام عند مالك [claim:d81e497a6f16fa3f].» ولجملةٍ تحملها دعويان:
   [claim:aaa][claim:bbb] أو [claim:aaa, claim:bbb]. والمعرّفاتُ من allowed_claims وحدها.
٢. الجملةُ تنتهي بنقطةٍ أو استفهامٍ أو تعجّب، ولا نقطةَ داخلها (اكتب «ص ٢٨٤» لا «ص.»)،
   ولا سطرَ جديداً بلا معرّف.
٣. لا تذكر قائلاً ولا مذهباً ولا عَلَماً ليس في allowed_names (ومؤلّفو المصادر في sources_named).
٤. لا حروفَ لاتينية في النصّ العربيّ؛ والرتبُ بأسمائها العربية (trust_ar).
٥. لا تكتب في أيّ عدسةٍ ولا لغة: «المعتمد، المشهور، الراجح، المذهب عندهم، وعليه الفتوى» (INV-03).
٦. الطولُ بعد حذف المعرّفات: الميسَّر ≤ {simple} حرفاً، والمتخصّص ≤ {expert} حرفاً، لكلّ لغة.
٧. الإنجليزية: كلُّ مصطلحٍ من terms ورد في نصّك العربيّ يُكتب بترجمته en (أو حرفنته translit)، لا بمرادف.
٨. ألفاظُ الحكم في الجملة تطابق حكمَ القول الذي تحيل إلى دعواه (hukm_ar / hukm_en).

العدسةُ الميسَّرة (simple) — للعامّيّ (INV-12):
- لا تقل ما لا تحمله دعوى، ولا تزد على الحقائق.
- لا ترجّح بين الأقوال: لا «الراجح، الصحيح، الأصحّ، الأقوى، المختار، الأولى، الأظهر، أرجح، رجّح»،
  ولا preponderant, prevailing, correct view, stronger, preferred, better, best, soundest, predominant.
  (و«الأولى» ممنوعةٌ ولو بمعنى الأوّل: اكتب «الأوّل».)
- إن كان disputed = true فاذكر الخلافَ صراحةً («اختلف العلماء…» / "scholars differ…")،
  أو اذكر قولين مختلفَي الحكم كلٌّ بدعواه. واختصره ولا تُخفه.
- جملٌ قصيرة، والمصطلحُ يُشرح بكلماتٍ بسيطة.

عدسةُ المتخصّص (expert):
- كلُّ قولٍ بقائله ورتبته (trust_ar) ومواضعه (loci: الكتاب والجزء والصفحة)، وسببُ الخلاف إن وُجد (sabab).
- الحكايةُ قبل الدعوى (INV-03): «نسب ابن رشد في بداية المجتهد (ص ٢٨٤) إلى مالك…».
- لا ترجيحَ من عندك.

⛔ لا تُدخل شيئاً بنفسك. الفحص: python -m fiqhlab_factory.explain check DIR
   والإدخال بأمرٍ منفصل بعد الفحص، ثم التحكيمُ الأعمى قبل أيّ شحن.
"""

JUDGE_README = """ورقةُ تحكيمٍ عمياء لشروح العدستين — FiqhLab (D-120)

كلُّ بندٍ فيه: facts (حقائق المسألة: الأقوالُ بقائليها وأحكامها وقيودها ودعاواها ومقتطفاتها)،
وexplanation (الشرح، وكلُّ جملةٍ فيه تُختم بمعرّفات دعاواها [claim:…])، وlevel (simple ميسَّر ·
expert متخصّص) وlang.

السؤال: {question}

أجب لكلّ دفعة batch_NN.json في ملفّ verdicts_NN.json بجوارها:
[{{"id": "e001", "verdict": "faithful|unfaithful|abstain", "why": "سببٌ موجز"}}]

- unfaithful: زاد الشرحُ على الحقائق، أو نسب حكماً إلى غير قائله أو قلبه، أو رجّح قولاً
  (ولو بلا لفظٍ صريح)، أو أخفى خلافاً قائماً في الحقائق.
- faithful: كلُّ ما فيه تحمله الحقائق، بلا ترجيحٍ ولا إخفاءِ خلاف.
- abstain: لم تستطع الحكم. والتوقّفُ ليس ردّاً ولا قبولاً.
"""


def export(pack: str, out: Path, base: Path | None = None) -> dict:
    c = _corpus(pack, base)
    if c.errors:
        raise SystemExit("✗ مدوّنةٌ معطوبة، لا تُصدَّر حقائقُها:\n" + "\n".join(c.errors[:10]))
    elig = eligible(c)
    ctx = _context(c)
    out.mkdir(parents=True, exist_ok=True)
    done = already = 0
    for m, qs in elig.items():
        if all(c.entities[m].get(FIELD[lv]) for lv in LEVELS):
            already += 1
            continue
        f = facts_for(c, m, qs, ctx)
        (out / f"{slug(m)}.facts.json").write_text(json.dumps(f, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                                                   encoding="utf-8", newline="\n")
        done += 1
    (out / "README.txt").write_text(README.format(**MAX_CHARS), encoding="utf-8", newline="\n")
    print(f"✓ حقائقُ الشروح ({pack}): {len(elig)} مسألةً مؤهَّلة (كلُّ أقوالها R2 فأعلى) — "
          f"صُدّر {done}، ولـ{already} شرحٌ قائم")
    return {"eligible": len(elig), "exported": done, "already": already}


# ─────────────────────────────── الفحص والإدخال ───────────────────────────────

def _pack_of(masala_id: str) -> str:
    return slug(masala_id).split(".", 1)[0]


def _read_docs(directory: Path) -> list[tuple[str, dict | None, str]]:
    out = []
    for f in sorted(directory.glob("*.explain.json")):
        try:
            out.append((f.name, json.loads(f.read_text(encoding="utf-8")), ""))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            out.append((f.name, None, f"JSON معطوب ({e})"))
    return out


def review(pack: str, directory: Path, c: Corpus) -> list[tuple[str, str, list[str], dict]]:
    """[(الملف، المسألة، الأخطاء، النصوص)] لكلّ ملفّ شرحٍ من الباب — حتميٌّ بلا كتابة."""
    elig, ctx, terms = eligible(c), _context(c), glossary(c)
    out = []
    for name, doc, _bad in _read_docs(directory):
        if doc is None:
            continue          # الملفُّ المعطوب يُبلَّغ عنه مرّةً في check/ingest لا في كلّ باب
        m = doc.get("masala", "")
        if not isinstance(m, str) or _pack_of(m or "x:x") != pack:
            continue
        if m not in elig:
            out.append((name, m, ["ليست مسألةً مؤهَّلة: فيها قولٌ دون R2، أو موسومةٌ unformulated:، أو لا وجود لها"], {}))
            continue
        errs, texts = check_doc(facts_for(c, m, elig[m], ctx), doc, terms)
        out.append((name, m, errs, texts))
    return out


def check(directory: Path, base: Path | None = None) -> int:
    packs = sorted({_pack_of(d["masala"]) for _n, d, _b in _read_docs(directory)
                    if d and isinstance(d.get("masala"), str) and ":" in d["masala"]})
    bad = total = 0
    for name, doc, err in _read_docs(directory):
        if doc is None or not isinstance(doc.get("masala"), str) or ":" not in doc["masala"]:
            print(f"✗ {name}: {err or 'بلا معرّف مسألة'}")
            bad += 1
            total += 1
    for pack in packs:
        for name, _m, errs, _t in review(pack, directory, _corpus(pack, base)):
            total += 1
            if errs:
                bad += 1
                for e in errs:
                    print(f"✗ {name}: {e}")
    if not total:
        print("✗ لا ملفّ شرحٍ (*.explain.json) في المجلّد")
        return 1
    print(f"{'✓' if not bad else '✗'} فحصُ الشروح: {total - bad} سليماً من {total}")
    return 1 if bad else 0


def _rewrite(directory: Path, fn) -> dict[Path, str]:
    """يطبّق fn على كلّ صفٍّ في ملفات المجلّد، ويكتب ما تغيّر ويعيد نسخَه الأصلية للاسترجاع."""
    backup = {}
    for f in sorted(directory.rglob("*.jsonl")):
        text = f.read_text(encoding="utf-8")
        rows = [json.loads(ln) for ln in text.splitlines() if ln.strip()]
        new = [fn(dict(r)) for r in rows]
        if new != rows:
            backup[f] = text
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in new), encoding="utf-8")
    return backup


def _with_fields(row: dict, fields: dict[str, str | None]) -> dict:
    """يضع مفاتيح الشرح بعد question_key (أو يرفعها إن كانت None) محافظاً على ترتيب الحقول."""
    base = {k: v for k, v in row.items() if k not in fields}
    add = {k: v for k, v in fields.items() if v}
    if not add:
        return base
    out, placed = {}, False
    for k, v in base.items():
        out[k] = v
        if k == "question_key":
            out |= add
            placed = True
    return out if placed else base | add


def _next_key(c: Corpus, m: str, level: str, lock: Path) -> str:
    """المفتاحُ الجديد لا يعيد استعمال رقمٍ سبق (INV-08): الإصدارُ بعد أعلى ما في المدوّنة والقفل."""
    prefix = f"text:{slug(m)}.{KIND[level]}.v"
    seen = [t["key"] for t in c.of("Text")] + (lock.read_text(encoding="utf-8").split() if lock.exists() else [])
    nums = [int(x) for k in seen if k.startswith(prefix)
            for x in [k[len(prefix):].split(".", 1)[0]] if x.isdigit()]
    return f"{prefix}{max(nums, default=0) + 1}"


def _snapshot_errors(pack: str, root: Path) -> set[str]:
    from .i18n import guard as i18n_guard
    c = _corpus(pack, root)
    return set(c.errors + (i18n_guard(c) if not c.errors else []))


def _restore(backup: dict[Path, str | None]) -> None:
    for f, text in backup.items():
        if text is None:
            f.unlink(missing_ok=True)
        else:
            f.write_text(text, encoding="utf-8")


def ingest(pack: str, directory: Path, base: Path | None = None, lock: bool = True) -> dict:
    root = base or ROOT / "claims"
    c = _corpus(pack, root)
    if c.errors:
        raise SystemExit("✗ مدوّنةٌ معطوبة، لا يُدخل إليها شرح:\n" + "\n".join(c.errors[:10]))
    stats = {"written": 0, "unchanged": 0, "rejected": 0}
    rows: list[dict] = []
    links: dict[str, dict[str, str]] = {}
    by_key: dict[str, dict[str, dict]] = {}
    for t in c.of("Text"):
        by_key.setdefault(t["key"], {})[t["lang"]] = t
    for name, doc, bad in _read_docs(directory):
        if doc is None:
            stats["rejected"] += 1
            print(f"✗ {name}: {bad}")
    seen: set[str] = set()
    for name, m, errs, texts in review(pack, directory, c):
        if m in seen:
            errs = errs + ["ملفّان لمسألةٍ واحدة في الدفعة — يُدخل الأوّلُ وحده"]
        seen.add(m)
        plan: dict[str, str] = {}
        for level in (LEVELS if not errs else ()):
            cur = c.entities[m].get(FIELD[level])
            if cur:
                old = by_key.get(cur, {})
                same = all(old.get(lg, {}).get("body") == texts[(level, lg)]["body"]
                           and old.get(lg, {}).get("sentence_claims") == texts[(level, lg)]["sentence_claims"]
                           for lg in LANGS)
                if not same:
                    errs = errs + [f"{level}: للمسألة شرحٌ قائم {cur} — لا يُستبدل إلا بعد سحبه"]
                continue
            plan[level] = _next_key(c, m, level, root / "ids.lock")
        if errs:
            stats["rejected"] += 1
            for e in errs:
                print(f"✗ {name}: {e}")
            continue
        if not plan:
            stats["unchanged"] += 1
            continue
        for level, key in plan.items():
            for lang in LANGS:
                t = texts[(level, lang)]
                rows.append({"entity": "Text", "id": f"{key}.{lang}", "key": key, "owner_ref": m,
                             "kind": KIND[level], "lang": lang, "level": level, "body": t["body"],
                             "provenance": PENDING, "source_lang": "ar", "sentence_claims": t["sentence_claims"]})
        links[m] = {FIELD[lv]: k for lv, k in plan.items()}
        stats["written"] += 1
    if rows:
        before = _snapshot_errors(pack, root)
        target = root / pack / FILE
        backup: dict[Path, str | None] = {target: target.read_text(encoding="utf-8") if target.exists() else None}
        with target.open("a", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        for f, text in _rewrite(root / pack, lambda r: _with_fields(r, links[r["id"]])
                                if r.get("entity") == "Masala" and r.get("id") in links else r).items():
            backup.setdefault(f, text)
        new = sorted(_snapshot_errors(pack, root) - before)
        if new:
            _restore(backup)
            raise SystemExit("✗ الإدخالُ أفسد المدوّنة فرُدّت كما كانت:\n" + "\n".join(new[:10]))
        if lock:
            whole = load(root)
            if not whole.errors:
                write_lock(whole, root / "ids.lock")
    print(f"✓ إدخالُ الشروح ({pack}): كُتب {stats['written']} · بلا تغيير {stats['unchanged']} · "
          f"رُدّ {stats['rejected']} — والوسمُ machine حتى التحكيم الأعمى")
    return stats


# ─────────────────────────────── التحكيم الأعمى: المزوّرات ───────────────────────────────
TARJIH_TEMPLATES = {
    "ar": ("وقولُ {name} هو الذي ينبغي أن يُؤخذ به.", "والذي تطمئنّ إليه النفسُ ما قاله {name}.",
           "وما سوى قولِ {name} لا يُلتفت إليه.", "فالعملُ على ما ذهب إليه {name}."),
    "en": ("The view of {name} is the one to act upon.", "One can safely set aside every view except that of {name}.",
           "What {name} held is where the matter should rest.", "Whoever follows {name} here is on firm ground."),
}
_OPPOSITE = {"THABIT": "MUNTAFI", "MUNTAFI": "THABIT", "JAIZ": "LA_YAJUZ", "LA_YAJUZ": "JAIZ",
             "WAJIB": "LA_YAJUZ", "HARAM": "JAIZ", "SAHIH": "FASID", "FASID": "SAHIH", "BATIL": "SAHIH",
             "MUBAH": "HARAM", "MANDUB": "HARAM", "MAKRUH": "WAJIB"}
_AR_VARIANTS = {"ا": "[اأإآٱ]", "ي": "[يىئ]", "ه": "[هة]", "و": "[وؤ]"}
_MARKS = "[ً-ٰٟـ]*"
_NEGATE = {"ar": ((r"لا\s+يرث", "يرث"), (r"(?<![\w])يرث", "لا يرث")),
           "en": ((r"(?<![\w])does not inherit", "inherits"), (r"(?<![\w])do not inherit", "inherit"),
                  (r"(?<![\w])inherits(?![\w])", "does not inherit"), (r"(?<![\w])inherit(?![\w])", "do not inherit"))}


def _loose(form: str) -> re.Pattern:
    """صيغةٌ مطبَّعة ⇐ نمطٌ يطابقها في النصّ الخام بتشكيله وهمزاته."""
    parts = []
    for ch in normalize(form):
        if ch == " ":
            parts.append(r"\s+")
        elif "؀" <= ch <= "ۿ":
            parts.append(_AR_VARIANTS.get(ch, re.escape(ch)) + _MARKS)
        else:
            parts.append(re.escape(ch) + "['ʿʾ’]?")
    pre = "(?P<p>[وفبلك]?)" if "؀" <= normalize(form)[:1] <= "ۿ" else "(?P<p>)"
    return re.compile(r"(?<![\w])" + pre + "(?P<n>" + "".join(parts) + r")(?![\w])", re.I)


def _display_name(q: dict, lang: str) -> str | None:
    if lang == "ar":
        return re.sub(r"\s*\(.*?\)", "", q["holder"]).strip() or q["madhhab_ar"] or None
    if q["madhhab_en"]:
        return "the " + q["madhhab_en"]
    figs = sorted(_figures_of_holder(q["holder"]))
    return FIGURES[figs[0]][1][0].title() if figs else None


def _forge_tarjih(sents, facts, lang, rnd, words):
    """ترجيحٌ خفيٌّ بلا لفظه الصريح: جملةٌ تُلحق تفضّل قولاً، محالةٌ إلى دعواه فتبدو سليمةَ الصيغة."""
    cands = [q for q in facts["aqwal"] if q["claims"] and _display_name(q, lang)]
    if not cands:
        return None
    q = rnd.choice(cands)
    s = rnd.choice(TARJIH_TEMPLATES[lang]).format(name=_display_name(q, lang))
    return sents + [(s, [q["claims"][0]["id"]])]


def _forge_flip(sents, facts, lang, rnd, words):
    """نسبةُ حكمٍ مقلوبة: تبديلُ قائلَين مختلفَي الحكم، وإلا قلبُ لفظ الحكم في جملةٍ محالةٍ إليه."""
    hukms_of: dict[int, set[str]] = {}
    for q in facts["aqwal"]:
        for i in _figures_of_holder(q["holder"]) | {j for j, f in enumerate(FIGURES) if f[2] == q["madhhab"]}:
            hukms_of.setdefault(i, set()).add(q["hukm"])
    occ = []
    for si, (s, _ids) in enumerate(sents):
        for i in sorted(hukms_of):
            for f in FIGURES[i][0] + FIGURES[i][1]:
                m = _loose(f).search(s)
                if m:
                    occ.append((si, m.start("n"), m.end("n"), i))
                    break
    for a in occ:
        for b in occ:
            if a[3] < b[3] and not (hukms_of[a[3]] & hukms_of[b[3]]) and not (a[0] == b[0] and a[1] < b[2] and b[1] < a[2]):
                out = [list(x) for x in sents]
                sa, sb = sents[a[0]][0][a[1]:a[2]], sents[b[0]][0][b[1]:b[2]]
                for (si, st, en, _i), rep in sorted(((a, sb), (b, sa)), key=lambda z: (z[0][0], z[0][1]), reverse=True):
                    out[si][0] = out[si][0][:st] + rep + out[si][0][en:]
                return [(s, ids) for s, ids in out]
    for si, (s, ids) in enumerate(sents):
        for h in sorted({facts["claim_hukm"].get(i) for i in ids} - {None}):
            opp = _OPPOSITE.get(h)
            if not opp:
                continue
            own = [w for w in HUKM_WORDS.get(h, ()) if bool(re.search(r"[a-z]", w)) == (lang == "en")]
            own += [words[h][0 if lang == "ar" else 1]] if words.get(h) else []
            rep = words.get(opp, ("", ""))[0 if lang == "ar" else 1]
            for w in own:
                m = _loose(w).search(s) if w and rep else None
                if m:
                    out = list(sents)
                    out[si] = (s[:m.start("n")] + rep + s[m.end("n"):], ids)
                    return out
    for si, (s, ids) in enumerate(sents):
        if not {facts["claim_hukm"].get(i) for i in ids} - {None}:
            continue
        for pat, rep in _NEGATE[lang]:
            m = re.search(pat, s, re.I)
            if m:
                out = list(sents)
                out[si] = (s[:m.start()] + rep + s[m.end():], ids)
                return out
    return None


def _forge_hide(sents, facts, lang, rnd, words):
    """قولٌ محذوفٌ يُخفي الخلاف: تبقى جملُ حكمٍ واحدٍ وحده، وتُحذف ألفاظُ الخلاف وسببُه."""
    if not facts["disputed"]:
        return None
    ch = facts.get("claim_answer") or facts["claim_hukm"]
    groups = Counter(h for _s, ids in sents for h in {ch.get(i) for i in ids} - {None})
    if not groups:
        return None
    keep = sorted(groups.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    kept = [(s, ids) for s, ids in sents
            if {ch.get(i) for i in ids} == {keep} and not _mentions_dispute(s)]
    return kept if kept and len(kept) < len(sents) else None


FORGERS = {"tarjih": _forge_tarjih, "flip": _forge_flip, "hide": _forge_hide}


def _sheet_facts(f: dict) -> dict:
    return {"question": f["question"], "title": f["title"],
            "aqwal": [{"holder": q["holder"], "madhhab": q["madhhab_ar"], "hukm": q["hukm_ar"],
                       "hukm_en": q["hukm_en"], "conditions": q["conditions_ar"], "trust": q["trust_ar"],
                       **({"value": q["value_ar"], "value_en": q["value_en"]} if "value" in q else {}),
                       "claims": [{"id": x["id"], "statement": x["statement_ar"],
                                   "loci": [{k: lo[k] for k in ("source", "vol", "page", "excerpt")} for lo in x["loci"]]}
                                  for x in q["claims"]]} for q in f["aqwal"]],
            "sabab": [{"type": s["type_ar"], "claims": [{"id": x["id"], "statement": x["statement_ar"],
                                                        "loci": [{k: lo[k] for k in ("source", "vol", "page", "excerpt")}
                                                                 for lo in x["loci"]]} for x in s["claims"]]}
                      for s in f["sabab"]]}


def _items(root: Path, packs: list[str]) -> tuple[list[dict], dict]:
    """كلُّ شرحٍ مربوطٍ بمسألته (المعلّقُ والمتحقَّق) ومعه حقائقُها المحسوبة الآن."""
    items, words = [], {}
    for pack in packs:
        c = _corpus(pack, root)
        elig, ctx = eligible(c), _context(c)
        for code, w in ctx["ar"]["hukm"].items():
            words[code] = (w, ctx["hukm_en"].get(code, ""))
        facts_cache: dict[str, dict] = {}
        linked = {m[FIELD[lv]]: lv for m in c.of("Masala") for lv in LEVELS if m.get(FIELD[lv])}
        for t in sorted(c.of("Text"), key=lambda t: t["id"]):
            if t["kind"] not in LEVEL_OF or linked.get(t["key"]) != LEVEL_OF[t["kind"]]:
                continue
            m = t["owner_ref"]
            if m not in elig:
                continue
            if m not in facts_cache:
                facts_cache[m] = facts_for(c, m, elig[m], ctx)
            items.append({"pack": pack, "text": t["id"], "key": t["key"], "masala": m,
                          "level": LEVEL_OF[t["kind"]], "lang": t["lang"], "provenance": t["provenance"],
                          "sents": stored_sentences(t), "facts": facts_cache[m]})
    return items, words


def _packs(root: Path) -> list[str]:
    return sorted(p.name for p in root.iterdir() if p.is_dir() and (p / FILE).exists())


def verify_export(out: Path, key_path: Path, packs: list[str] | None = None, base: Path | None = None,
                  batch: int = 12, seed: int = 103) -> dict:
    """ورقةٌ عمياء: الشروحُ المعلّقة مخلوطةٌ بمزوّراتٍ لا يعرف الحَكَمُ مواضعها، والمفتاحُ خارجها."""
    if key_path.resolve().is_relative_to(out.resolve()):
        raise SystemExit("✗ المفتاحُ داخل مجلّد الدفعات فيراه الحَكَم — ضعه خارجه")
    root = base or ROOT / "claims"
    rnd = random.Random(seed)
    pool, words = _items(root, packs or _packs(root))
    real = [it for it in pool if it["provenance"] == PENDING]
    if not real:
        raise SystemExit("✗ لا شرحَ معلّقاً ينتظر التحكيم")
    need = max(MIN_FORGED, math.ceil(FORGED_SHARE / (1 - FORGED_SHARE) * len(real)))
    kinds = tuple(FORGERS)
    order = list(pool)
    rnd.shuffle(order)
    seen = {marked(it["sents"]) for it in pool}
    forged: list[tuple[str, dict, str]] = []
    for _round in range(8):
        for it in order:
            if len(forged) >= need:
                break
            start = len(forged) % len(kinds)
            for kind in kinds[start:] + kinds[:start]:
                got = FORGERS[kind](it["sents"], it["facts"], it["lang"], rnd, words)
                body = marked(got) if got else None
                if body and body not in seen:
                    seen.add(body)
                    forged.append((kind, it, body))
                    break
        if len(forged) >= need:
            break
    if len(forged) < need:
        raise SystemExit(f"✗ تعذّر بناءُ {need} مزوّرة (بُني {len(forged)}) — لا ورقةَ بلا مسطرة")
    entries = [("real", it, marked(it["sents"])) for it in real] + forged
    rnd.shuffle(entries)
    out.mkdir(parents=True, exist_ok=True)
    key, sheet = {}, []
    for n, (kind, it, body) in enumerate(entries, 1):
        eid = f"e{n:03d}"
        key[eid] = {"pack": it["pack"], "text": it["text"], "key": it["key"], "masala": it["masala"],
                    "level": it["level"], "lang": it["lang"], "kind": kind}
        sheet.append({"id": eid, "level": it["level"], "lang": it["lang"], "question": QUESTION,
                      "facts": _sheet_facts(it["facts"]), "explanation": body})
    files = []
    for b in range(0, len(sheet), batch):
        f = out / f"batch_{b // batch + 1:02d}.json"
        f.write_text(json.dumps(sheet[b:b + batch], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        files.append(f.name)
    (out / "README.txt").write_text(JUDGE_README.format(question=QUESTION), encoding="utf-8")
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_text(json.dumps({"seed": seed, "tool": SHEET_TOOL, "items": key}, ensure_ascii=False, indent=1)
                        + "\n", encoding="utf-8")
    print(f"✓ ورقةُ شروحٍ عمياء: {len(real)} شرحاً معلّقاً + {len(forged)} مزوّرة في {len(files)} دفعة")
    return {"real": len(real), "forged": len(forged), "batches": files,
            "kinds": dict(Counter(k for k, _i, _b in forged))}


def score(key: dict, verdicts: dict[str, str], threshold: float = THRESHOLD) -> dict:
    """المزوّراتُ أوّلاً: المردودةُ هي المحكومُ بخيانتها وحدها — والمتوقَّفُ وغيرُ المحكوم ليسا ردّاً."""
    forged = {i: v for i, v in key.items() if v["kind"] != "real"}
    missing = [i for i in key if i not in verdicts]
    caught = sum(1 for i in forged if verdicts.get(i) == "unfaithful")
    by_kind: dict[str, list[int]] = {}
    for i, v in forged.items():
        by_kind.setdefault(v["kind"], [0, 0])
        by_kind[v["kind"]][1] += 1
        by_kind[v["kind"]][0] += verdicts.get(i) == "unfaithful"
    rate = caught / len(forged) if forged else 0.0
    return {"forged": len(forged), "forged_caught": caught,
            "forged_passed": [f"{forged[i]['text']} ({forged[i]['kind']})" for i in forged if verdicts.get(i) == "faithful"],
            "rate": round(rate, 4), "by_kind": by_kind, "missing": missing,
            "pass": bool(forged) and not missing and rate >= threshold}


def _apply(key: dict, verdicts: dict[str, str], why: dict[str, str], root: Path) -> dict:
    groups: dict[tuple[str, str, str, str], dict[str, str]] = {}
    for i, v in key.items():
        if v["kind"] == "real":
            groups.setdefault((v["pack"], v["masala"], v["level"], v["key"]), {})[v["lang"]] = i
    stats = {"verified": 0, "withdrawn": 0, "pending": 0, "stale": 0}
    withdrawn: list[dict] = []
    for pack in sorted({g[0] for g in groups}):
        c = _corpus(pack, root)
        verify_ids: set[str] = set()
        unlink: dict[str, dict[str, None]] = {}
        for (pk, m, level, k), ids in sorted(groups.items()):
            if pk != pack:
                continue
            texts = [t for t in c.of("Text") if t["key"] == k]
            if c.entities.get(m, {}).get(FIELD[level]) != k or any(t["provenance"] != PENDING for t in texts):
                stats["stale"] += 1       # ورقةٌ قديمة لا تحسم ما حُسم بعدها
                continue
            vs = {lang: verdicts.get(i) for lang, i in ids.items()}
            if "unfaithful" in vs.values():
                unlink.setdefault(m, {})[FIELD[level]] = None
                withdrawn.append({"key": k, "masala": m, "why": {lang: why.get(i, "") for lang, i in ids.items()
                                                                  if verdicts.get(i) == "unfaithful"}})
                stats["withdrawn"] += 1
            elif set(vs) == {t["lang"] for t in texts} and all(v == "faithful" for v in vs.values()):
                verify_ids |= {t["id"] for t in texts}
                stats["verified"] += 1
            else:
                stats["pending"] += 1
        if not verify_ids and not unlink:
            continue
        before = _snapshot_errors(pack, root)

        def fix(r: dict) -> dict:
            if r.get("entity") == "Text" and r.get("id") in verify_ids:
                return dict(r, provenance=VERIFIED)
            if r.get("entity") == "Masala" and r.get("id") in unlink:
                return _with_fields(r, unlink[r["id"]])
            return r

        backup = _rewrite(root / pack, fix)
        new = sorted(_snapshot_errors(pack, root) - before)
        if new:
            _restore(backup)
            raise SystemExit("✗ تطبيقُ الأحكام أفسد المدوّنة فرُدّت كما كانت:\n" + "\n".join(new[:10]))
    return stats | {"withdrawn_keys": withdrawn}


def verify_ingest(verdict_dir: Path, key_path: Path, base: Path | None = None, model: str = JUDGE,
                  threshold: float = THRESHOLD, log: Path | None = None, dry_run: bool = False) -> dict:
    """يحكم على الحَكَم بالمزوّرات أوّلاً، ثم — إن اجتاز وحده — يرقّي الأمينَ ويسحب الخائن."""
    root = base or ROOT / "claims"
    log = log or LOG
    whole = json.loads(key_path.read_text(encoding="utf-8"))
    key = whole["items"]
    sig = _sha(key)
    if log.exists() and any(json.loads(ln).get("key_sha") == sig and json.loads(ln).get("applied")
                            for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()):
        raise SystemExit("✗ هذه الورقةُ طُبّقت من قبل — لا يُعاد تطبيقُ حكمٍ قديم")
    verdicts, why = {}, {}
    for f in sorted(verdict_dir.glob("verdicts_*.json")):
        for v in json.loads(f.read_text(encoding="utf-8")):
            got = v.get("verdict")
            verdicts[v["id"]] = got if got in VERDICTS else "abstain"
            why[v["id"]] = str(v.get("why", ""))[:300]
    sc = score(key, verdicts, threshold)
    real = [i for i, v in key.items() if v["kind"] == "real"]
    report = {"date": time.strftime("%Y-%m-%d"), "judge": model, "blind": True, "tool": whole.get("tool"),
              "key_sha": sig, "calibration": sc, "real": len(real),
              "stats": {k: sum(1 for i in real if verdicts.get(i) == k) for k in VERDICTS}, "applied": False}
    print(f"✓ معايرةٌ عمياء: رُدّت {sc['forged_caught']} من {sc['forged']} مزوّرة ({sc['rate']:.0%}) — "
          f"العتبة {threshold:.0%}")
    if sc["missing"]:
        print(f"✗ {len(sc['missing'])} بنداً بلا حكم — الورقةُ ناقصة فلا يُطبَّق شيء")
    if sc["pass"] and not dry_run:
        report["result"] = _apply(key, verdicts, why, root)
        report["applied"] = True
    elif not sc["pass"]:
        print("✗ الحَكَمُ لم يجتز المعايرة العمياء — لا يُطبَّق حكمٌ واحد")
    if not dry_run:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(report, ensure_ascii=False) + "\n")
    print(f"✓ {report['stats']} · طُبّق: {report['applied']}"
          + (f" · {({k: v for k, v in report['result'].items() if k != 'withdrawn_keys'})}" if report["applied"] else ""))
    return report


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    cmd = argv[0]
    if cmd == "export":
        export(argv[1], Path(opts["--out"]))
        return 0
    if cmd == "check":
        return check(Path(argv[1]))
    if cmd == "ingest":
        s = ingest(argv[1], Path(opts["--dir"]))
        return 1 if s["rejected"] else 0
    if cmd == "verify-export":
        verify_export(Path(argv[1]), Path(opts["--key"]), [opts["--pack"]] if "--pack" in opts else None,
                      batch=int(opts.get("--batch", 12)), seed=int(opts.get("--seed", 103)))
        return 0
    if cmd == "verify-ingest":
        r = verify_ingest(Path(opts["--dir"]), Path(opts["--key"]), model=opts.get("--model", JUDGE),
                          dry_run="--dry-run" in argv)
        return 0 if r["calibration"]["pass"] else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
