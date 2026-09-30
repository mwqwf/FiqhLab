package app.fiqhlab.packs.faraid

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** المناسخات: الجامعة، وقسمة سهم الميت الثاني على ورثته، وحارس «لا سهم يضيع». */
class MunasakhaTest {

    @Test fun `مات عن زوجة وابنين ثم مات أحد الابنين عن بنت وأخيه`() {
        // الأولى: تصحّ من 16 (للزوجة 2، ولكل ابن 7) · الثانية: من 2 (للبنت 1، وللأخ 1)
        // سهم الميت 7 لا ينقسم على 2 فتُضرب الأولى في 2 ⇒ الجامعة 32
        val first = mapOf(Heir.WIFE to 1, Heir.SON to 2)
        val second = mapOf(Heir.DAUGHTER to 1, Heir.FULL_BROTHER to 1)
        val m = Munasakhat.solve(first, Heir.SON, second)
        assertEquals(16, m.first.corrected)
        assertEquals(2, m.second.corrected)
        assertEquals(32, m.jamia)
        assertEquals(4L, m.shares["first:WIFE"])
        assertEquals(14L, m.shares["first:SON"])          // الابن الباقي
        assertEquals(7L, m.shares["second:DAUGHTER"])
        assertEquals(7L, m.shares["second:FULL_BROTHER"]) // وهو الابن الباقي نفسه عند العرض
        assertEquals(32, Munasakhat.total(m, first, Heir.SON, second))
    }

    @Test fun `سهم الميت ينقسم على مصح مسألته فالجامعة هي الأولى`() {
        // زوج وأخت شقيقة: من 2 لكلٍّ سهم · ثم ماتت الأخت عن بنتين: من 3 لكلٍّ... لا ينقسم
        // فلنأخذ ما ينقسم: أب وأم وابن ⇒ من 6 (1،1،4)، ثم مات الابن عن أربعة بنين ⇒ من 4
        val first = mapOf(Heir.FATHER to 1, Heir.MOTHER to 1, Heir.SON to 1)
        val second = mapOf(Heir.SON to 4)
        val m = Munasakhat.solve(first, Heir.SON, second)
        assertEquals(6, m.first.corrected)
        assertEquals(6, m.jamia)                          // 4 ينقسم على 4
        assertEquals(1L, m.shares["first:FATHER"])
        assertEquals(1L, m.shares["first:MOTHER"])
        assertEquals(1L, m.shares["second:SON"])
        assertTrue(m.shares["first:SON"] == null)         // لم يبقَ من صنفه أحد
        assertEquals(6, Munasakhat.total(m, first, Heir.SON, second))
    }

    @Test fun `المناسخة تُرفض إن لم يكن الميت الثاني وارثا أو لا سهم له`() {
        var threw = 0
        try {
            Munasakhat.solve(mapOf(Heir.SON to 1), Heir.FULL_BROTHER, mapOf(Heir.SON to 1))
        } catch (e: IllegalArgumentException) { threw++ }
        try {
            // أخ محجوب بالابن: لا سهم له فلا مناسخة
            Munasakhat.solve(mapOf(Heir.SON to 1, Heir.FULL_BROTHER to 1), Heir.FULL_BROTHER,
                mapOf(Heir.SON to 1))
        } catch (e: IllegalArgumentException) { threw++ }
        assertEquals(2, threw)
    }

    @Test fun `الخلاف المعلن في الثانية لا يُقرَّب`() {
        val m = Munasakhat.solve(mapOf(Heir.SON to 2), Heir.SON,
            mapOf(Heir.GRANDFATHER to 1, Heir.FULL_BROTHER to 1))
        assertTrue(!m.solved)
        assertEquals(Unsupported.JADD_MA_AL_IKHWA, m.second.unsupported)
        assertTrue(m.shares.isEmpty())
    }

    @Test fun `مناسخة بمذهب فيها فاضل لبيت المال`() {
        // زوجة وابن وبنت، ثم مات الابن عن أمّه (الزوجة) وأخته (البنت): لا عاصب، فالفاضل لبيت المال عند الشافعية
        val first = mapOf(Heir.WIFE to 1, Heir.SON to 1, Heir.DAUGHTER to 1)
        val second = mapOf(Heir.MOTHER to 1, Heir.FULL_SISTER to 1)
        val m = Munasakhat.solve(first, Heir.SON, second, Madhhab.SHAFII)
        assertTrue(m.solved)
        assertTrue((m.shares[Munasakhat.BAYT_AL_MAL] ?: 0L) > 0L)
        assertEquals(m.jamia, Munasakhat.total(m, first, Heir.SON, second))
    }
}
