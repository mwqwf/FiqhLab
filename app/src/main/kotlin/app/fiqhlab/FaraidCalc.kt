package app.fiqhlab

import app.fiqhlab.packs.faraid.BigFraction
import app.fiqhlab.packs.faraid.Estate
import app.fiqhlab.packs.faraid.Explained
import app.fiqhlab.packs.faraid.Faraid
import app.fiqhlab.packs.faraid.FaraidExplain
import app.fiqhlab.packs.faraid.FaraidMatrix
import app.fiqhlab.packs.faraid.Fraction
import app.fiqhlab.packs.faraid.Heir
import app.fiqhlab.packs.faraid.Jiha
import app.fiqhlab.packs.faraid.KhunthaMushkil
import app.fiqhlab.packs.faraid.Madhhab
import app.fiqhlab.packs.faraid.Mafqud
import app.fiqhlab.packs.faraid.MatrixCell
import app.fiqhlab.packs.faraid.Majhul
import app.fiqhlab.packs.faraid.Solution
import app.fiqhlab.packs.faraid.Taqdir
import app.fiqhlab.packs.faraid.TaqdirSolution
import app.fiqhlab.packs.faraid.Tarika
import app.fiqhlab.packs.faraid.TarikaCode
import app.fiqhlab.packs.faraid.TarikaResult
import app.fiqhlab.packs.faraid.TarikaSolver
import app.fiqhlab.packs.faraid.Wasiyya
import app.fiqhlab.packs.faraid.solveAll
import java.math.BigDecimal
import java.math.BigInteger
import java.math.RoundingMode

/*
 * منطقُ حاسبة المواريث في الواجهة (§ي · D-194): التحقّقُ من المدخلات، وبناءُ التقرير من المحرّك
 * القائم بلا حسابٍ ثانٍ، وصياغتُه أسطراً تُعرض وتُشارك نصّاً. ⛔ لا نصَّ للمستخدم هنا: كلُّ ما يُقال
 * مفتاحٌ ووسائطه يُترجم في الواجهة (INV-11)، ولا حكمَ فقهيّاً يُقرَّر هنا — الحسابُ كلُّه من
 * `Faraid` و`Taqdir` و`TarikaSolver` و`solveAll`، وما يقولون إنّه غيرُ مدعوم يُعلَن برسالته.
 */

/** رسالةٌ للمستخدم: مفتاحُ نصٍّ ووسائطه (والوسيط الذي هو مفتاحٌ يُترجم أوّلاً). */
data class Msg(val key: String, val args: List<String> = emptyList())

/** مفاتيحُ أخطاء المبالغ: كلٌّ يقول ما الخطأ وكيف يُصحَّح. */
object AmountError {
    const val FORMAT = "faraid_err_amount_format"
    const val NEGATIVE = "faraid_err_amount_negative"
    const val DECIMALS = "faraid_err_amount_decimals"
    const val LARGE = "faraid_err_amount_large"
    const val GROSS_REQUIRED = "faraid_err_gross_required"
    const val WASIYYA_EMPTY = "faraid_err_wasiyya_empty"
}

/** وحداتُ الصغرى في الكبرى للمبالغ المُدخَلة: منزلتان عشريّتان (الهللة والقرش والسنت). */
const val MINOR_PER_MAJOR = 100L

/** أقصى خاناتِ الجزء الصحيح: لا يُقبل ما لا يُتصوَّر تركةً (ولا يطفح شيءٌ في المحرّك؛ هو على `BigInteger`). */
private const val MAX_INT_DIGITS = 15

/** مبلغٌ مقروء: `minor` بالوحدة الصغرى، أو `error` مفتاحُ سببه؛ والحقلُ الفارغ بلا هذا ولا ذاك. */
data class ParsedAmount(val minor: BigInteger? = null, val error: String? = null) {
    val empty get() = minor == null && error == null
}

/**
 * يقرأ مبلغاً كما يكتبه الناس: بالأرقام العربيّة المشرقيّة أو الفارسيّة أو اللاتينيّة، وبفاصل
 * الآلاف («،» «٬» «,» أو مسافة) والفاصلة العشريّة («٫» أو «.»). ولا يُخمَّن ما لا يُقرأ: يُردّ بسببه.
 */
fun parseAmount(raw: String): ParsedAmount {
    val t = raw.trim()
    if (t.isEmpty()) return ParsedAmount()
    val s = buildString {
        for (c in t) when (c) {
            in '٠'..'٩' -> append('0' + (c - '٠'))
            in '۰'..'۹' -> append('0' + (c - '۰'))
            '٫' -> append('.')
            ',', '٬', '،', ' ', ' ', ' ', '\'' -> {}
            '−', '–' -> append('-')
            else -> append(c)
        }
    }
    if (s.startsWith('-')) return ParsedAmount(error = AmountError.NEGATIVE)
    if (!Regex("""\d+(\.\d*)?|\.\d+""").matches(s)) return ParsedAmount(error = AmountError.FORMAT)
    val int = s.substringBefore('.')
    val frac = if ('.' in s) s.substringAfter('.') else ""
    if (frac.length > 2) return ParsedAmount(error = AmountError.DECIMALS)
    if (int.trimStart('0').length > MAX_INT_DIGITS) return ParsedAmount(error = AmountError.LARGE)
    return ParsedAmount(BigInteger(int.ifEmpty { "0" } + frac.padEnd(2, '0')))
}

/** وصيّةٌ كما تُدخَل: مبلغُها نصّاً، ولمن (`null` لغير وارث). */
data class WasiyyaInput(val amount: String = "", val to: Heir? = null)

/** مدخلاتُ الحاسبة كلُّها قيماً خالصة (يُبنى منها التقرير ويُختبر بلا واجهة). */
data class CalcInput(
    val counts: Map<Heir, Int>,
    val madhhab: Madhhab? = null,
    val jiha: Jiha = Jiha.WALAD,
    val mafqud: Heir = Heir.SON,
    val raja: Boolean? = null,
    val gross: String = "",
    val funeral: String = "",
    val debts: String = "",
    val wasaya: List<WasiyyaInput> = emptyList(),
) {
    /**
     * الورثةُ بترتيب `Heir` لا بترتيب الخريطة: خريطةُ الحالة (‏`SnapshotStateMap`) لا ترتيبَ ثابتاً لها،
     * فتتقلّب خطواتُ الشرح بين تشغيلين (قيس في لقطة الحمل). فالترتيبُ هنا حتميّ.
     */
    val estate: Estate get() = counts.entries.filter { it.value > 0 }.sortedBy { it.key.ordinal }.associate { it.key to it.value }
}

/** مَن لا يكون إلا واحداً في التركة (يطابق `Faraid.validate`). */
val SINGLE_HEIRS = setOf(Heir.HUSBAND, Heir.FATHER, Heir.MOTHER, Heir.GRANDFATHER, Heir.GRANDMOTHER_MAT,
    Heir.GRANDMOTHER_PAT, Heir.MAT_GRANDFATHER)

/** أقصى عددٍ يُدخَل للصنف في العدّاد: لا يُعرض ما لا يكون. */
fun maxCount(h: Heir): Int = when (h) {
    Heir.WIFE -> 4
    in SINGLE_HEIRS, in MAJHUL_HEIRS -> 1
    else -> 99
}

private fun heirKeyOf(h: Heir) = "faraid_heir_${h.name.lowercase()}"

/** أخطاءُ الورثة بمفاتيحها (لا رسالةَ المحرّك الخام: فيها رموزٌ لاتينيّة). */
fun heirErrors(estate: Estate): List<Msg> {
    val out = mutableListOf<Msg>()
    if (estate.isEmpty()) return listOf(Msg("faraid_err_no_heirs"))
    if (estate.containsKey(Heir.HUSBAND) && estate.containsKey(Heir.WIFE)) out += Msg("faraid_err_husband_wife")
    SINGLE_HEIRS.filter { (estate[it] ?: 0) > 1 }.forEach { out += Msg("faraid_err_single", listOf(heirKeyOf(it))) }
    if ((estate[Heir.WIFE] ?: 0) > 4) out += Msg("faraid_err_wives")
    return out
}

/** نتيجةُ التحقّق: أخطاءُ الحقول (معرّفُ الحقل ← مفتاحُ الخطأ)، وأخطاءُ الورثة، والتركةُ إن قُرئت. */
data class Checked(
    val fieldErrors: Map<String, String>,
    val heirErrors: List<Msg>,
    val tarika: Tarika?,
    val majhul: Majhul?,
) {
    val ok get() = fieldErrors.isEmpty() && heirErrors.isEmpty()
}

/** معرّفُ حقل الوصيّة رقم `i` في `Checked.fieldErrors`. */
fun wasiyyaField(i: Int) = "wasiyya:$i"

fun check(input: CalcInput): Checked {
    val estate = input.estate
    val heirs = heirErrors(estate).toMutableList()
    // ── المجهول: واحدٌ لا أكثر، ومفقودٌ لا يُناقض مَن في التركة ──
    val majhulHeads = estate.filterKeys { it in MAJHUL_HEIRS }.values.sum()
    if (majhulHeads > 1) heirs += Msg("faraid_taqdir_one_only")
    val majhul = if (majhulHeads == 1) majhulOf(estate, input.jiha, input.mafqud, input.raja) else null
    if (majhul is Mafqud && heirs.isEmpty()) {
        val alive = (estate - MAJHUL_HEIRS.toSet()).let { it + (majhul.heir to (it[majhul.heir] ?: 0) + 1) }
        if (heirErrors(alive).isNotEmpty()) heirs += Msg("faraid_err_mafqud_conflict", listOf(heirKeyOf(majhul.heir)))
    }
    // ── المبالغ ──
    val errors = linkedMapOf<String, String>()
    fun read(field: String, raw: String): BigInteger? {
        val p = parseAmount(raw)
        p.error?.let { errors[field] = it }
        return p.minor
    }
    val gross = read("gross", input.gross)
    val funeral = read("funeral", input.funeral)
    val debts = read("debts", input.debts)
    val wasaya = input.wasaya.mapIndexed { i, w ->
        val f = wasiyyaField(i)
        val p = parseAmount(w.amount)
        if (p.empty) errors[f] = AmountError.WASIYYA_EMPTY
        p.error?.let { errors[f] = it }
        // الموصى له قريبٌ حُذف من الورثة بعد اختياره: لم يعد في التركة، فهو كغير الوارث
        p.minor?.let { Wasiyya(it, w.to?.takeIf { h -> (estate[h] ?: 0) > 0 }) }
    }
    val anyOther = input.funeral.isNotBlank() || input.debts.isNotBlank() || input.wasaya.isNotEmpty()
    if (input.gross.isBlank() && anyOther) errors["gross"] = AmountError.GROSS_REQUIRED
    val tarika = if (gross != null && errors.isEmpty()) {
        Tarika(gross, MINOR_PER_MAJOR, funeral ?: BigInteger.ZERO, debts ?: BigInteger.ZERO, wasaya.filterNotNull())
    } else null
    return Checked(errors, heirs, tarika, majhul)
}

/** صفٌّ في جدول الأنصبة: وارثٌ بعدده، أو بيتُ المال، أو الموقوفُ حتى يتبيّن حالُ المجهول. */
data class ShareRow(
    val kind: Kind,
    val heir: Heir? = null,
    val count: Int = 1,
    /** نصيبُ الصنف كلّه من الموروث. */
    val share: Fraction,
    /** مبلغُ الصنف كلّه بالوحدة الصغرى (إن أُعطي مبلغ وقُسم). */
    val amount: BigFraction? = null,
    /** مبلغُ الرأس الواحد. */
    val perHead: BigFraction? = null,
) {
    enum class Kind { HEIR, BAYT_AL_MAL, MAWQUF }
}

/**
 * التقرير: كلُّه من المحرّك. `unsupported` مفتاحُ امتناع الحساب إن امتنع (ولا أنصبةَ حينئذٍ)،
 * و`matrix` لا تُحمل إلا حين تختلف المذاهبُ في هذه المسألة.
 */
data class FaraidReport(
    val estate: Estate,
    val madhhab: Madhhab?,
    val majhul: Majhul?,
    val solution: Solution?,
    val taqdir: TaqdirSolution?,
    val tarikaInput: Tarika?,
    val tarika: TarikaResult?,
    val unsupported: String?,
    val rows: List<ShareRow>,
    val steps: List<Explained>,
    val matrix: FaraidMatrix?,
    val warnings: List<Msg>,
)

private fun fracOf(n: Long, d: Long): Fraction = Fraction(n, d).let { Fraction(it.n, it.d) }

/** يبني التقرير من مدخلاتٍ تحقّق منها `check` (‏`ok`). */
fun buildReport(input: CalcInput, checked: Checked): FaraidReport {
    val estate = input.estate
    val madhhab = input.madhhab
    val tarika = checked.tarika
    val majhul = checked.majhul
    if (majhul != null) {
        val known = estate - MAJHUL_HEIRS.toSet()
        val t = Taqdir.solve(known, majhul, madhhab)
        val steps = FaraidExplain.explainTaqdir(known, majhul, madhhab)
        // قسمةُ المال مع المجهول لا تُحسب في طبقة المبلغ بعدُ: يُقال ذلك ولا يُقرَّب
        val warn = listOfNotNull(Msg("faraid_r_taqdir_no_amount").takeIf { tarika != null })
        if (!t.solved) {
            return FaraidReport(estate, madhhab, majhul, null, t, tarika, null, steps.first().textKey,
                emptyList(), steps, null, warn)
        }
        val rows = mutableListOf<ShareRow>()
        known.keys.sortedBy { it.ordinal }.forEach { h ->
            rows += ShareRow(ShareRow.Kind.HEIR, h, known.getValue(h), fracOf((t.given[h] ?: 0) * known.getValue(h), t.jamia))
        }
        if (majhul is KhunthaMushkil) rows += ShareRow(ShareRow.Kind.HEIR, Heir.KHUNTHA, 1, fracOf(t.majhulGiven, t.jamia))
        if (t.baytAlMal > 0) rows += ShareRow(ShareRow.Kind.BAYT_AL_MAL, share = fracOf(t.baytAlMal, t.jamia))
        if (t.mawquf > 0) rows += ShareRow(ShareRow.Kind.MAWQUF, share = fracOf(t.mawquf, t.jamia))
        return FaraidReport(estate, madhhab, majhul, null, t, tarika, null, null, rows, steps, null, warn)
    }

    val s = Faraid.solve(estate, madhhab)
    val steps = FaraidExplain.explain(estate, madhhab)
    val tr = tarika?.let { TarikaSolver.solve(estate, it, madhhab) }
    // المقارنةُ بين المذاهب حين تختلف القسمة (ومذهبٌ واحدٌ على الأقلّ يحسبها)
    val matrix = Faraid.solveAll(estate, tarika).takeIf { m -> m.differs && m.columns.values.any { it.solution.solved } }
    val warnings = tarikaWarnings(tarika, tr, s)
    if (!s.solved) {
        return FaraidReport(estate, madhhab, null, s, null, tarika, tr, "faraid_step_unsupported_${s.unsupported!!.name.lowercase()}",
            emptyList(), steps, matrix, warnings)
    }
    val paid = tr != null && tr.solved
    val rows = estate.keys.sortedBy { it.ordinal }.map { h ->
        val n = estate.getValue(h)
        ShareRow(
            ShareRow.Kind.HEIR, h, n, fracOf((s.sharesPerHead[h] ?: 0) * n, s.corrected),
            amount = if (paid) tr!!.byHeir[h] ?: BigFraction.ZERO else null,
            perHead = if (paid) tr!!.perHead[h] ?: BigFraction.ZERO else null,
        )
    }.toMutableList()
    if (s.baytAlMal > 0) {
        rows += ShareRow(ShareRow.Kind.BAYT_AL_MAL, share = fracOf(s.baytAlMal, s.corrected),
            amount = if (paid) tr!!.baytAlMal else null)
    }
    return FaraidReport(estate, madhhab, null, s, null, tarika, tr, null, rows, steps, matrix, warnings)
}

/**
 * تنبيهاتُ الوصايا والديون: الزيادةُ على الثلث، والوصيّةُ لوارث، والوصيّةُ لقريبٍ لا يرث في المسألة،
 * واستغراقُ الدين. كلُّها من نتيجة `TarikaSolver` — وحين لم تُحسم المسألة (بلا مذهبٍ في موضع خلاف)
 * يُنبَّه على الزيادة بحساب الوصايا لغير الوارث وحدها، ويُقال في الموصى له من الأقارب «إن كان وارثاً».
 */
fun tarikaWarnings(tarika: Tarika?, tr: TarikaResult?, s: Solution): List<Msg> {
    if (tarika == null || tr == null) return emptyList()
    val out = mutableListOf<Msg>()
    if (tr.istighraq && tarika.debts.signum() > 0) out += Msg("faraid_r_istighraq")
    if (tr.unsupported != null || tr.istighraq) return out
    val solved = tr.solution?.solved == true
    if (solved) {
        val isHeir = { w: Wasiyya -> w.to != null && (s.sharesPerHead[w.to] ?: 0L) > 0L }
        if (TarikaCode.WASIYYA_ZAIDA in tr.codes) {
            val ajnabi = tarika.wasaya.filterNot(isHeir).fold(BigInteger.ZERO) { a, w -> a + w.amount }
            out += Msg("faraid_warn_thuluth", listOf(MONEY + ajnabi, MONEY_FRAC + tr.thuluth.toString()))
        }
        tarika.wasaya.filter { isHeir(it) && it.amount.signum() > 0 }.mapNotNull { it.to }.distinct()
            .forEach { out += Msg("faraid_warn_li_warith", listOf(heirKeyOf(it))) }
        tarika.wasaya.filter { it.to != null && !isHeir(it) }.mapNotNull { it.to }.distinct()
            .forEach { out += Msg("faraid_warn_not_heir", listOf(heirKeyOf(it))) }
    } else {
        val ajnabi = tarika.wasaya.filter { it.to == null }.fold(BigInteger.ZERO) { a, w -> a + w.amount }
        if (ajnabi.multiply(BigInteger.valueOf(3)) > tr.baqi) {
            out += Msg("faraid_warn_thuluth", listOf(MONEY + ajnabi, MONEY_FRAC + BigFraction.of(tr.baqi, BigInteger.valueOf(3))))
        }
        tarika.wasaya.mapNotNull { it.to }.distinct().forEach { out += Msg("faraid_warn_li_warith_maybe", listOf(heirKeyOf(it))) }
    }
    return out
}

/**
 * وسيطٌ هو مبلغٌ يُصاغ عند العرض بلغة الواجهة (لا يُصاغ هنا: لا لغةَ في المنطق). `MONEY` يتلوه
 * عددٌ صحيحٌ بالوحدة الصغرى، و`MONEY_FRAC` كسرٌ بها («n» أو «n/d»).
 */
const val MONEY = "money:"
const val MONEY_FRAC = "moneyfrac:"

/** المترجِم: مفتاحٌ ووسائطه ← نصٌّ بلغة الواجهة. */
typealias Tr = (String, List<String>) -> String

/**
 * صياغةُ التقرير بلغةٍ: الأرقامُ مشرقيّةٌ في العربية بفاصلتيها «٫» «٬» وعلامة «٪»، والمبالغُ بالوحدة
 * الكبرى ومنزلتين، وما دون أصغر وحدةٍ كسراً صريحاً لا يُقرَّب (`BigFraction.rest`).
 */
class ReportFormat(val lang: String, private val tr: Tr) {
    private val ar = lang == "ar"

    fun t(key: String, args: List<String> = emptyList()): String = num(tr(key, args.map(::arg)))
    fun t(m: Msg) = t(m.key, m.args)

    /** وسيطُ المبلغ يُصاغ؛ وغيرُه كما هو (والمفتاحُ يترجمه المترجِم). */
    private fun arg(a: String): String = when {
        a.startsWith(MONEY_FRAC) -> money(BigFraction.parse(a.removePrefix(MONEY_FRAC)))
        a.startsWith(MONEY) -> money(BigFraction.of(BigInteger(a.removePrefix(MONEY)), BigInteger.ONE))
        else -> a
    }

    /** الأرقامُ بلغة الواجهة (العربيةُ مشرقيّة). */
    fun num(s: String): String = digits(s, lang)

    fun frac(f: Fraction): String = bidi(num(if (f.d == 1L) "${f.n}" else "${f.n}/${f.d}"))

    /** النسبةُ المئويّة مقرَّبةً إلى منزلتين للعرض وحده (والحكمُ للكسر). */
    fun pct(f: Fraction): String {
        val v = BigDecimal(f.n).multiply(BigDecimal(100)).divide(BigDecimal(f.d), 2, RoundingMode.HALF_UP).stripTrailingZeros()
        val s = v.toPlainString().let { if (ar) it.replace('.', '٫') else it }
        return bidi(num("$s%"))
    }

    /** مبلغٌ بالوحدة الصغرى ← «12,345.67» (أو «١٢٬٣٤٥٫٦٧»)، وكسرُ أصغر وحدةٍ إن بقي. */
    fun money(v: BigFraction): String {
        val minor = v.whole
        val major = minor.divide(BigInteger.valueOf(MINOR_PER_MAJOR))
        val cents = minor.mod(BigInteger.valueOf(MINOR_PER_MAJOR)).toString().padStart(2, '0')
        val grouped = major.toString().reversed().chunked(3).joinToString(if (ar) "٬" else ",").reversed()
        val base = bidi(num(grouped + (if (ar) "٫" else ".") + cents))
        val rest = v.rest
        return if (rest.isZero) base else t("faraid_r_amount_rest", listOf(base, bidi(num(rest.toString()))))
    }

    fun heir(h: Heir) = t(heirKeyOf(h))
    fun heirCount(h: Heir, n: Int) = t("faraid_r_heir_count", listOf(heirKeyOf(h), n.toString()))

    fun rowName(r: ShareRow): String = when (r.kind) {
        ShareRow.Kind.HEIR -> heirCount(r.heir!!, r.count)
        ShareRow.Kind.BAYT_AL_MAL -> t("faraid_r_bayt_al_mal")
        ShareRow.Kind.MAWQUF -> t("faraid_r_mawquf")
    }

    // ── أقسامُ التقرير أسطراً (تعرضها الشاشة، ويُبنى منها نصُّ المشاركة) ──

    /** الأصلُ والتصحيحُ والعولُ والردّ (أو الجامعةُ وطريقةُ التقدير). */
    fun baseLines(r: FaraidReport): List<String> {
        r.taqdir?.takeIf { it.solved }?.let { q ->
            return listOfNotNull(
                r.steps.firstOrNull { it.textKey == "faraid_step_taqdir_${q.method}" }?.let { t(it.textKey, it.args) },
                t("faraid_r_jamia", listOf(q.jamia.toString())),
                t("faraid_r_mawquf_line", listOf(frac(fracOf(q.mawquf, q.jamia)))).takeIf { q.mawquf > 0 },
            )
        }
        val s = r.solution?.takeIf { it.solved } ?: return emptyList()
        val pot = if (s.awl > 0) s.awl else s.base
        return listOfNotNull(
            t("faraid_r_asl", listOf(s.base.toString())),
            if (s.awl > 0) t("faraid_r_awl", listOf(s.base.toString(), s.awl.toString())) else t("faraid_r_no_awl"),
            if (s.corrected != pot) t("faraid_r_tashih", listOf(pot.toString(), s.corrected.toString())) else t("faraid_r_no_tashih"),
            t("faraid_r_radd").takeIf { s.radd },
            t("faraid_r_bayt", listOf(frac(fracOf(s.baytAlMal, s.corrected)))).takeIf { s.baytAlMal > 0 },
        )
    }

    /** قسمةُ المال: التجهيزُ فالدينُ فالوصايا فالموروث، وما وُقف وما لم ينقسم. */
    fun tarikaLines(r: FaraidReport): List<String> {
        val ti = r.tarikaInput ?: return emptyList()
        if (r.majhul != null) return listOf(t("faraid_r_gross", listOf(money(BigFraction.of(ti.gross, BigInteger.ONE)))), t("faraid_r_taqdir_no_amount"))
        val x = r.tarika ?: return emptyList()
        val m = { v: BigInteger -> money(BigFraction.of(v, BigInteger.ONE)) }
        val out = mutableListOf(t("faraid_r_gross", listOf(m(ti.gross))))
        if (x.unsupported != null) return out + t("faraid_tarika_unsupported_${x.unsupported!!.name.lowercase()}")
        if (ti.funeral.signum() > 0) out += t("faraid_r_funeral", listOf(m(x.funeralPaid)))
        if (x.funeralUnpaid.signum() > 0) out += t("faraid_r_funeral_unpaid", listOf(m(x.funeralUnpaid)))
        if (ti.debts.signum() > 0) out += t("faraid_r_debts", listOf(m(x.debtsPaid)))
        if (x.debtsUnpaid.signum() > 0) out += t("faraid_r_debts_unpaid", listOf(m(x.debtsUnpaid)))
        if (x.istighraq) return out + t(if (ti.debts.signum() > 0) "faraid_r_istighraq" else "faraid_r_nothing_left")
        out += t("faraid_r_baqi", listOf(m(x.baqi)))
        if (x.solution?.solved != true) return out + t("faraid_r_tarika_pending")
        if (ti.wasaya.isNotEmpty()) {
            out += t("faraid_r_thuluth", listOf(money(x.thuluth)))
            ti.wasaya.forEachIndexed { i, w ->
                val to = w.to?.let { heirKeyOf(it) } ?: "faraid_wasiyya_ajnabi"
                out += t("faraid_r_wasiyya_line", listOf((i + 1).toString(), to, money(x.wasayaExecuted[i]), money(x.wasayaMawquf[i])))
            }
        }
        out += t("faraid_r_heritable", listOf(money(x.heritable)))
        if (x.mawquf.isPositive) {
            out += t("faraid_r_mawquf_ijaza", listOf(money(x.mawquf)))
            x.refusedPerHead.filterValues { it.isPositive }.forEach { (h, v) ->
                out += "  " + t("faraid_r_refused_line", listOf(heirKeyOf(h), money(v)))
            }
            if (x.refusedBaytAlMal.isPositive) out += "  " + t("faraid_r_refused_bayt", listOf(money(x.refusedBaytAlMal)))
        }
        val undivided = x.undividedMinor()
        if (undivided.isPositive) out += t("faraid_r_undivided", listOf(bidi(num(undivided.toString()))))
        return out
    }

    /** المحجوبون وسببُ حجبهم: خطواتُ الحجب والاستغراق وامتناعِ ذوي الأرحام من الشرح نفسه. */
    fun hajbLines(r: FaraidReport): List<String> =
        r.steps.filter { it.textKey in HAJB_KEYS }.map { t(it.textKey, it.args) }

    fun stepLines(r: FaraidReport, lens: String): List<String> =
        lensSteps(lens, r.steps).mapIndexed { i, x -> num("${i + 1}. ") + t(x.textKey, x.args) }

    /** النصيبُ كسراً، و«لا شيء» لمن لم يأخذ (وسببُه في قسم المحجوبين أو في الخطوات). */
    fun shareText(row: ShareRow): String = if (row.share.isZero) t("faraid_r_nothing") else frac(row.share)

    fun shareLine(row: ShareRow): String {
        val parts = mutableListOf(shareText(row), pct(row.share))
        row.amount?.let { parts += money(it) }
        val head = "• " + rowName(row) + ": " + parts.joinToString(" · ")
        val each = row.perHead?.takeIf { row.count > 1 }?.let { "\n  " + t("faraid_r_per_head", listOf(money(it))) } ?: ""
        return head + each
    }

    /** خليّةُ المقارنة: النصيبُ كسراً (ومبلغُه)، أو حالُه (محجوب · سقط · لا يرث · لا يُحسب). */
    fun cell(c: MatrixCell): String {
        val share = c.share
        return when {
            share == null -> t("faraid_r_cell_unsupported")
            c.blocked -> t("faraid_r_cell_blocked")
            c.excluded -> t("faraid_r_cell_excluded")
            c.exhausted -> t("faraid_r_cell_exhausted")
            else -> frac(share) + (c.amount?.let { "\n" + money(it) } ?: "")
        }
    }

    fun madhhab(m: Madhhab) = t("madhhab_${m.name.lowercase()}")

    /** مواضعُ الخلاف المسبِّبة بأسمائها (ورموزُ امتناع الحساب تُعلَّم في الخلايا لا هنا). */
    fun causes(m: FaraidMatrix): List<String> =
        m.sources.keys.filter { it.startsWith("khilaf:") }.map { t("faraid_${it.substringAfter(':')}") }

    fun matrixLines(m: FaraidMatrix): List<String> {
        val out = mutableListOf<String>()
        m.rows.forEach { row ->
            out += "• " + heirCount(row.heir, row.count) + ": " +
                Madhhab.entries.joinToString(" · ") { md -> madhhab(md) + " " + cell(row.cells.getValue(md)).replace('\n', ' ') }
        }
        if (m.baytAlMalDiffers) {
            out += "• " + t("faraid_r_bayt_al_mal") + ": " +
                Madhhab.entries.joinToString(" · ") { md -> madhhab(md) + " " + frac(m.baytAlMal.getValue(md)) }
        }
        causes(m).takeIf { it.isNotEmpty() }?.let { out += t("faraid_r_causes", listOf(it.joinToString("، "))) }
        out += t("faraid_r_sources_pending")
        return out
    }

    /** نصُّ المشاركة كاملاً: يحمل إنذارَ «تجريبي» و«ليست فتوى» كما في الشاشة. */
    fun text(r: FaraidReport, lens: String): String {
        val b = StringBuilder()
        fun section(title: String, lines: List<String>) {
            if (lines.isEmpty()) return
            b.append("\n— ").append(title).append(" —\n")
            lines.forEach { b.append(it).append('\n') }
        }
        b.append(t("faraid_r_text_title")).append('\n')
        b.append(t("faraid_dev_only")).append('\n')
        b.append(t("faraid_madhhab_line", listOf(r.madhhab?.let(::madhhab) ?: t("no_madhhab")))).append('\n')
        b.append(t("faraid_r_heirs_line", listOf(r.estate.entries.sortedBy { it.key.ordinal }
            .joinToString("، ") { (h, n) -> heirCount(h, n) }))).append('\n')
        if (r.unsupported != null) b.append('\n').append(t(r.unsupported)).append('\n')
        section(t("faraid_r_shares"), r.rows.map(::shareLine).let { if (it.isEmpty()) it else it + t("faraid_r_percent_note") })
        section(t("faraid_r_base"), baseLines(r))
        section(t("faraid_r_tarika"), tarikaLines(r) + r.warnings.map(::t))
        section(t("faraid_r_hajb"), hajbLines(r))
        section(t("faraid_steps"), stepLines(r, lens))
        r.matrix?.let { section(t("faraid_r_compare"), listOf(t("faraid_r_compare_note")) + matrixLines(it)) }
        b.append('\n').append(t("not_fatwa")).append('\n')
        return b.toString()
    }

    companion object {
        val HAJB_KEYS = setOf("faraid_step_hajb", "faraid_step_hajb_rahm", "faraid_step_rahm_la_yarith", "faraid_step_istighraq")
    }
}
