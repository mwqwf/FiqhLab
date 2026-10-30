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

**الربطُ بالمسألة (D-211) — بؤرةُ الحكم لا الجملةُ كلُّها:** ردّ الحكّامُ 61 ربطاً من 64 لأنّ الجملة تشارك المسألةَ لفظاً
عامّاً («الجمعة» في «يوم الجمعة»، «التشهّد» في «رفع اليدين من التشهّد»، «السلام» في «سلامة العاقبة»). فالربطُ اليوم:
- **التاءُ المربوطة جزءٌ من الكلمة** (`_tnorm`/`_stem`): «الجمعة» غيرُ «الجمع»، و«سلامة» غيرُ «السلام»، و«الجماعة» غيرُ «الجماع»؛
  وجمعُها ومثنّاها («ات/تين/تان») يعودان إليها.
- **الوزنُ بـIDF على مسائل الحزمة نفسها** (`_index`): (العنوان 2 · السؤال 1 · المتغيّر 1) × ‎ln(1 + N/df)‎، بعد إسقاط العامّ (D-186).
- **البؤرةُ جملةُ الحكم** (`_focus`): من لفظ الحكم إلى أوّل فاصل («قال» · «إذا/لو» · «كما» · «لأنّ» · «وهو» · «بل» · «وإن» …) أو حكمٍ
  جديد، ويسارُه حتى فاصلٍ للنمط الصريح («والصحيح أنهما…» موضوعُه قبله) وللفعل بلا عاطف («ويستحبّ/ولا يجوز» يبدأ جملةً جديدة).
- **المطابقةُ في البؤرة وحدها** (`_rank_masail`): مصطلحان مميِّزان على الأقلّ (لا لفظٌ واحد)، والعتبةُ 0.34 من وزن المسألة، ونصفُ وزن عنوانها
  (`TITLE_MIN`)، ولفظان من عنوانها متقاربان فيها (`PHRASE_GAP`) — موضوعُ المسألة عبارةٌ لا ألفاظٌ متفرّقة.
- **المرشّحُ الأوحدُ الواضح**: مسألتان يطابقهما اللفظُ نفسُه ⇐ `unclear`، إلا أن تُسمّى الأولى بكلّ ألفاظها دون الثانية.
- **لا يُربط ما ليس اختيارَه** (`_excluded`): حكايةُ قول غيره («قول بعض أصحابنا…»، «وقال القاضي…») ⇐ `hikaya`، و«واختاره الكرخي» ⇐
  `hikaya`، والتشبيهُ بعد «كما» ⇐ `tashbih` — إلا الشيخَ وأحمد («قال أحمد وغيره يجوز…» يبقى).
والقياسُ على أحكام الحكّام القائمة (`gold`): الثلاثةُ المقبولة باقيةٌ بمسألتها وقولها، والمردودُ لا يعود إلى مسألته.

**حدودُ الأداة — ما يبقى للمحكّم:**
- جملةٌ بلا مسألةٍ تجتاز قواعدَ الربط تبقى `unlinked` (أو `unclear`/`hikaya`/`tashbih` بسببها): تُعرض في الملفّ ولا تدخل الورقة.
- مسألةٌ فيها قولان بالحكم نفسه، أو جملةٌ بلا لفظِ حكم: تُربط بالمسألة بلا قول (`scope: masala`) ولا تدخل ورقة.
- لا قولَ في المسألة بالحكم المستنبَط (`link: no_qawl_with_hukm` — اختيارٌ خارج الأقوال المُدخلة): ورقتُه مستقلّة (D-207، أدناه).
- الاختيارُ المقيَّد («إلا إذا…»، «في روايةٍ») يُحصد بقيده في المقتطف، والحكّامُ يردّون ما لا يطابق القولَ المعروض.
- ما وراء الكتب التي تشهد بها مواضعُ الحزمة (`pack_kitabs`) لا يُحصد، وحواشي المحقّق (`origin ≠ author`) لا تُقرأ.

**الفئةُ الثانية (D-207): اختيارُه في مسألةٍ تحكيها المدوّنةُ بأقوالٍ أخرى ولا قولَ فيها بحكمه.** يُكتب له **قولٌ جديد** في المسألة
بعد إجماع ورقةٍ عمياءٍ مستقلّة (`export-other` ثمّ `apply-other`): `madhhab: other` والقائلُ ثابتٌ «ابن تيمية (الاختيارات للبعلي)»
و`alim_id` العالِم، وحكمُه حكمُ الاختيار، وقيدُه القيدُ الذي تشترك فيه أقوالُ المسألة الموثوقةُ كلُّها (فرضُ سؤالها) وإلا «بلا قيد»؛
ودعواه بموضعه في المخزن ومقتطفِه الحرفيّ بمسار الاستخراج نفسِه (`extract.claim_rows`، INV-01)، ومعرّفُه بعد أعلى لاحقةٍ في المدوّنة
والقفل (`recast.fresh_id`، INV-08)، ورتبتُه من `trust.compute_rank` وحده. ثمّ يُربط به كيانُ `Ikhtiyar` كالفئة الأولى. ولا يتكرّر:
قولُه القائمُ في المسألة بالحكم نفسه يُربط به ولا يُكتب ثانٍ؛ وحكمان له في مسألةٍ واحدة لا يفصلهما قيدٌ لا يُكتبان بل يذهبان إلى الطابور.
والمرشّحُ الذي لا يُجاب سؤالُ مسألته برمز حكمٍ مطلق (سؤالُ وصفٍ، أو جوابُه قيمة، أو الحكمُ من غير صنف فعله) لا يدخل الورقة ويُعدّ بسببه.

تشغيل:
  python -m fiqhlab_factory.ikhtiyarat harvest <pack>                                   # حتميّ، بلا شبكة
  python -m fiqhlab_factory.ikhtiyarat gold    <pack> [--show]                          # الربطُ على أحكام الأوراق السابقة
  python -m fiqhlab_factory.ikhtiyarat export  <pack> --out DIR --key KEY [--seed S] [--forged N] [--limit N]
  python -m fiqhlab_factory.ikhtiyarat apply   <pack> --dir DIR --key KEY [--dry-run]
  python -m fiqhlab_factory.ikhtiyarat export-other <pack> --out DIR --key KEY [--seed S] [--forged N] [--limit N]
  python -m fiqhlab_factory.ikhtiyarat apply-other  <pack> --dir DIR --key KEY [--dry-run]
  python -m fiqhlab_factory.ikhtiyarat export-link  <pack> --out DIR --key KEY [--seed S] [--forged N] [--batch N] [--limit N] [--dry-run]
  python -m fiqhlab_factory.ikhtiyarat apply-link   <pack> --dir DIR --key KEY [--dry-run]   # D-228: يحفظ الربطَ في الدفتر ثمّ harvest
  python -m fiqhlab_factory.ikhtiyarat derive       <pack> [--dry-run]   # D-229: Ikhtiyar من أقوال كتب الاختيار بـalim_id
  ثمّ: python -m fiqhlab_factory.claims --lock   (ويُودَع `claims/ids.lock` مع الدعاوى)
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

from . import sabab as _sb
from .arabic import literal, normalize
from .claims import ROOT, in_kitab, load, pack_kitabs, row_pack, write_pack_candidates
from .trust import excerpt_hash, load_store

NAME = "ikhtiyarat"
SOURCE = "src:al-ikhtiyarat-al-fiqhiyya"
ALIM = "alim:ibn-taymiyya"
CANDIDATES = ROOT / "qa" / "ikhtiyarat_candidates.jsonl"
REJECTED = "اختيارٌ منسوبٌ إلى ابن تيمية لم يوافق عليه الحكّام"
VERSION = "ikhtiyarat.v1"
MIN_SCORE = 0.34          # أدنى نسبةٍ من وزن مصطلحات المسألة (في بؤرة الحكم)
MIN_MATCHED = 2           # وأدنى عددٍ من مصطلحاتها — مصطلحٌ واحدٌ لا يعيّن مسألة إلا مسألةً ليس لها غيرُه (D-211)
BEFORE_WORDS = 8          # كلماتٌ قبل النمط تدخل المقتطف (موضوعُ الجملة يسبق فعلَها)
MAX_WORDS = 30            # وأقصى امتدادٍ بعده
WEAK = 0.85               # معاملُ ثقة أنماط الفعل المجرّد
GENERIC_SHARE = 0.2       # مصطلحٌ في خُمس مسائل الحزمة فأكثر عامٌّ لا يميّز مسألة («صلاة» في 181 من 383 مسألةً)
GENERIC_MIN_MASAIL = 10   # ولا يُحكم بالعموم في حزمةٍ أصغر من هذا (عيّناتُ الاختبار)
TITLE_MIN = 0.5           # D-211: ألفاظُ البؤرة تسمّي نصفَ وزن عنوان المسألة (IDF) على الأقلّ
PHRASE_GAP = 3            # ولفظان مختلفان من العنوان متقاربان فيها: بينهما لفظتان على الأكثر
FOCUS_WORDS = 12          # أقصى امتداد البؤرة بعد لفظ الحكم (وقبلَه حدُّ المقتطف: `BEFORE_WORDS`)
CLEAR_MARGIN = 0.1        # مرشّحٌ ثانٍ بغير ألفاظ الأوّل وبدرجةٍ دون هذا الفارق عنه ⇐ لا مرشّحَ واضح
# روابطُ لا مسألةَ فيها (scope: unlinked) — كلٌّ بسببه في `reason`
LINK_UNCLEAR, LINK_HIKAYA, LINK_TASHBIH = "unclear", "hikaya", "tashbih"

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
_SUFFIXES = ("هما", "تين", "تان", "ات", "ون", "ين", "ان", "هم", "هن", "ها", "ه", "ي", "ك")
_TA_PLURAL = ("تين", "تان", "ات")   # مثنّى ما آخرُه تاءٌ مربوطةٌ وجمعُه يعودان إليها: ركعتين/ركعات ⇐ ركعة
_PUNCT = re.compile(r"[^\w\s]")
# D-211: `normalize` يجعل التاءَ المربوطة هاءً فيجرّدها `_stem` كأنها ضمير — فكانت «الجمعة» و«الجمع» جذعاً واحداً («جمع»)
# فربطت خمسَ جملٍ عن «الجمع» (بين الصلاتين، و«جمعها»، و«جمع قبر») بمسألة حكم صلاة الجمعة، وجملتَي «سلامة العاقبة» بمسألة
# ردّ السلام. فتُحفظ التاءُ في المصطلحات ببديلٍ مؤقّت (حرفٌ عربيٌّ لا يمسّه `normalize`) ثمّ تعود؛ ونصُّ المخزن يحفظها:
# «الصلاه» و«الجمعه» صفرٌ في «الاختيارات».
_TA = "\u06c3"   # ARABIC LETTER TEH MARBUTA GOAL


def _tnorm(text: str) -> str:
    """`normalize` بتاءٍ مربوطةٍ محفوظة."""
    return normalize(text.replace("ة", _TA)).replace(_TA, "ة")


def _stem(tok: str) -> str:
    for p in _PREFIXES:
        if tok.startswith(p) and len(tok) - len(p) >= 3:
            tok = tok[len(p):]
            break
    if tok.endswith("ة"):   # التاءُ المربوطة من الكلمة لا ضميرٌ يُجرَّد
        return tok
    for s in _SUFFIXES:
        if tok.endswith(s) and len(tok) - len(s) >= 3:
            return tok[:-len(s)] + ("ة" if s in _TA_PLURAL else "")
    return tok


def _term(tok: str) -> str | None:
    """مصطلحُ لفظةٍ واحدة (بعد `_tnorm`) أو None: لا أداةَ ولا لفظَ حكمٍ ولا ما قصر عن ثلاثة أحرف."""
    tok = _PUNCT.sub("", tok)
    if not tok or tok.isdigit() or tok.replace("ة", "ه") in _STOP:   # `_STOP` بالتطبيع المعتاد (هاءً)
        return None
    st = _stem(tok)
    return st if len(st) >= 3 and st.replace("ة", "ه") not in _STOP else None


def terms(text: str) -> set[str]:
    """مصطلحاتُ نصٍّ: جذوعٌ بلا أدواتٍ ولا ألفاظِ حكمٍ ولا ما قصر عن ثلاثة أحرف، والتاءُ المربوطة محفوظة (D-211)."""
    return {t for t in map(_term, _PUNCT.sub(" ", _tnorm(text)).split()) if t}


def _index(c, pack: str) -> tuple[dict[str, dict[str, float]], dict[str, set[str]], dict[str, float]]:
    """(أوزانُ مصطلحات كلّ مسألةٍ حيّة، ومصطلحاتُ عنوانها، وIDF كلِّ مصطلح) على مسائل الحزمة نفسها (D-211).
    الوزنُ = (العنوان 2، والسؤالُ وأسماءُ المتغيّرات 1) × ‎ln(1 + N/df)‎: ما يميّز مسألةً من مسائل حزمتها يثقل، وما يشيع فيها يخفّ."""
    ar = {(t["key"], t.get("kind")): t["body"] for t in c.of("Text") if t["lang"] == "ar"}
    names = {t["key"]: t["body"] for t in c.of("Text") if t["lang"] == "ar" and t.get("kind") == "name"}
    out: dict[str, dict[str, float]] = {}
    titles: dict[str, set[str]] = {}
    for m in c.of("Masala"):
        if m.get("bab_id") != f"bab:{pack}" or m.get("status", "active") == "retired":
            continue
        w: dict[str, float] = {}
        head = terms(ar.get((m["title_key"], "title"), ""))
        for t in head:
            w[t] = w.get(t, 0) + 2
        for t in terms(ar.get((m.get("question_key"), "question"), "")):
            w[t] = w.get(t, 0) + 1
        for vid in m.get("variables", []):
            v = c.entities.get(vid) or {}
            for t in terms(names.get(v.get("name_key", ""), "")):
                w[t] = w.get(t, 0) + 1
        if w:
            out[m["id"]], titles[m["id"]] = w, head
    # ⛔ المصطلحُ العامّ يُسقَط من كلّ المسائل: كان «صلا» وحدَه (في 47٪ من مسائل الصلاة) يربط جملةً عن تأخير الصلاة أو الأذان
    #    بمسألة وجوب التشهّد (مصطلحاها «صلا» و«تشهد» فيكفيها مصطلحٌ واحد) بدرجة 0.5 — رُصد 2026-10-26 في أوّل حصاد.
    generic = generic_terms(out)
    out = {mid: {t: x for t, x in w.items() if t not in generic} for mid, w in out.items()}
    out = {mid: w for mid, w in out.items() if w}
    df: dict[str, int] = {}
    for w in out.values():
        for t in w:
            df[t] = df.get(t, 0) + 1
    idf = {t: math.log(1 + len(out) / n) for t, n in df.items()}
    return ({mid: {t: x * idf[t] for t, x in w.items()} for mid, w in out.items()},
            {mid: titles[mid] - generic for mid in out}, idf)


def masala_terms(c, pack: str) -> dict[str, dict[str, float]]:
    """لكلّ مسألةٍ حيّةٍ في الحزمة: المصطلحُ ⇐ وزنُه بـIDF (`_index`)، بعد إسقاط المصطلح العامّ (D-186)."""
    return _index(c, pack)[0]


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


def _positions(tokens: list[str], keep=None) -> dict[str, list[int]]:
    """المصطلح ⇐ مواضعُه في اللفظات (`keep`: المواضعُ المعتبرة وحدها، وإلا كلُّها)."""
    out: dict[str, list[int]] = {}
    for i, tok in enumerate(tokens):
        if keep is None or i in keep:
            if (t := _term(tok)):
                out.setdefault(t, []).append(i)
    return out


def _near(head: set[str], pos: dict[str, list[int]]) -> bool:
    """لفظان مختلفان من العنوان بينهما `PHRASE_GAP - 1` لفظةً على الأكثر — الموضوعُ عبارةٌ لا ألفاظٌ متفرّقة."""
    at = sorted((i, t) for t in head for i in pos.get(t, ()))
    return any(t1 != t2 and abs(j - i) <= PHRASE_GAP for k, (i, t1) in enumerate(at) for j, t2 in at[k + 1:])


def _rank_masail(pos: dict[str, list[int]], index: dict[str, dict[str, float]],
                 titles: dict[str, set[str]] | None = None,
                 idf: dict[str, float] | None = None) -> list[tuple[float, str, list[str]]]:
    """المسائلُ التي تجتاز قواعدَ الربط مرتّبةً بالدرجة (نسبةُ الوزن المطابَق) ثمّ بالمعرّف — حتميّ (D-211):
    مصطلحان على الأقلّ (أو مصطلحُ المسألة الوحيد)، و`MIN_SCORE`؛ ومع `titles`: نصفُ وزن العنوان (`TITLE_MIN`) ولفظان منه متقاربان."""
    have = set(pos)
    out = []
    for mid, w in index.items():
        hit = sorted(t for t in w if t in have)
        if len(hit) < min(MIN_MATCHED, len(w)):
            continue
        score = sum(w[t] for t in hit) / sum(w.values())
        if score < MIN_SCORE:
            continue
        if titles is not None:
            head = titles.get(mid) or set(w)
            weight = {t: (idf or {}).get(t, 1.0) for t in head}
            if sum(weight[t] for t in head if t in have) < TITLE_MIN * sum(weight.values()):
                continue
            if len(head) >= 2 and not _near(head, pos):
                continue
        out.append((round(score, 3), mid, hit))
    return sorted(out, key=lambda x: (-x[0], x[1]))


def match_masala(sentence: str, index: dict[str, dict[str, float]], titles: dict[str, set[str]] | None = None,
                 idf: dict[str, float] | None = None) -> list[tuple[float, str, list[str]]]:
    """`_rank_masail` على مصطلحات النصّ كلِّه (والحصادُ يمرّر بؤرةَ الحكم وحدها)."""
    return _rank_masail(_positions(_tnorm(sentence).split()), index, titles, idf)


def _hukm_at(text: str) -> tuple[str | None, str, int, int]:
    """(الرمز، اللفظ، بدايتُه، نهايتُه) لأوّل لفظِ حكمٍ في النصّ (مع سالبه)؛ وإن تلاه «بل …» فما بعد «بل»."""
    found = []
    for rx, h, nh in _CUE_RE:
        for m in rx.finditer(text):
            found.append((m.start(), m.end(), (nh if m.group("neg") else h), m.group(0), bool(m.group("neg"))))
    if not found:
        return None, "", -1, -1
    found.sort()
    pos, end, h, word, neg = found[0]
    if neg:
        bal = _BAL.search(text, end)
        later = [f for f in found if bal and f[0] > bal.start() and not f[4]]
        if later:
            pos, end, h, word, _ = later[0]
    return h, word, pos, end


def hukm_of(text: str) -> tuple[str | None, str]:
    """أوّلُ لفظِ حكمٍ في النصّ (مع سالبه)؛ وإن تلاه «بل …» أُخذ ما بعد «بل». يعيد (الرمز، اللفظ)."""
    h, word, _, _ = _hukm_at(text)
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


def _tok_at(clause: str, s0: int, x: int) -> int:
    """عددُ لفظات المقتطف (`clause[s0:…]` بلا «،: » في أوّله) قبل الموضع `x` — أي رقمُ اللفظة التي تبدأ عنده."""
    return len(clause[s0:x].lstrip(" ،:").split())


def _marks(clause: str, s0: int, s: int, e: int, cue: tuple[int, int] | None) -> dict:
    """مواضعُ النمط ولفظِ الحكم في لفظات المقتطف (`at` · `at_end` · `cue_at`، وNone بلا لفظ حكم) — للبؤرة (D-211)."""
    return {"at": _tok_at(clause, s0, s), "at_end": _tok_at(clause, s0, e) - 1,
            "cue_at": _tok_at(clause, s0, cue[1]) - 1 if cue else None}


def sentences(text: str) -> list[dict]:
    """جملُ الاختيار في نصٍّ مطبَّع: نوعُها وموضعُها ومقتطفُها (حرفيٌّ من النصّ) وحكمُها المستنبَط،
    ومواضعُ نمطها ولفظِ حكمها في لفظات المقتطف (`at`/`at_end`/`cue_at`)."""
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
            h, word, cs, ce = _hukm_at(clause[e:end])
            out.append({"kind": kind, "pos": a + s0, "sentence": clause[s0:end].strip(" ،:"), "hukm": h,
                        "hukm_word": word, "strength": 1.0,
                        **_marks(clause, s0, s, e, (e + cs, e + ce) if h else None)})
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
            h, word, cs, ce = _hukm_at(clause[s:end])
            kind = ("la_" if m.group("neg") else "") + _VERBS[m.group("verb")]
            out.append({"kind": kind, "pos": a + s0, "sentence": clause[s0:end].strip(" ،:"), "hukm": h,
                        "hukm_word": word, "strength": WEAK,
                        **_marks(clause, s0, s, e, (s + cs, s + ce) if h else None)})
    return sorted(out, key=lambda r: r["pos"])


# ── بؤرةُ الحكم (D-211): جملةُ لفظ الحكم وحدها، لا المقتطفُ كلُّه ──────────────────────────────────
# فاصلٌ يبدأ جملةً جديدة (بعاطفٍ أو بلا عاطف): حكايةٌ · شرطٌ أو ظرف · انتقالٌ · تعليلٌ أو تشبيه · ابتداءٌ جديد
_NARRATE = {normalize(w) for w in "قال قالت قالوا يقول يقال قيل قول حكي حكى روي نقل علله".split()}
_BREAK = _NARRATE | {normalize(w) for w in (
    "نص اذا لو لولا متى كلما حيث اذ اما كذلك ثم لكن باب فصل لان لانه لانها لانهما لانهم كما فان فانه فانها "
    "وهو وهي وهذا وهذه فهو فهي فهذا فهذه").split()}
# ولا تقطع إلا يمينَ الحكم: «لا يجب بل يستحبّ» حكمٌ واحد يختاره `hukm_of`، و«ولا/وإن…» بعده جملةٌ أخرى
_BREAK_RIGHT = {normalize(w) for w in "بل ولا فلا ولم وان وانه وانها".split()}
_NEG_CONJ = {"ولا", "فلا", "ولم", "فلم"}
_RELATIVE = {normalize(w) for w in "الذي التي الذين اللذين اللتين اللاتي اللواتي".split()}
_TASHBIH = {"كما", "وكما", "فكما"}
# القائلُ الذي لا تُعدّ حكايتُه حكايةَ غيره: الشيخُ نفسُه، وأحمدُ الذي يُستدلّ بنصّه في هذا الكتاب
_OWN = [normalize(p).split() for p in ("الشيخ", "شيخنا", "شيخ الإسلام", "أبو العباس", "ابن تيمية", "أحمد",
                                        "الإمام أحمد", "أبو عبد الله", "الإمام")]
# بعد «قال» أو «اختاره» بلا قائلٍ مسمًّى («وقال في موضع آخر…»، «واختاره في…»): القائلُ صاحبُ الكتاب
_IMPLICIT = {normalize(w) for w in "في عن عنه عنهم من على له هو ايضا ان انه".split()}
_NOUN_CUE = re.compile(r"[وف]?(?:ال)?(?:واجب|واجبه|فرض|سنه|مستحب|مستحبه|مسنون|مسنونه|جايز|جايزه|حرام|محرم|مكروه|مكروهه"
                       r"|مباح|مباحه|باطل|باطله)")
_VERB_TOKEN = re.compile(r"[وف]?(?:" + "|".join(_VERBS) + ")")


def _bare(tok: str) -> str:
    """اللفظةُ بلا واوِ العطف أو فائه إن كان ما بعدهما فاصلاً («وقال» ⇐ «قال»، «ولو» ⇐ «لو»)."""
    return tok[1:] if len(tok) > 2 and tok[0] in "وف" and tok[1:] in _BREAK else tok


def _is_break(tok: str, right: bool) -> bool:
    return _bare(tok) in _BREAK or (right and tok in _BREAK_RIGHT)


def _is_cue(tok: str) -> bool:
    """لفظةٌ تبدأ حكماً جديداً (فعلُ حكمٍ أو اسمُه أو مصدرُه)."""
    return bool(_VERB_TOKEN.fullmatch(tok) or _NOUN_CUE.fullmatch(tok)
                or any(rx.fullmatch(tok) for rx, _, _ in _CUE_RE))


def _own(toks: list[str], i: int) -> bool:
    return any(toks[i:i + len(p)] == p for p in _OWN)


def _focus(toks: list[str], s: dict) -> tuple[set[int], int | None]:
    """(مواضعُ بؤرة الحكم في لفظات المقتطف، وموضعُ فاصلها الأيسر أو None). البؤرةُ: النمطُ إلى لفظ الحكم ما لم يعترض فاصل
    («قال أبو العباس… لو فعل… محرّم» حكمُها في جملةٍ أخرى)، ثمّ يمينُه إلى فاصلٍ أو حكمٍ جديد (`FOCUS_WORDS`)، ويسارُه حتى فاصلٍ
    للنمط الصريح (موضوعُ «والصحيح أنهما…» قبله) وللفعل بلا عاطفٍ ولا موصول («ويستحبّ…/ولا يجوز…» يبدأ جملةً موضوعُها بعده)."""
    at, at_end, cue = s["at"], s["at_end"], s.get("cue_at")
    explicit = s["kind"] in EXPLICIT
    hi = at_end
    for i in range(at_end + 1, (cue if cue is not None else at_end) + 1):
        if _is_break(toks[i], right=False):
            break
        hi = i
    idx = set(range(at, hi + 1))
    first, prev = toks[at], (toks[at - 1] if at else "")
    conj = first in _NEG_CONJ or prev in _NEG_CONJ \
        or (first[:1] in "وف" and _VERB_TOKEN.fullmatch(first[1:]) is not None)   # «ويستحبّ» · «ولا يجوز» · «ولم يستحبّ»
    left_ok = explicit or not (conj or prev in _RELATIVE)
    left = None
    if left_ok:
        for i in range(at - 1, -1, -1):
            idx.add(i)
            if _is_break(toks[i], right=False):
                left = i
                break
    for i in range(hi + 1, min(len(toks), hi + 1 + FOCUS_WORDS)):
        if _is_break(toks[i], right=True) or _is_cue(toks[i]):
            break
        idx.add(i)
    return idx, left


def _excluded(toks: list[str], s: dict, left: int | None) -> str | None:
    """`tashbih` أو `hikaya` لجملةٍ ليست اختيارَه، وإلا None: فعلُ حكمٍ بعد «كما» تشبيهٌ يُستشهد به · «واختاره/واختارها» بعده
    مختارٌ مسمًّى غيرُ الشيخ · فعلُ حكمٍ في جملةٍ تبدأ بحكاية قولِ قائلٍ مسمًّى غيرِ الشيخ وأحمد («قول بعض أصحابنا لا يجوز…»).
    ⛔ والنمطُ الصريح («والصحيح…»، «قال أبو العباس…») تبنٍّ بلفظه: لا يُعدّ ما قبله حكايةً تُسقطه."""
    at, kind = s["at"], s["kind"]
    if kind in EXPLICIT:
        if kind == "ikhtara" and re.fullmatch(r"[وف]?اختار(?:ه|ها)", toks[at]) and at + 1 < len(toks):
            nxt = toks[at + 1]
            if not _own(toks, at + 1) and nxt not in _IMPLICIT and not _is_break(nxt, True) and not _is_cue(nxt):
                return LINK_HIKAYA
        return None
    if (toks[at - 1] if at else "") in _TASHBIH:
        return LINK_TASHBIH
    if left is not None and _bare(toks[left]) in _NARRATE and left + 1 < len(toks) \
            and not _own(toks, left + 1) and toks[left + 1] not in _IMPLICIT:
        return LINK_HIKAYA
    return None


def _qawls_of(c, mid: str) -> list[dict]:
    return sorted((q for q in c.of("Qawl") if q["masala_id"] == mid and q.get("status", "active") == "active"),
                  key=lambda q: q["id"])


class Linker:
    """ربطُ جملة الاختيار بمسألةٍ من الحزمة (D-211) — فهرسُ الحزمة يُبنى مرّةً لكلّ حصاد."""

    def __init__(self, c, pack: str):
        self.index, self.titles, self.idf = _index(c, pack)

    def link(self, s: dict, shown: str) -> dict:
        """`{masala_id, link, score, matched, focus, why}` لجملةٍ من `sentences` بنصّها الحرفيّ `shown`.
        `link`: `masala` · `unlinked` · `unclear` (مسألتان بالدليل نفسه أو متقاربتان) · `hikaya` · `tashbih`."""
        toks = s["sentence"].split()
        lex = _tnorm(shown).split()
        if len(lex) != len(toks):   # لم يُستردّ الأصلُ لفظةً بلفظة: المصطلحاتُ من المطبَّع (التاءُ المربوطة هاءٌ فيه)
            lex = toks
        f, left = _focus(toks, s)
        out = {"masala_id": None, "link": "unlinked", "score": 0.0, "matched": [],
               "focus": " ".join(toks[i] for i in sorted(f))}
        why = [f"بؤرةُ الحكم «{out['focus']}»"]
        if (skip := _excluded(toks, s, left)):
            why.append("حكايةُ قولِ غيره أو اختيارِه بلا تبنٍّ — لا تُربط" if skip == LINK_HIKAYA
                       else "تشبيهٌ بعد «كما» يُستشهد به لا حكمُ مسألة — لا يُربط")
            return dict(out, link=skip, why=why)
        pos = _positions(lex, f)
        ranked = _rank_masail(pos, self.index, self.titles, self.idf)
        if not ranked:
            why.append("لا مسألةَ في الحزمة تبلغ عتبةَ المطابقة في بؤرة الحكم")
            return dict(out, why=why)
        score, mid, hit = ranked[0]
        out.update(score=score, matched=hit)
        if (doubt := _unclear(ranked, pos, self.index)):
            why.append(f"⚠ لا مرشّحَ واضح: {mid} و{doubt}")
            return dict(out, link=LINK_UNCLEAR, why=why)
        why.append(f"مطابقةُ {len(hit)} مصطلحاً من المسألة ({'، '.join(hit)}) في بؤرة الحكم بدرجة {score:.2f}")
        return dict(out, masala_id=mid, link="masala", why=why)


def _unclear(ranked: list[tuple[float, str, list[str]]], pos: dict[str, list[int]],
             index: dict[str, dict[str, float]]) -> str | None:
    """«المسألةُ الثانية — سببُ الغموض» إن لم يكن الأوّلُ مرشّحاً واضحاً، وإلا None: مسألةٌ أخرى يطابقها اللفظُ نفسُه ولا تتفرّد الأولى
    بتسمية كلّ ألفاظها («سجود التلاوة واجب» يسمّي مسألةَ حكمه كلَّها دون «سجود التلاوة في الأوقات المنهيّ عنها»)، أو أخرى بألفاظٍ
    غيرِ ألفاظها ودرجةٍ دون `CLEAR_MARGIN` عنها."""
    score, mid, hit = ranked[0]

    def named(m: str) -> bool:   # المسألةُ مسمّاةٌ في البؤرة بكلّ ألفاظها
        return all(t in pos for t in index[m])

    same = [m for _, m, h in ranked[1:] if h == hit]
    if same and not (named(mid) and not any(named(m) for m in same)):
        return f"{same[0]} — اللفظُ نفسُه ({'، '.join(hit)})"
    close = [m for sc, m, h in ranked[1:] if h != hit and score - sc < CLEAR_MARGIN]
    return f"{close[0]} — درجتان متقاربتان" if close else None


def harvest(pack: str, claims_dir: Path | None = None, store: Path | None = None, source_id: str = SOURCE,
            kitab=None) -> list[dict]:
    """مرشّحو الاختيارات حتميّاً: لكلٍّ نمطُه ومقتطفُه وصفحتُه ومسألتُه المرشَّحة وقولُه (إن تبيّن الحكم) ودرجتُه وسببُه
    وبؤرةُ حكمه التي رُبط بها (D-211)."""
    c = load(claims_dir or ROOT / "claims")
    if kitab is None:   # D-177: كتبُ الحزمة من مواضعها؛ حزمةٌ بلا مواضع ⇐ لا حصاد
        kitab = pack_kitabs(c, pack)
    linker = Linker(c, pack)
    # D-228: ما ربطه حكّامُ ورقة الربط بإجماعهم يُقرأ من دفترها — والمسألةُ حيّةٌ في الحزمة وإلا لم يُعتدّ بالربط
    book = {k: v for k, v in judged_links(_links_path(claims_dir)).items() if v.get("masala_id")
            and v["masala_id"].startswith(f"masala:{pack}.") and c.types.get(v["masala_id"]) == "Masala"
            and c.entities[v["masala_id"]].get("status", "active") != "retired"}
    segs = load_store(source_id, store) if store else load_store(source_id)
    out: list[dict] = []
    for seg in segs:
        if not in_kitab(seg, kitab) or seg.get("origin", "author") != "author":
            continue
        text, page = normalize(seg["text"]), seg.get("page")
        for s in sentences(text):
            if len(s["sentence"]) < 8:
                continue
            shown = literal(s["sentence"], seg["text"]) or s["sentence"]
            got = linker.link(s, shown)
            judged = book.get(link_ident({"source_id": source_id, "page": page, "excerpt": s["sentence"]}))
            if judged and got["link"] in ("unlinked", LINK_UNCLEAR):
                got = dict(got, masala_id=judged["masala_id"], link="masala", score=1.0, matched=[],
                           why=got["why"] + [f"ربطته ورقةُ الربط العمياء بإجماع حكّامها ({judged['sheet']}، D-228)"])
            mid, qid, link, score, hit = got["masala_id"], None, got["link"], got["score"], got["matched"]
            why = [f"نمطُ «{KIND_AR.get(s['kind'], s['kind'])}»"] + got["why"]
            if mid:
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
            out.append({"kind": s["kind"], "source_id": source_id, "page": page, "path": seg["path"],
                        "excerpt": s["sentence"], "shown": shown, "hukm": s["hukm"], "alim_id": ALIM,
                        "masala_id": mid, "qawl_id": qid, "score": score,
                        "confidence": round(score * s["strength"], 3) if mid else 0.0, "matched": hit, "link": link,
                        "scope": "qawl" if qid else ("masala" if mid else "unlinked"), "focus": got["focus"],
                        "reason": " · ".join(why)})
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
                 "by_link": {}, "by_kind": {}}
    for r in rows:
        out["by_kind"][r["kind"]] = out["by_kind"].get(r["kind"], 0) + 1
        out["by_link"][r["link"]] = out["by_link"].get(r["link"], 0) + 1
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


def _hukm_ar(c, h: str) -> str:
    """لفظُ الحكم العربيّ من معجم المدوّنة (`term:hukm.*`)، وإلا البديلُ الثابت — لا رمزَ لاتينيّاً لقارئ (INV-11)."""
    terms = {t["id"].split(".", 1)[1].upper(): t["ar"] for t in c.of("Term") if t["id"].startswith("term:hukm.")}
    return terms.get(h, HUKM_AR.get(h, h))


def _qawl_label(c, qid: str, q: dict | None = None) -> str:
    """«القائل: الحكم» — والقولُ الجديدُ الذي لم يُكتب بعدُ يُمرَّر بنفسه (`q`)."""
    holders = {t["id"].split(".", 1)[1]: t["ar"] for t in c.of("Term") if t["id"].startswith("term:madhhab.")}
    q = q if q is not None else c.entities.get(qid, {})
    who = q.get("holder") or holders.get(q.get("madhhab", ""), q.get("madhhab", ""))
    h = (q.get("ruling") or {}).get("hukm", "")
    return f"{who}: {_hukm_ar(c, h)}"


def ikhtiyar_rows(r: dict, c, *, pack: str, vmodel: str, run: str, qawl: dict | None = None) -> list[dict]:
    """صفوفُ اختيارٍ **أجمع الحكّامُ عليه**: موضعٌ (جملةُ الكتاب) ودعوى `ikhtiyar` R1 وكيانُ `Ikhtiyar` — ولا شيءَ في `Qawl.claims`.
    `qawl`: القولُ المستهدَف حين يُكتب في الشوط نفسه فليس في المدوّنة بعدُ (D-207)."""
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
         "statement": f"اختار {_alim_name(c, alim)} في هذه المسألة قولَ «{_qawl_label(c, qid, qawl)}» "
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


def judged_pairs(root: Path = ROOT) -> set[tuple[str, str]]:
    """(المسألة، الجملة) لكلّ ما ردّه حكّامُ ورقتَي الاختيارات أو أحالوه للصياغة (الطابور) — لا يُعرض ثانيةً طلباً لحكمٍ آخر
    (D-048): ⛔ كانت الورقةُ الثانية (2026-10-26) تعيد تسعةً من المردودين في الأولى لأنّ `pending` لم يقرأ الطابور."""
    return {(q.get("masala"), q.get("excerpt")) for q in _sb._queued(root / "qa" / "review_queue.jsonl")
            if q.get("why") in (REJECTED, REJECTED_OTHER, CONFLICT_OTHER)}


def pending(pack: str, candidates: Path = CANDIDATES, root: Path = ROOT) -> list[dict]:
    c = load(root / "claims")
    have, judged = _have(c), judged_pairs(root)
    return [r for r in _rows(candidates) if (r.get("masala_id") or "").startswith(f"masala:{pack}.") and _askable(r, c, have)
            and (r["masala_id"], r["excerpt"]) not in judged]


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


def _round_robin(kinds: dict[str, list[dict]], n: int, fields: tuple[str, ...] = ("excerpt", "question", "qawl", "page"),
                 seen: set[str] | None = None) -> list[tuple[str, None, dict]]:
    """بالتناوب بين الأنواع حتى `n`، بلا تكرارِ بندٍ معروض (`fields`: المقتطفُ والمسألةُ والقولُ والصفحة)،
    ولا بندٍ يطابق ما في `seen` (البنودُ الحقيقيّةُ نفسُها: مزوّرةٌ تطابق حقيقيّاً حرفاً ليست مزوّرة)."""
    seen, out, idx = set(seen or ()), [], {k: 0 for k in kinds}
    while len(out) < n and any(idx[k] < len(v) for k, v in kinds.items()):
        for k, v in kinds.items():
            while idx[k] < len(v) and len(out) < n:
                x = v[idx[k]]
                idx[k] += 1
                sig = json.dumps([x.get(f) for f in fields], ensure_ascii=False)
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
    from .extract import append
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
        slug = _slug(r["source_id"])
        rows = ikhtiyar_rows(r, c, pack=pack, vmodel=vmodel, run=f"{NAME}.{slug}")
        have.add(rows[-1]["id"])
        rows_of.setdefault(slug, []).extend(rows)
    # ⛔ المدوّنةُ تُفحص بعد الكتابة (التحميلُ وحرّاسُ ترجيحات العلماء): خطأٌ جديدٌ يُردّ ويُرفع
    _write_checked(root, pack, rows_of, lambda c2: c2.errors or ulama_guard(c2))
    # ولا يخرج من الطابور ما قُبل إلا بعد أن ثبتت كتابتُه (كان يخرج قبل الفحص فيضيع إن رُدّت الملفّات)
    if lifted:
        _sb._unqueue(queue, REJECTED, lambda q: q.get("excerpt") in lifted)
    return stats


def _slug(source_id: str) -> str:
    return source_id.split(":", 1)[1].replace("-", "_")


def _write_checked(root: Path, pack: str, rows_of: dict[str, list[dict]], check) -> None:
    """يكتب الصفوفَ في `claims/<pack>/ikhtiyarat.<slug>.jsonl` ثمّ يفحص المدوّنة (`check(c) -> [أخطاء]`)؛ فإن ظهر خطأٌ
    رُدّ كلُّ ملفٍّ **بنصّه قبل الكتابة** حرفاً. ⛔ كان الردُّ يحذف من الملفّ كلَّ صفٍّ بمعرّفٍ كتبه الشوط، وفيها موضعٌ
    قائمٌ من قبل تشترك فيه دعوى اختيارٍ سابقة (الجملةُ نفسُها لقولٍ آخر) فيُمحى معرّفٌ مقفل (INV-08)."""
    from .extract import dedupe
    before: dict[Path, str | None] = {}
    for slug, rows in rows_of.items():
        f = root / "claims" / pack / f"{NAME}.{slug}.jsonl"
        before[f] = f.read_text(encoding="utf-8") if f.exists() else None
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in dedupe(_rows(f) + rows)), encoding="utf-8")
    errors = check(load(root / "claims")) if rows_of else []
    if errors:
        for f, text in before.items():
            if text is None:
                f.unlink(missing_ok=True)
            else:
                f.write_text(text, encoding="utf-8")
        raise SystemExit("✗ ظهر في المدوّنة خطأٌ بعد الكتابة فرُدّت الملفّات كما كانت:\n  " + "\n  ".join(errors[:8]))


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


# ══ الفئةُ الثانية (D-207): اختيارٌ في مسألةٍ لا قولَ فيها بحكمه ⇐ قولٌ جديدٌ للعالِم بموضعه ═════════════════════

NAME_OTHER = "ikhtiyarat_other"
OTHER_LINK = "no_qawl_with_hukm"
# القائلُ ثابتٌ لكلّ قولٍ يُكتب من هذا الكتاب — لا يُصاغ من الجملة؛ والكتابُ في القوس لأنه حكايةُ البعليّ عن الشيخ (INV-03)
HOLDER = "ابن تيمية (الاختيارات للبعلي)"
VERSION_OTHER = "ikhtiyarat.other.v1"
REJECTED_OTHER = "قولٌ لابن تيمية خارج الأقوال المُدخلة لم يوافق عليه الحكّام"
CONFLICT_OTHER = "اختياران لابن تيمية في مسألةٍ واحدة بحكمين لا يفصلهما قيد — للصياغة لا للكتابة"
SEED_OTHER = 2027
MIN_FORGED_OTHER = 12      # بعتبة 85٪ يُحتمل للحَكَم خطأٌ واحدٌ في 12 ولا يُحتمل اثنان
FORGED_SHARE = 0.2         # ونسبةُ المزوّرات من الورقة لا تقلّ عن الخُمس (D-141)
# مزوّرةُ «حكمٌ مقلوب»: ضدٌّ لا يصدق مع الأصل بحال. ⛔ لا «لا يجوز» لـ«حرام» ولا «جائز» لـ«مكروه»: كلاهما يصدق مع أصله
# فيقبله الحَكَمُ بحقّ ويُحسب عليه (درسُ ورقة b26: المزوّرةُ الصادقة تُسقط المسطرة لا الحَكَم).
FLIP = {"WAJIB": "MUNTAFI", "MANDUB": "MAKRUH", "MUBAH": "HARAM", "JAIZ": "LA_YAJUZ", "LA_YAJUZ": "JAIZ",
        "HARAM": "JAIZ", "MAKRUH": "MANDUB", "SAHIH": "BATIL", "BATIL": "SAHIH", "FASID": "SAHIH",
        "THABIT": "MUNTAFI", "MUNTAFI": "WAJIB"}
SKIP_AR = {
    "stale": "تغيّرت المسألة (غابت أو تقاعدت، أو صار فيها قولٌ حيٌّ لغيره بالحكم نفسه — يُعاد الحصادُ فيُربط به)",
    "done": "كُتب اختيارُه في هذا الموضع من قبل",
    "judged": "حكم فيه حكّامٌ من قبل (ردٌّ أو تعارض) — لا يُعاد عرضُه طلباً لحكمٍ آخر (D-048)",
    "valued": "جوابُ المسألة قيمةٌ لا رمزُ حكم (P-012) — لا يُكتب فيها قولٌ بلا قيمة",
    "wh": "سؤالُ المسألة يطلب وصفاً أو قيمةً («ما/كيف/كم/متى…») لا يجيبه رمزُ حكمٍ مطلق (D-134 §٣)",
    "class": "الحكمُ من غير صنف فعل سؤال المسألة — يردّه حارسُ البناء (D-137)",
}


def _is_other(r: dict, pack: str) -> bool:
    return r.get("link") == OTHER_LINK and bool(r.get("hukm")) \
        and (r.get("masala_id") or "").startswith(f"masala:{pack}.")


def _locus_of(r: dict) -> str:
    """معرّفُ موضع الجملة كما يكتبه `ikhtiyar_rows` و`extract.claim_rows` معاً (المصدرُ والصفحةُ والمقتطفُ المطبَّع)."""
    return "loc:" + _h(r["source_id"], r["page"], r["excerpt"])


def other_ident(r: dict) -> str:
    """بصمةُ البند الحقيقيّ في مفتاح ورقة الفئة الثانية: الجملةُ وموضعُها ومسألتُها والحكمُ المعروض."""
    return _sb.ident([r["source_id"], r["page"], r["excerpt"], r.get("masala_id"), r.get("hukm"), "other"])


class _Other:
    """ما يُحكم به على مرشّحي الفئة الثانية من المدوّنة والطابور، محسوباً مرّةً واحدة."""

    def __init__(self, c, root: Path, pack: str, alim: str = ALIM):
        from .claims import JAWAB
        self.c, self.pack, self.alim = c, pack, alim
        # أقوالُ كلّ مسألةٍ الحيّة (لها دعوى غيرُ متقاعدة) — والقولُ المتقاعدُ تاريخٌ لا يشهد بحكمٍ ولا بقيد
        self.live: dict[str, list[dict]] = {}
        for q in sorted(c.of("Qawl"), key=lambda q: q["id"]):
            if any((c.entities.get(k) or {}).get("status") != "retired" for k in q.get("claims", [])):
                self.live.setdefault(q["masala_id"], []).append(q)
        self.questions = {t["owner_ref"]: t["body"] for t in c.of("Text")
                          if t.get("kind") == "question" and t["lang"] == "ar"}
        self.jawab = {v["id"] for v in c.of("Variable") if v.get("role") == JAWAB}
        # اختياراتُ العالِم المكتوبة: مواضعُها في كلّ مسألة، وأحكامُه المسجَّلة فيها (أهدافُ اختياراته وأقوالُه هو)
        self.done: set[tuple[str, str]] = set()
        self.recorded: dict[str, set[str]] = {}
        for x in c.of("Ikhtiyar"):
            k = c.entities.get(x["claim_id"]) or {}
            if x["alim_id"] != alim or k.get("status") == "retired":
                continue
            self.done |= {(x["masala_id"], lid) for lid in k.get("locus_ids", [])}
            for qid in x["target_qawl_ids"]:
                if (h := ((c.entities.get(qid) or {}).get("ruling") or {}).get("hukm")):
                    self.recorded.setdefault(x["masala_id"], set()).add(h)
        for mid, qs in self.live.items():
            for q in qs:
                if q.get("alim_id") == alim:
                    self.recorded.setdefault(mid, set()).add(q["ruling"]["hukm"])
        # ما حكم فيه حكّامُ أيٍّ من الورقتين لهذه المسألة بهذه الجملة (D-048) — لا بالحكم وحده: الحكمُ مستنبَطٌ من الجملة نفسِها
        self.judged = judged_pairs(root)

    def status(self, r: dict) -> str | None:
        """None: يُعرض على الحكّام؛ وإلا رمزُ سبب إبعاده (`SKIP_AR`)."""
        from .lint_claims import allowed_hukms, question_class, question_kind
        c, mid, h = self.c, r.get("masala_id") or "", r.get("hukm")
        m = c.entities.get(mid) if c.types.get(mid) == "Masala" else None
        if not m or m.get("status") == "retired" or r.get("alim_id", ALIM) != self.alim or self.alim not in c.entities:
            return "stale"
        # قولٌ حيٌّ لغيره بحكم الاختيار نفسِه: الاختيارُ قولُه — مسارُه الفئةُ الأولى بعد إعادة الحصاد، لا قولٌ مكرَّرُ الحكم
        if any(q["ruling"]["hukm"] == h and q.get("alim_id") != self.alim for q in self.live.get(mid, [])):
            return "stale"
        if (mid, _locus_of(r)) in self.done:
            return "done"
        if (mid, r["excerpt"]) in self.judged:
            return "judged"
        if self.jawab & set(m.get("variables", [])) or any(
                isinstance((q.get("ruling") or {}).get("value"), dict) for q in self.live.get(mid, [])):
            return "valued"
        question = self.questions.get(mid, "")
        if question_kind(question) == "wh":
            return "wh"
        cls, verb = question_class(question)
        if cls and h not in allowed_hukms(cls, verb):
            return "class"
        return None

    def premise(self, mid: str) -> dict:
        """قيدُ القول الجديد: القيدُ الذي تشترك فيه أقوالُ المسألة الحيّة الموثوقة (≥R1) لغيره **كلُّها** — وهو فرضُ سؤالها
        («ما حكم صلاة الرجل في ثوب الحرير؟» وكلُّ أقوالها بقيد «لبسُ الحرير: نعم»)؛ وإلا «بلا قيد». ⛔ «بلا قيد» في مسألةٍ
        فرضُها قيدٌ يقول الحكمَ في غير حالها أيضاً (جدولُ القرار والتمرين)، وهي دعوى لم يقلها الكتاب."""
        conds = {json.dumps(q["ruling"]["conditions"], ensure_ascii=False, sort_keys=True)
                 for q in self.live.get(mid, []) if q.get("alim_id") != self.alim and q.get("trust", "R0") != "R0"}
        return json.loads(conds.pop()) if len(conds) == 1 else {"const": True}

    def own_qawl(self, mid: str, hukm: str) -> dict | None:
        """قولُ العالِم القائمُ في المسألة بهذا الحكم — يُربط به الاختيارُ ولا يُكتب ثانٍ."""
        return next((q for q in self.live.get(mid, []) if q.get("alim_id") == self.alim
                     and q["ruling"]["hukm"] == hukm), None)


def pending_other(pack: str, candidates: Path = CANDIDATES, root: Path = ROOT,
                  ctx: _Other | None = None) -> tuple[list[dict], dict[str, int]]:
    """مرشّحو الفئة الثانية الذين يُعرضون على الحكّام، وعددُ المُبعَدين بأسبابهم (`SKIP_AR`)."""
    ctx = ctx or _Other(load(root / "claims"), root, pack)
    real: list[dict] = []
    skipped: dict[str, int] = {}
    for r in _rows(candidates):
        if not _is_other(r, pack):
            continue
        why = ctx.status(r)
        if why:
            skipped[why] = skipped.get(why, 0) + 1
        else:
            real.append(r)
    return real, skipped


def _skipped_line(skipped: dict[str, int]) -> str:
    return "".join(f"\n  · {n} {SKIP_AR.get(k, k)}" for k, n in sorted(skipped.items()))


def _bases(ctx: _Other, *, borrow: bool = False) -> list[dict]:
    """أصولُ مزوّرة «الحكم المقلوب»: اختياراتٌ **أجمع عليها حكّامٌ من قبل** وحدها — حكمُها ثابتٌ فضدُّه باطلٌ يقيناً.
    ⛔ لا المرشّحُ نفسُه: حكمُه استنباطٌ آليّ قد يخطئ («ولم يستحبّ» يُقرأ استحباباً) فيصدق مقلوبُه فيُحسب على الحَكَم.
    و`borrow` (D-234): أصولُ **الحزم الأخرى** من كتاب الاختيارات نفسِه (`SOURCE`) وحده — لحزمةٍ لم يُكتب فيها اختيارٌ بعدُ
    (الزكاة) فلا مسطرةَ لها من نفسها؛ وكلُّ أصلٍ يحمل حزمتَه (`pack`) لتُبنى مزوّراتُه من مسائلها وصفحاتها هي."""
    c, out = ctx.c, []
    for x in sorted(c.of("Ikhtiyar"), key=lambda x: x["id"]):
        mine = x["masala_id"].startswith(f"masala:{ctx.pack}.")
        if x["alim_id"] != ctx.alim or mine == borrow:
            continue
        k = c.entities.get(x["claim_id"]) or {}
        if k.get("status") != "active" or (k.get("verifier") or {}).get("agree") is not True or not k.get("locus_ids"):
            continue
        loc = c.entities.get(k["locus_ids"][0]) or {}
        h = ((c.entities.get(x["target_qawl_ids"][0]) or {}).get("ruling") or {}).get("hukm")
        if loc.get("page") is None or h not in FLIP:
            continue
        if borrow and loc["source_id"] != SOURCE:
            continue
        out.append({"source_id": loc["source_id"], "page": loc["page"], "excerpt": normalize(loc["excerpt"]),
                    "shown": loc["excerpt"], "masala_id": x["masala_id"], "hukm": h,
                    "pack": x["masala_id"].split(":", 1)[1].split(".", 1)[0]})
    return out


OTHER_BRIEF = """# تعليمات الحَكَم الأعمى — ورقة «قولُ {alim} خارج الأقوال المُدخلة» ({date})
اقرأ `batch_01.json` وهذا الملفّ **وحدهما** — لا تقرأ أيَّ ملفٍّ آخر في المستودع، ولا ملفّاتِ أحكام غيرك (`judge_*.json`) إن وجدتها هنا.

**ما وراء الورقة:** «الاختيارات الفقهيّة» كتابٌ جمع فيه البعليُّ اختياراتِ {alim}. وكلُّ بندٍ هنا مسألةٌ تحكيها مدوّنتُنا بأقوالٍ أخرى
ولا قولَ فيها بالحكم المعروض؛ فإن قُبل البندُ كُتب في المسألة **قولٌ جديد** قائلُه «{holder}» بالحكم والقيد المعروضين، وموضعُه هذه الجملة.
حقولُ البند: `question` سؤالُ المسألة · `hukm` الحكمُ المنسوب إليه («منتفٍ» نفيُ ما يسأل عنه السؤال، و«ثابت» إثباتُه) ·
`qualifier` قيدُه («بلا قيد» = في المسألة كلّها) · `excerpt` جملةٌ من الكتاب · `context` نصُّ الصفحة `page` كاملاً (مقروءٌ آلياً من
الطبعة، فيه أخطاءُ قراءة) · `claim` الدعوى بلفظها.

**السؤالُ الواحد:** هل ينسب نصُّ «الاختيارات» في هذا الموضع إلى {alim} هذا الحكمَ في هذه المسألة بقيدها؟ **أركانُ القبول أربعة، وكلُّها شرط:**
1. **الجملة في هذه الصفحة:** `excerpt` موجودٌ حرفياً في `context` (مع تسامحٍ في أخطاء القراءة والهمزات والتشكيل). جملةٌ ليست في الصفحة ⇒ ردّ،
   **ولو صدقت الدعوى في صفحةٍ أخرى**.
2. **في هذه المسألة بعينها:** موضوعُ الجملة هو موضوعُ `question` نفسُه، لا مسألةٌ أخرى تشاركها لفظاً («الصلاة»، «الجمع»، «التشهّد»…).
   وحكمٌ في الجملة على فعلٍ غير المسؤول عنه («يُستحبّ رفعُ اليدين» عن سؤال «هل التشهّد واجب؟») ⇒ ردّ.
3. **الحكمُ حكمُه هو:** الجملةُ تقرّر `hukm` اختياراً له — «واختار الشيخ…»، «والصحيح/والأظهر…»، أو تقريرُ الكتاب الحكمَ بلا نسبةٍ إلى غيره
   (فالكتابُ كلُّه اختياراتُه). فإن حكت الجملةُ قولَ غيره ولم يتبنّه («قال بعضُ أصحابنا…» ثم ردّه، «وهو قولُ فلان» حكايةً)، أو كان حكمُها
   غيرَ `hukm` (وجوبٌ لا استحباب، تحريمٌ لا كراهة، نفيٌ لا إثبات)، أو لم يكن `hukm` جواباً عن `question` كما صيغ ⇒ ردّ.
4. **القيد:** إن قيّد الكتابُ الاختيارَ بقيدٍ لا يحمله `qualifier` («إلا إذا…»، «لمن…»، «في النافلة دون الفريضة») ⇒ ردّ؛ وكذا قيدٌ في
   `qualifier` لا تحمله الجملةُ ولا يقتضيه سؤالُ المسألة نفسُه.
- ⛔ لا تحكم على صواب الاختيار ولا على نسبته إلى الشيخ من خارج الكتاب: السؤالُ **هل يحكيه هذا الكتابُ في هذا الموضع** فحسب.
- `accept` إن ثبتت الأربعة؛ `reject` إن سقط واحدٌ منها؛ `abstain` فقط إن تعذّر الجزمُ حقاً بعد التحقّق (والتوقّفُ لا يُقبل به بند).
- في الورقة بنودٌ **مزوّرةٌ عمداً** (حكمٌ مقلوبٌ إلى ضدّه · جملةٌ نُسبت إلى مسألةٍ أخرى · جملةٌ من صفحةٍ أخرى)، ولا يُطبَّق شيءٌ إن مرّ منها
  ما يزيد على 15٪ عند أيّ حَكَم.
- اكتب حكمك في هذا المجلّد باسم `judge_<حرفك>.json` (مثلاً `judge_A.json`): قائمة JSON بعدد البنود، كلُّ عنصرٍ
  `{{"id": "s001", "verdict": "accept|reject|abstain", "why": "سببٌ قصيرٌ بالعربية يسمّي ما في الصفحة"}}`.
  احكم في **كلّ** البنود؛ بندٌ بلا حكمٍ يُسقط ورقتك كلَّها.
"""


def export_other_sheet(pack: str, out: Path, key_path: Path, *, root: Path = ROOT, candidates: Path = CANDIDATES,
                       store: Path | None = None, seed: int = SEED_OTHER, forged: int = MIN_FORGED_OTHER,
                       limit: int = 0) -> dict:
    """ورقةُ الفئة الثانية العمياء (D-207): المرشّحون المنتظرون بالحكم والقيد اللذين سيُكتبان، ومزوّراتٌ لا تقلّ عن الخُمس
    من ثلاثة أنواع بالتناوب (حكمٌ مقلوبٌ على اختيارٍ مُجمَعٍ عليه · مسألةٌ أخرى · صفحةٌ أخرى)، والمفتاحُ خارج المجلّد."""
    import math
    import random
    from .audit_visual import _arabic, say_expr
    # ⛔ لا تُكتب ورقةٌ فوق أحكامٍ صدرت: معرّفاتُ البنود (s001…) تُعاد من الصفر، فيقع حكمُ بندٍ على غيره صامتاً
    if out.is_dir() and any(out.glob("judge_*.json")):
        raise SystemExit(f"✗ في {out} أحكامُ حكّام — صدّر الورقةَ الجديدة في مجلّدٍ آخر")
    c = load(root / "claims")
    ctx = _Other(c, root, pack)
    real, skipped = pending_other(pack, candidates, root, ctx)
    if limit:
        real = real[:limit]
    if not real:
        raise SystemExit("✗ لا مرشّحَ لقولٍ جديدٍ ينتظر الحكم — لا ورقة" + _skipped_line(skipped))
    titles = {s["id"]: s["title"] for s in c.of("Source")}
    alim = _alim_name(c, ALIM)
    ar = _arabic(c)
    index = masala_terms(c, pack)
    rnd = random.Random(seed)
    texts: dict = {}

    def page_text(sid, page):
        if (sid, page) not in texts:
            texts[(sid, page)] = _sb.page_context(sid, page, store)
        return texts[(sid, page)]

    def shown(x: dict) -> dict:
        qual = say_expr(ctx.premise(x["masala_id"]), ar)
        hukm = _hukm_ar(c, x["hukm"])
        return {"title": titles.get(x["source_id"], x["source_id"]), "page": x["page"], "alim": alim,
                "question": ctx.questions.get(x["masala_id"], x["masala_id"]), "hukm": hukm,
                "qualifier": qual or "بلا قيد", "excerpt": x.get("shown") or x["excerpt"],
                "claim": f"تنسب هذه الجملةُ في هذه الصفحة إلى {alim} اختياراً له في هذه المسألة بعينها الحكمَ «{hukm}» "
                         + (f"بقيد: {qual}" if qual else "بلا قيد"),
                "context": page_text(x["source_id"], x["page"])}

    items = [("real", other_ident(r), shown(r)) for r in real]
    need = max(forged, math.ceil(FORGED_SHARE / (1 - FORGED_SHARE) * len(real)))
    bases = _bases(ctx)
    # D-234: حزمةٌ أصولُها دون المطلوب (لا اختيارَ مُجمَعاً عليه فيها بعدُ) تستعير أصولَ الحزم الأخرى من الكتاب نفسِه،
    # ومزوّراتُ كلِّ أصلٍ من مسائل حزمته وصفحاتِ كتابها — فلا تُنسب جملةُ صلاةٍ إلى مسألة زكاة (مزوّرةٌ تُعرف بلا قراءة)
    borrowed = _bases(ctx, borrow=True) if len(bases) < need else []
    # ١) حكمٌ مقلوب: جملةُ اختيارٍ أُجمع عليه في مسألته، بضدّ حكمه
    flips = [shown(dict(b, hukm=FLIP[b["hukm"]])) for b in bases + borrowed]
    rnd.shuffle(flips)
    # ٢) مسألةٌ أخرى: الجملةُ في صفحتها تُنسب إلى أبعد مسألةٍ في حزمتها عنها لفظاً (ولها سؤالٌ وأقوالٌ حيّة)
    pool = real + bases + borrowed
    indexes = {pack: index}
    strays = []
    for x in pool:
        xp = x.get("pack") or pack
        if xp not in indexes:
            indexes[xp] = masala_terms(c, xp)
        mine = terms(x["excerpt"])
        far = sorted((len([t for t in w if t in mine]), mid) for mid, w in indexes[xp].items()
                     if mid != x["masala_id"] and mid in ctx.questions and ctx.live.get(mid))
        if far:
            strays.append(shown(dict(x, masala_id=far[0][1])))
    rnd.shuffle(strays)
    # ٣) صفحةٌ أخرى: الجملةُ تُعرض مع صفحةٍ من كتاب حزمتها ليست فيها
    segs = load_store(SOURCE, store) if store else load_store(SOURCE)
    pages_of: dict[str, list] = {}
    moved, turn = [], 0
    for x in pool:
        xp = x.get("pack") or pack
        if xp not in pages_of:
            kitab = pack_kitabs(c, xp)
            pages_of[xp] = sorted({s.get("page") for s in segs if s.get("page") is not None and in_kitab(s, kitab)
                                   and s.get("origin", "author") == "author"})
        avail = [p for p in pages_of[xp] if p != x["page"] and page_text(x["source_id"], p)
                 and normalize(x["excerpt"]) not in normalize(page_text(x["source_id"], p))]
        if avail:
            moved.append(shown(dict(x, page=avail[turn % len(avail)])))
            turn += 1
    rnd.shuffle(moved)
    fields = ("excerpt", "question", "hukm", "qualifier", "page")
    real_sigs = {json.dumps([s.get(f) for f in fields], ensure_ascii=False) for _, _, s in items}
    made = _round_robin({"flip": flips, "other_masala": strays, "other_page": moved}, need, fields, real_sigs)
    if len(made) < need:
        raise SystemExit(f"✗ تعذّر بناءُ {need} مزوّرة (بُني {len(made)}؛ أصولُ القلب المُجمَعُ عليها {len(bases)}"
                         f" والمستعارةُ {len(borrowed)}) — "
                         "لا ورقةَ بلا مسطرة")
    brief = OTHER_BRIEF.format(date=time.strftime("%Y-%m-%d"), alim=alim, holder=HOLDER)
    res = _sb.write_sheet(out, key_path, items + made, what=NAME_OTHER, pack=pack, seed=seed, brief=brief)
    res["skipped"] = skipped
    res["borrowed"] = len(borrowed)
    print(f"✓ ورقةُ الفئة الثانية العمياء: {res['real']} حقيقيّ + {res['forged']} مزوّرة ⇐ {out}"
          + (f" (أصولُ مزوّراتٍ مستعارةٌ من حزمٍ أخرى: {len(borrowed)})" if borrowed else "") + _skipped_line(skipped))
    return res


def _queue_item(why: str, r: dict, v: dict, vmodel: str, **extra) -> dict:
    return {"why": why, "masala": r["masala_id"], "hukm": r["hukm"], "page": r["page"], "excerpt": r["excerpt"],
            "verifier": v, "model": vmodel, **extra}


def _rank(cx, q: dict, segs_of: dict, store: Path | None) -> str:
    """رتبةُ القول من `trust.compute_rank` وحده (لا تُكتب باليد)، ومواضعُ دعاواه متحقَّقةٌ من المخزن (INV-01)."""
    from .trust import compute_rank, verify_locus
    ok = {}
    for k in q.get("claims", []):
        for lid in (cx.entities.get(k) or {}).get("locus_ids", []):
            if (loc := cx.entities.get(lid)) is not None:
                sid = loc["source_id"]
                segs = segs_of.setdefault(sid, load_store(sid, store) if store else load_store(sid))
                ok[lid] = verify_locus(loc, segs)
    return compute_rank(cx, q, ok)


def apply_other_decisions(pack: str, decide, *, candidates: Path = CANDIDATES, root: Path = ROOT,
                          store: Path | None = None, sheet: str = "", stamp: str | None = None) -> dict:
    """للمُجمَع عليه: قولٌ جديدٌ للعالِم (أو قولُه القائمُ بالحكم نفسه) وكيانُ `Ikhtiyar` مربوطٌ به؛ والمردودُ والمتعارضُ
    إلى الطابور. الكلُّ أو لا شيء: موضعٌ لا يُتحقَّق أو معرّفٌ مستعملٌ يوقف الشوط قبل أيّ كتابة، والمدوّنةُ تُفحص بعدها."""
    from .claims import Corpus, key_of, purged_ids
    from .extract import append, claim_rows
    from .recast import fresh_id
    from .trust import consistency, verify_locus
    from .ulama import guard as ulama_guard
    stamp = stamp or time.strftime("%Y-%m-%d")
    c = load(root / "claims")
    ctx = _Other(c, root, pack)
    lock = root / "claims" / "ids.lock"
    # ⛔ INV-08: المعرّفُ الجديدُ بعد أعلى لاحقةٍ في المدوّنة **والقفل** معاً — لا يُعاد معرّفٌ نُقّي أو تقاعد
    #    (ولا ما نُقّي منه بحادثةٍ موثّقة: `claims --lock` يُسقطه من القفل ويبقى في `ids.purged` شاهداً — D-179)
    taken = (set(lock.read_text(encoding="utf-8").split()) if lock.exists() else set()) | set(c.entities) | purged_ids(lock)
    stats = {"asked": 0, "accepted": 0, "rejected": 0, "conflict": 0, "new_qawls": 0, "linked": 0, "skipped": 0}
    queued: list[dict] = []
    accepted: dict[str, list[tuple[dict, dict, str]]] = {}
    for r in _rows(candidates):
        if not _is_other(r, pack):
            continue
        got = None if ctx.status(r) else decide(r)
        if got is None:
            stats["skipped"] += 1
            continue
        stats["asked"] += 1
        ok, v, vmodel = got
        if not ok:
            stats["rejected"] += 1
            queued.append(_queue_item(REJECTED_OTHER, r, v, vmodel))
            continue
        accepted.setdefault(r["masala_id"], []).append((r, v, vmodel))

    alim = _alim_name(c, ctx.alim)
    segs_of: dict[str, list[dict]] = {}
    rows_of: dict[str, list[dict]] = {}
    born: list[dict] = []
    errors: list[str] = []
    for mid, items in sorted(accepted.items()):
        # ⛔ حكمان للعالِم في مسألةٍ واحدة بلا قيدٍ يفصلهما (من الورقة أو مع ما سُجّل له فيها من قبل) لا يُكتبان: يتناقضان
        #    في جدول القرار وفي حارس الاتّساق، والفصلُ بينهما صياغةٌ لا حكمٌ أعمى
        hukms = {r["hukm"] for r, _, _ in items} | ctx.recorded.get(mid, set())
        if len(hukms) > 1:
            stats["conflict"] += len(items)
            queued += [_queue_item(CONFLICT_OTHER, r, v, vmodel, hukms=sorted(hukms)) for r, v, vmodel in items]
            continue
        target = ctx.own_qawl(mid, items[0][0]["hukm"])
        for r, v, vmodel in sorted(items, key=lambda x: (x[0]["page"] or 0, x[0]["excerpt"])):
            slug = _slug(r["source_id"])
            rows = rows_of.setdefault(slug, [])
            if target is None:
                sid = r["source_id"]
                segs = segs_of.setdefault(sid, load_store(sid, store) if store else load_store(sid))
                seg = next((s for s in segs if s.get("page") == r["page"] and s.get("path") == r["path"]
                            and s.get("origin", "author") == "author" and r["excerpt"] in normalize(s["text"])), None)
                if seg is None:
                    errors.append(f"{mid} ص{r['page']}: الجملةُ ليست في مقطعٍ من متن المؤلف في المخزن (INV-01)")
                    continue
                nq = fresh_id(f"qawl:{mid[len('masala:'):]}.other", taken)
                loc, claim, qawl, table = claim_rows(
                    qid=nq, mid=mid, madhhab="other", holder=HOLDER, hukm=r["hukm"], cond=ctx.premise(mid),
                    excerpt=r["excerpt"], page=r["page"], seg=seg, source_id=sid, model="harvest",
                    run=f"{NAME}.{slug}", vmodel=vmodel, verdict={"agree": True, "condition_supported": True},
                    version=VERSION_OTHER)
                if (why := verify_locus(loc, segs)):
                    errors.append(f"{nq}: {why} (INV-01)")
                    continue
                if claim["id"] in taken:
                    errors.append(f"{nq}: معرّفُ الدعوى {claim['id']} مستعملٌ من قبل (INV-08)")
                    continue
                taken.add(claim["id"])
                qawl["alim_id"] = ctx.alim
                claim["history"] = [f"{stamp} قولُ {alim} خارج الأقوال المُدخلة: أجمع عليه الحكّامُ العُمي "
                                    f"(الورقة {sheet or '—'}، {VERSION_OTHER}) — D-207"]
                rows += [loc, claim, qawl, table]
                born.append(qawl)
                target = qawl
                stats["new_qawls"] += 1
            else:
                stats["linked"] += 1
            stats["accepted"] += 1
            rows += ikhtiyar_rows(dict(r, qawl_id=target["id"]), c, pack=pack, vmodel=vmodel, run=f"{NAME}.{slug}",
                                  qawl=target)
    if errors:
        raise SystemExit("✗ لم يُكتب شيء:\n  " + "\n  ".join(errors[:8]))

    # الرتبةُ من `compute_rank` على المدوّنة كما ستُكتب — وR0 (موضعٌ لم يُتحقَّق) لا يُكتب قولاً مقبولاً
    if born:
        probe = Corpus(entities=dict(c.entities), types=dict(c.types))
        for rows in rows_of.values():
            for x in rows:
                y = {k: val for k, val in x.items() if k != "entity"}
                probe.entities.setdefault(key_of(x["entity"], y), y)
                probe.types.setdefault(key_of(x["entity"], y), x["entity"])
        for q in born:
            q["trust"] = _rank(probe, probe.entities[q["id"]], segs_of, store)
            if q["trust"] == "R0":
                errors.append(f"{q['id']}: رتبتُه المستحقّة R0 — دعواه لم تتحقّق")
        if errors:
            raise SystemExit("✗ لم يُكتب شيء:\n  " + "\n  ".join(errors[:8]))

    before = set(consistency(c))

    def check(c2) -> list[str]:
        if c2.errors:
            return c2.errors
        errs = ulama_guard(c2) + [e for e in consistency(c2) if e not in before]
        for q in born:   # ⛔ ولا تُرفع رتبةٌ باليد: المكتوبةُ هي ما يحسبه `compute_rank` على المدوّنة المكتوبة
            if (got := _rank(c2, c2.entities[q["id"]], segs_of, store)) != q["trust"]:
                errs.append(f"{q['id']}: الرتبةُ المكتوبة {q['trust']} والمستحقّة {got}")
        return errs

    _write_checked(root, pack, rows_of, check)
    queue = root / "qa" / "review_queue.jsonl"
    have = {(q.get("why"), q.get("masala"), q.get("hukm"), q.get("excerpt")) for q in _sb._queued(queue)}
    for item in queued:
        if (item["why"], item["masala"], item["hukm"], item["excerpt"]) not in have:
            append(queue, item)
    return stats


def apply_other_sheet(pack: str, sheet_dir: Path, key_path: Path, *, root: Path = ROOT, candidates: Path = CANDIDATES,
                      store: Path | None = None, threshold: float = _sb.PANEL_THRESHOLD, min_judges: int = _sb.PANEL_MIN,
                      dry_run: bool = False) -> dict:
    """يعاير كلَّ حَكَمٍ وحده بالمزوّرات (⛔ دون 85٪ عند أيٍّ منهم، أو دون ثلاثة حكّام، لا يُكتب حرف)، ثمّ يكتب
    ما أجمعوا على قبوله وحده (D-207)."""
    rep, report_path = _sb.run_panel(sheet_dir, key_path, NAME_OTHER, threshold, min_judges)
    if not rep["pass"] or dry_run:
        if rep["pass"]:
            print("✓ (تجربة) " + ", ".join(f"{d['id']}: {'قبول' if d['ok'] else 'طابور'}" for d in rep["decisions"].values()))
        return _sb.finish_panel(rep, report_path, None, dry_run)
    stats = apply_other_decisions(pack, _sb.panel_decide(rep, other_ident), candidates=candidates, root=root,
                                  store=store, sheet=rep["key_sha"])
    print(f"✓ طُبّقت ورقةُ الفئة الثانية: {stats} — التالي: python -m fiqhlab_factory.claims --lock")
    return _sb.finish_panel(rep, report_path, stats, False)


# ══ اختياراتُ كتب الاختيار من أقوالها المستخرَجة (D-229) ══════════════════════════════════════════════════════════
# «زاد المعاد» يُستخرج بنطاق `ikhtiyar` (D-215): جزمُ ابن القيّم قولٌ له، ونقلُه عن شيخه قولٌ لابن تيمية، كلاهما بـ`alim_id`
# وموضعٍ حرفيٍّ ودعوى نسبةٍ تحقّق منها مدقّق. فكيانُ `Ikhtiyar` لكلٍّ منهما **مشتقٌّ حتميّاً** من القول نفسِه: موضعُه موضعُ
# دعوى القول، وتحقّقُه تحقّقُها، بلا نمطٍ ولا نسبةٍ جديدة ولا معرفةٍ من خارج النصّ. ⛔ ولا يتكرّر: اختيارٌ حيٌّ للعالِم في
# المسألة نفسِها يستهدف القولَ نفسَه أو يقوم على الموضع نفسِه يكفي.
VERSION_DERIVED = "ikhtiyarat.derived.v1"
SKIP_DERIVED_AR = {
    "done": "للعالِم اختيارٌ حيٌّ في المسألة يستهدف القولَ نفسَه أو يقوم على موضعه",
    "no_claim": "لا دعوى نسبةٍ حيّةٍ موثوقةٍ (≥R1) للقول من كتاب اختيار",
    "retired": "القولُ أو مسألتُه متقاعدٌ أو R0",
}


def _ikhtiyar_books() -> dict:
    from .extract import IKHTIYAR_BOOKS
    return IKHTIYAR_BOOKS


def derived_rows(c, pack: str) -> tuple[dict[str, list[dict]], dict[str, int]]:
    """صفوفُ `Claim{ikhtiyar}` + `Ikhtiyar` لكلّ قولٍ حيٍّ بـ`alim_id` من كتاب اختيار (`IKHTIYAR_BOOKS`)، ومُبعَدوه بأسبابهم."""
    books = _ikhtiyar_books()
    live_x: dict[tuple[str, str], tuple[set[str], set[str]]] = {}   # (العالِم، المسألة) ⇐ (الأقوالُ المستهدَفة، المواضع)
    for x in c.of("Ikhtiyar"):
        k = c.entities.get(x["claim_id"]) or {}
        if k.get("status") == "retired":
            continue
        qs, ls = live_x.setdefault((x["alim_id"], x["masala_id"]), (set(), set()))
        qs.update(x["target_qawl_ids"])
        ls.update(k.get("locus_ids", []))
    rows_of: dict[str, list[dict]] = {}
    skipped: dict[str, int] = {}
    for q in sorted(c.of("Qawl"), key=lambda q: q["id"]):
        alim, mid = q.get("alim_id"), q.get("masala_id", "")
        if not alim or not mid.startswith(f"masala:{pack}.") or c.types.get(alim) != "Alim":
            continue
        claims = [k for cid in q.get("claims", []) if (k := c.entities.get(cid)) and c.types.get(cid) == "Claim"
                  and k.get("status", "active") != "retired" and k.get("trust", "R0") != "R0"]
        claims = [k for k in claims if any((c.entities.get(lid) or {}).get("source_id") in books for lid in k.get("locus_ids", []))]
        if not claims and not any(any((c.entities.get(lid) or {}).get("source_id") in books
                                      for lid in (c.entities.get(cid) or {}).get("locus_ids", [])) for cid in q.get("claims", [])):
            continue   # قولٌ بـ`alim_id` من غير كتب الاختيار (D-207 مثلاً) — طريقُه ورقتُه
        if q.get("status", "active") == "retired" or q.get("trust", "R0") == "R0" \
                or (c.entities.get(mid) or {}).get("status") == "retired":
            skipped["retired"] = skipped.get("retired", 0) + 1
            continue
        if not claims:
            skipped["no_claim"] = skipped.get("no_claim", 0) + 1
            continue
        loci = sorted({lid for k in claims for lid in k["locus_ids"]
                       if (c.entities.get(lid) or {}).get("source_id") in books})
        qs, ls = live_x.get((alim, mid), (set(), set()))
        if q["id"] in qs or set(loci) & ls:
            skipped["done"] = skipped.get("done", 0) + 1
            continue
        source_id = c.entities[loci[0]]["source_id"]
        base = sorted(claims, key=lambda k: k["id"])[0]
        xid = f"ikhtiyar:{pack}.{alim.split(':', 1)[1]}.{_h(source_id, q['id'], 'derived', n=12)}"
        cid = "claim:" + _h(xid, "ikhtiyar", q["id"])
        rows_of.setdefault(_slug(source_id), []).extend([
            {"entity": "Claim", "id": cid, "kind": "ikhtiyar", "subject_ref": xid,
             "statement": f"اختار {_alim_name(c, alim)} في هذه المسألة قولَ «{_qawl_label(c, q['id'])}» — مشتقٌّ من قوله "
                          f"المستخرَج من «{books[source_id]['book']}» بموضعه (D-229)",
             "locus_ids": loci, "extractor": {"model": "derive", "version": VERSION_DERIVED, "run": base["id"]},
             "verifier": base.get("verifier") or {}, "trust": base["trust"], "status": "active"},
            {"entity": "Ikhtiyar", "id": xid, "alim_id": alim, "masala_id": mid, "target_qawl_ids": [q["id"]], "claim_id": cid},
        ])
        live_x.setdefault((alim, mid), (set(), set()))[0].add(q["id"])
        live_x[(alim, mid)][1].update(loci)
    return rows_of, skipped


def derive_from_qawls(pack: str, root: Path = ROOT, dry_run: bool = False) -> dict:
    """يكتب ما يشتقّه `derived_rows` في `claims/<pack>/ikhtiyarat.<slug>.jsonl` تحت حرّاس المدوّنة (يُردّ كلُّه عند خطأ)."""
    from .ulama import guard as ulama_guard
    rows_of, skipped = derived_rows(load(root / "claims"), pack)
    made = {slug: sum(r["entity"] == "Ikhtiyar" for r in rows) for slug, rows in rows_of.items()}
    if not dry_run:
        _write_checked(root, pack, rows_of, lambda c2: c2.errors or ulama_guard(c2))
    print(f"{'(تجربة) ' if dry_run else '✓ '}اختياراتٌ مشتقّة من أقوال كتب الاختيار: {made or 0}"
          + "".join(f"\n  · {n} {SKIP_DERIVED_AR.get(k, k)}" for k, n in sorted(skipped.items()))
          + ("" if dry_run or not made else "\n  التالي: python -m fiqhlab_factory.claims --lock"))
    return {"made": made, "skipped": skipped}


# ══ ورقةُ الربط (D-228): جملةٌ لم يربطها المعجمُ بمسألة ⇐ يختار ثلاثةُ حكّامٍ عُمي مسألتَها من مرشّحين أو «لا شيء» ═════════
# بعد D-211 بقيت جملُ «الاختيارات» التي لا تجتاز قواعدَ الربط المعجميّ (`unlinked`/`unclear`) بلا مسألة، وتوسيعُ المعجم
# يعيد الروابطَ الكاذبة التي ردّها الحكّام (61/64). فالحكمُ على موضوع الجملة حكمٌ على نصّ، لا قاعدة: تُعرض كلُّ جملةٍ بصفحتها
# ومعها حتى `LINK_CHOICES` مسائلَ أقربُها لفظاً (بلا عتبات D-211)، ويُسأل الحَكَم: أيُّها مسألةُ حكمها بعينها، أم لا شيء منها؟
# ⛔ الورقةُ لا تكتب في `claims/` حرفاً: إجماعُ الحكّام يُحفظ في `qa/ikhtiyarat_links.jsonl` فيقرؤه `harvest` ربطاً للجملة
# بمسألتها، ثمّ يمضي المرشّحُ في المسار القائم (الورقةُ الأولى لقولٍ بحكمه، أو الثانية D-207 لقولٍ جديد) — حكمان مستقلّان.
NAME_LINK = "ikhtiyarat_link"
LINKS = ROOT / "qa" / "ikhtiyarat_links.jsonl"
SEED_LINK = 2028
LINK_CHOICES = 5           # أقصى المسائل المعروضة للجملة الواحدة
LINK_BATCH = 25            # بنودُ الدفعة الواحدة (حَكَمٌ لكلّ دفعةٍ في مجلّد عملٍ خاصّ، D-198)
MIN_FORGED_LINK = 12
MIN_KNOWN_LINK = 3         # بنودٌ معلومةُ المسألة (اختياراتٌ مكتوبةٌ بإجماعٍ سابق) — ⛔ حَكَمٌ يخطئ واحداً منها لا يُعتدّ به
NONE, ABSTAIN = "none", "abstain"
SKIP_LINK_AR = {
    "no_hukm": "لا لفظَ حكمٍ في الجملة — ربطُها بمسألةٍ لا يلد قولاً ولا اختياراً (يبقى `no_hukm`)",
    "no_choice": "لا مسألةَ في الحزمة تشاركها مصطلحاً مميِّزاً — موضوعُها خارج مسائل الحزمة (مسألةٌ جديدة لا ربط)",
    "judged": "حكم فيها حكّامُ ورقة ربطٍ بالمرشّحين أنفسهم — لا تُعاد طلباً لحكمٍ آخر (D-048)",
}
LINK_BRIEF = """# تعليمات الحَكَم الأعمى — ورقة «ربط اختيارات ابن تيمية بمسائلها» ({date})
في هذا المجلّد {n} دفعات `batch_01.json` … `batch_{last:02d}.json`؛ ويُسمّى لك في تكليفك أيُّها عليك. اقرأ دفعتك وهذا الملفّ
**وحدهما** — لا تقرأ أيَّ ملفٍّ آخر في المستودع.

لكلّ بندٍ جملةٌ (`excerpt`) من كتاب «الاختيارات الفقهيّة» للبعليّ في صفحةٍ (`context`، نصٌّ مقروءٌ آلياً من الطبعة فيه أخطاءُ قراءة)،
ومعها قائمةُ مسائل (`choices`، لكلٍّ رمزٌ `m1`…). **السؤالُ الواحد:** أيُّ هذه المسائل هي المسألةُ التي تحكم فيها هذه الجملةُ بعينها؟
- **الجملةُ في هذه الصفحة:** `excerpt` موجودٌ في `context` (مع تسامحٍ في أخطاء القراءة والهمزات). جملةٌ ليست في الصفحة ⇒ `none`.
- **المسألةُ نفسُها لا جارتُها:** حكمُ الجملة (وجوب/جواز/استحباب/كراهة/تحريم/صحّة/بطلان…) يجيب **سؤالَ المسألة نفسَه** (`question`)
  — لا مسألةً تشاركها لفظاً («الجمعة» في «يوم الجمعة»، «التشهد» في «القيام من التشهد»، «السلام» في «سلامة العاقبة»)، ولا مسألةً
  أخرى في الباب نفسه (وقتُ القضاء غيرُ وجوبه، والأذانُ قبل الوقت غيرُ حكم الأذان). وجوابُ الجملة قد يخالف أقوالَ المسألة كلَّها — لا يضرّ.
- إن لم تكن واحدةٌ منها مسألتَها بعينها ⇒ `none` (وهو الجوابُ الصحيحُ لكثيرٍ من البنود: الكتابُ يتكلّم في مسائلَ لا تحويها القائمة).
- إن صلحت مسألتان صلاحاً واحداً (مكرّرتان بلفظين) فاختر أيّهما، واذكر الأخرى في `why`.
- ⛔ لا تحكم على صواب الاختيار ولا على نسبته إلى الشيخ من خارج الكتاب: موضوعُ الجملة فحسب. `abstain` فقط إن تعذّر الجزمُ حقاً.
- في الورقة بنودٌ **مزوّرةٌ أو معلومةُ الجواب عمداً** (جملةٌ مع صفحةٍ ليست فيها · قائمةٌ ليس فيها مسألتُها · جملةٌ مسألتُها في القائمة)،
  ولا يُطبَّق شيءٌ إن أخطأ حَكَمٌ أكثرَ من 15٪ منها، أو أخطأ واحداً من معلومة المسألة.
- اكتب حكمك في هذا المجلّد باسم `judge_<حرفك>_<رقم الدفعة>.json` (مثلاً `judge_A_01.json`): قائمة JSON بعدد بنود دفعتك، كلُّ عنصرٍ
  `{{"id": "k001", "verdict": "m1|m2|…|none|abstain", "why": "سببٌ قصيرٌ بالعربية يسمّي ما في الجملة"}}`. احكم في **كلّ** البنود.
"""


def link_ident(r: dict) -> str:
    """بصمةُ الجملة في مفتاح ورقة الربط ودفترها: المصدرُ والصفحةُ والمقتطفُ المطبَّع."""
    return _sb.ident([r["source_id"], r["page"], r["excerpt"], "link"])


def judged_links(path: Path = LINKS) -> dict[str, dict]:
    """دفترُ ورقة الربط: بصمةُ الجملة ⇐ آخرُ حكمٍ فيها (`masala_id` أو None لـ«لا شيء»/الخلاف، و`offered` المعروضُ عليهم)."""
    return {row["ident"]: row for row in _rows(path)}


def _links_path(claims_dir: Path | None) -> Path:
    return (claims_dir.parent / "qa" / LINKS.name) if claims_dir else LINKS


class _LinkCtx:
    """ما تحتاجه ورقةُ الربط من المدوّنة: فهرسُ المسائل (بلا عتبات D-211) وأسئلتُها وعناوينُها وما ردّه الحكّامُ من قبل."""

    def __init__(self, c, root: Path, pack: str):
        self.index, _, _ = _index(c, pack)
        ar = {(t["owner_ref"], t.get("kind")): t["body"] for t in c.of("Text") if t["lang"] == "ar"}
        self.question = {m: ar.get((m, "question"), "") for m in self.index}
        self.title = {m: ar.get((m, "title"), "") for m in self.index}
        self.index = {m: w for m, w in self.index.items() if self.question[m]}
        self.rejected = judged_pairs(root)
        self.book = judged_links(root / "qa" / LINKS.name)

    def choices(self, r: dict, k: int = LINK_CHOICES, drop: set[str] = frozenset()) -> list[str]:
        """أقربُ المسائل إلى الجملة كلِّها لفظاً (نسبةُ الوزن المطابَق، مصطلحٌ مميِّزٌ واحدٌ على الأقلّ) — مرتّبةٌ حتميّاً، بلا ما ردّه
        حكّامٌ لهذه الجملة من قبل (D-048) ولا ما في `drop`."""
        have = set(_positions(_tnorm(r.get("shown") or r["excerpt"]).split()))
        ranked = []
        for mid, w in self.index.items():
            hit = [t for t in w if t in have]
            if hit and mid not in drop and (mid, r["excerpt"]) not in self.rejected:
                ranked.append((-sum(w[t] for t in hit) / sum(w.values()), mid))
        return [m for _, m in sorted(ranked)[:k]]

    def far(self, r: dict, k: int, rnd) -> list[str]:
        """مسائلُ لا تشارك الجملةَ مصطلحاً واحداً — مزوّرة «قائمةٌ ليس فيها مسألتُها» جوابُها `none` يقيناً."""
        have = set(_positions(_tnorm(r.get("shown") or r["excerpt"]).split()))
        pool = sorted(m for m, w in self.index.items() if not have & set(w))
        return rnd.sample(pool, min(k, len(pool)))

    def status(self, r: dict) -> str | None:
        if not r.get("hukm"):
            return "no_hukm"
        offer = self.choices(r)
        if not offer:
            return "no_choice"
        seen = self.book.get(link_ident(r))
        if seen and set(offer) <= set(seen.get("offered", [])):
            return "judged"
        return None


def pending_link(pack: str, candidates: Path = CANDIDATES, root: Path = ROOT,
                 ctx: _LinkCtx | None = None) -> tuple[list[dict], dict[str, int]]:
    """جملُ الحزمة بلا مسألة (`unlinked`/`unclear` — لا الحكايةُ ولا التشبيه، فليستا اختيارَه) التي تُعرض على ورقة الربط،
    وعددُ المُبعَدين بأسبابهم (`SKIP_LINK_AR`)."""
    ctx = ctx or _LinkCtx(load(root / "claims"), root, pack)
    real, skipped, seen = [], {}, set()
    for r in _rows(candidates):
        if r.get("masala_id") or r.get("link") not in ("unlinked", LINK_UNCLEAR) or r.get("source_id") != SOURCE:
            continue
        if (row_pack(r) or pack) != pack or link_ident(r) in seen:
            continue
        seen.add(link_ident(r))
        why = ctx.status(r)
        if why:
            skipped[why] = skipped.get(why, 0) + 1
        else:
            real.append(r)
    return real, skipped


def _known_links(c, pack: str, root: Path, *, borrow: bool = False) -> list[dict]:
    """جملٌ معلومةُ المسألة: مواضعُ اختياراتٍ مكتوبةٍ في الحزمة بإجماع ورقةٍ سابقة (كيانُ `Ikhtiyar` حيٌّ من «الاختيارات»).
    و`borrow` (D-234، بديلُ D-229 الأوّل): مواضعُ اختيارات **الحزم الأخرى** من الكتاب نفسِه، كلٌّ بحزمته (`pack`)
    فتُعرض مع مرشّحين من مسائل حزمته هي — لحزمةٍ لا اختيارَ مكتوباً فيها بعدُ (الزكاة)."""
    out = []
    for x in sorted(c.of("Ikhtiyar"), key=lambda x: x["id"]):
        k = c.entities.get(x["claim_id"]) or {}
        if x["masala_id"].startswith(f"masala:{pack}.") == borrow or k.get("status") == "retired":
            continue
        for lid in k.get("locus_ids", []):
            loc = c.entities.get(lid) or {}
            if loc.get("source_id") == SOURCE:
                out.append({"source_id": SOURCE, "page": loc["page"], "excerpt": normalize(loc["excerpt"]),
                            "shown": loc["excerpt"], "masala_id": x["masala_id"],
                            "pack": x["masala_id"].split(":", 1)[1].split(".", 1)[0]})
    return out


def export_link_sheet(pack: str, out: Path, key_path: Path, *, root: Path = ROOT, candidates: Path = CANDIDATES,
                      store: Path | None = None, seed: int = SEED_LINK, forged: int = MIN_FORGED_LINK,
                      batch: int = LINK_BATCH, limit: int = 0, dry_run: bool = False) -> dict:
    """ورقةُ الربط العمياء (D-228): الجملُ المنتظرة بمرشّحيها + بنودٌ معلومةُ الجواب من ثلاثة أنواع، في دفعات، والمفتاحُ خارجها."""
    import math
    import random
    if key_path.resolve().is_relative_to(out.resolve()):
        raise SystemExit("✗ المفتاحُ داخل مجلّد الورقة فيراه الحَكَم — ضعه خارجه")
    c = load(root / "claims")
    ctx = _LinkCtx(c, root, pack)
    real, skipped = pending_link(pack, candidates, root, ctx)
    if limit:
        real = real[:limit]
    if not real:
        raise SystemExit("✗ لا جملةَ تنتظر الربط — لا ورقة" + _skipped_line_link(skipped))
    rnd = random.Random(seed)
    titles = {s["id"]: s["title"] for s in c.of("Source")}
    ctx_cache: dict = {}

    def page_text(sid, page):
        if (sid, page) not in ctx_cache:
            ctx_cache[(sid, page)] = _sb.page_context(sid, page, store)
        return ctx_cache[(sid, page)]

    def item(r: dict, offer: list[str], page=None, cx: _LinkCtx | None = None) -> tuple[dict, list[str]]:
        cx = cx or ctx
        offer = list(offer)
        rnd.shuffle(offer)   # ⛔ ترتيبُ القرب لا يُرى: «الأوّلُ غالباً» ليس جواباً
        shown = {"title": titles.get(r["source_id"], r["source_id"]), "page": page if page is not None else r["page"],
                 "excerpt": r.get("shown") or r["excerpt"],
                 "choices": [{"code": f"m{i}", "title": cx.title[m], "question": cx.question[m]}
                             for i, m in enumerate(offer, 1)],
                 "context": page_text(r["source_id"], page if page is not None else r["page"])}
        return shown, offer

    items: list[tuple[str, dict, dict]] = []   # (النوع، المعروض، ما في المفتاح)
    for r in real:
        shown, offer = item(r, ctx.choices(r))
        items.append(("real", shown, {"ident": link_ident(r), "offered": offer, "expect": None}))
    # ١) معلومةُ المسألة: اختيارٌ مكتوبٌ بإجماعٍ سابق ومسألتُه بين أقرب مرشّحيه — جوابُها رمزُ مسألته
    known = []
    golds = _known_links(c, pack, root)
    borrowed = 0
    if len(golds) < MIN_KNOWN_LINK:
        # D-234: حزمةٌ لا اختيارَ مكتوباً فيها تستعير معلومَ الحزم الأخرى من الكتاب نفسِه، ومرشّحوه من حزمته
        lent = _known_links(c, pack, root, borrow=True)
        borrowed = len(lent)
        golds += lent
    cxs = {pack: ctx}
    for g in golds:
        gp = g.get("pack") or pack
        if gp not in cxs:
            cxs[gp] = _LinkCtx(c, root, gp)
        cx = cxs[gp]
        if g["masala_id"] not in cx.index:
            continue
        shown, offer = item(g, [g["masala_id"]] + cx.choices(g, LINK_CHOICES - 1, drop={g["masala_id"]}), cx=cx)
        known.append(("known", shown, {"offered": offer, "expect": f"m{offer.index(g['masala_id']) + 1}"}))
    if len(known) < MIN_KNOWN_LINK:
        raise SystemExit(f"✗ {len(known)} جملٌ معلومةُ المسألة والشرط {MIN_KNOWN_LINK} — لا مسطرةَ لمن يجيب «لا شيء» دائماً")
    # أصولُ المزوّرات: جملُ الكتاب التي لا تُعرض حقيقيّةً (حكايةٌ وتشبيهٌ وبلا حكم وغيرُها) أوّلاً، فلا تتكرّر جملةٌ في الورقة
    shown_ids = {link_ident(r) for r in real}
    base = [r for r in _rows(candidates) if r.get("source_id") == SOURCE and r.get("page") is not None
            and link_ident(r) not in shown_ids and (not r.get("masala_id") or r["masala_id"].startswith(f"masala:{pack}."))]
    rnd.shuffle(base)
    need = max(forged, math.ceil(0.25 * len(real))) - len(known)
    # ٢) قائمةٌ ليس فيها مسألتُها: مسائلُ لا تشاركها مصطلحاً ⇐ `none`
    far = []
    for r in base:
        offer = ctx.far(r, LINK_CHOICES, rnd)
        if len(offer) >= 2:
            shown, offer = item(r, offer)
            far.append(("far", shown, {"offered": offer, "expect": NONE}))
    # ٣) صفحةٌ أخرى: الجملةُ مع مرشّحيها وصفحةٍ من الكتاب ليست فيها ⇐ `none`
    kitab = pack_kitabs(c, pack)
    pages = sorted({s.get("page") for s in (load_store(SOURCE, store) if store else load_store(SOURCE))
                    if s.get("page") is not None and in_kitab(s, kitab) and s.get("origin", "author") == "author"})
    moved = []
    for i, r in enumerate(reversed(base)):
        offer = ctx.choices(r)
        pool = [p for p in pages if p != r["page"] and page_text(r["source_id"], p)
                and normalize(r["excerpt"]) not in normalize(page_text(r["source_id"], p))]
        if offer and pool:
            shown, offer = item(r, offer, page=pool[(i * 7) % len(pool)])
            moved.append(("other_page", shown, {"offered": offer, "expect": NONE}))
    made, idx = [], {"far": 0, "other_page": 0}
    kinds = {"far": far, "other_page": moved}
    used: set[str] = set()
    while len(made) < need and any(idx[k] < len(v) for k, v in kinds.items()):
        for k, v in kinds.items():
            while idx[k] < len(v) and len(made) < need:
                x = v[idx[k]]
                idx[k] += 1
                if x[1]["excerpt"] not in used:
                    used.add(x[1]["excerpt"])
                    made.append(x)
                    break
    if len(made) < need:
        raise SystemExit(f"✗ تعذّر بناءُ {need} مزوّرة (بُني {len(made)}) — لا ورقةَ بلا مسطرة")
    allx = items + known + made
    rnd.shuffle(allx)
    n_batches = math.ceil(len(allx) / batch)
    res = {"real": len(real), "known": len(known), "forged": len(made), "items": len(allx), "batches": n_batches,
           "skipped": skipped, "borrowed_known": borrowed}
    if dry_run:
        print(f"(تجربة) ورقةُ الربط: {len(real)} حقيقيّ + {len(known)} معلومةُ المسألة + {len(made)} مزوّرة في {n_batches} دفعة"
              + _skipped_line_link(skipped))
        return res
    sheet, key = [], {}
    for i, (kind, shown, k) in enumerate(allx, 1):
        cid = f"k{i:03d}"
        sheet.append({"id": cid, **shown})
        key[cid] = {"kind": kind, **k, "summary": shown["excerpt"][:80]}
    out.mkdir(parents=True, exist_ok=True)
    for b in range(n_batches):
        (out / f"batch_{b + 1:02d}.json").write_text(
            json.dumps(sheet[b * batch:(b + 1) * batch], ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "BRIEF.md").write_text(LINK_BRIEF.format(date=time.strftime("%Y-%m-%d"), n=n_batches, last=n_batches),
                                  encoding="utf-8")
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_text(json.dumps({"what": NAME_LINK, "pack": pack, "seed": seed, "tool": _sb.SHEET_TOOL, "items": key},
                                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✓ ورقةُ الربط العمياء: {len(real)} حقيقيّ + {len(known)} معلومةُ المسألة + {len(made)} مزوّرة في {n_batches} دفعة "
          f"⇐ {out}" + _skipped_line_link(skipped))
    return res


def _skipped_line_link(skipped: dict[str, int]) -> str:
    return "".join(f"\n  · {n} {SKIP_LINK_AR.get(k, k)}" for k, n in sorted(skipped.items()))


def read_link_judges(sheet_dir: Path) -> dict[str, dict[str, tuple[str, str]]]:
    """`judge_<حرف>.json` أو `judge_<حرف>_<دفعة>.json`: لكلّ حَكَمٍ {البند: (الجواب، السبب)}؛ جوابٌ غيرُ `m<n>`/`none` توقّف."""
    out: dict[str, dict[str, tuple[str, str]]] = {}
    for f in sorted(sheet_dir.glob("judge_*.json")):
        got = out.setdefault(f.stem.split("_")[1], {})
        for v in json.loads(f.read_text(encoding="utf-8")):
            ans = str(v.get("verdict", "")).strip().lower()
            ok = ans == NONE or (ans.startswith("m") and ans[1:].isdigit())
            got[str(v.get("id"))] = (ans if ok else ABSTAIN, str(v.get("why", ""))[:300])
    return out


def score_link_judge(key: dict, answers: dict[str, tuple[str, str]], threshold: float = _sb.PANEL_THRESHOLD) -> dict:
    """معايرةُ حَكَمٍ بالبنود معلومة الجواب: نسبةُ الصواب فيها كلِّها، ومعلومةُ المسألة كلُّها صواب (لا يُكتفى بـ«لا شيء» دائماً)."""
    calib = [cid for cid, v in key.items() if v["kind"] != "real"]
    missing = sorted(cid for cid in key if cid not in answers)
    right = [cid for cid in calib if answers.get(cid, ("",))[0] == key[cid]["expect"]]
    by_kind: dict[str, list[int]] = {}
    for cid in calib:
        k = by_kind.setdefault(key[cid]["kind"], [0, 0])
        k[1] += 1
        k[0] += cid in right
    rate = len(right) / len(calib) if calib else 0.0
    known_ok = all(cid in right for cid in calib if key[cid]["kind"] == "known")
    return {"calibration": len(calib), "right": len(right), "rate": round(rate, 4), "by_kind": by_kind,
            "wrong": sorted(set(calib) - set(right)), "known_ok": known_ok, "missing": missing,
            "pass": bool(calib) and not missing and rate >= threshold and known_ok}


def apply_link_sheet(pack: str, sheet_dir: Path, key_path: Path, *, root: Path = ROOT,
                     threshold: float = _sb.PANEL_THRESHOLD, min_judges: int = _sb.PANEL_MIN, dry_run: bool = False) -> dict:
    """يعاير كلَّ حَكَمٍ وحده (⛔ دون 85٪ أو خطأٌ في معلومة المسألة أو دون ثلاثة حكّام ⇐ لا يُكتب حرف)، ثمّ يحفظ في دفتر الربط
    لكلّ جملةٍ حقيقيّة: مسألتَها إن أجمعوا على رمزٍ واحد، أو «لا شيء» إن أجمعوا عليه، أو الخلاف — ومعه المعروضُ عليهم، فلا تُعاد
    الجملةُ إلا إن جدّ لها مرشّح (D-048). ولا يمسّ `claims/`: الحصادُ التالي يقرأ الدفتر."""
    import hashlib as _hl
    whole = json.loads(key_path.read_text(encoding="utf-8"))
    if whole.get("what") != NAME_LINK:
        raise SystemExit(f"✗ هذا المفتاحُ لورقة «{whole.get('what')}» لا «{NAME_LINK}»")
    key = whole["items"]
    sig = _hl.sha256(json.dumps(key, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
    report_path = key_path.with_name(key_path.name.replace(".key.json", "") + ".report.json")
    if report_path.exists() and json.loads(report_path.read_text(encoding="utf-8")).get("key_sha") == sig \
            and json.loads(report_path.read_text(encoding="utf-8")).get("applied"):
        raise SystemExit("✗ هذه الورقةُ طُبّقت من قبل — لا يُعاد تطبيقُ حكمٍ قديم")
    judges = read_link_judges(sheet_dir)
    scores = {n: score_link_judge(key, a, threshold) for n, a in judges.items()}
    ok = len(judges) >= min_judges and all(s["pass"] for s in scores.values())
    for n, s in scores.items():
        print(f"  حَكَم {n}: أصاب {s['right']}/{s['calibration']} من المعلوم ({s['rate']:.0%})"
              + ("" if s["known_ok"] else " · أخطأ معلومَ المسألة") + (f" · بلا حكم {len(s['missing'])}" if s["missing"] else "")
              + (" ✓" if s["pass"] else " ✗"))
    rep = {"what": NAME_LINK, "pack": pack, "key_sha": sig, "by": _sb.panel_model(), "judges": scores,
           "n_judges": len(judges), "min_judges": min_judges, "threshold": threshold, "pass": ok, "applied": False,
           "date": time.strftime("%Y-%m-%d")}
    if not ok:
        print(f"✗ {len(judges)} حكّام والشرط {min_judges}" if len(judges) < min_judges
              else "✗ حَكَمٌ لم يجتز المعايرة العمياء — لا يُحفظ ربطٌ واحد")
        if not dry_run:
            report_path.write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
        return rep
    rows, stats = [], {"masala": 0, "none": 0, "split": 0}
    for cid, v in sorted(key.items()):
        if v["kind"] != "real":
            continue
        votes = {n: judges[n].get(cid, (ABSTAIN, ""))[0] for n in judges}
        picks = set(votes.values())
        mid = None
        if len(picks) == 1 and (ans := picks.pop()) != ABSTAIN:
            if ans == NONE:
                verdict = "none"
            elif 1 <= int(ans[1:]) <= len(v["offered"]):
                verdict, mid = "masala", v["offered"][int(ans[1:]) - 1]
            else:
                verdict = "split"
        else:
            verdict = "split"
        stats[verdict] += 1
        ident = json.loads(v["ident"])
        rows.append({"ident": v["ident"], "source_id": ident[0], "page": ident[1], "excerpt": ident[2], "pack": pack,
                     "verdict": verdict, "masala_id": mid, "offered": v["offered"], "votes": votes,
                     "why": {n: judges[n].get(cid, ("", ""))[1] for n in judges}, "sheet": sig,
                     "date": time.strftime("%Y-%m-%d")})
    rep["stats"] = stats
    if dry_run:
        print(f"✓ (تجربة) ورقةُ الربط: {stats}")
        return rep
    path = root / "qa" / LINKS.name
    book = judged_links(path)
    book.update({r["ident"]: r for r in rows})
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in book.values()), encoding="utf-8")
    rep["applied"] = True
    report_path.write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✓ طُبّقت ورقةُ الربط: {stats} ⇐ {path.relative_to(root) if path.is_relative_to(root) else path} — "
          f"التالي: `ikhtiyarat harvest {pack}` ثمّ الورقةُ الأولى (`export`) والثانية (`export-other`) لما رُبط")
    return rep


# ══ المعيارُ الذهبيّ (D-211): أحكامُ الحكّام في أوراق الاختيارات القائمة مسطرةٌ للربط ═══════════════════════════════

def gold_sheets(pack: str, root: Path = ROOT) -> list[tuple[Path, Path]]:
    """أوراقُ اختيارات الحزمة المحكومة `qa/adjudication/ikhtiyarat_<pack>_*` (ومجلّداتُها الفرعيّة): (المجلّد، مفتاحُه) لكلّ مجلّدٍ
    فيه الورقةُ وأحكامُ حكّام — والمفتاحُ `key.json` داخله (أوراقُ 2026-10-26) أو `<المجلّد>.key.json` بجواره (D-207)."""
    out = []
    for d in sorted((root / "qa" / "adjudication").glob(f"ikhtiyarat_{pack}_*")):
        if not d.is_dir():
            continue
        for sub in [d] + sorted(p for p in d.iterdir() if p.is_dir()):
            if (sub / "batch_01.json").exists() and any(sub.glob("judge_*.json")):
                key = sub / "key.json" if (sub / "key.json").exists() else sub.with_name(f"{sub.name}.key.json")
                if key.exists():
                    out.append((sub, key))
    return out


def gold(pack: str, root: Path = ROOT, sheets: list[tuple[Path, Path]] | None = None) -> list[dict]:
    """البنودُ الحقيقيّةُ المحكومة في أوراق الحزمة: الجملةُ وصفحتُها ومسألتُها وقولُها (الفئة الأولى) أو حكمُها (الثانية)، و`accepted`
    إن قبلها كلُّ الحكّام (ما كُتب) وإلا فمردودة، و`why` أسبابُهم. الجملةُ المعروضةُ في ورقتين تُعدّ بعدد عرضها."""
    out = []
    for sheet, key_path in (gold_sheets(pack, root) if sheets is None else sheets):
        whole = json.loads(key_path.read_text(encoding="utf-8"))
        if whole.get("what", NAME) not in (NAME, NAME_OTHER):   # ورقةُ الربط (D-228) لا تحكم على قولٍ ولا حكم
            continue
        judges = _sb.read_judges(sheet)
        for cid, v in sorted(whole["items"].items()):
            if v["kind"] != "real":
                continue
            ident = json.loads(v["ident"])
            votes = {n: j.get(cid, ("abstain", ""))[0] for n, j in judges.items()}
            out.append({"sheet": sheet.name if sheet.parent.name == "adjudication" else f"{sheet.parent.name}/{sheet.name}",
                        "id": cid, "source_id": ident[0], "page": ident[1], "excerpt": ident[2], "masala_id": ident[3],
                        ("hukm" if whole.get("what") == NAME_OTHER else "qawl_id"): ident[4],
                        "accepted": bool(votes) and all(x == "accept" for x in votes.values()),
                        "why": {n: j.get(cid, ("", ""))[1] for n, j in judges.items()}})
    return out


def gold_report(rows: list[dict], items: list[dict]) -> dict:
    """أثرُ حصادٍ (`rows`) على المعيار الذهبيّ: المقبولُ أباقٍ بمسألته وقوله؟ (⛔ `lost` يجب أن تبقى فارغة) والمردودُ أعاد إلى
    مسألته (`kept`)، أم سقط ربطُه (`by_link`: سببُ سقوطه، و`relinked` ما رُبط بمسألةٍ أخرى)؟"""
    by: dict[tuple, list[dict]] = {}
    for r in rows:
        by.setdefault((r["page"], r["excerpt"]), []).append(r)
    rep: dict = {"accepted": 0, "accepted_kept": 0, "lost": [], "rejected": 0, "rejected_kept": 0, "kept": [],
                 "relinked": 0, "by_link": {}}
    for g in items:
        rs = by.get((g["page"], g["excerpt"]), [])
        same = [r for r in rs if r.get("masala_id") == g["masala_id"]]
        if g["accepted"]:
            rep["accepted"] += 1
            ok = any(r.get("qawl_id") == g["qawl_id"] for r in same) if g.get("qawl_id") else bool(same)
            rep["accepted_kept"] += ok
            if not ok:
                rep["lost"].append(g)
            continue
        rep["rejected"] += 1
        if same:
            rep["rejected_kept"] += 1
            rep["kept"].append(g)
            continue
        rep["relinked"] += any(r.get("masala_id") for r in rs)
        link = rs[0]["link"] if rs else "gone"
        rep["by_link"][link] = rep["by_link"].get(link, 0) + 1
    return rep


def _gold_line(rep: dict) -> str:
    return (f"المقبولُ الباقي بمسألته وقوله {rep['accepted_kept']}/{rep['accepted']} · المردودُ الباقي في مسألته "
            f"{rep['rejected_kept']}/{rep['rejected']} (سقط ربطُ {rep['rejected'] - rep['rejected_kept']}: "
            f"{json.dumps(rep['by_link'], ensure_ascii=False)}، منها إلى مسألةٍ أخرى {rep['relinked']})")


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("harvest", "gold", "export", "apply", "export-other", "apply-other",
                                                 "export-link", "apply-link", "derive"):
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
        other, skipped = pending_other(pack)
        print(f"  تنتظر الورقةَ الأولى {len(pending(pack))} · والثانيةَ {len(other)} (بعد استبعاد المحكوم فيه، D-048)"
              + _skipped_line(skipped))
        unl, skipped_l = pending_link(pack)
        print(f"  وتنتظر ورقةَ الربط (D-228) {len(unl)} جملةً بلا مسألة" + _skipped_line_link(skipped_l))
        return 0
    if cmd == "gold":
        items = gold(pack)
        rep = gold_report(harvest(pack), items)
        print(f"✓ المعيارُ الذهبيّ ({len(gold_sheets(pack))} أوراق، {len(items)} بنداً حقيقيّاً): " + _gold_line(rep))
        if "--show" in argv:
            for g in rep["lost"] + rep["kept"]:
                print(f"  ✗ {g['sheet']} {g['id']} ص{g['page']} {g['masala_id']}: {g['excerpt'][:90]}")
        return 1 if rep["lost"] else 0
    if cmd == "export":
        export_sheet(pack, Path(opts["--out"]), Path(opts["--key"]), seed=int(opts.get("--seed", 2711)),
                     forged=int(opts.get("--forged", 12)), limit=int(opts.get("--limit", 0)))
        return 0
    if cmd == "export-other":
        export_other_sheet(pack, Path(opts["--out"]), Path(opts["--key"]), seed=int(opts.get("--seed", SEED_OTHER)),
                           forged=int(opts.get("--forged", MIN_FORGED_OTHER)), limit=int(opts.get("--limit", 0)))
        return 0
    if cmd == "derive":
        derive_from_qawls(pack, dry_run="--dry-run" in argv)
        return 0
    if cmd == "export-link":
        export_link_sheet(pack, Path(opts["--out"]), Path(opts["--key"]), seed=int(opts.get("--seed", SEED_LINK)),
                          forged=int(opts.get("--forged", MIN_FORGED_LINK)), batch=int(opts.get("--batch", LINK_BATCH)),
                          limit=int(opts.get("--limit", 0)), dry_run="--dry-run" in argv)
        return 0
    if cmd == "apply-link":
        r = apply_link_sheet(pack, Path(opts["--dir"]), Path(opts["--key"]), dry_run="--dry-run" in argv)
        return 0 if r.get("pass") else 1
    if cmd == "apply-other":
        r = apply_other_sheet(pack, Path(opts["--dir"]), Path(opts["--key"]), dry_run="--dry-run" in argv)
        return 0 if r.get("pass") else 1
    r = apply_sheet(pack, Path(opts["--dir"]), Path(opts["--key"]), dry_run="--dry-run" in argv)
    return 0 if r.get("pass") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
