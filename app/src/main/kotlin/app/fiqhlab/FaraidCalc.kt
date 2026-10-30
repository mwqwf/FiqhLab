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
import app.fiqhlab.packs.faraid.Munasakha
import app.fiqhlab.packs.faraid.MunasakhaMal
import app.fiqhlab.packs.faraid.Munasakhat
import app.fiqhlab.packs.faraid.Nisba
import app.fiqhlab.packs.faraid.Solution
import app.fiqhlab.packs.faraid.sumExact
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
 * `Faraid` و`Taqdir` و`TarikaSolver` و`solveAll` و`Munasakhat` (المناسخةُ الواحدة وقسمةُ مالها بسهام الجامعة)،
 * وما يقولون إنّه غيرُ مدعوم يُعلَن برسالته — ومنه تقديمُ الدين المتعلّق بعين التركة على التجهيز حين يؤثّر.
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

/** تركةٌ بترتيب `Heir` (حتميّ) بلا صفرٍ ولا سالب. */
private fun ordered(counts: Map<Heir, Int>): Estate =
    counts.entries.filter { it.value > 0 }.sortedBy { it.key.ordinal }.associate { it.key to it.value }

/**
 * المناسخةُ كما تُدخَل (§ي (٢)): مَن مات قبل القسمة من ورثة الأوّل، وورثتُه، و`same`: صنفٌ من ورثته ← صنفُه في
 * الأولى إن كانوا هم أنفسَهم (أخو الميّت الثاني هو الابنُ الباقي في الأولى…) — اختياريٌّ ليُجمع لكلٍّ نصيباه، ولا
 * يُستنتج: الحاسبةُ لا تعرف أنّ «الأمّ» في الثانية هي «الزوجة» في الأولى ما لم يُقل لها.
 */
data class MunasakhaInput(
    val deceased: Heir? = null,
    val counts: Map<Heir, Int> = emptyMap(),
    val same: Map<Heir, Heir> = emptyMap(),
) {
    val estate: Estate get() = ordered(counts)
}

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
    /** الدينُ المتعلّقُ بعين التركة (كالمرهون بها) — `Tarika.securedDebts`. */
    val secured: String = "",
    /** وارثٌ مات قبل القسمة (مناسخةٌ واحدة)، أو `null`. */
    val munasakha: MunasakhaInput? = null,
) {
    /**
     * الورثةُ بترتيب `Heir` لا بترتيب الخريطة: خريطةُ الحالة (‏`SnapshotStateMap`) لا ترتيبَ ثابتاً لها،
     * فتتقلّب خطواتُ الشرح بين تشغيلين (قيس في لقطة الحمل). فالترتيبُ هنا حتميّ.
     */
    val estate: Estate get() = ordered(counts)
}

/** يصحّ أن يكون صنفا الوارثين شخصاً واحداً بالجنس (ولدُ الأمّ ذكرُه وأنثاه سواءٌ في الاسم). */
private fun sameSex(a: Heir, b: Heir) = a == Heir.MAT_SIBLING || b == Heir.MAT_SIBLING || a.male == b.male

/** مَن بقي من صنفٍ في الأولى بعد خروج الميّت الثاني منه (رأساً واحداً). */
fun remainingInFirst(first: Estate, deceased: Heir?, h: Heir): Int = (first[h] ?: 0) - if (h == deceased) 1 else 0

/**
 * أصنافُ الأولى التي يصحّ أن يكون صنفُ `y` من ورثة الثاني هو نفسَه فيها: بقي منها أحدٌ، وليست مجهولة الحال،
 * ويوافقه جنساً. (لا يُعرف من الصنفين وحدهما أهما الشخصُ نفسُه؛ فالاختيارُ للمستخدم، وهذا يمنع المحال فقط.)
 */
fun sameCandidates(first: Estate, deceased: Heir?, y: Heir): List<Heir> =
    first.keys.filter { it !in MAJHUL_HEIRS && remainingInFirst(first, deceased, it) > 0 && sameSex(it, y) }.sortedBy { it.ordinal }

/** روابطُ «هو نفسُه» الصالحة وحدها: صنفاها حاضران الآن ومتوافقان (وما تقادم بحذف أحدهما يُسقط). */
fun validSame(first: Estate, mi: MunasakhaInput): Map<Heir, Heir> {
    val second = mi.estate
    return mi.same.filter { (y, h) -> (second[y] ?: 0) > 0 && h in sameCandidates(first, mi.deceased, y) }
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
    /** أخطاءُ المناسخة (الميّتُ الثاني وورثتُه وروابطُ «هو نفسُه»)، تُعرض في قسمها. */
    val munasakhaErrors: List<Msg> = emptyList(),
) {
    val ok get() = fieldErrors.isEmpty() && heirErrors.isEmpty() && munasakhaErrors.isEmpty()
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
    val secured = read("secured", input.secured)
    val wasaya = input.wasaya.mapIndexed { i, w ->
        val f = wasiyyaField(i)
        val p = parseAmount(w.amount)
        if (p.empty) errors[f] = AmountError.WASIYYA_EMPTY
        p.error?.let { errors[f] = it }
        // الموصى له قريبٌ حُذف من الورثة بعد اختياره: لم يعد في التركة، فهو كغير الوارث
        p.minor?.let { Wasiyya(it, w.to?.takeIf { h -> (estate[h] ?: 0) > 0 }) }
    }
    val anyOther = input.funeral.isNotBlank() || input.debts.isNotBlank() || input.secured.isNotBlank() || input.wasaya.isNotEmpty()
    if (input.gross.isBlank() && anyOther) errors["gross"] = AmountError.GROSS_REQUIRED
    val tarika = if (gross != null && errors.isEmpty()) {
        Tarika(gross, MINOR_PER_MAJOR, funeral ?: BigInteger.ZERO, debts ?: BigInteger.ZERO, wasaya.filterNotNull(),
            securedDebts = secured ?: BigInteger.ZERO)
    } else null
    return Checked(errors, heirs, tarika, majhul, input.munasakha?.let { munasakhaErrors(estate, it) }.orEmpty())
}

/**
 * أخطاءُ المناسخة: لا تُجمع مع مجهول الحال (التقديرُ والمناسخةُ معاً لا يُحسبان هنا بعدُ)، والميّتُ الثاني من ورثة
 * الأولى الآن، وله ورثةٌ صحيحون، ومَن جُعلوا «هو نفسُه» في صنفٍ من الأولى لا يزيدون على مَن بقي منه.
 */
fun munasakhaErrors(first: Estate, mi: MunasakhaInput): List<Msg> {
    val out = mutableListOf<Msg>()
    if (first.keys.any { it in MAJHUL_HEIRS }) out += Msg("faraid_err_munasakha_majhul")
    val deceased = mi.deceased?.takeIf { (first[it] ?: 0) > 0 && it !in MAJHUL_HEIRS }
    if (deceased == null) out += Msg("faraid_err_munasakha_who")
    val second = mi.estate
    if (second.isEmpty()) out += Msg("faraid_err_munasakha_heirs") else out += heirErrors(second)
    if (deceased != null) {
        validSame(first, mi).entries.groupBy({ it.value }, { second.getValue(it.key) }).forEach { (h, ks) ->
            val left = remainingInFirst(first, deceased, h)
            if (ks.sum() > left) out += Msg("faraid_err_munasakha_same", listOf(heirKeyOf(h), left.toString()))
        }
    }
    return out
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
    /**
     * في المناسخة وحدها: جهةُ الصفّ من المسألتين (`null` في غيرها)، وصنفُه في الثانية إن كان هو نفسُه وارثاً فيها،
     * وسهامُ الرأس من الجامعة من كلّ مسألة.
     */
    val side: Side? = null,
    val thaniya: Heir? = null,
    val fromUla: Long? = null,
    val fromThaniya: Long? = null,
    /** ما يُزاد للرأس إن رُدّ الموقوفُ على الإجازة (في المناسخة؛ وفي غيرها من `TarikaResult.refusedPerHead`). */
    val refusedPerHead: BigFraction? = null,
) {
    enum class Kind { HEIR, BAYT_AL_MAL, MAWQUF }

    /** وارثٌ في الأولى وحدها · في الثانية وحدها · هو نفسُه في المسألتين. */
    enum class Side { ULA, THANIYA, BOTH }

    /** سهامُ الرأس من الجامعة (المناسخة). */
    val siham: Long? get() = if (side == null) null else (fromUla ?: 0L) + (fromThaniya ?: 0L)
}

/**
 * المناسخة في التقرير: الميّتُ الثاني وورثتُه، وناتجُ المحرّك (`null` حين لا سهمَ للميّت الثاني في الأولى فلا
 * مناسخة)، وقسمةُ المال بسهام الجامعة، ومقارنةُ المذاهب فيها.
 */
data class MunasakhaReport(
    val deceased: Heir,
    val second: Estate,
    val result: Munasakha?,
    val mal: MunasakhaMal?,
    val compare: MunasakhaCompare?,
) {
    val laSahm get() = result == null
}

/**
 * التقرير: كلُّه من المحرّك. `unsupported` مفتاحُ امتناع الحساب إن امتنع (ولا أنصبةَ حينئذٍ) ووسائطُه
 * `unsupportedArgs`، و`matrix` لا تُحمل إلا حين تختلف المذاهبُ في هذه المسألة.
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
    val munasakha: MunasakhaReport? = null,
    val unsupportedArgs: List<String> = emptyList(),
)

private fun fracOf(n: Long, d: Long): Fraction = Fraction(n, d).let { Fraction(it.n, it.d) }

/** يبني التقرير من مدخلاتٍ تحقّق منها `check` (‏`ok`). */
fun buildReport(input: CalcInput, checked: Checked): FaraidReport {
    input.munasakha?.let { return buildMunasakhaReport(input, checked, it) }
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

// ── المناسخة (§ي (٢)): التقريرُ من `Munasakhat` و`FaraidExplain.explainMunasakha` بلا حسابٍ ثانٍ ──────────

/** صفُّ الجامعة قبل قيمه: جهتُه، وصنفُه، وصنفُه في الثانية إن كان هو نفسَه، وعددُ رؤوسه. */
data class RowSpec(val side: ShareRow.Side, val heir: Heir, val thaniya: Heir?, val count: Int)

/**
 * صفوفُ الجامعة أشخاصاً: مَن بقي من ورثة الأولى بترتيب الأصناف — ومنهم مَن هو وارثٌ في الثانية أيضاً («هو نفسُه»)
 * فيُجمع له نصيباه — ثمّ ورثةُ الثاني غيرُهم. لا تتوقّف على المذهب، فهي صفوفُ المقارنة أيضاً.
 */
fun munasakhaSpecs(first: Estate, mi: MunasakhaInput): List<RowSpec> {
    val second = mi.estate
    val same = validSame(first, mi)
    val out = mutableListOf<RowSpec>()
    for (h in first.keys.sortedBy { it.ordinal }) {
        val n = remainingInFirst(first, mi.deceased, h)
        if (n <= 0) continue
        var used = 0
        for (y in second.keys) if (same[y] == h) {
            out += RowSpec(ShareRow.Side.BOTH, h, y, second.getValue(y))
            used += second.getValue(y)
        }
        if (n > used) out += RowSpec(ShareRow.Side.ULA, h, null, n - used)
    }
    for ((y, k) in second) if (y !in same) out += RowSpec(ShareRow.Side.THANIYA, y, null, k)
    return out
}

/**
 * قيمُ صفٍّ من ناتج المحرّك: سهامُ الرأس من الجامعة من كلّ مسألة، ونصيبُ الصفّ كسراً، ومبلغُ الرأس وما يُزاد له إن
 * رُدّ الموقوف (`MunasakhaMal`). ⛔ الجمعُ هنا جمعُ قيمتين أخرجهما المحرّكُ لشخصٍ واحد — «ولا يُجمع مَن ورث فيهما
 * معاً إلا عند العرض» (`Munasakha.shares`) — لا حسابٌ ثانٍ.
 */
private fun munasakhaRow(spec: RowSpec, m: Munasakha, mal: MunasakhaMal?): ShareRow {
    val inThaniya = if (spec.side == ShareRow.Side.THANIYA) spec.heir else spec.thaniya
    val ula = if (spec.side != ShareRow.Side.THANIYA) m.firstShares[spec.heir] ?: 0L else null
    val thaniya = inThaniya?.let { m.secondShares[it] ?: 0L }
    val money = mal?.takeIf { it.unsupported == null }
    fun per(map: Map<String, BigFraction>?): BigFraction? = map?.let { mm ->
        listOfNotNull(mm["first:${spec.heir.name}"].takeIf { spec.side != ShareRow.Side.THANIYA },
            inThaniya?.let { mm["second:${it.name}"] }).sumExact()
    }
    val perHead = per(money?.perHead)
    return ShareRow(
        ShareRow.Kind.HEIR, spec.heir, spec.count, fracOf(((ula ?: 0L) + (thaniya ?: 0L)) * spec.count, m.jamia),
        amount = perHead?.let { it * spec.count.toLong() }, perHead = perHead,
        side = spec.side, thaniya = spec.thaniya, fromUla = ula, fromThaniya = thaniya,
        refusedPerHead = per(money?.refusedPerHead),
    )
}

/** صفوفُ الجامعة كلُّها بقيمها، وبيتُ المال إن كان له منها شيء. */
private fun munasakhaRows(first: Estate, mi: MunasakhaInput, m: Munasakha, mal: MunasakhaMal?): List<ShareRow> {
    val money = mal?.takeIf { it.unsupported == null }
    return munasakhaSpecs(first, mi).map { munasakhaRow(it, m, mal) } + listOfNotNull(
        ShareRow(ShareRow.Kind.BAYT_AL_MAL, share = fracOf(m.baytAlMal, m.jamia),
            amount = money?.perHead?.get(Munasakhat.BAYT_AL_MAL),
            refusedPerHead = money?.refusedPerHead?.get(Munasakhat.BAYT_AL_MAL)).takeIf { m.baytAlMal > 0 },
    )
}

private fun buildMunasakhaReport(input: CalcInput, checked: Checked, mi: MunasakhaInput): FaraidReport {
    val first = input.estate
    val madhhab = input.madhhab
    val deceased = requireNotNull(mi.deceased) { "مناسخةٌ بلا ميّتٍ ثانٍ: يمنعها check" }
    val second = mi.estate
    val tarika = checked.tarika
    val s1 = Faraid.solve(first, madhhab)
    val tr = tarika?.let { TarikaSolver.solve(first, it, madhhab) }
    val warnings = tarikaWarnings(tarika, tr, s1)
    val compare = munasakhaCompare(first, mi, tarika)
    val steps = FaraidExplain.explainMunasakha(first, deceased, second, madhhab)
    if (s1.solved && (s1.sharesPerHead[deceased] ?: 0L) == 0L) {
        // لا سهمَ للميّت الثاني في الأولى (محجوب): لا مناسخة، فتُقسم الأولى وحدها — ويُقال ذلك تحت سطر المناسخة
        val plain = buildReport(input.copy(munasakha = null), checked.copy(munasakhaErrors = emptyList()))
        return plain.copy(steps = steps, matrix = null, munasakha = MunasakhaReport(deceased, second, null, null, compare))
    }
    val m = Munasakhat.solve(first, deceased, second, madhhab)
    if (!s1.solved) {
        return FaraidReport(first, madhhab, null, s1, null, tarika, tr, "faraid_step_unsupported_${s1.unsupported!!.name.lowercase()}",
            emptyList(), steps, null, warnings, MunasakhaReport(deceased, second, m, null, compare))
    }
    if (!m.solved) {
        return FaraidReport(first, madhhab, null, s1, null, tarika, tr, "faraid_r_m_thaniya_unsupported", emptyList(), steps, null,
            warnings, MunasakhaReport(deceased, second, m, null, compare),
            listOf("faraid_step_unsupported_${m.second.unsupported!!.name.lowercase()}"))
    }
    val mal = tr?.let { Munasakhat.mal(m, it) }
    return FaraidReport(first, madhhab, null, s1, null, tarika, tr, null, munasakhaRows(first, mi, m, mal), steps, null,
        warnings, MunasakhaReport(deceased, second, m, mal, compare))
}

/**
 * مقارنةُ المذاهب في المناسخة: صفوفُ الجامعة نفسُها (`munasakhaSpecs`)، ولكلّ مذهبٍ نصيبُ كلّ صفٍّ من التركة كسراً
 * (ومبلغُه إن أُعطيت تركة) — بالمناسخة إن كان للميّت الثاني سهمٌ في الأولى عنده، وإلّا بالأولى وحدها (`laSahm`).
 * ⛔ حكايةٌ لا ترجيح: كلُّ عمودٍ `Munasakhat.solve` لمذهبه، و`causes` رموزُ الخلاف التي لم تتّفق عليها المذاهب.
 */
data class MunasakhaCompare(
    val rows: List<RowSpec>,
    val cells: List<Map<Madhhab, MatrixCell>>,
    val differs: List<Boolean>,
    /** بيتُ المال في كلّ مذهبٍ إن كان له شيءٌ في أحدها، وإلا `null`. */
    val bayt: Map<Madhhab, MatrixCell>?,
    val baytDiffers: Boolean,
    /** المذاهبُ التي لا سهمَ فيها للميّت الثاني في الأولى (فلا مناسخةَ عندها). */
    val laSahm: List<Madhhab>,
    val causes: List<String>,
)

fun munasakhaCompare(first: Estate, mi: MunasakhaInput, tarika: Tarika?): MunasakhaCompare? {
    val deceased = mi.deceased ?: return null
    val second = mi.estate
    val specs = munasakhaSpecs(first, mi)
    val none = MatrixCell(null, null, null)
    class Col(val cells: List<MatrixCell>, val bayt: MatrixCell, val laSahm: Boolean, val codes: Set<String>, val solved: Boolean)
    val cols = Madhhab.entries.associateWith { md ->
        val s1 = Faraid.solve(first, md)
        val tr = tarika?.let { TarikaSolver.solve(first, it, md) }
        if (!s1.solved) return@associateWith Col(specs.map { none }, none, false, setOf("unsupported:${s1.unsupported}"), false)
        if ((s1.sharesPerHead[deceased] ?: 0L) == 0L) {
            // لا مناسخةَ في هذا المذهب: الأولى وحدها، ولا شيءَ لورثة الثاني منها
            val paid = tr?.takeIf { it.solved && !it.istighraq }
            val cells = specs.map { sp ->
                val v = if (sp.side == ShareRow.Side.THANIYA) 0L else s1.sharesPerHead[sp.heir] ?: 0L
                val each = paid?.let { p -> if (sp.side == ShareRow.Side.THANIYA) BigFraction.ZERO else p.perHead[sp.heir] ?: BigFraction.ZERO }
                MatrixCell(fracOf(v * sp.count, s1.corrected), v, s1.corrected, amount = each?.let { it * sp.count.toLong() })
            }
            val bayt = MatrixCell(fracOf(s1.baytAlMal, s1.corrected), s1.baytAlMal, s1.corrected, amount = paid?.baytAlMal)
            return@associateWith Col(cells, bayt, true, s1.khilaf.toSet(), true)
        }
        val m = Munasakhat.solve(first, deceased, second, md)
        if (!m.solved) {
            return@associateWith Col(specs.map { none }, none, false, s1.khilaf.toSet() + "unsupported:${m.second.unsupported}", false)
        }
        val mal = tr?.let { Munasakhat.mal(m, it) }?.takeIf { it.unsupported == null }
        val cells = specs.map { sp -> munasakhaRow(sp, m, mal).let { MatrixCell(it.share, it.siham, m.jamia, amount = it.amount) } }
        val bayt = MatrixCell(fracOf(m.baytAlMal, m.jamia), m.baytAlMal, m.jamia, amount = mal?.perHead?.get(Munasakhat.BAYT_AL_MAL))
        Col(cells, bayt, false, (s1.khilaf + m.second.khilaf).toSet(), true)
    }
    if (cols.values.none { it.solved }) return null
    val key = { c: MatrixCell -> listOf(c.share, c.amount) }
    val cells = specs.indices.map { i -> cols.mapValues { it.value.cells[i] } }
    val differs = cells.map { row -> row.values.map(key).distinct().size > 1 }
    val anyBayt = cols.values.any { (it.bayt.share?.isPositive) == true }
    val bayt = if (anyBayt) cols.mapValues { it.value.bayt } else null
    val baytDiffers = bayt != null && bayt.values.map(key).distinct().size > 1
    val sets = cols.values.map { it.codes }
    val common = sets.reduce { a, b -> a intersect b }
    val causes = sets.flatten().distinct().filter { it !in common && it.startsWith("khilaf:") }
    if (differs.none { it } && !baytDiffers) return null
    return MunasakhaCompare(specs, cells, differs, bayt, baytDiffers, cols.filterValues { it.laSahm }.keys.toList(), causes)
}

/**
 * تنبيهاتُ الوصايا والديون: الزيادةُ على الثلث، والوصيّةُ لوارث، والوصيّةُ لقريبٍ لا يرث في المسألة،
 * واستغراقُ الدين. كلُّها من نتيجة `TarikaSolver` — وحين لم تُحسم المسألة (بلا مذهبٍ في موضع خلاف)
 * يُنبَّه على الزيادة بحساب الوصايا لغير الوارث وحدها، ويُقال في الموصى له من الأقارب «إن كان وارثاً».
 */
fun tarikaWarnings(tarika: Tarika?, tr: TarikaResult?, s: Solution): List<Msg> {
    if (tarika == null || tr == null) return emptyList()
    val out = mutableListOf<Msg>()
    // والدينُ المتعلّقُ بالعين دينٌ كذلك: إن استغرق التركةَ فلا إرث (لا «لم يبقَ بعد التجهيز شيء»)
    if (tr.istighraq && (tarika.debts + tarika.securedDebts).signum() > 0) out += Msg("faraid_r_istighraq")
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

    /** فاصلُ القوائم بلغة الواجهة: «، » في العربية و«, » في غيرها (وكانت «،» تظهر في القوائم الإنجليزية). */
    val listSep = if (ar) "، " else ", "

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
        ShareRow.Kind.HEIR -> when (r.side) {
            ShareRow.Side.THANIYA -> t("faraid_r_row_thaniya", listOf(heirCount(r.heir!!, r.count)))
            ShareRow.Side.BOTH -> t("faraid_r_row_both", listOf(heirCount(r.heir!!, r.count), heirKeyOf(r.thaniya!!)))
            else -> heirCount(r.heir!!, r.count)
        }
        ShareRow.Kind.BAYT_AL_MAL -> t("faraid_r_bayt_al_mal")
        ShareRow.Kind.MAWQUF -> t("faraid_r_mawquf")
    }

    /** اسمُ صفٍّ من صفوف المقارنة في المناسخة (بلا قيمه). */
    fun specName(s: RowSpec): String =
        rowName(ShareRow(ShareRow.Kind.HEIR, s.heir, s.count, Fraction.ZERO, side = s.side, thaniya = s.thaniya))

    /** سهامُ الرأس من الجامعة في صفّ المناسخة: من الأولى ومن الثانية ومجموعُهما لمن هو نفسُه فيهما. */
    fun sihamText(r: ShareRow): String? = when (r.side) {
        null -> null
        ShareRow.Side.BOTH -> t("faraid_r_siham_both", listOf(r.fromUla.toString(), r.fromThaniya.toString(), r.siham.toString()))
        else -> t("faraid_r_siham", listOf(r.siham.toString()))
    }

    // ── أقسامُ التقرير أسطراً (تعرضها الشاشة، ويُبنى منها نصُّ المشاركة) ──

    /** عنوانُ قسم الأصل: «المسألتان والجامعة» في المناسخة، وإلا «أصل المسألة وتصحيحها». */
    fun baseTitle(r: FaraidReport): String = t(if (r.munasakha?.laSahm == false) "faraid_r_m_base" else "faraid_r_base")

    /** سطرُ «مات فلانٌ قبل القسمة، وورثتُه: …» في رأس تقرير المناسخة. */
    fun munasakhaLine(r: FaraidReport): String? = r.munasakha?.let { mr ->
        t("faraid_r_munasakha_line", listOf(heirKeyOf(mr.deceased), mr.second.entries.joinToString(listSep) { (h, n) -> heirCount(h, n) }))
    }

    /** الأولى والثانية بأصليهما وتصحيحهما، وسهامُ الميّت الثاني، والنسبةُ، والجامعة — من ناتج `Munasakhat` وحده. */
    private fun munasakhaBase(mr: MunasakhaReport): List<String> {
        val m = mr.result ?: return emptyList()
        fun problem(s: Solution, plain: String, awl: String) =
            if (s.awl > 0) t(awl, listOf(s.base.toString(), s.awl.toString(), s.corrected.toString()))
            else t(plain, listOf(s.base.toString(), s.corrected.toString()))
        if (!m.first.solved) return emptyList()
        val out = mutableListOf(problem(m.first, "faraid_r_m_ula", "faraid_r_m_ula_awl"),
            t("faraid_r_m_siham", listOf(heirKeyOf(mr.deceased), m.sihamMayyit.toString())))
        if (!m.second.solved) return out
        out += problem(m.second, "faraid_r_m_thaniya", "faraid_r_m_thaniya_awl")
        out += when (m.nisba!!) {
            Nisba.INQISAM -> t("faraid_r_m_inqisam")
            Nisba.TAWAFUQ -> if (m.wafq in 2L..10L) {
                t("faraid_r_m_tawafuq", listOf("faraid_wafq_${m.wafq}", m.firstMult.toString(), m.secondMult.toString()))
            } else {
                t("faraid_r_m_tawafuq_juz", listOf(m.wafq.toString(), m.firstMult.toString(), m.secondMult.toString()))
            }
            Nisba.TABAYUN -> t("faraid_r_m_tabayun")
        }
        out += t("faraid_r_m_jamia", listOf(m.first.corrected.toString(), m.firstMult.toString(), m.jamia.toString()))
        return out
    }

    /** الأصلُ والتصحيحُ والعولُ والردّ (أو الجامعةُ وطريقةُ التقدير، أو المسألتان وجامعتُهما في المناسخة). */
    fun baseLines(r: FaraidReport): List<String> {
        r.munasakha?.takeIf { !it.laSahm }?.let { return munasakhaBase(it) }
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

    /**
     * قسمةُ المال: ترتيبُ الحقوق (حين يكون على التركة دينٌ متعلّقٌ بعينها) ثمّ التجهيزُ والدينُ فالوصايا فالموروث،
     * وما وُقف وما لم ينقسم. وفي المناسخة يُقسم الموروثُ بسهام الجامعة (`Munasakhat.mal`).
     */
    fun tarikaLines(r: FaraidReport): List<String> {
        val ti = r.tarikaInput ?: return emptyList()
        if (r.majhul != null) return listOf(t("faraid_r_gross", listOf(money(BigFraction.of(ti.gross, BigInteger.ONE)))), t("faraid_r_taqdir_no_amount"))
        val x = r.tarika ?: return emptyList()
        val m = { v: BigInteger -> money(BigFraction.of(v, BigInteger.ONE)) }
        val out = mutableListOf(t("faraid_r_gross", listOf(m(ti.gross))))
        // ⛔ الدينُ المتعلّقُ بالعين: يُبيَّن الترتيبُ وموضعُ الخلاف فيه قبل كلّ شيء، فإن أثّر الترتيبُ أُعلن ولم يُقسم
        val secured = ti.securedDebts.signum() > 0
        // وإن لم تكفِ التركةُ الاثنين ورتّبهما المحرّكُ بالمذهب المسمّى (D-227) فالسطرُ يقول أيَّهما قُدّم وعند مَن —
        // ⛔ لا «كفت التركةُ الاثنين فلا أثرَ للترتيب» وقد أثّر (D-236)
        val order = x.codes.firstOrNull { it == TarikaCode.DAYN_AL_AYN_QABLA_AL_TAJHIZ || it == TarikaCode.AL_TAJHIZ_QABLA_DAYN_AL_AYN }
        val madhhabKey = r.madhhab?.let { "madhhab_${it.name.lowercase()}" }
        if (secured) out += t(if (order != null) "faraid_r_order_bi_madhhab" else "faraid_r_order")
        if (x.unsupported != null) return out + t("faraid_tarika_unsupported_${x.unsupported!!.name.lowercase()}")
        if (secured) out += when {
            order == TarikaCode.DAYN_AL_AYN_QABLA_AL_TAJHIZ && madhhabKey != null ->
                t("faraid_r_secured_awwalan", listOf(m(ti.securedDebts), madhhabKey))
            order == TarikaCode.AL_TAJHIZ_QABLA_DAYN_AL_AYN && madhhabKey != null ->
                t("faraid_r_tajhiz_awwalan", listOf(m(ti.securedDebts), madhhabKey))
            else -> t("faraid_r_secured", listOf(m(ti.securedDebts)))
        }
        // ولا يُقال «أوّلاً» للتجهيز ومعه دينٌ بالعين: أيُّهما الأوّلُ هو موضعُ الخلاف نفسُه
        if (ti.funeral.signum() > 0) out += t(if (secured) "faraid_r_funeral_with_secured" else "faraid_r_funeral", listOf(m(x.funeralPaid)))
        if (x.funeralUnpaid.signum() > 0) out += t("faraid_r_funeral_unpaid", listOf(m(x.funeralUnpaid)))
        // والمتعلّقُ بالعين المقضيُّ قبل التجهيز قد ذُكر مبلغُه في سطره، ولا يبقى بعدهما شيءٌ لدينٍ مرسل حين يتزاحمان،
        // فلا يُقال بعد التجهيز «ثمّ قُضيت الديون»؛ وفي غيره يُذكر المقضيُّ ولو لم يكن على التركة إلا المتعلّقُ بعينها
        val aynAwwalan = order == TarikaCode.DAYN_AL_AYN_QABLA_AL_TAJHIZ
        if (!aynAwwalan && (ti.debts.signum() > 0 || secured)) {
            out += t(if (secured) "faraid_r_debts_with_secured" else "faraid_r_debts", listOf(m(x.debtsPaid)))
        }
        if (x.debtsUnpaid.signum() > 0) out += t("faraid_r_debts_unpaid", listOf(m(x.debtsUnpaid)))
        if (x.istighraq) return out + t(if ((ti.debts + ti.securedDebts).signum() > 0) "faraid_r_istighraq" else "faraid_r_nothing_left")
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
        r.munasakha?.takeIf { !it.laSahm }?.let { mr -> return out + munasakhaMal(r, mr, x) }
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

    /** في المناسخة: الموروثُ بسهام الجامعة، والموقوفُ على الإجازة وما يُزاد لكلّ صفٍّ إن رُدّ — أو امتناعٌ معلَن. */
    private fun munasakhaMal(r: FaraidReport, mr: MunasakhaReport, x: TarikaResult): List<String> {
        val mal = mr.mal ?: return listOf(t("faraid_r_tarika_pending"))
        mal.unsupported?.let { return listOf(t("faraid_tarika_unsupported_${it.name.lowercase()}")) }
        val out = mutableListOf(t("faraid_r_m_heritable"))
        if (x.mawquf.isPositive) {
            out += t("faraid_r_mawquf_ijaza", listOf(money(x.mawquf)))
            r.rows.forEach { row ->
                val v = row.refusedPerHead?.takeIf { it.isPositive } ?: return@forEach
                out += "  " + t(if (row.kind == ShareRow.Kind.BAYT_AL_MAL) "faraid_r_refused_bayt" else "faraid_r_refused_line",
                    if (row.kind == ShareRow.Kind.BAYT_AL_MAL) listOf(money(v)) else listOf(rowName(row), money(v)))
            }
        }
        return out
    }

    /**
     * المحجوبون وسببُ حجبهم: خطواتُ الحجب والاستغراق وامتناعِ ذوي الأرحام من الشرح نفسه. وفي المناسخة يُسبق
     * حجبُ كلّ مسألةٍ بعنوانها («المسألة الأولى…» · «المسألة الثانية…») إن كان فيها محجوب.
     */
    fun hajbLines(r: FaraidReport): List<String> {
        if (r.munasakha == null) return r.steps.filter { it.textKey in HAJB_KEYS }.map { t(it.textKey, it.args) }
        val out = mutableListOf<String>()
        var header: Explained? = null
        for (x in r.steps) when {
            x.textKey in MUNASAKHA_HEADERS -> header = x
            x.textKey in HAJB_KEYS -> {
                header?.let { out += t(it.textKey, it.args) }
                header = null
                out += t(x.textKey, x.args)
            }
        }
        return out
    }

    fun stepLines(r: FaraidReport, lens: String): List<String> =
        lensSteps(lens, r.steps).mapIndexed { i, x -> num("${i + 1}. ") + t(x.textKey, x.args) }

    /** النصيبُ كسراً، و«لا شيء» لمن لم يأخذ (وسببُه في قسم المحجوبين أو في الخطوات). */
    fun shareText(row: ShareRow): String = if (row.share.isZero) t("faraid_r_nothing") else frac(row.share)

    fun shareLine(row: ShareRow): String {
        val parts = mutableListOf(shareText(row), pct(row.share))
        row.amount?.let { parts += money(it) }
        val head = "• " + rowName(row) + ": " + parts.joinToString(" · ")
        val siham = sihamText(row)?.let { "\n  $it" } ?: ""
        val each = row.perHead?.takeIf { row.count > 1 }?.let { "\n  " + t("faraid_r_per_head", listOf(money(it))) } ?: ""
        return head + siham + each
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

    fun causes(c: MunasakhaCompare): List<String> = c.causes.map { t("faraid_${it.substringAfter(':')}") }

    /** صفوفُ جدول المقارنة: الورثةُ (وبيتُ المال إن اختلف) وخلاياهم بترتيب `Madhhab.entries`. */
    fun compareRows(m: FaraidMatrix): List<CompareRow> =
        m.rows.map { row -> CompareRow(heirCount(row.heir, row.count), Madhhab.entries.map { cell(row.cells.getValue(it)) }, row.differs) } +
            listOfNotNull(CompareRow(t("faraid_r_bayt_al_mal"), Madhhab.entries.map { frac(m.baytAlMal.getValue(it)) }, true)
                .takeIf { m.baytAlMalDiffers })

    /** وفي المناسخة: صفوفُ الجامعة أشخاصاً، و«لا شيء» لمن لا شيء له في مذهبٍ (لا مناسخةَ عنده أو حُجب). */
    fun compareRows(c: MunasakhaCompare): List<CompareRow> {
        fun cell(x: MatrixCell): String {
            val share = x.share
            return when {
                share == null -> t("faraid_r_cell_unsupported")
                share.isZero -> t("faraid_r_nothing")
                else -> frac(share) + (x.amount?.let { "\n" + money(it) } ?: "")
            }
        }
        return c.rows.mapIndexed { i, sp -> CompareRow(specName(sp), Madhhab.entries.map { cell(c.cells[i].getValue(it)) }, c.differs[i]) } +
            listOfNotNull(c.bayt?.let { b -> CompareRow(t("faraid_r_bayt_al_mal"), Madhhab.entries.map { cell(b.getValue(it)) }, c.baytDiffers) })
    }

    /** ملاحظاتُ مقارنة المناسخة: المذاهبُ التي لا سهمَ فيها للميّت الثاني في الأولى. */
    fun compareNotes(c: MunasakhaCompare): List<String> = listOfNotNull(c.laSahm.takeIf { it.isNotEmpty() }?.let { ms ->
        t("faraid_r_m_compare_la_sahm", listOf(ms.joinToString(",") { "madhhab_${it.name.lowercase()}" }))
    })

    fun compareLines(rows: List<CompareRow>, causes: List<String>, notes: List<String> = emptyList()): List<String> {
        val out = rows.map { row ->
            "• " + row.name + ": " + Madhhab.entries.indices.joinToString(" · ") { j ->
                madhhab(Madhhab.entries[j]) + " " + row.cells[j].replace('\n', ' ')
            }
        }.toMutableList()
        out += notes
        causes.takeIf { it.isNotEmpty() }?.let { out += t("faraid_r_causes", listOf(it.joinToString(listSep))) }
        out += t("faraid_r_sources_pending")
        return out
    }

    fun matrixLines(m: FaraidMatrix): List<String> = compareLines(compareRows(m), causes(m))

    fun munasakhaCompareLines(c: MunasakhaCompare): List<String> = compareLines(compareRows(c), causes(c), compareNotes(c))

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
            .joinToString(listSep) { (h, n) -> heirCount(h, n) }))).append('\n')
        munasakhaLine(r)?.let { b.append(it).append('\n') }
        laSahmLine(r)?.let { b.append(it).append('\n') }
        if (r.unsupported != null) b.append('\n').append(t(r.unsupported, r.unsupportedArgs)).append('\n')
        section(t("faraid_r_shares"), r.rows.map(::shareLine).let { if (it.isEmpty()) it else it + t("faraid_r_percent_note") })
        section(baseTitle(r), baseLines(r))
        section(t("faraid_r_tarika"), tarikaLines(r) + r.warnings.map(::t))
        section(t("faraid_r_hajb"), hajbLines(r))
        section(t("faraid_steps"), stepLines(r, lens))
        r.matrix?.let { section(t("faraid_r_compare"), listOf(t("faraid_r_compare_note")) + matrixLines(it)) }
        r.munasakha?.compare?.let { section(t("faraid_r_compare"), listOf(t("faraid_r_compare_note")) + munasakhaCompareLines(it)) }
        b.append('\n').append(t("not_fatwa")).append('\n')
        return b.toString()
    }

    /** «لا سهمَ للميّت الثاني في الأولى، فلا مناسخة» حين يكون كذلك. */
    fun laSahmLine(r: FaraidReport): String? =
        r.munasakha?.takeIf { it.laSahm }?.let { t("faraid_r_m_la_sahm", listOf(heirKeyOf(it.deceased))) }

    companion object {
        val HAJB_KEYS = setOf("faraid_step_hajb", "faraid_step_hajb_rahm", "faraid_step_rahm_la_yarith", "faraid_step_istighraq")

        /** عنوانا المسألتين في شرح المناسخة: يسبقان حجبَ كلٍّ منهما في قسم المحجوبين. */
        val MUNASAKHA_HEADERS = setOf("faraid_step_munasakha_ula", "faraid_step_munasakha_thaniya")
    }
}

/** صفٌّ في جدول المقارنة: اسمُه، وخلاياه بترتيب `Madhhab.entries`، وهل اختلف بين المذاهب. */
data class CompareRow(val name: String, val cells: List<String>, val differs: Boolean)
