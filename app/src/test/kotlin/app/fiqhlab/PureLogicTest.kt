package app.fiqhlab

import app.fiqhlab.packs.faraid.Explained
import app.fiqhlab.packs.faraid.Fraction
import app.fiqhlab.packs.faraid.Khilaf
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * حرّاس على دوالّ التطبيق الخالصة (بلا أندرويد): قراءةُ الكسر، وعزلُ الاتجاه، وتصفيةُ العدسة.
 * (وما يحتاج `Context` يبقى للتجربة على المحاكي.)
 */
class PureLogicTest {

    @Test fun `الكسر يُقرأ بالأرقام العربية واللاتينية`() {
        assertEquals(Fraction(1, 6), parseFraction("1/6"))
        assertEquals(Fraction(1, 6), parseFraction("١/٦"))
        assertEquals(Fraction(0), parseFraction(""))
        assertEquals(Fraction(0), parseFraction(" 0 "))
        assertEquals(Fraction(2, 3), parseFraction(" 2/3 "))
    }

    @Test fun `ما لا يُقرأ لا يُخمَّن`() {
        for (bad in listOf("نصف", "1/", "/2", "1//2", "أ/ب", "1/0")) {
            assertNull("خمّن قيمةً لـ«$bad»", parseFraction(bad))
        }
    }

    @Test fun `عزل الاتجاه يحيط النص ولا يغيّره`() {
        val s = bidi("الزوج")
        assertTrue(s.startsWith("⁨") && s.endsWith("⁩"))
        assertEquals("الزوج", s.trim('⁨', '⁩'))
    }

    @Test fun `مفتاح المهارة يُفكّ إلى نوعها ومسألتها`() {
        assertEquals("hukm_on_matn" to "masala:faraid.b114.x",
                     skillParts("skill:hukm_on_matn@masala:faraid.b114.x"))
        // ما ليس على الصورة يُردّ كاملاً: لا يُعرض نصفُ مفتاحٍ مبتوراً
        assertEquals("" to "شيء آخر", skillParts("شيء آخر"))
        assertEquals("" to "skill:بلا_مسألة", skillParts("skill:بلا_مسألة"))
    }

    @Test fun `موضع المقتطف بلا مجلد يعرض صفحته وحدها`() {
        assertEquals("61", locusRef(null, 61))
        assertEquals("61", locusRef(0, 61))          // مصدرٌ بلا مجلَّد: لا يُخترع له «0»
        assertEquals("7/61", locusRef(7, 61))
        assertEquals("7/61", locusRef("7", "61"))
        assertEquals("61", locusRef("", 61.0))       // ولا صفحةَ عشريّة في كتاب
        assertEquals("", locusRef(null, null))
    }

    // ── تصفية الخطوات بالعدسة (INV-12: تُنقص التفصيل ولا تُخفي خلافاً) ──
    private val steps = listOf(
        Explained("faraid_step_khilaf", listOf("x"), khilaf = Khilaf.RADD),
        Explained("faraid_step_hajb", listOf("a", "b")),
        Explained("faraid_step_fard_zawj", listOf("a", "1/2")),
        Explained("faraid_step_asl", listOf("6")),
        Explained("faraid_step_tashih", listOf("6", "2", "12")),
        Explained("faraid_step_sahm", listOf("a", "3", "12")),
    )

    @Test fun `الميسَّر يرى الأنصبة والخلاف لا تفاصيل الحساب`() {
        val out = lensSteps("simple", steps)
        assertTrue(out.any { it.textKey == "faraid_step_sahm" })
        assertTrue("الخلاف لا يُخفى في أي عدسة", out.any { it.khilaf != null })
        assertTrue(out.none { it.textKey == "faraid_step_asl" })
    }

    @Test fun `المتخصص يرى كل خطوة`() {
        assertEquals(steps.size, lensSteps("expert", steps).size)
        assertEquals(steps.size, lensSteps("advanced", steps).size)
    }

    /**
     * INV-04 «لا إفتاء في الوقائع الشخصية» كان ثابتاً بلا حارس: يُحرَس بأن تبقى جملةُ «حكايةُ أقوالٍ
     * لا فتوى» معروضةً في مواضع القرار (البدء، وصفحة المسألة، وخريطة المستوى، وشاشة الاشتراك).
     */
    @Test fun `جملة لسنا جهة إفتاء لا تُحذف من مواضعها`() {
        val root = generateSequence(java.io.File("").absoluteFile) { it.parentFile }
            .first { java.io.File(it, "settings.gradle.kts").exists() }
        val src = java.io.File(root, "app/src/main/kotlin/app/fiqhlab")
        val uses = src.listFiles()!!.filter { it.name.endsWith(".kt") }
            .sumOf { f -> Regex("R\\.string\\.not_fatwa").findAll(f.readText()).count() }
        assertTrue("جملة «ليست فتوى» ظهرت $uses مرّة فقط (INV-04)", uses >= 4)
    }

    @Test fun `الطالب لا يرى التصحيح ويرى الأصل`() {
        val out = lensSteps("student", steps)
        assertTrue(out.none { it.textKey == "faraid_step_tashih" })
        assertTrue(out.any { it.textKey == "faraid_step_asl" })
    }
}
