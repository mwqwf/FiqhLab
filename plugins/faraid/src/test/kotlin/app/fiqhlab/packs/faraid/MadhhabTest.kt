package app.fiqhlab.packs.faraid

import app.fiqhlab.packs.faraid.Heir.DAUGHTER
import app.fiqhlab.packs.faraid.Heir.FATHER
import app.fiqhlab.packs.faraid.Heir.FULL_BROTHER
import app.fiqhlab.packs.faraid.Heir.FULL_SISTER
import app.fiqhlab.packs.faraid.Heir.GRANDFATHER
import app.fiqhlab.packs.faraid.Heir.GRANDMOTHER_PAT
import app.fiqhlab.packs.faraid.Heir.HUSBAND
import app.fiqhlab.packs.faraid.Heir.MAT_SIBLING
import app.fiqhlab.packs.faraid.Heir.MOTHER
import app.fiqhlab.packs.faraid.Heir.PAT_BROTHER
import app.fiqhlab.packs.faraid.Heir.PAT_SISTER
import app.fiqhlab.packs.faraid.Heir.SON
import app.fiqhlab.packs.faraid.Madhhab.HANAFI
import app.fiqhlab.packs.faraid.Madhhab.HANBALI
import app.fiqhlab.packs.faraid.Madhhab.MALIKI
import app.fiqhlab.packs.faraid.Madhhab.SHAFII
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * M5.2 تبديل المذهب: مسائل الخلاف المشهورة بأسمائها في كتب الفرائض، محسوبة يدوياً بمصحّها.
 * (العشرية والعشرينية ومختصرة زيد والتسعينية والأكدرية والمشرّكة.)
 */
class MadhhabTest {

    private fun solve(m: Madhhab?, vararg h: Pair<Heir, Int>) = Faraid.solve(mapOf(*h), m)

    private fun assertShares(s: Solution, corrected: Long, vararg expected: Pair<Heir, Long>) {
        assertNull("لم تُحلّ: ${s.unsupported}", s.unsupported)
        assertEquals("المصحّ", corrected, s.corrected)
        for ((h, v) in expected) assertEquals("سهم $h", v, s.sharesPerHead[h] ?: 0)
        assertEquals(corrected, s.total())
    }

    // ── الجد مع الإخوة ────────────────────────────────────────────────────────
    @Test fun `الجد كالأب عند الحنفية يحجب الأخ`() {
        val s = solve(HANAFI, GRANDFATHER to 1, FULL_BROTHER to 1)
        assertShares(s, 1, GRANDFATHER to 1, FULL_BROTHER to 0)
        assertTrue(Khilaf.JADD_HAJB_IKHWA in s.khilaf)
    }

    @Test fun `جد وأخ شقيق عند زيد مقاسمة`() {
        val s = solve(SHAFII, GRANDFATHER to 1, FULL_BROTHER to 1)
        assertShares(s, 2, GRANDFATHER to 1, FULL_BROTHER to 1)
        assertEquals("jadd:muqasama", s.parts.first { GRANDFATHER in it.members }.code)
    }

    @Test fun `جد وثلاثة إخوة ثلث المال خير له`() {
        val s = solve(MALIKI, GRANDFATHER to 1, FULL_BROTHER to 3)
        assertShares(s, 9, GRANDFATHER to 3, FULL_BROTHER to 2)
        assertEquals("jadd:thuluth_al_mal", s.parts.first { GRANDFATHER in it.members }.code)
    }

    @Test fun `المعادة الشقيق يعد الأخ لأب ثم يأخذ نصيبه`() {
        val s = solve(HANBALI, GRANDFATHER to 1, FULL_BROTHER to 1, PAT_BROTHER to 1)
        assertShares(s, 3, GRANDFATHER to 1, FULL_BROTHER to 2, PAT_BROTHER to 0)
        assertTrue(Khilaf.MUADDA in s.khilaf)
    }

    @Test fun `العشرية`() =
        assertShares(solve(SHAFII, GRANDFATHER to 1, FULL_SISTER to 1, PAT_BROTHER to 1), 10,
            GRANDFATHER to 4, FULL_SISTER to 5, PAT_BROTHER to 1)

    @Test fun `العشرينية`() =
        assertShares(solve(SHAFII, GRANDFATHER to 1, FULL_SISTER to 1, PAT_SISTER to 2), 20,
            GRANDFATHER to 8, FULL_SISTER to 10, PAT_SISTER to 1)

    @Test fun `مختصرة زيد`() =
        assertShares(solve(HANBALI, MOTHER to 1, GRANDFATHER to 1, FULL_SISTER to 1, PAT_BROTHER to 1, PAT_SISTER to 1), 54,
            MOTHER to 9, GRANDFATHER to 15, FULL_SISTER to 27, PAT_BROTHER to 2, PAT_SISTER to 1)

    @Test fun `تسعينية زيد`() =
        assertShares(solve(MALIKI, MOTHER to 1, GRANDFATHER to 1, FULL_SISTER to 1, PAT_BROTHER to 2, PAT_SISTER to 1), 90,
            MOTHER to 15, GRANDFATHER to 25, FULL_SISTER to 45, PAT_BROTHER to 2, PAT_SISTER to 1)

    @Test fun `الجد يرجع إلى السدس فيعول ويسقط الأخ`() {
        val s = solve(SHAFII, HUSBAND to 1, DAUGHTER to 2, GRANDFATHER to 1, FULL_BROTHER to 1)
        assertShares(s, 13, HUSBAND to 3, DAUGHTER to 4, GRANDFATHER to 2, FULL_BROTHER to 0)
        assertEquals(13, s.awl)
        assertTrue(FULL_BROTHER in s.exhausted)
    }

    @Test fun `الأكدرية عند الجمهور من سبعة وعشرين`() {
        val s = solve(MALIKI, HUSBAND to 1, MOTHER to 1, GRANDFATHER to 1, FULL_SISTER to 1)
        assertShares(s, 27, HUSBAND to 9, MOTHER to 6, GRANDFATHER to 8, FULL_SISTER to 4)
        assertEquals(9, s.awl)
        assertTrue(Khilaf.AKDARIYYA in s.khilaf)
    }

    @Test fun `الأكدرية عند الحنفية تسقط الأخت`() =
        assertShares(solve(HANAFI, HUSBAND to 1, MOTHER to 1, GRANDFATHER to 1, FULL_SISTER to 1), 6,
            HUSBAND to 3, MOTHER to 2, GRANDFATHER to 1, FULL_SISTER to 0)

    @Test fun `الابن يرفع الخلاف في الجد والإخوة`() {
        val s = solve(null, SON to 1, GRANDFATHER to 1, FULL_BROTHER to 1)
        assertShares(s, 6, GRANDFATHER to 1, SON to 5, FULL_BROTHER to 0)
        assertTrue(s.khilaf.isEmpty())
    }

    // ── المشرّكة ──────────────────────────────────────────────────────────────
    @Test fun `المشركة عند مالك والشافعي`() {
        for (m in listOf(MALIKI, SHAFII)) {
            val s = solve(m, HUSBAND to 1, MOTHER to 1, MAT_SIBLING to 2, FULL_BROTHER to 1)
            assertShares(s, 18, HUSBAND to 9, MOTHER to 3, MAT_SIBLING to 2, FULL_BROTHER to 2)
            assertTrue(Khilaf.TASHRIK in s.khilaf)
        }
    }

    @Test fun `المشركة عند الحنفية والحنابلة يسقط الشقيق`() {
        for (m in listOf(HANAFI, HANBALI)) {
            val s = solve(m, HUSBAND to 1, MOTHER to 1, MAT_SIBLING to 2, FULL_BROTHER to 1)
            assertShares(s, 6, HUSBAND to 3, MOTHER to 1, MAT_SIBLING to 1, FULL_BROTHER to 0)
            assertTrue(FULL_BROTHER in s.exhausted)
        }
    }

    // ── أم الأب مع ابنها ──────────────────────────────────────────────────────
    @Test fun `أم الأب ترث مع الأب عند الحنابلة`() =
        assertShares(solve(HANBALI, FATHER to 1, GRANDMOTHER_PAT to 1, SON to 1), 6,
            FATHER to 1, GRANDMOTHER_PAT to 1, SON to 4)

    @Test fun `أم الأب يحجبها الأب عند الجمهور`() {
        for (m in listOf(HANAFI, MALIKI, SHAFII)) {
            assertShares(solve(m, FATHER to 1, GRANDMOTHER_PAT to 1, SON to 1), 6, FATHER to 1, SON to 5, GRANDMOTHER_PAT to 0)
        }
    }

    // ── الردّ وبيت المال ──────────────────────────────────────────────────────
    @Test fun `لا ردّ عند مالك والشافعي بل الفاضل لبيت المال`() {
        for (m in listOf(MALIKI, SHAFII)) {
            val s = solve(m, MOTHER to 1, DAUGHTER to 1)
            assertShares(s, 6, MOTHER to 1, DAUGHTER to 3)     // 2 من 6 لبيت المال
            assertEquals(2, s.baytAlMal)
            assertTrue(Khilaf.BAYT_AL_MAL in s.khilaf)
            assertTrue(!s.radd)
        }
    }

    @Test fun `الردّ عند الحنفية والحنابلة`() {
        for (m in listOf(HANAFI, HANBALI)) {
            val s = solve(m, MOTHER to 1, DAUGHTER to 1)
            assertShares(s, 4, MOTHER to 1, DAUGHTER to 3)
            assertEquals(0, s.baytAlMal)
            assertTrue(Khilaf.RADD in s.khilaf)
        }
    }

    @Test fun `زوج وحده — بيت المال عند مالك والشافعي وخلافٌ معلن عند غيرهما`() {
        val s = solve(SHAFII, HUSBAND to 1)
        assertShares(s, 2, HUSBAND to 1)
        assertEquals(1, s.baytAlMal)
        assertEquals(Unsupported.RADD_ALA_ZAWJ, solve(HANBALI, HUSBAND to 1).unsupported)
        assertEquals(Unsupported.RADD_ALA_ZAWJ, solve(null, HUSBAND to 1).unsupported)
    }

    @Test fun `الأب لا يسقط بالاستغراق وهو آخذ سدسه`() {
        val s = solve(null, FATHER to 1, MOTHER to 1, DAUGHTER to 2)
        assertShares(s, 6, FATHER to 1, MOTHER to 1, DAUGHTER to 2)
        assertTrue("الأب عُدّ ساقطاً وهو وارث", FATHER !in s.exhausted)
    }

    @Test fun `الحاجب يُسمّى بمن هو في التركة`() {
        val s = solve(null, Heir.SON_DAUGHTER to 1, Heir.MAT_SIBLING to 1, FULL_BROTHER to 1)
        assertEquals(Heir.SON_DAUGHTER, s.blocked.first { it.heir == Heir.MAT_SIBLING }.by)
    }

    @Test fun `بلا مذهب يعلن الخلاف ولا يرجح`() {
        assertEquals(Unsupported.JADDA_MAA_IBNIHA, solve(null, FATHER to 1, GRANDMOTHER_PAT to 1).unsupported)
        assertEquals(Unsupported.JADD_MA_AL_IKHWA, solve(null, GRANDFATHER to 1, PAT_SISTER to 1).unsupported)
    }
}
