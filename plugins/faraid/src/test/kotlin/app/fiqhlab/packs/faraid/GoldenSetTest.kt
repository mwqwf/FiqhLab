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

    /**
     * `majhul` (اختياريّ): مجهول الحال بجهته — `KHUNTHA:<Jiha>` · `HAML:<Jiha>` · `MAFQUD:<Heir>`،
     * ومعه `yurja` (للخنثى عند الحنابلة)؛ وحينئذٍ `corrected` هو **الجامعة**، و`shares` ما يُعطاه
     * كل رأسٍ معلوم الحال الآن، و`majhul_share` ما يُعطاه رأس الخنثى، و`mawquf` الموقوف (M5.1).
     */
    private data class Case(
        val id: String, val name: String, val heirs: Map<Heir, Int>, val madhhab: Madhhab?,
        val corrected: Long, val shares: Map<Heir, Long>, val locus: String?,
        val majhul: Majhul? = null, val majhulShare: Long = 0, val mawquf: Long = 0,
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
        fun numOr0(key: String): Long = Regex("\"$key\"\\s*:\\s*(\\d+)").find(line)?.groupValues?.get(1)?.toLong() ?: 0
        fun bool(key: String): Boolean? = Regex("\"$key\"\\s*:\\s*(true|false)").find(line)?.groupValues?.get(1)?.toBoolean()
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
            majhul = str("majhul")?.let { raw ->
                FaraidPlugin.majhulOf(mapOf(FaraidPlugin.MAJHUL to raw) + (bool("yurja")?.let { mapOf(FaraidPlugin.YURJA to it) } ?: emptyMap()))
                    ?: error("مجهولٌ لا يُفهم: $raw")
            },
            majhulShare = numOr0("majhul_share"), mawquf = numOr0("mawquf"),
        )
    }

    private fun cases(): List<Case> = File(root(), "qa/fixtures/faraid_golden/cases.jsonl")
        .readLines().filter { it.isNotBlank() }.map(::parse)

    @Test fun `المجموعة الذهبية كلها تمرّ`() {
        val all = cases()
        assertTrue("المجموعة صغيرة: ${all.size}", all.size >= 30)
        val failures = mutableListOf<String>()
        for (c in all) {
            if (c.majhul != null) {
                val t = Taqdir.solve(c.heirs, c.majhul, c.madhhab)
                if (!t.solved) {
                    failures += "${c.id} ${c.name}: لم تُحلّ (${t.unsupported})"
                    continue
                }
                if (t.jamia != c.corrected) failures += "${c.id} ${c.name}: الجامعة ${t.jamia} ≠ ${c.corrected}"
                for ((h, v) in c.shares) {
                    val got = t.given[h] ?: 0
                    if (got != v) failures += "${c.id} ${c.name}: عطاء $h = $got ≠ $v"
                }
                if (t.majhulGiven != c.majhulShare) failures += "${c.id} ${c.name}: عطاء المجهول ${t.majhulGiven} ≠ ${c.majhulShare}"
                if (t.mawquf != c.mawquf) failures += "${c.id} ${c.name}: الموقوف ${t.mawquf} ≠ ${c.mawquf}"
                if (t.total(c.heirs) != t.jamia) failures += "${c.id} ${c.name}: السهام لا تستوفي الجامعة"
                continue
            }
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

    @Test fun `في المجموعة حالاتٌ للخنثى والحمل والمفقود`() {
        val kinds = cases().mapNotNull { it.majhul?.let { m -> m::class } }.toSet()
        assertEquals(setOf(KhunthaMushkil::class, Haml::class, Mafqud::class), kinds)
    }

    @Test fun `لا حالة في المجموعة تدّعي موضعاً قبل M5_3`() {
        cases().forEach { assertNull("${it.id}: موضعٌ مدّعى قبل الدعاوى", it.locus) }
    }

    @Test fun `المعرّفات فريدة`() {
        val ids = cases().map { it.id }
        assertEquals(ids.size, ids.toSet().size)
    }
}
