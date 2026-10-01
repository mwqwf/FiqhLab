package app.fiqhlab.packs.faraid

/**
 * الورثة المدعومون. رموز L0 لا نصوص (INV-11): كل عرضٍ للاسم مفتاح نصّ في الحزمة.
 * `male` للتعصيب (للذكر مثل حظّ الأنثيين)، و`order` رتبة العصبة بالنفس عند التزاحم.
 */
enum class Heir(val male: Boolean, val order: Int = -1) {
    HUSBAND(true),
    WIFE(false),
    SON(true, 1),
    DAUGHTER(false),
    SON_SON(true, 2),            // ابن الابن **في درجة بنت الابن** (يعصّبها)
    SON_DAUGHTER(false),         // بنت الابن
    // ⛔ «القريب المبارك»: ابنُ ابنِ ابنٍ فأنزل. كان `SON_SON` موصوفاً «وإن نزل» فيعصّب بنتَ
    // الابن دائماً — وهو لا يعصّبها إلا إن احتاجته (استغرقت البناتُ الثلثين)؛ وإلا أخذت فرضها
    // وأخذ الباقي. قِيس: بنتُ ابنٍ مع أنزل منها كانت تأخذ الثلث والصواب النصف (2026-09-29).
    SON_SON_LOWER(true, 2),      // ابن ابن الابن فأنزل
    FATHER(true, 3),
    MOTHER(false),
    GRANDFATHER(true, 4),        // أبو الأب
    GRANDMOTHER_MAT(false),      // أم الأم
    GRANDMOTHER_PAT(false),      // أم الأب
    // ⛔ **جدّةٌ أبعد** (أمُّ أمِّ الأم، أمُّ أمِّ الأب، أمُّ أبي الأب، فأعلى) وتعدّدُها: كم يرث منهنّ؟
    // مالكٌ ثنتان (أمُّ الأم وأمُّ الأب وإن علتا)، وأحمدُ ثلاث، وأبو حنيفة والشافعيُّ كلُّ جدّةٍ
    // تُدلي بوارث، ومحاذاةُ الدرجات وحجبُ القربى البعدى من جهتها أو من غيرها خلافٌ آخر (المغني 7/56–58).
    // فوجودُها يُعلن `Unsupported.JADDA_BAIDA` ولا يُقسَم (MW.2) — والعددُ هنا يصحّ أكثرَ من واحدة.
    JADDA_BAIDA(false),          // جدّةٌ أبعد (أو جدّاتٌ)
    FULL_BROTHER(true, 5),
    FULL_SISTER(false),
    PAT_BROTHER(true, 6),        // أخ لأب
    PAT_SISTER(false),
    MAT_SIBLING(false),          // ولد الأم: ذكره وأنثاه سواء
    FULL_NEPHEW(true, 7),        // ابن الأخ الشقيق
    PAT_NEPHEW(true, 8),
    FULL_UNCLE(true, 9),         // العمّ الشقيق
    PAT_UNCLE(true, 10),
    FULL_COUSIN(true, 11),       // ابن العمّ الشقيق
    PAT_COUSIN(true, 12),

    // ⛔ رموزٌ **مجرّدةٌ بلا جهة**: وجودُ أحدها في التركة يُخرج `Unsupported` فوراً، لأن حسابه
    // لا يُعرف بلا جهته (حملُ مَن؟ خنثى في أيّ صنف؟ مفقودٌ من أيّ الورثة؟). والحساب الفعليّ
    // بالتقدير في `Taqdir.solve` بجهةٍ مسمّاة (`KhunthaMushkil` · `Haml` · `Mafqud`) — M5.1.
    HAML(true),                  // حملٌ (ذكورتُه مجهولةٌ أصلاً، و`male` هنا لا يُستعمل)
    MAFQUD(true),                // مفقود
    KHUNTHA(true),               // خنثى مشكل

    // ⛔⛔ **وارثٌ من ذوي الأرحام** (خالٌ أو عمّةٌ أو بنتُ بنتٍ أو ابنُ أختٍ أو بنتُ أخٍ…).
    // وكان `Unsupported.DHAWU_AL_ARHAM` **شيفرةً ميّتةً لا تبلغها تركةٌ قطّ** (قِيس: صفرٌ من
    // أربعين ألف تركةٍ مولَّدة)، لأن كلَّ مَن في هذا التعداد صاحبُ فرضٍ أو عصبة. فمن مات عن
    // بنتِ بنتٍ وخالٍ لم يجد ما يُدخله، وإن أدخل ما يستطيع خرج له **«لا ورثة أصلاً»** —
    // وهو باطلٌ في نفسه، ويوهم أنّ التركةَ لبيت المال، وتلك مسألةُ خلافٍ لا حقيقةٌ مقرَّرة.
    // فصار يُمثَّل **صنفاً واحداً** (لا يُفصَّل قبل أن تُدرس أقوالُ التنزيل والقرابة بمواضعها).
    // ⛔ وبعد D-117 صار **لمن لا يطابقه صنفٌ من الأصناف التسعة أدناه** وحده: يُعلَن ولا يُقسَم.
    DHU_RAHM(true),              // ذو رحمٍ آخر: يُعلَن ولا يُقسَم له هنا

    // ── ذوو الأرحام المدعومون (M5.1 · D-117): صنفٌ محدودٌ معلَن، كلٌّ بقرابةٍ **شقيقة** معيّنة ──
    // لا يرثون إلا حين لا صاحبَ فرضٍ ولا عصبةَ غيرُ الزوجين، وكيفيّةُ توريثهم في `DhawuAlArham`.
    DAUGHTER_SON(true),          // ابن البنت
    DAUGHTER_DAUGHTER(false),    // بنت البنت
    SISTER_SON(true),            // ابن الأخت الشقيقة
    SISTER_DAUGHTER(false),      // بنت الأخت الشقيقة
    BROTHER_DAUGHTER(false),     // بنت الأخ الشقيق
    MAT_UNCLE(true),             // الخال الشقيق (أخو الأم لأبويها)
    MAT_AUNT(false),             // الخالة الشقيقة (أخت الأم لأبويها)
    PAT_AUNT(false),             // العمّة الشقيقة (أخت الأب لأبويه)
    MAT_GRANDFATHER(true);       // أبو الأم (الجدّ الفاسد)

    val isSpouse get() = this == HUSBAND || this == WIFE
    /** من ذوي الأرحام المدعومين بأصنافهم (لا يدخل فيهم `DHU_RAHM` العامّ فهو يُعلَن). */
    val isRahm get() = this in DhawuAlArham.ALL
}

/**
 * أقسامُ الورثة في شاشة الحلّال (INV-10): ستّةٌ وثلاثون صنفاً في قائمةٍ واحدةٍ لا يُهتدى فيها.
 * بترتيب العرض: الزوجان · الفروع · الأصول · الحواشي · ذوو الأرحام (مطويّةٌ افتراضاً) · الحالات الخاصّة.
 * ⛔ والزوجان قسمٌ مستقلّ: ليسا فرعاً ولا أصلاً ولا حاشية، وإرثُهما بالنكاح لا بالنسب.
 */
enum class HeirGroup { SPOUSES, FURU, USUL, HAWASHI, ARHAM, SPECIAL }

/**
 * قسمُ الوارث. `when` شاملةٌ بلا `else` عمداً: صنفٌ جديدٌ في `Heir` لا يُترجَم حتى يُسمّى قسمُه،
 * فلا يسقط من الشاشة صامتاً ولا يُلقى في قسمٍ بالافتراض.
 */
val Heir.group: HeirGroup
    get() = when (this) {
        Heir.HUSBAND, Heir.WIFE -> HeirGroup.SPOUSES
        Heir.SON, Heir.DAUGHTER, Heir.SON_SON, Heir.SON_DAUGHTER, Heir.SON_SON_LOWER -> HeirGroup.FURU
        Heir.FATHER, Heir.MOTHER, Heir.GRANDFATHER, Heir.GRANDMOTHER_MAT, Heir.GRANDMOTHER_PAT, Heir.JADDA_BAIDA,
        -> HeirGroup.USUL
        Heir.FULL_BROTHER, Heir.FULL_SISTER, Heir.PAT_BROTHER, Heir.PAT_SISTER, Heir.MAT_SIBLING,
        Heir.FULL_NEPHEW, Heir.PAT_NEPHEW, Heir.FULL_UNCLE, Heir.PAT_UNCLE, Heir.FULL_COUSIN, Heir.PAT_COUSIN,
        -> HeirGroup.HAWASHI
        Heir.DHU_RAHM, Heir.DAUGHTER_SON, Heir.DAUGHTER_DAUGHTER, Heir.SISTER_SON, Heir.SISTER_DAUGHTER,
        Heir.BROTHER_DAUGHTER, Heir.MAT_UNCLE, Heir.MAT_AUNT, Heir.PAT_AUNT, Heir.MAT_GRANDFATHER,
        -> HeirGroup.ARHAM
        Heir.HAML, Heir.MAFQUD, Heir.KHUNTHA -> HeirGroup.SPECIAL
    }

/** الورثة مقسومين بترتيب العرض، وكلُّ قسمٍ بترتيب `Heir` نفسه. */
fun heirsByGroup(): List<Pair<HeirGroup, List<Heir>>> =
    HeirGroup.entries.map { g -> g to Heir.entries.filter { it.group == g } }

/** التركة: الوارث ← عدده. العدد صفرٌ أو أقلّ كالغياب. */
typealias Estate = Map<Heir, Int>

/** سبب الحجب برمزه (لا بنصّه): `<المحجوب>:<الحاجب>`. */
data class Hajb(val heir: Heir, val by: Heir)

/**
 * نصيب مجموعة: الرمز، والأعضاء، وعدد الرؤوس، والنصيب كسراً.
 * `maleWeight` سهما الذكر حين تكون في المجموعة أنثى (للذكر مثل حظّ الأنثيين)، و1 إذا كانوا
 * ذكوراً كلّهم — فلا تتضاعف الرؤوس بلا معنى فيكبر المصحّ بغير فائدة.
 */
data class Part(
    val code: String,
    val members: Map<Heir, Int>,
    val heads: Long,
    val share: Fraction,
    val maleWeight: Long = 1,
)

/** ما لا يحسمه الحلّال يُعلن برمزه ولا يُقرَّب (شرط إكمال M5 في الخارطة). */
enum class Unsupported {
    JADD_MA_AL_IKHWA,      // الجد مع الإخوة: مقاسمة/ثلث الباقي/معادّة/أكدرية — خلاف يحتاج M5.2
    MUSHARRAKA,            // المشرّكة: تشريك عمر أو إسقاط الجمهور — خلاف يحتاج M5.2
    DHAWU_AL_ARHAM,        // ذوو أرحامٍ بلا مذهبٍ مسمّى، أو ذو رحمٍ عامّ، أو اجتماعٌ خارج النطاق المعلن (D-117)
    RADD_ALA_ZAWJ,         // لا عاصب ولا صاحب فرض غير الزوج: ردّ على الزوجين أو بيت المال — خلاف
    RADD,                  // فضلٌ عن الفروض بلا عاصب: ردٌّ على أهل الفروض أم لبيت المال؟ — خلاف يحتاج M5.2
    JADDA_MAA_IBNIHA,      // أم الأب مع الأب: يحجبها الجمهور، وترث معه عند الحنابلة — خلاف يحتاج M5.2
    NO_HEIRS,              // لا ورثة أصلاً

    // ⛔⛔ **الثلاثةُ التي نصّت الخارطةُ على دعمها «أو إعلانها خارج النطاق صراحة» (M5.1).**
    // وكانت **لا تُمثَّل أصلاً**: لا رمزَ لها في `Heir` ولا في هذا التعداد — فمسألةُ حاملٍ
    // تُقسَم كأن لا حملَ فيها، ويخرج **جوابٌ واثقٌ خاطئٌ في ميراث**. وهذا أسوأُ من الامتناع:
    // الامتناعُ يُعلِم القارئَ أنه يحتاج عالماً، والجوابُ الخاطئُ يصرفه عنه.
    // فصارت تُمثَّل وتُعلَن (D-083)، ثم صارت **تُحسب بالتقدير** في `Taqdir` بجهتها ومذهبها؛ وتبقى
    // هذه الرموز لما لا يُحسم: الرمزُ المجرّد بلا جهة، والحملُ بلا مذهب، والخنثى عند الحنابلة بلا
    // بيان رجاء اتضاحه، والخناثى المتعدّدون.
    HAML,                  // حملٌ في البطن: يُوقف له، وفي قدر الموقوف وكيفيّته خلافٌ واسع
    MAFQUD,                // مفقودٌ لا يُعلم أحيٌّ هو أم ميّت: يُعامَل بالأحوط ويُنتظر أجلُ التعمير
    KHUNTHA,               // خنثى مشكلٌ لم يتبيّن: في نصيبه أقوالٌ (الأحوط · نصفُ الميراثين · غيرهما)

    // ── MW.2: ما يُعلن ولا يُقرَّب (P-015 · D-144) ──
    JADDA_BAIDA,           // جدّةٌ أبعد أو جدّاتٌ متعدّدات: عددُ الوارثات منهنّ وحجبُ القربى البعدى خلاف (`Heir.JADDA_BAIDA`)
    QATL_KHATA,            // قاتلٌ خطأً بلا مذهب، أو عند المالكية (يرث من المال لا من الدية، والديةُ لا تُفصَل هنا) — `Mawani`
    MUBAAD,                // مبعَّضٌ بعضُه حرّ: يرث بقدر حرّيته عند الحنابلة، ولا يرث عند غيرهم — خلافٌ لا يُحسب هنا بعدُ
    GHARQA_WA_HADMA,       // الغرقى والهدمى ومن جُهل أسبقُهم موتاً: بلا مذهبٍ أو عند الحنابلة (يتوارثون من تلاد المال) — `Mawani`
    MUNASAKHAT_MUTAADDIDA, // أكثرُ من ميّتٍ قبل القسمة (مناسخاتٌ متتابعة): الواحدةُ تُحسب، والمتعدّدةُ تُعلن — `MunasakhatMutaaddida`
}

/**
 * المذهب الذي يُحسم به موضع الخلاف (M5.2). `null` في `Faraid.solve` = لا مذهب: كل موضع خلافٍ
 * يُعلن `Unsupported` ولا يُرجَّح فيه. والظاهرية ليست هنا بعدُ: لا يُحكى عن المحلّى ما لم يُتحقَّق.
 */
enum class Madhhab { HANAFI, MALIKI, SHAFII, HANBALI }

/** رموز مواضع الخلاف التي حسمها المذهب في مسألةٍ بعينها — كلٌّ منها يُحال في الشرح إلى دعواه (M5.3/M5.6). */
object Khilaf {
    const val JADD_HAJB_IKHWA = "khilaf:jadd_yahjub_al_ikhwa"        // الجد كالأب يحجب الإخوة (أبو بكر، الحنفية)
    const val JADD_MUQASAMA = "khilaf:jadd_muqasama"                 // مذهب زيد: الأحظّ من المقاسمة وثلث (الباقي) والسدس
    const val MUADDA = "khilaf:muadda"                               // المعادّة: الأشقاء يعدّون الإخوة لأب على الجد
    const val AKDARIYYA = "khilaf:akdariyya"                         // الأكدرية: يُفرض للأخت ثم يُقاسم
    const val MALIKIYYA = "khilaf:malikiyya"                         // المالكية وشبهها: الجد يأخذ ما كان لولد الأم ويسقط الإخوة (مالك)
    const val TASHRIK = "khilaf:tashrik"                             // المشرّكة: يشترك الأشقاء مع ولد الأم في الثلث
    const val NO_TASHRIK = "khilaf:la_tashrik"                       // المشرّكة: يسقط الأشقاء
    const val JADDA_TARITH_MAA_IBNIHA = "khilaf:jadda_tarith_maa_ibniha"
    const val JADDA_MAHJUBA_BI_IBNIHA = "khilaf:jadda_mahjuba_bi_ibniha"
    const val RADD = "khilaf:radd_ala_ahl_al_furud"                  // يُردّ الفاضل على أهل الفروض (الحنفية والحنابلة)
    const val BAYT_AL_MAL = "khilaf:al_fadil_li_bayt_al_mal"         // لا ردّ، والفاضل لبيت المال (مشهور مالك والشافعي)
    // ذوو الأرحام (D-117): أبو حنيفة وأصحابه على ترتيب العصبات، وسائرُ مَن ورّثهم بالتنزيل،
    // ومالكٌ والشافعيّ وزيدٌ لا يورّثونهم (بداية المجتهد ص284؛ المغني 7/83–86)
    const val ARHAM_QARABA = "khilaf:tawrith_al_arham_bil_qaraba"     // الحنفية: أهل القرابة
    const val ARHAM_TANZIL = "khilaf:tawrith_al_arham_bil_tanzil"     // الحنابلة: أهل التنزيل
    const val ARHAM_LA_YARITHUN = "khilaf:al_arham_la_yarithun"       // مالك والشافعي: لا يرثون، والمال لبيت المال

    // ── الحالات النادرة بالتقدير (M5.1 · `Taqdir`) ──
    const val KHUNTHA_ASWA = "khilaf:khuntha_aswa_al_halayn"          // الحنفية: للخنثى أسوأ حاليه، والباقي للورثة بلا إيقاف
    const val KHUNTHA_AKHDHAR = "khilaf:khuntha_al_adarr_wa_al_waqf"  // الشافعية، والحنابلة إن رُجي اتضاحه: الأضرّ ويوقف الباقي
    const val KHUNTHA_NISF = "khilaf:khuntha_nisf_al_mirathayn"       // المالكية، والحنابلة إن لم يُرجَ: نصف ميراث ذكرٍ ونصف ميراث أنثى
    const val HAML_WAHID = "khilaf:haml_wahid"                        // الحنفية (قول أبي يوسف وعليه الفتوى): يوقف نصيبُ ابنٍ أو بنتٍ أيّهما أوفر
    const val HAML_ITHNAN = "khilaf:haml_ithnan"                      // الحنابلة: يوقف الأوفر من ميراث ذكرين أو أنثيين
    const val HAML_LA_HADD = "khilaf:haml_la_hadda_li_adadih"         // الشافعية: لا ضبط لعدد الحمل، فمن لا حدَّ لنقصه لا يُعطى
    const val HAML_WAQF_AL_QISMA = "khilaf:haml_waqf_al_qisma"        // المالكية (المشهور): تؤخَّر القسمة كلّها حتى الوضع
}

/**
 * حلّ المسألة: الأنصبة، وأصلها، وعولها، وتصحيحها، وسهام كل رأس.
 * `unsupported` إذا امتنع الحلّ — ولا تُملأ حينئذٍ بقيّة الحقول بتقريب.
 */
data class Solution(
    val parts: List<Part> = emptyList(),
    val base: Long = 0,                       // أصل المسألة
    val awl: Long = 0,                        // ما عالت إليه (0 إن لم تعُل)
    val corrected: Long = 0,                  // التصحيح (مصحّ المسألة)
    val sharesPerHead: Map<Heir, Long> = emptyMap(),
    val blocked: List<Hajb> = emptyList(),
    /**
     * عصبةٌ لم تُبقِ لها الفروض شيئاً: **سقطت بالاستغراق لا بالحجب**، وبينهما فرقٌ يُعلَّم
     * (‏المحجوب محجوبٌ بشخص، وهذا أخذ ما أبقت الفروض فلم تُبقِ).
     */
    val exhausted: List<Heir> = emptyList(),
    val radd: Boolean = false,
    /** سهامُ بيت المال من المصحّ حين لا ردّ (مشهور مالك والشافعي): ليست لوارث، وتدخل في الحساب. */
    val baytAlMal: Long = 0,
    val unsupported: Unsupported? = null,
    val madhhab: Madhhab? = null,
    /** مواضع الخلاف التي حُسمت بالمذهب في هذه المسألة (رموز `Khilaf`). فارغةٌ إن لم يكن فيها خلاف. */
    val khilaf: List<String> = emptyList(),
    /**
     * ذوو أرحامٍ **لا يرثون في هذا المذهب أصلاً** (مالك والشافعي على المشهور المتقدّم): ليسوا
     * محجوبين بأحد، والمالُ أو فاضلُه لبيت المال (D-117).
     */
    val excluded: List<Heir> = emptyList(),
) {
    val solved get() = unsupported == null
    /** مجموع السهام بعد التصحيح = المصحّ (حارس داخلي)، وسهامُ بيت المال منها. */
    fun total(): Long = parts.sumOf { p -> p.members.entries.sumOf { (h, n) -> (sharesPerHead[h] ?: 0) * n } } + baytAlMal
}
