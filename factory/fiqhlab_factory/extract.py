"""خط المصنع M3: باب من كتاب ← دعاوى مهيكلة متحقَّق منها.

M3.1 تقسيم الباب إلى قطع صفحات · M3.2 مسودات بنموذج (المتغيّرات والأقوال والشروط وسبب الخلاف)
مع إلزام بمقتطف · «لصق» المقتطف بنص المخزن حرفياً أو رفضه · M3.3 تحقق دلالي بنموذج من عائلة أخرى ·
M3.5 جداول قرار لكل مذهب · M3.6 طابور مراجعة للمختلف عليه · M3.8 التكلفة في llm_usage.jsonl.

الناتج: claims/<pack>/<source>.<part>.jsonl (مصدر الحقيقة، D-006) و qa/review_queue.jsonl.
تشغيل: python -m fiqhlab_factory.extract <pack> <source-id> "<كتاب>" [pages_per_chunk] [--scope=x] [--leaves=a-b]
  `--scope`: وسمٌ لاتينيّ يُلحق بوسم القطعة حين يُستخرج أكثرُ من كتابٍ من المصدر نفسه في الحزمة نفسها
  (الطهارة: الوضوء والغسل والتيمم…) — وإلا تصادمت القطعُ التي تبدأ بالصفحة نفسها فتُخطّي الثانيةُ ظنّاً
  أنها استئناف. `--leaves`: قصرُ الباب على مدى أوراقٍ، لأن فهرس الطبعة يدخل المخزنَ أحياناً بعناوين
  الكتب نفسها (فهرست الجزء الأول في بداية المجتهد، الأوراق 394–420). والافتراضيّ بلاهما كما كان حرفاً.

D-202 · تقريرُ كتاب المذهب لمذهبه: مصدرٌ `madhhab_text` بمذهبٍ معيَّن وليس كتابَ مقارنة (`taqrir_madhhab`)
  يُلحق بموجّه استخراجه نصٌّ مشروط (`TAQRIR_NOTE`): جزمُ المؤلّف بحكمٍ بلا نسبةٍ إلى غيره قولٌ لمذهبه بقائلٍ
  ثابت (`TAQRIR_HOLDER`)، ويُسأل المدقّقُ عن هذه الأقوال «هل يقرّر المقتطفُ الحكمَ جزماً بلا نسبةٍ إلى غير المذهب»
  (`VERIFY_TAQRIR_PROMPT`). وكلُّ مصدرٍ سواه موجّهاه بايتاً بايتاً كما كانا. والتكرارُ حتميّ (`attribution_key`):
  قولان على الموضع نفسه بالنسبة نفسها في المسألة نفسها قولٌ واحد، ومسألةٌ في نطاقٍ جديد كلُّ أقوالها قائمةٌ
  بموضعها ونسبتها في قطعةٍ سابقةٍ من المصدر نفسه لا تُكتب — والسجلّ في `qa/extract_duplicates.jsonl`.

D-215 · كتبُ الاختيار: مصدرٌ دورُه `ikhtiyar` وليس `madhhab_text` (`is_ikhtiyar_source`، أوّلُها «زاد المعاد») يُلحق
  بموجّه استخراجه، في الموضع نفسه، نصٌّ مشروط (`ikhtiyar_note`): جزمُ المؤلّف أو ترجيحُه بلا نسبةٍ إلى غيره قولٌ له،
  وما ينقله عن «شيخنا/شيخ الإسلام» قولٌ لشيخه — كلاهما `other` بقائلٍ ثابتٍ ومعرّفِ عالِم من جدول الكتاب
  (`IKHTIYAR_BOOKS`) لا من جواب النموذج (`ikhtiyar_holder` يطبّع أيَّ رسم)؛ ووصفُ هدي النبيّ ﷺ دليلٌ لا قول. ويُسأل
  المدقّقُ عنهما سؤالَهما (`VERIFY_IKHTIYAR_PROMPT` في نداءٍ مستقلّ بعد أقوال النسبة). وكتابُ اختيارٍ بلا صوتٍ في
  الجدول لا يُستخرج، وكلُّ مصدرٍ سواه موجّهاه بايتاً بايتاً كما كانا. ونطاقُ قطعه `ikhtiyar` (`IKHTIYAR_SCOPE`).
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from .arabic import literal, normalize
from .claims import ROOT, expr_vars
from .llm import EXTRACTOR, VERIFIER, Client, Pending, affirmed, model_family, VERIFIER_FALLBACK
from .trust import excerpt_hash, load_store
from .sabab import REJECTED as SABAB_REJECTED, SABABS, judge, sabab_rows

MADHHABS = ["hanafi", "maliki", "shafii", "hanbali", "zahiri", "other"]
HUKMS = ["WAJIB", "MANDUB", "MUBAH", "MAKRUH", "HARAM", "SAHIH", "BATIL", "FASID", "JAIZ", "LA_YAJUZ",
         "SHART", "MANI", "SABAB", "THABIT", "MUNTAFI"]

EXTRACT_PROMPT = """أنت مساعد في مصنع بيانات فقهية. أمامك نص من كتاب «{title}» مقسوماً بصفحاته.
استخرج **كل مسألة خلافية أو إجماعية** يذكرها النص، ولا تضف شيئاً ليس في النص (لا من علمك).
لكل مسألة أعد:
- key: معرّف لاتيني قصير (a-z وأرقام و_)، title_ar وtitle_en: عنوان قصير، question_ar وquestion_en: سؤال المسألة.
- variables: الوقائع المؤثرة في الحكم كمتغيّرات: key لاتيني، type من bool|enum|int، values (لـenum)، ar، en، role اختياري من shart|mani|sabab.
  ⛔ ولكل قيمةٍ من `values` **نصُّها باللغتين**: `values_ar` و`values_en` كائنان مفتاحُهما القيمةُ نفسها
  (‏مثالاً: "values":["tafdil","taswiya"], "values_ar":{{"tafdil":"بالتفاضل","taswiya":"بالتسوية"}}) —
  لأن القيمة تُعرض للمستخدم نصّاً لا رمزاً لاتينياً (INV-11).
- aqwal: لكل قول ينسبه النص: madhhab من {madhhabs} — **الحكاية قبل الدعوى:** لا تضع مذهباً إلا إذا سمّى النص إمامه نفسه (أبو حنيفة، مالك، الشافعي، أحمد، داود/أهل الظاهر) أو قال «أصحاب فلان/مذهب فلان»؛ وأما التلاميذ والأصحاب والصحابة والأفراد (أبو يوسف، ابن القاسم، ابن أبي ليلى…) و«الجمهور» فـother مع الاسم في holder كما في النص،
  holder (اسم القائل كما في النص أو ""), hukm من {hukms}،
  conditions: شرط على المتغيّرات بصيغة JSON: {{"all":[...]}} أو {{"any":[...]}} أو {{"not":...}} أو {{"var":"<key>","op":"eq|ne|in|lt|le|gt|ge","value":...}} أو {{"const":true}}،
  ⛔ **ولا يذكر الشرط متغيّراً إلا إذا كان في `variables` هذه المسألة نفسها** — فإن احتجت متغيّراً فأضفه إلى `variables` أولاً، ولا تُحِل إلى متغيّر مسألةٍ أخرى ولا إلى مفتاحٍ لم تُعرّفه؛ وإن لم يكن للقول شرطٌ فاكتب {{"const":true}}،
  excerpt: **مقتطف حرفي منسوخ من النص كما هو** (من 6 إلى 40 كلمة) يدل على نسبة هذا القول، page: رقم صفحته.
- sabab: سبب الخلاف إن صرّح به النص: type من {sababs}، excerpt حرفي، page. أو null.
أعد JSON فقط: {{"masail":[...]}}. إن لم تجد مسألة فأعد {{"masail":[]}}.

النص:
{text}
"""

VERIFY_PROMPT = """أنت مدقّق مستقل. أمامك مقتطف حرفيّ من كتاب «{title}»، ودعوى نسبةٍ مبنيّةٌ عليه.
المقتطف: «{excerpt}»
الدعوى: ينسب الكتاب إلى «{who}» في مسألة «{question}» أن الحكم: {hukm}.
{cond}
أجب عن سؤالين منفصلين:
1. `agree`: هل يدلّ المقتطف على **النسبة والحكم** دلالةً صريحة؟ (لا تشترط أن يذكر المقتطف الشرط.)
2. `condition_supported`: هل يذكر المقتطف القيدَ المذكور أعلاه؟ (‏null إن لم يكن للقول قيد.)
أعد JSON فقط: {{"agree": true أو false, "condition_supported": true أو false أو null, "why": "سبب قصير"}}"""


# تحقّقٌ مجمَّع (2026-10-24): حصّةُ المحقّق ~15 نداءً/دقيقة للمشروع كلِّه، ونداءٌ لكلّ قولٍ كان يُغرق القطعةَ في
# سقف الشوط. فأقوالُ المسألة الواحدة تُعرض في نداءٍ واحد بالمقتطفات نفسِها والسؤالين نفسِهما لكلّ قول؛
# وما لم يرِد حكمُه في الجواب يُسأل عنه وحده (المسارُ القديم) فلا يُحتسب قولٌ بلا حكمٍ مستقلّ.
VERIFY_BATCH_PROMPT = """أنت مدقّق مستقل. أمامك مقتطفاتٌ حرفيّة من كتاب «{title}» في مسألة «{question}»، ولكلّ مقتطفٍ دعوى نسبةٍ مبنيّةٌ عليه.
لكلّ بندٍ أجب عن سؤالين منفصلين:
- `agree`: هل يدلّ المقتطف على **النسبة والحكم** دلالةً صريحة؟ (لا تشترط أن يذكر المقتطف القيد.)
- `condition_supported`: هل يذكر المقتطف القيدَ المذكور؟ (‏null إن لم يكن للقول قيد.)
البنود:
{items}
أعد JSON فقط بهذا الشكل: {{"verdicts": [{{"id": "<معرّف البند>", "agree": true أو false, "condition_supported": true أو false أو null, "why": "سبب قصير"}}, …]}} — بندٌ لكلّ معرّف، بلا زيادة ولا نقص."""


# ─── D-202: تقريرُ كتاب المذهب لمذهبه ─────────────────────────────────────────────────────────────────
# INV-03 يجيز «مذهبُ ص كذا» بنصٍّ من كتب المذهب نفسه؛ والخرشي والتبيين والمهذّب والباجوري تقرّر حكمَ مذهبها
# بلا تسمية الإمام، فكان القيدُ القديم يُسقط هذه الأقوال أو يَسِمها other (D-201: الخرشي 34 مسألة من 47 ورقة).
TAQRIR_HOLDER = "تقريرُ المؤلّف في المذهب"
MADHHAB_AR = {"hanafi": "الحنفيّ", "maliki": "المالكيّ", "shafii": "الشافعيّ", "hanbali": "الحنبليّ",
              "zahiri": "الظاهريّ"}
# النصُّ المشروط يُدرج في القالب قبل سطر الجواب — فالقالبُ نفسُه (`EXTRACT_PROMPT`) لا يُمسّ حرفاً
TAQRIR_ANCHOR = 'أعد JSON فقط: {{"masail":[...]}}'
TAQRIR_NOTE = """⭐ **هذا الكتابُ في المذهب {ar} نفسِه** (‏madhhab_text)، ومؤلّفُه يقرّر مذهبَه في متنه وشرحه دون أن يسمّي إمامَه في كلّ مسألة. فاستثناءً من قيد «الحكاية قبل الدعوى» أعلاه، في هذا الكتاب وحده:
- **تقريرُ المؤلّف حكماً بصيغة الجزم** في متنه أو شرحه، بلا نسبةٍ إلى غيره، قولٌ لهذا المذهب: madhhab = "{code}"، وholder = "{holder}" بهذا اللفظ حرفاً.
- ⛔ وما ليس تقريراً جازماً لا يدخل هذا الاستثناء: «قيل» و«في وجهٍ» و«على روايةٍ» وما في معناها تُنسب كما يقول النصّ على القيد أعلاه، ولا تحمل holder «{holder}».
- وما ينسبه الكتابُ إلى غير مذهبه (إمامٍ آخر، أو مذهبٍ آخر، أو صحابيٍّ، أو تلميذٍ، أو «الجمهور») يبقى على القيد أعلاه كما هو.
- والمقتطفُ حرفيٌّ منسوخٌ من النصّ كما في كلّ قول، وهو الجملةُ الجازمةُ نفسُها.
"""

VERIFY_TAQRIR_PROMPT = """أنت مدقّق مستقل. أمامك مقتطف حرفيّ من كتاب «{title}»، وهو كتابٌ في المذهب {ar} نفسِه، ودعوى مبنيّةٌ عليه.
المقتطف: «{excerpt}»
الدعوى: يقرّر المؤلّفُ في مسألة «{question}» أن حكمَ مذهبه ({ar}): {hukm}.
{cond}
أجب عن سؤالين منفصلين:
1. `agree`: هل **يقرّر** المقتطفُ هذا الحكمَ تقريراً جازماً بلا نسبةٍ إلى غير المذهب؟ (لا تشترط أن يسمّي المقتطفُ إمامَ المذهب: كتابُ المذهب يقرّر مذهبَه بلا تسمية.) وأجب false إن حكى الحكمَ بـ«قيل» أو «في وجهٍ» أو «على روايةٍ»، أو نسبه إلى غير المذهب (إمامٍ أو مذهبٍ أو قائلٍ آخر)، أو كان الحكمُ فيه غيرَ المذكور.
2. `condition_supported`: هل يذكر المقتطف القيدَ المذكور أعلاه؟ (‏null إن لم يكن للقول قيد.)
أعد JSON فقط: {{"agree": true أو false, "condition_supported": true أو false أو null, "why": "سبب قصير"}}"""

VERIFY_TAQRIR_BATCH_PROMPT = """أنت مدقّق مستقل. أمامك مقتطفاتٌ حرفيّة من كتاب «{title}»، وهو كتابٌ في المذهب {ar} نفسِه، في مسألة «{question}»، ولكلّ مقتطفٍ دعوى أن المؤلّف يقرّر به حكمَ مذهبه.
لكلّ بندٍ أجب عن سؤالين منفصلين:
- `agree`: هل **يقرّر** المقتطفُ الحكمَ المذكور تقريراً جازماً بلا نسبةٍ إلى غير المذهب؟ (لا تشترط أن يسمّي المقتطفُ إمامَ المذهب.) وأجب false إن حكاه بـ«قيل» أو «في وجهٍ» أو «على روايةٍ»، أو نسبه إلى غير المذهب، أو كان الحكمُ فيه غيرَ المذكور.
- `condition_supported`: هل يذكر المقتطف القيدَ المذكور؟ (‏null إن لم يكن للقول قيد.)
البنود:
{items}
أعد JSON فقط بهذا الشكل: {{"verdicts": [{{"id": "<معرّف البند>", "agree": true أو false, "condition_supported": true أو false أو null, "why": "سبب قصير"}}, …]}} — بندٌ لكلّ معرّف، بلا زيادة ولا نقص."""


# ─── D-215: كتبُ الاختيار — جزمُ المؤلّف قولٌ له، ونقلُه عن شيخه قولٌ لشيخه ─────────────────────────────────────
# «زاد المعاد» (D-210) كتابُ هديٍ واختيار لا كتابُ مذهب: يحكي ابنُ القيّم المذاهبَ ثمّ يجزم أو يرجّح بنفسه («والصواب…» ·
# «قلت…»)، وينقل اختيارَ شيخه («قاله شيخنا»). والموجّهُ العامّ يلتقط الحكايةَ وحدها: قطعُه الاثنتان والعشرون به 144 قولاً في
# 68 مسألة، صوتُ المؤلّف فيها 3 وصوتُ شيخه 8 بستّة رسوم («شيخنا» · «شيخنا (ابن تيمية)» · «أبو العباس بن تيمية» · «ابن تيمية»
# · «شيخ الإسلام ابن تيمية» · «شيخ الإسلام ابن تيمية (شيخنا)»). والمذهبُ other دائماً: اختيارُ العالِم ليس مذهبَ أحد (INV-03 ·
# D-135 §٣) فلا يتجاوز R2 (‏`trust.compute_rank`)، ولو عُدّ جزمُه تقريراً لصار «مذهبَ الحنابلة» R3 (D-210 §٥).
IKHTIYAR_SCOPE = "ikhtiyar"
# كتابُ الاختيار ⇐ اسمُه القصيرُ في قوس القائل، وصاحبُ الاختيار (مؤلّفُه: اسمُه القصير ومعرّفُ العالِم الذي اسمُه في السجلّ هو
# `Source.author` — يحرسه الاختبار)، وشيخُه الذي يسمّيه «شيخنا» و«شيخ الإسلام» (أو لا شيخ).
# والقائلُ الثابت «الاسم (الكتاب)» على سابقة D-207 «ابن تيمية (الاختيارات للبعلي)»: الاسمُ القصيرُ المشهور، والكتابُ في القوس
# حكايةٌ تسمّي موضعَ النسبة (INV-03) — والشيخُ أحوجُ إليه: اختيارُه هنا بنقل تلميذه لا من كتابه — وقائلٌ واحدٌ لكلّ (عالِمٍ، كتاب)
# تجتمع عليه رسومُه، فيرى حارسُ الاتّساق (‏`trust.consistency`) تناقضَه ويطابقه مفتاحُ التكرار (‏`attribution_key`).
# ⛔ كتابُ اختيارٍ ليس هنا لا يُستخرج (`run`): بالموجّه العامّ يضيع صوتُ مؤلّفه، وقائلُه الثابت قرارٌ لا يُخمَّن
#    («الاختيارات» للبعليّ صاحبُ الاختيار فيها ابنُ تيمية لا جامعُها — D-207).
IKHTIYAR_BOOKS = {
    "src:zad-al-maad": {"book": "زاد المعاد", "own": ("ابن القيّم", "alim:ibn-al-qayyim"),
                        "shaykh": ("ابن تيمية", "alim:ibn-taymiyya")},
}
# رسومُ العالِم بعد `_core` (التطبيعُ، و«ابن» ⇐ «بن»): تُقبل وحدها، أو بعد لقبٍ من ألقاب مقامه
ALIM_FORMS = {
    "alim:ibn-al-qayyim": ("بن القيم", "بن قيم الجوزيه", "بن القيم الجوزيه", "شمس الدين بن القيم",
                           "شمس الدين بن قيم الجوزيه", "ابو عبد الله بن القيم", "ابو عبد الله بن قيم الجوزيه",
                           "محمد بن ابي بكر بن قيم الجوزيه"),
    "alim:ibn-taymiyya": ("بن تيميه", "ابو العباس بن تيميه", "ابو العباس احمد بن تيميه", "احمد بن تيميه",
                          "تقي الدين بن تيميه", "تقي الدين ابو العباس بن تيميه"),
}
# وما لا يُقبل إلا بعد لقب («شيخنا أبو العباس»): «أبو العباس» وحدها كنيةُ غيره أيضاً (ابنُ سُريجٍ الشافعيّ)
ALIM_AFTER_TITLE = {"alim:ibn-taymiyya": ("ابو العباس", "تقي الدين", "تقي الدين ابو العباس")}
# ألقابُ المقام: المؤلّفُ يسمّي نفسَه بلا اسم («قلت» · «المصنف»)، ويسمّي شيخَه «شيخنا» و«شيخ الإسلام».
# ⛔ و«الشيخ» وحدها لا تُعدّ: هي في عُرف الحنابلة الموفّقُ ابنُ قدامة، فتبقى كما أعادها النموذج.
OWN_TITLES = ("المولف", "المصنف", "صاحب الكتاب", "قلت")
SHAYKH_TITLES = ("شيخنا", "شيخ الاسلام")


@dataclass(frozen=True)
class Voice:
    """صوتٌ في كتاب اختيار (D-215): صاحبُ القول بقائلٍ ثابتٍ ومعرّفِ عالِم."""
    role: str      # "own": المؤلّفُ نفسُه · "shaykh": شيخُه الذي ينقل عنه
    name: str      # «ابن القيّم»
    holder: str    # «ابن القيّم (زاد المعاد)» — القائلُ الثابت حرفاً
    alim: str      # «alim:ibn-al-qayyim»
    book: str      # «زاد المعاد»
    author: str    # اسمُ صاحب الكتاب القصير (للموجّهين)
    shaykh: str    # اسمُ شيخه القصير، أو ""


def _book_voices(sid: str) -> dict[str, Voice]:
    b = IKHTIYAR_BOOKS[sid]
    (author, own_alim), (shaykh, shaykh_alim) = b["own"], b.get("shaykh") or ("", "")
    out = {"own": Voice("own", author, f"{author} ({b['book']})", own_alim, b["book"], author, shaykh)}
    if shaykh:
        out["shaykh"] = Voice("shaykh", shaykh, f"{shaykh} ({b['book']})", shaykh_alim, b["book"], author, shaykh)
    return out


IKHTIYAR_VOICES = {sid: _book_voices(sid) for sid in IKHTIYAR_BOOKS}
VOICE_OF_HOLDER = {v.holder: v for vs in IKHTIYAR_VOICES.values() for v in vs.values()}

# النصُّ المشروط في موضع نصّ التقرير نفسِه (قبل سطر الجواب)، فالقالبُ لا يُمسّ حرفاً؛ ولا يكون المصدرُ كتابَ مذهبٍ واختيارٍ معاً
IKHTIYAR_NOTE = """⭐ **هذا الكتابُ كتابُ اختيار** (‏ikhtiyar) لا كتابُ مذهب: مؤلّفُه {author} يحكي أقوالَ غيره ثم يجزم بحكمٍ أو يرجّحه بنفسه{shaykh_clause}. فاستثناءً من قيد «الحكاية قبل الدعوى» أعلاه، في هذا الكتاب وحده:
- **جزمُ المؤلّف بحكمٍ أو ترجيحُه** بلا نسبةٍ إلى غيره («والصواب…» · «والصحيح…» · «قلت…» · «والذي نختاره…» · «وهذا أعدل الأقوال») قولٌ له: madhhab = "other"، وholder = "{own_holder}" بهذا اللفظ حرفاً.
{shaykh_line}- ⛔ **وصفُ هدي النبيّ ﷺ وفعلِه** («كان يفعل…» · «لم يكن من هديه…» · «ولم يصحّ عنه…») دليلٌ لا قول: لا تكتبه قولاً إلا إن رتّب عليه المؤلّفُ حكماً جازماً بلفظه، والمقتطفُ حينئذٍ جملةُ الحكم نفسُها لا جملةُ الوصف.
- وما يحكيه عن غيره (إمامٍ، أو مذهبٍ، أو صحابيٍّ، أو تلميذٍ، أو «الجمهور»، أو «قيل») يبقى على القيد أعلاه كما هو، ولا يحمل holder «{own_holder}»{shaykh_holder_or}.
- والمقتطفُ حرفيٌّ منسوخٌ من النصّ كما في كلّ قول، وهو جملةُ الجزم أو النقل نفسُها.
"""
IKHTIYAR_SHAYKH_LINE = """- وما ينقله عن شيخه {shaykh} («شيخنا» · «شيخ الإسلام») قولٌ لشيخه: madhhab = "other"، وholder = "{shaykh_holder}" بهذا اللفظ حرفاً.
"""

VERIFY_IKHTIYAR_PROMPT = """أنت مدقّق مستقل. أمامك مقتطف حرفيّ من كتاب «{title}»، وهو كتابُ اختيار: يحكي فيه مؤلّفُه {author} أقوالَ غيره ويجزم بحكمٍ أو يرجّحه بنفسه{shaykh_clause}، ودعوى مبنيّةٌ عليه.
المقتطف: «{excerpt}»
الدعوى: {claim} في مسألة «{question}» أن الحكم: {hukm}.
{cond}
أجب عن سؤالين منفصلين:
1. `agree`: هل **يقرّر** المقتطفُ هذا الحكمَ {voice} بلا نسبةٍ إلى غيره؟ (لا تشترط أن يسمّي المقتطفُ المؤلّفَ: المؤلّفُ يتكلّم بنفسه بلا تسمية.) وأجب false إن كان المقتطفُ وصفاً لهدي النبيّ ﷺ أو فعله لم يرتّب عليه المؤلّفُ حكماً جازماً، أو نسب الحكمَ إلى غير {who}، أو كان الحكمُ فيه غيرَ المذكور.
2. `condition_supported`: هل يذكر المقتطف القيدَ المذكور أعلاه؟ (‏null إن لم يكن للقول قيد.)
أعد JSON فقط: {{"agree": true أو false, "condition_supported": true أو false أو null, "why": "سبب قصير"}}"""

VERIFY_IKHTIYAR_BATCH_PROMPT = """أنت مدقّق مستقل. أمامك مقتطفاتٌ حرفيّة من كتاب «{title}»، وهو كتابُ اختيار: يحكي فيه مؤلّفُه {author} أقوالَ غيره ويجزم بحكمٍ أو يرجّحه بنفسه{shaykh_clause}، في مسألة «{question}»، ولكلّ مقتطفٍ دعوى أن المؤلّف يختار به حكماً أو ينقله عن شيخه.
لكلّ بندٍ أجب عن سؤالين منفصلين:
- `agree`: هل **يقرّر** المقتطفُ الحكمَ المذكور كما تقول دعواه — اختياراً للمؤلّف نفسه (جزماً أو ترجيحاً) أو نقلاً عن شيخه — بلا نسبةٍ إلى غيره؟ (لا تشترط أن يسمّي المقتطفُ المؤلّف.) وأجب false إن كان وصفاً لهدي النبيّ ﷺ أو فعله لم يرتّب عليه المؤلّفُ حكماً جازماً، أو نسب الحكمَ إلى غير صاحب الدعوى (إمامٍ أو مذهبٍ أو صحابيٍّ أو «قيل»)، أو كان اختياراً للمؤلّف والدعوى تنسبه إلى شيخه أو العكس، أو كان الحكمُ فيه غيرَ المذكور.
- `condition_supported`: هل يذكر المقتطف القيدَ المذكور؟ (‏null إن لم يكن للقول قيد.)
البنود:
{items}
أعد JSON فقط بهذا الشكل: {{"verdicts": [{{"id": "<معرّف البند>", "agree": true أو false, "condition_supported": true أو false أو null, "why": "سبب قصير"}}, …]}} — بندٌ لكلّ معرّف، بلا زيادة ولا نقص."""


def is_ikhtiyar_source(src) -> bool:
    """كتابُ اختيار (D-215): دورُه `ikhtiyar` وليس `madhhab_text` — و«الإنصاف» كتابُ مذهبٍ فيه اختيار، فحكمُه التقرير (D-202)."""
    roles = (src.get("role") or []) if isinstance(src, dict) else []
    return "ikhtiyar" in roles and "madhhab_text" not in roles


def ikhtiyar_voices(src) -> dict[str, Voice] | None:
    """صوتا كتاب الاختيار (`{"own": …, "shaykh": …}`) أو None لغيره — فالموجّهان كما كانا حرفاً (D-215)."""
    return IKHTIYAR_VOICES.get(src.get("id")) if is_ikhtiyar_source(src) else None


_PARENS = re.compile(r"\([^)]*\)|\[[^\]]*\]")
_HONORIFIC = re.compile(r"(?<![\w])(?:(?:رحمه|رحمهما|رحمهم) الله(?: تعالي)?|قدس الله (?:روحه|سره)(?: العزيز)?"
                        r"|رضي الله عنه)(?![\w])")
_MARKS = re.compile(r"[«»\"'“”:؛،,.!؟?]")
_LEAD = re.compile(r"^(?:[وف]?(?:قال|قاله|ذكره|اختاره|اختيار|كما قال)|الامام|العلامه|الحافظ|الشيخ)\s+")


def _core(holder) -> str:
    """القائلُ بلا قوسٍ ولا ترحّمٍ ولا علامةٍ ولا صدرِ حكاية («قاله شيخنا» ⇐ «شيخنا»)، و«ابن» ⇐ «بن» («أبو العباس بن تيمية»)."""
    h = normalize(holder) if isinstance(holder, str) else ""
    h = _MARKS.sub(" ", _HONORIFIC.sub(" ", _PARENS.sub(" ", h)))
    h = re.sub(r"(?<![\w])ابن(?![\w])", "بن", h)
    h = re.sub(r"\s+", " ", h).strip()
    while m := _LEAD.match(h):
        h = h[m.end():]
    return h


def _titled(h: str, titles: tuple[str, ...]) -> tuple[str, bool]:
    """ينزع من صدر القائل ألقابَ المقام ما تتابعت («شيخنا شيخ الإسلام…»)، ويقول هل نزع شيئاً."""
    titled = False
    while t := next((t for t in titles if h == t or h.startswith(t + " ")), None):
        h, titled = h[len(t):].strip(), True
    return h, titled


def ikhtiyar_holder(holder, voices: dict[str, Voice] | None) -> Voice | None:
    """صوتُ القائل في كتاب الاختيار بأيّ رسمٍ أعاده النموذج (D-215، على منوال `is_taqrir_holder`)، أو None.

    المؤلّفُ: اسمُه بأيّ رسم («ابن القيم» · «ابن قيم الجوزية» · «ابنُ القيِّم») أو لقبُه («المصنف» · «المؤلف» · «قلت» ·
    «صاحب زاد المعاد»)؛ وشيخُه: «شيخنا» و«شيخ الإسلام» وحدهما أو مع اسمه، واسمُه («ابن تيمية» · «أبو العباس بن تيمية»).
    ⛔ وما سوى ذلك يبقى كما أعاده النموذج: «شيخنا أبو الحجاج المزي» · «شيخ الإسلام الهروي» · «أبو العباس» وحدها (ابنُ سريج)
    · «الشيخ» وحدها · وقائلان معاً («ابن القيم وشيخه»)."""
    if not voices:
        return None
    h = _core(holder)
    for cand in (h, h[1:] if h.startswith("و") else ""):   # «وشيخنا»: واوُ العطف
        if not cand:
            continue
        for v in voices.values():
            titles = OWN_TITLES + (f"صاحب {normalize(v.book)}",) if v.role == "own" else SHAYKH_TITLES
            rest, titled = _titled(cand, titles)
            if (titled and not rest) or rest in ALIM_FORMS.get(v.alim, ()) \
                    or (titled and rest in ALIM_AFTER_TITLE.get(v.alim, ())):
                return v
    return None


def voice_of(holder, voices: dict[str, Voice] | None) -> Voice | None:
    """صوتُ القائل الثابت **حرفاً** في هذا الكتاب: بعد تطبيع `run` (وفي بند الطابور الذي يقرؤه الإصلاحُ وإعادةُ الاستخراج)."""
    return next((v for v in (voices or {}).values() if v.holder == holder), None)


def _shaykh_clause(v: Voice) -> str:
    return f"، وينقل اختياراتِ شيخه {v.shaykh}" if v.shaykh else ""


def ikhtiyar_note(voices: dict[str, Voice]) -> str:
    """نصُّ كتاب الاختيار في موجّه الاستخراج بصوتيه الثابتين (D-215)."""
    own, sh = voices["own"], voices.get("shaykh")
    return IKHTIYAR_NOTE.format(
        author=own.author, shaykh_clause=_shaykh_clause(own), own_holder=own.holder,
        shaykh_line=IKHTIYAR_SHAYKH_LINE.format(shaykh=sh.name, shaykh_holder=sh.holder) if sh else "",
        shaykh_holder_or=f" ولا «{sh.holder}»" if sh else "")


def _voice_claim(v: Voice) -> str:
    """الدعوى كما تُعرض على المدقّق: اختيارُ المؤلّف أو نقلُه عن شيخه."""
    return f"يختار المؤلّفُ ({v.name})" if v.role == "own" else f"ينقل المؤلّفُ عن شيخه ({v.name})"


def _voice_terms(v: Voice) -> tuple[str, str]:
    """(صفةُ التقرير المسؤول عنه، ومَن لا يُنسب الحكمُ إلى غيره) لصوت القول."""
    if v.role == "own":
        return ("اختياراً للمؤلّف نفسه — جزماً أو ترجيحاً —",
                "المؤلّف نفسه (" + ("شيخِه أو " if v.shaykh else "") + "إمامٍ أو مذهبٍ أو صحابيٍّ أو «قيل»)")
    return (f"نقلاً عن شيخ المؤلّف ({v.name}: «شيخنا» أو «شيخ الإسلام») قولاً له",
            "شيخه (المؤلّفِ نفسِه أو إمامٍ أو مذهبٍ أو صحابيٍّ أو «قيل»)")


def taqrir_madhhab(src: dict | None) -> str:
    """مذهبُ التقرير للمصدر، أو "" (D-202): `madhhab_text` بمذهبٍ معيَّن **وليس كتابَ مقارنة**.

    ⛔ كتابُ المقارنة (المغني والشرح الكبير والمحلّى) يجزم مؤلّفُه بترجيحه بين المذاهب لا بتقرير مذهبه
    (D-043: «نقلُ المغني لمذهب أحمد نصٌّ في المذهب» — والنقلُ يسمّي، فالقيدُ القديم يكفيه)، فيبقى موجّهُه كما كان."""
    if not isinstance(src, dict):
        return ""
    roles = src.get("role") or []
    m = src.get("madhhab")
    return m if "madhhab_text" in roles and "comparative" not in roles and m in MADHHAB_AR else ""


def is_taqrir_holder(holder) -> bool:
    """قائلُ التقرير بأيّ رسمٍ أعاده النموذج (بلا شكلٍ أو بهمزةٍ أخرى)."""
    return isinstance(holder, str) and normalize(holder).startswith(normalize("تقرير المؤلف"))


def extract_prompt(*, title: str, text: str, taqrir: str = "", ikhtiyar: dict[str, Voice] | None = None) -> str:
    """موجّهُ الاستخراج: القالبُ كما هو حرفاً، ويُدرج فيه نصُّ التقرير لمصدرٍ مذهبيٍّ وحده (D-202)، أو نصُّ كتاب
    الاختيار بصوتيه لكتاب اختيارٍ وحده (D-215) — في الموضع نفسِه قبل سطر الجواب."""
    template = EXTRACT_PROMPT
    note = ""
    if taqrir:
        note = TAQRIR_NOTE.format(ar=MADHHAB_AR[taqrir], code=taqrir, holder=TAQRIR_HOLDER)
    elif ikhtiyar:
        note = ikhtiyar_note(ikhtiyar)
    if note:
        template = template.replace(TAQRIR_ANCHOR, note.replace("{", "{{").replace("}", "}}") + TAQRIR_ANCHOR, 1)
    return template.format(title=title, madhhabs="|".join(MADHHABS), hukms="|".join(HUKMS),
                           sababs="|".join(SABABS), text=text)


def verify_prompt(*, title: str, excerpt: str, who: str, question: str, hukm: str, cond: str,
                  taqrir: str = "", ikhtiyar: str = "") -> str:
    """سؤالُ المدقّق عن قولٍ واحد: النسبةُ (‏`VERIFY_PROMPT` كما هو)، أو التقريرُ الجازم لقول التقرير (D-202)، أو اختيارُ
    المؤلّف ونقلُه عن شيخه لقولٍ قائلُه صوتٌ ثابتٌ في كتاب اختيار (`ikhtiyar` = القائلُ الثابت، D-215)."""
    if taqrir:
        return VERIFY_TAQRIR_PROMPT.format(title=title, ar=MADHHAB_AR[taqrir], excerpt=excerpt, question=question,
                                           hukm=hukm, cond=cond)
    if ikhtiyar:
        v = VOICE_OF_HOLDER[ikhtiyar]
        voice, owner = _voice_terms(v)
        return VERIFY_IKHTIYAR_PROMPT.format(title=title, author=v.author, shaykh_clause=_shaykh_clause(v),
                                             excerpt=excerpt, claim=_voice_claim(v), question=question, hukm=hukm,
                                             cond=cond, voice=voice, who=owner)
    return VERIFY_PROMPT.format(title=title, excerpt=excerpt, who=who, question=question, hukm=hukm, cond=cond)


def batch_verdicts(ver, *, title: str, question: str, items: list[dict], tag: str) -> dict[str, tuple[dict, str]]:
    """أحكامُ المحقّق على أقوال مسألةٍ في نداءٍ واحد: {معرّف: (الحكم، النموذج)}. ما غاب من الجواب لا يُخمَّن.

    D-202: أقوالُ التقرير (‏`taqrir` في البند) تُسأل سؤالَها في نداءٍ مستقلّ بعد أقوال النسبة، فلا يتغيّر نداءٌ
    لمسألةٍ لا تقرير فيها (كلُّ ما سوى كتب المذاهب). D-215: وأقوالُ صوتَي كتاب الاختيار (‏`ikhtiyar` في البند: القائلُ
    الثابت) في نداءٍ مستقلٍّ كذلك بعد أقوال النسبة — فلا يتغيّر نداءٌ لمسألةٍ بلا صوتٍ منهما."""
    out: dict[str, tuple[dict, str]] = {}
    for group in ([it for it in items if not it.get("taqrir") and not it.get("ikhtiyar")],
                  [it for it in items if it.get("taqrir")],
                  [it for it in items if it.get("ikhtiyar") and not it.get("taqrir")]):
        out.update(_group_verdicts(ver, title=title, question=question, items=group))
    return out


def _group_verdicts(ver, *, title: str, question: str, items: list[dict]) -> dict[str, tuple[dict, str]]:
    """المسارُ القديم حرفاً لمجموعةٍ من صنفٍ واحد (نسبةٍ أو تقريرٍ أو صوتِ كتاب اختيار)."""
    if not items:
        return {}
    taq = items[0].get("taqrir") or ""
    ikh = "" if taq else (items[0].get("ikhtiyar") or "")
    single_tag = "verify-taqrir" if taq else "verify-ikhtiyar" if ikh else "verify"

    def single(it: dict) -> tuple[dict, str]:
        return ver.ask(verify_prompt(title=title, excerpt=it["shown"], who=it["who"], question=question,
                                     hukm=it["hukm"], cond=it["cond_line"], taqrir=taq,
                                     ikhtiyar=(it.get("ikhtiyar") or "") if ikh else ""),
                       tag=f"{single_tag}:{it['qid']}")

    if len(items) == 1:
        it = items[0]
        v, vm = single(it)
        return {it["qid"]: (v, vm)}
    if taq:
        listed = "\n".join(f"[{it['qid']}] المقتطف: «{it['shown']}» — الدعوى: يقرّر المؤلّفُ لمذهبه أن الحكم: "
                            f"{it['hukm']}. {it['cond_line']}" for it in items)
        batch_prompt = VERIFY_TAQRIR_BATCH_PROMPT.format(title=title, ar=MADHHAB_AR[taq], question=question, items=listed)
        batch_tag = f"verify-taqrir-batch:{items[0]['qid'].rsplit('.', 1)[0]}"
    elif ikh:
        v0 = VOICE_OF_HOLDER[ikh]
        listed = "\n".join(f"[{it['qid']}] المقتطف: «{it['shown']}» — الدعوى: {_voice_claim(VOICE_OF_HOLDER[it['ikhtiyar']])} "
                            f"أن الحكم: {it['hukm']}. {it['cond_line']}" for it in items)
        batch_prompt = VERIFY_IKHTIYAR_BATCH_PROMPT.format(title=title, author=v0.author, shaykh_clause=_shaykh_clause(v0),
                                                           question=question, items=listed)
        batch_tag = f"verify-ikhtiyar-batch:{items[0]['qid'].rsplit('.', 1)[0]}"
    else:
        listed = "\n".join(f"[{it['qid']}] المقتطف: «{it['shown']}» — الدعوى: ينسب الكتاب إلى «{it['who']}» أن الحكم: "
                            f"{it['hukm']}. {it['cond_line']}" for it in items)
        batch_prompt = VERIFY_BATCH_PROMPT.format(title=title, question=question, items=listed)
        batch_tag = f"verify-batch:{items[0]['qid'].rsplit('.', 1)[0]}"
    out: dict[str, tuple[dict, str]] = {}
    try:
        v, vm = ver.ask(batch_prompt, tag=batch_tag)
        got = v.get("verdicts") if isinstance(v, dict) else v if isinstance(v, list) else None
        for x in got or []:
            if isinstance(x, dict) and x.get("id") in {it["qid"] for it in items}:
                out[x["id"]] = ({"agree": x.get("agree"), "condition_supported": x.get("condition_supported"),
                                 "why": x.get("why", "")}, vm)
    except Pending:
        raise   # D-266: الحالةُ تنتظر وكيلاً — ليست ردّاً معطوباً فلا تُسأل الأقوالُ فرادى في الجولة نفسها
    except Exception:  # noqa: BLE001 — ردٌّ معطوب أو حصّة: يُستكمل بالمسار الفرديّ
        pass
    for it in items:   # ما غاب حكمُه يُسأل عنه وحده — لا يُخمَّن ولا يُهمل
        if it["qid"] not in out:
            out[it["qid"]] = single(it)
    return out


def arabic_condition(bound: dict | None, raw: dict | None, variables: list[dict]) -> str:
    """
    يصوغ شرط القول بألفاظ المسألة (كما كتبها المستخرج) لا بلغة الآلة.
    المدقّق إنسانُ لغةٍ لا قارئُ JSON: عرضُ الشرط له بصيغته الرمزية كان يُفسد الحكم على النسبة.
    """
    names = {v.get("key"): (v.get("ar") or v.get("key")) for v in variables if isinstance(v, dict)}

    def one(node) -> str:
        if not isinstance(node, dict):
            return ""
        if "const" in node:
            return ""
        if "all" in node:
            return " و".join(filter(None, (one(x) for x in node["all"])))
        if "any" in node:
            return " أو ".join(filter(None, (one(x) for x in node["any"])))
        if "not" in node:
            return "ليس (" + one(node["not"]) + ")"
        if "var" in node:
            name = names.get(str(node["var"]).split(".")[-1], str(node["var"]))
            value = node.get("value")
            if value is True:
                return name
            if value is False:
                return f"عدم {name}"
            return f"{name}: {value}"
        return ""

    return one(raw if isinstance(raw, dict) else bound)


def snap(excerpt: str, pages: dict[int, str], page_hint: int | None) -> tuple[int, str] | None:
    """يلصق المقتطف بنص المخزن: مطابقة حرفية بعد التطبيع، وإلا أقرب نافذة بتشابه ≥ 0.95 تُؤخذ هي المقتطف.
    المقتطف الناتج جزء من نص المخزن نفسه، فيمرّ على متحقِّق INV-01 بلا تسامح."""
    needle = normalize(excerpt)
    if len(needle) < 8:
        return None
    # ⛔ رقمُ الصفحة من جواب النموذج قد يأتي نصّاً («12») أو معطوباً: كان `abs(int - str)` يُسقط
    #    القطعةَ كلَّها بعد أن دُفع ثمنُ استخراجها، فيُعاد النداءُ نفسُه في الشوط التالي.
    try:
        page_hint = int(page_hint) if page_hint is not None else None
    except (TypeError, ValueError):
        page_hint = None
    order = sorted(pages, key=lambda p: (p != page_hint, abs((p or 0) - (page_hint or 0))))
    for p in order:
        if needle in normalize(pages[p]):
            return p, needle
    best = (0.0, None, None)
    words = needle.split()
    for p in order:
        hay = normalize(pages[p]).split()
        n = len(words)
        for i in range(0, max(1, len(hay) - n + 1)):
            for m in (n - 1, n, n + 1):
                win = " ".join(hay[i:i + m])
                r = difflib.SequenceMatcher(None, needle, win).ratio()
                if r > best[0]:
                    best = (r, p, win)
    return (best[1], best[2]) if best[0] >= 0.95 else None


def slug(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")
    return s or "x"


SCOPE_RE = re.compile(r"^[a-z][a-z0-9]*$")


def page_of_id(entity_id: str) -> int:
    """رقمُ صفحة القطعة من معرّفٍ على صيغة `<kind>:<pack>.b<page><scope>.…` — الأرقامُ وحدها بعد `b`
    (الوسمُ `b101salaha` حين يكون للقطعة نطاق؛ كان `int(...)` يسقط عليه فتوقّف إصلاحُ الصلاة 2026-10-25)."""
    tag = entity_id.split(":", 1)[-1].split(".")[1] if "." in entity_id else ""
    m = re.match(r"b(\d+)", tag)
    if not m:
        raise ValueError(f"لا وسمَ قطعةٍ في المعرّف: {entity_id}")
    return int(m.group(1))


def chunk_tag(first_page: int, scope: str = "") -> str:
    """وسمُ القطعة في المعرّفات: `b<الصفحة>` كما كان، ويُلحق به النطاقُ إن وُجد (`b5wudu`).

    ⛔ يُلحق بالوسم ولا يُجعل مكوّناً جديداً: `repair` و`reextract` يقرآن نطاقَ المسألة من أول
    مكوّنين (`<pack>.b<page>`)، ومكوّنٌ ثالثٌ كان سيُفسد ربطَ متغيّراتها. ويبدأ بحرفٍ كي لا يلتبس
    `b5` + `12` بـ`b512`.
    """
    if scope and not SCOPE_RE.match(scope):
        raise SystemExit(f"نطاقٌ غير صالح «{scope}»: حروفٌ لاتينية صغيرة وأرقام، يبدأ بحرف")
    return f"b{first_page}{scope}"


def part_name(source_id: str, first_page: int, scope: str = "") -> str:
    """اسمُ ملفّ القطعة؛ وبلا نطاقٍ هو الاسمُ القديمُ نفسه فيبقى استئنافُ الفرائض كما هو."""
    return f"{slug(source_id.split(':')[1])}.p{first_page}{scope}"


def select_segments(segs: list[dict], kitab: str, leaves: tuple[int, int] | None = None) -> list[dict]:
    """مقاطعُ المتن في الكتاب المطلوب، مقصورةً على مدى أوراقٍ إن أُعطي (يُقصى به الفهرس)."""
    out = [s for s in segs if s["path"][0] == kitab and s["origin"] == "author"]
    if leaves is not None:
        a, z = leaves
        out = [s for s in out if s.get("leaf") is not None and a <= s["leaf"] <= z]
    return out


# D-203: ألفاظُ الترجيح في صياغة النموذج (لا في المقتطف): «ما الطريقة المعتمدة…» (الباجوري ص208) أسقط حارسَ
#   `trust` (لفظُ ترجيحٍ في نصٍّ لا يملكه قول R3+).
# D-208: **تُبدَّل ولا تُحذف**، وفي كلّ ما يصوغه النموذج (العنوانُ والسؤالُ واسمُ المتغيّر ونصوصُ قيمه): «الجانب الراجح
#   عند التعارض» (الخرشي ص230، علاماتُ الخنثى) حذفُ «الراجح» منه يُفسد المعنى، و«المقدَّم» يحفظه بلا لفظ ترجيح.
_TARJIH_SWAP = (("وعليه الفتوى", ""), ("المذهب عندهم", "قولهم"),
                ("الراجحة", "المقدَّمة"), ("الراجح", "المقدَّم"), ("راجحة", "مقدَّمة"), ("راجح", "مقدَّم"),
                ("المعتمدة", "المتَّبعة"), ("المعتمد", "المتَّبع"), ("معتمدة", "متَّبعة"), ("معتمد", "متَّبع"),
                ("المشهورة", "الشائعة"), ("المشهور", "الشائع"), ("مشهورة", "شائعة"), ("مشهور", "شائع"))
_TARJIH_RX = re.compile(r"(?<![\w])(" + "|".join(re.escape(a) for a, _ in _TARJIH_SWAP) + r")(?![\w])")
_SWAP = dict(_TARJIH_SWAP)


def strip_tarjih(text: str) -> str:
    """يبدّل ألفاظَ `trust.TARJIH_WORDS` في نصٍّ صاغه النموذج (عنوانٍ أو سؤالٍ أو اسمِ متغيّرٍ أو قيمته) بما لا يرجّح —
    لا يُستعمل على مقتطف (INV-01)."""
    out = _TARJIH_RX.sub(lambda m: _SWAP[m.group(1)], text or "")
    out = re.sub(r"\s{2,}", " ", out).strip()
    return re.sub(r"\s+([؟?.,،])", r"\1", out)


def parse_args(argv: list[str]) -> dict:
    """الموضعيّةُ كما كانت (pack source kitab [per_chunk])، والعلمان اختياريّان."""
    scope, leaves, pos = "", None, []
    deadline = float(os.environ.get("FIQHLAB_X_DEADLINE", "0") or 0)
    for x in argv:
        if x.startswith("--scope="):
            scope = x.split("=", 1)[1]
        elif x.startswith("--deadline="):   # D-178: مهلةُ الشوط بالثواني — توقّفٌ نظيفٌ بين القطع لا قطعٌ عند السقف
            deadline = float(x.split("=", 1)[1])
        elif x.startswith("--leaves="):
            a, _, z = x.split("=", 1)[1].partition("-")
            leaves = (int(a), int(z))
            if leaves[0] > leaves[1]:
                raise SystemExit(f"مدى أوراقٍ مقلوب: {x}")
        else:
            pos.append(x)
    if len(pos) < 3:
        raise SystemExit("الاستعمال: extract <pack> <source-id> <كتاب> [pages_per_chunk] [--scope=x] [--leaves=a-b]")
    chunk_tag(0, scope)  # يرفض النطاقَ الفاسدَ قبل أي نداء نموذج
    return {"pack": pos[0], "source_id": pos[1], "kitab": pos[2],
            "per_chunk": int(pos[3]) if len(pos) > 3 else 4, "scope": scope, "leaves": leaves,
            "deadline": deadline}


def normalize_variables(raw) -> list[dict]:
    """شكلُ `variables` كما يُعلنه المستخرِج: قائمةُ كائناتٍ لكلٍّ `key`. يُنقذ حتميّاً (D-181):
    - كائنٌ `{key: {...}}` ⇐ قائمةٌ بحقن `key`؛ وقيمةٌ غيرُ كائنٍ تحت المفتاح (نصٌّ أو قائمة قيم) تُحمل `type`/`values`.
    - قائمةُ نصوصٍ `["x", "y"]` ⇐ متغيّراتٌ منطقيّة بمفتاحها (الاسمُ يملؤه الإصلاح؛ بلا `ar` لا يُعلَن هنا — انظر `run`).
    - أيُّ شكلٍ آخر ⇐ قائمةٌ فارغة. لا يُخترع شيءٌ ولا يُغيَّر معنى."""
    if isinstance(raw, list):
        out = []
        for x in raw:
            if isinstance(x, dict):
                out.append(x)
            elif isinstance(x, str) and x.strip():
                out.append({"key": x.strip(), "type": "bool"})
        return out
    if isinstance(raw, dict):
        out = []
        for k, v in raw.items():
            if not isinstance(k, str) or not k.strip():
                continue
            if isinstance(v, dict):
                out.append({"key": v.get("key") or k, **{kk: vv for kk, vv in v.items() if kk != "key"}})
            elif isinstance(v, list):
                out.append({"key": k, "type": "enum", "values": [str(e) for e in v]})
            elif isinstance(v, str):
                out.append({"key": k, "type": "bool", "ar": v})
        return out
    return []


def chunk_pages(source_id: str, kitab: str, per_chunk: int, leaves: tuple[int, int] | None) -> list[list[int]]:
    """قطعُ الكتاب صفحاتاً كما تقطعها `run` حرفاً — دالّةٌ حتميّةٌ بلا نموذج تُقرأ منها البقيّة."""
    segs = select_segments(load_store(source_id), kitab, leaves)
    page_nums = sorted({s["page"] for s in segs})
    return [page_nums[i:i + per_chunk] for i in range(0, len(page_nums), per_chunk)]


def remaining(pack: str, source_id: str, kitab: str, per_chunk: int = 4, scope: str = "",
              leaves: tuple[int, int] | None = None) -> int:
    """عددُ القطع التي لم تُكتب بعد لهذا الكتاب (D-178) — يقرؤها خطُّ المصنع ليقرّر الشوطَ التالي."""
    out_dir = ROOT / "claims" / pack
    return sum(1 for ch in chunk_pages(source_id, kitab, per_chunk, leaves)
               if not (out_dir / f"{part_name(source_id, ch[0], scope)}.jsonl").exists())


def run(pack: str, source_id: str, kitab: str, per_chunk: int = 4, scope: str = "",
        leaves: tuple[int, int] | None = None, deadline: float = 0) -> dict:
    chunk_tag(0, scope)  # يرفض النطاقَ الفاسدَ قبل أي نداء نموذج
    segs = select_segments(load_store(source_id), kitab, leaves)
    if not segs:
        raise SystemExit(f"لا نص في المخزن لـ{source_id} > {kitab}" + (f" في الأوراق {leaves[0]}–{leaves[1]}" if leaves else ""))
    # D-178: المهلةُ تُفحص **بين** القطع: لا تبدأ قطعةٌ إن كان متوسّطُ ما مضى لا يتّسع قبل المهلة،
    #   فينتهي الشوطُ نظيفاً بما كتب بدل أن يقطعه سقفُ المشغّل في منتصف قطعةٍ فيضيع عملُها
    t0, durations = time.monotonic(), []
    src = next(json.loads(ln) for ln in (ROOT / "claims" / "common" / "sources.jsonl").read_text(encoding="utf-8").splitlines()
               if ln.strip() and json.loads(ln)["id"] == source_id)
    title = src["title"]
    taq = taqrir_madhhab(src)   # D-202: "" لكلّ مصدرٍ غير مذهبيّ ⇒ الموجّهان كما كانا حرفاً
    ikh = ikhtiyar_voices(src)  # D-215: صوتا كتاب الاختيار، وNone لكلّ مصدرٍ سواه ⇒ الموجّهان كما كانا حرفاً
    if is_ikhtiyar_source(src) and not ikh:
        raise SystemExit(f"⛔ {source_id} كتابُ اختيار بلا صوتٍ ثابتٍ في `extract.IKHTIYAR_BOOKS`: بالموجّه العامّ يضيع صوتُ "
                         "مؤلّفه ونقلُه عن شيخه — يُضاف قائلاه الثابتان وعالِماهما قراراً قبل استخراجه (D-215)")
    pages: dict[int, list[dict]] = {}
    for s in segs:
        pages.setdefault(s["page"], []).append(s)
    page_nums = sorted(pages)
    # D-266: بلا `FIQHLAB_EXTRACTOR` هما `Client(EXTRACTOR)` و`Client(VERIFIER, …)` كما كانا حرفاً؛ ومعه وكلاءُ الجلسة لحزمةٍ مسمّاة
    from .session_extract import chosen, clients
    if chosen():
        ext, ver = clients(pack, source_id=source_id)
    else:
        ext, ver = Client(EXTRACTOR), Client(VERIFIER, fallback=VERIFIER_FALLBACK)
    bab = f"bab:{pack}"
    out_dir = ROOT / "claims" / pack
    out_dir.mkdir(parents=True, exist_ok=True)
    review = ROOT / "qa" / "review_queue.jsonl"
    dup_log = ROOT / "qa" / DUPLICATES_LOG
    # D-202: الأقوالُ القائمة من هذا المصدر في هذه الحزمة (قطعُ النطاقات الأخرى) — فارغٌ في الاستخراج الأوّل
    existing = existing_attributions(out_dir, source_id)
    aliases = voice_aliases(existing, ikh)   # D-215: فارغٌ لكلّ مصدرٍ ليس كتابَ اختيار
    stats = {"masail": 0, "aqwal": 0, "snapped": 0, "rejected_excerpt": 0, "agreed": 0, "disputed": 0}
    # EXTRACT_SHARD="i/n": هذه العملية تأخذ القطع التي ترتيبها ≡ i (mod n) — للتوازي بلا تداخل
    shard, shards = (int(x) for x in os.environ.get("EXTRACT_SHARD", "0/1").split("/"))
    for k, ci in enumerate(range(0, len(page_nums), per_chunk)):
        if k % shards != shard:
            continue
        chunk = page_nums[ci:ci + per_chunk]
        part = part_name(source_id, chunk[0], scope)
        tag = chunk_tag(chunk[0], scope)
        out_file = out_dir / f"{part}.jsonl"
        if out_file.exists():  # استئناف
            continue
        if deadline and durations:
            # بأطول قطعةٍ مضت لا بمتوسّطها: القطعُ متفاوتةٌ (429 وجولاتُه)، والشوط 28 بلغ سقفَ المشغّل بالمتوسّط
            worst = max(durations) * 1.2
            if time.monotonic() - t0 + worst > deadline:
                print(f"⏱ المهلة {int(deadline)}ث: توقّفٌ نظيفٌ قبل {part} (أطول قطعة {int(max(durations))}ث)", flush=True)
                break
        t_chunk = time.monotonic()
        # D-212: بنودُ الطابور تُحبس حتى تُكتب القطعة: شطرٌ قُطع في منتصف قطعته (429 ⇒ `Exhausted`) كان يترك
        #   في الطابور بنوداً لأقوالٍ لم تُكتب قطّ، فإذا أُعيدت القطعةُ بمعرّفاتٍ أخرى صارت يتيمةً فأحمرَ الفحص.
        chunk_review: list[dict] = []
        rq = chunk_review.append
        # D-266: وسجلُّ التكرار يُحبس كذلك، فجولةُ المزوّد الملفّيّ التي تنتظر لا تكتب سطراً يتكرّر في الجولة التالية
        chunk_dups: list[dict] = []
        dl = chunk_dups.append
        waiting = 0   # حالاتٌ تنتظر وكيلاً في هذه القطعة (مستخرجُ الجلسة وحده يرفع `Pending`)
        text = "\n\n".join(f"[صفحة {p}]\n" + "\n".join(s["text"] for s in pages[p]) for p in chunk)
        page_text = {p: "\n".join(s["text"] for s in pages[p]) for p in chunk}
        try:
            draft, model = ext.ask(extract_prompt(title=title, text=text, taqrir=taq, ikhtiyar=ikh), tag=f"extract:{part}")
        except Pending:
            stats["pending"] = stats.get("pending", 0) + 1
            print(f"… {part}: الاستخراجُ ينتظر وكيلاً (D-266)", flush=True)
            continue
        rows: list[dict] = []
        masail = draft.get("masail", []) if isinstance(draft, dict) else draft if isinstance(draft, list) else []
        # ⛔ التصادمُ داخل القطعة (قِيس 2026-09-29): `dedupe` يُبقي أوّلَ الكيانين بالمعرّف نفسه ويُسقط
        #    الثاني صامتاً. فمتغيّران بمفتاحٍ واحدٍ وتعريفين في مسألتين صار الثاني يقرأ تعريفَ الأوّل
        #    («الخرقاء» قرأت «اجتماع زوج…» من «الأكدرية» في ص292، وقيمةُ «بنت وأخت وجد» سقطت في ص78).
        used_mids: set[str] = set()
        var_sigs: dict[str, str] = {}
        for m in (x for x in masail if isinstance(x, dict)):
            if not (m.get("title_ar") or m.get("question_ar")):
                # مسألةٌ بلا عنوانٍ ولا سؤالٍ عربيّ (المسوّدةُ أخرجت {"key":"x"} فارغةً في p23 من الوضوء 2026-10-25):
                # كان المعرّفُ اللاتينيُّ يصير عنوانَها فيحمّر حارسُ INV-11 — تُقيَّد ولا تُكتب
                rq({"why": "مسألة بلا عنوان ولا سؤال (INV-11)", "page": chunk[0], "draft": m})
                continue
            # D-202: قولُ التقرير يُثبَّت قائلُه ومذهبُه من سجلّ المصدر لا من جواب النموذج؛ ثم تُلصق المقتطفاتُ مرّةً
            #   واحدة، ويُعرف التكرارُ حتميّاً قبل أن يُكتب شيءٌ أو يُدفع ثمنُ تدقيقٍ (`attribution_key`):
            #   (أ) قولان في المسألة نفسها بالموضع والنسبة والقيد أنفسها قولٌ واحد: يبقى المسمّى (الإمامُ باسمه) قبل
            #       التقرير ثم الأوّلُ — ترتيبٌ مستقرّ لا يمسّ مصدراً بلا تقرير؛
            #   (ب) ومسألةٌ كلُّ أقوالها الحيّة قائمةٌ بموضعها ونسبتها في قطعةٍ سابقةٍ من المصدر نفسه (نطاقٌ آخر) لا تُكتب:
            #       قراءةٌ ثانيةٌ لم تأتِ بجديد؛ وإن أتت بقولٍ جديد كُتبت كاملةً (لا تُبتر معسكراتُها، INV-12)
            #       وسُجّلت مرشّحةً للدمج (`curate`، سابقة D-107) — والمعرّفاتُ القائمة لا تُمسّ (INV-08).
            drafts = [x for x in m.get("aqwal") or [] if isinstance(x, dict)]
            for q in drafts:
                if taq and is_taqrir_holder(q.get("holder")):
                    q["madhhab"], q["holder"] = taq, TAQRIR_HOLDER
                elif ikh and (heard := ikhtiyar_holder(q.get("holder"), ikh)):
                    # D-215: صوتُ المؤلّف أو شيخه بأيّ رسم ⇐ قائلُه الثابت ومذهبُه other من جدول الكتاب لا من جواب النموذج
                    #   (قبل اللصق ومفتاح التكرار وبنود الطابور، فيقرأ الإصلاحُ وإعادةُ الاستخراج القائلَ الثابت حرفاً)
                    q["madhhab"], q["holder"] = "other", heard.holder
            drafts.sort(key=lambda q: q.get("holder") == TAQRIR_HOLDER)
            snaps: dict[int, tuple[int, str] | None] = {}
            keys: dict[int, tuple] = {}
            for i, q in enumerate(drafts):
                if q.get("hukm") not in HUKMS:
                    continue
                snaps[i] = snap(q.get("excerpt", ""), page_text, q.get("page"))
                if snaps[i]:
                    key = attribution_key(locus_id(source_id, *snaps[i]),
                                          q.get("madhhab") if q.get("madhhab") in MADHHABS else "other", q["hukm"],
                                          q.get("holder"), bind(q.get("conditions") or {"const": True}, "x"))
                    if key:
                        keys[i] = key
            twin: dict[int, int] = {}
            first: dict[tuple, int] = {}
            for i, key in keys.items():
                if key in first:
                    twin[i] = first[key]
                else:
                    first[key] = i
            live = [i for i in snaps if i not in twin]
            known = {i: existing[keys[i]] for i in live if i in keys and keys[i] in existing}
            # D-215: قولٌ قائمٌ بالموضع والحكم والقيد أنفسها قائلُه رسمٌ آخرُ لصوتٍ ثابت («شيخنا» في قطعةٍ بالموجّه العامّ)
            #   ليس «قائماً» — القائلُ الثابت قراءةٌ أصحّ فتُكتب المسألة — لكنّ المسألةَ مرشّحةٌ للدمج به (‏`renamed`)
            renamed = {i: aliases[keys[i]] for i in live if i in keys and i not in known and keys[i] in aliases}
            if live and len(known) == len(live):
                stats["known_masail"] = stats.get("known_masail", 0) + 1
                dl({"why": "مسألةٌ أقوالُها كلُّها قائمةٌ بموضعها ونسبتها — لم تُكتب (D-202)",
                                 "run": part, "key": m.get("key", ""), "question": m.get("question_ar", ""),
                                 "existing": sorted({v for v in known.values()})})
                continue
            base_mid = f"masala:{pack}.{tag}.{slug(m.get('key', ''))}"  # الصفحة تمنع تصادم المفاتيح بين القطع
            mid, dup = base_mid, 1
            while mid in used_mids:  # مسألتان بمفتاحٍ واحد في القطعة: الثانية لا تُسقط بل تُرقَّم
                dup += 1
                mid = f"{base_mid}.{dup}"
            used_mids.add(mid)
            var_ids, remap = [], {}
            # D-181: المسوّدةُ قد تُخرج `variables` كائناً {key: {...}} أو تحت اسمٍ آخر (`vars`)، وكانت تسقط صامتةً
            #   فتبقى الشروطُ تقرأ متغيّراتٍ لم تُعلَن (253 قولاً في طابور الصلاة، `masala_vars: []` دائماً — جردُ 2026-10-25).
            #   الإنقاذُ حتميّ: حقنُ `key` من مفتاح الكائن بلا تغييرٍ في المعنى؛ ويُثبَّت الشكلُ الخام في بند الطابور عند الشرود.
            raw_vars = m.get("variables") if m.get("variables") is not None else m.get("vars")
            variables_shape = f"{type(raw_vars).__name__}:{len(raw_vars) if hasattr(raw_vars, '__len__') else 0}"
            m["variables"] = normalize_variables(raw_vars)
            for v in (x for x in m.get("variables") or [] if isinstance(x, dict)):
                if not (v.get("ar") or v.get("en")):
                    # متغيّرٌ بلا اسمٍ بأيّ لغة (وقع في p15/p17 من الوضوء 2026-10-25): لا يُعلَن، فأقوالُه
                    # تُقيَّد «شرطاً يقرأ متغيّراً ليس من المسألة» ويسمّيه الإصلاحُ (D-045) لا الاستخراج
                    rq({"why": "متغيّر بلا اسم (INV-11)", "masala": f"masala:{pack}.{tag}.{slug(m.get('key', ''))}",
                                    "draft": v})
                    continue
                vid = f"var:{pack}.{tag}.{slug(v.get('key', ''))}"  # نطاق القطعة
                sig = variable_signature(v)
                if var_sigs.setdefault(vid, sig) != sig:
                    # المفتاحُ نفسُه بتعريفٍ آخر: يُنسب المتغيّرُ إلى مسألته، ويُعاد ربطُ شروطها إليه
                    own = masala_scoped_var(vid, mid, pack, tag)
                    remap[vid], vid = own, own
                    var_sigs.setdefault(vid, sig)
                var_ids.append(vid)
                rows.append({"entity": "Variable", "id": vid, "name_key": f"text:{vid[4:]}.name",
                             "type": v.get("type") if v.get("type") in ("bool", "enum", "int") else "bool",
                             **({"values": [str(x) for x in v["values"]]} if v.get("values") else {}),
                             **({"role": v["role"]} if v.get("role") in ("shart", "mani", "sabab") else {})})
                rows += texts(vid, f"{vid[4:]}.name", "name", strip_tarjih(v.get("ar", "")), v.get("en", ""))
                rows += value_texts(vid, v)
            rows.append({"entity": "Masala", "id": mid, "bab_id": bab, "title_key": f"text:{mid[7:]}.title",
                         "question_key": f"text:{mid[7:]}.q", "status": "active", "variables": sorted(set(var_ids))})
            m.setdefault("title_ar", m.get("question_ar") or mid)
            m.setdefault("question_ar", m["title_ar"])
            # D-203: العنوانُ والسؤالُ صياغةُ النموذج لا مقتطف — فلا يحملان لفظَ ترجيح (INV-03)
            m["title_ar"], m["question_ar"] = strip_tarjih(m["title_ar"]), strip_tarjih(m["question_ar"])
            rows += texts(mid, f"{mid[7:]}.title", "title", m.get("title_ar", ""), m.get("title_en", ""))
            rows += texts(mid, f"{mid[7:]}.q", "question", m.get("question_ar", ""), m.get("question_en", ""))
            stats["masail"] += 1
            # سببُ الخلاف: كان يُطلب من النموذج ثم يُهمل (D-094)؛ لا يُكتب إلا ما وافق عليه المحقّق
            sb = m.get("sabab") if isinstance(m.get("sabab"), dict) else None
            if sb and sb.get("type") in SABABS and sb["type"] != "other":
                got = snap(sb.get("excerpt", ""), page_text, sb.get("page"))
                sseg = next((sg for sg in pages[got[0]] if got[1] in normalize(sg["text"])), None) if got else None
                if not sseg:
                    rq({"why": "مقتطف سبب الخلاف غير موجود في النص (INV-01)", "masala": mid, "draft": sb})
                else:
                    shown_sb = literal(got[1], sseg["text"]) or got[1]
                    try:
                        ok, sv, svm = judge(ver, title=title, excerpt=shown_sb, question=m.get("question_ar", ""),
                                            sabab_type=sb["type"], tag=f"verify:sabab:{mid}")
                    except Pending:
                        waiting += 1
                        ok, sv, svm = False, None, ""
                    stats["sabab"] = stats.get("sabab", 0) + ok
                    if ok:
                        rows += sabab_rows(mid=mid, sabab_type=sb["type"], excerpt=shown_sb, page=got[0], vol=sseg.get("vol"),
                                           path=sseg["path"], source_id=source_id, model=model,
                                           version="m3.v1", run=part, vmodel=svm)
                    else:
                        rq({"why": SABAB_REJECTED, "masala": mid, "excerpt": shown_sb,
                                        "type": sb["type"], "verifier": sv, "model": svm})
            if known or renamed:   # (ب) قراءةٌ جديدةٌ لمسألةٍ قائمة أتت بجديد: تُكتب كاملةً وتُسجَّل مرشّحةً للدمج
                dl({"why": "مسألةٌ في نطاقٍ جديد تشارك مسألةً قائمةً مواضعَ أقوالها — مرشّحةٌ للدمج (D-202)",
                                 "run": part, "masala": mid,
                                 "existing": sorted({v for v in known.values()} | {v for v in renamed.values()}),
                                 # D-215: القائمُ الذي قائلُه رسمٌ لصوتٍ ثابت صار بقائله الثابت هنا — يُقاعَد بعد الدمج
                                 **({"renamed": sorted({v for v in renamed.values()})} if renamed else {})})
            seen: dict[str, int] = {}
            pending: list[dict] = []
            for i, q in enumerate(drafts):
                madhhab = q.get("madhhab") if q.get("madhhab") in MADHHABS else "other"
                hukm = q.get("hukm") if q.get("hukm") in HUKMS else None
                if not hukm:
                    continue
                if i in twin:   # (أ) القولُ نفسُه مكرَّراً في المسألة نفسها: لا يُكتب ولا يستهلك رقماً
                    stats["duplicate"] = stats.get("duplicate", 0) + 1
                    dl({"why": "قولٌ مكرّرٌ بموضعه ونسبته في المسألة نفسها — بقي الأوّل (D-202)",
                                     "run": part, "masala": mid, "draft": q, "kept": drafts[twin[i]]})
                    continue
                n = seen[madhhab] = seen.get(madhhab, 0) + 1
                qid = f"qawl:{mid[7:]}.{madhhab}" + (f".{n}" if n > 1 else "")
                stats["aqwal"] += 1
                snapped = snaps.get(i)
                if not snapped:
                    stats["rejected_excerpt"] += 1
                    rq({"why": "مقتطف غير موجود في النص (INV-01)", "qawl": qid, "draft": q, "model": model})
                    continue
                page, excerpt = snapped
                seg = next((sg for sg in pages[page] if excerpt in normalize(sg["text"])), None)
                if seg is None:  # المقتطف يعبر حدّ مقطعين (عنوان بينهما): لا موضع واحد له
                    stats["rejected_excerpt"] += 1
                    rq({"why": "مقتطف يعبر عنواناً", "qawl": qid, "excerpt": excerpt})
                    continue
                stats["snapped"] += 1
                shown = literal(excerpt, seg["text"]) or excerpt   # المقتطف بنصّ الطبعة لا بتطبيعه
                who = q.get("holder") or madhhab
                cond = remap_vars(bind(q.get("conditions") or {"const": True}, f"{pack}.{tag}"), remap)
                if cond is None or not expr_vars(cond) <= set(var_ids):
                    # يُسمّى المتغيّر الغريب بنصّه: «شرطٌ غريب» بلا اسمٍ لا يُعالَج
                    stray = sorted(expr_vars(cond) - set(var_ids)) if cond is not None else []
                    rq({"why": "شرط يقرأ متغيّراً ليس من المسألة", "qawl": qid,
                                    "stray_vars": stray, "masala_vars": sorted(var_ids),
                                    "variables_shape": variables_shape, "draft": q})
                    stats["rejected_excerpt"] += 1
                    continue
                # القيد يُعرض بألفاظ المسألة لا بلغة الآلة، ويُسأل عنه **منفصلاً** عن النسبة:
                # خلطُهما كان يُنتج اعتراضاً على دعوى النسبة لأن المقتطف لم يذكر شرطاً مصاغاً JSON.
                cond_ar = arabic_condition(cond, q.get("conditions"), m.get("variables") or [])
                # D-215: صوتُ كتاب الاختيار (القائلُ الثابت بعد التطبيع أعلاه) يُسأل عنه المدقّقُ سؤالَه ويُكتب بمعرّف عالِمه
                voice = voice_of(q.get("holder"), ikh) if madhhab == "other" else None
                if voice:
                    stats["ikhtiyar"] = stats.get("ikhtiyar", 0) + 1
                pending.append({"qid": qid, "mid": mid, "madhhab": madhhab, "holder": q.get("holder") or "",
                                "hukm": hukm, "cond": cond, "excerpt": excerpt, "page": page, "seg": seg,
                                "shown": shown, "who": who,
                                # D-202: قولُ التقرير يُسأل عنه المدقّقُ سؤالَه (الجزم بلا نسبةٍ إلى غير المذهب)
                                "taqrir": taq if taq and madhhab == taq and q.get("holder") == TAQRIR_HOLDER else "",
                                "ikhtiyar": voice.holder if voice else "", "alim_id": voice.alim if voice else None,
                                "cond_line": (f"القيد المذكور مع القول: {cond_ar}" if cond_ar else "ولا قيد مع هذا القول.")})
            # أقوالُ المسألة في نداءٍ واحد (وما غاب حكمُه يُسأل عنه وحده)
            try:
                verdicts = batch_verdicts(ver, title=title, question=m.get("question_ar", ""), items=pending,
                                          tag=f"verify-batch:{mid}")
            except Pending:
                # D-266: تُجمع حالاتُ تحقّق القطعة كلِّها في جولةٍ واحدة، ثم لا تُكتب القطعةُ حتى تُجاب
                waiting += 1
                continue
            for it in pending:
                verdict, vmodel = verdicts[it["qid"]]
                # رأيُ المدقّق في القيد يُسجَّل ولا يُسقط النسبة: قيدٌ لا يذكره المقتطف قد يكون
                # مأخوذاً من سياق المسألة، وحكمُه إلى الإنسان (M3.6). والصفوفُ من `claim_rows`
                # وحدها — موضعُ الرتبة الواحد لمسارات المصنع كلّها (كانت هنا نسخةٌ ثانيةٌ منه).
                agree = affirmed((verdict or {}).get("agree"))
                stats["agreed" if agree else "disputed"] += 1
                rows += claim_rows(qid=it["qid"], mid=it["mid"], madhhab=it["madhhab"], holder=it["holder"],
                                   hukm=it["hukm"], cond=it["cond"], excerpt=it["excerpt"], page=it["page"],
                                   seg=it["seg"], source_id=source_id, model=model, run=part, vmodel=vmodel,
                                   verdict=verdict, alim_id=it["alim_id"])
                if not agree:
                    rq({"why": "النموذج الثاني لم يوافق", "qawl": it["qid"], "excerpt": it["shown"],
                                    "verifier": verdict, "model": vmodel})
        if waiting:
            # D-266: قطعةٌ ناقصةُ التحقّق لا تُكتب (ولا طابورُها ولا سجلُّ تكرارها) — تُعاد بعد استيراد الأجوبة
            stats["pending"] = stats.get("pending", 0) + waiting
            print(f"… {part}: {waiting} حالةَ تحقّقٍ تنتظر وكيلاً (D-266)", flush=True)
            continue
        out_file.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in dedupe(rows)), encoding="utf-8")
        for r in chunk_review:      # D-212: بعد كتابة القطعة لا قبلها
            append(review, r)
        for r in chunk_dups:
            append(dup_log, r)
        durations.append(time.monotonic() - t_chunk)
        print(f"✓ {part}: {stats}", flush=True)
    stats["remaining"] = remaining(pack, source_id, kitab, per_chunk, scope, leaves)
    print(f"تبقّى من {kitab}: {stats['remaining']} قطعة", flush=True)
    return stats


def bind(e, pack: str):
    """يربط مفاتيح المتغيّرات في شرط النموذج بمعرّفاتها في الرسم؛ الصيغة المعطوبة ترجع None."""
    if not isinstance(e, dict):
        return None
    if "var" in e:
        if e.get("op") not in ("eq", "ne", "in", "lt", "le", "gt", "ge", "has") or "value" not in e:
            return None
        return {"var": f"var:{pack}.{slug(str(e['var']).split('.')[-1].split(':')[-1])}", "op": e["op"], "value": e["value"]}
    for k in ("all", "any"):
        if k in e:
            items = [bind(x, pack) for x in e[k] or []]
            return None if any(i is None for i in items) else {k: items}
    if "not" in e:
        inner = bind(e["not"], pack)
        return None if inner is None else {"not": inner}
    if "const" in e:
        return {"const": bool(e["const"])}
    return None


def variable_signature(v: dict) -> str:
    """ما يجعل متغيّرين «واحداً»: النوعُ والقيمُ والدورُ والاسمان ونصوصُ القيم. تكرارٌ مطابقٌ مشتركٌ مقبول."""
    keys = ("type", "values", "role", "ar", "en", "values_ar", "values_en")
    return json.dumps({k: v.get(k) for k in keys}, ensure_ascii=False, sort_keys=True, default=str)


def masala_scoped_var(vid: str, mid: str, pack: str, tag: str) -> str:
    """`var:<pack>.<tag>.<key>` ← `var:<pack>.<tag>.<ذيل المسألة>.<key>` (متغيّرٌ يخصّ مسألته)."""
    prefix = f"{pack}.{tag}."
    return f"var:{prefix}{mid[len('masala:') + len(prefix):]}.{vid[len('var:') + len(prefix):]}"


def remap_vars(expr, remap: dict[str, str]):
    """يستبدل معرّفات المتغيّرات في الشرط؛ الشرطُ المعطوب (None) يبقى None."""
    if not remap or not isinstance(expr, dict):
        return expr
    if "var" in expr:
        return dict(expr, var=remap.get(expr["var"], expr["var"]))
    for k in ("all", "any"):
        if k in expr:
            return {k: [remap_vars(x, remap) for x in expr[k]]}
    if "not" in expr:
        return {"not": remap_vars(expr["not"], remap)}
    return expr


def bind_to_masala(cond, masala: dict):
    """لأدوات الإصلاح: شرطٌ رُبط بنطاق القطعة يُعاد إلى متغيّر المسألة الخاصّ إن كان لها (انظر `run`)."""
    mine = set(masala.get("variables", []))
    if not isinstance(cond, dict):
        return cond
    tail = masala["id"][len("masala:"):].split(".", 2)
    if len(tail) < 3:
        return cond
    remap = {}
    for v in expr_vars(cond):
        if v in mine:
            continue
        own = masala_scoped_var(v, masala["id"], tail[0], tail[1])
        if own in mine:
            remap[v] = own
    return remap_vars(cond, remap)


def texts(owner: str, key: str, kind: str, ar: str, en: str) -> list[dict]:
    out = []
    for lang, body in (("ar", ar), ("en", en)):
        if body:
            out.append({"entity": "Text", "id": f"text:{key}.{lang}", "key": f"text:{key}", "owner_ref": owner,
                        "kind": kind, "lang": lang, "level": "student", "body": body,
                        "provenance": "machine" if lang == "en" else "machine+verified", "source_lang": "ar"})
    return out


def claim_rows(*, qid: str, mid: str, madhhab: str, holder: str, hukm: str, cond: dict,
               excerpt: str, page: int, seg: dict, source_id: str,
               model: str, run: str, vmodel: str, verdict: dict | None,
               table_scope: str | None = None, version: str = "m3.v1", alim_id: str | None = None) -> list[dict]:
    """صفوفُ القول الواحد بعد تحقّقه: موضعٌ ودعوى وقولٌ وجدولُ قرارٍ عند الموافقة.

    ‏`alim_id` (D-215): العالِمُ صاحبُ القول بمعرّفه لصوتَي كتاب الاختيار (المخطط يقرّه منذ D-135)؛ وبلاه — كلُّ ما سواهما —
    صفُّ القول كما كان حرفاً.

    ⛔ **الرتبة تُكتب هنا وحدها** لكل مسارات المصنع (استخراجٌ وإصلاحٌ وإعادةُ استخراج):
    R1 عند موافقة المدقّق وR0 عند نزاعه، والدعوى `active` أو `disputed`. وكان هذا
    محسوباً في كل مسارٍ على حدة، فكلُّ تشديدٍ للقاعدة يحتاج تعديلَ ثلاثة مواضع.

    ⛔ ونطاقُ جدول القرار من معرّف القول (‏`madhhab.n` للقول الثاني فما بعده): كان الافتراضيّ
    المذهبَ وحده، فيصطدم جدولُ القول الثاني بجدول الأوّل ويُسقطه الدمجُ صامتاً — قولٌ متَّفقٌ عليه
    بلا صفٍّ في جدول القرار (قِيس 2026-09-29: خمسةُ أقوالٍ من `repair`).
    ⛔ والموافقةُ `true` صريحةٌ وحدها (‏`llm.affirmed`)، والمقتطفُ يُكتب بنصّ الطبعة (‏`seg["text"]`)
    والمعرّفُ من تطبيعه — فلا يتبدّل معرّفُ موضعٍ قائم.
    """
    agree = affirmed((verdict or {}).get("agree"))
    cond_ok = (verdict or {}).get("condition_supported")
    who = holder or madhhab
    fam = extractor_family(model)
    norm = normalize(excerpt)
    shown = literal(norm, seg.get("text", "")) or excerpt
    lid = locus_id(source_id, page, excerpt)
    cid = "claim:" + hashlib.sha1(f"{lid}|{qid}".encode()).hexdigest()[:16]  # دعوى لكل قول ولو اشتركا في المقتطف
    rows = [
        {"entity": "Locus", "id": lid, "source_id": source_id, "path": seg["path"],
         # D-274: الجزءُ من مقطع المخزن حين يحمله (مجلّدٌ ثانٍ للمصدر نفسه) — وبلاه صفُّ الموضع كما كان حرفاً
         **({"vol": seg["vol"]} if seg.get("vol") is not None else {}), "page": page,
         "excerpt": shown, "excerpt_hash": excerpt_hash(shown)},
        {"entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": qid,
         "statement": f"{who}: {hukm}", "locus_ids": [lid],
         "extractor": {"model": model, "version": version, "run": run},
         # D-266: وسمُ عائلة المستخرج لعائلة الجلسة وحدها — وعليه تقوم الحواجز؛ وكلُّ مستخرجٍ سواها صفُّه كما كان حرفاً
         **({"extractor_family": fam} if fam else {}),
         "verifier": {"models": [vmodel], "agree": agree,
                      **({"condition_supported": cond_ok} if isinstance(cond_ok, bool) else {})},
         "trust": "R1" if agree else "R0", "status": "active" if agree else "disputed"},
        {"entity": "Qawl", "id": qid, "masala_id": mid, "madhhab": madhhab,
         **({"holder": holder} if holder else {}), **({"alim_id": alim_id} if alim_id else {}),
         "rank_in_madhhab": "unknown",
         "ruling": {"hukm": hukm, "conditions": cond}, "trust": "R1" if agree else "R0",
         "claims": [cid]},
    ]
    if agree:
        rows.append({"entity": "DecisionTable", "masala_id": mid, "source_scope": table_scope or table_scope_of(qid, madhhab),
                     "rows": [{"when": cond, "then": hukm, "qawl_id": qid}], "default": "UNKNOWN"})
    return rows


def extractor_family(model: str) -> str | None:
    """`"claude"` لمستخرج الجلسة (D-266)، وNone لكلّ ما سواه — فلا يتغيّر صفُّ دعوى Gemini حرفاً."""
    try:
        return "claude" if model_family(str(model)) == "claude" else None
    except ValueError:
        return None


def locus_id(source_id: str, page: int, excerpt: str) -> str:
    """معرّفُ الموضع كما يكتبه `claim_rows`: المصدرُ والصفحةُ والمقتطفُ المطبَّع — فالمقتطفُ نفسُه موضعٌ واحد."""
    return "loc:" + hashlib.sha1(f"{source_id}|{page}|{normalize(excerpt)}".encode()).hexdigest()[:16]


def _cond_shape(cond) -> str | None:
    """شكلُ القيد بلا نطاق القطعة: معرّفُ المتغيّر يُختصر إلى مفتاحه الأخير (‏`var:faraid.b194.radd` ⇐ `radd`)،
    فيُقارَن قيدُ قراءتين للمسألة نفسها في نطاقين. والقيدُ المعطوبُ لا يطابق شيئاً."""
    def strip(e):
        if not isinstance(e, dict):
            return e
        if "var" in e:
            return dict(e, var=str(e["var"]).rsplit(".", 1)[-1])
        return {k: ([strip(x) for x in v] if isinstance(v, list) else strip(v)) for k, v in e.items()}
    return None if cond is None else json.dumps(strip(cond), ensure_ascii=False, sort_keys=True, default=str)


def attribution_key(lid: str, madhhab: str, hukm: str, holder: str | None, cond) -> tuple | None:
    """مفتاحُ «القول نفسه من الموضع نفسه» (D-202) على سابقة التعاضد (`corroborate`): المذهبُ نفسُه والحكمُ نفسُه،
    وصاحبُه نفسُه إن كان other — ومعها الموضعُ نفسُه والقيدُ نفسُه. ‏None لقيدٍ معطوب (لا يطابق شيئاً)."""
    shape = _cond_shape(cond)
    if shape is None:
        return None
    return (lid, madhhab, hukm, normalize(holder or "") if madhhab == "other" else "", shape)


DUPLICATES_LOG = "extract_duplicates.jsonl"


def existing_attributions(out_dir: Path, source_id: str) -> dict[tuple, tuple[str, str]]:
    """{مفتاح النسبة: (القول، المسألة)} لأقوالٍ حيّةٍ في قطعٍ مكتوبةٍ من المصدر نفسه في الحزمة (D-202).

    منه يُعرف أنّ القراءةَ في نطاقٍ جديد (`--scope=taqrir`) أعادت قولاً قائماً بموضعه ونسبته. المتقاعدُ
    (دعوى أو مسألة) تاريخٌ لا يُعدّ قائماً، فقراءتُه الجديدة تُكتب."""
    rows = []
    for f in sorted(out_dir.glob(f"{slug(source_id.split(':', 1)[1])}.p*.jsonl")):
        rows += [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
    claims = {r["id"]: r for r in rows if r.get("entity") == "Claim"}
    retired = {r["id"] for r in rows if r.get("entity") == "Masala" and r.get("status") == "retired"}
    out: dict[tuple, tuple[str, str]] = {}
    for q in (r for r in rows if r.get("entity") == "Qawl" and r.get("masala_id") not in retired):
        ruling = q.get("ruling") or {}
        for cid in q.get("claims", []):
            k = claims.get(cid)
            if not k or k.get("status") == "retired":
                continue
            for lid in k.get("locus_ids", []):
                key = attribution_key(lid, q.get("madhhab"), ruling.get("hukm"), q.get("holder"),
                                      ruling.get("conditions"))
                if key:
                    out.setdefault(key, (q["id"], q["masala_id"]))
    return out


def voice_aliases(existing: dict[tuple, tuple[str, str]], voices: dict[str, Voice] | None) -> dict[tuple, tuple[str, str]]:
    """مفاتيحُ الأقوال القائمة (`existing_attributions`) التي قائلُها رسمٌ آخرُ لصوتٍ ثابت، بقائله الثابت (D-215).

    قطعُ الموجّه العامّ كتبت «شيخنا» و«شيخ الإسلام ابن تيمية»… قائلين؛ والقراءةُ بالنطاق الجديد تكتب «ابن تيمية (زاد المعاد)».
    فلا يُعدّ القديمُ «قائماً» (لو عُدّ لما كُتب القائلُ الثابت أبداً وبقي القائلُ الذي لا يُعرف)، بل تُسجَّل مسألتُه مرشّحةً
    للدمج بالجديدة — ولا يُمسّ القديم (INV-08)."""
    out: dict[tuple, tuple[str, str]] = {}
    for (lid, madhhab, hukm, holder, shape), val in existing.items():
        if madhhab == "other" and (v := ikhtiyar_holder(holder, voices)) and normalize(v.holder) != holder:
            out.setdefault((lid, "other", hukm, normalize(v.holder), shape), val)
    return out


def table_scope_of(qid: str, madhhab: str) -> str:
    """نطاقُ جدول القرار لقول: المذهب، ومعه رقمُ القول إن كان الثانيَ فما بعده (كما في الاستخراج والمراجعة)."""
    tail = qid.rsplit(".", 1)[-1]
    return madhhab + (f".{tail}" if tail.isdigit() else "")


def value_texts(vid: str, v: dict) -> list[dict]:
    """نصوصُ قيم المتغيّر المعدود بلغتيها (INV-11).

    القيمةُ تُعرض للمستخدم نصّاً لا رمزاً لاتينياً: «قاعدة القسمة: بالتفاضل» لا `tafdil`.
    والمفتاحُ هو مفتاحُ اسم المتغيّر مضافاً إليه `.value.<القيمة>` — كما يطلبه المحرك
    (‏`Search.conditions`)، فلا يُفترض شكلُ المعرّف في موضعين.
    """
    ar = v.get("values_ar") if isinstance(v.get("values_ar"), dict) else {}
    ar = {k: strip_tarjih(str(x or "")) for k, x in ar.items()}   # D-208: صياغةُ النموذج بلا لفظ ترجيح
    en = v.get("values_en") if isinstance(v.get("values_en"), dict) else {}
    out: list[dict] = []
    for raw in (v.get("values") or []):
        val = str(raw)
        out += texts(vid, f"{vid[4:]}.name.value.{val}", "name",
                     str(ar.get(val, "") or ""), str(en.get(val, "") or ""))
    return out


def dedupe(rows: list[dict]) -> list[dict]:
    seen, out = set(), []
    for r in rows:
        k = (r["entity"], r.get("id") or json.dumps(r, sort_keys=True, ensure_ascii=False))
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


def append(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    print(run(**parse_args(sys.argv[1:])))
