package app.fiqhlab.packs.zakat

import app.fiqhlab.engine.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.util.zip.CRC32

/**
 * يُصدِّر ناتجَ هذا المحرّك على **المسائل المولَّدة بالبذرة** (`qa/fixtures/zakat_diff/problems.jsonl`) بكلّ
 * تهيئة، وعلى المجموعة الذهبيّة بتهيئتها، إلى `plugins/zakat/build/zakat_diff/kotlin.jsonl` — فيقارنه المصنعُ
 * كسراً بكسر بالتنفيذ الثاني المستقلّ (`factory/fiqhlab_factory/zakat_diff.py`) في `scripts/check.sh`.
 *
 * ⛔ هذا الاختبارُ لا يحكم بصحّةٍ ولا خطأ: الحكمُ في المقارنة. وإنما يحرس أنّ كلَّ مسألةٍ صُدِّرت بصفٍّ لكلّ
 * تهيئة، وأنّ المسألةَ نفسَها مبصومةٌ في صفّها (`crc`) فيكشف المقارِنُ ناتجاً قديماً.
 */
class DifferentialExportTest {

    /** التهيئاتُ نفسُها في `zakat_diff.CFGS`: «-» بلا مذهب · المذهب · «x» مذهبُ المسألة وأوجهُها؛ و«*» إذنٌ بغير المربوط. */
    private val cfgs = listOf("-", "-*") + Madhhab.entries.flatMap { listOf(it.name, it.name + "*") } + listOf("x", "x*")

    private fun crc(line: String) = CRC32().apply { update(line.toByteArray(Charsets.UTF_8)) }.value

    @Suppress("UNCHECKED_CAST")
    private fun ikhtiyar(cfg: String, p: Map<String, Any?>): Ikhtiyar {
        val allow = cfg.endsWith("*")
        return when (val base = cfg.trimEnd('*')) {
            "-" -> Ikhtiyar(allowUnbound = allow)
            "x", "g" -> Ikhtiyar((p["madhhab"] as String?)?.let { Madhhab.valueOf(it) }, ZakatData.awjuh(p["awjuh"]), allow)
            else -> Ikhtiyar(Madhhab.valueOf(base), allowUnbound = allow)
        }
    }

    private fun esc(s: String) = s.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", " ")

    // ⛔ الجسمُ في دالّةٍ باسمٍ لاتينيّ: الدوالُّ المضمَّنة داخل دالّةٍ باسمٍ عربيّ تولّد أصنافاً بأسماءٍ عربيّة
    //    تسقط بـ`NoClassDefFoundError` حين لا يكون ترميزُ نظام الملفات UTF-8 (كما في المواريث).
    @Test fun `تصدير ناتج المحرك للمقارنة التفاضلية`() = export()

    @Suppress("UNCHECKED_CAST")
    private fun export() {
        val r = T.root()
        val jobs = mutableListOf<Triple<String, String, Pair<String, Map<String, Any?>>>>()   // (المعرّف، التهيئة، (السطر، المسألة))
        val problems = File(r, "qa/fixtures/zakat_diff/problems.jsonl").readLines().filter { it.isNotBlank() }
        assertTrue("المسائل المولَّدة ناقصة: ${problems.size}", problems.size >= 3000)
        for (line in problems) {
            val p = Json.parse(line) as Map<String, Any?>
            for (c in cfgs) jobs += Triple(p["id"] as String, c, line to p)
        }
        for (line in File(r, "qa/fixtures/zakat_golden/cases.jsonl").readLines().filter { it.isNotBlank() }) {
            val c = Json.parse(line) as Map<String, Any?>
            val p = (c["in"] as Map<String, Any?>) + mapOf("madhhab" to c["madhhab"], "awjuh" to c["awjuh"])
            jobs += Triple(c["id"] as String, if (c["allow_unbound"] == true) "g*" else "g", line to p)
        }
        val out = File(r, "plugins/zakat/build/zakat_diff/kotlin.jsonl")
        out.parentFile.mkdirs()
        var rows = 0
        out.bufferedWriter().use { w ->
            for ((id, cfg, lp) in jobs) {
                val (line, p) = lp
                val head = "{\"id\":\"$id\",\"cfg\":\"$cfg\",\"crc\":${crc(line)},"
                val body = try {
                    ZakatData.row(Zakat.solve(ZakatData.input(p), ikhtiyar(cfg, p))).removePrefix("{")
                } catch (e: Exception) {
                    "\"err\":\"${esc(e.toString())}\"}"
                }
                w.write(head + body)
                w.write("\n")
                rows++
            }
        }
        assertEquals(jobs.size, rows)
        // قائمةُ العملات من المنصّة: يقارنها المصنعُ بجدوله الثابت (`iso4217.py`)
        File(r, "plugins/zakat/build/zakat_diff/umlat.jsonl").writeText(
            Umlat.all().joinToString("") { "{\"c\":\"${it.code}\",\"d\":${it.digits}}\n" })
    }
}
