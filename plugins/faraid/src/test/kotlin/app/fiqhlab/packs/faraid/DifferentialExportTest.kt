package app.fiqhlab.packs.faraid

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * MW.4 (P-015 A5): يُصدِّر ناتجَ هذا الحلّال على **المسائل المولَّدة بالبذرة** (`qa/fixtures/faraid_diff/problems.jsonl`)
 * ومسائلِ المجموعة الذهبية غيرِ مجهولة الحال، بلا مذهب وبالمذاهب الأربعة، إلى
 * `plugins/faraid/build/faraid_diff/kotlin.jsonl` — فيقارنه المصنعُ كسراً بكسر بالتنفيذ الثاني المستقلّ
 * (`factory/fiqhlab_factory/faraid_ref.py`) في `scripts/check.sh` (`faraid_diff compare`).
 *
 * ⛔ هذا الاختبارُ لا يحكم بصحّةٍ ولا خطأ: الحكمُ في المقارنة. وإنما يحرس أن كلَّ مسألةٍ صُدِّرت بصفٍّ،
 * وأن مجموعَ السهام = المصحّ فيما حُلّ.
 */
class DifferentialExportTest {

    private fun root(): File =
        generateSequence(File("").absoluteFile) { it.parentFile }.first { File(it, "settings.gradle.kts").exists() }

    private fun heirsOf(line: String, key: String = "heirs"): Map<Heir, Int> {
        val body = Regex("\"$key\"\\s*:\\s*\\{([^}]*)}").find(line)?.groupValues?.get(1) ?: return emptyMap()
        return Regex("\"([A-Z_]+)\"\\s*:\\s*(\\d+)").findAll(body)
            .associate { Heir.valueOf(it.groupValues[1]) to it.groupValues[2].toInt() }
    }

    private fun idOf(line: String): String = Regex("\"id\"\\s*:\\s*\"([^\"]+)\"").find(line)!!.groupValues[1]

    private fun esc(s: String) = s.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", " ")

    // ⛔ الجسمُ في دالّةٍ باسمٍ لاتينيّ: الدوالُّ المضمَّنة (`sortedBy`…) داخل دالّةٍ باسمٍ عربيّ تولّد أصنافاً
    //    بأسماءٍ عربيّة تسقط بـ`NoClassDefFoundError` حين لا يكون ترميزُ نظام الملفات UTF-8.
    @Test fun `تصدير ناتج الحلّال للمقارنة التفاضلية`() = export()

    private fun export() {
        val r = root()
        val problems = File(r, "qa/fixtures/faraid_diff/problems.jsonl").readLines().filter { it.isNotBlank() }
            .map { Triple(idOf(it), heirsOf(it), emptyMap<Heir, Int>()) } +
            File(r, "qa/fixtures/faraid_golden/cases.jsonl").readLines()
                .filter { it.isNotBlank() && !it.contains("\"majhul\"") }
                // `wasait`: عددُ المُدلى بهم لفروع ذوي الأرحام إن سُمّي (ويمرّره المقارِنُ إلى المرجع كذلك)
                .map { Triple(idOf(it), heirsOf(it), heirsOf(it, "wasait")) }
        assertTrue("المسائل المولَّدة ناقصة: ${problems.size}", problems.size >= 10_000)

        val out = File(r, "plugins/faraid/build/faraid_diff/kotlin.jsonl")
        out.parentFile.mkdirs()
        val madhahib = listOf<Madhhab?>(null) + Madhhab.entries
        var rows = 0
        val broken = mutableListOf<String>()
        out.bufferedWriter().use { w ->
            for ((id, heirs, wasait) in problems) for (m in madhahib) {
                val mj = m?.let { "\"${it.name}\"" } ?: "null"
                // المسألةُ نفسها في كل صفّ: فيكشف المقارِنُ ناتجاً قديماً لمسائلَ تغيّرت
                val hj = heirs.entries.sortedBy { it.key.name }.joinToString(",") { (h, k) -> "\"${h.name}\":$k" }
                val wj = if (wasait.isEmpty()) "" else
                    ",\"w\":{" + wasait.entries.sortedBy { it.key.name }.joinToString(",") { (h, k) -> "\"${h.name}\":$k" } + "}"
                val line = try {
                    val s = Faraid.solve(heirs, m, wasait)
                    when {
                        !s.solved -> "{\"id\":\"$id\",\"h\":{$hj}$wj,\"m\":$mj,\"u\":\"${s.unsupported}\"}"
                        else -> {
                            if (s.total() != s.corrected) broken += "$id/$m"
                            val shares = s.sharesPerHead.entries.joinToString(",") { (h, v) -> "\"${h.name}\":$v" }
                            val k = s.khilaf.joinToString(",") { "\"$it\"" }
                            "{\"id\":\"$id\",\"h\":{$hj}$wj,\"m\":$mj,\"u\":null,\"c\":${s.corrected},\"b\":${s.baytAlMal}," +
                                "\"s\":{$shares},\"k\":[$k]}"
                        }
                    }
                } catch (e: Exception) {
                    "{\"id\":\"$id\",\"h\":{$hj}$wj,\"m\":$mj,\"err\":\"${esc(e.toString())}\"}"
                }
                w.write(line)
                w.write("\n")
                rows++
            }
        }
        assertEquals(problems.size * madhahib.size, rows)
        assertEquals("مجموع السهام ≠ المصحّ: $broken", 0, broken.size)
    }

    /**
     * المناسخات (2026-10-27): لكلّ (مسألة × مذهب) من `qa/fixtures/faraid_diff/munasakhat.jsonl` حالُها — لم تُحلّ
     * الأولى (`u1`) · لا سهمَ للميّت الثاني فيها (`nosahm`) · لم تُحلّ الثانية (`u2`) — أو سهامُ الميّت والنسبةُ والوفقُ
     * والمضروبان والجامعةُ وسهمُ كلّ رأسٍ منها وبيتُ المال، وقسمةُ المال الصناعيّ بها (`Munasakhat.mal`)؛ ومعها
     * المسألتان بصورة صفّ المسألة الواحدة ليُصنَّف فرقُ إحداهما. ⛔ لا حكمَ هنا: الحكمُ في `faraid_diff compare`.
     */
    @Test fun `تصدير ناتج المناسخات للمقارنة التفاضلية`() = exportMunasakhat()

    private fun str(line: String, key: String): String = Regex("\"$key\"\\s*:\\s*\"([^\"]*)\"").find(line)!!.groupValues[1]

    private fun heirsJson(e: Map<Heir, *>): String = e.entries.sortedBy { it.key.name }.joinToString(",") { (h, k) -> "\"${h.name}\":$k" }

    private fun solJson(s: Solution, n: Int): String =
        "\"c$n\":${s.corrected},\"b$n\":${s.baytAlMal},\"s$n\":{${heirsJson(s.sharesPerHead)}}," +
            "\"k$n\":[${s.khilaf.joinToString(",") { "\"$it\"" }}]"

    private fun fracJson(m: Map<String, BigFraction>): String =
        m.entries.sortedBy { it.key }.joinToString(",") { (k, v) -> "\"$k\":\"$v\"" }

    private fun exportMunasakhat() {
        val r = root()
        val problems = File(r, "qa/fixtures/faraid_diff/munasakhat.jsonl").readLines().filter { it.isNotBlank() }
        assertTrue("المناسخات المولَّدة ناقصة: ${problems.size}", problems.size >= 1_000)
        val out = File(r, "plugins/faraid/build/faraid_diff/kotlin_munasakhat.jsonl")
        out.parentFile.mkdirs()
        val madhahib = listOf<Madhhab?>(null) + Madhhab.entries
        var rows = 0
        var solved = 0
        out.bufferedWriter().use { w ->
            for (line in problems) {
                val id = idOf(line)
                val first = heirsOf(line, "first")
                val second = heirsOf(line, "second")
                val deceased = Heir.valueOf(str(line, "deceased"))
                val pool = BigFraction.parse(str(line, "pool"))
                val held = BigFraction.parse(str(line, "held"))
                for (m in madhahib) {
                    val head = "{\"id\":\"$id\",\"m\":${m?.let { "\"${it.name}\"" } ?: "null"}," +
                        "\"h1\":{${heirsJson(first)}},\"d\":\"${deceased.name}\",\"h2\":{${heirsJson(second)}}"
                    val row = try {
                        val s1 = Faraid.solve(first, m)
                        when {
                            !s1.solved -> "$head,\"u1\":\"${s1.unsupported}\"}"
                            (s1.sharesPerHead[deceased] ?: 0L) == 0L -> "$head,\"nosahm\":true,${solJson(s1, 1)}}"
                            else -> {
                                val x = Munasakhat.solve(first, deceased, second, m)
                                if (!x.solved) "$head,\"u2\":\"${x.second.unsupported}\",${solJson(s1, 1)}}"
                                else {
                                    solved++
                                    // تركةٌ صناعيّةٌ محلولة: موروثُها `pool` وموقوفُها `held` — يُختبر بها `mal` وحده
                                    val tr = TarikaResult(Tarika(java.math.BigInteger.ONE), solution = x.first,
                                        heritable = pool, wasayaMawquf = listOf(held))
                                    val mal = Munasakhat.mal(x, tr)!!
                                    val malJson = if (mal.unsupported != null) "{\"u\":\"${mal.unsupported}\"}"
                                        else "{\"u\":null,\"p\":{${fracJson(mal.perHead)}},\"r\":{${fracJson(mal.refusedPerHead)}}}"
                                    "$head,${solJson(x.first, 1)},${solJson(x.second, 2)},\"siham\":${x.sihamMayyit}," +
                                        "\"nisba\":\"${x.nisba}\",\"wafq\":${x.wafq},\"fm\":${x.firstMult},\"sm\":${x.secondMult}," +
                                        "\"j\":${x.jamia},\"f\":{${heirsJson(x.firstShares)}},\"s\":{${heirsJson(x.secondShares)}}," +
                                        "\"b\":${x.baytAlMal},\"mal\":$malJson}"
                                }
                            }
                        }
                    } catch (e: Exception) {
                        "$head,\"err\":\"${esc(e.toString())}\"}"
                    }
                    w.write(row)
                    w.write("\n")
                    rows++
                }
            }
        }
        assertEquals(problems.size * madhahib.size, rows)
        assertTrue("المناسخاتُ المحلولة قليلة: $solved", solved > 1_000)
    }

    /**
     * ترتيبُ الحقوق قبل الإرث (D-227): لكلّ (تركة × مذهب) من `qa/fixtures/faraid_diff/tarika.jsonl` الامتناعُ
     * (`DAYN_BI_AYN`) أو المقضيُّ وغيرُ المقضيّ من التجهيز والدين والباقي والاستغراقُ ورموزُ الترتيب بترتيبها —
     * للوارث الواحد (ابن)، فالترتيبُ قبل الإرث لا يتعلّق بالورثة. ⛔ لا حكمَ هنا: الحكمُ في `faraid_diff compare`.
     */
    @Test fun `تصدير ترتيب الحقوق للمقارنة التفاضلية`() {
        val r = root()
        val problems = File(r, "qa/fixtures/faraid_diff/tarika.jsonl").readLines().filter { it.isNotBlank() }
        assertTrue("التركات المولَّدة ناقصة: ${problems.size}", problems.size >= 1_000)
        val out = File(r, "plugins/faraid/build/faraid_diff/kotlin_tarika.jsonl")
        out.parentFile.mkdirs()
        val madhahib = listOf<Madhhab?>(null) + Madhhab.entries
        val ordering = setOf(TarikaCode.DAYN_AL_AYN_QABLA_AL_TAJHIZ, TarikaCode.AL_TAJHIZ_QABLA_DAYN_AL_AYN, TarikaCode.TAJHIZ,
            TarikaCode.TAJHIZ_LA_YAKFI, TarikaCode.DAYN, TarikaCode.ISTIGHRAQ)
        var rows = 0
        var ordered = 0
        out.bufferedWriter().use { w ->
            for (line in problems) {
                val id = idOf(line)
                val big = { k: String -> java.math.BigInteger(str(line, k)) }
                val t = Tarika(big("gross"), funeral = big("funeral"), debts = big("debts"), securedDebts = big("secured"))
                for (m in madhahib) {
                    val head = "{\"id\":\"$id\",\"m\":${m?.let { "\"${it.name}\"" } ?: "null"},\"gross\":\"${t.gross}\"," +
                        "\"funeral\":\"${t.funeral}\",\"debts\":\"${t.debts}\",\"secured\":\"${t.securedDebts}\""
                    val row = try {
                        val x = TarikaSolver.solve(mapOf(Heir.SON to 1), t, m)
                        if (x.unsupported != null) "$head,\"u\":\"${x.unsupported}\"}"
                        else {
                            if (x.codes.any { it.startsWith("khilaf:") }) ordered++
                            "$head,\"u\":null,\"fp\":\"${x.funeralPaid}\",\"fu\":\"${x.funeralUnpaid}\",\"dp\":\"${x.debtsPaid}\"," +
                                "\"du\":\"${x.debtsUnpaid}\",\"q\":\"${x.baqi}\",\"i\":${x.istighraq}," +
                                "\"k\":[${x.codes.filter { it in ordering }.joinToString(",") { "\"$it\"" }}]}"
                        }
                    } catch (e: Exception) {
                        "$head,\"err\":\"${esc(e.toString())}\"}"
                    }
                    w.write(row)
                    w.write("\n")
                    rows++
                }
            }
        }
        assertEquals(problems.size * madhahib.size, rows)
        assertTrue("لم يُرتَّب تزاحمٌ بالمذهب: $ordered", ordered > 1_000)
    }
}
