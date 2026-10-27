package app.fiqhlab.packs.zakat

/**
 * نموذجُ مدخلات حاسبة الزكاة ومخرجاتها (MZ · §ك). لا نصَّ للمستخدم هنا (INV-11): كلُّ ما يُعرض
 * رمزٌ يُبنى عليه مفتاحُ نصٍّ في `ZakatExplain`.
 *
 * ⛔ لا شبكةَ إطلاقاً: سعرُ غرام الذهب والفضّة **يُدخله المستخدم** (`Asar`)، وغيابُه يُعلَن نقصاً
 * (`Hal.NAQIS`) حيث يُحتاج إليه، ولا يُفترض له رقم.
 */

enum class Madhhab { HANAFI, MALIKI, SHAFII, HANBALI }

/**
 * سبيكةٌ أو قطعةٌ بوزنها وعيارها. الذهبُ عيارُه من 24 (عيار 21 ⇒ 21/24 خالص)، والفضّةُ من 1000
 * (925 ⇒ 925/1000 خالص).
 */
data class Qita(val gram: Kasr, val iyar: Int)

/** سعرُ الغرام **الخالص** (ذهب عيار 24 · فضّة 1000) بعملة المستخدم؛ `null` = لم يُدخَل. */
data class Asar(val dhahab: Kasr? = null, val fidda: Kasr? = null)

/**
 * أوزانٌ تحويليّة — ⛔ **تقديراتٌ معاصرةٌ شائعة لا نصٌّ ولا قولُ مذهب**، فهي مدخلٌ قابلٌ للتعديل
 * ويُعرض في الشرح ما استُعمل منها:
 * - `mithqalGram`: وزنُ المثقال (الدينار) بالغرام؛ الشائعُ 4.25.
 * - الدرهمُ سبعةُ أعشار المثقال (وزنُ سبعة: كلُّ عشرة دراهم سبعةُ مثاقيل) — هذا من الأصل لا التقدير.
 * - `saaKg`: وزنُ الصاع بالكيلوغرام لما يُدخَل وزناً؛ الشائعُ 2.04 (ويختلف بالحبّ، وصاعُ الحنفيّة
 *   أكبر — لم يُبنَ وجهاً بعد، فيُعدَّل المدخلُ).
 */
data class Awzan(val mithqalGram: Kasr = Kasr.of(17, 4), val saaKg: Kasr = Kasr.of(51, 25)) {
    val dirhamGram: Kasr get() = mithqalGram * Kasr.of(7, 10)
}

/** وحدةُ مقدار الزرع: الصاعُ كيلاً، أو الكيلوغرامُ وزناً (ويُحوَّل بـ`Awzan.saaKg`). */
enum class Wahda { SAA, KG }

/**
 * زرعٌ أو ثمرٌ من **جنسٍ واحد** (ضمُّ الأجناس بعضِها إلى بعض في النصاب لم يُبنَ).
 * أوصافُه الثلاثة تُدخَل لأنّ أجناس ما تجب فيه موضعُ خلاف (`zakat.ajnas_zuru`).
 */
data class Zar(
    val miqdar: Kasr,
    val wahda: Wahda = Wahda.SAA,
    /** نسبةُ ما سُقي بلا كلفة في `[0, 1]`. */
    val bilaKulfa: Kasr = Kasr.ONE,
    /** قوتٌ (يُقتات). */
    val qut: Boolean = true,
    /** يُدَّخر (يبقى ولا يفسد). */
    val yuddakhar: Boolean = true,
    /** يُكال (لا يُعدّ ولا يُقدَّر بغير الكيل). */
    val yukal: Boolean = true,
)

/** أنعامٌ من صنفٍ واحد بعددها، وسائمةٌ (ترعى أكثرَ الحول) أم معلوفة. */
data class Anam(val adad: Int, val saima: Boolean = true)

data class ZakatInput(
    /** النقدُ والأرصدة بعملة المستخدم. */
    val naqd: Kasr = Kasr.ZERO,
    /** عروضُ التجارة بقيمتها يوم الحول. */
    val urud: Kasr = Kasr.ZERO,
    /** ديونٌ للمزكّي على مليءٍ مقرٍّ (مرجوّة). */
    val daynMarju: Kasr = Kasr.ZERO,
    /** ديونٌ للمزكّي على معسرٍ أو جاحد (غيرُ مرجوّة). */
    val daynGhayrMarju: Kasr = Kasr.ZERO,
    /** ديونٌ حالّةٌ على المزكّي. */
    val daynAlayh: Kasr = Kasr.ZERO,
    val dhahab: List<Qita> = emptyList(),
    val fidda: List<Qita> = emptyList(),
    /** حليُّ الاستعمال المباح — مفصولٌ لأنّ زكاته موضعُ خلاف (`zakat.huliy`). */
    val huliyDhahab: List<Qita> = emptyList(),
    val huliyFidda: List<Qita> = emptyList(),
    val asar: Asar = Asar(),
    /** حال الحولُ على النقد والذهب والفضّة والعروض والأنعام (الزروعُ والركازُ لا حولَ لهما). */
    val haulTamm: Boolean = true,
    val zuru: List<Zar> = emptyList(),
    val ibil: Anam = Anam(0),
    val baqar: Anam = Anam(0),
    val ghanam: Anam = Anam(0),
    /** الركاز بقيمته. */
    val rikaz: Kasr = Kasr.ZERO,
    /** عددُ النفوس في زكاة الفطر. */
    val nufus: Int = 0,
    /** تُخرَج الفطرةُ من البُرّ (القمح)؟ — مقدارُها منه موضعُ خلاف (`zakat.fitr_burr`). */
    val fitrBurr: Boolean = false,
    val awzan: Awzan = Awzan(),
) {
    /** مدخلٌ لا معنى له يُرفض بخطأ برمجيّ لا بحكم: ليس مسألةً فقهيّة أصلاً. */
    fun validate() {
        for ((k, v) in listOf("naqd" to naqd, "urud" to urud, "dayn_marju" to daynMarju,
            "dayn_ghayr_marju" to daynGhayrMarju, "dayn_alayh" to daynAlayh, "rikaz" to rikaz)) {
            require(!v.isNegative) { "قيمةٌ سالبة: $k" }
        }
        dhahab.forEach { require(!it.gram.isNegative && it.iyar in 1..24) { "قطعة ذهبٍ لا تصحّ: $it" } }
        huliyDhahab.forEach { require(!it.gram.isNegative && it.iyar in 1..24) { "حليُّ ذهبٍ لا يصحّ: $it" } }
        fidda.forEach { require(!it.gram.isNegative && it.iyar in 1..1000) { "قطعة فضّةٍ لا تصحّ: $it" } }
        huliyFidda.forEach { require(!it.gram.isNegative && it.iyar in 1..1000) { "حليُّ فضّةٍ لا يصحّ: $it" } }
        asar.dhahab?.let { require(it.isPositive) { "سعرُ الذهب غيرُ موجب" } }
        asar.fidda?.let { require(it.isPositive) { "سعرُ الفضّة غيرُ موجب" } }
        zuru.forEach {
            require(!it.miqdar.isNegative) { "مقدارٌ سالب" }
            require(!it.bilaKulfa.isNegative && it.bilaKulfa <= Kasr.ONE) { "نسبةُ السقي خارج [0، 1]" }
        }
        for (a in listOf(ibil, baqar, ghanam)) require(a.adad >= 0) { "عددٌ سالب" }
        require(nufus >= 0) { "عددُ النفوس سالب" }
        require(awzan.mithqalGram.isPositive && awzan.saaKg.isPositive) { "وزنٌ تحويليٌّ غيرُ موجب" }
    }
}

/** الأصناف كما تُعرض نتيجتُها؛ والزروعُ صفٌّ لكلّ مدخل (`SinfResult.index`). */
enum class Sinf { NAQD, DHAHAB, HULIY_DHAHAB, FIDDA, HULIY_FIDDA, ZAR, IBIL, BAQAR, GHANAM, RIKAZ, FITR }

/** الأصنافُ النقديّة: تدخل «مجموعَ الواجب نقداً». الزروعُ والأنعامُ والفطرةُ تُخرَج من أعيانها. */
val NAQDI = setOf(Sinf.NAQD, Sinf.DHAHAB, Sinf.HULIY_DHAHAB, Sinf.FIDDA, Sinf.HULIY_FIDDA, Sinf.RIKAZ)

enum class Hal {
    /** بلغ النصاب ووجب فيه ما في `khiyarat`. */
    WAJIB,
    /** لم يبلغ النصاب. */
    DUNA_NISAB,
    /** لا زكاةَ فيه لسببٍ غير النصاب (لم يحُل الحول · معلوفة · حليٌّ عند من لا يزكّيه · استغرقه الدين…). */
    LA_ZAKAT,
    /** الحكمُ يتوقّف على وجهٍ مختلَفٍ فيه لم يُحسم (لا مذهبَ مسمّى، أو لا قيمةَ معروفةً للمذهب فيه). */
    KHILAF_MAWQUF,
    /** ⛔ الوجهُ الحاسمُ غيرُ مربوطٍ بدعوى، والعرضُ لم يُؤذن له (`allowUnbound = false`). */
    GHAYR_MARBUT,
    /** نقص مدخلٌ لازم (سعرُ الذهب أو الفضّة). */
    NAQIS,
}

/** نوعُ الواجب. */
enum class Naw {
    /** نقدٌ بعملة المستخدم. */
    NAQD,
    /** غراماتُ ذهبٍ كما عُدَّت في النصاب (خالصاً أو بغالبه بحسب `zakat.maghshush`). */
    DHAHAB_GHRAM,
    FIDDA_GHRAM,
    SAA, KG,
    /** شاةٌ (جذعُ ضأنٍ أو ثنيُّ معز). */
    SHAT,
    /** بنتُ مخاض: أنثى إبلٍ لها سنةٌ ودخلت في الثانية. */
    BINT_MAKHAD,
    /** بنتُ لبون: لها سنتان ودخلت في الثالثة. */
    BINT_LABUN,
    /** حِقّة: لها ثلاثٌ ودخلت في الرابعة. */
    HIQQA,
    /** جَذَعة: لها أربعٌ ودخلت في الخامسة. */
    JADHAA,
    /** تبيعٌ أو تبيعة: من البقر لها سنة. */
    TABI,
    /** مُسنّة: من البقر لها سنتان. */
    MUSINNA,
}

data class Wajib(val naw: Naw, val qadr: Kasr)

/** من أين جاءت قيمةُ الوجه: من المذهب المسمّى أم من اختيارٍ صريح لقيمة الوجه. */
enum class Masdar { MADHHAB, IKHTIYAR }

/** وجهٌ استُعمل في الحساب بقيمته، ومصدرِها، وحالِ ربطه بدعوى. */
data class WajhUse(val key: String, val value: String, val masdar: Masdar, val madhhab: Madhhab?, val bound: Boolean)

/**
 * ما يحسم الأوجه: مذهبٌ مسمّى، أو قيمٌ صريحةٌ لأوجهٍ بعينها (تُقدَّم على المذهب)، و`allowUnbound`
 * — ⛔ **للاختبار والتطوير وحدهما**: بدونه لا يُعرض حسابٌ حسمه وجهٌ غيرُ مربوطٍ بدعوى.
 */
data class Ikhtiyar(
    val madhhab: Madhhab? = null,
    val awjuh: Map<String, String> = emptyMap(),
    val allowUnbound: Boolean = false,
)

data class SinfResult(
    val sinf: Sinf,
    /** ترتيبُ المدخل في الأصناف المتعدّدة (الزروع)؛ وصفرٌ لغيرها. */
    val index: Int = 0,
    val hal: Hal,
    /** بلغ النصاب؟ `null` حيث لا معنى للسؤال أو لم يُحسم. */
    val nisab: Boolean? = null,
    /** رمزُ السبب (`zakat_sabab_<sabab>`) ووسائطه أعداداً. */
    val sabab: String = "",
    val sababArgs: List<String> = emptyList(),
    /** الواجب: بدائلُ يُخيَّر بينها (مئتا بعير: أربعُ حقاقٍ أو خمسُ بنات لبون)؛ والأوّلُ الأصل. */
    val khiyarat: List<List<Wajib>> = emptyList(),
    /** قيمةُ الواجب نقداً للأصناف النقديّة (`null` إن نقص السعر أو لم يجب). */
    val qima: Kasr? = null,
    val awjuh: List<WajhUse> = emptyList(),
    /** الوجهُ الذي توقّف عليه الحكم (`KHILAF_MAWQUF` · `GHAYR_MARBUT`). */
    val mawqufBi: String? = null,
    /** مفاتيحُ المدخلات الناقصة (`asar.dhahab` · `asar.fidda`). */
    val missing: Set<String> = emptySet(),
) {
    val key get() = if (sinf == Sinf.ZAR) "ZAR#$index" else sinf.name
}

data class ZakatResult(
    val asnaf: List<SinfResult>,
    /** مجموعُ الواجب نقداً في الأصناف النقديّة؛ `null` إن لم يكتمل (خلافٌ موقوفٌ أو سعرٌ ناقص). */
    val majmuNaqdan: Kasr?,
    val missing: Set<String>,
    val ikhtiyar: Ikhtiyar,
    /** الأوزانُ التحويليّة المستعملة (تُعرض في الشرح لأنّها تقدير). */
    val awzan: Awzan = Awzan(),
) {
    /** الأوجهُ المستعملة كلُّها بلا تكرار، بترتيب أوّل ظهور. */
    val awjuh: List<WajhUse> get() = asnaf.flatMap { it.awjuh }.distinct()
    operator fun get(key: String): SinfResult? = asnaf.firstOrNull { it.key == key }
    operator fun get(s: Sinf): SinfResult? = asnaf.firstOrNull { it.sinf == s }
}
