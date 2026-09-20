package app.fiqhlab.packs.faraid

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * M5.4 المجموعة الذهبية: مسائل معروفة الجواب في كتب الفرائض، **بياناتٌ خارج الشيفرة** في
 * `qa/fixtures/faraid_golden/cases.jsonl` لتكبر بلا مسّ المحرك، وكلّ حالةٍ محسوبةٌ يدوياً بمصحّها.
 *
 * ⛔ `locus` فارغٌ في كلّها حتى M5.3: مثبّتات اختبارٍ لا حقائق مشحونة (كما في D-017)، ولا يُشحن
 * منها شيء قبل أن يُربط كلٌّ بموضعه من كتابه.
 */
class GoldenSetTest {

    private data class Case(
        val id: String, val name: String, val heirs: Map<Heir, Int>, val madhhab: Madhhab?,
        val corrected: Long, val shares: Map<Heir, Long>, val locus: String?,
    )

    private fun root(): File =
        generateSequence(File("").absoluteFile) { it.parentFile }.first { File(it, "settings.gradle.kts").exists() }

    /** قارئ JSONL صغير يكفي هذا الملف: لا اعتمادات في الحزمة (كما في المحرك). */
    private fun parse(line: String): Case {
        fun str(key: String): String? {
            val m = Regex("\"$key\"\\s*:\\s*(null|\"([^\"]*)\")").find(line) ?: return null
            return if (m.groupValues[1] == "null") null else m.groupValues[2]
        }
        fun num(key: String): Long = Regex("\"$key\"\\s*:\\s*(\\d+)").find(line)!!.groupValues[1].toLong()
        fun map(key: String): Map<Heir, Long> {
            val body = Regex("\"$key\"\\s*:\\s*\\{([^}]*)}").find(line)!!.groupValues[1]
            return Regex("\"([A-Z_]+)\"\\s*:\\s*(\\d+)").findAll(body)
                .associate { Heir.valueOf(it.groupValues[1]) to it.groupValues[2].toLong() }
        }
        return Case(
            id = str("id")!!, name = str("name")!!,
            heirs = map("heirs").mapValues { it.value.toInt() },
            madhhab = str("madhhab")?.let { Madhhab.valueOf(it) },
            corrected = num("corrected"), shares = map("shares"), locus = str("locus"),
        )
    }

    private fun cases(): List<Case> = File(root(), "qa/fixtures/faraid_golden/cases.jsonl")
        .readLines().filter { it.isNotBlank() }.map(::parse)

    @Test fun `المجموعة الذهبية كلها تمرّ`() {
        val all = cases()
        assertTrue("المجموعة صغيرة: ${all.size}", all.size >= 30)
        val failures = mutableListOf<String>()
        for (c in all) {
            val s = Faraid.solve(c.heirs, c.madhhab)
            if (!s.solved) {
                failures += "${c.id} ${c.name}: لم تُحلّ (${s.unsupported})"
                continue
            }
            if (s.corrected != c.corrected) failures += "${c.id} ${c.name}: المصحّ ${s.corrected} ≠ ${c.corrected}"
            for ((h, v) in c.shares) {
                val got = s.sharesPerHead[h] ?: 0
                if (got != v) failures += "${c.id} ${c.name}: سهم $h = $got ≠ $v"
            }
            if (s.total() != s.corrected) failures += "${c.id} ${c.name}: مجموع السهام ≠ المصحّ"
        }
        assertEquals("إخفاقات المجموعة الذهبية:\n" + failures.joinToString("\n"), 0, failures.size)
    }

    @Test fun `لا حالة في المجموعة تدّعي موضعاً قبل M5_3`() {
        cases().forEach { assertNull("${it.id}: موضعٌ مدّعى قبل الدعاوى", it.locus) }
    }

    @Test fun `المعرّفات فريدة`() {
        val ids = cases().map { it.id }
        assertEquals(ids.size, ids.toSet().size)
    }
}
