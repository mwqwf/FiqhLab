package app.fiqhlab

import app.fiqhlab.packs.faraid.Estate
import app.fiqhlab.packs.faraid.Faraid
import app.fiqhlab.packs.faraid.FaraidMatrix
import app.fiqhlab.packs.faraid.Heir
import app.fiqhlab.packs.faraid.Jiha
import app.fiqhlab.packs.faraid.KhilafMap
import app.fiqhlab.packs.faraid.Madhhab
import app.fiqhlab.packs.faraid.Mani
import app.fiqhlab.packs.faraid.ManiCode
import app.fiqhlab.packs.faraid.Mawani
import app.fiqhlab.packs.faraid.Sabab
import app.fiqhlab.packs.faraid.WasfAskCode
import app.fiqhlab.packs.faraid.WasfConfirmed
import app.fiqhlab.packs.faraid.WasfDraft
import app.fiqhlab.packs.faraid.WasfSex
import app.fiqhlab.packs.faraid.solveAll

/*
 * MW.7 · معالجُ حساب المواريث (P-015 · D-144 (٥)) — المنطقُ قيماً خالصةً بلا واجهة، يُختبر على JVM.
 *
 * أربعُ خطوات: التركةُ ← الورثةُ ← الموانعُ ← التأكيد، وكلُّ خطوةٍ لا تُجاوَز بخطأ. ⛔ **لا حسابَ قبل التأكيد:**
 * `mirathResult` لا تُستدعى إلا من زرّ «احسب» في خطوة التأكيد، والوصفُ الحرّ لا يصل الحلّالَ إلا عبر
 * `WasfConfirmed.confirm` ثم النموذج ثم التأكيد. والحسابُ كلُّه من المحرّك القائم (`buildReport` · `Mawani` ·
 * `solveAll`) بلا حسابٍ ثانٍ، ولا نصَّ هنا: كلُّ ما يُقال مفتاحٌ ووسائطه (INV-11).
 */

/** خطواتُ المعالج بترتيبها. */
enum class MirathStep { TARIKA, WARATHA, MAWANI, TAAKID }

/** مانعٌ كما يُدخل: صنفُ الوارث وسببُه وعددُ مَن قام به منهم. */
data class ManiInput(val heir: Heir, val sabab: Sabab, val count: Int = 1)

/** أسبابُ المنع بترتيب العرض (الأشيعُ أوّلاً). */
val MANI_CHOICES = listOf(Sabab.QATL_AMD, Sabab.QATL_KHATA, Sabab.IKHTILAF_DIN, Sabab.RIQQ, Sabab.MUBAAD, Sabab.MAWT_MAAN)

fun sababKey(s: Sabab) = "faraid_mw_sabab_${s.name.lowercase()}"

/** مدخلاتُ المعالج كلُّها قيماً خالصة. `mawaniAsked`: لم يُجب (`null`) · لا مانع · في الورثة مانع. */
data class MirathInput(
    val counts: Map<Heir, Int> = emptyMap(),
    val madhhab: Madhhab? = null,
    val jiha: Jiha = Jiha.WALAD,
    val mafqud: Heir = Heir.SON,
    val raja: Boolean? = null,
    val gross: String = "",
    val funeral: String = "",
    val debts: String = "",
    val wasaya: List<WasiyyaInput> = emptyList(),
    val mawaniAsked: Boolean? = null,
    val mawani: List<ManiInput> = emptyList(),
) {
    /** مدخلاتُ الحاسبة القائمة (بلا مناسخةٍ ولا دينٍ بالعين: هما في الحاسبة المتقدّمة، INV-10). */
    fun calcInput(): CalcInput = CalcInput(counts, madhhab, jiha, mafqud, raja, gross, funeral, debts, wasaya)

    val estate: Estate get() = calcInput().estate

    /** الموانعُ النافذة: بعد «نعم» وحدها، ولمن بقي في التركة. */
    val activeMawani: List<ManiInput>
        get() = if (mawaniAsked != true) emptyList() else mawani.filter { it.count > 0 && (estate[it.heir] ?: 0) > 0 }
}

/** أخطاءُ الخطوة: ما يمنع الانتقال منها، بمفاتيحه (`fields` لحقول المبالغ، و`msgs` لغيرها). */
data class StepCheck(val fields: Map<String, String> = emptyMap(), val msgs: List<Msg> = emptyList()) {
    val ok get() = fields.isEmpty() && msgs.isEmpty()
}

fun stepCheck(step: MirathStep, input: MirathInput): StepCheck {
    val checked = check(input.calcInput())
    return when (step) {
        MirathStep.TARIKA -> StepCheck(fields = checked.fieldErrors)
        MirathStep.WARATHA -> StepCheck(msgs = checked.heirErrors)
        MirathStep.MAWANI -> StepCheck(msgs = mawaniErrors(input, checked))
        // التأكيدُ لا يُجاوَز إلا والخطواتُ الثلاثُ قبله سليمة
        MirathStep.TAAKID -> MirathStep.entries.filter { it != MirathStep.TAAKID }.map { stepCheck(it, input) }
            .let { cs -> StepCheck(cs.flatMap { it.fields.entries }.associate { it.key to it.value }, cs.flatMap { it.msgs }) }
    }
}

private fun mawaniErrors(input: MirathInput, checked: Checked): List<Msg> {
    val out = mutableListOf<Msg>()
    val asked = input.mawaniAsked ?: return listOf(Msg("faraid_mw_err_mawani_answer"))
    if (!asked) return out
    val active = input.activeMawani
    if (active.isEmpty()) return listOf(Msg("faraid_mw_err_mawani_none"))
    // التقديرُ والموانعُ معاً لا يُحسبان هنا بعدُ: يُقال ولا يُقرَّب
    if (checked.majhul != null || input.estate.keys.any { it in MAJHUL_HEIRS }) out += Msg("faraid_mw_err_mani_majhul")
    active.groupBy { it.heir }.forEach { (h, ms) ->
        val n = input.estate[h] ?: 0
        if (ms.sumOf { it.count } > n) out += Msg("faraid_mw_err_mani_count", listOf("faraid_heir_${h.name.lowercase()}", n.toString()))
    }
    // الوصيّةُ لوارثٍ ممنوع: موضعٌ آخرُ لا يحسبه المعالج — يُقال بعينه ولا يُعامَل الممنوعُ أجنبيّاً بصمت
    val barred = active.map { it.heir }.toSet()
    input.wasaya.mapNotNull { it.to }.filter { it in barred }.distinct().forEach {
        out += Msg("faraid_mw_err_wasiyya_mamnu", listOf("faraid_heir_${it.name.lowercase()}"))
    }
    return out
}

/**
 * النتيجةُ بعد التأكيد: التقريرُ على المذهب المختار (بعد حذف الممنوعين)، أو مفتاحُ امتناعه بمانعٍ؛ ومَن حُذف
 * وبأيّ رمز؛ ورموزُ خلاف الموانع التي حسمها المذهب؛ والمصفوفةُ الرباعيّة (تُعرض في Pro، D-144 (٦)).
 */
data class MirathResult(
    val input: MirathInput,
    val report: FaraidReport?,
    val maniUnsupported: String? = null,
    val mamnu: List<Pair<Mani, String>> = emptyList(),
    val maniKhilaf: List<String> = emptyList(),
    val matrix: FaraidMatrix? = null,
)

/** يحسب بعد التأكيد وحده؛ ويرفض مدخلاً لم تسلم خطواتُه (لا يبلغه زرٌّ معطَّل). */
fun mirathResult(input: MirathInput, khilafMap: KhilafMap = KhilafMap.EMPTY): MirathResult {
    require(stepCheck(MirathStep.TAAKID, input).ok) { "مدخلاتٌ لم تُؤكَّد سليمة" }
    val ci = input.calcInput()
    val checked = check(ci)
    val estate = ci.estate
    // المجهولُ (حملٌ أو مفقودٌ أو خنثى) بالتقدير كما في الحاسبة؛ ولا مصفوفةَ له (لا يُحلّ بالأربعة هنا)
    if (checked.majhul != null) return MirathResult(input, buildReport(ci, checked))
    val mawani = input.activeMawani.map { Mani(it.heir, it.sabab, it.count) }
    val matrix = Faraid.solveAll(estate, checked.tarika, khilafMap, mawani)
    if (mawani.isEmpty()) return MirathResult(input, buildReport(ci, checked), matrix = matrix)

    val m = Mawani.solve(estate, mawani, input.madhhab)
    val khilaf = m.solution.khilaf.filter { it == ManiCode.QATIL_KHATA_LA_YARITH || it == ManiCode.LA_TAWARUTH_GHARQA }
    // امتنع الحسابُ بمانعٍ (القاتلُ خطأً عند المالكيّة أو بلا مذهب، والمبعَّض، والغرقى…): يُعلن ولا يُقسم شيء
    if (m.mamnu.isEmpty() && !m.solved) {
        return MirathResult(input, null, "faraid_step_unsupported_${m.unsupported!!.name.lowercase()}", matrix = matrix)
    }
    val left = estate.toMutableMap()
    m.mamnu.forEach { (mani, _) -> left[mani.heir] = (left[mani.heir] ?: 0) - mani.count }
    val rest = left.filterValues { it > 0 }
    if (rest.isEmpty()) return MirathResult(input, null, "faraid_step_unsupported_no_heirs", m.mamnu, khilaf, matrix)
    val ci2 = ci.copy(counts = rest)
    return MirathResult(input, buildReport(ci2, check(ci2)), null, m.mamnu, khilaf, matrix)
}

// ── الوصفُ الحرّ (MW.6 ⇐ MW.7): يملأ النموذج ويسأل عند الغموض، ولا يحسب ──────────────────────────────

/** مفتاحُ نصّ سؤال التوضيح. */
fun askKey(code: WasfAskCode) = "faraid_mw_ask_${code.name.lowercase()}"

/** هل أُجيب كلُّ سؤال؟ (وجنسُ المتوفّى إن سُئل عنه). */
fun wasfReady(draft: WasfDraft, answers: Map<Int, Map<Heir, Int>>, deceased: WasfSex?): Boolean =
    draft.asks.indices.all { it in answers } &&
        (draft.asks.none { it.code == WasfAskCode.DECEASED_SEX } || deceased != null)

/** ما يُملأ به النموذج من الوصف المؤكَّد: الورثةُ والمبالغُ (نصّاً كما تُكتب في حقولها)، وملاحظاتٌ تُعرض. */
data class WasfFill(
    val counts: Map<Heir, Int>,
    val gross: String? = null,
    val funeral: String? = null,
    val debts: String? = null,
    val wasiyya: String? = null,
    val notes: List<Msg> = emptyList(),
)

/**
 * يؤكّد المسودّةَ بأجوبتها (`WasfConfirmed.confirm` وحده يُخرج الورثة) ويُرجع ما يُملأ به النموذج، أو رسالةَ
 * امتناعه (أسئلةٌ بلا جواب، أو ورثةٌ لا يجتمعون). ⛔ لا يحسب: الحسابُ بعد مراجعة النموذج وتأكيده.
 */
fun wasfFill(draft: WasfDraft, answers: Map<Int, Map<Heir, Int>>, deceased: WasfSex?): Pair<WasfFill?, Msg?> {
    if (!wasfReady(draft, answers, deceased)) return null to Msg("faraid_mw_wasf_err_unanswered")
    val confirmed = runCatching { WasfConfirmed.confirm(draft, answers, deceased ?: draft.deceased) }.getOrElse {
        return null to Msg("faraid_mw_wasf_err_impossible")
    }
    val notes = listOfNotNull(
        draft.bequestShare?.let { (n, d) -> Msg("faraid_mw_wasf_note_share", listOf("$n/$d")) },
    )
    return WasfFill(
        counts = confirmed.estate,
        gross = draft.estate?.units?.toString(),
        funeral = draft.funeral?.units?.toString(),
        debts = draft.debt?.units?.toString(),
        wasiyya = draft.bequest?.units?.toString(),
        notes = notes,
    ) to null
}
