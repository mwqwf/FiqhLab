package app.fiqhlab.packs.zakat

/**
 * أوجهُ الخلاف في الحساب: كلُّ مسألةٍ اختلف فيها الفقهاءُ بما يغيّر الناتج **وجهٌ بمفتاحٍ ثابت**
 * (INV-08: المفتاحُ لا يُعاد استعماله ولا يُغيَّر، والقيمةُ رمزٌ لا نصّ — INV-11).
 *
 * لكلّ وجهٍ: مفتاحُه، وقيمُه الممكنةُ بترتيبٍ ثابت، و**حالُ ربطه** (`bound`): هل قيمُه نفسُها
 * (أنّها أقوالٌ قيلت) مربوطةٌ بدعوى R2+ في حزمة الزكاة. ⛔ كلُّها `false` الآن: الحزمةُ لم تُستخرج
 * بعد. ونسبةُ كلّ قيمةٍ إلى مذهبٍ في `MadhahibGhayrMarbuta` منفصلةً.
 *
 * والمحرّكُ لا يستشير وجهاً إلا حيث **يغيّر الناتجَ فعلاً** لهذه المدخلات (حليٌّ موجود، عددٌ في
 * موضع الخلاف…)، فما اتّفقت عليه القيمُ كلُّها يُحسب بلا وجهٍ ولا ربط.
 */
data class Wajh(
    val key: String,
    val values: List<String>,
    val bound: Boolean = false,
    /** معرّفُ الدعوى التي تربط القيم بمواضعها — `null` حتى تُستخرج الحزمة. */
    val claimRef: String? = null,
)

object Awjuh {
    /** زكاةُ حليّ الاستعمال المباح: تجب · لا تجب. */
    val HULIY = Wajh("zakat.huliy", listOf("TAJIB", "LA_TAJIB"))

    /**
     * ضمُّ أجناس الأثمان بعضِها إلى بعض في تكميل النصاب (الذهب والفضّة، ومعهما وعاءُ النقد والعروض):
     * لا يُضمّ (كلُّ جنسٍ بنصابه) · يُضمّ بالأجزاء (مجموعُ كسور الأنصبة ≥ 1) · يُضمّ بالقيمة.
     */
    val DAMM = Wajh("zakat.damm_dhahab_fidda", listOf("LA_DAMM", "DAMM_BIL_AJZA", "DAMM_BIL_QIMA"))

    /**
     * نصابُ النقد الورقيّ والعروض (ما لا وزنَ له) يُقدَّر بنصاب الذهب · بنصاب الفضّة · بالأنفع للفقير
     * (الأدنى منهما قيمةً).
     */
    val NISAB_NAQD = Wajh("zakat.nisab_naqd", listOf("DHAHAB", "FIDDA", "ANFA"))

    /** ما زاد على نصاب الأثمان: بحسابه قلّ أو كثر · لا شيءَ فيه حتى يبلغ خُمسَ النصاب (الأخماس). */
    val WAQAS_NAQD = Wajh("zakat.waqas_naqd", listOf("HISAB", "AKHMAS"))

    /** الدينُ الحالُّ على المزكّي: لا يمنع · يمنع في الأموال الباطنة (يُخصم من وعاء الأثمان). */
    val DAYN_YAMNA = Wajh("zakat.dayn_yamna", listOf("LA_YAMNA", "YAMNA_FI_AL_ATHMAN"))

    /** الدينُ المرجوُّ للمزكّي: يُزكّى الآن مع ماله · عند قبضه (فلا يدخل حسابَ هذا الحول). */
    val DAYN_MARJU = Wajh("zakat.dayn_marju", listOf("YUZAKKA_AL_AN", "INDA_AL_QABD"))

    /** الدينُ غيرُ المرجوّ: يُزكّى الآن · عند قبضه · لا زكاةَ فيه. والأخيران لا يُدخلانه حسابَ هذا الحول. */
    val DAYN_GHAYR_MARJU = Wajh("zakat.dayn_ghayr_marju", listOf("YUZAKKA_AL_AN", "INDA_AL_QABD", "LA_ZAKAT"))

    /** الأوقاصُ في البقر بين الأربعين والستّين: عفوٌ · بحسابها (لكلّ رأسٍ زاد ربعُ عُشر مسنّة). */
    val AWQAS = Wajh("zakat.awqas", listOf("AFW", "HISAB"))

    /**
     * الإبلُ فوق العشرين ومئة: «في كلّ أربعين بنتُ لبون وفي كلّ خمسين حقّة» من الحادية والعشرين ومئة ·
     * تُستأنف الفريضة (شاةٌ في كلّ خمس…) · حقّتان إلى الثلاثين ومئة ثمّ الأربعينات والخمسينات.
     */
    val IBIL_FAWQ_120 = Wajh("zakat.ibil_fawq_120", listOf("ARBAIN_KHAMSIN", "ISTINAF", "ARBAIN_KHAMSIN_MIN_130"))

    /** الغنمُ من إحدى وثلاثمئة إلى تسعٍ وتسعين وثلاثمئة: ثلاثُ شياه (الأربعُ بالأربعمئة) · أربعُ شياه. */
    val GHANAM_301 = Wajh("zakat.ghanam_301", listOf("ARBAA_BI_400", "ARBAA_BI_301"))

    /** الأنعامُ المعلوفة (غيرُ السائمة): لا زكاةَ فيها · تجب كالسائمة. */
    val ANAM_MALUFA = Wajh("zakat.anam_malufa", listOf("LA_ZAKAT", "TAJIB"))

    /** الزروعُ فيما دون خمسة أوسق: لا زكاةَ (النصابُ خمسةُ أوسق) · تجب في القليل والكثير. */
    val NISAB_ZURU = Wajh("zakat.nisab_zuru", listOf("KHAMSAT_AWSUQ", "LA_NISAB"))

    /** أجناسُ ما تجب فيه زكاةُ الخارج: كلُّ ما يُقصد بالزراعة · القوتُ المدّخر · المكيلُ المدّخر. */
    val AJNAS_ZURU = Wajh("zakat.ajnas_zuru", listOf("KULL_KHARIJ", "QUT_MUDDAKHAR", "MAKIL_MUDDAKHAR"))

    /** ما سُقي بالأمرين متفاضلاً: بالأغلب منهما · بالحساب (القسطُ من كلٍّ بقدره). */
    val SAQY_MUKHTALAT = Wajh("zakat.saqy_mukhtalat", listOf("AGHLAB", "HISAB"))

    /** الركاز: الخُمسُ في قليله وكثيره · لا شيءَ فيه حتى يبلغ نصابَ الأثمان. */
    val RIKAZ_NISAB = Wajh("zakat.rikaz_nisab", listOf("LA_NISAB", "NISAB"))

    /** زكاةُ الفطر من البُرّ: صاع · نصفُ صاع. */
    val FITR_BURR = Wajh("zakat.fitr_burr", listOf("SAA", "NISF_SAA"))

    /**
     * الذهبُ والفضّةُ المغشوشان (عيارٌ دون الخالص): يُعدّ الخالصُ وحده · إن غلب الخالصُ (فوق النصف)
     * عُدَّ الكلُّ ذهباً أو فضّة، وإلا فالخالصُ وحده.
     */
    val MAGHSHUSH = Wajh("zakat.maghshush", listOf("KHALIS", "GHALIB"))

    /**
     * وزنُ المثقال (الدينار) بالغرام — ⛔ **تقديراتٌ معاصرةٌ مختلفٌ فيها لا نصّ**: 4.25 (نصابُ الذهب 85غ)،
     * 4.24 (84.8غ)، 4.374 (87.48غ). والنصابُ نفسُه عشرون مثقالاً ثابتٌ في `Maqadir`.
     */
    val MITHQAL_GRAMS = Wajh("zakat.mithqal_grams", listOf("G4_25", "G4_24", "G4_374"))

    /** قيمةُ كلّ وجهٍ للمثقال بالغرام (تقديرٌ لا نصّ). */
    val MITHQAL_GRAM: Map<String, Kasr> = mapOf(
        "G4_25" to Kasr.parse("4.25"), "G4_24" to Kasr.parse("4.24"), "G4_374" to Kasr.parse("4.374"),
    )

    /**
     * وزنُ الدرهم بالغرام: 2.975 (نصابُ الفضّة 595غ) · سبعةُ أعشار المثقال المختار (`zakat.mithqal_grams`).
     * ⛔ تقديرٌ معاصرٌ مختلفٌ فيه لا نصّ؛ والنصابُ نفسُه مئتا درهم ثابتٌ في `Maqadir`.
     */
    val DIRHAM_GRAMS = Wajh("zakat.dirham_grams", listOf("G2_975", "SABAAT_ASHAR_MITHQAL"))

    /**
     * العملاتُ المشفّرة: نقدٌ (تُضمّ إلى وعاء الأثمان) · عروضُ تجارة (كذلك بقيمتها) · بحسب نيّة الاقتناء
     * (للتجارة ⇒ تُضمّ، وللاقتناء ⇒ لا زكاة). والأوّلان متساويان حساباً هنا ومتمايزان حكايةً وربطاً.
     */
    val CRYPTO = Wajh("zakat.crypto", listOf("NAQD", "URUD", "BI_NIYYA"))

    /**
     * الأسهم: عروضُ تجارةٍ بقيمتها السوقيّة كلِّها · بحسب نيّة الاقتناء (للتجارة ⇒ القيمةُ السوقيّة،
     * وللاقتناء ⇒ نصيبُ السهم من الموجودات الزكويّة للشركة، ويُطلب مدخلاً).
     */
    val ASHUM = Wajh("zakat.ashum", listOf("URUD", "BI_NIYYA"))

    val ALL: List<Wajh> = listOf(
        HULIY, DAMM, NISAB_NAQD, WAQAS_NAQD, DAYN_YAMNA, DAYN_MARJU, DAYN_GHAYR_MARJU, AWQAS, IBIL_FAWQ_120,
        GHANAM_301, ANAM_MALUFA, NISAB_ZURU, AJNAS_ZURU, SAQY_MUKHTALAT, RIKAZ_NISAB, FITR_BURR, MAGHSHUSH,
        MITHQAL_GRAMS, DIRHAM_GRAMS, CRYPTO, ASHUM,
    )

    fun byKey(key: String): Wajh = ALL.firstOrNull { it.key == key } ?: error("وجهٌ غيرُ معروف: $key")
}

/** توقّف الحسابُ على وجهٍ لم يُحسم أو لم يُؤذن بعرضه، أو على مدخلٍ ناقص: يُرفع ليُعلَن في الصنف. */
internal class Tawaqquf(val hal: Hal, val wajh: String? = null, val missing: Set<String> = emptySet()) : RuntimeException(null, null, false, false)

/**
 * يحسم الأوجه لمسألةٍ واحدة ويسجّل ما استُعمل. الترتيب: القيمةُ الصريحةُ في `Ikhtiyar.awjuh` أوّلاً،
 * ثمّ قيمةُ المذهب المسمّى، وإلا فالخلافُ موقوف.
 *
 * ⛔ وما لم يُربط لا يُستعمل إلا بـ`allowUnbound` — وحينئذٍ يُسجَّل `bound = false` فيعرضه الشرحُ تجريبيّاً.
 */
internal class Hasim(private val ikh: Ikhtiyar) {
    private val cache = LinkedHashMap<String, WajhUse>()
    /** ما استُعمل في الوحدة الجارية (صنفٌ أو وعاء) — يُصفَّر بـ`begin`. */
    private val current = LinkedHashSet<WajhUse>()

    init {
        for ((k, v) in ikh.awjuh) {
            val w = Awjuh.byKey(k)
            require(v in w.values) { "قيمةٌ ليست من قيم الوجه $k: $v" }
        }
    }

    fun begin() = current.clear()
    fun current(): List<WajhUse> = current.toList()

    fun get(w: Wajh): String {
        val use = cache[w.key] ?: resolve(w).also { cache[w.key] = it }
        current += use
        return use.value
    }

    private fun resolve(w: Wajh): WajhUse {
        val explicit = ikh.awjuh[w.key]
        if (explicit != null) {
            // القيمةُ الصريحة مربوطةٌ إن شهد الجسرُ أنّها قولُ مذهبٍ بموضعه ≥R2 (D-226)
            val ref = ikh.rabt.anyRef(w.key, explicit)?.second
            val bound = w.bound || ref != null
            if (!bound && !ikh.allowUnbound) throw Tawaqquf(Hal.GHAYR_MARBUT, w.key)
            return WajhUse(w.key, explicit, Masdar.IKHTIYAR, null, bound, ref)
        }
        val m = ikh.madhhab ?: throw Tawaqquf(Hal.KHILAF_MAWQUF, w.key)
        val value = MadhahibGhayrMarbuta.of(w.key, m)?.value ?: throw Tawaqquf(Hal.KHILAF_MAWQUF, w.key)
        // ونسبتُها إلى المذهب مربوطةٌ إن ربطها الجسرُ بالقيمة نفسها لهذا المذهب — ولا تُقلب أعلامُ الجدول
        val ref = ikh.rabt.ref(w.key, m, value)
        val bound = (MadhahibGhayrMarbuta.of(w.key, m)!!.bound && w.bound) || ref != null
        if (!bound && !ikh.allowUnbound) throw Tawaqquf(Hal.GHAYR_MARBUT, w.key)
        return WajhUse(w.key, value, Masdar.MADHHAB, m, bound, ref)
    }
}
