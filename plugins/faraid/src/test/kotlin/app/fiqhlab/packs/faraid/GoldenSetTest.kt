package app.fiqhlab.packs.faraid

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * M5.4 المجموعة الذهبية: مسائل معروفة الجواب في كتب الفرائض، **بياناتٌ خارج الشيفرة** في
 * `qa/fixtures/faraid_golden/cases.jsonl` لتكبر بلا مسّ المحرك، وكلّ حالةٍ محسوبةٌ يدوياً بمصحّها.
 *
 * MW.3 (P-015 A4): أكثرُها مربوطٌ بموضعه — `locus` كائنٌ (`source_id` · `path` · `page` · `excerpt` ·
 * `excerpt_hash`) آخرَ السطر، ومعه `attribution` حين يُنسب الجوابُ إلى مذهبٍ في موضعٍ آخر. وجودُ
 * المقتطف حرفياً في متن المؤلف في المخزن يحرسه `factory/tests/test_faraid_golden_loci.py` بـ`verify_locus`
 * نفسه؛ وهنا: الجوابُ المنصوصُ يطابقه الحلّال، وعددُ المربوط لا ينقص عن عتبة A4.
 *
 * `compare: "ratio"`: الكتابُ يذكر العددَ قبل الاختصار أو بغير جامعة الحلّال (مسائل الحمل والمفقود)،
 * فيُقارَن كلُّ نصيبٍ كسراً من المسألة لا عدداً من سهامها — والكسرُ نفسُه شرطٌ لا يُتسامح فيه.
 */
class GoldenSetTest {

    /**
     * `majhul` (اختياريّ): مجهول الحال بجهته — `KHUNTHA:<Jiha>` · `HAML:<Jiha>` · `MAFQUD:<Heir>`،
     * ومعه `yurja` (للخنثى عند الحنابلة)؛ وحينئذٍ `corrected` هو **الجامعة**، و`shares` ما يُعطاه
     * كل رأسٍ معلوم الحال الآن، و`majhul_share` ما يُعطاه رأس الخنثى، و`mawquf` الموقوف (M5.1).
     */
    private data class Case(
        val id: String, val name: String, val heirs: Map<Heir, Int>, val madhhab: Madhhab?,
        val corrected: Long, val shares: Map<Heir, Long>, val located: Boolean,
        val majhul: Majhul? = null, val majhulShare: Long = 0, val mawquf: Long = 0,
        val ratio: Boolean = false, val line: String = "",
        /** `wasait` (اختياريّ): عددُ المُدلى بهم لفروع ذوي الأرحام (`DhawuAlArham.solve`). */
        val wasait: Map<Heir, Int> = emptyMap(),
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
            val body = Regex("\"$key\"\\s*:\\s*\\{([^}]*)}").find(line)?.groupValues?.get(1) ?: return emptyMap()
            return Regex("\"([A-Z_]+)\"\\s*:\\s*(\\d+)").findAll(body)
                .associate { Heir.valueOf(it.groupValues[1]) to it.groupValues[2].toLong() }
        }
        return Case(
            id = str("id")!!, name = str("name")!!,
            heirs = map("heirs").mapValues { it.value.toInt() },
            madhhab = str("madhhab")?.let { Madhhab.valueOf(it) },
            corrected = num("corrected"), shares = map("shares"),
            located = Regex("\"locus\"\\s*:\\s*\\{").containsMatchIn(line),
            majhul = str("majhul")?.let { raw ->
                FaraidPlugin.majhulOf(mapOf(FaraidPlugin.MAJHUL to raw) + (bool("yurja")?.let { mapOf(FaraidPlugin.YURJA to it) } ?: emptyMap()))
                    ?: error("مجهولٌ لا يُفهم: $raw")
            },
            majhulShare = numOr0("majhul_share"), mawquf = numOr0("mawquf"),
            ratio = str("compare") == "ratio", line = line,
            wasait = map("wasait").mapValues { it.value.toInt() },
        )
    }

    /** `a/b == c/d` بلا قسمة: الضربُ المتقاطع في `Long` يكفي أعدادَ هذه المجموعة. */
    private fun same(a: Long, b: Long, c: Long, d: Long) = Math.multiplyExact(a, d) == Math.multiplyExact(c, b)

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
                fun eq(got: Long, want: Long) = if (c.ratio) same(got, t.jamia, want, c.corrected) else got == want
                if (!c.ratio && t.jamia != c.corrected) failures += "${c.id} ${c.name}: الجامعة ${t.jamia} ≠ ${c.corrected}"
                for ((h, v) in c.shares) {
                    val got = t.given[h] ?: 0
                    if (!eq(got, v)) failures += "${c.id} ${c.name}: عطاء $h = $got/${t.jamia} ≠ $v/${c.corrected}"
                }
                if (!eq(t.majhulGiven, c.majhulShare)) failures += "${c.id} ${c.name}: عطاء المجهول ${t.majhulGiven}/${t.jamia} ≠ ${c.majhulShare}/${c.corrected}"
                if (!eq(t.mawquf, c.mawquf)) failures += "${c.id} ${c.name}: الموقوف ${t.mawquf}/${t.jamia} ≠ ${c.mawquf}/${c.corrected}"
                if (t.total(c.heirs) != t.jamia) failures += "${c.id} ${c.name}: السهام لا تستوفي الجامعة"
                continue
            }
            val s = Faraid.solve(c.heirs, c.madhhab, c.wasait)
            if (!s.solved) {
                failures += "${c.id} ${c.name}: لم تُحلّ (${s.unsupported})"
                continue
            }
            if (!c.ratio && s.corrected != c.corrected) failures += "${c.id} ${c.name}: المصحّ ${s.corrected} ≠ ${c.corrected}"
            for ((h, v) in c.shares) {
                val got = s.sharesPerHead[h] ?: 0
                val ok = if (c.ratio) same(got, s.corrected, v, c.corrected) else got == v
                if (!ok) failures += "${c.id} ${c.name}: سهم $h = $got/${s.corrected} ≠ $v/${c.corrected}"
            }
            if (s.total() != s.corrected) failures += "${c.id} ${c.name}: مجموع السهام ≠ المصحّ"
        }
        assertEquals("إخفاقات المجموعة الذهبية:\n" + failures.joinToString("\n"), 0, failures.size)
    }

    @Test fun `في المجموعة حالاتٌ للخنثى والحمل والمفقود`() {
        val kinds = cases().mapNotNull { it.majhul?.let { m -> m::class } }.toSet()
        assertEquals(setOf(KhunthaMushkil::class, Haml::class, Mafqud::class), kinds)
    }

    // ⛔ A4: «≥150 بمواضعَ متحقَّقة». التحقّقُ الحرفيّ من المخزن في المصنع (`verify_locus`)؛ وهنا
    //    الشكلُ والعتبة، فلا تُحذف مواضعُ صامتةً ولا يُكتب موضعٌ بلا مقتطفٍ أو صفحة.
    @Test fun `الذهبية بمواضعها لا تنقص عن عتبة A4 وكل موضعٍ تامّ الأركان`() = locatedShape()

    private fun locatedShape() {
        val all = cases()
        val located = all.filter { it.located }
        assertTrue("المربوط بموضعه ${located.size} < 150 (P-015 A4)", located.size >= 150)
        for (c in located) {
            val loc = c.line.substringAfter("\"locus\"")
            for (k in listOf("source_id", "path", "page", "excerpt", "excerpt_hash"))
                assertTrue("${c.id}: موضعٌ بلا $k", Regex("\"$k\"\\s*:").containsMatchIn(loc))
            val src = Regex("\"source_id\"\\s*:\\s*\"([^\"]+)\"").find(loc)!!.groupValues[1]
            val book = Regex("\"book\"\\s*:\\s*\"([^\"]+)\"").find(c.line)?.groupValues?.get(1)
            assertEquals("${c.id}: الكتاب غير مصدر الموضع", src, book)
        }
    }

    @Test fun `المعرّفات فريدة`() {
        val ids = cases().map { it.id }
        assertEquals(ids.size, ids.toSet().size)
    }
}
