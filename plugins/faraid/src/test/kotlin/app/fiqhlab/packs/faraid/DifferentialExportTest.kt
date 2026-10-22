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
}
