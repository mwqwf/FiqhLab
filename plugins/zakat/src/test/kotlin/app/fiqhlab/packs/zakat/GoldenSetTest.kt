package app.fiqhlab.packs.zakat

import app.fiqhlab.engine.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * المجموعةُ الذهبيّة للزكاة: حالاتٌ معروفةُ الجواب، **بياناتٌ خارج الشيفرة** في
 * `qa/fixtures/zakat_golden/cases.jsonl` — جداولُ الإبل والبقر والغنم كلُّها عند حدودها، والنصابُ عند حدّه
 * وتحته بحبّة، والزروعُ بالسقيين، وأوجهُ الخلاف بقيمها الصريحة (لا بنسبتها إلى مذهب: النسبةُ غيرُ مربوطة).
 *
 * والتنفيذُ الثاني في المصنع يمرّ عليها كذلك (`factory/tests/test_zakat_diff.py`)، والمقارنةُ التفاضليّة
 * تعيد حلَّها هناك فلا يكفي أن يطابقها أحدُ التنفيذين وحده.
 */
class GoldenSetTest {

    @Suppress("UNCHECKED_CAST")
    private fun cases(): List<Map<String, Any?>> = File(T.root(), "qa/fixtures/zakat_golden/cases.jsonl")
        .readLines().filter { it.isNotBlank() }.map { Json.parse(it) as Map<String, Any?> }

    @Suppress("UNCHECKED_CAST")
    private fun khiyarat(v: Any?): List<List<Pair<String, Kasr>>> = (v as List<Any?>).map { alt ->
        (alt as List<Any?>).map { (it as List<Any?>).let { p -> (p[0] as String) to Kasr.parse(p[1] as String) } }.sortedBy { it.first }
    }.sortedBy { it.toString() }

    @Test fun `المجموعة الذهبية كلها تمر`() = golden()

    @Suppress("UNCHECKED_CAST")
    private fun golden() {
        val all = cases()
        assertTrue("المجموعة صغيرة: ${all.size}", all.size >= 100)
        val failures = mutableListOf<String>()
        for (c in all) {
            val id = c["id"] as String
            val ikh = Ikhtiyar(
                (c["madhhab"] as String?)?.let { Madhhab.valueOf(it) },
                ZakatData.awjuh(c["awjuh"]),
                c["allow_unbound"] == true,
            )
            val r = Zakat.solve(ZakatData.input(c["in"] as Map<String, Any?>), ikh)
            for ((key, want) in c["expect"] as Map<String, Map<String, Any?>>) {
                val got = r[key]
                if (got == null) { failures += "$id: لا صنف $key"; continue }
                want["h"]?.let { if (got.hal.name != it) failures += "$id $key: الحال ${got.hal} ≠ $it" }
                if ("n" in want && got.nisab != want["n"]) failures += "$id $key: النصاب ${got.nisab} ≠ ${want["n"]}"
                want["k"]?.let {
                    val g = got.khiyarat.map { alt -> alt.map { w -> w.naw.name to w.qadr }.sortedBy { p -> p.first } }.sortedBy { a -> a.toString() }
                    if (g != khiyarat(it)) failures += "$id $key: الواجب $g ≠ ${khiyarat(it)}"
                }
                if ("v" in want) {
                    val w = (want["v"] as String?)?.let(Kasr::parse)
                    if (got.qima != w) failures += "$id $key: القيمة ${got.qima} ≠ $w"
                }
                if ("vr" in want && got.qimaMuqarraba != want["vr"]) failures += "$id $key: المقرَّبة ${got.qimaMuqarraba} ≠ ${want["vr"]}"
                (want["sa"] as List<String>?)?.let { sa ->
                    if (got.sababArgs.map(Kasr::parse) != sa.map(Kasr::parse)) failures += "$id $key: وسائط السبب ${got.sababArgs} ≠ $sa"
                }
                want["m"]?.let { if (got.mawqufBi != it) failures += "$id $key: الوجه الموقوف ${got.mawqufBi} ≠ $it" }
                want["x"]?.let { if (got.missing.sorted() != (it as List<String>).sorted()) failures += "$id $key: النواقص ${got.missing} ≠ $it" }
            }
            (c["total"] as String?)?.let { if (r.majmuNaqdan != Kasr.parse(it)) failures += "$id: المجموع ${r.majmuNaqdan} ≠ $it" }
            (c["total_r"] as String?)?.let { if (r.majmuMuqarrab != it) failures += "$id: المجموعُ المقرَّب ${r.majmuMuqarrab} ≠ $it" }
        }
        assertEquals("إخفاقات المجموعة الذهبية:\n" + failures.joinToString("\n"), 0, failures.size)
    }

    /** الحدودُ التي سمّاها التكليف كلُّها حاضرة: لا يُحذف حدٌّ صامتاً. */
    @Test fun `حدود الجداول كلها في المجموعة`() = edges()

    @Suppress("UNCHECKED_CAST")
    private fun edges() {
        val counts = mutableMapOf<String, MutableSet<Int>>()
        for (c in cases()) {
            val inp = c["in"] as Map<String, Any?>
            for (k in listOf("ibil", "baqar", "ghanam")) (inp[k] as? List<Any?>)?.let { counts.getOrPut(k) { mutableSetOf() } += (it[0] as Long).toInt() }
        }
        val need = mapOf(
            "ibil" to listOf(4, 5, 9, 10, 14, 15, 19, 20, 24, 25, 35, 36, 45, 46, 60, 61, 75, 76, 90, 91, 120, 121, 129, 130, 140, 150, 200),
            "baqar" to listOf(29, 30, 39, 40, 41, 59, 60, 69, 70, 80, 90, 100, 110, 120, 130),
            "ghanam" to listOf(39, 40, 120, 121, 200, 201, 300, 301, 399, 400, 499, 500),
        )
        for ((k, ns) in need) assertTrue("$k ينقصه: ${ns - counts[k].orEmpty()}", counts[k].orEmpty().containsAll(ns))
    }

    @Test fun `المعرفات فريدة`() {
        val ids = cases().map { it["id"] as String }
        assertEquals(ids.size, ids.toSet().size)
    }
}
