package app.fiqhlab.packs.faraid

/**
 * موانعُ الإرث والغرقى والهدمى (MW.2 · P-015 · D-144): **ما يُحسب منها بأمانٍ يُحسب، وما سواه يُعلن.**
 *
 * الممنوعُ (المحروم) **كالمعدوم**: لا يرث ولا يحجب أحداً — حرماناً ولا نقصاناً — عند الأربعة
 * (وخالف ابنُ مسعودٍ في حجب النقصان، وليس بقولٍ لمذهبٍ من الأربعة). فيُحذف من التركة ثم تُحلّ بـ`Faraid.solve`.
 *
 * - **القتلُ العمدُ العدوانُ من مكلَّف:** لا يرث القاتلُ بالإجماع (الحديث «ليس للقاتل شيء») ⇐ يُحسب بلا مذهب.
 * - **القتلُ الخطأ:** يمنع عند الحنفية والشافعية والحنابلة؛ ويرث عند مالكٍ من المال لا من الدية ⇐ بمذهبٍ
 *   غيرِ مالكيٍّ يُحسب برمز `khilaf:al_qatil_khataan_la_yarith`، وبلا مذهبٍ أو عند المالكية يُعلن
 *   `Unsupported.QATL_KHATA` (الديةُ لا تُفصل عن التركة هنا).
 * - **اختلافُ الدين** (ومنه الردّة): لا يرث المسلمُ الكافرَ ولا الكافرُ المسلمَ عند الأربعة ⇐ يُحسب بلا مذهب.
 *   ⛔ ويُفترض أنّ المانعَ **قائمٌ عند القسمة**: إسلامُ الوارث قبل القسمة يُورّثه عند الحنابلة (المغني) — وتلك
 *   مسألةٌ أخرى لا يدخلها هذا الرمز. وتوارثُ غير المسلمين بينهم خارجَ النطاق.
 * - **الرقُّ الكامل:** لا يرث القِنُّ بالإجماع ⇐ يُحسب. و**المبعَّض** يُعلن `Unsupported.MUBAAD`.
 * - **الغرقى والهدمى** ومن جُهل أسبقُهم: لا توارثَ بينهم عند الحنفية والمالكية والشافعية، فمالُ كلٍّ لورثته
 *   الأحياء ⇐ يُحسب برمز `khilaf:la_tawaruth_bayn_al_gharqa`؛ وعند الحنابلة يتوارثون من تلاد المال، وبلا
 *   مذهبٍ ⇐ يُعلن `Unsupported.GHARQA_WA_HADMA`.
 */
enum class Sabab { QATL_AMD, QATL_KHATA, IKHTILAF_DIN, RIQQ, MUBAAD, MAWT_MAAN }

/** وارثٌ من التركة قام به مانع: صنفُه، والسبب، وعددُ مَن قام به من ذلك الصنف. */
data class Mani(val heir: Heir, val sabab: Sabab, val count: Int = 1)

/** رموزُ خطوات الموانع (L0 لا نصوص، INV-11). */
object ManiCode {
    const val QATL_AMD = "mani:qatl_amd"                 // حُرم القاتلُ عمداً (إجماع)
    const val QATL_KHATA = "mani:qatl_khata"             // حُرم القاتلُ خطأً (بمذهبٍ يمنعه)
    const val IKHTILAF_DIN = "mani:ikhtilaf_al_din"      // حُرم المخالفُ في الدين (الأربعة)
    const val RIQQ = "mani:riqq"                         // حُرم الرقيقُ الكامل (إجماع)
    const val MAWT_MAAN = "mani:mawt_maan"               // حُذف مَن مات معه وجُهل الأسبق (بمذهبٍ لا يورّثهم)

    /** مواضعُ الخلاف المحسومة بالمذهب هنا — تدخل `Solution.khilaf` وتُحال إلى دعواها. */
    const val QATIL_KHATA_LA_YARITH = "khilaf:al_qatil_khataan_la_yarith"   // الحنفية والشافعية والحنابلة
    const val LA_TAWARUTH_GHARQA = "khilaf:la_tawaruth_bayn_al_gharqa"     // الحنفية والمالكية والشافعية
}

/** الحلّ بعد الموانع: `solution` من `Faraid.solve` على مَن بقي، و`mamnu` مَن حُذف وبأيّ رمز. */
data class MawaniResult(
    val solution: Solution,
    val mamnu: List<Pair<Mani, String>> = emptyList(),
) {
    val solved get() = solution.solved
    val unsupported get() = solution.unsupported
}

object Mawani {

    fun solve(estate: Estate, mawani: List<Mani>, madhhab: Madhhab? = null): MawaniResult {
        for (m in mawani) {
            require(m.count > 0) { "عددُ الممنوعين صفر: $m" }
            require(m.count <= (estate[m.heir] ?: 0)) { "الممنوعُ ليس في التركة بهذا العدد: $m" }
        }
        require(mawani.groupBy { it.heir }.all { (h, ms) -> ms.sumOf { it.count } <= (estate[h] ?: 0) }) {
            "مجموعُ الممنوعين من صنفٍ أكثرُ من عدده"
        }
        val khilaf = mutableListOf<String>()
        val mamnu = mutableListOf<Pair<Mani, String>>()
        // ما لا يُحسم يُعلن أولاً — ولا يُقسَم شيءٌ «مؤقّتاً» بلا حكمه
        for (m in mawani) {
            val code = when (m.sabab) {
                Sabab.QATL_AMD -> ManiCode.QATL_AMD
                Sabab.IKHTILAF_DIN -> ManiCode.IKHTILAF_DIN
                Sabab.RIQQ -> ManiCode.RIQQ
                Sabab.MUBAAD -> return out(Unsupported.MUBAAD, madhhab)
                Sabab.QATL_KHATA -> when (madhhab) {
                    null, Madhhab.MALIKI -> return out(Unsupported.QATL_KHATA, madhhab)
                    else -> ManiCode.QATL_KHATA.also { khilaf += ManiCode.QATIL_KHATA_LA_YARITH }
                }
                Sabab.MAWT_MAAN -> when (madhhab) {
                    null, Madhhab.HANBALI -> return out(Unsupported.GHARQA_WA_HADMA, madhhab)
                    else -> ManiCode.MAWT_MAAN.also { khilaf += ManiCode.LA_TAWARUTH_GHARQA }
                }
            }
            mamnu += m to code
        }
        val rest = estate.toMutableMap()
        for (m in mawani) rest[m.heir] = (rest[m.heir] ?: 0) - m.count
        val s = Faraid.solve(rest.filterValues { it > 0 }, madhhab)
        val merged = (s.khilaf + khilaf).distinct()
        return MawaniResult(if (s.solved) s.copy(khilaf = merged) else s, mamnu)
    }

    private fun out(u: Unsupported, madhhab: Madhhab?) =
        MawaniResult(Solution(unsupported = u, madhhab = madhhab))
}

/**
 * المناسخاتُ المتعدّدة (MW.2): ميّتٌ واحدٌ قبل القسمة يُحسب بـ`Munasakhat.solve`؛ وأكثرُ من ميّتٍ
 * (مناسخاتٌ متتابعةٌ أو متوازية) يُعلن `Unsupported.MUNASAKHAT_MUTAADDIDA` — لا تُجمع جوامعُها بالتقريب.
 */
data class MunasakhaChain(val single: Munasakha? = null, val unsupported: Unsupported? = null) {
    val solved get() = unsupported == null && single?.solved == true
}

object MunasakhatMutaaddida {
    fun solve(first: Estate, deaths: List<Pair<Heir, Estate>>, madhhab: Madhhab? = null): MunasakhaChain {
        require(deaths.isNotEmpty()) { "لا مناسخة بلا ميّتٍ ثانٍ" }
        if (deaths.size > 1) return MunasakhaChain(unsupported = Unsupported.MUNASAKHAT_MUTAADDIDA)
        val (h, e) = deaths.single()
        val m = Munasakhat.solve(first, h, e, madhhab)
        return MunasakhaChain(m, m.second.unsupported ?: m.first.unsupported)
    }
}
