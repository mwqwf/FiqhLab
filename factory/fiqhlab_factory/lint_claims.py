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
   **إلا عُرفَ ابن قدامة (D-158، ‏`_riwaya`):** «ففيه روايتان/رواية/وعنه» بلا اسمٍ آخر يُسند إليه في متن المغني
   (المقتطفُ أو جملتُه السابقة في الصفحة نفسها) روايةٌ عن أحمد — كاصطلاح المتن للخرقي (‏`_matn`). وكذا في نصّ
   «الشرح الكبير» من مخزنه المستقلّ (عُرفُه عُرفُ المغني بالدليل، انظر `MUGHNI`).
   **وعُرفُ «الاختيارات» (D-207، ‏`BOOK_SUBJECT`):** كتابٌ كلُّه حكايةُ اختيارات عالِمٍ واحد يُثبت بنفسه قولاً صاحبُه ذلك العالِمُ
   **بمعرّفه** (`alim_id`) من موضعٍ فيه — كالمؤلّف في «ولنا» (‏`AUTHOR`)؛ والنسبةُ في الموضع بعينه شهدت بها ورقةٌ عمياء.
   وقائلٌ آخر من الكتاب نفسه، أو قولٌ بلا `alim_id`، يُطلب في صفحته كما كان.
   **وD-209 (كتبُ المذاهب):** (أ١) الحارسُ يقرأ كلَّ مصدرٍ مسجَّلٍ له مخزن (‏`SOURCES`) — كانت الخرشي والتبيين والمهذّب
   والباجوري و«الاختيارات» خارجه فسقطت دعاواها كلُّها بسطر «ليس في SOURCES» لا عن قائلٍ غائب. (أ٢) **عُرفُ التقرير
   (D-202، ‏`taqrir_attested`):** القائلُ الثابت «تقريرُ المؤلّف في المذهب» يُثبته الكتابُ نفسُه **إن كان كتاباً في ذلك المذهب**
   (‏`extract.taqrir_madhhab` = مذهبُ القول) — نظيرُ `BOOK_SUBJECT`: ذاك يُثبت صاحبَ الكتاب بمعرّفه، وهذا يُثبت تقريرَ
   الكتاب بمذهبه؛ وفي كتاب مقارنةٍ أو بمذهبٍ آخر يُعلَّم (كان يمرّ صامتاً في أيّ كتابٍ لأنّ «المؤلّف» يطابق `AUTHOR`).
   (أ٣) مؤلّفُ الكتاب **باسمه** في السجلّ (‏`author_forms`: «الخرشي» في شرح الخرشي) يُثبته كتابُه كما يُثبت «المؤلّف»
   و«صاحب المغني». (أ٤) ألفاظُ الاصطلاح ليست أعلاماً: الوصفُ الجماعيّ بأداة التعريف وبدونها سواء (‏«العامة»، «الأصحاب»، «وجه»)،
   و«مقابل المشهور/المذهب» و«غير الشارح» و«قول بناء على…» و«القول الأول» و«طريقة الإطلاق» وصفٌ لمعسكرٍ لا علَم
   (‏`DESCRIBED_VIEW`)، وقيدُ الترجيح بين قوسين («(القول الثاني)»،
   «(وهو الراجح)»، «(الأصحّ)») قيدٌ يفحصه الكاشف ٥ لا علَمٌ يُطلب.
   وهو وحده يصير **حارسَ بناء** (‏`guard`) بعد التنظيف.
٢. **الاستثناءُ المقطوع** (‏`cut_exceptions`): المقتطفُ يتبعه في نصّ المخزن خلال خمس كلماتٍ «إلا/إلا أن/إلا ما/
   غير/سوى/لكن/خلافاً/ما عدا/خلا» — فيُنسب الحكمُ إلى من استُثني منه (‏`7a6b8b8f`: «في قول الجميع» ← «إلا الثوري»).
   تُفحص كلُّ مواضع المقتطف في الصفحة (القصيرُ يتكرّر)، والصفحةُ التالية تُوصل بها لحدّ الصفحة.
٣. **السؤالُ غيرُ الثنائيّ بحكمٍ ثنائيّ** (‏`nonbinary`): سؤالٌ لا يُجاب بنعم/لا («كيف/كم/بكم/ما مقدار/ما فرض/لمن/
   من يستحق…») بلا «هل»، وأقوالُه برمزٍ ثنائيٍّ — فتعرض الواجهةُ «جواب السؤال: نعم» لسؤال «كيف يُقسم؟».
   الأساسيُّ: THABIT/MUNTAFI/JAIZ/LA_YAJUZ؛ وما سواها من الأحكام يُعدّ ثانوياً ولا يُخفى. و«ما حكم…» في سلّةٍ
   مستقلّة (لفظُ الحكم هو الجواب)، و«أم» من شأن `value_questions`.

**D-137 (بعد الورقة البصرية الثالثة) — ثلاثةُ كواشف أخرى، معيارُها مكتوبٌ قبل تشغيلها في `qa/audits/D137_criterion.md`:**
٤. **صنفُ الرمز ≠ صنفُ السؤال** (‏`hukm_class`): فعلُ السؤال بعد «هل» يحدّد الرموز المسموحة (يمنع/يحجب/يسقط/يبطل ⇐
   THABIT/MUNTAFI/MANI؛ يجوز/يصحّ ⇐ أحكامُ الجواز والصحّة؛ يرث/يعصّب/يستحقّ ⇐ THABIT/MUNTAFI)، وما لا يُصنَّف يُعدّ.
   ويصير **حارسَ بناء** (‏`hukm_class_guard`) — لا يُربط هنا.
   **ملحقُ D-140** (‏`qa/audits/D140_criterion.md`، بعد `faraid.v5`): SABAB/SHART لا يُجيبان أيَّ سؤال «هل» وMANI لا يُجيب إلا
   «يمنع/يحجب/يسقط» — يُطلقان بلا شرط صنف (‏`rule: forbidden`)؛ وصنفُ ثبوتٍ جديد (يجرّ/يختصّ/يملك/يثبت/يلحق/يأخذ…).
٥. **وصفٌ بلا سند** (‏`unsupported_qualifiers`): كلُّ قيدٍ وصفيٍّ في القائل (بين قوسين، أو ذيلُ «في …») وكلُّ `rank_in_madhhab`
   غيرُ `unknown` يرد سندُه في **جملة المقتطف** (نافذةٌ تقف عند الحدود)، ولا يُعدّ سنداً لفظٌ يتبعه «عن» علَمٍ آخر.
٦. **تناقضُ الاستثناء** (‏`exception_conflicts`): «إلا X» في القائل أو المقتطف وX قائلٌ بالرمز نفسه، أو مقتطفٌ يبدأ
   «إلا فلان…» ورمزُه رمزُ المستثنى منه.

**D-139 (بعد الورقة البصرية الرابعة) — كاشفٌ سابع، معيارُه في `qa/audits/D139_criterion.md`:**
٧. **الحكمُ المفصَّل** (‏`split_rulings`): في نافذةٍ ضيّقة حول المقتطف («،» لا تقطعها) علامةُ تفصيلٍ تمسّه («إن كان … وإن…»،
   «فإن … وإلا»، «إن … وإن لم»، «بـX/بغير X»، «في حال … وفي حال»، «إمّا … وإمّا»)، والقولُ بلا قيد أو بقيدٍ ثابت أو بقيدٍ لا يشترك
   اسمُ متغيّره مع ألفاظ الفرعين. ويصير **حارسَ بناء** (‏`split_rulings_guard`) — لا يُربط هنا.
   **ملحقُ D-169** (‏`qa/audits/D139_criterion.md` §ملحق): يُستوفى التفصيلُ بلا قيد في حالتين حتميّتين ضيّقتين —
   (أ) ‏`jawab_value`: القولُ يقرأ قيمةَ متغيّرِ جواب (‏`ruling.value`، D-147) نصُّها نفسُه شطران (علامةُ تفصيل، أو «فإن لم»
   بعد جملةٍ رئيسة) وكلُّ علامةٍ في النصّ يرد رأسا فرعيها في ألفاظ القيمة؛ (ب) ‏`split_shard`: المسألةُ شقٌّ من قسمة
   (‏`split_from:`) وفي شقٍّ آخرَ مشحونٍ معها قولُ القائل نفسِه تمسّه علامةُ التفصيل نفسُها من موضعٍ آخر في الصفحة نفسها.

**D-141 (بعد الورقة البصرية السادسة) — كاشفٌ ثامن، معيارُه في `qa/audits/D141_criterion.md`:**
٨. **السؤالُ المركّب** (‏`compound_questions`): سؤالٌ يجمع محمولين لا يصحّ لهما رمزٌ واحد — فعلان بعد «هل» («يرث أو يورث»،
   «ويجب/ويثبت»)، أو استفهامان («ما حكم … وما يجب…»)، أو أثران شرعيّان («يثبت النسب والميراث»). يُطلق على المسألة لا الدعوى،
   ويصير **حارسَ بناء** (‏`compound_questions_guard`، إعفاءٌ بالمسألة وسببها) — لا يُربط هنا. **وملحقُه (أ)** قاعدةُ `no_hal`:
   سؤالٌ لا يبدأ بـ«هل» ولا يحويها في جملته الأخيرة («من يثبت له…؟»، «ما حكم…؟») يُعلَّم ليُصنَّف باليد.

**D-224 (بعد ورقتي الصلاة v1/v2، مقترحُ D-222) — كاشفٌ تاسع، معيارُه مكتوبٌ فوق `hal_polarity` قبل تشغيله:**
٩. **قطبيّةُ «هل»** (‏`hal_polarity`): جوابٌ يُعرض عن سؤال «هل» مقلوباً أو بلا معنى — فعلُ أثرٍ (قطع/كراهة/وجوب/اشتراط) برمزٍ
   من غير رموزه، أو WAJIB لسؤال الجواز، أو رمزُ جوازٍ/صحّةٍ لفعلٍ غيرِ مصنَّف ليس في القائمة البيضاء (قلبُ الأصل)، أو «هل…أم…»
   وأجوبتُها جهةٌ واحدة بمقتطفين مختلفين. ويصير **حارسَ بناء** (‏`hal_polarity_guard`، إعفاءٌ بالدعوى وسببها) مربوطاً في
   `pack.release_checks` و`ready` و`curate release`.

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
from .ingest import RUNNING_HEADER_RE
from .value_questions import valued

STORE = ROOT / "factory" / "store"
# ترويسةُ الصفحة بقاعدة الإدخال نفسها (`ingest.RUNNING_HEADER_RE`): تلتقط رسمَ «المغنى» بالألف المقصورة وتفاوتَ
# المسافات — كان هنا نمطٌ حرفيٌّ «المغني والشرح الكبير» يفوته ثلاثةُ رؤوسٍ باقيةٍ في النصّ (المغني ص74 وص104 وص189).
# ومنذ `ingest.long_running_header` (2026-10-23) يُطوى الرأسُ الطويلُ من نصّ المتن نفسه؛ والتصفيةُ هنا احتياطٌ لمخزنٍ قديم
HEADER = RUNNING_HEADER_RE
# ‏`al-mughni-supp`: تصويرُ الطبعة نفسها لص122 وص123 من ج7 (D-157) — مفتاحُه مستقلّ، فلا تُقرأ مجاورتُه من مخزن المغني.
# ‏`al-sharh-al-kabir` (D-148): مخزنُه مشتقٌّ من قسم الشرح وحده (كلُّ مقاطعه `author`، ولا متنَ مغنٍ فيه)، فالقائلُ يُثبَت من
# نصّ الشرح المعروض في موضعه. كان غائباً هنا فلم يُقرأ لدعاواه نصٌّ، وكان `guard` يتخطّاها صامتاً («لا نصَّ للورقة»)
REGISTRY = ROOT / "claims" / "common" / "sources.jsonl"


def _registered(path: Path | None = None) -> dict[str, dict]:
    """سجلُّ المصادر (‏`claims/common/sources.jsonl`): المعرّف ← الكيان — ولا شيءَ إن غاب الملفّ."""
    path = path or REGISTRY
    if not path.exists():
        return {}
    out = {}
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip() and (s := json.loads(ln)).get("entity") == "Source":
            out[s["id"]] = s
    return out


# D-209: والقاعدةُ العامّة **كلُّ مصدرٍ مسجَّل** (ويقرأ `load_store` منها ما له مخزن) — كانت كتبُ المذاهب (الخرشي والتبيين
# والمهذّب والباجوري) و«الاختيارات» خارج الجدول فأسقط `guard` كلَّ دعوى منها بسطر «ليس في SOURCES» (139 في faraid
# 2026-10-27) لا عن قائلٍ غائب، وأعمى الكواشفَ الأخرى عن سياق مقتطفاتها. وسطرُ «ليس في SOURCES» يبقى لمخزنٍ بلا تسجيل.
_REG = _registered()
SOURCES = tuple(dict.fromkeys(("al-mughni", "bidayat-al-mujtahid", "al-mughni-supp", "al-sharh-al-kabir")
                              + tuple(sid.split(":", 1)[1] for sid in _REG)))

# ─────────────────────────────── المخزن ───────────────────────────────



def claim_excerpt(c, k: dict) -> str:
    """مقتطفُ الدعوى كاملاً: مقتطفُ موضعها، أو شطرا زوج الحدّ متّصلين (P-012 المرحلة 2) — لا أوّلُهما وحده."""
    from .trust import _is_corroboration   # مواضعُ التعاضد شواهدُ مستقلّة لا شطرا جملة: أوّلُها وحده كما كان
    ids = (k.get("locus_ids") or [])[:1 if _is_corroboration(k) else 2]
    return " ".join(c.entities[li]["excerpt"] for li in ids if li in c.entities)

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
    # ‏«حاشية العدوي» (D-271): مخزنُها جزئيٌّ عمداً (مقتطفاتٌ شهد لها فاصلُ دلائل) وهي مطبوعةٌ في صفحة الخرشي نفسها،
    #   فنصُّ صفحتها = صفحةُ الخرشي كلُّها بكلّ أصولها (وسمُ `origin` فيها مقلوبٌ في أكثر الصفحات، D-268)
    for s, parent in PRINTED_WITH.items():
        f = base / f"{parent}.jsonl"
        if s not in SOURCES or not f.exists():
            continue
        out = {k: v for k, v in out.items() if k[0] != s}
        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                d = json.loads(ln)
                out.setdefault((s, d["page"]), []).append(normalize(d["text"]))
    return out


PRINTED_WITH = {"hashiyat-al-adawi": "al-kharshi"}


def _src(locus: dict) -> str:
    return locus["source_id"].split(":", 1)[1]


def _page(store: dict, src: str, page: int) -> str:
    return " ".join(store.get((src, page), []))


def _pages(store: dict, src: str, page: int) -> str:
    """الصفحةُ والمجاورتان متّصلةً بترتيبها — العلَمُ قد ينقسم على حدّ الصفحة."""
    return " ".join(_page(store, src, p) for p in (page - 1, page, page + 1))


# ─────────────────────────────── الأعلام ───────────────────────────────

# أوصافٌ جماعيّة: لا علَمَ فيها يُثبَت (تُطابَق على الجزء المطبَّع بعد نزع الواو).
# D-209: **بأداة التعريف وبدونها سواء** — كانت القائمةُ تجمع الصيغتين في بعضها («الجمهور/جمهور»، «العلماء/علماء») وتنقص
# في غيرها، فقُرئت «العامة» و«الأصحاب» و«وجه» أعلاماً فعُلّمت غائبة. و«مقابل المشهور/المذهب» (اصطلاحُ المالكيّة للقول
# المقابل) و«غير الشارح» وصفٌ لمعسكرٍ لا علَم. ⛔ «النص» وحده بلا تجريد: «نص الشافعي» يبقى يطلب الشافعيَّ في صفحته
COLLECTIVE_WORDS = (
    "جمهور", "جميع", "جماعه", "سائر", "ساير", "عامه", "عموم", "اكثر", "اكثرون", "اقل", "اهل", "اصحاب", "اصحابه",
    "اصحابنا", "واصحابه", "صاحباه", "صاحبا", "موافقوه", "وموافقوه", "تابعه", "تبعه", "غيرهم", "غيره", "غير", "اخرون", "وهم",
    "قوم", "طايفه", "طائفه", "بعض", "صحابه", "فقهاء", "علماء", "منزلين", "منزلون", "كوفيون", "كوفيين", "بصريين", "بصريون",
    "شيعه", "خوارج", "عبادله", "تابعين", "امصار", "اجماع", "اتفاق", "مورثين", "من", "احد", "وجه", "وجهين", "وجهان",
    "حنفيه", "مالكيه", "شافعيه", "حنابله", "ظاهريه", "ظاهر", "مقابل",
    # D-209: وصفُ المعسكر باسم فاعلٍ مجموع («القائلون بعدم انتقالها»، «المثبتون لتحية المسجد» — زاد المعاد) لا علَم
    "قايلون", "قايلين", "مثبتون", "مثبتين", "نافون", "نافين", "مانعون", "مانعين", "مجيزون", "مجيزين", "موجبون", "موجبين")
COLLECTIVE = re.compile(r"(?:^|\s)(?:(?:ال)?(?:" + "|".join(COLLECTIVE_WORDS) + r")|النص)(?:\s|$)")
# المؤلفُ نفسُه («صاحب المغني»، «المؤلف» في استدلاله «ولنا»): قائلٌ يُثبته الكتابُ بكونه كلامَه، لا علَمٌ يُطلب في الصفحة
AUTHOR = re.compile(r"(?:^|\s)(?:المولف|المصنف|صاحب (?:المغني|الكتاب|البدايه|بدايه المجتهد))(?:\s|$)")
# كتابُ اختياراتِ عالِمٍ ⇐ معرّفُ ذلك العالِم (D-207): «الاختيارات الفقهية من فتاوى شيخ الإسلام ابن تيمية» للبعليّ كلُّه اختياراتُه،
# وصفحاتُه تسمّيه «الشيخ» و«أبا العباس» و«شيخنا» أو لا تسمّيه — فقولُه بمعرّفه من موضعٍ فيه يُثبته الكتابُ لا الصفحة
BOOK_SUBJECT = {"src:al-ikhtiyarat-al-fiqhiyya": "alim:ibn-taymiyya"}


def _source(c: Corpus, sid: str | None) -> dict | None:
    """كيانُ المصدر: من المدوّنة إن حملته (ومدوّنةُ الاختبار تحقنه)، وإلا من السجلّ."""
    if sid and c.types.get(sid) == "Source":
        return c.entities.get(sid)
    return _REG.get(sid or "")


def author_forms(src: dict | None) -> set[str]:
    """صيغُ اسم مؤلّف الكتاب من سجلّه (D-209) مطبَّعةً: الاسمُ كاملاً، ونسبتُه الأخيرةُ المعرَّفة («الخرشي»، «الباجوري»،
    «الزيلعي»، «الشيرازي»)، وصدرُه «ابن X» إن بدأ به («ابن قدامه»). ⛔ لا اسمٌ مجرّدٌ مشترك («محمد»، «ابراهيم»): الكتابُ
    يُثبت مؤلّفَه لا سميَّه — كما يُثبت «المؤلّف» و«صاحب المغني» (‏`AUTHOR`) بكونه كلامَه."""
    toks = normalize((src or {}).get("author") or "").split()
    if not toks:
        return set()
    out = {" ".join(toks)}
    if len(toks) > 1 and toks[-1].startswith("ال") and len(toks[-1]) >= 5:
        out.add(toks[-1])
    if toks[0] == "ابن" and len(toks) > 2:
        out.add(" ".join(toks[:2]))
    return out


def taqrir_attested(c: Corpus, q: dict, loci: list[dict]) -> bool:
    """عُرفُ التقرير (D-202 ← D-209): القائلُ الثابت «تقريرُ المؤلّف في المذهب» يُثبته الكتابُ نفسُه إن كانت مواضعُ دعواه
    كلُّها في كتابٍ **في مذهب القول نفسه** وليس كتابَ مقارنة (‏`extract.taqrir_madhhab`) — نظيرُ `BOOK_SUBJECT`.
    ⛔ وفي كتاب مقارنة («المغني»، «البداية») أو كتابِ مذهبٍ آخر لا يُثبت: جزمُ مؤلّف المقارنة ترجيحٌ لا تقريرُ مذهب (D-202 §٣)."""
    from .extract import taqrir_madhhab
    return bool(loci) and all(taqrir_madhhab(_source(c, L.get("source_id"))) == q.get("madhhab") for L in loci)


def attribution_basis(c: Corpus, claim_id: str) -> dict | None:
    """سياق D-209 من السجل الحالي، لا حكم بصحة الدعوى ولا بيانات يحقنها صف التدقيق."""
    from .extract import is_taqrir_holder
    from .trust import _is_corroboration
    k = c.entities.get(claim_id, {})
    q = c.entities.get(k.get("subject_ref"), {})
    if (c.types.get(claim_id) != "Claim" or k.get("kind") != "attribution"
            or q.get("madhhab") in (None, "", "other")
            or not (_is_corroboration(k) or is_taqrir_holder(q.get("holder")))):
        return None
    ids = k.get("locus_ids") or []
    if not ids or any(c.types.get(i) != "Locus" for i in ids):
        return None
    loci = [c.entities[i] for i in ids]
    if not taqrir_attested(c, q, loci):
        return None
    sources = []
    for sid in sorted({L["source_id"] for L in loci}):
        s = _source(c, sid)
        sources.append({"id": sid, "title": s.get("title", ""),
                        "role": sorted(s.get("role") or []), "madhhab": s.get("madhhab")})
    return {"version": 1, "rule": "D-209:a2", "kind": "madhhab_report",
            "claim_kind": "corroboration" if _is_corroboration(k) else "author_report",
            "madhhab": q["madhhab"], "sources": sources}
# قيودٌ تُنزع من طرف الجزء: ما بعدها ليس قائلاً
# D-209: وصيغةُ الترضّي والترحّم في ذيل الاسم وما بعدها («عمر بن الخطاب رضي الله عنه أولاً» — الباجوري ص121) ليست من العلَم
QUAL_TAIL = re.compile(r"\s+(?:(?:في|فى|قبل|بعد)\s.*|(?:رضي|رحمه|رحمهم|رحمهما)\s+الله(?:\s.*)?)$")
# «(على توجيه أبي بكر)»: القيدُ صدرُه، والمخرِّجُ علَمٌ يُطلب كغيره
# D-209: «رواية أخرى عن أحمد» — كان «روايه» يُنزع وحده فيبقى «اخري» علَماً غائباً (زاد المعاد ص89)؛ فالأطولُ أوّلاً
QUAL_HEAD = re.compile(r"^(?:علي توجيه|توجيه|علي تخريج|تخريج|(?:في )?روايه (?:اخري|ثانيه|ثالثه)(?: عن)?|روايه عن|روايه|"
                       r"في روايه|بحكايه|حكايه|كما حكاه|قياس قول|اختاره|اختيار|ومعه|معه|رضي الله عنه)\s+")
# ما في الأقواس: قيدٌ (رواية/موضع) يُحذف كلُّه، وإلا فهو أعلامٌ مضافة.
# D-209: وقيدُ الترجيح والترتيب كلمةً تامّة («(القول الثاني)»، «(الوجه الأول والأصحّ)»، «(وهو الراجح)»، «(الأظهر)») قيدٌ
# يفحص سندَه الكاشف ٥ (‏`unsupported_qualifiers`) لا علَمٌ يُطلب — كلمةً تامّةً لا جزءاً («أصحاب» ليست «أصحّ»)
PAREN_QUAL = re.compile(r"روايه|روايتين|(?:^|\s)في\s|ظاهر|المشهور|الصحيح|المنصوص|احتمال|القديم|ولنا|شاذ|اجماع|حكاه|"
                        r"(?:^|\s)عن\s|لا نعلم|خلاف|القايلون|المذهب|"
                        r"(?<!\S)(?:ال)?(?:اصح|اظهر|اشهر|راجح|معتمد)(?!\S)|"
                        r"(?<!\S)(?:القول|القولين|قولان|الوجه|وجه|الوجهين|وجهان)(?!\S)")
# صدرُ النسبة («المعزو لمعاذ»، «المنسوب إلى…»، «المحكي عن…»): ما بعده هو العلَم
QUAL_ATTR = re.compile(r"^(?:المعزو|المنسوب|المحكي)\s+(?:الي\s+|الى\s+|عن\s+|ل(?=\S))?")
# جزءٌ يبدأ بـ«في» قيدٌ كلُّه («وفي إحدى الروايات») لا علَم
QUAL_ONLY = re.compile(r"^(?:في|فى)\s")
# D-209: «قول بناء على عدم إعادة اللعان»، «قول بالفرق بحسب…»، «القول الأول/الثاني»، «طريقة الإطلاق/التفصيل» (طريقا الأصحاب):
# وصفُ قولٍ بمبناه أو ترتيبه أو طريقه لا علَم — والترتيبُ والطريقُ الجزءَ كلَّه وحده («طريقة ابن سريج» و«القول الثاني لمالك»
# يبقيان يطلبان العلَم)، ويبقى علَمٌ غيرُ ملتبسٍ بعد «قول بناء…» مطلوباً؛ و«قول بلال» و«قول ابن القاسم» علَمان لا وصف
# (‏«بـ» المعرَّفة وحدها: بالفرق، بالتوريث)
DESCRIBED_VIEW = re.compile(r"^(?:ال)?قول\s+(?:بناء|مبني|بال\S{2,}|بعدم)(?:\s|$)"
                            r"|^(?:ال)?قول\s+(?:ال)?(?:اول|ثاني|ثالث|رابع|اخر|قديم|جديد)$"
                            r"|^(?:ال)?طريق(?:ه|ان|ين)(?:\s+ال\S+)?$")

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
    ("مالك", "مالك بن انس"),          # D-209: «وهذا مذهب مالك رضي الله عنه» يُثبت «مالك بن أنس» (زاد المعاد ص62)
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
        p = QUAL_ATTR.sub("", QUAL_HEAD.sub("", p).strip()).strip()
        if " عن " in f" {p} ":          # «أبو طالب عن أحمد»: الناقل والإمام — يُثبَتان كلاهما؛ و«عن أحمد» صدراً ⇐ «أحمد»
            out += [x.strip() for x in re.split(r"(?:^|\s)عن\s", p) if x.strip() and not QUAL_ONLY.match(x.strip())]
            continue
        if QUAL_ONLY.match(p):
            continue
        if not p or COLLECTIVE.search(p) or AUTHOR.search(p) or len(p) < 2:
            continue
        out.append(p)
    return [p for p in out if not COLLECTIVE.search(p) and not _described_view(p)]


def holder_span(holder: str, name: str) -> str | None:
    """رسمُ العلَم `name` (جزءٌ مطبَّعٌ من `split_holder`) كما هو في القائل الأصليّ، بلا واو العطف — أو None."""
    words = (holder or "").replace("،", " ، ").replace("(", " ( ").replace(")", " ) ").split()
    want = name.split()
    for i in range(len(words) - len(want) + 1):
        got = [normalize(w) for w in words[i:i + len(want)]]
        if got[0].startswith("و") and got[0][1:] == want[0]:
            got[0] = got[0][1:]
            span = words[i:i + len(want)]
            span[0] = span[0][1:]
        else:
            span = words[i:i + len(want)]
        if got == want:
            return " ".join(span)
    return None


def corroboration_holder(claim: dict, qawl: dict) -> str:
    """القائلُ الذي تشهد له الدعوى (P-013 · D-306): دعوى التعاضد على قولٍ `other` مركّبٍ تُكتب بالقائل المشترك المسمّى
    في الموضع الآخر («ابن مسعود: THABIT» لقول «عمر وابن مسعود») — فيُثبَت ذاك وحده في صفحتها ويُعرض في التعداد.
    ⛔ لا يُقبل إلا أن تكون أعلامُ العبارة **بعضاً حقيقيّاً** من أعلام القول (لا علَماً جديداً ولا القائمةَ كلَّها)،
    وفي دعوى تعاضدٍ وحدها؛ وإلا فقائلُ القول كما كان، فلا يتغيّر بندٌ قائم."""
    from .trust import _is_corroboration
    full = qawl.get("holder") or ""
    if not _is_corroboration(claim) or qawl.get("madhhab") != "other" or not full:
        return full
    head, sep, _ = (claim.get("statement") or "").rpartition(":")
    if not sep or head.strip() == full.strip():
        return full
    mine, all_ = set(split_holder(head)), set(split_holder(full))
    return head.strip() if mine and mine < all_ else full


def _described_view(p: str) -> bool:
    """وصفُ قولٍ بمبناه («قول بناء على…»، «القول بالتوريث») بلا علَمٍ غيرِ ملتبسٍ فيه (D-209 · ‏`DESCRIBED_VIEW`)."""
    return bool(DESCRIBED_VIEW.match(p)) and not any(_is_name(t) for t in p.split()[1:])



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


# عُرفُ ابن قدامة في متن المغني (D-158): «ففيه روايتان» و«رواية» و«وعنه» بلا اسمٍ = روايةٌ عن أحمد.
# وهو عُرفُ «الشرح الكبير» كذلك بالدليل من مخزنه (76 موضعاً للفظ في ج7): «وعنه» في متن المقنع المشروح روايةٌ عن أحمد
# (ص28 · ص43 · ص160 · ص167 · ص188)، و«ففيه روايتان» بلا اسم روايتا أحمد (ص117 · ص140 · ص189 «… وهو ظاهر كلام أحمد»)،
# وصيغةُ المغني نفسُها «فروي عن أحمد فيه روايتان» (ص28)؛ وما أُسند إلى غيره يردّه `_named_other` كما في المغني
MUGHNI = ("al-mughni", "al-mughni-supp", "al-sharh-al-kabir")
RIWAYA = re.compile(r"(?<![\w])[وف]?(?:ال)?(?:روايه|روايتان|روايتين)(?![\w])|(?<![\w])[وف]عنه(?![\w])")
CLAUSE_END = re.compile(r"[.،,؛:()«»!؟]")
SENTENCE_END = re.compile(r"[.؛!؟]")
# ما بعدها موافقون في الحكم لا مَن تُسند إليه الرواية («(إحداهما) لا يتوارثان وهو قول مالك»)
AGREE = re.compile(r"(?<![\w])(?:وهو|وهذا|وهي) (?:قول|مذهب|اختيار)(?![\w])|(?<![\w])وبه قال(?![\w])")
_AHMAD = {x for v in variants("احمد") for x in v.split()}


def _named_other(text: str) -> bool:
    """في النصّ علَمٌ غيرُ أحمد، أو «عن» يتبعها غيرُ أحمد — فالروايةُ قد تُسند إليه."""
    toks = text.split()
    for i, t in enumerate(toks):
        if t == "عن" and i + 1 < len(toks) and toks[i + 1].strip("،,.:؛()«»") not in _AHMAD | {"ابي", "ابو"}:
            return True
        b = t[1:] if t[:1] in "وفبل" and len(t) > 3 and t[1:] in _NAME_TOKENS else t
        if b in _NAME_TOKENS and b not in _AHMAD:
            if b in AMBIGUOUS:
                m = re.search(rf"(?<![\w]){re.escape(t)}(?![\w])", text)
                if not (m and _cued(text, m.start(), m.end())):
                    continue
            return True
    return False


def _clause(t: str, i: int, j: int) -> str:
    """الجزءُ الذي فيه [i, j) بين فواصل الجملة، مقطوعاً عند أوّل «وهو قول…» بعده."""
    lo = max([m.end() for m in CLAUSE_END.finditer(t, 0, i)] or [0])
    m = CLAUSE_END.search(t, j)
    hi = m.start() if m else len(t)
    a = AGREE.search(t, j, hi)
    return t[lo:a.start() if a else hi]


def _riwaya(store: dict, locus: dict) -> bool:
    """قولٌ حنبليٌّ قائلُه أحمد من متن المغني (D-158): لفظُ «روايتان/رواية/وعنه» في المقتطف أو الجملة السابقة له في
    الصفحة نفسها، ولا علَمَ آخرَ في جزئه (ولا في سابقه لـ«وعنه» لأنّ ضميرها يعود على مذكور) ولا في المقتطف.
    مقاطعُ المؤلّف وحدها (‏`load_store`): متنُ المغني من مخزنه، ونصُّ «الشرح الكبير» من مخزنه المستقلّ (عُرفُه عُرفُ
    المغني، انظر `MUGHNI`) — لا قسمُ الشرح المحفوظ `other_work` في مخزن المغني؛ ولا «بداية المجتهد»."""
    s = _src(locus)
    if s not in MUGHNI:
        return False
    t = _page(store, s, locus["page"])
    n = normalize(locus["excerpt"])
    for m in re.finditer(re.escape(n), t):
        cut = AGREE.search(n)
        if _named_other(n[:cut.start()] if cut else n):
            continue
        ends = [x.end() for x in SENTENCE_END.finditer(t, 0, m.start())]
        lo = ends[-2] if len(ends) >= 2 else 0
        lo = max(lo, m.start() - 400)
        for r in RIWAYA.finditer(t, lo, m.end()):
            part = _clause(t, r.start(), r.end())
            if _named_other(part):
                continue
            if r.group().lstrip("وف").startswith("عنه"):
                plo = max([x.end() for x in CLAUSE_END.finditer(t, 0, r.start())] or [0])
                prev = t[max([x.end() for x in CLAUSE_END.finditer(t, 0, max(plo - 1, 0))] or [0]):plo]
                if _named_other(prev):
                    continue
            return True
    return False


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
    from .extract import TAQRIR_HOLDER, is_taqrir_holder
    from .trust import _is_corroboration
    out = []
    for k, q in _active_attributions(c, pack):
        loci = [c.entities[li] for li in k["locus_ids"] if li in c.entities]
        # عُرفُ التقرير (D-209): يُثبته كتابُ مذهبه نفسُه — وكان يمرّ صامتاً في أيّ كتاب (‏«المؤلّف» يطابق `AUTHOR`).
        # ودعوى التعاضد على قول تقريرٍ تشهد بالمذهب والحكم لا بلفظ القائل (‏`corroborate`: «صاحبُه نفسُه إن كان other»
        # وحده)، فلا يُطلب فيها قائلُ التقرير
        if is_taqrir_holder(q.get("holder")):
            if _is_corroboration(k) or taqrir_attested(c, q, loci):
                continue
            L = loci[0] if loci else {}
            out.append({"claim": k["id"], "qawl": q["id"], "masala": q["masala_id"], "holder": q.get("holder"),
                        "madhhab": q.get("madhhab"), "hukm": q["ruling"]["hukm"], "trust": q.get("trust"),
                        "source": L.get("source_id"), "page": L.get("page"), "excerpt": L.get("excerpt"),
                        "missing": [TAQRIR_HOLDER], "weak": [], "ocr": [], "adjacent_only": [], "taqrir": True})
            continue
        # D-209: ودعوى التعاضد في كتابٍ **في مذهب القول نفسه** تشهد بالمذهب والحكم لا بلفظ القائل (‏`corroborate` يطلب
        # صاحبَه نفسَه في `other` وحده): «أبو حنيفة وأصحابه» من المغني يعضده التبيينُ بـ«وبه أخذ أصحابنا» (جسرُ D-217)
        if attribution_basis(c, k["id"]) is not None:
            continue
        who = corroboration_holder(k, q)    # P-013: دعوى التعاضد بالقائل المشترك يُثبَت فيها ذاك وحده
        names = split_holder(who)
        if not names:
            continue
        # عُرفُ «الاختيارات» (D-207): قولُ صاحب الكتاب بمعرّفه من مواضعه — يُثبته الكتابُ نفسُه
        if q.get("alim_id") and loci and all(BOOK_SUBJECT.get(L.get("source_id")) == q["alim_id"] for L in loci):
            continue
        missing, weak, adjacent, ocr = [], [], [], []
        rank = {"ok": 0, "adjacent": 1, "ocr": 2, "weak": 3, None: 4}
        for n in names:
            best = None
            for L in loci:
                s, p = _src(L), L["page"]
                here = attest(n, _page(store, s, p))
                # ومؤلّفُ الكتاب باسمه في السجلّ يُثبته كتابُه (D-209 · ‏`author_forms`)
                if here == "ok" or (n == "الخرقي" and _matn(store, L)) or (
                        q.get("madhhab") == "hanbali" and normalize(n) == "احمد" and _riwaya(store, L)) or (
                        n in author_forms(_source(c, L.get("source_id")))):
                    best = "ok"
                    break
                near = attest(n, _pages(store, s, p), fuzzy=False)
                got = "adjacent" if near == "ok" else (here or near)
                if rank[got] < rank[best]:
                    best = got
            {None: missing, "weak": weak, "adjacent": adjacent, "ocr": ocr}.get(best, []).append(n)
        if (missing or weak or ocr) and not ikhtiyar_voice_attested(store, q, loci):   # D-215
            L = loci[0] if loci else {}
            out.append({"claim": k["id"], "qawl": q["id"], "masala": q["masala_id"], "holder": who,
                        "madhhab": q.get("madhhab"), "hukm": q["ruling"]["hukm"], "trust": q.get("trust"),
                        "source": L.get("source_id"), "page": L.get("page"), "excerpt": L.get("excerpt"),
                        "missing": missing, "weak": weak, "ocr": ocr, "adjacent_only": adjacent})
    return out


# D-215 · صوتا كتاب الاختيار (‏`extract.IKHTIYAR_BOOKS`): قائلاه الثابتان لا يردان في الصفحة بلفظهما («ابن القيّم (زاد المعاد)»):
# - صوتُ المؤلّف بمعرّفه من مواضع كتابه يُثبته الكتابُ نفسُه — كالمؤلّف في «ولنا» (‏`AUTHOR`) وصاحبِ «الاختيارات» (‏`BOOK_SUBJECT`)؛
# - وصوتُ شيخه يُثبته لقبُه أو اسمُه في صفحة موضعه أو المجاورة («قاله شيخنا» · «شيخ الإسلام» · «ابن تيمية»)، وإلا عُلّم غائباً.
#   ⛔ لا «أبو العباس» وحدها (كنيةُ ابن سُريجٍ أيضاً) ولا «الشيخ» وحدها (الموفّقُ في عُرف الحنابلة).
SHAYKH_PAGE_FORMS = ("شيخنا", "شيخ الاسلام", "ابن تيميه")


def ikhtiyar_voice_attested(store: dict, q: dict, loci: list[dict]) -> bool:
    """قولٌ قائلُه صوتٌ ثابتٌ لكتاب الاختيار الذي فيه كلُّ مواضعه، بمعرّف عالِمه — والشيخُ بلقبه في صفحته (D-215)."""
    from .extract import IKHTIYAR_VOICES
    if not loci or not q.get("alim_id"):
        return False
    for L in loci:
        v = next((v for v in (IKHTIYAR_VOICES.get(L.get("source_id")) or {}).values()
                  if v.holder == q.get("holder") and v.alim == q["alim_id"]), None)
        if v is None:
            return False
        if v.role == "shaykh" and not any(attest(f, _pages(store, _src(L), L["page"]), fuzzy=False) == "ok"
                                          for f in SHAYKH_PAGE_FORMS):
            return False
    return True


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
        src = (h["source"] or "").split(":", 1)[-1]
        if h.get("taqrir"):
            # D-209: لا يتوقّف على نصّ الصفحة — الكتابُ نفسُه ليس كتاباً في مذهب القول؛ ولا يُعفى بسطر عطب قراءة
            out.append(f"{h['qawl']}: قائلُ التقرير «{h['holder']}» ({h['madhhab']}) في غير كتاب مذهبه "
                       f"({h['source']}) — يُثبته كتابُ المذهب نفسُه وحده ({h['claim']}) — ‏`recast requeue` (D-202 · D-209)")
            continue
        if h["source"] and src not in SOURCES and (STORE / f"{src}.jsonl").exists():
            # ⛔ مصدرٌ له مخزنٌ لا يقرؤه الحارس لا يُتخطّى صامتاً — كذا مرّت دعاوى «الشرح الكبير» كلُّها قبل إدخاله `SOURCES`
            out.append(f"{h['qawl']}: مصدرُ الموضع {h['source']} ليس في `lint_claims.SOURCES` فلا يُفحص قائلُه "
                       f"({h['claim']}) — D-134")
            continue
        if h["source"] and not _pages(store, src, h["page"]).strip():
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
        if not kind or valued(c, mid):   # P-012: جوابُه قيمةٌ في `ruling.value` لا نعم/لا — فليس غيرَ ثنائيٍّ بحكمٍ ثنائيّ
            continue
        hs = sorted({q["ruling"]["hukm"] for q in qs})
        tier = "primary" if kind == "wh" and set(hs) & BINARY_HUKMS else ("hukm" if kind == "hukm" else "secondary")
        out.append({"masala": mid, "question": qt, "kind": kind, "tier": tier, "hukms": hs,
                    "tags": list(m.get("tags") or []),
                    "aqwal": [{"qawl": q["id"], "holder": q.get("holder"), "hukm": q["ruling"]["hukm"],
                               "conditions": q["ruling"]["conditions"], "trust": q.get("trust")} for q in qs]})
    return out


# ═══════════════════ D-137: ثلاثةُ كواشف بعد الورقة البصرية الثالثة (المعيار: qa/audits/D137_criterion.md) ═══════════════════


def _live_by_masala(c: Corpus, pack: str | None) -> dict[str, list[tuple[dict, dict]]]:
    """المسألة ← [(الدعوى النشطة، قولها)] في المسائل غير المتقاعدة."""
    by: dict[str, list[tuple[dict, dict]]] = {}
    for k, q in _active_attributions(c, pack):
        if (c.entities.get(q["masala_id"]) or {}).get("status") == "retired":
            continue
        by.setdefault(q["masala_id"], []).append((k, q))
    return by


def _questions(c: Corpus) -> dict[str, str]:
    return {t["key"]: t["body"] for t in c.of("Text") if t.get("lang") == "ar"}


# ─────────────────────────────── ٤. صنفُ الرمز ≠ صنفُ السؤال ───────────────────────────────


def _hukms() -> set[str]:
    from .extract import HUKMS
    return set(HUKMS)


# الأصنافُ بأفعالها (بعد التطبيع بالحرف) ورموزِها المسموحة — كلُّ رمزٍ من `extract.HUKMS` (اختبار)، لا رمزَ مخترَع.
# «يحق» خارج الجدول قصداً (المعيار §٤)؛ و«يثبت» دخل صنفَ الثبوت بنقضٍ صريحٍ في D-140 (‏`qa/audits/D140_criterion.md` (ب)).
VERB_CLASSES: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "mani": (frozenset({"يمنع", "تمنع", "يحجب", "تحجب", "يحجبون", "يسقط", "تسقط", "يسقطون", "يبطل", "تبطل"}),
             frozenset({"THABIT", "MUNTAFI", "MANI"})),
    "jawaz": (frozenset({"يجوز", "تجوز", "يصح", "تصح", "يحل", "تحل"}),
              frozenset({"JAIZ", "LA_YAJUZ", "SAHIH", "BATIL", "FASID", "MUBAH", "HARAM", "MAKRUH", "MANDUB", "WAJIB"})),
    "irth": (frozenset({"يرث", "ترث", "يرثون", "يرثان", "يورث", "تورث", "يتوارث", "يتوارثان", "يعصب", "تعصب", "يعصبهن",
                        "يعصبون", "يستحق", "تستحق", "يستحقون"}),
             frozenset({"THABIT", "MUNTAFI"})),
    # D-140 (ب): أفعالُ الثبوت والاستحقاق — جرُّ الولاء، الاختصاص، الملك، الثبوت، لحوقُ النسب، أخذُ النصيب وحيازتُه، انتقالُ الحقّ
    "thubut": (frozenset({"يجر", "تجر", "يجرون", "يختص", "تختص", "يختصون", "يملك", "تملك", "يملكون", "يثبت", "تثبت",
                          "يلحق", "تلحق", "ياخذ", "تاخذ", "ياخذون", "يحوز", "تحوز", "ينتقل", "تنتقل"}),
               frozenset({"THABIT", "MUNTAFI"})),
}
CLASS_AR = {"mani": "مانع (يمنع/يحجب/يسقط/يبطل)", "jawaz": "جواز/صحّة (يجوز/يصحّ)", "irth": "إرث (يرث/يعصّب/يستحقّ)",
            "thubut": "ثبوت/استحقاق (يجرّ/يختصّ/يملك/يثبت)"}
# D-140 (أ): رمزان يصفان علاقةً (سبب/شرط) لا جواباً بنعم/لا — لا يُجيبان أيَّ سؤال «هل» أيّاً كان صنفُه
NEVER_HAL = frozenset({"SABAB", "SHART"})
# D-140 (ج): MANI جوابُ «يمنع/يحجب/يسقط» وحدها («يبطل» في صنف المانع لكن بثابت/منتفٍ)
MANI_VERBS = frozenset({"يمنع", "تمنع", "يحجب", "تحجب", "يحجبون", "يسقط", "تسقط", "يسقطون"})
_HAL_VERB = re.compile(r"(?:^|[\s،,؛:(])[وف]?هل\s+([^\s،,؛:؟?()]+)")


def question_class(question: str) -> tuple[str | None, str]:
    """(الصنف أو None، الفعل) — الفعلُ أوّلُ لفظٍ بعد أوّل «هل»، و«<بلا هل>» إن لم توجد."""
    m = _HAL_VERB.search(normalize(question or ""))
    if not m:
        return None, "<بلا هل>"
    verb = m.group(1)
    for cls, (verbs, _allowed) in VERB_CLASSES.items():
        if verb in verbs:
            return cls, verb
    return None, verb


def allowed_hukms(cls: str, verb: str) -> frozenset[str]:
    """الرموزُ المسموحة لفعلٍ مصنَّف: رموزُ صنفه، وMANI لأفعال المنع وحدها (D-140 (ج))."""
    allowed = VERB_CLASSES[cls][1]
    return allowed if verb in MANI_VERBS else allowed - {"MANI"}


def _has_hal(question: str) -> bool:
    n = normalize(question or "")
    return bool(HAL.search(n)) or n.startswith("هل")


def hukm_class(c: Corpus, pack: str | None = None) -> dict:
    """كلُّ قولٍ حيٍّ رمزُه لا يُجيب سؤالَه: (‏`forbidden`، D-140) SABAB/SHART في أيّ سؤال «هل»، وMANI في سؤال «هل» فعلُه
    ليس من أفعال المنع — بلا شرط صنف؛ أو (‏`class`، D-137) رمزٌ خارج صنف فعلٍ مصنَّف. مع إحصاء الأسئلة."""
    ar = _questions(c)
    hits, census = [], {"classified": {}, "unclassified": {}, "sabab_shart_no_hal": 0}
    for mid, rows in sorted(_live_by_masala(c, pack).items()):
        qt = ar.get((c.entities.get(mid) or {}).get("question_key", ""), "")
        cls, verb = question_class(qt)
        bucket = census["classified"] if cls else census["unclassified"]
        bucket[verb] = bucket.get(verb, 0) + 1
        hal = bool(cls) or _has_hal(qt)   # فعلٌ مصنَّف يقتضي «هل» ولو سبقتها «:» أو «(»
        allowed = allowed_hukms(cls, verb) if cls else None
        for k, q in rows:
            h = q["ruling"]["hukm"]
            if not hal:
                census["sabab_shart_no_hal"] += h in NEVER_HAL
                continue
            if h in NEVER_HAL or (h == "MANI" and verb not in MANI_VERBS):
                rule = "forbidden"
            elif cls and h not in allowed:
                rule = "class"
            else:
                continue
            L0 = c.entities.get(k["locus_ids"][0]) if k.get("locus_ids") else {}
            hits.append({"claim": k["id"], "qawl": q["id"], "masala": mid, "question": qt, "verb": verb, "class": cls,
                         "rule": rule, "allowed": sorted(allowed) if allowed else [],
                         "holder": q.get("holder"), "hukm": h, "trust": q.get("trust"),
                         "page": (L0 or {}).get("page"), "excerpt": claim_excerpt(c, k)})
    return {"hits": hits, "census": census}


HUKM_CLASS_EXEMPT = ROOT / "qa" / "lint" / "hukm_class_exempt.jsonl"


def _claim_exemptions(path: Path) -> set[str]:
    """الدعاوى المعفاة باليد بسببٍ مكتوب (`{claim, why}` في كلّ سطر) — ولا إعفاءَ بلا سبب."""
    if not path.exists():
        return set()
    out = set()
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            if str(r.get("why") or "").strip():
                out.add(r["claim"])
    return out


def hukm_class_guard(c: Corpus, exempt: set[str] | None = None) -> list[str]:
    """حارسُ البناء (D-137 §١): لا يُشحن قولٌ رمزُه من غير صنف فعل سؤاله («هل يمنع…؟» برمز JAIZ يُقرأ «نعم يمنع»
    وهو يريد «يجوز أن يرث»). يُربط في `pack.build` لغير dev ككلّ حارس:
    ‏`from .lint_claims import hukm_class_guard; errs += hukm_class_guard(c)` — ولا يُربط هنا.
    الإعفاءُ بالدعوى وسببها في `qa/lint/hukm_class_exempt.jsonl`."""
    exempt = _claim_exemptions(HUKM_CLASS_EXEMPT) if exempt is None else exempt

    def held(mid: str) -> bool:   # مسألةٌ محجوبة (‏`value_question:held` · `camp_lost:held`) لا تُشحن أصلاً
        return any(str(t).endswith(":held") for t in (c.entities.get(mid) or {}).get("tags") or [])
    def line(h: dict) -> str:
        if h["rule"] == "forbidden":   # D-140: لا صنفَ يُذكر — الرمزُ لا يُجيب «هل» هنا أصلاً
            return (f"{h['qawl']}: الرمز {h['hukm']} لا يُجيب سؤالَ «هل {h['verb']}…» (لا نعم ولا لا) ({h['claim']}) — "
                    f"‏`curate reframe` بثابت/منتفٍ (D-140)")
        return (f"{h['qawl']}: الرمز {h['hukm']} من غير صنف سؤاله «هل {h['verb']}…» ({CLASS_AR[h['class']]}: "
                f"{'/'.join(h['allowed'])}) ({h['claim']}) — ‏`recast requeue` أو `curate reframe` (D-137)")
    return [line(h) for h in hukm_class(c)["hits"] if h["claim"] not in exempt and not held(h["masala"])]


# ─────────────────────────────── ٥. وصفٌ بلا سند ───────────────────────────────

# صنفُ الوصف: (لفظُه في القيد، سندُه المقبول في النافذة) — مطبَّعان (المعيار §٥)
_B, _E = r"(?<!\S)", r"(?!\S)"
QUAL_KINDS: dict[str, tuple[re.Pattern, re.Pattern]] = {
    "mashhur": (re.compile(r"مشهور"), re.compile(r"مشهور|اشهر|اظهر")),
    "sahih": (re.compile(rf"صحيح|{_B}اصح{_E}"), re.compile(r"صحيح|اصح|يصح")),
    "zahir": (re.compile(r"ظاهر|اظهر"), re.compile(r"ظاهر|اظهر")),
    "mansus": (re.compile(rf"منصوص|{_B}نص{_E}"), re.compile(rf"منصوص|{_B}[وف]?نص(?:ه|\s+عليه)?{_E}")),
    "riwaya": (re.compile(r"روايه|روايت"),
               re.compile(rf"روايه|روايت|{_B}(?:احداهما|والاخري|الاخري|[وف]?عنه|[وف]?نقل|نقله|[وف]?حكي|حكاه|[وف]?روي){_E}")),
    "qadim": (re.compile(rf"{_B}(?:القديم|الجديد){_E}"), re.compile(r"القديم|الجديد")),
    "ihtimal": (re.compile(r"احتمال|يحتمل"), re.compile(r"احتمال|يحتمل")),
    "wajh": (re.compile(rf"{_B}(?:وجه|الوجه|الوجهين|وجهين|وجهان|الوجهان){_E}"),
             re.compile(rf"{_B}[وف]?(?:وجه|الوجه|الوجهين|وجهين|وجهان|الوجهان){_E}")),
    "qawl": (re.compile(rf"{_B}(?:قوليه|قولي|القولين|قولين|قوله){_E}"),
             re.compile(rf"{_B}[وف]?(?:قولي|قوليه|قوله|قولان|القولين|القولان|القول){_E}")),
    "shadh": (re.compile(r"شاذ|شذ"), re.compile(r"شذ|شاذ")),
    "ijma": (re.compile(r"اجماع|اجمع|لا نعلم فيه خلاف"), re.compile(r"اجمع|اجماع|مجمع|لا نعلم|لا اعلم|خلاف|اتفق")),
}
RANK_KINDS = {"riwaya": ("riwaya",), "qawl": ("qawl",), "wajh": ("wajh",), "mashhur": ("mashhur",),
              "mutamad": ("sahih", "mashhur", "zahir")}
STARTERS = {"وقال", "قال", "فقال", "وعن", "وروي", "ونقل", "وحكي", "وذهب", "فصل", "مساله", "ولنا", "وهذا", "وهو", "وهي", "وهذه"}
BEFORE, AFTER = 12, 6
_ORD = re.compile(r"[(]\s*(احداهما|الثانيه|الاولي|والثانيه)\s*[)]")


def qualifiers(q: dict) -> list[tuple[str, str, list[str]]]:
    """[(المصدر، نصّ القيد، أصنافه)] — المصدر: paren | tail | rank. القيدُ بلا صنفٍ وصفيٍّ يُعاد بأصنافٍ فارغة."""
    h = normalize(q.get("holder") or "")
    out = []
    for inner in re.findall(r"\(([^)]*)\)", h):
        out.append(("paren", inner, [k for k, (pat, _) in QUAL_KINDS.items() if pat.search(inner)]))
    bare = re.sub(r"\([^)]*\)", " ", h)
    for m in re.finditer(r"(?<!\S)في\s+[^،,()]+", bare):
        tail = m.group(0)
        out.append(("tail", tail, [k for k, (pat, _) in QUAL_KINDS.items() if pat.search(tail)]))
    r = q.get("rank_in_madhhab") or "unknown"
    if r != "unknown":
        out.append(("rank", r, list(RANK_KINDS.get(r, ()))))
    return out


def _boundary_after(t: str) -> bool:
    return t in {"،", ",", "(", ")"} or t.endswith((".", "؛", "؟", "،"))


def _window(text: str, n: str) -> list[tuple[int, int]]:
    """[(بدء، نهاية)] بفهارس كلمات النصّ لكلّ موضعٍ للمقتطف: جملتُه (المعيار §٥)."""
    toks = text.split()
    starts = [0]
    for t in toks[:-1]:
        starts.append(starts[-1] + len(t) + 1)
    out = []
    for m in re.finditer(re.escape(n), text):
        a = len(text[:m.start()].split()) if text[:m.start()].strip() else 0
        if m.start() and text[m.start() - 1] != " ":
            a -= 1          # المقتطفُ يبدأ وسطَ كلمة
        b = len(text[:m.end()].split())
        lo = a
        for i in range(a - 1, max(-1, a - 1 - BEFORE), -1):
            t = toks[i]
            if t in STARTERS:
                lo = i
                break
            if _boundary_after(t):
                break
            lo = i
        hi = b
        for i in range(b, min(len(toks), b + AFTER)):
            t = toks[i]
            if t in STARTERS or t in {"،", ",", "(", ")"}:
                break
            hi = i + 1
            if _boundary_after(t):
                break
        out.append((max(0, lo), hi))
    return out


def _own(holder: str, following: str) -> bool:
    """هل ما يلي «عن» من أعلام القائل؟"""
    names = split_holder(holder) or [normalize(holder)]
    return any(attest(n, following, fuzzy=False) in ("ok", "weak") for n in names if n)


def _supported(kind: str, toks: list[str], lo: int, hi: int, holder: str) -> bool:
    """هل في النافذة سندٌ لهذا الصنف لا يصف علَماً آخر («المشهور عن علي»)؟"""
    ev = QUAL_KINDS[kind][1]
    if kind == "riwaya":
        # تعديل 2 بعد التشغيل: «وعن أحمد ما يدلّ…» و«وعن ابن مسعود أيضاً…» اصطلاحُ المغني للرواية الأخرى — بعلَم القائل نفسه
        for j in range(lo, hi):
            if toks[j] in {"وعن", "فعن"} and _own(holder, " ".join(toks[j + 1:j + 5])):
                return True
    for j in range(lo, hi):
        if not (ev.search(toks[j]) or (j + 1 < hi and ev.search(f"{toks[j]} {toks[j + 1]}")
                                       and not ev.search(toks[j + 1]))):
            continue
        nxt = toks[j + 1:j + 3]
        if "عن" in nxt:
            at = j + 1 + nxt.index("عن") + 1
            if not _own(holder, " ".join(toks[at:at + 4])):
                continue   # «وهذا المشهور عن علي» يصف علياً لا القائل
        return True
    return False


QUALIFIER_EXEMPT = ROOT / "qa" / "lint" / "qualifier_exempt.jsonl"


def unsupported_qualifiers(c: Corpus, store: dict, pack: str | None = None, exempt: set[str] | None = None) -> dict:
    """كلُّ قيدٍ وصفيٍّ في القائل أو رتبةٍ في المذهب لا يرد سندُه في جملة المقتطف نفسها.
    الدعوى المصنَّفةُ كاذبةً باليد (سندُها خارج الجملة ولا يقطع المعنى) تُعفى بسببها في `qa/lint/qualifier_exempt.jsonl`
    وتُعدّ في `census.exempt` — فلا يُوسَّع الحدّ فيعمى عن «وهذا المشهور عن علي» (D-137)."""
    exempt = _claim_exemptions(QUALIFIER_EXEMPT) if exempt is None else exempt
    hits, census = [], {"descriptive": 0, "non_descriptive": 0, "unlocated": [], "exempt": 0, "by_source": {}}
    for k, q in _active_attributions(c, pack):
        if (c.entities.get(q["masala_id"]) or {}).get("status") == "retired":
            continue
        quals = qualifiers(q)
        if not quals:
            continue
        loci = [c.entities[li] for li in k["locus_ids"] if li in c.entities]
        texts = []
        for L in loci:
            s, p = _src(L), L["page"]
            t = _ORD.sub(r"\1", _page(store, s, p - 1)[-600:] + " " + _page(store, s, p) + " " + _page(store, s, p + 1))
            texts.append((L, t, _ORD.sub(r"\1", normalize(L["excerpt"]))))   # «( احداهما )» تُنزع أقواسُها في الطرفين
        for src, qual, kinds in quals:
            if not kinds:
                census["non_descriptive"] += 1
                continue
            census["descriptive"] += 1
            census["by_source"][src] = census["by_source"].get(src, 0) + 1
            located, missing = False, set(kinds)
            for L, t, n in texts:
                wins = _window(t, n) if n else []
                if not wins:
                    continue
                located = True
                toks = t.split()
                for kind in list(missing):
                    if any(_supported(kind, toks, lo, hi, q.get("holder") or "") for lo, hi in wins):
                        missing.discard(kind)
            if not located:
                census["unlocated"].append(k["id"])
                continue
            if missing and k["id"] in exempt:
                census["exempt"] += 1
                continue
            if missing:
                L, t, n = texts[0]
                w = _window(t, n)
                lo, hi = w[0]
                hits.append({"claim": k["id"], "qawl": q["id"], "masala": q["masala_id"], "holder": q.get("holder"),
                             "rank": q.get("rank_in_madhhab"), "hukm": q["ruling"]["hukm"], "trust": q.get("trust"),
                             "source_kind": src, "qualifier": qual, "missing": sorted(missing),
                             "page": L["page"], "excerpt": L["excerpt"], "window": " ".join(t.split()[lo:hi])})
    return {"hits": hits, "census": census}


# ─────────────────────────────── ٦. تناقضُ الاستثناء ───────────────────────────────

EXC_WORD = re.compile(r"(?<!\S)[وف]?(?:الا|غير|سوي)(?!\S)")
EXC_PREFIX = re.compile(r"^(?:ما حكي عن|ما روي عن|ماروي عن|ماحكي عن|روايه شذت عن|روايه شاذه عن|علي قول|قول)\s+")
EXC_SKIP = {"ان", "انه", "انهم", "اذا", "في", "من", "ما"}
EXC_STOP = {"فانه", "فانهم", "فانهما", "قال", "فقال", "انه", "انهم", "ان", "في", "،", ","}


def _excepted(text: str, start_only: bool = False) -> list[tuple[int, str]]:
    """[(موضع الأداة بالكلمات، X)] لكلّ «إلا/غير/سوى X» بعلَمٍ بعدها (المعيار §٦)."""
    toks = text.split()
    out = []
    for i, t in enumerate(toks):
        if start_only and i:
            break
        if not EXC_WORD.fullmatch(t):
            continue
        if t.endswith("غير") and i and toks[i - 1] == "من":
            continue
        rest = toks[i + 1:]
        if not rest:
            continue
        if rest[0] in EXC_SKIP and not (rest[0] in {"ما"} and len(rest) > 1 and rest[1] in {"حكي", "روي"}):
            continue
        if rest[0].startswith("ب") and rest[0] not in _NAME_TOKENS and len(rest[0]) > 1 and not rest[0].startswith("بن"):
            continue   # «إلا بقرابةٍ واحدة» حصرٌ لا علَم
        s = EXC_PREFIX.sub("", " ".join(rest[:12]))
        x = []
        for w in s.split():
            if w in EXC_STOP:
                break
            end = w.endswith((".", "،", "؛", ":", ","))
            x.append(w.rstrip(".،؛:,"))
            if end or len(x) >= 6:
                break
        if x:
            out.append((i, " ".join(x)))
    return out


def _holder_wo_exception(h: str) -> str:
    """القائلُ بلا ذيل استثنائه: «الجميع إلا الثوري» ⇐ «الجميع» (المستثنى ليس قائلاً بقوله)."""
    return EXC_WORD.split(normalize(h or ""), maxsplit=1)[0]


def _holds(x: str, holder: str) -> bool:
    names = split_holder(x)
    hh = _holder_wo_exception(holder)
    return bool(names) and any(attest(n, hh, fuzzy=False) in ("ok", "weak") for n in names)


def exception_conflicts(c: Corpus, store: dict, pack: str | None = None) -> list[dict]:
    """(أ) «إلا X» في القائل أو المقتطف وX قائلٌ بالرمز نفسه؛ (ب) مقتطفٌ يبدأ «إلا فلان» برمز المستثنى منه."""
    out, seen = [], set()
    for mid, rows in sorted(_live_by_masala(c, pack).items()):
        for k, q in rows:
            h = q["ruling"]["hukm"]
            L0 = c.entities.get(k["locus_ids"][0]) if k.get("locus_ids") else None
            if not L0:
                continue
            n = normalize(claim_excerpt(c, k))   # زوجُ الحدّ: الجملةُ بشطريها لا أوّلُها وحده
            # (أ)
            for where, text in (("holder", normalize(q.get("holder") or "")), ("excerpt", n)):
                for i, x in _excepted(text):
                    if where == "excerpt" and i == 0:
                        continue   # يبدأ به: شأنُ (ب)
                    if _holds(x, q.get("holder") or ""):
                        continue   # المستثنى هو القائلُ نفسُه
                    for k2, q2 in rows:
                        if q2["id"] == q["id"] or q2["ruling"]["hukm"] != h or not _holds(x, q2.get("holder") or ""):
                            continue
                        key = ("a", q["id"], q2["id"])
                        if key in seen:
                            continue
                        seen.add(key)
                        out.append({"rule": "a", "claim": k["id"], "qawl": q["id"], "masala": mid,
                                    "holder": q.get("holder"), "hukm": h, "where": where, "excepted": x,
                                    "other_claim": k2["id"], "other_qawl": q2["id"], "other_holder": q2.get("holder"),
                                    "other_hukm": q2["ruling"]["hukm"], "suspect": q2["id"],
                                    "page": L0["page"], "excerpt": L0["excerpt"], "strength": "strong"})
            # (ب)
            if not _excepted(n, start_only=True):
                continue
            s, p = _src(L0), L0["page"]
            text = _page(store, s, p - 1)[-600:] + " " + _page(store, s, p) + " " + _page(store, s, p + 1)
            pos = text.find(n)
            head = " ".join(n.split()[:4])
            anchored = []
            for k2, q2 in rows:
                if q2["id"] == q["id"]:
                    continue
                for li in k2["locus_ids"]:
                    L2 = c.entities.get(li)
                    if not L2 or _src(L2) != s:
                        continue
                    n2 = normalize(L2["excerpt"])
                    if li in k["locus_ids"] or n2 == n:
                        continue   # تعديل 1 بعد التشغيل: المقتطفُ نفسُه شاهدٌ لقائلَين معاً — شريكٌ في الاستثناء لا مستثنى منه
                    if head and head in n2:
                        anchored.append((k2, q2))
                        break
                    j = text.find(n2) if n2 else -1
                    if pos >= 0 and j >= 0 and j + len(n2) <= pos and pos - (j + len(n2)) <= 300:
                        anchored.append((k2, q2))
                        break
            others = [(k2, q2) for k2, q2 in rows if q2["id"] != q["id"]]
            if anchored:
                same = [(k2, q2) for k2, q2 in anchored if q2["ruling"]["hukm"] == h]
                strength = "strong"
            else:
                same = others if others and all(q2["ruling"]["hukm"] == h for _, q2 in others) else []
                strength = "weak"
            for k2, q2 in same:
                key = ("b", q["id"], q2["id"])
                if key in seen:
                    continue
                seen.add(key)
                out.append({"rule": "b", "claim": k["id"], "qawl": q["id"], "masala": mid, "holder": q.get("holder"),
                            "hukm": h, "where": "excerpt", "excepted": _excepted(n, True)[0][1],
                            "other_claim": k2["id"], "other_qawl": q2["id"], "other_holder": q2.get("holder"),
                            "other_hukm": q2["ruling"]["hukm"], "suspect": q["id"],
                            "page": L0["page"], "excerpt": L0["excerpt"], "strength": strength})
    return out


# ═══════════════════ D-139: الحكمُ المفصَّل بلا قيدِ تفصيله (المعيار: qa/audits/D139_criterion.md) ═══════════════════

SPLIT_BEFORE, SPLIT_AFTER, SPLIT_GAP = 8, 12, 25
_HARD_END = (".", "؛", "؟")
_IN_HEAD = {"ان", "فان", "وان"}
_IN_HEAD_NEXT = {"كان", "كانت", "لم", "يكن", "تكن"}
_IDHA = {"اذا", "فاذا", "متي"}
_SECOND = {"وان", "فان", "واذا", "فاذا"}
_OTHERWISE = {"والا", "فالا"}
_LAM_HEAD = {"ان", "فان", "اذا", "فاذا"}
_GHAYR = {"بغير", "بلا"}
_HAL1 = {"حال", "حاله"}
_HAL2 = {"وحال", "وحاله"}
SPLIT_STOP = {"كان", "كانت", "يكن", "تكن", "لم", "لا", "الي", "علي", "في", "من", "عن", "له", "لها", "لهم", "ذلك", "هذا",
              "هذه", "فيه", "به", "منه", "ما", "مع", "قد", "هو", "هي"}
_PREFIXES = ("وال", "بال", "فال", "لل", "ال", "و", "ف", "ب", "ل", "ك")


def _bare(tok: str) -> str:
    """اللفظُ بلا علامات الترقيم وبلا سوابقه (المعيار §٧: و، ف، ب، ل، ك، ال، وال، بال، فال، لل)."""
    t = tok.strip("،,.:؛؟()«»\"'")
    for p in _PREFIXES:
        if t.startswith(p) and len(t) - len(p) >= 3:
            return t[len(p):]
    return t


def _vocab(toks: list[str]) -> set[str]:
    out = set()
    for t in toks:
        w = t.strip("،,.:؛؟()«»\"'")
        if not w or w in SPLIT_STOP:
            continue
        b = _bare(w)
        if len(b) >= 3 and b not in SPLIT_STOP:
            out.add(b)
    return out


def _shares(a: set[str], b: set[str]) -> bool:
    """لفظان متساويان بعد نزع السوابق، أو أحدُهما بادئةُ الآخر بأربعة أحرفٍ فأكثر."""
    for x in a:
        for y in b:
            if x == y or (min(len(x), len(y)) >= 4 and (x.startswith(y) or y.startswith(x))):
                return True
    return False


def split_markers(toks: list[str]) -> list[dict]:
    """[{kind, lo, hi, vocab, a, b}] لكلّ علامة تفصيلٍ في الكلمات (مطبَّعة) — lo/hi مدى الفرعين بالكلمات (المعيار §٧)،
    وa/b ألفاظُ رأسَي الفرعين كلٌّ وحده (‏b فارغٌ في «وإلا»: فرعُه الثاني نفيُ الأوّل) — تقرؤهما قاعدةُ قيمة الجواب (D-169)."""
    w = [t.strip("،,:()«»") for t in toks]
    out = []

    def head_vocab(i: int, skip: int = 1) -> list[str]:
        return toks[i + skip:i + skip + 4]

    for i, t in enumerate(w):
        nxt = w[i + 1] if i + 1 < len(w) else ""
        # shart / shart_lam: الفرعُ الأوّل
        first = (t in _IN_HEAD and nxt in _IN_HEAD_NEXT) or t in _IDHA
        lam_first = t in _LAM_HEAD
        if first or lam_first:
            for j in range(i + 2, min(len(w), i + 2 + SPLIT_GAP)):
                if w[j - 1].endswith(_HARD_END) or toks[j - 1].endswith(_HARD_END):
                    break
                u, un = w[j], (w[j + 1] if j + 1 < len(w) else "")
                if lam_first and u in {"وان", "فان", "واذا"} and un == "لم":
                    out.append({"kind": "shart_lam", "lo": i, "hi": j + 1,
                                "vocab": head_vocab(i) + head_vocab(j, 2), "a": head_vocab(i), "b": head_vocab(j, 2)})
                    break
                if first and (u in _SECOND or u in _OTHERWISE):
                    b_ = [] if u in _OTHERWISE else head_vocab(j)
                    out.append({"kind": "shart", "lo": i, "hi": j, "vocab": head_vocab(i) + b_,
                                "a": head_vocab(i), "b": b_})
                    break
        # bi_ghayr: «بـX» أو X … «بغير/بلا/من غير X»
        g = None
        if t in _GHAYR and nxt:
            g = (i, i + 1)
        elif t == "غير" and i and w[i - 1] == "من" and nxt:
            g = (i - 1, i + 1)
        if g:
            x = _bare(w[g[1]])
            if len(x) >= 3 and x not in SPLIT_STOP:
                for j in range(max(0, g[0] - SPLIT_GAP), g[0]):
                    if _bare(w[j]) == x and not (j and w[j - 1] in _GHAYR):
                        out.append({"kind": "bi_ghayr", "lo": j, "hi": g[1], "vocab": [x], "a": [x], "b": [x]})
                        break
        # hal: «في حال/حاله/حال» … «وفي حال/وحال»
        if t in _HAL1:
            for j in range(i + 1, min(len(w), i + 1 + SPLIT_GAP)):
                if (w[j] in _HAL2) or (w[j] in {"وفي", "وفى"} and j + 1 < len(w) and w[j + 1] in _HAL1):
                    k = j + (1 if w[j] in {"وفي", "وفى"} else 0)
                    out.append({"kind": "hal", "lo": i - (1 if i and w[i - 1] in {"في", "فى"} else 0), "hi": k,
                                "vocab": head_vocab(i) + head_vocab(k), "a": head_vocab(i), "b": head_vocab(k)})
                    break
        # imma: «اما» … «واما»
        if t == "اما":
            for j in range(i + 1, min(len(w), i + 1 + SPLIT_GAP)):
                if w[j] == "واما":
                    out.append({"kind": "imma", "lo": i, "hi": j, "vocab": head_vocab(i) + head_vocab(j),
                                "a": head_vocab(i), "b": head_vocab(j)})
                    break
    return out


def _split_window(text: str, n: str) -> list[tuple[int, int, int, int]]:
    """[(بدء النافذة، نهايتها، بدء المقتطف، نهايته)] بفهارس الكلمات: 8 قبل و12 بعد، والحدُّ الصلب وحده يقطع («،» لا تقطع)."""
    toks = text.split()
    out = []
    for m in re.finditer(re.escape(n), text):
        a = len(text[:m.start()].split()) if text[:m.start()].strip() else 0
        if m.start() and text[m.start() - 1] != " ":
            a -= 1
        b = len(text[:m.end()].split())
        lo = a
        for i in range(a - 1, max(-1, a - 1 - SPLIT_BEFORE), -1):
            t = toks[i]
            if t.endswith(_HARD_END):
                break
            lo = i
            if t in STARTERS:
                break
        hi = b
        for i in range(b, min(len(toks), b + SPLIT_AFTER)):
            t = toks[i]
            if t in STARTERS:
                break
            hi = i + 1
            if t.endswith(_HARD_END):
                break
        out.append((max(0, lo), hi, max(0, a), b))
    return out


def _var_names(c: Corpus) -> dict[str, str]:
    """المتغيّر ← اسمُه العربيّ وأسماءُ قيمه مطبَّعةً."""
    ar: dict[str, list[str]] = {}
    for t in c.of("Text"):
        if t.get("lang") == "ar":
            ar.setdefault(t["key"], []).append(t["body"])
    out = {}
    for v in c.of("Variable"):
        nk = v.get("name_key", "")
        parts = list(ar.get(nk, []))
        for val in v.get("values") or []:
            parts += ar.get(f"{nk}.value.{val}", [])
        out[v["id"]] = normalize(" ".join(parts))
    return out


def _cond_rule(cond) -> tuple[str, set[str]]:
    from .claims import expr_vars
    if not isinstance(cond, dict) or not cond:
        return "none", set()
    if "const" in cond:
        return "const", set()
    vs = expr_vars(cond)
    return ("other_var", vs) if vs else ("none", set())


# فرعٌ ثانٍ منفيّ في نصّ القيمة: «… فإن لم يوالِ أحداً كان ولاؤه للمسلمين» — الفرعُ الأوّل هو الجملةُ الرئيسة قبله
_NEG_SECOND = {"ان", "وان", "فان", "اذا", "واذا", "فاذا"}


def _value_text(c: Corpus, q: dict) -> str | None:
    """نصُّ قيمة الجواب العربيّ مطبَّعاً (‏`ruling.value` على متغيّرٍ دورُه `jawab`، D-147) — أو None."""
    val = (q.get("ruling") or {}).get("value") or {}
    v = c.entities.get(val.get("var") or "") or {}
    if v.get("role") != "jawab" or not v.get("name_key") or val.get("value") is None:
        return None
    key = f"{v['name_key']}.value.{val['value']}"
    body = " ".join(t["body"] for t in c.of("Text") if t.get("key") == key and t.get("lang") == "ar")
    return normalize(body) or None


def value_spells_split(value_text: str, markers: list[dict]) -> bool:
    """قاعدةُ قيمة الجواب (D-169): التفصيلُ مستوفىً بالقيمة إن كان نصُّها نفسُه تفصيلاً بشطرين — علامةُ تفصيلٍ فيه
    (‏`split_markers`)، أو فرعٌ ثانٍ منفيّ («فإن لم/وإن لم») بعد جملةٍ رئيسة — **وكلُّ** علامةٍ في النصّ يرد رأسا فرعيها
    في ألفاظ القيمة (‏`_shares` على ‏a ثم ‏b؛ و‏b الفارغُ في «وإلا» يكفيه شطرُ القيمة الثاني). ⛔ قيمةٌ عنوانٌ مبهم
    («تفصيل أهل العراق») لا تستوفي: ليس في نصّها شطرٌ يقرؤه المستخدم."""
    toks = value_text.split()
    w = [t.strip("،,:()«»") for t in toks]
    two = bool(split_markers(toks)) or any(t in _NEG_SECOND and i + 1 < len(w) and w[i + 1] == "لم"
                                           for i, t in enumerate(w) if i)
    if not two or not markers:
        return False
    vv = _vocab(toks)
    return all(_shares(_vocab(mk.get("a") or []), vv) and (not mk.get("b") or _shares(_vocab(mk["b"]), vv))
               for mk in markers)


def _split_siblings(c: Corpus, mid: str) -> set[str]:
    """شقوقُ القسمة الأخرى: الأصلُ من وسم `split_from:` والشقوقُ من وسوم `split_into:` على الأصل، سوى المسألة نفسها.
    الأصلُ متقاعدٌ محجوبٌ فتُسقطه مدوّنةُ الحزمة (‏`pack_corpus`) ⇐ يُقرأ من لقطتها قبل الإسقاط (‏`origin`)؛
    والشقُّ الآخر يُشترط في المدوّنة نفسها (مشحوناً معها، لا محجوباً)."""
    out = set()
    whole = getattr(getattr(c, "origin", None), "entities", None) or c.entities
    for t in (c.entities.get(mid) or {}).get("tags") or []:
        if str(t).startswith("split_from:"):
            src = whole.get(str(t)[len("split_from:"):]) or {}
            out |= {str(x)[len("split_into:"):] for x in src.get("tags") or [] if str(x).startswith("split_into:")}
    out.discard(mid)
    return {x for x in out if (c.entities.get(x) or {}).get("status") != "retired"}


def split_rulings(c: Corpus, store: dict, pack: str | None = None) -> dict:
    """كلُّ دعوى حيّةٍ في نافذة مقتطفها علامةُ تفصيلٍ تمسّه، وقولُها بلا قيد أو بقيدٍ ثابت أو بقيدٍ لا يقرأ متغيّرَ التفصيل
    — إلا ما استوفته قيمةُ الجواب (‏`value_spells_split`) أو شقُّ القسمة الآخر (‏`jawab_value` و‏`split_shard`، D-169)."""
    names = _var_names(c)
    hits = []
    census = {"marked": 0, "by_rule": {"none": 0, "const": 0, "other_var": 0, "split_var": 0,
                                       "jawab_value": 0, "split_shard": 0},
              "by_kind": {}, "unlocated": [], "jawab_value_ids": [], "split_shard_ids": []}
    marked = []   # (المسألة، القائل مطبَّعاً، الصفحة، النوافذ، الموضع) لكلّ دعوى معلَّمة — لقاعدة الشقّ
    for mid, rows in sorted(_live_by_masala(c, pack).items()):
        m = c.entities.get(mid) or {}
        mvars = list(m.get("variables") or [])
        for k, q in rows:
            found = []   # (العلامة، النافذة، inside، الموضع، الصفحة، (المصدر، النوع، مداها في نصّ الصفحات))
            located = False
            for li in k.get("locus_ids") or []:
                L = c.entities.get(li)
                if not L:
                    continue
                n = normalize(L.get("excerpt") or "")
                if not n:
                    continue
                s, p = _src(L), L["page"]
                text = _page(store, s, p - 1)[-600:] + " " + _page(store, s, p) + " " + _page(store, s, p + 1)
                wins = _split_window(text, n)
                if wins:
                    located = True
                    toks = text.split()
                else:
                    toks = n.split()
                    wins = [(0, len(toks), 0, len(toks))]
                for lo, hi, ea, eb in wins:
                    for mk in split_markers(toks[lo:hi]):
                        a, b = mk["lo"] + lo, mk["hi"] + lo
                        if b < ea or a >= eb:
                            continue   # شرطُ التماسّ: التفصيلُ لا يمسّ المقتطف
                        found.append((mk, " ".join(toks[lo:hi]), ea <= a and b < eb, li, p, (s, mk["kind"], a, b)))
                if found:
                    break
            if not located:
                census["unlocated"].append(k["id"])
            if not found:
                continue
            census["marked"] += 1
            marked.append((mid, normalize(q.get("holder") or ""), found[0][4], {x[5] for x in found}, found[0][3]))
            rule, vs = _cond_rule(q["ruling"].get("conditions"))
            vocab = set().union(*(_vocab(mk["vocab"]) for mk, *_ in found))
            if rule == "other_var" and any(_shares(vocab, _vocab(names.get(v, "").split())) for v in vs):
                census["by_rule"]["split_var"] += 1
                continue
            vt = _value_text(c, q)
            if vt and value_spells_split(vt, [mk for mk, *_ in found]):
                census["by_rule"]["jawab_value"] += 1
                census["jawab_value_ids"].append(k["id"])
                continue
            census["by_rule"][rule] += 1
            mk, win, inside, li, p, _ = found[0]
            census["by_kind"][mk["kind"]] = census["by_kind"].get(mk["kind"], 0) + 1
            sv = next((v for v in mvars if _shares(vocab, _vocab(names.get(v, "").split()))), None)
            hits.append({"claim": k["id"], "qawl": q["id"], "masala": mid, "holder": q.get("holder"),
                         "hukm": q["ruling"]["hukm"], "trust": q.get("trust"), "rule": rule,
                         "cond_vars": {v: names.get(v, "") for v in sorted(vs)},
                         "marker": mk["kind"], "markers": sorted({x["kind"] for x, *_ in found}),
                         "where": "inside" if inside else "context", "vocab": sorted(vocab), "split_var": sv,
                         "masala_vars": {v: names.get(v, "") for v in mvars},
                         "locus": li, "page": p, "excerpt": (c.entities.get(li) or {}).get("excerpt"), "window": win,
                         "_key": (normalize(q.get("holder") or ""), p, {x[5] for x in found}, li)})
    # قاعدةُ الشقّ (D-169): المسألةُ شقٌّ من قسمة، وفي شقٍّ آخر منها قولُ **القائل نفسِه** على **الصفحة نفسِها** تمسّه
    # **علامةُ التفصيل نفسُها** (نوعُها ومداها في نصّ الصفحات) **من موضعٍ آخر** — فالتفصيلُ هو الفرقُ بين الشقّين،
    # وكلُّ شقٍّ اقتطع حالتَه لسؤاله. ⛔ موضعٌ واحدٌ منسوخٌ في الشقّين لا يستوفي: لا دليلَ أنّ كلّ شقٍّ أخذ حالة.
    kept = []
    for h in hits:
        holder, p, wins, li = h.pop("_key")
        sib = _split_siblings(c, h["masala"])
        if holder and sib and any(m2 in sib and h2 == holder and p2 == p and (w2 & wins) and l2 != li
                                  for m2, h2, p2, w2, l2 in marked):
            census["by_rule"][h["rule"]] -= 1
            census["by_kind"][h["marker"]] -= 1
            census["by_rule"]["split_shard"] += 1
            census["split_shard_ids"].append(h["claim"])
            continue
        kept.append(h)
    return {"hits": kept, "census": census}


SPLIT_EXEMPT = ROOT / "qa" / "lint" / "split_exempt.jsonl"


def split_rulings_guard(c: Corpus, store: dict | None = None, exempt: set[str] | None = None) -> list[str]:
    """حارسُ البناء (D-139): لا يُشحن قولٌ يفصّل نصُّه حكمَه («إن كان بحكم حاكم … وإن دفعه بغير حاكم …») وقيدُه
    لا يقرأ متغيّرَ التفصيل (مطلقٌ، أو ثابت، أو على متغيّرٍ آخر) — فيعرض التطبيقُ حكماً واحداً لحالين.
    يُربط في `pack.build` لغير dev ككلّ حارس: ‏`from .lint_claims import split_rulings_guard; errs += split_rulings_guard(c)`
    — ولا يُربط هنا. الإعفاءُ بالدعوى وسببها في `qa/lint/split_exempt.jsonl`."""
    store = load_store() if store is None else store
    exempt = _claim_exemptions(SPLIT_EXEMPT) if exempt is None else exempt

    def held(mid: str) -> bool:
        return any(str(t).endswith(":held") for t in (c.entities.get(mid) or {}).get("tags") or [])
    rule_ar = {"none": "بلا قيد", "const": "بقيدٍ ثابت", "other_var": "بقيدٍ على متغيّرٍ آخر"}
    return [f"{h['qawl']}: النصّ يفصّل حكمَه ({h['marker']}) والقولُ {rule_ar[h['rule']]} ({h['claim']}) — "
            f"{'`recast requeue` بقيد ' + h['split_var'] if h['split_var'] else '`curate hold` (لا متغيّرَ يفصل)'} (D-139)"
            for h in split_rulings(c, store)["hits"] if h["claim"] not in exempt and not held(h["masala"])]


# ═══════════════════ D-141: السؤالُ المركّب (المعيار: qa/audits/D141_criterion.md) ═══════════════════

# أداةُ الاستفهام التي يبدأ بها نطاقُ الفحص — ما قبلها تمهيدٌ (وقائعُ المسألة) لا محمولات
_Q_HEAD = re.compile(r"(?:^|(?<=[\s،,؛:(]))(?:[وف]?هل|[وف]?ما حكم|[وف]?ما الحكم)(?=\s)")
_Q_SPLIT = re.compile(r"[\s،,؛:؟?()«».!\"]+")
SECOND_WH = frozenset({"وما", "وهل", "وكم", "وكيف", "ومن", "ولمن", "وماذا"})
# أفعالٌ مضارعة محلّيّة فوق أفعال `VERB_CLASSES` (بالتطبيع)
COMPOUND_VERBS = frozenset({"يجب", "تجب", "يورث", "تورث", "يعطي", "يعطى", "يدفع", "يقسم", "ينفذ", "يلزم", "تلزم",
                            "يعتق", "يرد", "ترد"})
# أسماءٌ تبدأ بالياء أو التاء فلا تُعدّ فعلاً بالصرف
NOUN_YT = frozenset({"تركه", "تركته", "تعصيب", "توريث", "تسويه", "تكمله", "تقديم", "يتيم", "تزويج", "تفضيل", "تقسيم",
                     "تنزيل", "تحجيب", "تعارض", "ترتيب", "تفصيل", "تخريج"})
# فعلٌ بعدها صلةٌ أو شرطٌ داخل الشقّ الواحد — لا شقٌّ ثانٍ
SUBORD = frozenset({"ان", "اذا", "الذي", "التي", "من", "الذين", "اللذين", "فيمن", "لمن", "بمن", "عمن", "ممن"})
# معجمُ الآثار الشرعيّة: كلُّ مجموعةٍ أثرٌ واحد
ASPECT_GROUPS: tuple[frozenset[str], ...] = (
    frozenset({"النسب", "نسب", "نسبه"}), frozenset({"الميراث", "ميراث", "ميراثه", "الارث", "ارث", "ارثه"}),
    frozenset({"الولاء", "ولاء", "ولاوه"}), frozenset({"العتق", "عتق", "عتقه"}), frozenset({"النفقه", "نفقه", "نفقته"}),
    frozenset({"الحضانه", "حضانه"}), frozenset({"الديه", "ديه", "ديته"}), frozenset({"القصاص", "قصاص"}),
    frozenset({"العقل"}),
)


def _aspect(tok: str) -> int | None:
    for i, g in enumerate(ASPECT_GROUPS):
        if tok in g:
            return i
    return None


def _cverbs() -> frozenset[str]:
    return frozenset(v for verbs, _a in VERB_CLASSES.values() for v in verbs) | COMPOUND_VERBS


def is_present_verb(tok: str) -> bool:
    """فعلٌ مضارع (المعيار D-141): من المعجمين، أو صرفاً — يبدأ بالياء/التاء، أربعةُ أحرفٍ فأكثر، وليس اسماً معروفاً."""
    if tok in _cverbs():
        return True
    return len(tok) >= 4 and tok[0] in "يت" and tok not in NOUN_YT


_SENT_END = re.compile(r"[.؛؟?]")
_HAL_ANY = re.compile(r"(?:^|(?<=[\s،,؛:(]))[وف]?هل(?=\s)")


def last_sentence(n: str) -> str:
    """الجملةُ الأخيرة من سؤالٍ مطبَّع: ما بعد آخر «.»/«؛»/«؟» ليس في آخره («،» لا تقطع) — ملحق D-141 (أ)."""
    body = n.rstrip().rstrip("؟?.؛ ")
    cut = [m.end() for m in _SENT_END.finditer(body)]
    return body[cut[-1]:] if cut else body


def no_hal(question: str) -> bool:
    """ملحق D-141 (أ): السؤالُ لا يبدأ بـ«هل» ولا ترد «هل/فهل/وهل» في جملته الأخيرة."""
    n = normalize(question or "").strip()
    if not n or n.startswith("هل"):
        return False
    return not _HAL_ANY.search(last_sentence(n))


def compound_rules(question: str) -> list[dict]:
    """قواعدُ D-141 المنطبقة على سؤالٍ واحد: [{rule, a, b}] — فارغةٌ للسؤال البسيط."""
    n = normalize(question or "")
    if not n.strip():
        return []   # مسألةٌ بلا نصّ سؤال (نماذجُ الاختبار) لا يُحكم فيها؛ والمسائلُ الحقيقيّةُ كلُّها لها سؤال
    out0 = [{"rule": "no_hal", "a": (WH.search(n).group(1) if WH.search(n) else "<بلا أداة>"), "b": ""}] if no_hal(question) else []
    m = _Q_HEAD.search(n)
    if not m:
        return out0
    head = m.group(0).strip()
    toks = [t for t in _Q_SPLIT.split(n[m.end():]) if t]
    out: list[dict] = list(out0)
    # (٢) استفهامان: أداةٌ ثانيةٌ معطوفة بعد الأولى
    for t in toks:
        if t in SECOND_WH:
            out.append({"rule": "double_wh", "a": head, "b": t})
            break
    if not head.lstrip("وف").startswith("هل") or not toks or not is_present_verb(toks[0]):
        return out
    v1 = toks[0]
    # (١) محمولان فعليّان: «او V2» · «وV2/فV2» · «ولا V2» — ولا صلةَ أو شرطَ بين V1 وV2
    for i in range(1, len(toks)):
        if toks[i - 1] in SUBORD or any(t in SUBORD for t in toks[1:i]):
            break
        t, nxt = toks[i], toks[i + 1] if i + 1 < len(toks) else ""
        v2 = None
        if t in {"او", "ولا"} and nxt and is_present_verb(nxt):
            v2 = nxt
        elif t[:1] in {"و", "ف"} and len(t) > 1 and t[1:] != v1 and is_present_verb(t[1:]) and \
                (t[1:] in _cverbs() or t[1:2] in {"ي", "ت"}):
            v2 = t[1:]
        if v2:
            out.append({"rule": "verb_pair", "a": v1, "b": v2})
            break
    # (٣) أثران شرعيّان مختلفان معطوفان: «X وY»
    for i in range(1, len(toks) - 1):
        a, b = _aspect(toks[i]), toks[i + 1]
        if a is not None and b[:1] == "و" and _aspect(b[1:]) not in (None, a):
            out.append({"rule": "aspect_pair", "a": toks[i], "b": b[1:]})
            break
    return out


def _is_held(c: Corpus, mid: str) -> bool:
    return any(str(t).endswith(":held") for t in (c.entities.get(mid) or {}).get("tags") or [])


def compound_questions(c: Corpus, pack: str | None = None) -> dict:
    """كلُّ مسألةٍ حيّةٍ سؤالُها مركّب (D-141) — مسألةً مسألة، مع وسم الحجب وأقوالها."""
    ar = _questions(c)
    hits, census = [], {"masail": 0, "held": 0, "by_rule": {"verb_pair": 0, "double_wh": 0, "aspect_pair": 0, "no_hal": 0}}
    for mid, rows in sorted(_live_by_masala(c, pack).items()):
        census["masail"] += 1
        qt = ar.get((c.entities.get(mid) or {}).get("question_key", ""), "")
        rules = compound_rules(qt)
        if rules and valued(c, mid):   # P-012: «ما/كم…» بلا «هل» جوابُه القيمة؛ وما سوى `no_hal` يبقى نافذاً
            rules = [r for r in rules if r["rule"] != "no_hal"]
        if not rules:
            continue
        held = _is_held(c, mid)
        census["held"] += held
        for r in rules:
            census["by_rule"][r["rule"]] += 1
        seen, aqwal = set(), []
        for k, q in rows:
            if q["id"] in seen:
                continue
            seen.add(q["id"])
            aqwal.append({"qawl": q["id"], "claim": k["id"], "holder": q.get("holder"), "hukm": q["ruling"]["hukm"],
                          "conditions": q["ruling"].get("conditions")})
        hits.append({"masala": mid, "question": qt, "rules": rules, "held": held,
                     "binary": bool({a["hukm"] for a in aqwal} & BINARY_HUKMS),
                     "tags": list((c.entities.get(mid) or {}).get("tags") or []), "aqwal": aqwal})
    return {"hits": hits, "census": census}


COMPOUND_EXEMPT = ROOT / "qa" / "lint" / "compound_exempt.jsonl"


def _masala_exemptions(path: Path) -> set[str]:
    """المسائلُ المعفاة باليد بسببٍ مكتوب (`{masala, why}` في كلّ سطر) — ولا إعفاءَ بلا سبب."""
    if not path.exists():
        return set()
    out = set()
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            if str(r.get("why") or "").strip():
                out.add(r["masala"])
    return out


def compound_questions_guard(c: Corpus, exempt: set[str] | None = None) -> list[str]:
    """حارسُ البناء (D-141): لا تُشحن مسألةٌ سؤالُها يجمع محمولين («هل يرث المكاتب أو يورث؟»، «ما حكم ثبوت نسبه وما يجب
    له من الميراث؟») — فرمزُ القول الواحد يُقرأ جواباً عن الشقّين وقد يفترقان عند قائله (P-012).
    يُربط في `pack.build` لغير dev ككلّ حارس: ‏`from .lint_claims import compound_questions_guard; errs += compound_questions_guard(c)`
    — ولا يُربط هنا. المحجوبةُ (‏`:held`) لا تُسقطه، والإعفاءُ بالمسألة وسببها في `qa/lint/compound_exempt.jsonl`."""
    exempt = _masala_exemptions(COMPOUND_EXEMPT) if exempt is None else exempt
    rule_ar = {"verb_pair": "محمولان فعليّان", "double_wh": "استفهامان", "aspect_pair": "أثران شرعيّان",
               "no_hal": "بلا «هل» في جملته الأخيرة"}
    return [f"{h['masala']}: سؤالٌ مركّب أو غيرُ ثنائيّ ({'، '.join(rule_ar[r['rule']] + ' «' + r['a'] + ('/' + r['b'] if r['b'] else '') + '»' for r in h['rules'])})"
            f" لا يصحّ له رمزٌ واحد — ‏`curate hold` (P-012) أو `curate reframe` بشقٍّ واحد (D-141)"
            for h in compound_questions(c)["hits"] if h["masala"] not in exempt and not h["held"]]


# ═══════════════ D-224: قطبيّةُ «هل» (‏`hal_polarity`) — مقترحُ D-222 (أ/ب/ج) وصنفُ WAJIB من `salah.v2` ═══════════════
#
# العلّة: سؤالُ «هل» بفعلٍ والرمزُ يُجيب فعلاً آخر، فتعرض الواجهةُ جوابَه نعم/لا مقلوباً أو بلا معنى
# (`audit_visual.ANSWER`: THABIT/JAIZ/SAHIH = نعم · MUNTAFI/LA_YAJUZ/BATIL/FASID = لا). فاتت `hukm_class_guard` لأنّ
# الفعلَ غيرَ المصنَّف يُعدّ ولا يُمنع: «هل يقطع…؟» SAHIH (‏`salah.v1`)، «هل يُشترط…؟» JAIZ (‏`salah.v1`)،
# «هل تشترط اللذة…؟» WAJIB لنصٍّ يقول «سواء خرج بلذة أو بغير لذة» و«هل يجوز الأذان قبل الفجر؟» WAJIB لـ«لا بدّ من أذانٍ
# بعد الفجر» (‏`salah.v2`). والمعيارُ مكتوبٌ هنا قبل تشغيله على الحزم:
#   (أ) ‏`effect` — فعلُ أثرٍ معلومٌ صنفُه بالنحو، ورمزُه من غير رموزه الطبيعيّة (‏`POLARITY_EFFECT`):
#       قطعٌ/نقضٌ/إفساد/فسخ ⇐ THABIT/MUNTAFI وحدهما (FASID/BATIL تُعرض «لا» فتُقلب، وSAHIH «نعم» فتُقلب)؛
#       كراهةٌ/تحريم ووجوبٌ/لزوم ⇐ THABIT/MUNTAFI ولفظُ الحكم (بلا JAIZ/LA_YAJUZ/SAHIH/BATIL/FASID)؛
#       اشتراط ⇐ THABIT/MUNTAFI وحدهما — ⛔ نقضٌ صريحٌ لمقترح D-222 الذي أجاز WAJIB: كشفت `salah.v2` أنّ WAJIB هنا
#       يُرمَّز لوجوب الفعل المشروط له (الطهارة) لا للشرط، فيُقرأ «نعم يُشترط» ونصُّه «سواء… أو بغير…».
#   (ب) ‏`wajib` — WAJIB على سؤال «هل يجوز/يصحّ/يحلّ…؟» (صنف الجواز في `VERB_CLASSES`): الواجبُ يُرمَّز لمحمولٍ آخر
#       («لا بدّ من أذانٍ بعد الفجر» على «هل يجوز الأذان قبله؟»)، فلا يُعرض جواباً عن الجواز.
#   (ج) ‏`unlisted` — **قلبُ الأصل:** رمزٌ ثنائيٌّ من صنف الجواز/الصحّة (JAIZ/LA_YAJUZ/SAHIH/BATIL/FASID) على سؤال «هل»
#       فعلُه غيرُ مصنَّف (لا في `VERB_CLASSES` ولا في `POLARITY_EFFECT`) وليس في القائمة البيضاء (‏`POLARITY_ACTS`:
#       أفعالُ عملٍ جوابُها بالجواز «يفعل/لا يفعل»، ومرادفاتُ «يصحّ») — يُمنع حتى يُصنَّف، لا يمرّ حتى يُكشف.
#       والاسمُ بعد «هل» («هل وجودُ الماء ينقض…؟»، «هل النحنحة…؟») فعلٌ غيرُ مصنَّف كذلك.
#   (د) ‏`either` — سؤالُ «هل … أم …» (لا «أم لا») وأجوبةُ المسألة المعروضةُ كلُّها جهةٌ واحدة (كلُّها نعم أو كلُّها لا،
#       فلا قولَ بالضدّ يشهد أنّ «لا» هي الشقُّ الآخر) وتحتها مقتطفان مختلفان (لا يحوي أحدُهما الآخر) ⇐ قولان قد يتضادّان
#       ويُعرضان بجوابٍ واحد (b72ikhtiyar: «قبل السلام أم بعده؟» والأقوالُ كلُّها JAIZ؛ «تعلَّل بالنسك أم بالسفر؟» وأبو
#       حنيفة ومالك THABIT). وهو مرشِّحٌ يُحكم عليه بنصّ الصفحة: القولُ الواحدُ بمصادر عدّة إنذارٌ كاذبٌ يُعفى. «أم» بعدها
#       ظرفٌ أو حرفُ جرّ أو فعلٌ مضارع — لا «أمّ» المضافة («أم الأب»).
# ويُعفى بالدعوى وسببها في `qa/lint/hal_polarity_exempt.jsonl`، والمحجوبةُ (‏`:held`) لا تُسقط البناء.

THUBUT_CODES = frozenset({"THABIT", "MUNTAFI"})
RULING_WORD_CODES = frozenset({"WAJIB", "MANDUB", "MUBAH", "MAKRUH", "HARAM"})
JAWAZ_BINARY = frozenset({"JAIZ", "LA_YAJUZ", "SAHIH", "BATIL", "FASID"})


def _nv(*ws: str) -> frozenset[str]:
    return frozenset(normalize(w) for w in ws)


POLARITY_EFFECT: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "qat": (_nv("يقطع", "تقطع", "ينقض", "تنقض", "ينتقض", "تنتقض", "يفسد", "تفسد", "يفسخ", "تفسخ", "ينفسخ", "تنفسخ"),
            THUBUT_CODES),
    "karaha": (_nv("يكره", "تكره", "يحرم", "تحرم"), THUBUT_CODES | RULING_WORD_CODES),
    "wujub": (_nv("يجب", "تجب", "يلزم", "تلزم", "يوجب", "توجب", "يتعين", "تتعين"), THUBUT_CODES | RULING_WORD_CODES),
    "ishtirat": (_nv("يشترط", "تشترط"), THUBUT_CODES),
}
POLARITY_EFFECT_AR = {"qat": "قطع/نقض/فسخ", "karaha": "كراهة/تحريم", "wujub": "وجوب/لزوم", "ishtirat": "اشتراط"}
# القائمةُ البيضاء (ج): كلُّ فعلٍ هنا حُكم على أسئلته بنصّ الصفحة أنّ JAIZ = «يفعل/نعم» وLA_YAJUZ = «لا يفعل/لا» —
# D-222 (‏`qa/scan/2026-10-29_salah_polarity/verdicts_ok.jsonl`) وD-223 (‏`qa/scan/2026-10-29c_faraid_audit_fix`) وD-224.
# ⛔ لا يُضاف فعلٌ إلا بحكمٍ على نصّ أسئلته؛ والأفعالُ الناقصة («يكون») والأسماءُ لا تدخل: تُعفى بدعواها.
POLARITY_ACTS: frozenset[str] = _nv(
    # الصلاة (D-222)
    "يشرع", "تشرع", "يركع", "يسجد", "يعيد", "يبني", "يصلي", "تصلي", "يجهر", "يستوي", "يعفى", "تطهر", "يطهر",
    # الفرائض (D-223)
    "يرد", "تعول", "يشرك", "يشارك", "ينزل", "يسوى", "يقدم", "تقدم", "ينظر", "يحق", "يحكم", "تقضى", "يعطى", "تعال",
    "يعد", "يحتج", "ينقص", "يقبل", "تقسم", "تضم",
    # D-224 (حُكم على كلّ سؤالٍ بها في الحزم الثلاث بنصّ صفحته: «يُقرع/لا يُقرع»، «يعتق/لا يعتق»، «يُعتبر/لا يُعتبر»…)
    "يقرع", "يعتق", "تعتق", "يعتبر", "تعتبر", "يترجح", "يزاد", "يؤخذ", "تؤخذ", "يضم", "يصرف", "تصرف",
    # مرادفاتُ «يصحّ» (ملحقُ مسح D-222)
    "يجزئ", "تجزئ", "يجزي", "تجزي", "ينعقد", "تنعقد", "يعتد", "تعتد",
)
_EITHER = re.compile(r"(?<!\S)ام\s+(?!لا(?:\s|$|[؟?]))(?=(?:قبل|بعد|في|علي|عن|من|الي|ب|ل|ي|ت|هو|هي)\S*)")
POLARITY_EXEMPT = ROOT / "qa" / "lint" / "hal_polarity_exempt.jsonl"


def polarity_class(verb: str) -> str | None:
    for name, (verbs, _allowed) in POLARITY_EFFECT.items():
        if verb in verbs:
            return name
    return None


def either_question(question: str) -> bool:
    """«هل … أم …؟» بشقّين (لا «أم لا») — «أم» بعد «هل» يتبعها ظرفٌ أو حرفُ جرٍّ أو مضارع، لا «أمّ» المضافة."""
    n = normalize(question or "")
    i = n.find("هل")
    return i >= 0 and bool(_EITHER.search(n, i))


def hal_polarity(c: Corpus, pack: str | None = None) -> dict:
    """كلُّ قولٍ حيٍّ يُعرض جوابُه عن سؤال «هل» مقلوباً أو بلا معنى بقواعد D-224 (أ/ب/ج/د) أعلاه، مع إحصاء."""
    from .audit_visual import ANSWER
    ar = _questions(c)
    hits: list[dict] = []
    census = {"masail": 0, "held": 0, "by_rule": {"effect": 0, "wajib": 0, "unlisted": 0, "either": 0}}
    for mid, rows in sorted(_live_by_masala(c, pack).items()):
        m = c.entities.get(mid) or {}
        qt = ar.get(m.get("question_key", ""), "")
        if not _has_hal(qt):
            continue
        census["masail"] += 1
        held = any(str(t).endswith(":held") for t in m.get("tags") or [])
        census["held"] += held
        cls, verb = question_class(qt)
        eff = None if cls else polarity_class(verb)
        either = either_question(qt)
        # (د): مسألةٌ كلُّ أجوبتها المعروضة جهةٌ واحدة (كلُّها نعم أو كلُّها لا) — فلا شاهدَ على أنّ «لا» تعني الشقَّ الآخر —
        #      وتحتها مقتطفان مختلفان (لا يحوي أحدُهما الآخر) = قولان قد يتضادّان ويُعرضان بالجواب نفسه
        polar: dict[bool, list[str]] = {}
        from .trust import _is_corroboration
        for k, q in rows:
            # D-274: مقتطفُ دعوى التعاضد لفظُ كتابٍ آخر لقول القائل **نفسه** (حكمت لجنةٌ عمياء أنه هو هو)، فلا يشهد
            #   بقولٍ ثانٍ مضادّ؛ وكان يُحسب فيقلب مسائلَ مشحونةً (b235) «مضادّةً» بمجرّد التعاضد
            if q["ruling"]["hukm"] in ANSWER and not _is_corroboration(k):
                polar.setdefault(ANSWER[q["ruling"]["hukm"]], []).append(normalize(claim_excerpt(c, k)))

        def contrary(_q: dict) -> bool:
            if len(polar) != 1:
                return False
            xs = next(iter(polar.values()))
            return any(a != b and a not in b and b not in a for a in xs for b in xs)
        for k, q in rows:
            h = q["ruling"]["hukm"]
            if eff and h not in POLARITY_EFFECT[eff][1]:
                rule = "effect"
            elif cls == "jawaz" and h == "WAJIB":
                rule = "wajib"
            elif not cls and not eff and h in JAWAZ_BINARY and verb not in POLARITY_ACTS:
                rule = "unlisted"
            elif either and h in ANSWER and contrary(q):
                rule = "either"
            else:
                continue
            census["by_rule"][rule] += 1
            L0 = c.entities.get(k["locus_ids"][0]) if k.get("locus_ids") else {}
            hits.append({"claim": k["id"], "qawl": q["id"], "masala": mid, "question": qt, "verb": verb,
                         "effect": eff, "rule": rule, "held": held, "holder": q.get("holder"), "hukm": h,
                         "shown": {True: "نعم", False: "لا"}.get(ANSWER.get(h), h),
                         "conditions": q["ruling"]["conditions"], "trust": q.get("trust"),
                         "source": (L0 or {}).get("source_id"), "page": (L0 or {}).get("page"),
                         "excerpt": claim_excerpt(c, k)})
    return {"hits": hits, "census": census}


def hal_polarity_guard(c: Corpus, exempt: set[str] | None = None) -> list[str]:
    """حارسُ البناء (D-224): لا يُشحن قولٌ يُعرض جوابُه عن سؤال «هل» مقلوباً أو بلا معنى. يُربط في `pack.release_checks`
    مع `hukm_class_guard`، والإعفاءُ بالدعوى وسببها في `qa/lint/hal_polarity_exempt.jsonl`."""
    exempt = _claim_exemptions(POLARITY_EXEMPT) if exempt is None else exempt

    def line(h: dict) -> str:
        if h["rule"] == "effect":
            allowed = "/".join(sorted(POLARITY_EFFECT[h["effect"]][1]))
            why = f"فعلُ {POLARITY_EFFECT_AR[h['effect']]} لا يُجيبه إلا {allowed}"
        elif h["rule"] == "wajib":
            why = "WAJIB لا يُجيب سؤالَ الجواز/الصحّة (يُرمَّز لمحمولٍ آخر)"
        elif h["rule"] == "unlisted":
            why = "فعلٌ غيرُ مصنَّف ولا في القائمة البيضاء، فجوابُ الجواز/الصحّة عنه غيرُ مأمون القطبيّة"
        else:
            why = "سؤالُ «هل … أم …» وقولان فأكثر بالجواب نفسه"
        return (f"{h['qawl']}: «هل {h['verb']}…» برمز {h['hukm']} يُعرض «{h['shown']}» — {why} ({h['claim']}) — "
                f"‏`curate reframe` أو `curate hold` (D-224)")
    return [line(h) for h in hal_polarity(c)["hits"] if h["claim"] not in exempt and not h["held"]]


# ═══════════════ D-230: الدعوى أوسعُ من نصّ مقتطفها (‏`scope_overreach`) — بعد `salah.v3` ═══════════════
#
# العلّة: سقطت `salah.v3` بستّة أخطاء ليست من قطبيّة «هل» بل من نسبةٍ أو حكمٍ أوسعَ من النصّ. ثلاثةُ أصنافٍ منها
# يكشفها لفظُ المقتطف نفسُه ولفظُ القائل، فتُمنع حتميّاً بلا إنذاراتٍ كاذبة تُذكر (مسحُ D-230 في الحزم الثلاث):
#   (أ) ‏`wujuh` — المقتطفُ يقول «وجهان/وجهين/الوجهين» (المثنّى) والقائلُ «أصحاب فلان» بلا «وجه» فيه: وجهٌ منسوبٌ إلى الأصحاب جملةً
#       (‏`claim:93d495ea` «هما وجهان لاصحاب الشافعي» ⇐ «أصحاب الشافعي: عرفة»). ورتبةُ `wajh` لا تكفي: لا تظهر في نصّ الدعوى.
#   (ب) ‏`qadim` — المقتطفُ فيه «القديم» والقائلُ لا يذكر «القديم/الجديد»: القولُ القديمُ منسوبٌ إلى الإمام مطلقاً
#       (‏`claim:bdbff6ed` «فللشافعي فيه قولان القديم جوازه» ⇐ «الشافعي: يجوز»). و«الجديد» وحده لا يُطلق: الجديدُ مذهبُه.
#   (ج) ‏`bida` — المقتطفُ فيه «محدث/بدعة/مبتدع» والرمزُ HARAM أو LA_YAJUZ ولا لفظَ تحريمٍ في المقتطف («حرام/يحرم/محرم/
#       لا يجوز»): الإحداثُ نفيٌ للمشروعيّة لا حكمٌ بالتحريم (‏`claim:71e4e037` «أي بني محدث» ⇐ HARAM؛ INV-02).
# وما لم يُمنع من أصناف الورقة (إجماعٌ تستثني منه الصفحة · قيدٌ غيرُ قيد السؤال · قائلٌ مركّب) إنذاراتُه الكاذبة
# أكثرُ من صادقه في المسح، فبقي مسحاً يُحكم عليه بالنصّ (D-230). ويُعفى بالدعوى وسببها في
# `qa/lint/scope_overreach_exempt.jsonl`، والمحجوبةُ (‏`:held`) لا تُسقط البناء.

# المثنّى وحده: «وجه» المفرد يكثر بمعنى «على وجه الأرض» (مالك وأصحابه في التيمّم — إنذارٌ كاذب في المسح)
_SCOPE_WAJH = re.compile(r"(?<!\S)[وفبل]?(?:وجهان|الوجهان|وجهين|الوجهين)(?![^\s)،.؛])")
# وفي القائل يكفي أيُّ لفظٍ منه: «وجه عند الأصحاب» قائلٌ موصوفٌ بأنه وجه
_SCOPE_WAJH_HOLDER = re.compile(r"(?<!\S)[وفبل]?(?:وجه|الوجه|وجهان|الوجهان|وجهين|الوجهين)(?![^\s)،.؛])")
_SCOPE_ASHAB = re.compile(r"(?<!\S)[وفل]?(?:ال)?اصحاب")
_SCOPE_QADIM = re.compile(r"(?<!\S)[وفبل]?القديم(?!\S)")
_SCOPE_QADIM_JADID = re.compile(r"(?<!\S)[وفبل]?(?:القديم|الجديد)(?![^\s)،.؛])")
_SCOPE_BIDA = re.compile(r"(?<!\S)[وفبل]?(?:محدث|بدعه|البدعه|مبتدع)(?!\S)")
_SCOPE_TAHRIM = re.compile(r"(?<!\S)[وف]?(?:حرام|يحرم|تحرم|محرم|حرم)(?!\S)|لا\s+[يت]جوز")
SCOPE_EXEMPT = ROOT / "qa" / "lint" / "scope_overreach_exempt.jsonl"
SCOPE_WHY = {"wujuh": "وجهٌ منسوبٌ إلى الأصحاب جملةً («أصحاب فلان» بلا «وجه»)",
             "qadim": "القولُ القديمُ منسوبٌ إلى الإمام مطلقاً (القائلُ بلا «القديم»)",
             "bida": "«محدث/بدعة» رُمّز تحريماً بلا لفظ تحريمٍ في المقتطف"}


def scope_overreach(c: Corpus, pack: str | None = None) -> dict:
    """كلُّ قولٍ حيٍّ نسبتُه أو حكمُه أوسعُ من لفظ مقتطفه بقواعد D-230 (أ/ب/ج) أعلاه، مع إحصاء."""
    hits: list[dict] = []
    census = {"by_rule": {r: 0 for r in SCOPE_WHY}}
    for mid, rows in sorted(_live_by_masala(c, pack).items()):
        m = c.entities.get(mid) or {}
        held = any(str(t).endswith(":held") for t in m.get("tags") or [])
        for k, q in rows:
            ne, nh = normalize(claim_excerpt(c, k)), normalize(q.get("holder") or "")
            h = q["ruling"]["hukm"]
            rules = []
            if _SCOPE_WAJH.search(ne) and _SCOPE_ASHAB.search(nh) and not _SCOPE_WAJH_HOLDER.search(nh):
                rules.append("wujuh")
            if _SCOPE_QADIM.search(ne) and not _SCOPE_QADIM_JADID.search(nh):
                rules.append("qadim")
            if _SCOPE_BIDA.search(ne) and h in ("HARAM", "LA_YAJUZ") and not _SCOPE_TAHRIM.search(ne):
                rules.append("bida")
            for rule in rules:
                census["by_rule"][rule] += 1
                L0 = c.entities.get(k["locus_ids"][0]) if k.get("locus_ids") else {}
                hits.append({"claim": k["id"], "qawl": q["id"], "masala": mid, "rule": rule, "held": held,
                             "holder": q.get("holder"), "hukm": h, "trust": q.get("trust"),
                             "source": (L0 or {}).get("source_id"), "page": (L0 or {}).get("page"),
                             "excerpt": claim_excerpt(c, k)})
    return {"hits": hits, "census": census}


def scope_overreach_guard(c: Corpus, exempt: set[str] | None = None) -> list[str]:
    """حارسُ البناء (D-230): لا يُشحن قولٌ نسبتُه أو حكمُه أوسعُ من لفظ مقتطفه. يُربط في `pack.release_checks` مع
    `hal_polarity_guard`، والإعفاءُ بالدعوى وسببها في `qa/lint/scope_overreach_exempt.jsonl`."""
    exempt = _claim_exemptions(SCOPE_EXEMPT) if exempt is None else exempt
    # والقولُ المُعادُ إلى recast بسببه (‏`recast requeue`) يمنع حزمتَه بحارس `recast_held` حتى يُحسم بديلُه — فلا يُعدّ مرّتين
    from .recast import Paths, _requeue_log, _rows as _recast_rows
    rp = Paths()
    _, settled = _requeue_log(rp)
    requeued = {r.get("qawl") for r in _recast_rows(rp.requeue)} - settled
    return [f"{h['qawl']}: «{h['holder']}» {h['hukm']} — {SCOPE_WHY[h['rule']]} ({h['claim']}) — "
            f"‏`recast requeue` أو `curate reframe`/`hold` (D-230)"
            for h in scope_overreach(c)["hits"]
            if h["claim"] not in exempt and not h["held"] and h["qawl"] not in requeued]


# ─────────────── D-238: قيمةُ القيد ليست من قيم متغيّره المعدود (قيدٌ لا يصدق أبداً) ───────────────


def _value_atoms(e) -> list[dict]:
    """ذرّاتُ القيد التي تقرأ متغيّراً بقيمة (‏`eq`/`ne`/`in`)، ولو داخل `all`/`any`/`not`."""
    if not isinstance(e, dict):
        return []
    if "var" in e:
        return [e] if e.get("op") in ("eq", "ne", "in") else []
    return [a for k in ("all", "any") for x in e.get(k) or [] for a in _value_atoms(x)] + _value_atoms(e.get("not"))


def condition_values(c: Corpus, pack: str | None = None) -> list[dict]:
    """كلُّ قولٍ حيٍّ يقرأ قيدُه متغيّراً معدوداً (‏`enum`) بقيمةٍ ليست من `values` — فلا يصدق القيدُ أبداً
    (أو يصدق دائماً مع `ne`)، ولا نصَّ للقيمة يُعرض. عيبٌ بنيويٌّ حتميّ: المستخرجُ كتب في القيد مفتاحاً يقارب
    مفتاحَ القيمة («jiha» لـ«jihah» · «blood» لـ«dam») أو قيمةً لم يكتبها في المتغيّر. ⛔ لا إعفاء: لا قراءةَ صادقةً له.
    و`claims.check_values` يفحص قيمةَ الجواب (‏`ruling.value`) وحدها."""
    hits: list[dict] = []
    for mid, rows in sorted(_live_by_masala(c, pack).items()):
        m = c.entities.get(mid) or {}
        held = any(str(t).endswith(":held") for t in m.get("tags") or [])
        seen: set[str] = set()
        for _k, q in rows:
            if q["id"] in seen:
                continue
            seen.add(q["id"])
            for a in _value_atoms(q["ruling"].get("conditions")):
                v = c.entities.get(a["var"]) if c.types.get(a["var"]) == "Variable" else None
                if not v or v.get("type") != "enum":
                    continue
                vals = a.get("value") if a["op"] == "in" else [a.get("value")]
                bad = [x for x in (vals if isinstance(vals, list) else [vals]) if x not in (v.get("values") or [])]
                if bad:
                    hits.append({"qawl": q["id"], "masala": mid, "var": a["var"], "op": a["op"], "bad": bad,
                                 "values": list(v.get("values") or []), "held": held, "holder": q.get("holder")})
    return hits


def condition_values_guard(c: Corpus) -> list[str]:
    """حارسُ البناء (D-238): «قيمةُ القيد ليست من قيم متغيّره». يُربط في `pack.release_checks` و`ready`
    و`curate release` كحارس D-230. والمحجوبةُ تُصاد ولا تمنع (لا تُشحن)؛ وطريقُها `curate hold` حتى يُعاد ترميزُها."""
    return [f"{h['qawl']}: «{h['holder']}» قيدُه يقرأ {h['var']} {h['op']} {h['bad']} وليست من قيمه {h['values']} — "
            f"قيدٌ لا يصدق أبداً (‏`curate hold`، D-238)"
            for h in condition_values(c) if not h["held"]]


# ─────────────────────────────── التشغيل ───────────────────────────────


def run(pack: str | None = "faraid", base: Path | None = None, store: dict | None = None) -> dict:
    c = load(base or ROOT / "claims")
    store = load_store() if store is None else store
    return {"holders": holders(c, store, pack), "cut_exceptions": cut_exceptions(c, store, pack),
            "nonbinary": nonbinary(c, pack), "hukm_class": hukm_class(c, pack),
            "unsupported_qualifiers": unsupported_qualifiers(c, store, pack),
            "exception_conflicts": exception_conflicts(c, store, pack),
            "split_rulings": split_rulings(c, store, pack), "compound_questions": compound_questions(c, pack),
            "hal_polarity": hal_polarity(c, pack)}


# ─────────────── واوُ العطف الملتصقةُ بالعلَم قبلها (D-306 · P-019 ج1) ───────────────
# «مروى عن عمرو ابن مسعود رضى الله عنهما» (التبيين ص231): الطبعةُ تصل «عمر» بواو العطف («عمروابن»)، فقرأها المستخرجُ
# «عمرو» وأدخل واواً ثانيةً على «ابن» فصار القائلُ «عمرو وابن مسعود». العلامةُ الحتميّة: لفظٌ في القائل آخرُه واوٌ وما
# قبلها علَمٌ معروف («عمر»)، يليه في القائل علَمٌ بواو العطف («وابن مسعود»)، والمقتطفُ فيه اللفظُ نفسُه **متبوعاً بذلك
# العلَم بلا واو** («عمرو ابن») — فالعاطفُ الذي أضافه المستخرجُ هو واوُ اللفظ نفسِها. وقرينةُ التثنية أو الجمع بعده
# («عنهما» · «فانهما» · «كانا») تُذكر في التقرير ولا تُشترط.
GLUE_DUAL = re.compile(r"عنهما|عنهم|فانهما|انهما|كانا|كانوا|قالا")


def glued_waw(holder: str, excerpt: str) -> list[dict]:
    """[{bad, fixed, next, dual}] لكلّ علَمٍ في القائل التصقت به واوُ العطف التالية (انظر أعلاه) — وإلا []."""
    h, e = normalize(holder or "").split(), normalize(excerpt or "").split()
    out = []
    for i, w in enumerate(h[:-1]):
        base, nxt = w[:-1], h[i + 1]
        if not (w.endswith("و") and len(base) >= 2 and base in _NAME_TOKENS and nxt.startswith("و") and len(nxt) > 2):
            continue
        bare = nxt[1:]
        for j, t in enumerate(e[:-1]):
            if t.lstrip("وف") in (w,) and e[j + 1] == bare:
                tail = " ".join(e[j + 2:j + 10])
                out.append({"bad": w, "fixed": base, "next": bare, "dual": bool(GLUE_DUAL.search(tail))})
                break
    return out


def glued_scan(c: Corpus) -> list[dict]:
    """مسحٌ حتميّ للمدوّنة كلّها (كلّ الحزم): كلُّ قولٍ له دعوى غيرُ متقاعدة وقائلُه فيه واوٌ ملتصقة (‏`glued_waw`)."""
    out = []
    for q in c.of("Qawl"):
        if not q.get("holder"):
            continue
        for k in (c.entities.get(x) for x in q.get("claims", [])):
            if not k or k.get("status") == "retired":
                continue
            for li in k.get("locus_ids", []):
                loc = c.entities.get(li) or {}
                for g in glued_waw(q["holder"], loc.get("excerpt", "")):
                    out.append({"qawl": q["id"], "claim": k["id"], "holder": q["holder"], "locus": li,
                                "source": loc.get("source_id"), "page": loc.get("page"), **g})
    seen, uniq = set(), []
    for r in out:
        if (r["qawl"], r["bad"]) not in seen:
            seen.add((r["qawl"], r["bad"]))
            uniq.append(r)
    return uniq


def main(argv: list[str]) -> int:
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    if argv and argv[0] == "glued":   # D-306: python -m fiqhlab_factory.lint_claims glued
        hits = glued_scan(load(ROOT / "claims"))
        print(f"واوُ العطف الملتصقة بالعلَم في القائل: {len(hits)} قولاً")
        for x in hits:
            print(f"   {x['qawl']} «{x['holder']}»: «{x['bad']} {x['next']}» ⇐ «{x['fixed']} و{x['next']}» "
                  f"({x['source']} ص{x['page']}{' · تثنية/جمع بعده' if x['dual'] else ''})")
        return 0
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
    hc = r["hukm_class"]
    print(f"٤ صنفُ الرمز ≠ صنفُ السؤال: {len(hc['hits'])} دعوى (لا يُجيب «هل» {sum(x['rule'] == 'forbidden' for x in hc['hits'])}"
          f" · خارج الصنف {sum(x['rule'] == 'class' for x in hc['hits'])}) · مسائلُ مصنَّفة "
          f"{sum(hc['census']['classified'].values())} · غيرُ مصنَّفة {sum(hc['census']['unclassified'].values())}"
          f" · SABAB/SHART بلا «هل» {hc['census']['sabab_shart_no_hal']}")
    for x in hc["hits"]:
        print(f"   [{x['rule']}] {x['claim']} «هل {x['verb']}» {x['hukm']} ∉ {x['allowed'] or '«هل»'} «{x['holder']}»")
    uq = r["unsupported_qualifiers"]
    print(f"٥ وصفٌ بلا سند: {len(uq['hits'])} · قيودٌ وصفيّة {uq['census']['descriptive']} · غيرُ وصفيّة "
          f"{uq['census']['non_descriptive']} · غيرُ محدَّدة الموضع {len(uq['census']['unlocated'])} · معفاة {uq['census']['exempt']}")
    for x in uq["hits"]:
        print(f"   {x['claim']} [{x['source_kind']}] «{x['qualifier']}» بلا سند {x['missing']} ص{x['page']}")
    ec = r["exception_conflicts"]
    print(f"٦ تناقضُ الاستثناء: {len(ec)}")
    for x in ec:
        print(f"   ({x['rule']}/{x['strength']}) {x['claim']} {x['hukm']} «{x['holder']}» ⟷ {x['other_claim']} "
              f"{x['other_hukm']} «{x['other_holder']}» — المشتبه {x['suspect']}")
    sr = r["split_rulings"]
    cs = sr["census"]
    print(f"٧ الحكمُ المفصَّل: {len(sr['hits'])} · بعلامة تفصيل {cs['marked']} · بلا قيد {cs['by_rule']['none']} · ثابت "
          f"{cs['by_rule']['const']} · متغيّرٌ آخر {cs['by_rule']['other_var']} · مقيَّدٌ بمتغيّر التفصيل {cs['by_rule']['split_var']}"
          f" · مستوفىً بقيمة الجواب {cs['by_rule']['jawab_value']} · بشقّ القسمة {cs['by_rule']['split_shard']}"
          f" · غيرُ محدَّد الموضع {len(cs['unlocated'])}")
    for x in sr["hits"]:
        print(f"   {x['claim']} [{x['rule']}/{x['marker']}/{x['where']}] {x['hukm']} «{x['holder']}» "
              f"متغيّرُ التفصيل={x['split_var']} ص{x['page']}")
    cq = r["compound_questions"]
    cs = cq["census"]
    print(f"٨ السؤالُ المركّب: {len(cq['hits'])} مسألة من {cs['masail']} (محجوبة {cs['held']}) · محمولان فعليّان "
          f"{cs['by_rule']['verb_pair']} · استفهامان {cs['by_rule']['double_wh']} · أثران {cs['by_rule']['aspect_pair']}"
          f" · بلا «هل» {cs['by_rule']['no_hal']}")
    for x in cq["hits"]:
        print(f"   {'[محجوبة] ' if x['held'] else ''}{x['masala']} "
              f"{[r['rule'] + ':' + r['a'] + '/' + r['b'] for r in x['rules']]} {x['question'][:80]}")
    hp = r["hal_polarity"]
    cs = hp["census"]
    print(f"٩ قطبيّةُ «هل» (D-224): {len(hp['hits'])} دعوى (محجوبة {sum(x['held'] for x in hp['hits'])}) في {cs['masail']} مسألةَ «هل»"
          f" · فعلُ أثر {cs['by_rule']['effect']} · WAJIB للجواز {cs['by_rule']['wajib']} · غيرُ مصنَّف {cs['by_rule']['unlisted']}"
          f" · «أم» بجوابٍ واحد {cs['by_rule']['either']}")
    for x in hp["hits"]:
        print(f"   {'[محجوبة] ' if x['held'] else ''}[{x['rule']}] {x['claim']} «هل {x['verb']}» {x['hukm']} ⇐ «{x['shown']}» «{x['holder']}»")
    if "--json" in opts:
        d = Path(opts["--json"])
        d.mkdir(parents=True, exist_ok=True)
        for k, v in r.items():
            (d / f"{k}.json").write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
