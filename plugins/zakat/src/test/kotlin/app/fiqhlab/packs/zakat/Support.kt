package app.fiqhlab.packs.zakat

import java.io.File

/** أدواتٌ مشتركةٌ للاختبارات. */
internal object T {
    fun root(): File =
        generateSequence(File("").absoluteFile) { it.parentFile }.first { File(it, "settings.gradle.kts").exists() }

    fun k(s: String) = Kasr.parse(s)

    /** مبلغٌ واحدٌ قائمةً (بعملة التقرير ما لم تُسمَّ عملة). */
    fun m(s: String, umla: String? = null) = listOf(Mablagh(k(s), umla))

    fun gold(w: String, qirat: Int = 24, wahda: WahdaWazn = WahdaWazn.GRAM) = Qita.qirat(k(w), qirat, wahda)
    fun silver(w: String, permille: Int = 1000, wahda: WahdaWazn = WahdaWazn.GRAM) = Qita.permille(k(w), permille, wahda)

    /** وزنا المثقال والدرهم الشائعان (85غ و595غ) — وجهان غيرُ مربوطين يُسمَّيان صراحةً في الاختبار. */
    val AWZAN = arrayOf(Awjuh.MITHQAL_GRAMS.key to "G4_25", Awjuh.DIRHAM_GRAMS.key to "G2_975")

    /** حلٌّ بقيم أوجهٍ صريحة وإذنٍ بغير المربوط (للاختبار وحده). */
    fun solve(input: ZakatInput, vararg awjuh: Pair<String, String>, madhhab: Madhhab? = null): ZakatResult =
        Zakat.solve(input, Ikhtiyar(madhhab, awjuh.toMap(), allowUnbound = true))

    /** كـ`solve` ومعه وزنا المثقال والدرهم الشائعان. */
    fun solveW(input: ZakatInput, vararg awjuh: Pair<String, String>, madhhab: Madhhab? = null): ZakatResult =
        solve(input, *AWZAN, *awjuh, madhhab = madhhab)

    fun wajib(vararg p: Pair<Naw, String>) = listOf(p.map { Wajib(it.first, k(it.second)) })
}
