package app.fiqhlab.packs.zakat

/**
 * نموذجُ مدخلات حاسبة الزكاة ومخرجاتها (MZ · §ك). لا نصَّ للمستخدم هنا (INV-11): كلُّ ما يُعرض
 * رمزٌ يُبنى عليه مفتاحُ نصٍّ في `ZakatExplain`.
 *
 * ⛔ لا شبكةَ إطلاقاً: أسعارُ الصرف وسعرُ غرام الذهب والفضّة **يُدخلها المستخدم**، وغيابُ ما يلزم منها
 * يُعلَن نقصاً (`Hal.NAQIS`) بمفتاحه (`sarf.EUR` · `asar.dhahab`)، ولا يُفترض له رقم.
 */

enum class Madhhab { HANAFI, MALIKI, SHAFII, HANBALI }

/** مبلغٌ بعملته (رمز ISO 4217)؛ `umla = null` = بعملة التقرير. */
data class Mablagh(val qadr: Kasr, val umla: String? = null)

/**
 * وحداتُ الوزن. الأونصةُ التروية والتولةُ **تعريفان دوليّان بالغرام بالضبط** (لا تقدير):
 * الأونصةُ التروية = 31.1034768 غ، والتولة = 180 حبّةً ترويّة = 11.6638038 غ. أمّا المثقالُ بالغرام
 * فموضعُ اختلافٍ بين المعاصرين فهو وجهٌ (`zakat.mithqal_grams`) لا ثابت.
 */
enum class WahdaWazn { GRAM, KG, OUNCE_TROY, TOLA, MITHQAL }

/**
 * النقاوة: أجزاءٌ من مقام — قيراطٌ من 24 (عيار 21 ⇒ 21/24) أو بالألف ‰ (916 ⇒ 916/1000). وتُقبل
 * أجزاءٌ كسريّة («22.5» قيراطاً) لحقلٍ حرّ.
 */
data class Naqawa(val ajza: Kasr, val maqam: Int) {
    val nisba: Kasr get() = ajza / maqam

    companion object {
        fun qirat(k: Kasr) = Naqawa(k, 24)
        fun qirat(k: Int) = Naqawa(Kasr.of(k), 24)
        fun permille(p: Kasr) = Naqawa(p, 1000)
        fun permille(p: Int) = Naqawa(Kasr.of(p), 1000)
    }
}

/** سبيكةٌ أو قطعةٌ بوزنها ووحدته ونقاوتها. **المحتوى الخالص** = الوزن × النقاوة. */
data class Qita(val wazn: Kasr, val naqawa: Naqawa, val wahda: WahdaWazn = WahdaWazn.GRAM) {
    companion object {
        fun qirat(wazn: Kasr, k: Int, wahda: WahdaWazn = WahdaWazn.GRAM) = Qita(wazn, Naqawa.qirat(k), wahda)
        fun permille(wazn: Kasr, p: Int, wahda: WahdaWazn = WahdaWazn.GRAM) = Qita(wazn, Naqawa.permille(p), wahda)
    }
}

/** سعرُ الغرام **الخالص** (ذهب 24 · فضّة 1000) بأيّ عملة؛ `null` = لم يُدخَل. */
data class Asar(val dhahab: Mablagh? = null, val fidda: Mablagh? = null) {
    companion object {
        /** سعران بعملة التقرير. */
        fun of(dhahab: Kasr? = null, fidda: Kasr? = null) = Asar(dhahab?.let { Mablagh(it) }, fidda?.let { Mablagh(it) })
    }
}

/**
 * ⛔ تقديرٌ معاصرٌ شائع لا نصٌّ ولا قولُ مذهب: وزنُ الصاع بالكيلوغرام لما يُدخَل من الزروع وزناً؛
 * الشائعُ 2.04 (ويختلف بالحبّ، وصاعُ الحنفيّة أكبر — لم يُبنَ وجهاً بعد، فيُعدَّل المدخل).
 */
data class Awzan(val saaKg: Kasr = Kasr.of(51, 25))

/** وحدةُ مقدار الزرع: الصاعُ كيلاً، أو الكيلوغرامُ وزناً (ويُحوَّل بـ`Awzan.saaKg`). */
enum class Wahda { SAA, KG }

/**
 * زرعٌ أو ثمرٌ من **جنسٍ واحد** (ضمُّ الأجناس بعضِها إلى بعض في النصاب لم يُبنَ).
 * أوصافُه الثلاثة تُدخَل لأنّ أجناس ما تجب فيه موضعُ خلاف (`zakat.ajnas_zuru`).
 */
data class Zar(
    val miqdar: Kasr,
    val wahda: Wahda = Wahda.SAA,
    /** نسبةُ ما سُقي بلا كلفة في `[0, 1]` (1 = مطرٌ أو عيونٌ كلَّه · 0 = بكلفةٍ كلَّه). */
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

/**
 * محفظةُ عملةٍ مشفّرة أو أسهم بقيمتها السوقيّة، ونيّةُ اقتنائها (للتجارة أم للاقتناء)، و`hissa`: نصيبُ
 * السهم من الموجودات الزكويّة للشركة (لا يُطلب إلا حيث يحسم الوجهُ به).
 */
data class Haqiba(val qima: Mablagh, val lilTijara: Boolean = false, val hissa: Mablagh? = null)

data class ZakatInput(
    /** عملةُ التقرير (ISO 4217). «XXX» (لا عملة) = لم تُختر: تُعرض القيمُ دقيقةً بلا تقريب. */
    val umla: String = "XXX",
    /** سعرُ الصرف: كم وحدةً من عملة التقرير تساوي وحدةً من العملة الأخرى — يُدخله المستخدم. */
    val sarf: Map<String, Kasr> = emptyMap(),
    /** النقدُ والأرصدة، كلٌّ بعملته. */
    val naqd: List<Mablagh> = emptyList(),
    /** عروضُ التجارة بقيمتها يوم الحول. */
    val urud: List<Mablagh> = emptyList(),
    /** ديونٌ للمزكّي على مليءٍ مقرٍّ (مرجوّة). */
    val daynMarju: List<Mablagh> = emptyList(),
    /** ديونٌ للمزكّي على معسرٍ أو جاحد (غيرُ مرجوّة). */
    val daynGhayrMarju: List<Mablagh> = emptyList(),
    /** ديونٌ حالّةٌ على المزكّي. */
    val daynAlayh: List<Mablagh> = emptyList(),
    val dhahab: List<Qita> = emptyList(),
    val fidda: List<Qita> = emptyList(),
    /** حليُّ الاستعمال المباح — مفصولٌ لأنّ زكاته موضعُ خلاف (`zakat.huliy`). */
    val huliyDhahab: List<Qita> = emptyList(),
    val huliyFidda: List<Qita> = emptyList(),
    val asar: Asar = Asar(),
    /** العملاتُ المشفّرة — صنفٌ مستقلّ، وتقويمُها وجهٌ (`zakat.crypto`). */
    val crypto: List<Haqiba> = emptyList(),
    /** الأسهم — صنفٌ مستقلّ، وتقويمُها وجهٌ (`zakat.ashum`). */
    val ashum: List<Haqiba> = emptyList(),
    /** حال الحولُ على الأثمان والعروض والأنعام (الزروعُ والركازُ لا حولَ لهما). */
    val haulTamm: Boolean = true,
    val zuru: List<Zar> = emptyList(),
    val ibil: Anam = Anam(0),
    val baqar: Anam = Anam(0),
    val ghanam: Anam = Anam(0),
    /** الركاز بقيمته. */
    val rikaz: List<Mablagh> = emptyList(),
    /** عددُ النفوس في زكاة الفطر. */
    val nufus: Int = 0,
    /** تُخرَج الفطرةُ من البُرّ (القمح)؟ — مقدارُها منه موضعُ خلاف (`zakat.fitr_burr`). */
    val fitrBurr: Boolean = false,
    val awzan: Awzan = Awzan(),
) {
    /** كلُّ مبلغٍ مدخَل (لفحص العملات وأسعار صرفها). */
    val mabaligh: List<Mablagh>
        get() = naqd + urud + daynMarju + daynGhayrMarju + daynAlayh + rikaz + listOfNotNull(asar.dhahab, asar.fidda) +
            (crypto + ashum).flatMap { listOfNotNull(it.qima, it.hissa) }

    /** مدخلٌ لا معنى له يُرفض بخطأ برمجيّ لا بحكم: ليس مسألةً فقهيّة أصلاً. */
    fun validate() {
        require(Umlat.exists(umla)) { "عملةُ التقرير ليست في ISO 4217: $umla" }
        for ((c, r) in sarf) {
            require(Umlat.exists(c)) { "عملةٌ ليست في ISO 4217: $c" }
            require(r.isPositive) { "سعرُ صرفٍ غيرُ موجب: $c" }
        }
        for (m in mabaligh) {
            require(!m.qadr.isNegative) { "مبلغٌ سالب: $m" }
            m.umla?.let { require(Umlat.exists(it)) { "عملةٌ ليست في ISO 4217: $it" } }
        }
        asar.dhahab?.let { require(it.qadr.isPositive) { "سعرُ الذهب غيرُ موجب" } }
        asar.fidda?.let { require(it.qadr.isPositive) { "سعرُ الفضّة غيرُ موجب" } }
        for (q in dhahab + fidda + huliyDhahab + huliyFidda) {
            require(!q.wazn.isNegative) { "وزنٌ سالب: $q" }
            require(q.naqawa.maqam == 24 || q.naqawa.maqam == 1000) { "مقامُ نقاوةٍ غيرُ معروف: $q" }
            require(q.naqawa.ajza.isPositive && q.naqawa.nisba <= Kasr.ONE) { "نقاوةٌ خارج (0، 1]: $q" }
        }
        zuru.forEach {
            require(!it.miqdar.isNegative) { "مقدارٌ سالب" }
            require(!it.bilaKulfa.isNegative && it.bilaKulfa <= Kasr.ONE) { "نسبةُ السقي خارج [0، 1]" }
        }
        for (a in listOf(ibil, baqar, ghanam)) require(a.adad >= 0) { "عددٌ سالب" }
        require(nufus >= 0) { "عددُ النفوس سالب" }
        require(awzan.saaKg.isPositive) { "وزنُ الصاع غيرُ موجب" }
    }
}

/** الأصناف كما تُعرض نتيجتُها؛ والزروعُ والعملاتُ المشفّرةُ والأسهمُ صفٌّ لكلّ مدخل (`SinfResult.index`). */
enum class Sinf { NAQD, CRYPTO, ASHUM, DHAHAB, HULIY_DHAHAB, FIDDA, HULIY_FIDDA, ZAR, IBIL, BAQAR, GHANAM, RIKAZ, FITR }

/** الأصنافُ المتعدّدة المدخلات (مفتاحُها «الصنف#الترتيب»). */
val MUTAADDID = setOf(Sinf.ZAR, Sinf.CRYPTO, Sinf.ASHUM)

/** الأصنافُ النقديّة: تدخل «مجموعَ الواجب نقداً». الزروعُ والأنعامُ والفطرةُ تُخرَج من أعيانها. */
val NAQDI = setOf(Sinf.NAQD, Sinf.CRYPTO, Sinf.ASHUM, Sinf.DHAHAB, Sinf.HULIY_DHAHAB, Sinf.FIDDA, Sinf.HULIY_FIDDA, Sinf.RIKAZ)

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
    /** نقص مدخلٌ لازم (سعرُ صرفٍ لعملةٍ مستعملة، أو سعرُ الذهب أو الفضّة، أو حصّةُ السهم). */
    NAQIS,
}

/** نوعُ الواجب. */
enum class Naw {
    /** نقدٌ بعملة التقرير. */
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

/**
 * وجهٌ استُعمل في الحساب بقيمته، ومصدرِها، وحالِ ربطه بدعوى، و`ref` شاهدُه من الجسر (`ZakatRabt`) إن رُبط
 * — مسألتُه وقولُه في الحزمة، فيحيل الشرحُ إليه (لا حكمَ بلا مصدر).
 */
data class WajhUse(
    val key: String, val value: String, val masdar: Masdar, val madhhab: Madhhab?, val bound: Boolean,
    val ref: ZakatRabt.Ref? = null,
)

/**
 * ما يحسم الأوجه: مذهبٌ مسمّى، أو قيمٌ صريحةٌ لأوجهٍ بعينها (تُقدَّم على المذهب)، و`allowUnbound`
 * — ⛔ **للاختبار والتطوير وحدهما**: بدونه لا يُعرض حسابٌ حسمه وجهٌ غيرُ مربوطٍ بدعوى.
 */
data class Ikhtiyar(
    val madhhab: Madhhab? = null,
    val awjuh: Map<String, String> = emptyMap(),
    val allowUnbound: Boolean = false,
    /** جسرُ الأوجه إلى دعاواها (D-226) كما شُحن في الحزمة؛ وبدونه لا وجهَ مربوط. */
    val rabt: ZakatRabt = ZakatRabt.EMPTY,
)

data class SinfResult(
    val sinf: Sinf,
    /** ترتيبُ المدخل في الأصناف المتعدّدة (`MUTAADDID`)؛ وصفرٌ لغيرها. */
    val index: Int = 0,
    val hal: Hal,
    /** بلغ النصاب؟ `null` حيث لا معنى للسؤال أو لم يُحسم. */
    val nisab: Boolean? = null,
    /** رمزُ السبب (`zakat_sabab_<sabab>`) ووسائطه أعداداً. */
    val sabab: String = "",
    val sababArgs: List<String> = emptyList(),
    /** الواجب: بدائلُ يُخيَّر بينها (مئتا بعير: أربعُ حقاقٍ أو خمسُ بنات لبون)؛ والأوّلُ الأصل. */
    val khiyarat: List<List<Wajib>> = emptyList(),
    /** قيمةُ الواجب نقداً بعملة التقرير **دقيقةً** للأصناف النقديّة (`null` إن نقص السعر أو لم يجب). */
    val qima: Kasr? = null,
    /** القيمةُ مقرَّبةً للعرض وحده بخانات عملة التقرير (ISO 4217)؛ `null` إن لم تكن قيمةٌ أو لا خانات. */
    val qimaMuqarraba: String? = null,
    val awjuh: List<WajhUse> = emptyList(),
    /** الوجهُ الذي توقّف عليه الحكم (`KHILAF_MAWQUF` · `GHAYR_MARBUT`). */
    val mawqufBi: String? = null,
    /** مفاتيحُ المدخلات الناقصة (`asar.dhahab` · `sarf.EUR` · `ashum.hissa`). */
    val missing: Set<String> = emptySet(),
) {
    val key get() = if (sinf in MUTAADDID) "${sinf.name}#$index" else sinf.name
}

data class ZakatResult(
    val asnaf: List<SinfResult>,
    /** مجموعُ الواجب نقداً **دقيقاً** في الأصناف النقديّة؛ `null` إن لم يكتمل (خلافٌ موقوفٌ أو سعرٌ ناقص). */
    val majmuNaqdan: Kasr?,
    val missing: Set<String>,
    val ikhtiyar: Ikhtiyar,
    val awzan: Awzan = Awzan(),
    /** عملةُ التقرير. */
    val umla: String = "XXX",
    /**
     * المجموعُ مقرَّباً للعرض: يُقرَّب **المجموعُ الدقيق** مرّةً واحدة، لا مجموعُ المقرَّبات —
     * فلا يتراكم خطأُ تقريبٍ بين الأصناف.
     */
    val majmuMuqarrab: String? = null,
) {
    /** الأوجهُ المستعملة كلُّها بلا تكرار، بترتيب أوّل ظهور. */
    val awjuh: List<WajhUse> get() = asnaf.flatMap { it.awjuh }.distinct()
    operator fun get(key: String): SinfResult? = asnaf.firstOrNull { it.key == key }
    operator fun get(s: Sinf): SinfResult? = asnaf.firstOrNull { it.sinf == s }
}
