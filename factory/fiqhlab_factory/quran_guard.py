"""MD.0 · INV-14 — حارسُ نصّ القرآن: لا لفظَ قرآنيٌّ يراه المستخدم إلا من مرجعٍ مثبَّت البصمة.

شرطُ المالك الدائم المطلق: «ألّا نُتَّهم بتحريف القرآن تحت أيّ ظرف». وقِيس (P-013) أنّ في مقتطفات
الحزمة لفظاً قرآنياً قرأه الحاسوبُ من الورق، وبعضُه محرَّفُ الحرف («حظ الاثنين» مكان «الأنثيين»).
فهذه الوحدةُ ثلاثُ طبقات:

١. **الكاشف** (`find`): يطابق أيَّ نصٍّ بهيكل حروفه على الآيات الـ6236 — مفتاحٌ يزيل التشكيلَ وعلاماتِ
   الوقف ويحذف الألفاتِ والهمزاتِ (مفردةً وعلى نبرةٍ أو واو: فروقُ الرسم العثمانيّ والإملائيّ) ويوحّد
   الياءاتِ والتاءَ المربوطة — بحدٍّ أدنى `MIN_CHARS` حرفاً هيكلياً و`MIN_TOKENS` كلمات، وطرفا المقطع على
   حدود الكلمات في النصّ وفي المصحف معاً، والألفُ المحذوفةُ في آخر الكلمة متّفقةٌ في الجانبين (فلا تُسوّى
   «منهم» بـ«منهما»). ويمتدّ فوق كلمةٍ أو كلمتين معطوبتَي القراءة (`MAX_FUZZY`) إن كان العطبُ داخل الكلمة
   لا في طرفها («الاثنين» عطبٌ؛ و«واحدة» مكان «واحد» صيغةُ المؤلف).
   ويُعدّ قرآناً كذلك كلُّ ما بين قوسين بعد «قوله تعالى» ونحوها، وكلُّ ما بين ﴿ ﴾ (تنصيصُ المؤلف نفسِه)،
   وفيه يكفي أربعُ كلمات، وما لم يُردّ منه إلى مرجعه يُحجب.
   والعتباتُ مُعايَرةٌ على مقاطع المؤلف في مخزن الفرائض كلِّه (2026-09-30): 117 مقطعاً، بلا إيجابٍ كاذبٍ
   بعد التشديد (كان منه «رضي الله عنهم» و«اليهود والنصارى» و«فلكل واحد منهم السدس» قبله).
٢. **التحويل** (`apply`): على **نسخة الحزمة وحدها** (المقتطف، وعناوينُ مساره، وأجسامُ النصوص، وتعريفاتُ
   المصطلحات) — المقطعُ المطابِقُ لنصٍّ واحدٍ بفارقٍ واضح عن المرشّح
   الثاني يُبدَل بنصّ المرجع حرفاً ملفوفاً بـ﴿ ﴾ ومعه [السورة: الآية]؛ والملتبسُ أو ما دون حدّ الإبدال
   يصير «﴿…﴾» بلا نصٍّ ولا رقم. ويُسجَّل في الكيان `quran_spans`.
٣. **الحارس** (`guard`): كلُّ ﴿نصّ﴾ في الحزمة مسجَّلٌ ويساوي المرجعَ حرفاً (ويُعاد اشتقاقُه من المرجع لا من
   السجلّ)، ولا لفظَ قرآنيٌّ خارجَ العلامات — وإلا خطأ يمنع البناء.

والمرجعُ نسخةٌ في `factory/data/quran/` من `text_hafs.jz` الذي يشحنه «مصحفك» (بصمتُه مثبّتةٌ هنا وفي
`manifest.json` بجواره)، ولا يُقرأ مستودعُ مصحفك وقتَ البناء. ⛔ لا يُكتب شيءٌ في `claims/` ولا المخزن.

تشغيل (قراءةٌ فقط): python -m fiqhlab_factory.quran_guard scan <pack>
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path

from .arabic import normalize
from .claims import Corpus

DATA = Path(__file__).resolve().parents[1] / "data" / "quran"
# ⛔ بصمتا المرجع: إن تغيّر الملفُّ بايتاً واحداً رُفض التحميلُ كلُّه (لا يُطابَق على نصٍّ لم يُثبَّت)
REF_SHA256 = "42f545583e15aa806375df9cfb5894c87749c706178789ac8ba0971969663a2b"
SURAHS_SHA256 = "b1a6df601286bb199b4dc5afd27e7cf3b05b3d9030648dcb683d97ad0fb28965"
AYAT = 6236
# المواضعُ الستّة التي وحّد «مصحفك» مسافاتِها على تقطيع حزمة المجمع (D-043 §٢ في مستودعه،
# tools/quraat/farsh/out/SEGMENTATION_REVIEW.md): الحروفُ مطابقة ومسافاتُها تخالف Tanzil الأصل.
# فالآيةُ منها إن عُرضت تُوسَم «معدَّلة المسافات» ولا تُنسب إلى Tanzil كما هي.
SPACING_MODIFIED = frozenset({(2, 181), (8, 6), (13, 37), (15, 7), (27, 20), (36, 22)})

MIN_CHARS = 12        # أدنى طولٍ للمفتاح الهيكليّ (بلا ألفٍ ولا همزةٍ ولا مسافة)
MIN_TOKENS = 3        # وأدنى عددٍ لكلمات النصّ في المقطع (كلمتان تطابقان صدفةً: «اليهود والنصارى» ⇐ المائدة 51)
SEED_CHARS = 8        # نواةُ الامتداد فوق العطب: مطابقةٌ حرفيّةٌ لا تقلّ عن هذا…
SEED_TOKENS = 2       # …ولا عن كلمتين
TOKEN_RATIO = 0.65    # أدنى تشابهٍ لكلمةٍ معطوبةٍ يُمتدّ فوقها (1 − مسافة التحرير ÷ الطول)
MAX_FUZZY = 2         # وأقصى عدد الكلمات المعطوبة في المقطع الواحد
DETECT_RATIO = 0.75   # ما دونه ليس قرآناً عند الكاشف
REPLACE_RATIO = 0.85  # وما دونه (مع الكشف) «﴿…﴾» لا إبدال
MARGIN = 0.10         # الفارقُ الواضحُ عن المرشّح الثاني
K = 6                 # طولُ مفتاح الفهرس
# داخل تنصيص المؤلف الصريح (بعد «قوله تعالى» بين قوسين، أو بين ﴿ ﴾) القرآنُ معلومٌ والمطلوبُ تعيينُه:
# فيكفي أربعُ كلماتٍ أو اثنا عشر حرفاً (وثمانيةٌ على الأقلّ)، ويُمتدّ فوق عطب الكلمة من ثلاثة أحرف
EXPLICIT_MIN_CHARS, EXPLICIT_MIN_TOKENS, EXPLICIT_WORD_LEN, EXPLICIT_MAX_FUZZY = 8, 4, 3, 3
PROCLITIC_TEXT = "وفبلك"   # حرفُ عطفٍ أو جرٍّ ملتصقٌ بأوّل كلمةٍ في النصّ يبقى خارج العلامة
PROCLITIC_QURAN = "وف"     # وحرفُ عطفٍ في أوّل كلمةٍ من المصحف أسقطه المقتبِس

OPEN, CLOSE, GAP = "﴿", "﴾", "…"
ALEF_LIKE = "اأإآٱ\u0670"   # ألفٌ مكتوبةٌ أو خنجريّة أو وصل: حيث يحذف المفتاحُ الألف
ALEF_WRITTEN = "اأإآ"        # ألفٌ مكتوبة في آخر الكلمة (علامةُ التثنية والنصب والفصل)
BRACKETS = {"(": ")", "«": "»", "﴿": "﴾", "\"": "\"", "“": "”"}
MARKER = re.compile(r"﴿([^﴿﴾]*)﴾(?: \[([^\[\]]*)\])?")


# ───────────────────────────── المفتاح الهيكليّ ─────────────────────────────

def _char_key(ch: str) -> str:
    """مفتاحُ حرفٍ واحد: حرفٌ عربيٌّ مطبَّع، أو لا شيء (تشكيل · وقف · ألف · همزة · ترقيم).

    والهمزةُ على نبرةٍ أو واو (ئ ؤ) تسقط كالهمزة المفردة: الإملاءُ «آبائي · رؤوف» والرسمُ «ءَابَآءِىٓ · رَءُوفٌ».
    """
    if ch in "ئؤ":
        return ""
    k = normalize(ch).translate({ord("ی"): "ي", ord("ک"): "ك"})
    return k if len(k) == 1 and "ء" <= k <= "ي" and k not in "اء" else ""


_KEY_CACHE: dict[str, str] = {}


def keyed(text: str) -> list[tuple[str, int]]:
    """(حرفُ المفتاح، موضعُه في النصّ الأصليّ) لكلّ حرفٍ يدخل المفتاح.

    واوُ الرسم الحاملةُ للألف (‏«ٱلصَّلَوٰةَ»: واوٌ يليها ألفٌ خنجريّة بلا حركة) ألفٌ فتسقط كالألف.
    """
    out = []
    n = len(text)
    for i, ch in enumerate(text):
        if ch == "و" and i + 1 < n and text[i + 1] == "ٰ":
            continue
        k = _KEY_CACHE.get(ch)
        if k is None:
            k = _KEY_CACHE[ch] = _char_key(ch)
        if k:
            out.append((k, i))
    return out


def _gaps(text: str, end: int, src: list[int]) -> list[str]:
    """ما بين كلّ حرفٍ من المفتاح والذي يليه داخل الكلمة، وللأخير ما بعده إلى آخر الكلمة."""
    return [text[src[j] + 1:(src[j + 1] if j + 1 < len(src) else end)] for j in range(len(src))]


def skeleton(text: str) -> str:
    return "".join(k for k, _ in keyed(text))


def _is_letter(ch: str) -> bool:
    return unicodedata.category(ch) in ("Lo", "Lm", "Mn", "Mc")


def _ratio(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b, autojunk=False).ratio() if a or b else 1.0


# ───────────────────────────── المرجع ─────────────────────────────

@dataclass
class _Word:
    ayah: int          # فهرسُ الآية المسطّح 0..6235
    start: int         # حدُّ الكلمة في نصّ الآية
    end: int
    kpos: int          # أوّلُ حرفٍ من مفتاحها في السيل
    src: list[int]     # موضعُ كلّ حرفٍ من مفتاحها في نصّ الآية


class Reference:
    """الآيات الـ6236 وسيلُ مفاتيحها (سورةً سورة، والآياتُ متّصلةٌ داخل السورة) وفهرسُه."""

    def __init__(self, ayat: list[str], surahs: list[dict]) -> None:
        self.ayat = ayat
        self.surahs = {s["n"]: s for s in surahs}
        self.sura_of: list[tuple[int, int]] = []
        for s in surahs:
            self.sura_of += [(s["n"], a + 1) for a in range(s["ayahs"])]
        chars: list[str] = []
        self.word_at: list[int] = []      # كلمةُ كلّ موضعٍ في السيل (‎-1 للفاصل بين السور)
        self.words: list[_Word] = []
        self.wstart: set[int] = set()
        self.wend: set[int] = set()
        # حذفُ الألف من المفتاح يسوّي «منهم» بـ«منهما» و«وال» بـ«ولا»، فيُحفظ ما حُذف في موضعه:
        # qgap: في الفجوة بعد الحرف ألفٌ ما داخل الكلمة · qfa: آخرُ الكلمة ألفٌ مكتوبة
        self.qgap: set[int] = set()
        self.qfa: set[int] = set()
        for s in surahs:
            for g in range(s["start"], s["start"] + s["ayahs"]):
                for m in re.finditer(r"\S+", ayat[g]):
                    ks = keyed(m.group())
                    if not ks:
                        continue       # علامةُ وقفٍ أو «۞» كلمةٌ بلا مفتاح: شفّافة
                    w = _Word(g, m.start(), m.end(), len(chars), [m.start() + i for _, i in ks])
                    gaps = _gaps(ayat[g], m.end(), w.src)
                    for j, gp in enumerate(gaps):
                        if any(ch in ALEF_LIKE for ch in gp):
                            self.qgap.add(len(chars) + j)
                    if any(ch in ALEF_WRITTEN for ch in gaps[-1].replace("ا\u06df", "")):
                        # ⛔ والألفُ الصامتة («ٱمْرُؤٌا۟» · «كَفَرُوا۟») يُسقطها الإملاءُ أحياناً: لا يُطالَب بها النصّ
                        self.qfa.add(len(chars) + len(gaps) - 1)
                    self.wstart.add(len(chars))
                    for k, _ in ks:
                        chars.append(k)
                        self.word_at.append(len(self.words))
                    self.wend.add(len(chars))
                    self.words.append(w)
            chars.append("#")
            self.word_at.append(-1)
        self.stream = "".join(chars)
        self.index: dict[str, list[int]] = {}
        st = self.stream
        for i in range(len(st) - K + 1):
            g = st[i:i + K]
            if "#" not in g:
                self.index.setdefault(g, []).append(i)

    # ── التقطيع من السيل إلى نصّ الآيات حرفاً ──
    def slice_of(self, ps: int, pe: int) -> tuple[list[dict], str]:
        """نصُّ المرجع للمدى [ps, pe) من السيل: من أوّل الكلمة (أو بعد حرف العطف المُسقَط) إلى آخرها."""
        w0, w1 = self.words[self.word_at[ps]], self.words[self.word_at[pe - 1]]
        off = ps - w0.kpos
        if off == 0:
            c0 = w0.start
        else:
            text = self.ayat[w0.ayah]
            c0 = w0.src[off - 1] + 1
            while c0 < len(text) and not text[c0].isspace() and unicodedata.category(text[c0]) in ("Mn", "Mc"):
                c0 += 1
        ref = {"surah": self.sura_of[w0.ayah][0], "ayat": [self.sura_of[w0.ayah][1], self.sura_of[w1.ayah][1]],
               "chars": [c0, w1.end]}
        return [ref], self.render(ref)

    def render(self, ref: dict) -> str:
        """نصُّ الإحالة من المرجع نفسه — ⛔ لا يُقرأ من السجلّ ولا من الحزمة."""
        s = self.surahs[ref["surah"]]
        a0, a1 = ref["ayat"]
        c0, c1 = ref["chars"]
        if not (1 <= a0 <= a1 <= s["ayahs"]):
            raise ValueError(f"إحالةٌ خارج السورة: {ref}")
        g0, g1 = s["start"] + a0 - 1, s["start"] + a1 - 1
        if g0 == g1:
            return self.ayat[g0][c0:c1]
        parts = [self.ayat[g0][c0:]] + self.ayat[g0 + 1:g1] + [self.ayat[g1][:c1]]
        return " ".join(parts)

    def joined(self, ref: dict) -> str:
        """الآياتُ كاملةً في مدى الإحالة (للتحقّق المستقلّ: النصُّ المعروضُ قطعةٌ منها)."""
        s = self.surahs[ref["surah"]]
        return " ".join(self.ayat[s["start"] + ref["ayat"][0] - 1:s["start"] + ref["ayat"][1]])

    def label(self, refs: list[dict]) -> str:
        """«النساء: 11» · «النساء: 11–12» · «النساء: 11، 176» · «الأنفال: 75؛ الأحزاب: 6»."""
        by: dict[int, list[str]] = {}
        for r in refs:
            a0, a1 = r["ayat"]
            by.setdefault(r["surah"], []).append(str(a0) if a0 == a1 else f"{a0}–{a1}")
        return "؛ ".join(f"{self.surahs[n]['name']}: {'، '.join(v)}" for n, v in by.items())


def _load(data: Path) -> Reference:
    raw = (data / "text_hafs.jz").read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != REF_SHA256:
        raise RuntimeError(f"مرجعُ القرآن لا يطابق بصمته المثبّتة ({sha[:12]}… ≠ {REF_SHA256[:12]}…) — لا مطابقة (INV-14)")
    sraw = (data / "surahs.json").read_bytes()
    if hashlib.sha256(sraw).hexdigest() != SURAHS_SHA256:
        raise RuntimeError("جدولُ السور لا يطابق بصمته المثبّتة (INV-14)")
    ayat = json.loads(gzip.decompress(raw).decode("utf-8"))
    surahs = json.loads(sraw.decode("utf-8"))
    if len(ayat) != AYAT or sum(s["ayahs"] for s in surahs) != AYAT:
        raise RuntimeError("مرجعُ القرآن ليس 6236 آية")
    return Reference(ayat, surahs)


@lru_cache(maxsize=1)
def reference() -> Reference:
    """يُحمَّل مرّةً عند أوّل حاجة (فلا يدفع ثمنَه من يستورد `explain` ولا يطابق)."""
    return _load(DATA)


# ───────────────────────────── النصّ ─────────────────────────────

@dataclass
class _Tok:
    start: int
    end: int
    key: str
    src: list[int]
    kpos: int = 0      # أوّلُ حرفٍ من مفتاحه في سيل النصّ


class _Text:
    def __init__(self, text: str) -> None:
        self.text = text
        self.toks: list[_Tok] = []
        chars: list[str] = []
        for m in re.finditer(r"\S+", text):
            ks = keyed(m.group())
            if not ks:
                continue
            t = _Tok(m.start(), m.end(), "".join(k for k, _ in ks), [m.start() + i for _, i in ks], len(chars))
            chars += [k for k, _ in ks]
            self.toks.append(t)
        self.stream = "".join(chars)
        self.agap: set[int] = set()
        self.afa: set[int] = set()
        for t in self.toks:
            gaps = _gaps(text, t.end, t.src)
            for j, gp in enumerate(gaps):
                if any(ch in ALEF_LIKE for ch in gp):
                    self.agap.add(t.kpos + j)
            if any(ch in ALEF_WRITTEN for ch in gaps[-1]):
                self.afa.add(t.kpos + len(gaps) - 1)
        self.tok_at: list[int] = [i for i, t in enumerate(self.toks) for _ in t.key]
        self.tstart = {t.kpos for t in self.toks}
        self.tend = {t.kpos + len(t.key) for t in self.toks}

    def letters(self, ti: int, from_char: int | None = None) -> tuple[int, int]:
        """حدّا حروف الكلمة في النصّ (بلا ما التصق بها من قوسٍ أو ترقيم)."""
        t, s = self.toks[ti], self.text
        a = t.start if from_char is None else from_char
        b = t.end
        while a < b and not _is_letter(s[a]):
            a += 1
        while b > a and not _is_letter(s[b - 1]):
            b -= 1
        return a, b


# ───────────────────────────── الكاشف ─────────────────────────────

@dataclass
class Span:
    """مقطعٌ قرآنيٌّ في نصّ: حدّاه في النصّ، وقرارُه، ونصُّ المرجع وإحالاتُه إن أُبدل."""
    start: int
    end: int
    status: str                       # replaced · withheld
    refs: list[dict] = field(default_factory=list)
    text: str = ""
    ratio: float = 0.0
    fuzzy: int = 0                    # عددُ الكلمات المعطوبة التي امتدّ فوقها
    why: str = ""                     # سببُ «﴿…﴾»: ambiguous · below_threshold · cue_unresolved
    found: str = ""                   # النصُّ كما كان (للتقرير وحده؛ لا يُشحن)


@dataclass
class _Cand:
    t0: int            # أوّلُ كلمةٍ في النصّ (فهرس _Text.toks)
    t1: int            # بعد آخر كلمة
    a_off: int         # حرفُ العطف الذي بقي خارج العلامة في أوّل كلمةٍ من النصّ (0 أو 1)
    ps: int            # مدى المرجع في السيل
    pe: int
    ratio: float
    fuzzy: int

    @property
    def chars(self) -> int:
        return self.pe - self.ps


def _agree(tx: _Text, ref: Reference, p: int, q: int) -> bool:
    """هل الألفُ التي حذفها المفتاحُ بعد هذا الحرف متّفقةٌ في الجانبين؟ (آخرُ الكلمة خاصّةً: التثنيةُ والجمع)."""
    return not ((q in ref.qfa and p not in tx.agap) or (p in tx.afa and q not in ref.qgap))


def _cores(tx: _Text, ref: Reference) -> list[_Cand]:
    """المطابقاتُ الحرفيّة القصوى (والألفُ المحذوفة متّفقة)، مقصوصةً إلى حدود الكلمات في الطرفين."""
    A, Q = tx.stream, ref.stream
    out: dict[tuple, _Cand] = {}
    for i in range(len(A) - K + 1):
        for q in ref.index.get(A[i:i + K], ()):
            if i and q and A[i - 1] == Q[q - 1] and _agree(tx, ref, i - 1, q - 1):
                continue                      # ليست قصوى من اليمين: تُلتقط من بدايتها
            n = 0
            while i + n < len(A) and Q[q + n] == A[i + n] and _agree(tx, ref, i + n, q + n):
                n += 1
            if i + n < len(A) and Q[q + n] == A[i + n]:
                # ⛔ الحرفُ نفسُه والألفُ مختلفة («منهم»/«منهما»): تسقط الكلمةُ كلُّها من المطابقة
                n = tx.toks[tx.tok_at[i + n]].kpos - i
            if n < SEED_CHARS:
                continue
            d = q - i
            s = next((s for s in range(i, i + n) if _start_ok(tx, s) and _qstart_ok(ref, s + d)), None)
            if s is None:
                continue
            e = next((e for e in range(i + n, s, -1) if e in tx.tend and (e + d) in ref.wend), None)
            if e is None or e - s < SEED_CHARS:
                continue
            t0, t1 = tx.tok_at[s], tx.tok_at[e - 1] + 1
            a_off = s - tx.toks[t0].kpos
            out.setdefault((t0, t1, a_off, s + d), _Cand(t0, t1, a_off, s + d, e + d, 1.0, 0))
    return list(out.values())


def _start_ok(tx: _Text, s: int) -> bool:
    if s in tx.tstart:
        return True
    t = tx.toks[tx.tok_at[s]]
    return s == t.kpos + 1 and t.key[0] in PROCLITIC_TEXT


def _qstart_ok(ref: Reference, p: int) -> bool:
    return p in ref.wstart or ((p - 1) in ref.wstart and ref.stream[p - 1] in PROCLITIC_QURAN)


def _grow(tx: _Text, ref: Reference, c: _Cand, explicit: bool = False) -> _Cand:
    """يمدّ النواةَ كلمةً كلمة فوق عطب القراءة (كلمةٌ شُطرت، أو حرفٌ أُبدل أو سقط أو قُدّم) بتشابهٍ مقيس."""
    toks, words = tx.toks, ref.words
    t0, t1, ps, pe, fz = c.t0, c.t1, c.ps, c.pe, 0
    w0, w1 = ref.word_at[ps], ref.word_at[pe - 1] + 1
    sura = ref.sura_of[words[w0].ayah][0]
    max_fz = EXPLICIT_MAX_FUZZY if explicit else MAX_FUZZY

    def fuzzy_ok() -> bool:   # لا امتدادَ فوق عطبٍ إلا من مقطعٍ ثابتٍ بنفسه: ثلاثُ كلماتٍ وعشرةُ أحرف
        return explicit or (t1 - t0 >= 3 and len("".join(t.key for t in toks[t0:t1])) - c.a_off >= 10)

    # ← إلى آخر المقطع
    while t1 < len(toks) and w1 < len(words):
        best = _step(tx, ref, t1, w1, +1, sura, fuzzy_ok(), explicit)
        if not best or (best[0] < 1.0 and fz >= max_fz):
            break
        fz += best[0] < 1.0
        t1, w1 = t1 + best[1], w1 + best[2]
        pe = words[w1 - 1].kpos + len(words[w1 - 1].src)
    # → إلى أوّله — إلا إن بدأ بحرف عطفٍ خارج العلامة أو بعد حرف عطفٍ أسقطه المقتبِس
    if c.a_off == 0 and ps == words[w0].kpos:
        while t0 > 0 and w0 > 0:
            best = _step(tx, ref, t0 - 1, w0 - 1, -1, sura, fuzzy_ok(), explicit)
            if not best or (best[0] < 1.0 and fz >= max_fz):
                break
            fz += best[0] < 1.0
            t0, w0 = t0 - best[1], w0 - best[2]
            ps = words[w0].kpos
    a_key = "".join(t.key for t in toks[t0:t1])[c.a_off:]
    return _Cand(t0, t1, c.a_off, ps, pe, round(_ratio(a_key, ref.stream[ps:pe]), 3), fz)


def _wkey(ref: Reference, w: int) -> str:
    x = ref.words[w]
    return ref.stream[x.kpos:x.kpos + len(x.src)]


def _osa(a: str, b: str) -> int:
    """مسافةُ التحرير مع تبادل حرفين متجاورين (عطبُ القراءة الشائع: «الاثنين» ↔ «الانثيين»)."""
    d = [[i + j if not i * j else 0 for j in range(len(b) + 1)] for i in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[len(a)][len(b)]


def _damaged(a: str, b: str, min_len: int = 4) -> float:
    """تشابهُ كلمةٍ معطوبة بأصلها، أو 0 إن لم يكن الفرقُ عطباً.

    ⛔ الفرقُ في طرف الكلمة وحده (زيادةُ حرفٍ أو نقصُه أوّلاً أو آخراً: «واحدة»/«واحد»، «ويعقوب»/«يعقوب»)
    صيغةٌ أخرى كتبها المؤلف لا عطبُ قراءة — فلا تُبدَل بلفظ الآية.
    """
    if min(len(a), len(b)) < min_len or a.startswith(b) or b.startswith(a) or a.endswith(b) or b.endswith(a):
        return 0.0
    return 1 - _osa(a, b) / max(len(a), len(b))


def _step(tx: _Text, ref: Reference, t: int, w: int, d: int, sura: int,
          fuzzy_ok: bool, explicit: bool = False) -> tuple[float, int, int] | None:
    """أفضلُ خطوةٍ من ثلاث: كلمةٌ بكلمة، أو كلمتان من النصّ بكلمة (شطرٌ)، أو كلمةٌ بكلمتين (وصل).

    ⛔ والعطبُ لا يُقبل إلا كلمةً بكلمة أو شطراً: وصلُ كلمتين من المصحف بكلمةٍ معطوبة يطابق كلاماً
    آخر («مولى» ≈ «مَا عَلَى»، «منهم» ≈ «مِنْ أَهْلِ») — قيس على المخزن.
    """
    toks, nw = tx.toks, len(ref.words)
    best = None
    for na, nq in ((1, 1), (2, 1), (1, 2)):
        ti = sorted(t + d * j for j in range(na))
        wi = sorted(w + d * j for j in range(nq))
        if ti[0] < 0 or ti[-1] >= len(toks) or wi[0] < 0 or wi[-1] >= nw:
            continue
        if any(ref.sura_of[ref.words[i].ayah][0] != sura for i in wi):
            continue
        a = "".join(toks[i].key for i in ti)
        b = "".join(_wkey(ref, i) for i in wi)
        last_a = toks[ti[-1]].kpos + len(toks[ti[-1]].key) - 1
        last_q = ref.words[wi[-1]].kpos + len(ref.words[wi[-1]].src) - 1
        if not _agree(tx, ref, last_a, last_q):
            continue
        r = 1.0 if a == b else (_damaged(a, b, EXPLICIT_WORD_LEN if explicit else 4)
                                if fuzzy_ok and nq == 1 else 0.0)
        if r >= TOKEN_RATIO and (best is None or r > best[0]):
            best = (r, na, nq)
    return best


def _explicit(text: str) -> list[tuple[int, int]]:
    """تنصيصُ المؤلف على القرآن: ما بين ﴿ ﴾، وما بين قوسين بعد «قوله تعالى» ونحوها — (بدايةُ القوس، بعد نهايته)."""
    out = [(m.start(), m.end()) for m in re.finditer(r"﴿[^﴿﴾]{1,600}﴾", text)]
    shadow, where = [], []
    for i, ch in enumerate(text):
        for c in normalize(ch) if not ch.isspace() else " ":
            shadow.append(c)
            where.append(i)
    sh = "".join(shadow)
    cue = re.compile(r"(?<!\S)(?:[وفبلك]?قوله|[وف]?قال|[وفل]?قول)\s+(?:الله\s+)?(?:تعالي|سبحانه(?:\s+وتعالي)?|عز\s+وجل)"
                     r"[\s:،]*([(«\"“])")
    for m in cue.finditer(sh):
        o = where[m.start(1)]
        close = BRACKETS[text[o]]
        e = text.find(close, o + 1)
        if 0 < e - o <= 600:
            out.append((o, e + 1))
    return sorted(set(out))


def find(text: str, ref: Reference | None = None) -> list[Span]:
    """كلُّ مقطعٍ قرآنيٍّ في `text` بقراره — قراءةٌ فقط، لا يغيّر شيئاً."""
    ref = ref or reference()
    tx = _Text(text)
    explicit = _explicit(text)

    def inside(c: _Cand) -> bool:
        a, b = tx.toks[c.t0].start, tx.toks[c.t1 - 1].end
        return any(o <= a and b <= e for o, e in explicit)

    cores = [c for c in _cores(tx, ref) if c.t1 - c.t0 >= SEED_TOKENS]
    cands = [_grow(tx, ref, c, inside(c)) for c in cores]

    def detected(c: _Cand) -> bool:
        n, a_len = c.t1 - c.t0, len("".join(t.key for t in tx.toks[c.t0:c.t1])) - c.a_off
        chars = min(c.chars, a_len)
        if c.ratio < DETECT_RATIO:
            return False
        if inside(c):
            return chars >= EXPLICIT_MIN_CHARS and (n >= EXPLICIT_MIN_TOKENS or chars >= MIN_CHARS)
        return chars >= MIN_CHARS and n >= MIN_TOKENS

    ok = sorted((c for c in cands if detected(c)), key=lambda c: (-(c.t1 - c.t0), -c.ratio, c.t0, c.ps))
    chosen: list[_Cand] = []
    for c in ok:
        if all(c.t1 <= x.t0 or c.t0 >= x.t1 for x in chosen):
            chosen.append(c)
    spans = [_decide(tx, ref, c, cands) for c in chosen]
    return _with_explicit(text, tx, spans, explicit, cores)


def _decide(tx: _Text, ref: Reference, c: _Cand, cands: list[_Cand]) -> Span:
    """مطابقةٌ وحيدة (بنصّها) بفارقٍ واضح عن الثانية ⇒ إبدال؛ وإلا «﴿…﴾»."""
    same = [x for x in cands if (x.t0, x.t1, x.a_off) == (c.t0, c.t1, c.a_off)]
    texts: dict[str, tuple[float, list[dict], int]] = {}
    for x in same:
        refs, t = ref.slice_of(x.ps, x.pe)
        r0, rs, fz = texts.get(t, (0.0, [], 0))
        if refs[0] not in rs:
            rs = rs + refs
        texts[t] = (max(r0, x.ratio), rs, max(fz, x.fuzzy))
    ranked = sorted(texts.items(), key=lambda kv: -kv[1][0])
    best_text, (best, refs, fz) = ranked[0]
    second = ranked[1][1][0] if len(ranked) > 1 else 0.0
    # ومنافسٌ بمدًى آخر يتداخل معه (آيةٌ أخرى تطابق جزءاً منه): تشابهُه مقيساً على مدى هذا المقطع
    n_here = len("".join(t.key for t in tx.toks[c.t0:c.t1])) - c.a_off
    for x in cands:
        if (x.t0, x.t1, x.a_off) == (c.t0, c.t1, c.a_off) or x.t1 <= c.t0 or x.t0 >= c.t1:
            continue
        if any(not (x.pe <= y.ps or x.ps >= y.pe) for y in same):
            continue                          # الموضعُ نفسُه بمدًى أقصر: ليس منافساً
        n_x = len("".join(t.key for t in tx.toks[x.t0:x.t1])) - x.a_off
        matched = x.ratio * (n_x + x.chars) / 2
        second = max(second, 2 * matched / (n_here + x.chars + max(0, n_here - n_x)))
    a, b = _bounds(tx, c)
    refs = sorted(refs, key=lambda r: (r["surah"], r["ayat"][0]))
    sp = Span(a, b, "replaced", refs, best_text, round(best, 3), fz, found=tx.text[a:b])
    if best < REPLACE_RATIO:
        sp.status, sp.why = "withheld", "below_threshold"
    elif second >= 1.0 or (best < 1.0 and best - second < MARGIN):
        # المطابقةُ الحرفيّةُ التامّةُ وحيدةٌ بنفسها ما لم تشاركها أخرى تامّة بنصٍّ آخر؛
        # والمعطوبةُ لا تُبدَل إلا بفارقٍ واضحٍ عن الثانية
        sp.status, sp.why = "withheld", "ambiguous"
    if sp.status == "withheld":
        sp.refs, sp.text = [], ""
    return sp


def _bounds(tx: _Text, c: _Cand) -> tuple[int, int]:
    """حدّا المقطع في النصّ: من أوّل حرفٍ في أوّل كلمة (أو بعد حرف العطف الملتصق) إلى آخر حرفٍ في آخرها."""
    t0 = tx.toks[c.t0]
    if c.a_off:
        a = t0.src[0] + 1
        while a < t0.end and unicodedata.category(tx.text[a]) in ("Mn", "Mc"):
            a += 1
        a, _ = tx.letters(c.t0, a)
    else:
        a, _ = tx.letters(c.t0)
    _, b = tx.letters(c.t1 - 1)
    return a, b


def _with_explicit(text: str, tx: _Text, spans: list[Span], explicit: list[tuple[int, int]],
                   cores: list[_Cand]) -> list[Span]:
    """يضمّ قوسَي المؤلف حول مقطعٍ ملأهما، ويحجب ما نصّ المؤلفُ أنه قرآنٌ ولم يُردّ إلى مرجعه.

    داخل التنصيص الصريح: ما بقي بلا مقطعٍ من كلماتٍ يُحجب «﴿…﴾» إن كان قصيراً (ثلاثُ كلماتٍ فأقلّ) أو
    غطّت نصفَه نوىً قرآنيةٌ (إلى اثنتي عشرة كلمة)؛ وما سواه كلامُ المؤلف دخل القوسَ لخطأ القراءة في موضع
    إغلاقه، فيبقى كما هو.
    """
    out: list[Span] = []
    for sp in spans:
        a, b = sp.start, sp.end
        while a > 0 and text[a - 1].isspace():
            a -= 1
        while b < len(text) and text[b].isspace():
            b += 1
        if a > 0 and b < len(text) and text[a - 1] in BRACKETS and text[b] == BRACKETS[text[a - 1]]:
            sp.start, sp.end = a - 1, b + 1
        out.append(sp)
    for o, e in explicit:
        if any(sp.start <= o and e <= sp.end for sp in out):
            continue
        toks = [i for i, t in enumerate(tx.toks) if o < t.start and t.end <= e or o <= t.start < e]
        free = [i for i in toks if not any(sp.start <= tx.toks[i].src[-1] < sp.end for sp in out)]
        pieces: list[list[int]] = []
        for i in free:
            if pieces and pieces[-1][-1] == i - 1:
                pieces[-1].append(i)
            else:
                pieces.append([i])
        for pc in pieces:
            a, _ = tx.letters(pc[0])
            _, b = tx.letters(pc[-1])
            covered = {i for c in cores for i in range(max(c.t0, pc[0]), min(c.t1, pc[-1] + 1))}
            if len(pc) > 3 and (len(pc) > 12 or 2 * len(covered) < len(pc)):
                continue                       # كلامُ المؤلف في قوسٍ أُغلق متأخّراً
            if len(pieces) == 1 and len(pc) == len(toks):
                a, b = o, e                    # التنصيصُ كلُّه بلا مرجع: يُحجب بقوسيه
            out.append(Span(a, b, "withheld", why="cue_unresolved", found=text[a:b]))
    return sorted(out, key=lambda s: s.start)


# ───────────────────────────── التحويل ─────────────────────────────

def _marker(sp: Span, ref: Reference) -> str:
    return f"{OPEN}{GAP}{CLOSE}" if sp.status == "withheld" else f"{OPEN}{sp.text}{CLOSE} [{ref.label(sp.refs)}]"


def _record(sp: Span, start: int, end: int, fld: str) -> dict:
    rec = {"field": fld, "start": start, "end": end, "status": sp.status, "ref_sha256": REF_SHA256}
    if sp.status == "replaced":
        rec.update(refs=sp.refs, ratio=sp.ratio)
        if sp.fuzzy:
            rec["fuzzy"] = sp.fuzzy
        if any((r["surah"], a) in SPACING_MODIFIED for r in sp.refs for a in range(r["ayat"][0], r["ayat"][1] + 1)):
            rec["spacing_modified"] = True      # معدَّلةُ المسافات في «مصحفك»: لا تُنسب إلى Tanzil كما هي
    else:
        rec["why"] = sp.why
    return rec


def _segments(value: str, recs: list[dict]) -> list[tuple[int, int]]:
    """ما بين العلامات المسجَّلة: يُكشف كلُّ جزءٍ وحده فلا يمتدّ مقطعٌ عبر علامة."""
    cuts, pos = [], 0
    for r in sorted(recs, key=lambda r: r["start"]):
        cuts.append((pos, r["start"]))
        pos = r["end"]
    cuts.append((pos, len(value)))
    return [(a, b) for a, b in cuts if b > a]


def transform(value: str, fld: str, recs: list[dict] | None = None,
              ref: Reference | None = None) -> tuple[str, list[dict], list[Span]]:
    """يُبدل كلَّ مقطعٍ قرآنيٍّ في `value` حتى لا يبقى مقطعٌ خارج العلامات (نقطةٌ ثابتة)."""
    ref = ref or reference()
    recs = list(recs or [])
    seen: list[Span] = []
    for _ in range(4):
        hits = []
        for a, b in _segments(value, recs):
            hits += [(a, sp) for sp in find(value[a:b], ref)]
        if not hits:
            break
        for a, sp in sorted(hits, key=lambda h: -(h[0] + h[1].start)):
            s, e = a + sp.start, a + sp.end
            mk = _marker(sp, ref)
            value = value[:s] + mk + value[e:]
            delta = len(mk) - (e - s)
            recs = [dict(r, start=r["start"] + delta, end=r["end"] + delta) if r["start"] >= e else r for r in recs]
            recs.append(_record(sp, s, s + len(mk), fld))
            seen.append(sp)
    return value, sorted(recs, key=lambda r: r["start"]), seen


def _fields(c: Corpus):
    """الحقولُ التي يراها المستخدم أو تُشحن ليراها — (المعرّف، اسمُ الحقل المنقَّط، مسارُه في الكيان):

    - مقتطفُ كلّ موضعٍ يُشحن نصُّه (INV-09)، **وعناوينُ مساره** (تُعرض فوق المقتطف في التطبيق والموقع،
      وهي مقروءةٌ آلياً من الطبعة كالمقتطف: «فيما بقي للذكر مثل حظ الانتيين» قيس في الحزمة)؛
    - جسمُ كلّ نصّ (شروحٌ وأسئلةٌ وعللٌ وعناوين)؛ وتعريفاتُ المصطلحات (تُشحن وإن لم تُعرض اليوم).
    ⛔ وخارجها عمداً: ‏`Claim.statement` و`history` (سجلٌّ داخليٌّ لا يُعرض — Screens.kt).
    """
    from .trust import shippable_excerpt
    for k, t in sorted(c.types.items()):
        e = c.entities[k]
        if t == "Locus":
            if e.get("excerpt") and shippable_excerpt(c, e):
                yield k, "excerpt", ("excerpt",)
            for i, x in enumerate(e.get("path") or []):
                if isinstance(x, str) and x:
                    yield k, f"path.{i}", ("path", i)
        elif t == "Text" and e.get("body"):
            yield k, "body", ("body",)
        elif t == "Term":
            for lang, by in sorted((e.get("def") or {}).items()):
                for lv, x in sorted((by or {}).items()):
                    if isinstance(x, str) and x:
                        yield k, f"def.{lang}.{lv}", ("def", lang, lv)


def _get(e: dict, where: tuple):
    for p in where:
        e = e[p]
    return e


def _set(e: dict, where: tuple, value: str) -> dict:
    """نسخةٌ من الكيان بالقيمة الجديدة في مسارها — ⛔ لا يُمسّ الكيانُ الأصليّ ولا ما يشاركه (لقطة المدوّنة)."""
    out = dict(e)
    if len(where) == 1:
        out[where[0]] = value
    elif where[0] == "path":
        out["path"] = [value if i == where[1] else x for i, x in enumerate(e["path"])]
    else:
        out["def"] = {lg: ({lv: (value if (lg, lv) == where[1:] else x) for lv, x in by.items()})
                      for lg, by in e["def"].items()}
    return out


def apply(c: Corpus) -> dict:
    """يحوّل **نسخة الحزمة** في مكانها: لكلّ كيانٍ فيه لفظٌ قرآنيٌّ `quran_spans` والنصُّ من المرجع.

    ⛔ `excerpt_hash` لا يُمسّ: بصمةُ المقتطف كما في الطبعة (هويّتُه وتحقّقُه من المخزن قبل التحويل).
    """
    ref = reference()
    stats = {"entities": 0, "replaced": 0, "withheld": 0}
    touched = set()
    for k, fld, where in list(_fields(c)):
        e = c.entities[k]
        old = [r for r in e.get("quran_spans", []) if r.get("field") == fld]
        value, recs, seen = transform(_get(e, where), fld, old, ref)
        if not seen:
            continue
        others = [r for r in e.get("quran_spans", []) if r.get("field") != fld]
        c.entities[k] = dict(_set(e, where, value), quran_spans=others + recs)
        touched.add(k)
        for sp in seen:
            stats[sp.status] += 1
    stats["entities"] = len(touched)
    return stats


# ───────────────────────────── الحارس ─────────────────────────────

def check_value(value: str, recs: list[dict], ref: Reference | None = None) -> list[str]:
    """(١) كلُّ ﴿…﴾ مسجَّلٌ، ونصُّه يساوي المرجعَ حرفاً ويقع في آياته، وإحالتُه تطابق؛ (٢) لا لفظَ قرآنيٌّ خارجها."""
    ref = ref or reference()
    errs: list[str] = []
    by = {(r["start"], r["end"]): r for r in recs}
    seen = set()
    for m in MARKER.finditer(value):
        r = by.get((m.start(), m.end()))
        if r is None:
            errs.append(f"﴿…﴾ غيرُ مسجَّلٍ في quran_spans: «{m.group(0)[:40]}»")
            continue
        seen.add((m.start(), m.end()))
        if r.get("ref_sha256") != REF_SHA256:
            errs.append(f"بصمةُ المرجع في السجلّ ليست المثبّتة: {r.get('ref_sha256', '')[:12]}")
        if r["status"] == "withheld":
            if m.group(1) != GAP or m.group(2) is not None:
                errs.append(f"مقطعٌ محجوبٌ يحمل نصاً أو إحالة: «{m.group(0)[:40]}»")
            continue
        refs = r.get("refs") or []
        if not refs:
            errs.append(f"مقطعٌ مُبدَلٌ بلا إحالة: «{m.group(1)[:30]}»")
            continue
        try:
            want = {ref.render(x) for x in refs}
            inside = all(m.group(1) in ref.joined(x) for x in refs)
            label = ref.label(refs)
        except (KeyError, ValueError, IndexError) as ex:
            errs.append(f"إحالةٌ غير صالحة {refs}: {ex}")
            continue
        if want != {m.group(1)} or not inside:
            errs.append(f"نصٌّ قرآنيٌّ لا يساوي المرجع حرفاً [{label}]: «{m.group(1)[:40]}»")
        if m.group(2) != label:
            errs.append(f"الإحالةُ المعروضة «{m.group(2)}» ليست «{label}»")
    for r in recs:
        if (r["start"], r["end"]) not in seen:
            errs.append(f"سجلٌّ في quran_spans بلا علامةٍ في موضعه [{r['start']}:{r['end']}]")
    for a, b in _segments(value, [r for r in recs if (r["start"], r["end"]) in seen]):
        for sp in find(value[a:b], ref):
            errs.append(f"لفظٌ قرآنيٌّ غيرُ معلَّم «{sp.found[:50]}»")
    return errs


def guard(c: Corpus) -> list[str]:
    """حارسُ البناء (INV-14): يسقط على أيّ لفظٍ قرآنيٍّ لا يساوي أصلَه، أو غيرِ معلَّم، أو سجلٍّ معلّق."""
    ref = reference()
    errs: list[str] = []
    for k, fld, where in _fields(c):
        e = c.entities[k]
        recs = [r for r in e.get("quran_spans", []) if r.get("field") == fld]
        errs += [f"{k} [{fld}]: {x} (INV-14)" for x in check_value(_get(e, where), recs, ref)]
    return errs


def hits(text: str) -> list[str]:
    """للحرّاس الأخرى (الشروح): نصوصُ المقاطع القرآنية في نصٍّ حرّ، بلا قرار."""
    return [sp.found for sp in find(text)]


# ───────────────────────────── تقرير القراءة ─────────────────────────────

def scan(c: Corpus) -> list[dict]:
    """كشفٌ بلا تحويل على كلّ حقلٍ يراه المستخدم — للقياس والتقرير."""
    out = []
    for k, fld, where in _fields(c):
        for sp in find(_get(c.entities[k], where)):
            out.append({"id": k, "field": fld, "status": sp.status, "why": sp.why, "ratio": sp.ratio,
                        "fuzzy": sp.fuzzy, "refs": [f"{r['surah']}:{r['ayat'][0]}" + (f"-{r['ayat'][1]}" if r['ayat'][1] != r['ayat'][0] else "")
                                                     for r in sp.refs], "found": sp.found, "text": sp.text})
    return out


def main(argv: list[str]) -> int:
    if argv[:1] == ["scan"] and len(argv) > 1:
        from .pack import pack_corpus
        rows = scan(pack_corpus(argv[1]))
        for r in rows:
            print(json.dumps(r, ensure_ascii=False))
        print(f"✓ {len(rows)} مقطعاً قرآنياً في {len({r['id'] for r in rows})} كياناً", file=sys.stderr)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
