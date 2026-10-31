package app.fiqhlab.packs.faraid

import app.fiqhlab.packs.faraid.Heir.DAUGHTER
import app.fiqhlab.packs.faraid.Heir.FULL_BROTHER
import app.fiqhlab.packs.faraid.Heir.SON
import app.fiqhlab.packs.faraid.Heir.WIFE
import app.fiqhlab.packs.faraid.Madhhab.HANAFI
import app.fiqhlab.packs.faraid.Madhhab.HANBALI
import app.fiqhlab.packs.faraid.Madhhab.MALIKI
import app.fiqhlab.packs.faraid.Madhhab.SHAFII
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.math.BigInteger

/**
 * MW.7: المصفوفةُ الرباعية مع موانع الإرث — كلُّ عمودٍ هو `Mawani.solve` لمذهبه، والأنصبةُ على **أعداد الباقين**،
 * والممنوعُ معلَّمٌ بسببه، وما يمتنع في مذهبٍ يُعلن فيه وحده.
 */
class FaraidMatrixMawaniTest {

    private val map = KhilafMap.parse(File("../../claims/faraid/khilaf_map.jsonl").let { f ->
        if (f.exists()) f else File("claims/faraid/khilaf_map.jsonl")
    }.readText())

    private fun FaraidMatrix.row(h: Heir) = rows.single { it.heir == h }

    @Test fun `بلا موانع فالمصفوفة هي نفسها`() {
        val e = mapOf(WIFE to 1, SON to 2, DAUGHTER to 1)
        val t = Tarika(BigInteger.valueOf(120_000_00))
        assertEquals(Faraid.solveAll(e, t, map), Faraid.solveAll(e, t, map, emptyList()))
    }

    @Test fun `القاتل عمدا من ابنين يحذف وحده والأنصبة على الباقي`() {
        val m = Faraid.solveAll(mapOf(SON to 2, DAUGHTER to 1), Tarika(BigInteger.valueOf(30_000)), map,
            listOf(Mani(SON, Sabab.QATL_AMD, 1)))
        assertFalse(m.differs)
        Madhhab.entries.forEach { md ->
            val son = m.row(SON).cells.getValue(md)
            // ابنٌ واحدٌ باقٍ وبنت: له الثلثان، ولا يُضرب نصيبُ الرأس في اثنين
            assertEquals(Fraction(2, 3), son.share)
            assertFalse(son.mamnu)
            assertEquals(BigFraction.of(BigInteger.valueOf(20_000), BigInteger.ONE), son.amount)
            assertEquals(Fraction(1, 3), m.row(DAUGHTER).cells.getValue(md).share)
            assertEquals(1, m.columns.getValue(md).mamnu.size)
        }
        // المانعُ المتّفقُ عليه ليس موضعَ خلاف
        assertTrue(m.sources.isEmpty())
    }

    @Test fun `القاتل خطأ يحذف عند الثلاثة ويمتنع الحساب عند المالكية`() {
        val m = Faraid.solveAll(mapOf(WIFE to 1, SON to 1, FULL_BROTHER to 1), Tarika(BigInteger.valueOf(40_000)), map,
            listOf(Mani(SON, Sabab.QATL_KHATA)))
        assertTrue(m.differs)
        for (md in listOf(HANAFI, SHAFII, HANBALI)) {
            val son = m.row(SON).cells.getValue(md)
            assertTrue(son.mamnu)
            assertEquals(Fraction.ZERO, son.share)
            assertEquals(Fraction(1, 4), m.row(WIFE).cells.getValue(md).share)
            assertEquals(Fraction(3, 4), m.row(FULL_BROTHER).cells.getValue(md).share)
        }
        // المالكيّة: يرث من المال لا من الدية، والديةُ لا تُفصل هنا ⇐ يُعلن ولا يُقسم شيء
        assertEquals(Unsupported.QATL_KHATA, m.columns.getValue(MALIKI).unsupported)
        assertNull(m.row(SON).cells.getValue(MALIKI).share)
        assertNull(m.columns.getValue(MALIKI).tarika)
        val causes = m.row(SON).causes
        assertTrue(ManiCode.QATIL_KHATA_LA_YARITH in causes)
        assertTrue("unsupported:QATL_KHATA" in causes)
        // الرمزُ يُحال إلى مصدره في كلّ مذهبٍ أخرجه — مربوطاً أو «لم يُربط مصدره» بسببه، ولا يُسقط
        assertEquals(setOf(HANAFI, SHAFII, HANBALI), m.sources.getValue(ManiCode.QATIL_KHATA_LA_YARITH).keys)
        assertEquals(setOf(MALIKI), m.sources.getValue("unsupported:QATL_KHATA").keys)
    }

    @Test fun `كل الورثة ممنوعون فلا ورثة ولا قسمة`() {
        val m = Faraid.solveAll(mapOf(SON to 1), Tarika(BigInteger.valueOf(1_000)), map, listOf(Mani(SON, Sabab.IKHTILAF_DIN)))
        Madhhab.entries.forEach { md ->
            assertEquals(Unsupported.NO_HEIRS, m.columns.getValue(md).unsupported)
            assertNull(m.columns.getValue(md).tarika)
        }
    }
}
