package app.fiqhlab.packs.zakat

import java.io.File

/** أدواتٌ مشتركةٌ للاختبارات. */
internal object T {
    fun root(): File =
        generateSequence(File("").absoluteFile) { it.parentFile }.first { File(it, "settings.gradle.kts").exists() }

    fun k(s: String) = Kasr.parse(s)

    /** حلٌّ بقيم أوجهٍ صريحة وإذنٍ بغير المربوط (للاختبار وحده). */
    fun solve(input: ZakatInput, vararg awjuh: Pair<String, String>, madhhab: Madhhab? = null): ZakatResult =
        Zakat.solve(input, Ikhtiyar(madhhab, awjuh.toMap(), allowUnbound = true))

    fun wajib(vararg p: Pair<Naw, String>) = listOf(p.map { Wajib(it.first, k(it.second)) })
}
