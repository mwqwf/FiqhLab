"""يبني مدوّنة المحلِّل الحتميّ للوصف الحرّ (MW.6 · P-015 §هـ(٢)): `corpus.jsonl`.

قسمان:
  ١. صيغٌ مكتوبةٌ باليد (`hand`): صيغُ كتب الفرائض («زوجٌ وأمٌّ وأختٌ شقيقة») وصيغُ العامّة،
     وفخاخُ الدقّة (النفي، الموتُ قبله، ضميرٌ يعود على غيره، الموصى له، قرابةٌ غيرُ مدعومة).
  ٢. صيغٌ مولّدة (`gen`) من قوالب: افتتاحٌ بجنس المتوفّى × ورثةٌ بصيغٍ متعدّدة (أرقامٌ لاتينية
     وعربية-هندية وكلمات، مفردٌ ومثنّى وجمع، بضميرٍ وبلا ضمير) × ذيلُ مال.

⛔ المخرجُ المتوقّع يُحسب هنا من **البنية التي ولّدت النصّ**، لا من المحلِّل؛ فلا يُصحَّح
المتوقَّعُ ليوافق المحلِّل. والبذرةُ ثابتة فالملفُّ حتميّ.

تشغيل: python qa/fixtures/faraid_nlu/build_corpus.py
"""
from __future__ import annotations

import json
import random
from pathlib import Path

OUT = Path(__file__).with_name("corpus.jsonl")


def case(text, deceased=None, heirs=None, asks=(), estate=None, debt=None, bequest=None, share=None, funeral=None, currency=None):
    return {
        "text": text, "deceased": deceased, "heirs": heirs or {}, "asks": list(asks),
        "estate": estate, "debt": debt, "bequest": bequest, "bequest_share": share, "funeral": funeral, "currency": currency,
    }


M, F = "MALE", "FEMALE"

HAND = [
    # ── صيغُ كتب الفرائض ──
    case("زوج وأم وأخت شقيقة", F, {"HUSBAND": 1, "MOTHER": 1, "FULL_SISTER": 1}),
    case("زوجة وأم وأب", M, {"WIFE": 1, "MOTHER": 1, "FATHER": 1}),
    case("زوج وأبوان", F, {"HUSBAND": 1, "FATHER": 1, "MOTHER": 1}),
    case("هلك هالك عن بنت وبنت ابن وأخت شقيقة", M, {"DAUGHTER": 1, "SON_DAUGHTER": 1, "FULL_SISTER": 1}),
    case("ماتت عن زوج وأم وأخوين لأم وأخ شقيق", F, {"HUSBAND": 1, "MOTHER": 1, "MAT_SIBLING": 2, "FULL_BROTHER": 1}),
    case("توفي عن زوجة وثلاثة أبناء وبنتين وأم، وترك 120 ألف ريال وعليه دين 20 ألفاً", M,
         {"WIFE": 1, "SON": 3, "DAUGHTER": 2, "MOTHER": 1}, estate=120000, debt=20000, currency="RIYAL"),
    case("توفيت امرأة عن زوجها وابنها وبنتيها", F, {"HUSBAND": 1, "SON": 1, "DAUGHTER": 2}),
    case("مات رجل وترك زوجتين وأربع بنات وعماً شقيقاً", M, {"WIFE": 2, "DAUGHTER": 4, "FULL_UNCLE": 1}),
    case("توفي رجل عن أب وأم وابن وبنت", M, {"FATHER": 1, "MOTHER": 1, "SON": 1, "DAUGHTER": 1}),
    case("ماتت امرأة عن زوج وبنت وأخ لأب", F, {"HUSBAND": 1, "DAUGHTER": 1, "PAT_BROTHER": 1}),
    case("توفي عن أم وجد لأب وأخ شقيق", M, {"MOTHER": 1, "GRANDFATHER": 1, "FULL_BROTHER": 1}),
    case("زوج وأم وإخوة لأم وأخ شقيق", F, {"HUSBAND": 1, "MOTHER": 1, "FULL_BROTHER": 1}, asks=["COUNT"]),
    case("بنتان وأم وعم شقيق", None, {"DAUGHTER": 2, "MOTHER": 1, "FULL_UNCLE": 1}),
    case("زوجة وأخت شقيقة وأخت لأب وأخ لأم", M, {"WIFE": 1, "FULL_SISTER": 1, "PAT_SISTER": 1, "MAT_SIBLING": 1}),
    case("جدة لأم وجدة لأب وابن", None, {"GRANDMOTHER_MAT": 1, "GRANDMOTHER_PAT": 1, "SON": 1}),
    # ── الغموض: يُسأل ولا يُملأ ──
    case("توفي عن جدة وأخ", M, {}, asks=["GRANDMOTHER_SIDE", "BROTHER_KIND"]),
    case("توفي عن زوجة وأولاد", M, {"WIFE": 1}, asks=["CHILD_SEX"]),
    case("توفي عن ابن أخ وعم", M, {}, asks=["NEPHEW_KIND", "UNCLE_KIND"]),
    case("توفي عن أم وأخت وعمة", M, {"MOTHER": 1}, asks=["SISTER_KIND", "AUNT_KIND"]),
    case("توفي عن خال وخالة", M, {}, asks=["MAT_UNCLE_KIND", "MAT_AUNT_KIND"]),
    case("توفي عن حفيد وحفيدة", M, {}, asks=["GRANDCHILD_LINE", "GRANDCHILD_LINE"]),
    case("توفي عن جد وجدة", M, {}, asks=["GRANDFATHER_SIDE", "GRANDMOTHER_SIDE"]),
    case("توفي عن أبناء وبنات", M, {}, asks=["COUNT", "COUNT"]),
    case("توفي عن أخ غير شقيق وأم", M, {"MOTHER": 1}, asks=["BROTHER_KIND"]),
    case("توفي عن زوجة وأب وأم وأخوة", M, {"WIFE": 1, "FATHER": 1, "MOTHER": 1}, asks=["BROTHER_KIND"]),
    case("مات وساب مراته وتلات عيال", M, {"WIFE": 1}, asks=["CHILD_SEX"]),
    case("توفي عن بنت أخ وابن أخت", M, {}, asks=["NIECE_KIND", "SISTER_CHILD_KIND"]),
    case("توفي عن ابن عم وزوجة", M, {"WIFE": 1}, asks=["COUSIN_KIND"]),
    # ── الحمل والمفقود والخنثى ──
    case("توفي رجل عن زوجته الحامل وابن", M, {"WIFE": 1, "SON": 1}, asks=["HAML"]),
    case("توفي عن أم وابن مفقود وبنت", M, {"MOTHER": 1, "DAUGHTER": 1}, asks=["MAFQUD"]),
    case("توفي عن أم وولد خنثى", M, {"MOTHER": 1}, asks=["KHUNTHA"]),
    case("توفي عن زوجة حامل وأب", M, {"WIFE": 1, "FATHER": 1}, asks=["HAML"]),
    # ── فخاخُ الدقّة ──
    case("توفي عن زوجة وأخ شقيق، وأمه متوفاة", M, {"WIFE": 1, "FULL_BROTHER": 1}, asks=["PREDECEASED"]),
    case("توفي ولم يترك إلا بنتاً وعماً لأب", M, {"DAUGHTER": 1, "PAT_UNCLE": 1}),
    case("توفي عن زوجة وابنين وليس له أب ولا أم", M, {"WIFE": 1, "SON": 2}),
    case("توفي والدي وترك والدتي وأنا وأخي", M, {"WIFE": 1}, asks=["PERSPECTIVE", "PERSPECTIVE"]),
    case("توفيت والدتي عن والدي وأمها", F, {"HUSBAND": 1, "MOTHER": 1}),
    case("توفي عن زوجة وأمها", M, {"WIFE": 1}, asks=["PRONOUN_REFERENT"]),
    case("توفي عن زوجة ولا أولاد له وله أخ شقيق", M, {"WIFE": 1, "FULL_BROTHER": 1}),
    case("توفي ولم يكن له أولاد، وترك زوجة وأخاً لأم", M, {"WIFE": 1, "MAT_SIBLING": 1}),
    case("توفي عن أب وأم ولا وارث له غيرهما", M, {"FATHER": 1, "MOTHER": 1}),
    case("توفي عن أمه وابنه، وكان أبوه قد مات قبله", M, {"MOTHER": 1, "SON": 1}, asks=["PREDECEASED"]),
    case("توفي عن ابن، وكانت زوجته قد ماتت قبله", M, {"SON": 1}, asks=["PREDECEASED"]),
    case("توفي عن زوجة وبنت، وأوصى لابن أخيه بألف", M, {"WIFE": 1, "DAUGHTER": 1}, bequest=1000),
    case("توفي عن أم وزوجة، وابن زوجته من غيره", M, {"MOTHER": 1, "WIFE": 1}, asks=["UNKNOWN_RELATIVE"]),
    case("توفي عن بنت وابن ابن أخ شقيق", M, {"DAUGHTER": 1}, asks=["UNKNOWN_RELATIVE"]),
    case("توفي عن ابن ابنه المتوفى وبنت", M, {"SON_SON": 1, "DAUGHTER": 1}),
    case("توفي عن خمس زوجات", M, {}, asks=["IMPOSSIBLE"]),
    case("توفي عن زوجة وابن والتركة 120.000", M, {"WIFE": 1, "SON": 1}),
    case("توفي عن أبوين وأم", M, {"FATHER": 1}, asks=["IMPOSSIBLE"]),
    # ── الأرقام: هندية وفارسية وكلمات ──
    case("توفي عن زوجة و٣ أبناء وبنت، والتركة ٩٠٠٠٠ دينار", M, {"WIFE": 1, "SON": 3, "DAUGHTER": 1}, estate=90000, currency="DINAR"),
    case("توفي عن ۲ بنات وأب وترك ۶۰۰۰۰ درهم", M, {"DAUGHTER": 2, "FATHER": 1}, estate=60000, currency="DIRHAM"),
    case("توفي عن زوجة وثمانية أبناء", M, {"WIFE": 1, "SON": 8}),
    case("توفي عن تسع بنات وأب", M, {"DAUGHTER": 9, "FATHER": 1}),
    case("توفي عن عشرة أبناء", M, {"SON": 10}),
    case("توفي عن أحد عشر ابناً", M, {"SON": 11}),
    case("توفي عن أبناء ثلاثة وبنات أربع", M, {"SON": 3, "DAUGHTER": 4}),
    case("توفي عن بنات عددهن خمس", M, {"DAUGHTER": 5}),
    case("مات عن 3 بنين وبنت", M, {"SON": 3, "DAUGHTER": 1}),
    case("توفي عن اثنين من الأبناء وثلاث من البنات", M, {"SON": 2, "DAUGHTER": 3}),
    case("توفي وترك زوجة واحدة وابناً واحداً", M, {"WIFE": 1, "SON": 1}),
    case("توفي عن ثلاث زوجات وخمسة أبناء", M, {"WIFE": 3, "SON": 5}),
    case("توفي عن ثلاثة إخوة أشقاء وأختين لأب", M, {"FULL_BROTHER": 3, "PAT_SISTER": 2}),
    # ── التشكيل ──
    case("تُوُفِّيَ رَجُلٌ عَنْ زَوْجَةٍ وَأُمٍّ وَأَخَوَيْنِ لِأُمٍّ", M, {"WIFE": 1, "MOTHER": 1, "MAT_SIBLING": 2}),
    case("مَاتَتْ عَنْ زَوْجٍ وَأُخْتٍ لِأَبٍ", F, {"HUSBAND": 1, "PAT_SISTER": 1}),
    case("هَلَكَ هَالِكٌ عَنْ بِنْتَيْنِ وَأُمٍّ وَعَمٍّ شَقِيقٍ", M, {"DAUGHTER": 2, "MOTHER": 1, "FULL_UNCLE": 1}),
    # ── العامّيّة ──
    case("توفى وخلف حرمته و٢ عيال ذكور وبنت", M, {"WIFE": 1, "SON": 2, "DAUGHTER": 1}),
    case("توفي وترك مرته وابنين وبنت وأمه", M, {"WIFE": 1, "SON": 2, "DAUGHTER": 1, "MOTHER": 1}),
    case("ابويا مات وساب امي واخواتي", M, {"WIFE": 1}, asks=["PERSPECTIVE"]),
    case("ماتت وتركت جوزها وأمها واخوها الشقيق", F, {"HUSBAND": 1, "MOTHER": 1, "FULL_BROTHER": 1}),
    # ── المبالغ ──
    case("توفيت عن زوج وابن، وتركت مئة وخمسين ألف جنيه", F, {"HUSBAND": 1, "SON": 1}, estate=150000, currency="POUND"),
    case("توفي عن أم وأخت شقيقة وترك مليون ونصف دينار وأوصى بالثلث", M, {"MOTHER": 1, "FULL_SISTER": 1},
         estate=1500000, share="1/3", currency="DINAR"),
    case("توفي عن بنتين وابن ابن، وترك 1.5 مليون درهم، وتكاليف التجهيز 5000", M, {"DAUGHTER": 2, "SON_SON": 1},
         estate=1500000, funeral=5000, currency="DIRHAM"),
    case("توفي عن زوجة وابن، وأوصى بعشرة آلاف لمسجد", M, {"WIFE": 1, "SON": 1}, bequest=10000),
    case("توفي وعليه دين 5000 دينار، وترك 50000 دينار وزوجة وأخاً شقيقاً", M, {"WIFE": 1, "FULL_BROTHER": 1},
         estate=50000, debt=5000, currency="DINAR"),
    case("توفي عن ابن وبنت والتركة 30000", M, {"SON": 1, "DAUGHTER": 1}, estate=30000),
    case("توفي عن زوجة وابن، والتركة مئتا ألف ريال", M, {"WIFE": 1, "SON": 1}, estate=200000, currency="RIYAL"),
    case("توفي عن أم وزوجة وعم، وعليه ديون 10 آلاف وترك 70 ألف", M, {"MOTHER": 1, "WIFE": 1}, asks=["UNCLE_KIND"],
         estate=70000, debt=10000),
    case("توفي عن أخ شقيق وعليه دين 3000 جنيه وأوصى بربع ماله", M, {"FULL_BROTHER": 1}, debt=3000, share="1/4", currency="POUND"),
    case("توفي عن زوجة وبنت وأخ شقيق وترك عشرين ألف دولار", M, {"WIFE": 1, "DAUGHTER": 1, "FULL_BROTHER": 1},
         estate=20000, currency="DOLLAR"),
    case("توفي عن أم وزوجة ووصيته 5000 ريال والتركة 100000 ريال", M, {"MOTHER": 1, "WIFE": 1}, bequest=5000, estate=100000, currency="RIYAL"),
    case("توفي عن زوجة وبنت وترك 120,000 ريال", M, {"WIFE": 1, "DAUGHTER": 1}, estate=120000, currency="RIYAL"),
    case("ماتت عن زوج وأم، وتركت ٢٥٠ ألف ليرة", F, {"HUSBAND": 1, "MOTHER": 1}, estate=250000, currency="LIRA"),
    case("توفي عن ابن، وترك ثلاثة ملايين درهم", M, {"SON": 1}, estate=3000000, currency="DIRHAM"),
    case("توفي عن بنت وأخ لأب، وترك ألفين دينار", M, {"DAUGHTER": 1, "PAT_BROTHER": 1}, estate=2000, currency="DINAR"),
    # ── القرابات بصيغها ──
    case("توفي عن ابن بنت وبنت أخ شقيق وخال", M, {"DAUGHTER_SON": 1, "BROTHER_DAUGHTER": 1}, asks=["MAT_UNCLE_KIND"]),
    case("توفي عن عمة شقيقة وخالة شقيقة", M, {"PAT_AUNT": 1, "MAT_AUNT": 1}),
    case("توفي عن ابن عم شقيق وابن عم لأب", M, {"FULL_COUSIN": 1, "PAT_COUSIN": 1}),
    case("توفي عن ابن أخ لأب وبنت عم", M, {"PAT_NEPHEW": 1, "DHU_RAHM": 1}),
    case("توفيت عن زوج وأم أم وأم أب", F, {"HUSBAND": 1, "GRANDMOTHER_MAT": 1, "GRANDMOTHER_PAT": 1}),
    case("توفي عن أبي الأب وأخوين شقيقين", M, {"GRANDFATHER": 1, "FULL_BROTHER": 2}),
    case("توفي عن الجد أبي الأب وأخت شقيقة", M, {"GRANDFATHER": 1, "FULL_SISTER": 1}),
    case("توفي عن ابن ابن ابن وبنت", M, {"SON_SON_LOWER": 1, "DAUGHTER": 1}),
    case("رجل مات عن أم وأخت لأم وعم شقيق", M, {"MOTHER": 1, "MAT_SIBLING": 1, "FULL_UNCLE": 1}),
    case("امرأة توفيت عن زوج وأخت شقيقة وأخت لأب", F, {"HUSBAND": 1, "FULL_SISTER": 1, "PAT_SISTER": 1}),
    case("الورثة: زوجة، ابن، بنت، أم", M, {"WIFE": 1, "SON": 1, "DAUGHTER": 1, "MOTHER": 1}),
    case("ورثة المتوفاة: زوجها وأبوها", F, {"HUSBAND": 1, "FATHER": 1}),
    case("توفي عن زوجة وولدين ذكرين وبنت", M, {"WIFE": 1, "SON": 2, "DAUGHTER": 1}),
    case("توفي عن ولد ذكر وولد أنثى", M, {"SON": 1, "DAUGHTER": 1}),
    case("مات عن زوجتيه وابنيه", M, {"WIFE": 2, "SON": 2}),
    case("ماتت عن زوجها وأبويها", F, {"HUSBAND": 1, "FATHER": 1, "MOTHER": 1}),
    case("توفي عن أخيه الشقيق وأخته لأبيه", M, {"FULL_BROTHER": 1, "PAT_SISTER": 1}),
    case("توفي عن أخ من الأب والأم وأخت من الأم", M, {"FULL_BROTHER": 1, "MAT_SIBLING": 1}),
    case("توفي عن أخوين من أبيه", M, {"PAT_BROTHER": 2}),
    case("توفي عن أخ من جهة الأم وأخت من جهة الأب", M, {"MAT_SIBLING": 1, "PAT_SISTER": 1}),
    case("توفي عن عم لأم وجد لأم", M, {"DHU_RAHM": 1, "MAT_GRANDFATHER": 1}),
    case("توفي عن زوجة وبنت وبنت ابن وابن ابن ابن", M, {"WIFE": 1, "DAUGHTER": 1, "SON_DAUGHTER": 1, "SON_SON_LOWER": 1}),
    case("توفي عن ابنة وابنة ابن", M, {"DAUGHTER": 1, "SON_DAUGHTER": 1}),
    case("توفي عن أخت شقيقة وأخت لأب وأخت لأم وأم", M, {"FULL_SISTER": 1, "PAT_SISTER": 1, "MAT_SIBLING": 1, "MOTHER": 1}),
    case("توفي عن أخ شقيق وأخ لأم وأخت لأم", M, {"FULL_BROTHER": 1, "MAT_SIBLING": 2}),
    case("توفي شخص عن ابن وبنت", M, {"SON": 1, "DAUGHTER": 1}),
    case("ابن وبنت", None, {"SON": 1, "DAUGHTER": 1}),
    case("توفي عن ابن أخت شقيقة وبنت أخت لأب", M, {"SISTER_SON": 1, "DHU_RAHM": 1}),
    case("توفي عن أبوين وزوجة", M, {"FATHER": 1, "MOTHER": 1, "WIFE": 1}),
    case("مات وترك والده ووالدته وزوجته وابنته", M, {"FATHER": 1, "MOTHER": 1, "WIFE": 1, "DAUGHTER": 1}),
    case("توفيت وتركت زوجها وأمها وأختها الشقيقة", F, {"HUSBAND": 1, "MOTHER": 1, "FULL_SISTER": 1}),
    case("مات وترك أباً وأماً", M, {"FATHER": 1, "MOTHER": 1}),
    case("توفي عن أب وأم أب", M, {"FATHER": 1, "GRANDMOTHER_PAT": 1}),
    case("ترك المتوفى زوجة وثلاثة أبناء وأربع بنات", M, {"WIFE": 1, "SON": 3, "DAUGHTER": 4}),
    case("توفي عن شقيقين وشقيقة", M, {"FULL_BROTHER": 2, "FULL_SISTER": 1}),
    case("توفي عن ابن شقيق وابن عم", M, {"FULL_NEPHEW": 1}, asks=["COUSIN_KIND"]),
    case("توفي عن أخ لأبوين وأخت لأبوين", M, {"FULL_BROTHER": 1, "FULL_SISTER": 1}),
    case("توفي عن ابنين وبنت ابن", M, {"SON": 2, "SON_DAUGHTER": 1}),
    case("توفي عن زوجة وجد من جهة الأب وأخت من الأب والأم", M, {"WIFE": 1, "GRANDFATHER": 1, "FULL_SISTER": 1}),
    case("توفيت عن زوجها وأم أمها", F, {"HUSBAND": 1, "GRANDMOTHER_MAT": 1}),
    case("توفي عن ثلاثة أبناء ابن وبنت", M, {"SON_SON": 3, "DAUGHTER": 1}),
    case("توفي عن أربع بنات ابن وعم لأب", M, {"SON_DAUGHTER": 4, "PAT_UNCLE": 1}),
    # ── فخاخٌ إضافية: الإضافةُ إلى غير وارث، وموتُ قريبٍ بالفعل، وأسماءُ الأعلام ──
    case("توفي عن زوجة ابنه وبنت", M, {"DAUGHTER": 1}, asks=["UNKNOWN_RELATIVE"]),
    case("ترك زوجة وابنا وماتت أمه بعده", M, {"WIFE": 1, "SON": 1}, asks=["PREDECEASED"]),
    case("توفي عن ابن وبنت، وتوفيت أمه قبله", M, {"SON": 1, "DAUGHTER": 1}, asks=["PREDECEASED"]),
    case("توفي أبو محمد عن زوجة وابن", M, {"WIFE": 1, "SON": 1}),
    case("توفي الحاج أحمد بن علي عن أربعة أبناء", M, {"SON": 4}),
    case("توفي عن جدتين", M, {}, asks=["GRANDMOTHER_SIDE"]),
    case("توفي عن ولدين ذكر وأنثى", M, {}, asks=["CHILD_SEX"]),
    case("مات عن أخ وأخت لأب", M, {"PAT_SISTER": 1}, asks=["BROTHER_KIND"]),
    case("توفي عن ٣ أبناء و٢ بنات وزوجة", M, {"SON": 3, "DAUGHTER": 2, "WIFE": 1}),
    # ── عامّيّةٌ لم تُكتب لها قواعدُ بعينها (لقياس الاسترجاع بصدق) ──
    case("أبوي توفى وخلى أمي وأخواني", M, {"WIFE": 1}, asks=["PERSPECTIVE"]),
    case("المرحوم ترك زوجة وتلات بنات وولد", M, {"WIFE": 1, "DAUGHTER": 3}, asks=["CHILD_SEX"]),
    case("جوزي مات وساب لي ولدين وبنت", M, {"DAUGHTER": 1}, asks=["CHILD_SEX"]),
    case("توفي جدي وترك جدتي وعمي وعمتي", M, {}, asks=["PERSPECTIVE", "PERSPECTIVE", "PERSPECTIVE"]),
    case("مات خالي عن زوجة وأولاد", M, {"WIFE": 1}, asks=["CHILD_SEX"]),
    case("رجل توفي وعنده زوجتين و٤ أولاد ذكور وبنت", M, {"WIFE": 2, "SON": 4, "DAUGHTER": 1}),
    case("مرا ماتت وخلفت راجلها وبنتها", F, {"HUSBAND": 1, "DAUGHTER": 1}),
    case("الهالك ترك أختين لأم وأماً", M, {"MAT_SIBLING": 2, "MOTHER": 1}),
    case("ميت عن بنت وعصبة", M, {"DAUGHTER": 1}),
    case("توفيت الوالدة عن زوج وثلاث بنات وأخ شقيق", F, {"HUSBAND": 1, "DAUGHTER": 3, "FULL_BROTHER": 1}),
    case("مات وخلّف وراه زوجة وأربع صبيان", M, {"WIFE": 1, "SON": 4}),
    case("توفي عن زوجة وبنت وبنت بنت", M, {"WIFE": 1, "DAUGHTER": 1, "DAUGHTER_DAUGHTER": 1}),
]

# ─────────────────────────── القوالب ───────────────────────────

NF = {3: "ثلاثة", 4: "أربعة", 5: "خمسة", 6: "ستة", 7: "سبعة", 8: "ثمانية", 9: "تسعة", 10: "عشرة"}   # مع المذكّر
NM = {3: "ثلاث", 4: "أربع", 5: "خمس", 6: "ست", 7: "سبع", 8: "ثماني", 9: "تسع", 10: "عشر"}          # مع المؤنّث
IND = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def counted(rng, n, one, two, many_m, many_f=None):
    """صيغةٌ لعددٍ من صنف: one/two قوائم، و`many_m` قوالبُ بـ{nf}/{nm}/{d}/{i}."""
    if n == 1:
        return rng.choice(one)
    if n == 2:
        return rng.choice(two)
    tpl = rng.choice(many_m)
    return tpl.format(nf=NF[n], nm=NM[n], d=str(n), i=str(n).translate(IND))


def slot_son(rng, n, sex):
    return counted(rng, n, ["ابن", "ابناً", "ولد ذكر", "ابن واحد"] + (["ابنه"] if sex == M else ["ابنها"] if sex == F else []),
                   ["ابنان", "ابنين", "ولدين ذكرين", "2 أبناء", "اثنين من الأبناء"] + (["ابنيه"] if sex == M else []),
                   ["{nf} أبناء", "{d} أبناء", "{i} أبناء", "أبناء {nf}", "{nf} أولاد ذكور", "{nf} من الأبناء"])


def slot_daughter(rng, n, sex):
    return counted(rng, n, ["بنت", "بنتاً", "ابنة", "بنت واحدة"] + (["بنته", "ابنته"] if sex == M else ["بنتها"] if sex == F else []),
                   ["بنتان", "بنتين", "ابنتين", "2 بنات"] + (["بنتيه"] if sex == M else ["بنتيها"] if sex == F else []),
                   ["{nm} بنات", "{d} بنات", "{i} بنات", "بنات {nm}", "{nm} من البنات"])


TABLE = {
    # الوارث: (أعدادٌ ممكنة, دالّة الصيغة, الأسرة)  — الأسرةُ تمنع اجتماعَ صنفٍ مع غموضه
    "SON": ([1, 2, 3, 4, 5], slot_son, "son"),
    "DAUGHTER": ([1, 2, 3, 4, 6], slot_daughter, "daughter"),
    "FATHER": ([1], lambda r, n, s: r.choice(["أب", "أباً", "والد"] + (["أبيه", "والده"] if s == M else ["أبيها", "والدها"] if s == F else [])), "father"),
    "MOTHER": ([1], lambda r, n, s: r.choice(["أم", "والدة"] + (["أمه", "والدته"] if s == M else ["أمها", "والدتها"] if s == F else [])), "mother"),
    "GRANDFATHER": ([1], lambda r, n, s: r.choice(["جد لأب", "جد من جهة الأب", "أبي الأب", "جد من الأب"]), "gf"),
    "MAT_GRANDFATHER": ([1], lambda r, n, s: r.choice(["جد لأم", "أبي الأم"]), "gf"),
    "GRANDMOTHER_MAT": ([1], lambda r, n, s: r.choice(["جدة لأم", "أم الأم", "جدة من جهة الأم"] + (["أم أمه"] if s == M else [])), "gm"),
    "GRANDMOTHER_PAT": ([1], lambda r, n, s: r.choice(["جدة لأب", "أم الأب", "جدة من الأب"] + (["أم أبيه"] if s == M else [])), "gm2"),
    "FULL_BROTHER": ([1, 2, 3], lambda r, n, s: counted(r, n, ["أخ شقيق", "شقيق", "أخ من الأب والأم", "أخ لأبوين", "أخاً شقيقاً"],
                                                        ["أخوين شقيقين", "أخوان شقيقان", "شقيقين"],
                                                        ["{nf} إخوة أشقاء", "{d} أشقاء", "{nf} أشقاء"]), "bro"),
    "FULL_SISTER": ([1, 2, 3], lambda r, n, s: counted(r, n, ["أخت شقيقة", "شقيقة", "أخت لأبوين"] + (["أخته الشقيقة"] if s == M else []),
                                                       ["أختين شقيقتين", "شقيقتان"], ["{nm} أخوات شقيقات", "{nm} شقيقات"]), "sis"),
    "PAT_BROTHER": ([1, 2, 3], lambda r, n, s: counted(r, n, ["أخ لأب", "أخ من الأب"] + (["أخ من أبيه"] if s == M else ["أخ من أبيها"] if s == F else []),
                                                       ["أخوين لأب"], ["{nf} إخوة لأب"]), "bro2"),
    "PAT_SISTER": ([1, 2, 3], lambda r, n, s: counted(r, n, ["أخت لأب", "أخت من الأب"], ["أختين لأب"], ["{nm} أخوات لأب"]), "sis2"),
    "MAT_SIBLING": ([1, 2, 3], lambda r, n, s: counted(r, n, ["أخ لأم", "أخت لأم", "أخ من الأم", "أخت من جهة الأم"],
                                                       ["أخوين لأم", "أختين لأم"], ["{nf} إخوة لأم"]), "mat"),
    "FULL_NEPHEW": ([1], lambda r, n, s: r.choice(["ابن أخ شقيق", "ابن الأخ الشقيق", "ابن شقيق"]), "neph"),
    "PAT_NEPHEW": ([1], lambda r, n, s: r.choice(["ابن أخ لأب", "ابن الأخ لأب"]), "neph2"),
    "FULL_UNCLE": ([1, 3], lambda r, n, s: counted(r, n, ["عم شقيق", "العم الشقيق", "عماً شقيقاً"], [], ["{nf} أعمام أشقاء"]), "unc"),
    "PAT_UNCLE": ([1], lambda r, n, s: "عم لأب", "unc2"),
    "FULL_COUSIN": ([1], lambda r, n, s: "ابن عم شقيق", "cous"),
    "PAT_COUSIN": ([1], lambda r, n, s: "ابن عم لأب", "cous2"),
    "SON_SON": ([1, 3], lambda r, n, s: counted(r, n, ["ابن ابن", "ابن الابن"] + (["ابن ابنه"] if s == M else []), [], ["{nf} أبناء ابن"]), "ss"),
    "SON_DAUGHTER": ([1, 3], lambda r, n, s: counted(r, n, ["بنت ابن", "بنت الابن"], [], ["{nm} بنات ابن"]), "sd"),
}
# ما يُسأل عنه: (الصيغة، رمز السؤال، الأسرة)
AMBIG = [
    ("أخ", "BROTHER_KIND", "bro"), ("أخت", "SISTER_KIND", "sis"), ("جدة", "GRANDMOTHER_SIDE", "gm"),
    ("جد", "GRANDFATHER_SIDE", "gf"), ("عم", "UNCLE_KIND", "unc"), ("ابن أخ", "NEPHEW_KIND", "neph"),
    ("أولاد", "CHILD_SEX", "son"), ("ثلاثة أولاد", "CHILD_SEX", "son"), ("أبناء", "COUNT", "son"),
    ("بنات", "COUNT", "daughter"), ("خال", "MAT_UNCLE_KIND", "khal"), ("عمة", "AUNT_KIND", "amma"),
]

OPEN = {
    M: ["توفي رجل عن {L}", "توفي عن {L}", "مات رجل وترك {L}", "هلك هالك عن {L}", "توفّي وترك {L}", "رجل مات عن {L}",
        "مات عن {L}", "تُوُفِّيَ رَجُلٌ عَنْ {L}", "توفي أخونا وترك {L}"],
    F: ["توفيت امرأة عن {L}", "ماتت عن {L}", "توفيت وتركت {L}", "امرأة ماتت عن {L}", "هلكت هالكة عن {L}", "ماتت امرأة وتركت {L}"],
    None: ["الورثة: {L}", "{L}", "ورثته هم {L}"],
}
MONEY = [
    ("", {}),
    ("، وترك 120 ألف ريال", {"estate": 120000, "currency": "RIYAL"}),
    ("، وترك ١٥٠٠٠٠ دينار", {"estate": 150000, "currency": "DINAR"}),
    ("، والتركة مئتا ألف درهم", {"estate": 200000, "currency": "DIRHAM"}),
    ("، وترك مالاً قدره 75000 جنيه وعليه دين 5000 جنيه", {"estate": 75000, "debt": 5000, "currency": "POUND"}),
    ("، وترك 300,000 ريال وأوصى بثلث ماله", {"estate": 300000, "share": "1/3", "currency": "RIYAL"}),
    ("، وتركته مليون ونصف درهم", {"estate": 1500000, "currency": "DIRHAM"}),
    ("، وخلّف 90 ألف دولار، وعليه ديون بقيمة 10 آلاف دولار", {"estate": 90000, "debt": 10000, "currency": "DOLLAR"}),
    ("، وترك خمسين ألف دينار وأوصى بخمسة آلاف لجمعية خيرية", {"estate": 50000, "bequest": 5000, "currency": "DINAR"}),
    ("، وتكاليف الدفن 2000 ريال والتركة 80 ألف ريال", {"funeral": 2000, "estate": 80000, "currency": "RIYAL"}),
    ("، والتركة ٤٨٠٠٠", {"estate": 48000}),
]


def join(rng, parts):
    style = rng.randrange(3)
    if len(parts) == 1:
        return parts[0]
    if style == 0:
        return parts[0] + "".join(" و" + p for p in parts[1:])
    if style == 1:
        return "، ".join(parts[:-1]) + " و" + parts[-1]
    return parts[0] + "".join(" و " + p for p in parts[1:])


def generate(rng, k):
    out = []
    while len(out) < k:
        sex = rng.choice([M, M, M, F, F, None])
        fams, heirs, asks, parts = set(), {}, [], []
        # الزوج أوّلاً غالباً
        if sex is not None and rng.random() < 0.7:
            if sex == M:
                n = rng.choice([1, 1, 1, 2, 3, 4])
                word = {1: rng.choice(["زوجة", "زوجته", "امرأة"]), 2: rng.choice(["زوجتين", "زوجتان", "زوجتيه"]), 3: "ثلاث زوجات", 4: "أربع زوجات"}[n]
                heirs["WIFE"] = n
            else:
                word = rng.choice(["زوج", "زوجها"]); heirs["HUSBAND"] = 1
            parts.append(word)
        elif sex is None and rng.random() < 0.5:
            if rng.random() < 0.5:
                parts.append("زوجة"); heirs["WIFE"] = 1; gsex = M
            else:
                parts.append("زوج"); heirs["HUSBAND"] = 1; gsex = F
        names = list(TABLE)
        rng.shuffle(names)
        want = rng.randint(1, 4)
        for h in names:
            if len(parts) >= want + 1:
                break
            counts, fn, fam = TABLE[h]
            if fam in fams:
                continue
            fams.add(fam)
            n = rng.choice(counts)
            parts.append(fn(rng, n, sex))
            heirs[h] = heirs.get(h, 0) + n
        if rng.random() < 0.35:
            word, code, fam = rng.choice(AMBIG)
            if fam not in fams:
                fams.add(fam); parts.insert(rng.randrange(1, len(parts) + 1), word); asks.append(code)
        if not parts:
            continue
        text = rng.choice(OPEN[sex]).replace("{L}", join(rng, parts))
        tail, money = rng.choice(MONEY)
        if sex == F:
            tail = tail.replace("وترك ", "وتركت ").replace("وتركته", "وتركتها")
        text += tail
        deceased = sex
        if sex is None:
            deceased = M if "WIFE" in heirs else F if "HUSBAND" in heirs else None
        if "الورثة" in text and sex is None and deceased is None:
            pass
        out.append(case(text, deceased, heirs, asks, money.get("estate"), money.get("debt"), money.get("bequest"),
                        money.get("share"), money.get("funeral"), money.get("currency")))
    return out


def main():
    rng = random.Random(20261001)
    rows = HAND + generate(rng, 160)
    seen, uniq = set(), []
    for r in rows:
        if r["text"] in seen:
            continue
        seen.add(r["text"]); uniq.append(r)
    with OUT.open("w", encoding="utf-8") as f:
        for i, r in enumerate(uniq, 1):
            src = "hand" if i <= len(HAND) else "gen"
            f.write(json.dumps({"id": f"n{i:03d}", "src": src, **r}, ensure_ascii=False) + "\n")
    print(f"{len(uniq)} صيغة ⇐ {OUT}")


if __name__ == "__main__":
    main()
