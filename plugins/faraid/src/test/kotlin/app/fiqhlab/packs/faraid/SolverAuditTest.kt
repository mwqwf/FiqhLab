package app.fiqhlab.packs.faraid

import app.fiqhlab.packs.faraid.Heir.DAUGHTER
import app.fiqhlab.packs.faraid.Heir.FULL_BROTHER
import app.fiqhlab.packs.faraid.Heir.FULL_SISTER
import app.fiqhlab.packs.faraid.Heir.GRANDFATHER
import app.fiqhlab.packs.faraid.Heir.HUSBAND
import app.fiqhlab.packs.faraid.Heir.MAT_SIBLING
import app.fiqhlab.packs.faraid.Heir.MOTHER
import app.fiqhlab.packs.faraid.Heir.PAT_BROTHER
import app.fiqhlab.packs.faraid.Heir.SON
import app.fiqhlab.packs.faraid.Heir.SON_DAUGHTER
import app.fiqhlab.packs.faraid.Heir.SON_SON
import app.fiqhlab.packs.faraid.Heir.SON_SON_LOWER
import app.fiqhlab.packs.faraid.Heir.WIFE
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** ما كشفه تدقيقُ الحلّال بحالاتٍ حدّيةٍ مشتقّةٍ استقلالاً (2026-09-29). */
class SolverAuditTest {

    private fun share(s: Solution, h: Heir) = s.sharesPerHead[h] ?: 0L

    @Test fun `المالكية عند مالك يأخذ الجد الثلث ويسقط الأخ لأب`() {
        val s = Faraid.solve(mapOf(HUSBAND to 1, MOTHER to 1, GRANDFATHER to 1, MAT_SIBLING to 2, PAT_BROTHER to 1), Madhhab.MALIKI)
        assertEquals(6, s.corrected)
        assertEquals(3L, share(s, HUSBAND)); assertEquals(1L, share(s, MOTHER)); assertEquals(2L, share(s, GRANDFATHER))
        assertEquals(0L, share(s, PAT_BROTHER))
        assertTrue(Khilaf.MALIKIYYA in s.khilaf)
        assertEquals(s.corrected, s.total())
    }

    @Test fun `شبه المالكية بالشقيق عند مالك`() {
        val s = Faraid.solve(mapOf(HUSBAND to 1, MOTHER to 1, GRANDFATHER to 1, MAT_SIBLING to 2, FULL_BROTHER to 1), Madhhab.MALIKI)
        assertEquals(2L, share(s, GRANDFATHER)); assertEquals(0L, share(s, FULL_BROTHER))
    }

    @Test fun `لا مالكية مع الفرع الوارث والجد لا ينقص عن السدس`() {
        // كشفته المقارنة التفاضلية MW.4: زوجٌ وبنتٌ وأمٌّ وجدٌّ وولدا أمٍّ وأخٌ شقيق عند مالك
        val s = Faraid.solve(
            mapOf(HUSBAND to 1, DAUGHTER to 1, MOTHER to 1, GRANDFATHER to 1, MAT_SIBLING to 2, FULL_BROTHER to 1),
            Madhhab.MALIKI,
        )
        assertEquals(13, s.corrected)
        assertEquals(3L, share(s, HUSBAND)); assertEquals(6L, share(s, DAUGHTER)); assertEquals(2L, share(s, MOTHER))
        assertEquals(2L, share(s, GRANDFATHER)); assertEquals(0L, share(s, FULL_BROTHER)); assertEquals(0L, share(s, MAT_SIBLING))
        assertTrue(Khilaf.MALIKIYYA !in s.khilaf)
        assertEquals(s.corrected, s.total())
    }

    @Test fun `المالكية عند غير مالك على قول زيد`() {
        val s = Faraid.solve(mapOf(HUSBAND to 1, MOTHER to 1, GRANDFATHER to 1, MAT_SIBLING to 2, PAT_BROTHER to 1), Madhhab.SHAFII)
        assertEquals(1L, share(s, GRANDFATHER)); assertEquals(1L, share(s, PAT_BROTHER))
        assertTrue(Khilaf.MALIKIYYA !in s.khilaf)
    }

    @Test fun `أصل زوجة وجد وأخ أربعة وتصح من ثمانية`() {
        val s = Faraid.solve(mapOf(WIFE to 1, GRANDFATHER to 1, FULL_BROTHER to 1), Madhhab.HANBALI)
        assertEquals(4, s.base); assertEquals(8, s.corrected)
        assertTrue(FaraidExplain.explain(mapOf(WIFE to 1, GRANDFATHER to 1, FULL_BROTHER to 1), Madhhab.HANBALI)
            .any { it.textKey == "faraid_step_tashih" })
    }

    @Test fun `الخرقاء أصلها ثلاثة وتصح من تسعة`() {
        val s = Faraid.solve(mapOf(MOTHER to 1, GRANDFATHER to 1, FULL_SISTER to 1), Madhhab.SHAFII)
        assertEquals(3, s.base); assertEquals(9, s.corrected)
    }

    @Test fun `العصبة وحدهم أصلها عدد رؤوسهم`() {
        assertEquals(3, Faraid.solve(mapOf(SON to 3)).base)
        assertEquals(3, Faraid.solve(mapOf(SON to 1, DAUGHTER to 1)).base)
    }

    @Test fun `القريب المبارك لا يعصّب بنت الابن ذات الفرض`() {
        val s = Faraid.solve(mapOf(SON_DAUGHTER to 1, SON_SON_LOWER to 1))
        assertEquals(1L * s.corrected, 2L * share(s, SON_DAUGHTER))   // لها النصف
        val two = Faraid.solve(mapOf(SON_DAUGHTER to 2, SON_SON_LOWER to 1))
        assertEquals(2L * two.corrected, 3L * 2 * share(two, SON_DAUGHTER))   // لهما الثلثان
    }

    @Test fun `القريب المبارك يعصّبها حين تستغرق البنات الثلثين`() {
        val s = Faraid.solve(mapOf(DAUGHTER to 2, SON_DAUGHTER to 1, SON_SON_LOWER to 1))
        assertEquals(9, s.corrected)
        assertEquals(3L, share(s, DAUGHTER)); assertEquals(2L, share(s, SON_SON_LOWER)); assertEquals(1L, share(s, SON_DAUGHTER))
    }

    @Test fun `ابن الابن يحجب الأنزل منه`() {
        val s = Faraid.solve(mapOf(SON_SON to 1, SON_SON_LOWER to 1))
        assertTrue(s.blocked.any { it.heir == SON_SON_LOWER && it.by == SON_SON })
    }
}
