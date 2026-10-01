package app.fiqhlab.packs.faraid

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** موانعُ الإرث والغرقى والجدّاتُ البعيدة والمناسخاتُ المتعدّدة (MW.2): يُحسب المتّفَق عليه، ويُعلن ما سواه. */
class MawaniTest {

    private val all = listOf<Madhhab?>(null) + Madhhab.entries

    @Test fun `القاتل عمداً محرومٌ عند الكلّ ولا يحجب أحداً`() {
        // ابنٌ قاتلٌ وأخٌ شقيق وأم: الابنُ كالمعدوم ⇒ للأم الثلث (لا يحجبها نقصاناً) وللأخ الباقي
        for (m in all) {
            val r = Mawani.solve(mapOf(Heir.SON to 1, Heir.FULL_BROTHER to 1, Heir.MOTHER to 1),
                listOf(Mani(Heir.SON, Sabab.QATL_AMD)), m)
            assertTrue("$m: ${r.unsupported}", r.solved)
            assertEquals(ManiCode.QATL_AMD, r.mamnu.single().second)
            assertEquals(Fraction(1, 3), r.solution.parts.first { Heir.MOTHER in it.members }.share)
            assertEquals(Fraction(2, 3), r.solution.parts.first { Heir.FULL_BROTHER in it.members }.share)
            assertTrue(r.solution.blocked.none { it.by == Heir.SON })
            assertFalse(ManiCode.QATIL_KHATA_LA_YARITH in r.solution.khilaf)
        }
    }

    @Test fun `اختلاف الدين والرقّ الكامل يمنعان عند الكلّ وما بقي من الصنف يرث`() {
        for (m in all) {
            val r = Mawani.solve(mapOf(Heir.SON to 3, Heir.WIFE to 1),
                listOf(Mani(Heir.SON, Sabab.IKHTILAF_DIN), Mani(Heir.SON, Sabab.RIQQ)), m)
            assertTrue(r.solved)
            assertEquals(listOf(ManiCode.IKHTILAF_DIN, ManiCode.RIQQ), r.mamnu.map { it.second })
            assertEquals(Faraid.solve(mapOf(Heir.SON to 1, Heir.WIFE to 1), m), r.solution)
        }
    }

    @Test fun `القتل الخطأ خلافٌ يُحسب بمذهبٍ يمنعه ويُعلن عند المالكية وبلا مذهب`() {
        val e = mapOf(Heir.SON to 1, Heir.DAUGHTER to 1, Heir.FULL_UNCLE to 1)
        for (m in listOf(Madhhab.HANAFI, Madhhab.SHAFII, Madhhab.HANBALI)) {
            val r = Mawani.solve(e, listOf(Mani(Heir.SON, Sabab.QATL_KHATA)), m)
            assertTrue(r.solved)
            assertTrue(ManiCode.QATIL_KHATA_LA_YARITH in r.solution.khilaf)
            assertEquals(Fraction(1, 2), r.solution.parts.first { Heir.DAUGHTER in it.members }.share)
        }
        for (m in listOf(null, Madhhab.MALIKI))
            assertEquals(Unsupported.QATL_KHATA, Mawani.solve(e, listOf(Mani(Heir.SON, Sabab.QATL_KHATA)), m).unsupported)
    }

    @Test fun `الغرقى لا يتوارثون عند الجمهور ويُعلنون عند الحنابلة وبلا مذهب`() {
        val e = mapOf(Heir.HUSBAND to 1, Heir.FATHER to 1)   // زوجٌ غرق معها وأب
        for (m in listOf(Madhhab.HANAFI, Madhhab.MALIKI, Madhhab.SHAFII)) {
            val r = Mawani.solve(e, listOf(Mani(Heir.HUSBAND, Sabab.MAWT_MAAN)), m)
            assertTrue(r.solved)
            assertTrue(ManiCode.LA_TAWARUTH_GHARQA in r.solution.khilaf)
            assertEquals(Faraid.solve(mapOf(Heir.FATHER to 1), m).parts, r.solution.parts)
        }
        for (m in listOf(null, Madhhab.HANBALI))
            assertEquals(Unsupported.GHARQA_WA_HADMA,
                Mawani.solve(e, listOf(Mani(Heir.HUSBAND, Sabab.MAWT_MAAN)), m).unsupported)
    }

    @Test fun `المبعَّض والجدّة البعيدة والمناسخات المتعدّدة تُعلن ولا تُقرَّب`() {
        for (m in all) {
            assertEquals(Unsupported.MUBAAD,
                Mawani.solve(mapOf(Heir.SON to 1), listOf(Mani(Heir.SON, Sabab.MUBAAD)), m).unsupported)
            assertEquals(Unsupported.JADDA_BAIDA,
                Faraid.solve(mapOf(Heir.WIFE to 1, Heir.JADDA_BAIDA to 3, Heir.FULL_UNCLE to 1), m).unsupported)
        }
        val chain = MunasakhatMutaaddida.solve(mapOf(Heir.WIFE to 1, Heir.SON to 2),
            listOf(Heir.SON to mapOf(Heir.DAUGHTER to 1, Heir.FULL_BROTHER to 1)))
        assertTrue(chain.solved)
        assertEquals(32, chain.single!!.jamia)
    }

    @Test(expected = IllegalArgumentException::class)
    fun `الممنوع لا يكون أكثر من صنفه`() {
        Mawani.solve(mapOf(Heir.SON to 1), listOf(Mani(Heir.SON, Sabab.QATL_AMD, 2)))
    }
}
