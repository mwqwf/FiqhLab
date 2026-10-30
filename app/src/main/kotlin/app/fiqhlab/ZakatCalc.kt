package app.fiqhlab

import app.fiqhlab.packs.zakat.Anam
import app.fiqhlab.packs.zakat.Asar
import app.fiqhlab.packs.zakat.Awjuh
import app.fiqhlab.packs.zakat.Awzan
import app.fiqhlab.packs.zakat.Hal
import app.fiqhlab.packs.zakat.Haqiba
import app.fiqhlab.packs.zakat.Ikhtiyar
import app.fiqhlab.packs.zakat.Kasr
import app.fiqhlab.packs.zakat.Mablagh
import app.fiqhlab.packs.zakat.MadhahibGhayrMarbuta
import app.fiqhlab.packs.zakat.Madhhab
import app.fiqhlab.packs.zakat.Maqadir
import app.fiqhlab.packs.zakat.Masdar
import app.fiqhlab.packs.zakat.MUTAADDID
import app.fiqhlab.packs.zakat.NAQDI
import app.fiqhlab.packs.zakat.Naqawa
import app.fiqhlab.packs.zakat.Qita
import app.fiqhlab.packs.zakat.Sharh
import app.fiqhlab.packs.zakat.Sinf
import app.fiqhlab.packs.zakat.SinfResult
import app.fiqhlab.packs.zakat.Taqrib
import app.fiqhlab.packs.zakat.Wahda
import app.fiqhlab.packs.zakat.WahdaWazn
import app.fiqhlab.packs.zakat.WajhUse
import app.fiqhlab.packs.zakat.Zakat
import app.fiqhlab.packs.zakat.ZakatExplain
import app.fiqhlab.packs.zakat.ZakatInput
import app.fiqhlab.packs.zakat.ZakatRabt
import app.fiqhlab.packs.zakat.ZakatResult
import app.fiqhlab.packs.zakat.Zar
import java.math.BigInteger
import java.util.Currency
import java.util.Locale

/*
 * منطقُ حاسبة الزكاة في الواجهة (§ك المرحلة الثانية · D-199): قراءةُ المدخلات كما يكتبها الناس، وبناءُ
 * `ZakatInput` منها، وطلبُ التقرير من المحرّك القائم (`Zakat.solve` و`ZakatExplain.explain`) **بلا حسابٍ
 * ثانٍ**، وصياغتُه أسطراً تُعرض وتُشارك نصّاً. ⛔ لا نصَّ للمستخدم هنا (INV-11): كلُّ ما يُقال مفتاحٌ
 * ووسائطه يُترجم بلغة الواجهة؛ ولا حكمَ فقهيّاً يُقرَّر هنا، ولا سعرَ يُخمَّن: ما نقص يُعلَن بعينه.
 * والطبقةُ كلُّها بلا أندرويد فتُختبر على JVM (`ZakatCalcTest`).
 */

/** أصنافُ الإدخال: يُضاف منها ما يلزم ولا يُعرض الباقي (INV-10). */
enum class ZakatKind { NAQD, DHAHAB, FIDDA, URUD, DUYUN, ASHUM, CRYPTO, ANAM, ZURU, RIKAZ, FITR }

/** مبلغٌ كما يُدخَل: نصُّه، وعملتُه (`null` = عملةُ التقرير). */
data class MablaghIn(val amount: String = "", val umla: String? = null)

/** قطعةُ ذهبٍ أو فضّة: وزنُها ووحدتُه، ونقاوتُها قيراطاً أو بالألف، وهل هي حليُّ استعمالٍ مباح. */
data class QitaIn(
    val wazn: String = "",
    val wahda: WahdaWazn = WahdaWazn.GRAM,
    val naqawa: String = "",
    val bilAlf: Boolean = false,
    val huliy: Boolean = false,
)

/** سهمٌ أو عملةٌ مشفّرة: القيمةُ السوقيّة بعملتها، والنيّة، وحصّةُ السهم من الموجودات الزكويّة (بالعملة نفسها). */
data class HaqibaIn(val qima: String = "", val umla: String? = null, val lilTijara: Boolean = false, val hissa: String = "")

/** السقي: بلا كلفة (مطرٌ أو عيون) · بكلفة · بهما (ونسبةُ ما بلا كلفة مئويّةً). */
enum class Saqy { BILA_KULFA, BIKULFA, MUKHTALAT }

data class ZarIn(
    val miqdar: String = "",
    val wahda: Wahda = Wahda.KG,
    val saqy: Saqy = Saqy.BILA_KULFA,
    /** نسبةُ ما سُقي بلا كلفة مئويّةً (للسقي المختلط وحده). */
    val nisba: String = "",
    val qut: Boolean = true,
    val yuddakhar: Boolean = true,
    val yukal: Boolean = true,
)

data class AnamIn(val adad: String = "", val saima: Boolean = true)

/** مدخلاتُ الحاسبة كلُّها قيماً خالصة (تُبنى منها الحالُ ويُختبر بها بلا واجهة). */
data class ZakatForm(
    /** عملةُ التقرير (ISO 4217)؛ `null` = لم تُختر (فتُعرض القيمُ دقيقةً بلا تقريب). */
    val umla: String? = null,
    /** سعرُ الصرف نصّاً لكلّ عملةٍ أخرى: كم وحدةً من عملة التقرير تساوي وحدةً منها. */
    val sarf: Map<String, String> = emptyMap(),
    val naqd: List<MablaghIn> = emptyList(),
    val urud: List<MablaghIn> = emptyList(),
    val daynMarju: List<MablaghIn> = emptyList(),
    val daynGhayrMarju: List<MablaghIn> = emptyList(),
    val daynAlayh: List<MablaghIn> = emptyList(),
    val dhahab: List<QitaIn> = emptyList(),
    val fidda: List<QitaIn> = emptyList(),
    /** سعرُ غرام الذهب الخالص (عيار 24) والفضّة الخالصة (999) بأيّ عملة. */
    val asarDhahab: MablaghIn = MablaghIn(),
    val asarFidda: MablaghIn = MablaghIn(),
    val crypto: List<HaqibaIn> = emptyList(),
    val ashum: List<HaqibaIn> = emptyList(),
    val haulTamm: Boolean = true,
    val zuru: List<ZarIn> = emptyList(),
    val ibil: AnamIn = AnamIn(),
    val baqar: AnamIn = AnamIn(),
    val ghanam: AnamIn = AnamIn(),
    val rikaz: List<MablaghIn> = emptyList(),
    val nufus: String = "",
    val fitrBurr: Boolean = false,
    /** وزنُ الصاع بالكيلوغرام (فارغٌ = التقديرُ الشائع 2.04). */
    val saaKg: String = "",
    val madhhab: Madhhab? = null,
    /** قيمٌ صريحةٌ لأوجهٍ بعينها (تُقدَّم على المذهب). */
    val awjuh: Map<String, String> = emptyMap(),
) {
    /** المبالغُ المدخلةُ كلُّها بعملاتها (لمعرفة أسعار الصرف اللازمة). */
    val allAmounts: List<MablaghIn>
        get() = naqd + urud + daynMarju + daynGhayrMarju + daynAlayh + rikaz + listOf(asarDhahab, asarFidda) +
            (crypto + ashum).flatMap { h -> listOf(MablaghIn(h.qima, h.umla), MablaghIn(h.hissa, h.umla)) }

    /**
     * العملاتُ التي يلزمها سعرُ صرفٍ إلى عملة التقرير: عملةُ كلّ مبلغٍ موجبٍ غيرِ عملة التقرير — بالترتيب
     * الأبجديّ للرمز، ثابتاً بين تشغيلين.
     */
    val neededRates: List<String>
        get() = allAmounts.filter { it.umla != null && it.umla != umla && parseNum(it.amount).value?.isPositive == true }
            .mapNotNull { it.umla }.distinct().sorted()
}

// ── قراءةُ الأعداد ─────────────────────────────────────────────────────────────────────

/** مفاتيحُ أخطاء الحقول: كلٌّ يقول ما الخطأ وكيف يُصحَّح. */
object ZakatError {
    const val FORMAT = "zakat_err_format"
    const val NEGATIVE = "zakat_err_negative"
    const val LARGE = "zakat_err_large"
    const val DECIMALS = "zakat_err_decimals"
    const val ZERO = "zakat_err_zero"
    const val INTEGER = "zakat_err_integer"
    const val QIRAT = "zakat_err_qirat"
    const val PERMILLE = "zakat_err_permille"
    const val PERCENT = "zakat_err_percent"
    const val NAQAWA_REQUIRED = "zakat_err_naqawa_required"
    const val NISBA_REQUIRED = "zakat_err_nisba_required"
    const val UMLA_REQUIRED = "zakat_err_umla_required"
}

/** عددٌ مقروء كسراً تامّاً، أو `error` مفتاحُ سببه؛ والحقلُ الفارغ بلا هذا ولا ذاك. */
data class ParsedNum(val value: Kasr? = null, val error: String? = null) {
    val empty get() = value == null && error == null
}

/** أقصى خاناتِ الجزء الصحيح والكسر: لا يُقبل ما لا يُتصوَّر مالاً أو وزناً أو سعراً. */
private const val MAX_INT_DIGITS = 18
private const val MAX_FRAC_DIGITS = 12

/**
 * يقرأ عدداً كما يكتبه الناس: بالأرقام العربيّة المشرقيّة أو الفارسيّة أو اللاتينيّة، وبفاصل الآلاف
 * («،» «٬» «,» أو مسافة) والفاصلة العشريّة («٫» أو «.»). والناتجُ كسرٌ تامّ (`Kasr`) بلا فاصلةٍ عائمة،
 * ولا يُخمَّن ما لا يُقرأ: يُردّ بسببه.
 */
fun parseNum(raw: String): ParsedNum {
    val t = raw.trim()
    if (t.isEmpty()) return ParsedNum()
    val s = buildString {
        for (c in t) when (c) {
            in '٠'..'٩' -> append('0' + (c - '٠'))
            in '۰'..'۹' -> append('0' + (c - '۰'))
            '٫' -> append('.')
            ',', '٬', '،', ' ', ' ', ' ', '\'' -> {}
            '−', '–' -> append('-')
            else -> append(c)
        }
    }
    if (s.startsWith('-')) return ParsedNum(error = ZakatError.NEGATIVE)
    if (!Regex("""\d+(\.\d*)?|\.\d+""").matches(s)) return ParsedNum(error = ZakatError.FORMAT)
    val int = s.substringBefore('.').ifEmpty { "0" }
    val frac = if ('.' in s) s.substringAfter('.') else ""
    if (int.trimStart('0').length > MAX_INT_DIGITS) return ParsedNum(error = ZakatError.LARGE)
    if (frac.length > MAX_FRAC_DIGITS) return ParsedNum(error = ZakatError.DECIMALS)
    return ParsedNum(Kasr.parse(if (frac.isEmpty()) int else "$int.$frac"))
}

// ── التحقّقُ وبناءُ مدخلات المحرّك ─────────────────────────────────────────────────────

/** نتيجةُ التحقّق: أخطاءُ الحقول (معرّفُ الحقل ← مفتاحُ الخطأ)، ومدخلاتُ المحرّك إن سلمت. */
data class ZakatChecked(val fieldErrors: Map<String, String>, val input: ZakatInput?) {
    val ok get() = fieldErrors.isEmpty() && input != null
}

private val PERCENT_MAX = Kasr.of(100)
private const val MAX_COUNT = 10_000_000L

fun checkZakat(f: ZakatForm): ZakatChecked {
    val errors = linkedMapOf<String, String>()
    val report = f.umla ?: "XXX"

    fun num(field: String, raw: String): Kasr? {
        val p = parseNum(raw)
        p.error?.let { errors[field] = it }
        return p.value
    }

    fun mablagh(field: String, m: MablaghIn): Mablagh? =
        num(field, m.amount)?.let { Mablagh(it, m.umla?.takeIf { u -> u != report }) }

    fun list(prefix: String, ms: List<MablaghIn>) = ms.mapIndexedNotNull { i, m -> mablagh("$prefix:$i", m) }

    fun count(field: String, raw: String): Int {
        val v = num(field, raw) ?: return 0
        if (!v.isInteger) { errors[field] = ZakatError.INTEGER; return 0 }
        if (v > Kasr.of(MAX_COUNT)) { errors[field] = ZakatError.LARGE; return 0 }
        return v.n.toInt()
    }

    // عملةُ التقرير: لا يُطلب اختيارُها إلا حين يُدخَل مبلغٌ بعملةٍ مسمّاة (وإلا فالقيمُ دقيقةٌ بلا تقريب)
    if (f.umla == null && f.allAmounts.any { it.umla != null && parseNum(it.amount).value?.isPositive == true }) {
        errors["umla"] = ZakatError.UMLA_REQUIRED
    }
    val sarf = linkedMapOf<String, Kasr>()
    for (c in f.neededRates) {
        val v = num("sarf:$c", f.sarf[c] ?: "") ?: continue   // الفارغُ يُعلنه المحرّكُ ناقصاً بعينه
        if (v.isPositive) sarf[c] = v else errors["sarf:$c"] = ZakatError.ZERO
    }

    fun metals(prefix: String, qs: List<QitaIn>, huliy: Boolean): List<Qita> = qs.mapIndexedNotNull { i, q ->
        if (q.huliy != huliy) return@mapIndexedNotNull null
        val w = num("$prefix:$i:wazn", q.wazn) ?: return@mapIndexedNotNull null
        if (!w.isPositive) return@mapIndexedNotNull null
        val field = "$prefix:$i:naqawa"
        val p = parseNum(q.naqawa)
        val n = when {
            p.error != null -> { errors[field] = p.error; null }
            p.value == null -> { errors[field] = ZakatError.NAQAWA_REQUIRED; null }
            !p.value.isPositive -> { errors[field] = ZakatError.ZERO; null }
            q.bilAlf && p.value > Kasr.of(1000) -> { errors[field] = ZakatError.PERMILLE; null }
            !q.bilAlf && p.value > Kasr.of(24) -> { errors[field] = ZakatError.QIRAT; null }
            else -> if (q.bilAlf) Naqawa.permille(p.value) else Naqawa.qirat(p.value)
        } ?: return@mapIndexedNotNull null
        Qita(w, n, q.wahda)
    }

    fun price(field: String, m: MablaghIn): Mablagh? {
        val v = mablagh(field, m) ?: return null
        if (!v.qadr.isPositive) { errors[field] = ZakatError.ZERO; return null }
        return v
    }

    fun haqaib(prefix: String, hs: List<HaqibaIn>, withHissa: Boolean) = hs.mapIndexedNotNull { i, h ->
        val q = num("$prefix:$i:qima", h.qima) ?: return@mapIndexedNotNull null
        val u = h.umla?.takeIf { it != report }
        val hissa = if (withHissa) num("$prefix:$i:hissa", h.hissa)?.let { Mablagh(it, u) } else null
        Haqiba(Mablagh(q, u), h.lilTijara, hissa)
    }

    val zuru = f.zuru.mapIndexedNotNull { i, z ->
        val q = num("zar:$i:miqdar", z.miqdar) ?: return@mapIndexedNotNull null
        val bila = when (z.saqy) {
            Saqy.BILA_KULFA -> Kasr.ONE
            Saqy.BIKULFA -> Kasr.ZERO
            Saqy.MUKHTALAT -> {
                val field = "zar:$i:nisba"
                val p = parseNum(z.nisba)
                when {
                    p.error != null -> { errors[field] = p.error; null }
                    p.value == null -> { errors[field] = ZakatError.NISBA_REQUIRED; null }
                    p.value > PERCENT_MAX -> { errors[field] = ZakatError.PERCENT; null }
                    else -> p.value / PERCENT_MAX
                }
            }
        } ?: return@mapIndexedNotNull null
        Zar(q, z.wahda, bila, z.qut, z.yuddakhar, z.yukal)
    }

    val saa = num("saa", f.saaKg)?.let { if (it.isPositive) it else { errors["saa"] = ZakatError.ZERO; null } }

    val input = ZakatInput(
        umla = report,
        sarf = sarf,
        naqd = list("naqd", f.naqd),
        urud = list("urud", f.urud),
        daynMarju = list("dayn_marju", f.daynMarju),
        daynGhayrMarju = list("dayn_ghayr_marju", f.daynGhayrMarju),
        daynAlayh = list("dayn_alayh", f.daynAlayh),
        dhahab = metals("dhahab", f.dhahab, huliy = false),
        fidda = metals("fidda", f.fidda, huliy = false),
        huliyDhahab = metals("dhahab", f.dhahab, huliy = true),
        huliyFidda = metals("fidda", f.fidda, huliy = true),
        asar = Asar(price("asar:dhahab", f.asarDhahab), price("asar:fidda", f.asarFidda)),
        crypto = haqaib("crypto", f.crypto, withHissa = false),
        ashum = haqaib("ashum", f.ashum, withHissa = true),
        haulTamm = f.haulTamm,
        zuru = zuru,
        ibil = Anam(count("ibil", f.ibil.adad), f.ibil.saima),
        baqar = Anam(count("baqar", f.baqar.adad), f.baqar.saima),
        ghanam = Anam(count("ghanam", f.ghanam.adad), f.ghanam.saima),
        rikaz = list("rikaz", f.rikaz),
        nufus = count("nufus", f.nufus),
        fitrBurr = f.fitrBurr,
        awzan = saa?.let { Awzan(it) } ?: Awzan(),
    )
    if (errors.isNotEmpty()) return ZakatChecked(errors, null)
    // ما يرفضه المحرّكُ خطأً برمجيّاً لا يبلغه مدخلٌ سليم؛ وإن بلغه لم يُعرض حسابٌ عليه
    return if (runCatching { input.validate() }.isSuccess) ZakatChecked(errors, input) else ZakatChecked(mapOf("form" to ZakatError.FORMAT), null)
}

/** هل في المدخلات شيءٌ يُحسب أصلاً؟ */
fun ZakatInput.isEmpty(): Boolean =
    mabaligh.none { it.qadr.isPositive } && (dhahab + fidda + huliyDhahab + huliyFidda).none { it.wazn.isPositive } &&
        zuru.none { it.miqdar.isPositive } && ibil.adad == 0 && baqar.adad == 0 && ghanam.adad == 0 && nufus == 0

// ── التقرير ────────────────────────────────────────────────────────────────────────────

/** وزنُ صنفٍ من المعدن: القائمُ بالغرام، والخالصُ منه (الوزن × النقاوة) — للعرض وحده. */
data class Wazn(val qaim: Kasr, val khalis: Kasr)

/**
 * التقرير: كلُّه من المحرّك. `bySinf` خطواتُ شرح كلّ صنفٍ بترتيب `result.asnaf`، و`compare` لا تُحمل
 * إلا حين يختلف الناتجُ بين المذاهب، و`pending` الأوجهُ التي توقّف عليها الحكم ولم تُحسم.
 */
data class ZakatReport(
    val form: ZakatForm,
    val input: ZakatInput,
    val result: ZakatResult,
    val steps: List<Sharh>,
    val bySinf: List<List<Sharh>>,
    val tail: List<Sharh>,
    val wazn: Map<String, Wazn>,
    val compare: Map<Madhhab, ZakatResult>?,
    val pending: List<String>,
    val allowUnbound: Boolean,
)

/** الأوجهُ التي تخصّ هذه المدخلات: ما استُعمل وما توقّف عليه الحكم، بترتيب `Awjuh.ALL`. */
fun relevantAwjuh(r: ZakatResult): List<String> {
    val keys = r.awjuh.map { it.key }.toSet() + r.asnaf.mapNotNull { it.mawqufBi }
    return Awjuh.ALL.map { it.key }.filter { it in keys }
}

/**
 * الحلُّ بالمدخلات والاختيار: ⛔ `allowUnbound` في بناء المطوّر وحده وبإنذاره الظاهر (D-199)، و`rabt` جسرُ الأوجه
 * المشحونُ في الحزمة (D-226): ما ربطه يُعرض بلا إذنٍ ويحيل إلى قوله.
 */
fun solveZakat(form: ZakatForm, input: ZakatInput, allowUnbound: Boolean, rabt: ZakatRabt = ZakatRabt.EMPTY): ZakatResult =
    Zakat.solve(input, Ikhtiyar(form.madhhab, form.awjuh, allowUnbound, rabt))

/** المحتوى الخالص والوزنُ القائم لصنفٍ من المعدن بالغرام، أو `null` إن أُدخل بالمثقال ولم يُحسم وزنُه. */
private fun waznOf(qs: List<Qita>, r: ZakatResult): Wazn? {
    if (qs.none { it.wazn.isPositive }) return null
    val mithqal = r.awjuh.firstOrNull { it.key == Awjuh.MITHQAL_GRAMS.key }?.let { Awjuh.MITHQAL_GRAM[it.value] }
    var qaim = Kasr.ZERO
    var khalis = Kasr.ZERO
    for (q in qs) {
        val g = q.wazn * when (q.wahda) {
            WahdaWazn.GRAM -> Kasr.ONE
            WahdaWazn.KG -> Maqadir.KG_GRAM
            WahdaWazn.OUNCE_TROY -> Maqadir.OUNCE_TROY_GRAM
            WahdaWazn.TOLA -> Maqadir.TOLA_GRAM
            WahdaWazn.MITHQAL -> mithqal ?: return null
        }
        qaim += g
        khalis += g * q.naqawa.nisba
    }
    return Wazn(qaim, khalis)
}

/** يقسم خطواتِ الشرح: ما قبل الأصناف، ثمّ خطواتُ كلّ صنفٍ بترتيبه، ثمّ المجموعُ وما بعده. */
fun splitSteps(steps: List<Sharh>, count: Int): Triple<List<Sharh>, List<List<Sharh>>, List<Sharh>> {
    val head = steps.takeWhile { !it.textKey.startsWith("zakat_step_hal_") }
    val tailKeys = setOf("zakat_step_majmu", "zakat_step_majmu_naqis", "zakat_step_ikhtar_madhhab")
    val tail = steps.filter { it.textKey in tailKeys }
    val body = steps.drop(head.size).filter { it.textKey !in tailKeys }
    val segs = mutableListOf<MutableList<Sharh>>()
    for (s in body) {
        if (s.textKey.startsWith("zakat_step_hal_")) segs += mutableListOf(s) else segs.lastOrNull()?.add(s)
    }
    require(segs.size == count) { "خطواتُ الشرح لا تطابق الأصناف" }
    return Triple(head, segs, tail)
}

/**
 * مقارنةُ المذاهب الأربعة بالمدخلات نفسها: يُحسم كلُّ وجهٍ بقيمة المذهب، وما لا قيمةَ فيه لمذهبٍ (أوزانُ المثقال
 * والدرهم والنوازل) يبقى على اختيار المستخدم الصريح. لا تُحمل إلا حين يختلف الناتج.
 */
fun compareMadhahib(
    form: ZakatForm, input: ZakatInput, allowUnbound: Boolean, rabt: ZakatRabt = ZakatRabt.EMPTY,
): Map<Madhhab, ZakatResult>? {
    val all = Madhhab.entries.associateWith { m ->
        val own = form.awjuh.filterKeys { MadhahibGhayrMarbuta.of(it, m)?.value == null }
        Zakat.solve(input, Ikhtiyar(m, own, allowUnbound, rabt))
    }
    fun sig(r: ZakatResult) = r.asnaf.map { listOf(it.key, it.hal, it.khiyarat, it.qima) } + listOf(r.majmuNaqdan)
    return all.takeIf { m -> m.values.map(::sig).distinct().size > 1 }
}

fun buildZakatReport(form: ZakatForm, input: ZakatInput, allowUnbound: Boolean, rabt: ZakatRabt = ZakatRabt.EMPTY): ZakatReport {
    val r = solveZakat(form, input, allowUnbound, rabt)
    val steps = ZakatExplain.explain(r)
    val (_, segs, tail) = splitSteps(steps, r.asnaf.size)
    val wazn = buildMap {
        waznOf(input.dhahab, r)?.let { put(Sinf.DHAHAB.name, it) }
        waznOf(input.huliyDhahab, r)?.let { put(Sinf.HULIY_DHAHAB.name, it) }
        waznOf(input.fidda, r)?.let { put(Sinf.FIDDA.name, it) }
        waznOf(input.huliyFidda, r)?.let { put(Sinf.HULIY_FIDDA.name, it) }
    }
    val pending = r.asnaf.filter { it.hal == Hal.KHILAF_MAWQUF }.mapNotNull { it.mawqufBi }.distinct()
    return ZakatReport(form, input, r, steps, segs, tail, wazn, compareMadhahib(form, input, allowUnbound, rabt), pending, allowUnbound)
}

// ── الصياغة ────────────────────────────────────────────────────────────────────────────

private val LATIN = Regex("[A-Za-z]")
private val INT_OR_FRAC = Regex("""\d+(/\d+)?""")
private val DECIMAL = Regex("""\d+\.\d+""")
private val TEN = BigInteger.TEN
private val TWO = BigInteger.valueOf(2)
private val FIVE = BigInteger.valueOf(5)

/** الكسرُ عشريّاً تامّاً («12.345») إن كان مقامُه من العشرة، وإلا `null`. */
fun exactDecimal(k: Kasr): String? {
    var d = k.d
    var twos = 0
    var fives = 0
    while (d.mod(TWO).signum() == 0) { d /= TWO; twos++ }
    while (d.mod(FIVE).signum() == 0) { d /= FIVE; fives++ }
    if (d != BigInteger.ONE) return null
    val scale = maxOf(twos, fives)
    if (scale > 24) return null
    val units = k.n.abs() * TEN.pow(scale) / k.d
    val sign = if (k.isNegative) "-" else ""
    if (scale == 0) return sign + units
    val s = units.toString().padStart(scale + 1, '0')
    return sign + s.dropLast(scale) + "." + s.takeLast(scale)
}

/** تقريبٌ للعرض بستّ منازل بلا أصفارٍ زائدة (لما لا ينتهي عشريّاً). */
fun approxDecimal(k: Kasr, places: Int = 6): String =
    Taqrib.round(k, places).let { if ('.' in it) it.trimEnd('0').trimEnd('.') else it }

/**
 * صياغةُ التقرير بلغةٍ: الأرقامُ مشرقيّةٌ في العربية بفاصلتيها «٫» «٬»، والعملاتُ بأسمائها العربيّة (لا رموز
 * ISO اللاتينيّة — INV-11)، والقيمةُ الدقيقةُ كسراً أو عشريّاً تامّاً، والمقرَّبةُ بخانات العملة.
 */
class ZakatFormat(val lang: String, private val tr: Tr) {
    private val ar = lang == "ar"

    /** النصُّ بوسائطه بعد صياغتها؛ والأرقامُ بلغة الواجهة. */
    fun t(key: String, args: List<String> = emptyList()): String = digits(tr(key, prep(key, args)), lang)

    fun t(s: Sharh): String = t(s.textKey, s.args)

    /** صياغةُ الوسائط: العددُ يُصاغ، ورمزُ العملة يُسمّى، والمفتاحُ يُترك للمترجِم. */
    private fun prep(key: String, args: List<String>): List<String> {
        val currencyAt = when (key) {
            "zakat_step_qima", "zakat_step_majmu" -> 2
            "zakat_step_naqis_sarf" -> 0
            else -> -1
        }
        val out = args.mapIndexed { i, a ->
            when {
                i == currencyAt -> umla(a)
                (key == "zakat_step_qima" || key == "zakat_step_majmu") && i == 1 && a == "-" -> tr("zakat_r_bila_taqrib", emptyList())
                INT_OR_FRAC.matches(a) -> num(Kasr.parse(a))
                DECIMAL.matches(a) -> bidi(plain(a))
                else -> a
            }
        }
        // المدخلاتُ الناقصة قائمةٌ لا يُعرف طولُها: تُجمع في وسيطٍ واحد
        if (key == "zakat_step_qima_naqisa") return listOf(args.joinToString("، ") { tr(it, emptyList()) })
        return out
    }

    /** «12345.678» ← «12,345.678» (أو «١٢٬٣٤٥٫٦٧٨»). */
    fun plain(s: String): String {
        val neg = s.startsWith('-')
        val body = s.removePrefix("-")
        val int = body.substringBefore('.')
        val frac = if ('.' in body) body.substringAfter('.') else ""
        val grouped = int.reversed().chunked(3).joinToString(if (ar) "٬" else ",").reversed()
        val r = (if (neg) "-" else "") + grouped + (if (frac.isEmpty()) "" else (if (ar) "٫" else ".") + frac)
        return digits(r, lang)
    }

    /**
     * العددُ الدقيق: عشريّاً تامّاً إن انتهى، وإلا كسراً صريحاً ومعه تقريبُه للعرض («25/3 (≈ 8.333333)»)؛
     * والكسرُ الطويلُ تقريباً وحده بعلامته.
     */
    fun num(k: Kasr): String {
        exactDecimal(k)?.let { return bidi(plain(it)) }
        val approx = "≈ " + plain(approxDecimal(k))
        val frac = "${k.n}/${k.d}"
        return bidi(if (frac.length <= 15) digits(frac, lang) + " ($approx)" else approx)
    }

    /** المبلغُ المقرَّب بخانات العملة واسمُها؛ وبلا عملةٍ مسمّاة: الدقيقُ وحده. */
    fun money(k: Kasr, code: String): String {
        val r = Taqrib.forUmla(k, code)
        return if (r != null) bidi(plain(r)) + " " + umla(code) else num(k)
    }

    /**
     * اسمُ العملة بلغة الواجهة: في العربية اسمُها العربيّ من المنصّة، أو بديلٌ عربيٌّ من الموارد إن رجع
     * المنصّةُ اسماً لاتينيّاً أو الرمزَ نفسه، وإلا «العملةُ ذاتُ الرقم الدوليّ …» — ولا يُعرض رمزٌ لاتينيّ.
     * وفي غيرها الاسمُ ومعه الرمز.
     */
    fun umla(code: String): String {
        if (code == "XXX") return tr("zakat_umla_none", emptyList())
        val c = runCatching { Currency.getInstance(code) }.getOrNull()
        val name = c?.getDisplayName(Locale.forLanguageTag(lang)) ?: code
        if (!ar) return if (name == code) code else "$name ($code)"
        val override = "zakat_umla_" + code.lowercase()
        tr(override, emptyList()).let { if (it != override) return it }
        if (!LATIN.containsMatchIn(name)) return name
        val numeric = c?.numericCode ?: 0
        return digits(tr("zakat_umla_raqm", listOf(if (numeric > 0) numeric.toString().padStart(3, '0') else "—")), lang)
    }

    fun madhhab(m: Madhhab) = t("madhhab_${m.name.lowercase()}")
    fun wajh(key: String) = t(ZakatExplain.wajhKey(key))
    fun wajhValue(key: String, value: String) = t(ZakatExplain.wajhValueKey(key, value))

    /** اسمُ الصنف، ومعه ترتيبُه في الأصناف المتعدّدة («زرع ٢»). */
    fun sinf(s: SinfResult): String =
        if (s.sinf in MUTAADDID) t("zakat_r_sinf_n", listOf(ZakatExplain.sinfKey(s.sinf), (s.index + 1).toString()))
        else t(ZakatExplain.sinfKey(s.sinf))

    /** وجهٌ استُعمل: اسمُه وقيمتُه ومصدرُها، و«غيرُ مربوط» إن لم يُربط بدعوى. */
    fun wajhUse(w: WajhUse): String {
        val by = if (w.masdar == Masdar.MADHHAB) "madhhab_${w.madhhab!!.name.lowercase()}" else "zakat_ikhtiyar"
        val line = t("zakat_step_wajh", listOf(ZakatExplain.wajhKey(w.key), ZakatExplain.wajhValueKey(w.key, w.value), by))
        return if (w.bound) line else line + " — " + t("zakat_r_ghayr_marbut")
    }

    /** الحولُ لكلّ صنف: الأثمانُ والأنعامُ بحولها، والزروعُ والركازُ لا حولَ لهما، والفطرةُ بوقتها. */
    fun haul(s: SinfResult, haulTamm: Boolean): String? = when (s.sinf) {
        Sinf.ZAR, Sinf.RIKAZ -> t("zakat_r_haul_la")
        Sinf.FITR -> null
        else -> t(if (haulTamm) "zakat_r_haul_tamm" else "zakat_r_haul_lam")
    }

    // ── أقسامُ التقرير أسطراً (تعرضها الشاشة، ويُبنى منها نصُّ المشاركة) ──

    fun headLines(r: ZakatReport): List<String> = listOf(
        t("zakat_r_madhhab_line", listOf(r.form.madhhab?.let(::madhhab) ?: t("no_madhhab"))),
        t("zakat_r_umla_line", listOf(umla(r.result.umla))),
    )

    /** أسطرُ الصنف: الحال، والحول، والوعاءُ والنصاب، والخالص، والواجبُ وقيمتُه، والأوجه، والموقوفُ والناقص. */
    fun sinfLines(r: ZakatReport, i: Int): List<String> {
        val s = r.result.asnaf[i]
        val seg = r.bySinf[i]
        val out = mutableListOf<String>()
        out += t(seg.first().textKey, listOf(sinf(s)))
        haul(s, r.input.haulTamm)?.let { out += it }
        r.wazn[s.sinf.name]?.let { w -> out += t("zakat_r_khalis", listOf(num(w.khalis), num(w.qaim))) }
        seg.drop(1).forEach { out += t(it) }
        // أصنافُ الوعاء الواحد (الأثمان) تتشارك أوجهَها: تُسرد مرّةً عند أوّلها، ويُحال إليه بعده
        val first = r.result.asnaf.indexOfFirst { it.awjuh == s.awjuh }
        if (s.awjuh.isNotEmpty() && first < i) out += t("zakat_r_awjuh_same", listOf(sinf(r.result.asnaf[first])))
        else s.awjuh.forEach { out += wajhUse(it) }
        return out
    }

    /** المجموعُ نقداً مقرَّباً مرّةً واحدةً من الدقيق، أو سببُ امتناعه؛ وما يُخرج من الأعيان لا يدخله. */
    fun totalLines(r: ZakatReport): List<String> {
        val res = r.result
        val out = mutableListOf<String>()
        if (res.asnaf.any { it.sinf in NAQDI }) {
            val majmu = res.majmuNaqdan
            if (majmu != null) {
                out += t("zakat_r_majmu", listOf(money(majmu, res.umla)))
                out += r.tail.filter { it.textKey == "zakat_step_majmu" }.map(::t)
                out += t("zakat_r_rounding_note")
            } else out += r.tail.filter { it.textKey == "zakat_step_majmu_naqis" }.map(::t)
        }
        if (res.asnaf.any { it.sinf !in NAQDI && it.hal == Hal.WAJIB }) out += t("zakat_r_ayn_note")
        out += r.tail.filter { it.textKey == "zakat_step_ikhtar_madhhab" }.map(::t)
        r.steps.filter { it.textKey == "zakat_step_awzan" }.forEach { out += t(it) }
        if (res.asnaf.isEmpty()) out += t("zakat_r_nothing")
        return out
    }

    /** ما نقص من المدخلات بعينه: سعرُ صرفٍ لكلّ عملة، وسعرُ الذهب أو الفضّة، وحصّةُ السهم. */
    fun missingLines(r: ZakatReport): List<String> = r.result.missing.sorted().map {
        if (it.startsWith("sarf.")) t("zakat_r_need_sarf", listOf(umla(it.removePrefix("sarf.")), umla(r.result.umla)))
        else t("zakat_r_need_input", listOf(ZakatExplain.inputKey(it)))
    }

    /** الأوجهُ التي يتوقّف عليها الحكم ولم تُحسم: تُسمّى ليختارها المستخدم. */
    fun pendingLines(r: ZakatReport): List<String> = r.pending.map { t("zakat_r_pending", listOf(ZakatExplain.wajhKey(it))) }

    /** خليّةُ المقارنة: الواجبُ مقرَّباً أو قدرُه، أو حالُ الصنف. */
    fun cell(s: SinfResult?, umla: String): String = when {
        s == null -> "—"
        s.hal == Hal.WAJIB && s.qima != null -> money(s.qima!!, umla)
        s.hal == Hal.WAJIB -> s.khiyarat.firstOrNull().orEmpty().joinToString(" + ") { num(it.qadr) + " " + t(ZakatExplain.nawKey(it.naw)) }
        else -> t("zakat_r_cell_${s.hal.name.lowercase()}")
    }

    fun compareLines(r: ZakatReport): List<String> {
        val m = r.compare ?: return emptyList()
        val keys = m.values.flatMap { res -> res.asnaf.map { it.key } }.distinct()
        val out = mutableListOf(t("zakat_r_compare_note"))
        for (k in keys) {
            val any = m.values.firstNotNullOf { it[k] }
            out += "• " + sinf(any) + ": " + Madhhab.entries.joinToString(" · ") { md -> madhhab(md) + " " + cell(m.getValue(md)[k], r.result.umla) }
        }
        out += "• " + t("zakat_r_total") + ": " + Madhhab.entries.joinToString(" · ") { md ->
            madhhab(md) + " " + (m.getValue(md).majmuNaqdan?.let { money(it, r.result.umla) } ?: "—")
        }
        out += t("zakat_r_sources_pending")
        return out
    }

    /** نصُّ المشاركة كاملاً: يحمل إنذارَ «تجريبي» و«ليست فتوى» كما في الشاشة. */
    fun text(r: ZakatReport): String {
        val b = StringBuilder()
        fun section(title: String, lines: List<String>) {
            if (lines.isEmpty()) return
            b.append("\n— ").append(title).append(" —\n")
            lines.forEach { b.append(it).append('\n') }
        }
        b.append(t("zakat_r_text_title")).append('\n')
        b.append(t("zakat_dev_only")).append('\n')
        headLines(r).forEach { b.append(it).append('\n') }
        r.result.asnaf.indices.forEach { section(sinf(r.result.asnaf[it]), sinfLines(r, it)) }
        section(t("zakat_r_total_title"), totalLines(r))
        section(t("zakat_r_missing_title"), missingLines(r) + pendingLines(r))
        section(t("zakat_r_compare"), compareLines(r))
        b.append('\n').append(t("not_fatwa")).append('\n')
        return b.toString()
    }
}
