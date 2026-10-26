"""ترجيحاتُ العلماء (MT.2 · D-135 · P-014): اختياراتُ ابن تيمية من «الاختيارات الفقهيّة» للبعليّ — حصادٌ حتميّ ثمّ ورقةٌ عمياء.

**ما تسدّه هذه الوحدة:** كتابُ «الاختيارات الفقهيّة» (`src:al-ikhtiyarat-al-fiqhiyya`) جملٌ قصيرةٌ كلُّ واحدةٍ منها
اختيارٌ لشيخ الإسلام في مسألة: «واختار الشيخ…»، «والأظهر…»، «ويجب…»، «ولا يجوز…». فتُقتنص الجملةُ **حرفيّةً من
المخزن** (INV-01)، وتُرشَّح إلى مسألةٍ من مسائل الحزمة **بمطابقةٍ معجميّةٍ حتميّة** (مصطلحاتُ عنوان المسألة وسؤالها
وأسماءُ متغيّراتها بعد `arabic.normalize` وتجريدٍ خفيف)، ويُستنبط حكمُها من ألفاظها (وجوب/جواز/استحباب/كراهة/تحريم…)
فيُرشَّح القولُ الذي حكمُه ذاك إن كان في المسألة قولٌ واحدٌ بهذا الحكم. المخرجُ **مرشّحٌ لا حقيقة**
(`qa/ikhtiyarat_candidates.jsonl`) بدرجةِ ثقةٍ ظاهرةٍ وسببِ ترشيح، حتى يحكم فيه ثلاثةُ حكّامٍ عُمي (`export`/`apply`)
فيُكتب `Locus` + `Claim{kind: ikhtiyar}` + كيانُ `Ikhtiyar` (العالِم `alim:ibn-taymiyya`) برتبة R1.

⛔ دعوى الاختيار **لا تدخل `Qawl.claims`** أبداً (حارسُ `ulama.guard`): مكانُها كيانُ `Ikhtiyar` المستقلّ، فلا ترفع رتبةَ
قولٍ ولا تمسّ ثابتاً. ⛔ ولا نداءَ لنموذجٍ لغويّ في شيءٍ من هذا الملفّ: الحصادُ أنماطٌ، والحكمُ للحكّام.

**الأنماط المدعومة** (على النصّ المطبَّع، وكلُّ نمطٍ مسمّى في حقل `kind`):
- `ikhtara_shaykh`: «واختار الشيخ…» · «واختاره الشيخ» · «وقال/رجّح/نصّ عليه الشيخ/شيخ الإسلام/شيخنا/ابن تيمية».
- `ikhtara`: «واختار جوازَ…» · «والمختار…» · «وهو اختياره» — الفاعلُ في هذا الكتاب الشيخُ ضمناً.
- `azhar`: «والأظهر…» · «والأشبه…» · «والأولى…» · «والأقرب…». · `sahih`: «والصحيح…» · «والأصحّ…» · «والصواب…» · «والمتّجه…».
- أفعالُ الحكم المجرّدة: «ويجب/ويلزم» (`yajib`) · «ولا يجوز/ولا يصحّ» (`la_yajuz`/`la_yasihh`) · «ويجوز/ويباح» (`yajuz`/`yubah`)
  · «ويستحبّ/ويسنّ» (`yustahabb`) · «ويكره» (`yukrah`) · «ويحرم» (`yahrum`) · «ويبطل/ويفسد» وسوالبُها (`la_…`).
  هذه أضعفُ ثقةً (المعاملُ 0.85) لأنّها لا تسمّي الشيخ.
والحكمُ المستنبَط: أوّلُ لفظِ حكمٍ بعد النمط (اسماً أو فعلاً)، مع «لا/عدم/غير» سالبةً («غير مسنون» ⇐ `MUNTAFI`،
«عدم جواز» ⇐ `LA_YAJUZ`)، فإن تلا السالبَ «بل …» أُخذ ما بعد «بل».

**حدودُ الأداة — ما يبقى للمحكّم:**
- جملةٌ بلا مسألةٍ تبلغ العتبة (0.34 من وزن مصطلحات المسألة وبمصطلحَين على الأقلّ) تبقى `unlinked`: تُعرض في الملفّ ولا تدخل الورقة.
- مسألةٌ فيها قولان بالحكم نفسه، أو لا قولَ بالحكم المستنبَط (اختيارٌ خارج الأقوال المُدخلة ⇐ قولٌ `other` لا يكتبه هذا الملفّ)،
  أو جملةٌ بلا لفظِ حكم: تُربط بالمسألة بلا قول (`scope: masala`) ولا تدخل الورقة.
- الاختيارُ المقيَّد («إلا إذا…»، «في روايةٍ») يُحصد بقيده في المقتطف، والحكّامُ يردّون ما لا يطابق القولَ المعروض.
- ما وراء الكتب التي تشهد بها مواضعُ الحزمة (`pack_kitabs`) لا يُحصد، وحواشي المحقّق (`origin ≠ author`) لا تُقرأ.

تشغيل:
  python -m fiqhlab_factory.ikhtiyarat harvest <pack>                                   # حتميّ، بلا شبكة
  python -m fiqhlab_factory.ikhtiyarat export  <pack> --out DIR --key KEY [--seed S] [--forged N] [--limit N]
  python -m fiqhlab_factory.ikhtiyarat apply   <pack> --dir DIR --key KEY [--dry-run]
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from . import sabab as _sb
from .arabic import literal, normalize
from .claims import ROOT, in_kitab, load, pack_kitabs, write_pack_candidates
from .trust import excerpt_hash, load_store

NAME = "ikhtiyarat"
SOURCE = "src:al-ikhtiyarat-al-fiqhiyya"
ALIM = "alim:ibn-taymiyya"
CANDIDATES = ROOT / "qa" / "ikhtiyarat_candidates.jsonl"
REJECTED = "اختيارٌ منسوبٌ إلى ابن تيمية لم يوافق عليه الحكّام"
VERSION = "ikhtiyarat.v1"
MIN_SCORE = 0.34          # أدنى نسبةٍ من وزن مصطلحات المسألة
MIN_MATCHED = 2           # وأدنى عددٍ من مصطلحاتها (مصطلحٌ واحدٌ إن لم يكن للمسألة إلا مصطلحان)
BEFORE_WORDS = 8          # كلماتٌ قبل النمط تدخل المقتطف (موضوعُ الجملة يسبق فعلَها)
MAX_WORDS = 30            # وأقصى امتدادٍ بعده
WEAK = 0.85               # معاملُ ثقة أنماط الفعل المجرّد
GENERIC_SHARE = 0.2       # مصطلحٌ في خُمس مسائل الحزمة فأكثر عامٌّ لا يميّز مسألة («صلاة» في 181 من 383 مسألةً)
GENERIC_MIN_MASAIL = 10   # ولا يُحكم بالعموم في حزمةٍ أصغر من هذا (عيّناتُ الاختبار)

# ── الأنماط (بعد التطبيع: الهمزات والتاء المربوطة والألف المقصورة موحّدة) ──────────────────────
_SHAYKH = r"(?:الشيخ|شيخ الاسلام|شيخنا|ابن تيميه|ابو العباس)"
_VERBS = {"يجب": "yajib", "يلزم": "yajib", "يجوز": "yajuz", "يباح": "yubah", "يصح": "yasihh", "يستحب": "yustahabb",
          "يسن": "yustahabb", "يكره": "yukrah", "يحرم": "yahrum", "يبطل": "yabtul", "يفسد": "yafsud"}
EXPLICIT = {
    "ikhtara_shaykh": re.compile(rf"(?<!\S)(?:[وف]?اختار(?:ه|ها)?|[وف]?(?:قال|رجح|نص عليه|ذهب اليه)) {_SHAYKH}(?!\S)"),
    "ikhtara": re.compile(r"(?<!\S)[وف]?(?:اختار(?:ه|ها)?|المختار|اختياره)(?!\S)"),
    "azhar": re.compile(r"(?<!\S)[وف]?(?:الاظهر|الاشبه|الاولي|الاقرب)(?!\S)"),
    "sahih": re.compile(r"(?<!\S)[وف]?(?:الصحيح|الاصح|الصواب|المتجه)(?!\S)"),
}
_VERB = re.compile(r"(?<!\S)[وف]?(?P<neg>لا )?(?P<verb>" + "|".join(sorted(_VERBS, key=len, reverse=True)) + r")(?!\S)")
_CLAUSE = re.compile(r"[.؛*؟!]")
_BAL = re.compile(r"(?<!\S)بل(?!\S)")
KIND_AR = {"ikhtara_shaykh": "اختار الشيخ", "ikhtara": "اختار", "azhar": "الأظهر", "sahih": "الصحيح",
           "yajib": "يجب", "la_yajib": "لا يجب", "yajuz": "يجوز", "la_yajuz": "لا يجوز", "yubah": "يباح", "la_yubah": "لا يباح",
           "yasihh": "يصحّ", "la_yasihh": "لا يصحّ", "yustahabb": "يستحبّ", "la_yustahabb": "لا يستحبّ", "yukrah": "يكره",
           "la_yukrah": "لا يكره", "yahrum": "يحرم", "la_yahrum": "لا يحرم", "yabtul": "يبطل", "la_yabtul": "لا يبطل",
           "yafsud": "يفسد", "la_yafsud": "لا يفسد"}

# ── ألفاظُ الحكم: (الجذوع، الحكم، الحكمُ عند النفي) — أوّلُ لفظٍ في الجملة يحكم ────────────────────
_NEG = r"(?:عدم |لا |غير |ليس ب?)"
_CUES: list[tuple[str, str, str | None]] = [
    (r"لا باس", "JAIZ", None),
    (r"وجوب|يجب|واجب|واجبه|يلزم|لزوم|فرض|فرضيه|فريضه", "WAJIB", "MUNTAFI"),
    (r"استحباب|يستحب|مستحب|مستحبه|يسن|سنه|مسنون|مسنونه|يندب|مندوب|ندب", "MANDUB", "MUNTAFI"),
    (r"جواز|يجوز|جايز|جايزه|اباحه|يباح|مباح|مباحه|يحل|حلال", "JAIZ", "LA_YAJUZ"),
    (r"صحه|يصح|صحيح|صحيحه", "SAHIH", "BATIL"),
    (r"كراهه|يكره|مكروه|مكروهه", "MAKRUH", "JAIZ"),
    (r"تحريم|يحرم|حرام|محرم|محرمه|حرمه", "HARAM", "JAIZ"),
    (r"بطلان|يبطل|باطل|باطله", "BATIL", "SAHIH"),
    (r"فساد|يفسد|فاسد|فاسده", "FASID", "SAHIH"),
    (r"المنع|منع|يمنع|ممنوع", "LA_YAJUZ", "JAIZ"),
    (r"ثبوت|يثبت|ثابت", "THABIT", "MUNTAFI"),
]
_CUE_RE = [(re.compile(rf"(?<!\S)[وف]?(?P<neg>{_NEG})?(?:{stems})(?!\S)"), h, nh) for stems, h, nh in _CUES]
# بديلٌ عربيٌّ لرمز الحكم حين لا مصطلحَ في المدوّنة (الأصلُ `term:hukm.*`)
HUKM_AR = {"WAJIB": "واجب", "MANDUB": "مندوب", "MUBAH": "مباح", "MAKRUH": "مكروه", "HARAM": "حرام", "SAHIH": "صحيح",
           "BATIL": "باطل", "FASID": "فاسد", "JAIZ": "جائز", "LA_YAJUZ": "لا يجوز", "SHART": "شرط", "MANI": "مانع",
           "SABAB": "سبب", "THABIT": "ثابت", "MUNTAFI": "منتفٍ", "UNKNOWN": "لم يُنصّ عليه"}

# ── المطابقةُ المعجميّة ──────────────────────────────────────────────────────────────────────
_STOP = {normalize(w) for w in (
    "هل في من على مع ان او الى عن ما لا اذا كان يكون بين الذي التي ذلك هذا هذه ثم قد كل بعد قبل عند حتى ام انه انها فيه فيها "
    "منه منها عليه عليها به بها له لها هو هي الله تعالى رسول النبي وسلم صلى الشيخ شيخ الاسلام شيخنا اختار اختاره اختياره "
    "المختار الاظهر الاشبه الاولي الاقرب الصحيح الاصح الصواب المتجه يجب يلزم يجوز يصح يستحب يسن يكره يحرم يباح يبطل يفسد "
    "وجوب جواز استحباب كراهه تحريم صحه بطلان فساد عدم غير ليس حكم مسأله مسئله باب كتاب قول قال قيل وقيل روايه روايتين "
    "احدهما احداهما الثانيه يعني اي فقط كذا كذلك وهو وهي بل انما لكن لو فان وان واجب جايز مكروه حرام مباح باطل فاسد مستحب "
    "مسنون سنه مندوب ثابت منتف المنع منع يجزي يجزيه الا اذ اما فاما ولو حينئذ مطلقا جميعا احد شيء شي بعض كلها ايضا الان"
).split()}
_PREFIXES = ("وال", "فال", "بال", "كال", "لل", "ال", "و", "ف", "ب", "ل", "ك")
_SUFFIXES = ("هما", "تين", "ات", "ون", "ين", "ان", "هم", "هن", "ها", "ه", "ي", "ك")
_PUNCT = re.compile(r"[^\w\s]")


def _stem(tok: str) -> str:
    for p in _PREFIXES:
        if tok.startswith(p) and len(tok) - len(p) >= 3:
            tok = tok[len(p):]
            break
    for s in _SUFFIXES:
        if tok.endswith(s) and len(tok) - len(s) >= 3:
            tok = tok[:-len(s)]
            break
    return tok


def terms(text: str) -> set[str]:
    """مصطلحاتُ نصٍّ مطبَّعٍ: جذوعٌ بلا أدواتٍ ولا ألفاظِ حكمٍ ولا ما قصر عن ثلاثة أحرف."""
    out = set()
    for tok in _PUNCT.sub(" ", normalize(text)).split():
        if tok in _STOP or tok.isdigit():
            continue
        st = _stem(tok)
        if len(st) >= 3 and st not in _STOP and tok not in _STOP:
            out.add(st)
    return out


def masala_terms(c, pack: str) -> dict[str, dict[str, int]]:
    """لكلّ مسألةٍ حيّةٍ في الحزمة: المصطلحُ ⇐ وزنُه (العنوان 2، والسؤالُ وأسماءُ المتغيّرات 1)."""
    ar = {(t["key"], t.get("kind")): t["body"] for t in c.of("Text") if t["lang"] == "ar"}
    names = {t["key"]: t["body"] for t in c.of("Text") if t["lang"] == "ar" and t.get("kind") == "name"}
    out: dict[str, dict[str, int]] = {}
    for m in c.of("Masala"):
        if m.get("bab_id") != f"bab:{pack}" or m.get("status", "active") == "retired":
            continue
        w: dict[str, int] = {}
        for t in terms(ar.get((m["title_key"], "title"), "")):
            w[t] = w.get(t, 0) + 2
        for t in terms(ar.get((m.get("question_key"), "question"), "")):
            w[t] = w.get(t, 0) + 1
        for vid in m.get("variables", []):
            v = c.entities.get(vid) or {}
            for t in terms(names.get(v.get("name_key", ""), "")):
                w[t] = w.get(t, 0) + 1
        if w:
            out[m["id"]] = w
    # ⛔ المصطلحُ العامّ يُسقَط من كلّ المسائل: كان «صلا» وحدَه (في 47٪ من مسائل الصلاة) يربط جملةً عن تأخير الصلاة أو الأذان
    #    بمسألة وجوب التشهّد (مصطلحاها «صلا» و«تشهد» فيكفيها مصطلحٌ واحد) بدرجة 0.5 — رُصد 2026-10-26 في أوّل حصاد.
    for t in generic_terms(out):
        for w in out.values():
            w.pop(t, None)
    return {mid: w for mid, w in out.items() if w}


def generic_terms(index: dict[str, dict[str, int]], share: float = GENERIC_SHARE,
                  min_masail: int = GENERIC_MIN_MASAIL) -> set[str]:
    """المصطلحاتُ الواردةُ في `share` من مسائل الحزمة فأكثر (إن بلغت الحزمةُ `min_masail` مسألة) — لا تميّز فلا تُطابِق."""
    if len(index) < min_masail:
        return set()
    df: dict[str, int] = {}
    for w in index.values():
        for t in w:
            df[t] = df.get(t, 0) + 1
    return {t for t, n in df.items() if n / len(index) >= share}


def match_masala(sentence: str, index: dict[str, dict[str, int]]) -> list[tuple[float, str, list[str]]]:
    """المسائلُ مرتّبةً بالدرجة (نسبةُ الوزن المطابَق) ثمّ بالمعرّف — حتميّ؛ ما دون العتبة لا يُعاد."""
    st = terms(sentence)
    out = []
    for mid, w in index.items():
        hit = sorted(t for t in w if t in st)
        need = MIN_MATCHED if len(w) > 2 else 1
        if len(hit) < need:
            continue
        score = sum(w[t] for t in hit) / sum(w.values())
        if score >= MIN_SCORE:
            out.append((round(score, 3), mid, hit))
    return sorted(out, key=lambda x: (-x[0], x[1]))


def hukm_of(text: str) -> tuple[str | None, str]:
    """أوّلُ لفظِ حكمٍ في النصّ (مع سالبه)؛ وإن تلاه «بل …» أُخذ ما بعد «بل». يعيد (الرمز، اللفظ)."""
    found = []
    for rx, h, nh in _CUE_RE:
        for m in rx.finditer(text):
            found.append((m.start(), m.end(), (nh if m.group("neg") else h), m.group(0), bool(m.group("neg"))))
    if not found:
        return None, ""
    found.sort()
    pos, end, h, word, neg = found[0]
    if neg:
        bal = _BAL.search(text, end)
        later = [f for f in found if bal and f[0] > bal.start() and not f[4]]
        if later:
            _, _, h, word, _ = later[0]
    return h, word


def _clauses(text: str) -> list[tuple[int, int]]:
    out, start = [], 0
    for m in _CLAUSE.finditer(text):
        if m.start() > start:
            out.append((start, m.start()))
        start = m.end()
    if start < len(text):
        out.append((start, len(text)))
    return out


def _word_bound(text: str, pos: int, n: int, back: bool) -> int:
    """موضعُ `n` كلماتٍ قبل/بعد `pos` داخل النصّ."""
    if back:
        words = text[:pos].split(" ")
        return max(0, pos - len(" ".join(words[-n:]))) if words else 0
    words = text[pos:].split(" ")
    return pos + len(" ".join(words[:n]))


def sentences(text: str) -> list[dict]:
    """جملُ الاختيار في نصٍّ مطبَّع: نوعُها وموضعُها ومقتطفُها (حرفيٌّ من النصّ) وحكمُها المستنبَط."""
    out: list[dict] = []
    for a, b in _clauses(text):
        clause = text[a:b]
        # نمطان يبدآن معاً («واختار الشيخ» يطابق `ikhtara` أيضاً): الأطولُ هو النمط
        longest: dict[int, tuple[int, int, str]] = {}
        for k, rx in EXPLICIT.items():
            for m in rx.finditer(clause):
                if m.start() not in longest or m.end() > longest[m.start()][1]:
                    longest[m.start()] = (m.start(), m.end(), k)
        explicit = sorted(longest.values())
        taken: list[tuple[int, int]] = []
        starts = [s for s, _, _ in explicit]
        for i, (s, e, kind) in enumerate(explicit):
            if any(x <= s < y for x, y in taken):
                continue
            nxt = starts[i + 1] if i + 1 < len(starts) else len(clause)
            end = min(nxt, _word_bound(clause, e, MAX_WORDS, back=False), len(clause))
            s0 = _word_bound(clause, s, BEFORE_WORDS, back=True)
            taken.append((s, end))
            h, word = hukm_of(clause[e:end])
            out.append({"kind": kind, "pos": a + s0, "sentence": clause[s0:end].strip(" ،:"), "hukm": h,
                        "hukm_word": word, "strength": 1.0})
        verbs = [m for m in _VERB.finditer(clause) if not any(x <= m.start() < y for x, y in taken)]
        vstarts = sorted(set(starts + [m.start() for m in verbs]))
        for m in verbs:
            s, e = m.start(), m.end()
            later = [x for x in vstarts if x > s]
            nxt = later[0] if later else len(clause)
            end = min(nxt, _word_bound(clause, e, MAX_WORDS, back=False), len(clause))
            s0 = _word_bound(clause, s, BEFORE_WORDS, back=True)
            # لا يبتلع المقتطفُ ذيلَ جملةٍ صريحةٍ سبقته
            s0 = max([s0] + [y for x, y in taken if y <= s])
            h, word = hukm_of(clause[s:end])
            kind = ("la_" if m.group("neg") else "") + _VERBS[m.group("verb")]
            out.append({"kind": kind, "pos": a + s0, "sentence": clause[s0:end].strip(" ،:"), "hukm": h,
                        "hukm_word": word, "strength": WEAK})
    return sorted(out, key=lambda r: r["pos"])


def _qawls_of(c, mid: str) -> list[dict]:
    return sorted((q for q in c.of("Qawl") if q["masala_id"] == mid and q.get("status", "active") == "active"),
                  key=lambda q: q["id"])


def harvest(pack: str, claims_dir: Path | None = None, store: Path | None = None, source_id: str = SOURCE,
            kitab=None) -> list[dict]:
    """مرشّحو الاختيارات حتميّاً: لكلٍّ نمطُه ومقتطفُه وصفحتُه ومسألتُه المرشَّحة وقولُه (إن تبيّن الحكم) ودرجتُه وسببُه."""
    c = load(claims_dir or ROOT / "claims")
    if kitab is None:   # D-177: كتبُ الحزمة من مواضعها؛ حزمةٌ بلا مواضع ⇐ لا حصاد
        kitab = pack_kitabs(c, pack)
    index = masala_terms(c, pack)
    segs = load_store(source_id, store) if store else load_store(source_id)
    out: list[dict] = []
    for seg in segs:
        if not in_kitab(seg, kitab) or seg.get("origin", "author") != "author":
            continue
        text, page = normalize(seg["text"]), seg.get("page")
        for s in sentences(text):
            if len(s["sentence"]) < 8:
                continue
            ranked = match_masala(s["sentence"], index)
            mid, qid, link, score, hit = None, None, "unlinked", 0.0, []
            why = [f"نمطُ «{KIND_AR.get(s['kind'], s['kind'])}»"]
            if ranked:
                score, mid, hit = ranked[0]
                why.append(f"مطابقةُ {len(hit)} مصطلحاً من المسألة ({'، '.join(hit)}) بدرجة {score:.2f}")
                if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < 0.1:
                    why.append(f"⚠ مسألةٌ ثانيةٌ قريبة {ranked[1][1]} ({ranked[1][0]:.2f})")
                if s["hukm"]:
                    same = [q for q in _qawls_of(c, mid) if (q.get("ruling") or {}).get("hukm") == s["hukm"]]
                    if len(same) == 1:
                        qid, link = same[0]["id"], "hukm"
                        why.append(f"الحكمُ المستنبَط من «{s['hukm_word']}» ({s['hukm']}) يطابق قولاً واحداً في المسألة")
                    elif same:
                        link = "ambiguous_hukm"
                        why.append(f"الحكمُ {s['hukm']} لقولَين في المسألة — القولُ للمحكّم")
                    else:
                        link = "no_qawl_with_hukm"
                        why.append(f"لا قولَ في المسألة بالحكم {s['hukm']} — اختيارٌ خارج الأقوال المُدخلة، للمحكّم")
                else:
                    link = "no_hukm"
                    why.append("لا لفظَ حكمٍ في الجملة — القولُ للمحكّم")
            else:
                why.append("لا مسألةَ في الحزمة تبلغ عتبةَ المطابقة")
            shown = literal(s["sentence"], seg["text"]) or s["sentence"]
            out.append({"kind": s["kind"], "source_id": source_id, "page": page, "path": seg["path"],
                        "excerpt": s["sentence"], "shown": shown, "hukm": s["hukm"], "alim_id": ALIM,
                        "masala_id": mid, "qawl_id": qid, "score": score,
                        "confidence": round(score * s["strength"], 3), "matched": hit, "link": link,
                        "scope": "qawl" if qid else ("masala" if mid else "unlinked"), "reason": " · ".join(why)})
    out.sort(key=lambda r: (r["page"] or 0, r["excerpt"]))
    return [r for r in out if not r["masala_id"] or r["masala_id"].startswith(f"masala:{pack}.")]


def write_candidates(rows: list[dict], path: Path = CANDIDATES, pack: str | None = None) -> None:
    """بـ`pack`: يُبقي مرشّحي الحزم الأخرى في الملفّ (D-177)؛ وبلا `pack`: يكتب الصفوفَ كما هي (الاختبارات)."""
    if pack:
        write_pack_candidates(rows, path, pack)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def summary(rows: list[dict]) -> dict:
    out: dict = {"all": len(rows), "qawl": sum(r["scope"] == "qawl" for r in rows),
                 "masala": sum(r["scope"] == "masala" for r in rows), "unlinked": sum(r["scope"] == "unlinked" for r in rows),
                 "by_kind": {}}
    for r in rows:
        out["by_kind"][r["kind"]] = out["by_kind"].get(r["kind"], 0) + 1
    return out


# ── الصفوف المكتوبة بعد القبول ─────────────────────────────────────────────────────────────

def _h(*parts, n: int = 16) -> str:
    return hashlib.sha1("|".join(str(p) for p in parts).encode()).hexdigest()[:n]


def ikhtiyar_ident(r: dict) -> str:
    return _sb.ident([r["source_id"], r["page"], r["excerpt"], r.get("masala_id"), r.get("qawl_id")])


def ikhtiyar_id(pack: str, r: dict) -> str:
    return f"ikhtiyar:{pack}.{r.get('alim_id', ALIM).split(':', 1)[1]}.{_h(r['source_id'], r['page'], r['excerpt'], r['qawl_id'], n=12)}"


def _alim_name(c, alim_id: str) -> str:
    for t in c.of("Text"):
        if t.get("owner_ref") == alim_id and t.get("kind") == "name" and t["lang"] == "ar":
            return t["body"]
    return alim_id.split(":", 1)[1]


def _qawl_label(c, qid: str) -> str:
    holders = {t["id"].split(".", 1)[1]: t["ar"] for t in c.of("Term") if t["id"].startswith("term:madhhab.")}
    hukm_ar = {t["id"].split(".", 1)[1].upper(): t["ar"] for t in c.of("Term") if t["id"].startswith("term:hukm.")}
    q = c.entities.get(qid, {})
    who = q.get("holder") or holders.get(q.get("madhhab", ""), q.get("madhhab", ""))
    h = (q.get("ruling") or {}).get("hukm", "")
    return f"{who}: {hukm_ar.get(h, HUKM_AR.get(h, h))}"


def ikhtiyar_rows(r: dict, c, *, pack: str, vmodel: str, run: str) -> list[dict]:
    """صفوفُ اختيارٍ **أجمع الحكّامُ عليه**: موضعٌ (جملةُ الكتاب) ودعوى `ikhtiyar` R1 وكيانُ `Ikhtiyar` — ولا شيءَ في `Qawl.claims`."""
    source_id, excerpt, page, qid = r["source_id"], r["excerpt"], r["page"], r["qawl_id"]
    alim = r.get("alim_id", ALIM)
    lid = "loc:" + _h(source_id, page, excerpt)
    shown = r.get("shown") or excerpt
    xid = ikhtiyar_id(pack, r)
    cid = "claim:" + _h(lid, "ikhtiyar", qid, xid)
    return [
        {"entity": "Locus", "id": lid, "source_id": source_id, "path": r["path"], "page": page,
         "excerpt": shown, "excerpt_hash": excerpt_hash(shown)},
        {"entity": "Claim", "id": cid, "kind": "ikhtiyar", "subject_ref": xid,
         "statement": f"اختار {_alim_name(c, alim)} في هذه المسألة قولَ «{_qawl_label(c, qid)}» "
                      f"(بصيغة «{KIND_AR.get(r['kind'], r['kind'])}»)",
         "locus_ids": [lid], "extractor": {"model": "harvest", "version": VERSION, "run": run},
         "verifier": {"models": [vmodel], "agree": True}, "trust": "R1", "status": "active"},
        {"entity": "Ikhtiyar", "id": xid, "alim_id": alim, "masala_id": r["masala_id"], "target_qawl_ids": [qid],
         "claim_id": cid},
    ]


def _have(c) -> set[str]:
    return {x["id"] for x in c.of("Ikhtiyar")}


def _askable(r: dict, c, have: set[str]) -> bool:
    if r.get("scope") != "qawl" or not r.get("qawl_id") or not r.get("masala_id"):
        return False
    pack = r["masala_id"].split(":", 1)[1].split(".", 1)[0]
    return ikhtiyar_id(pack, r) not in have and c.entities.get(r["qawl_id"], {}).get("status", "active") == "active" \
        and r.get("alim_id", ALIM) in c.entities


def _rows(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()] if path.exists() else []


def pending(pack: str, candidates: Path = CANDIDATES, root: Path = ROOT) -> list[dict]:
    c = load(root / "claims")
    have = _have(c)
    return [r for r in _rows(candidates) if (r.get("masala_id") or "").startswith(f"masala:{pack}.") and _askable(r, c, have)]


BRIEF = """# تعليمات الحَكَم الأعمى — ورقة «اختيارات ابن تيمية» ({date})
اقرأ `batch_01.json` وهذا الملفّ **وحدهما** — لا تقرأ أيَّ ملفٍّ آخر في المستودع.
لكلّ بندٍ دعوى واحدة: أنّ كتابَ «الاختيارات الفقهيّة» في هذه الصفحة (`context`، نصٌّ مقروءٌ آلياً من الطبعة فيه أخطاءُ قراءة) **يحكي
اختيارَ {alim}** في المسألة `question` بالجملة `excerpt`، وأنّ هذا الاختيارَ **هو القولُ** المذكور في `qawl` (قائلُه وحكمُه). **أركانُ القبول ثلاثة، وكلُّها شرط:**
1. **الجملة في هذه الصفحة:** `excerpt` موجودٌ حرفياً في `context` (مع تسامحٍ في أخطاء القراءة الآلية والهمزات والتشكيل). جملةٌ ليست في الصفحة ⇒ ردّ، **ولو صدقت الدعوى في صفحةٍ أخرى**.
2. **في هذه المسألة بعينها:** الجملةُ تتكلّم عن موضوع `question` نفسِه — لا عن مسألةٍ أخرى تشاركها لفظاً («الصلاة»، «الجمع»…). جملةٌ عن مسألةٍ أخرى ⇒ ردّ.
3. **تطابق القولَ المعروض:** حكمُ الجملة (وجوب/جواز/استحباب/كراهة/تحريم/نفي…) هو حكمُ `qawl` نفسُه، لا قولٌ مخالفٌ في المسألة. فإن قيّد الكتابُ الاختيارَ بقيدٍ لا يحمله القول، أو حكمُه غيرُ حكم القول ⇒ ردّ.
- ⛔ لا تحكم على صواب الاختيار ولا على نسبته إلى الشيخ من خارج الكتاب: السؤالُ **هل يحكي هذا الكتابُ في هذه الصفحة هذا الاختيارَ لهذه المسألة بهذا الحكم** فحسب.
- `accept` إن ثبتت الثلاثة؛ `reject` إن سقط واحدٌ منها؛ `abstain` فقط إن تعذّر الجزمُ حقاً بعد التحقّق (والتوقّفُ لا يُقبل به بند).
- في الورقة بنودٌ **مزوّرةٌ عمداً** (اختيارٌ مقلوبُ الحكم إلى القول المخالف · جملةٌ نُسبت إلى مسألةٍ أخرى · جملةٌ من صفحةٍ أخرى)، ولا يُطبَّق شيءٌ إن مرّ منها ما يزيد على 15٪ عند أيّ حَكَم.
- اكتب حكمك في هذا المجلّد باسم `judge_<حرفك>.json` (مثلاً `judge_A.json`): قائمة JSON بعدد البنود، كلُّ عنصرٍ `{{"id": "s001", "verdict": "accept|reject|abstain", "why": "سببٌ قصيرٌ بالعربية يسمّي ما في الصفحة"}}`. احكم في **كلّ** البنود؛ بندٌ بلا حكمٍ يُسقط ورقتك كلَّها.
"""


def _round_robin(kinds: dict[str, list[dict]], n: int) -> list[tuple[str, None, dict]]:
    """بالتناوب بين الأنواع حتى `n`، بلا تكرارِ بندٍ معروض (المقتطفُ والمسألةُ والقولُ والصفحة)."""
    seen, out, idx = set(), [], {k: 0 for k in kinds}
    while len(out) < n and any(idx[k] < len(v) for k, v in kinds.items()):
        for k, v in kinds.items():
            while idx[k] < len(v) and len(out) < n:
                x = v[idx[k]]
                idx[k] += 1
                sig = json.dumps([x.get("excerpt"), x.get("question"), x.get("qawl"), x.get("page")], ensure_ascii=False)
                if sig not in seen:
                    seen.add(sig)
                    out.append((k, None, x))
                    break
    return out


def export_sheet(pack: str, out: Path, key_path: Path, *, root: Path = ROOT, candidates: Path = CANDIDATES,
                 store: Path | None = None, seed: int = 2711, forged: int = 12, limit: int = 0) -> dict:
    """ورقةُ الاختيارات العمياء: المرشّحون المنتظرون + مزوّراتٌ حتميّةٌ من ثلاثة أنواع بالتناوب، والمفتاحُ خارجها."""
    import random
    c = load(root / "claims")
    titles = {s["id"]: s["title"] for s in c.of("Source")}
    questions = {t["owner_ref"]: t["body"] for t in c.of("Text") if t.get("kind") == "question" and t["lang"] == "ar"}
    real = pending(pack, candidates, root)
    if limit:
        real = real[:limit]
    if not real:
        raise SystemExit("✗ لا مرشّحَ ينتظر التحقّق — لا ورقة")
    every = [r for r in _rows(candidates) if r.get("qawl_id") and (r.get("masala_id") or "").startswith(f"masala:{pack}.")]
    rnd = random.Random(seed)
    alim = _alim_name(c, ALIM)
    index = masala_terms(c, pack)
    ctx_cache: dict = {}

    def ctx(sid, page):
        if (sid, page) not in ctx_cache:
            ctx_cache[(sid, page)] = _sb.page_context(sid, page, store)
        return ctx_cache[(sid, page)]

    def shown(r):
        return {"title": titles.get(r["source_id"], r["source_id"]), "page": r["page"], "alim": alim,
                "question": questions.get(r["masala_id"], r["masala_id"]), "qawl": _qawl_label(c, r["qawl_id"]),
                "excerpt": r.get("shown") or r["excerpt"],
                "claim": f"هذه الجملةُ في هذه الصفحة تحكي اختيارَ {alim} في هذه المسألة بعينها، واختيارُه هو القولُ المذكور",
                "context": ctx(r["source_id"], r["page"])}

    items = [("real", ikhtiyar_ident(r), shown(r)) for r in real]
    # ١) حكمٌ مقلوب: الجملةُ نفسُها تُنسب إلى قولٍ آخر في المسألة حكمُه مختلف
    flips = []
    for r in every:
        mine = (c.entities.get(r["qawl_id"], {}).get("ruling") or {}).get("hukm")
        others = [q for q in _qawls_of(c, r["masala_id"]) if q["id"] != r["qawl_id"]
                  and (q.get("ruling") or {}).get("hukm") != mine]
        if others:
            flips.append(shown(dict(r, qawl_id=others[0]["id"])))
    rnd.shuffle(flips)
    # ٢) مسألةٌ أخرى: الجملةُ في صفحتها تُنسب إلى أبعدِ مسألةٍ في الحزمة عنها لفظاً
    strays = []
    for r in every:
        far = sorted((len([t for t in w if t in terms(r["excerpt"])]), mid) for mid, w in index.items()
                     if mid != r["masala_id"] and mid in questions and _qawls_of(c, mid))
        if far:
            m2 = far[0][1]
            strays.append(shown(dict(r, masala_id=m2, qawl_id=_qawls_of(c, m2)[0]["id"])))
    rnd.shuffle(strays)
    # ٣) صفحةٌ أخرى: الجملةُ الحقيقيّة تُعرض مع صفحةٍ من الكتاب ليست فيها
    kitab = pack_kitabs(c, pack)
    pages = sorted({s.get("page") for s in (load_store(SOURCE, store) if store else load_store(SOURCE))
                    if s.get("page") is not None and in_kitab(s, kitab) and s.get("origin", "author") == "author"})
    moved, turn = [], 0
    for r in every:
        pool = [p for p in pages if p != r["page"] and ctx(r["source_id"], p)
                and normalize(r["excerpt"]) not in normalize(ctx(r["source_id"], p))]
        if pool:
            moved.append(shown(dict(r, page=pool[turn % len(pool)])))
            turn += 1
    rnd.shuffle(moved)
    made = _round_robin({"flip": flips, "other_masala": strays, "other_page": moved}, forged)
    if len(made) < min(forged, 3):
        raise SystemExit(f"✗ تعذّر بناءُ {forged} مزوّرة (بُني {len(made)}) — لا ورقةَ بلا مسطرة")
    brief = BRIEF.format(date=__import__("time").strftime("%Y-%m-%d"), alim=alim)
    res = _sb.write_sheet(out, key_path, items + made, what=NAME, pack=pack, seed=seed, brief=brief)
    print(f"✓ ورقةُ الاختيارات العمياء: {res['real']} حقيقيّ + {res['forged']} مزوّرة ⇐ {out}")
    return res


def apply_decisions(pack: str, decide, *, candidates: Path = CANDIDATES, root: Path = ROOT) -> dict:
    """يكتب المجمَعَ عليه (Locus · Claim · Ikhtiyar) في `claims/<pack>/ikhtiyarat.<slug>.jsonl`، وغيرَه إلى الطابور."""
    from .extract import append, dedupe
    from .ulama import guard as ulama_guard
    c = load(root / "claims")
    have = _have(c)
    queue = root / "qa" / "review_queue.jsonl"
    judged = {q.get("excerpt") for q in _sb._queued(queue) if q.get("why") == REJECTED}
    rows_of: dict[str, list[dict]] = {}
    stats = {"asked": 0, "accepted": 0, "rejected": 0, "skipped": 0}
    lifted: set[str] = set()
    for r in _rows(candidates):
        if not (r.get("masala_id") or "").startswith(f"masala:{pack}.") or not _askable(r, c, have):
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
                append(queue, {"why": REJECTED, "masala": r["masala_id"], "qawl": r["qawl_id"], "excerpt": r["excerpt"],
                               "verifier": v, "model": vmodel})
            continue
        stats["accepted"] += 1
        if r["excerpt"] in judged:
            lifted.add(r["excerpt"])
        slug = r["source_id"].split(":", 1)[1].replace("-", "_")
        rows = ikhtiyar_rows(r, c, pack=pack, vmodel=vmodel, run=f"{NAME}.{slug}")
        have.add(rows[-1]["id"])
        rows_of.setdefault(slug, []).extend(rows)
    for slug, rows in rows_of.items():
        f = root / "claims" / pack / f"{NAME}.{slug}.jsonl"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in dedupe(_rows(f) + rows)), encoding="utf-8")
    if lifted:
        _sb._unqueue(queue, REJECTED, lambda q: q.get("excerpt") in lifted)
    # ⛔ المدوّنةُ تُفحص بعد الكتابة (التحميلُ وحرّاسُ ترجيحات العلماء): خطأٌ جديدٌ يُردّ ويُرفع
    c2 = load(root / "claims")
    errors = c2.errors or ulama_guard(c2)
    if errors:
        for slug in rows_of:
            f = root / "claims" / pack / f"{NAME}.{slug}.jsonl"
            new_ids = {x.get("id") for x in rows_of[slug]}
            keep = [x for x in _rows(f) if x.get("id") not in new_ids]
            if keep:
                f.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in keep), encoding="utf-8")
            else:
                f.unlink()
        raise SystemExit("✗ ظهر في المدوّنة خطأٌ بعد الكتابة فرُدّت الصفوف:\n  " + "\n  ".join(errors[:8]))
    return stats


def apply_sheet(pack: str, sheet_dir: Path, key_path: Path, *, root: Path = ROOT, candidates: Path = CANDIDATES,
                threshold: float = _sb.PANEL_THRESHOLD, min_judges: int = _sb.PANEL_MIN, dry_run: bool = False) -> dict:
    """يعاير الحكّامَ بالمزوّرات (⛔ دون 85٪ عند أيّ حَكَمٍ لا يُكتب حرف)، ثمّ يكتب ما أجمعوا على قبوله وحده."""
    rep, report_path = _sb.run_panel(sheet_dir, key_path, NAME, threshold, min_judges)
    if not rep["pass"] or dry_run:
        if rep["pass"]:
            print("✓ (تجربة) " + ", ".join(f"{d['id']}: {'قبول' if d['ok'] else 'طابور'}" for d in rep["decisions"].values()))
        return _sb.finish_panel(rep, report_path, None, dry_run)
    stats = apply_decisions(pack, _sb.panel_decide(rep, ikhtiyar_ident), candidates=candidates, root=root)
    print(f"✓ طُبّقت ورقةُ الاختيارات: {stats}")
    return _sb.finish_panel(rep, report_path, stats, False)


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("harvest", "export", "apply"):
        print(__doc__)
        return 0 if argv and argv[0] in ("-h", "--help") else 2
    cmd, pack = argv[0], argv[1]
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    if cmd == "harvest":
        rows = harvest(pack)
        write_candidates(rows, pack=pack)
        if not rows:
            print(f"⚠ لا مرشّحَ: المخزنُ {SOURCE} فارغٌ أو لا كتابَ من كتب الحزمة {sorted(pack_kitabs(load(ROOT / 'claims'), pack))}")
        print("✓ مرشّحو الاختيارات:", json.dumps(summary(rows), ensure_ascii=False), "⇐", CANDIDATES.relative_to(ROOT))
        return 0
    if cmd == "export":
        export_sheet(pack, Path(opts["--out"]), Path(opts["--key"]), seed=int(opts.get("--seed", 2711)),
                     forged=int(opts.get("--forged", 12)), limit=int(opts.get("--limit", 0)))
        return 0
    r = apply_sheet(pack, Path(opts["--dir"]), Path(opts["--key"]), dry_run="--dry-run" in argv)
    return 0 if r.get("pass") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
