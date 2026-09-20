package app.fiqhlab.packs.faraid

import app.fiqhlab.packs.faraid.Heir.DAUGHTER
import app.fiqhlab.packs.faraid.Heir.FATHER
import app.fiqhlab.packs.faraid.Heir.FULL_BROTHER
import app.fiqhlab.packs.faraid.Heir.FULL_SISTER
import app.fiqhlab.packs.faraid.Heir.GRANDFATHER
import app.fiqhlab.packs.faraid.Heir.GRANDMOTHER_MAT
import app.fiqhlab.packs.faraid.Heir.HUSBAND
import app.fiqhlab.packs.faraid.Heir.MAT_SIBLING
import app.fiqhlab.packs.faraid.Heir.MOTHER
import app.fiqhlab.packs.faraid.Heir.PAT_BROTHER
import app.fiqhlab.packs.faraid.Heir.PAT_SISTER
import app.fiqhlab.packs.faraid.Heir.SON
import app.fiqhlab.packs.faraid.Heir.SON_DAUGHTER
import app.fiqhlab.packs.faraid.Heir.SON_SON
import app.fiqhlab.packs.faraid.Heir.WIFE
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * مسائل معروفة الجواب في كتب الفرائض، وكلّ حالة محسوبة بمصحّها وسهامها.
 * الصيغة: (الورثة) ⇒ المصحّ، وسهام كل رأس.
 */
class FaraidTest {

    private fun solve(vararg h: Pair<Heir, Int>) = Faraid.solve(mapOf(*h))

    /** مسائل الردّ يلزمها مذهبٌ يحسم الخلاف فيه (الحنابلة يردّون)، وبلا مذهبٍ تُعلن (D-035). */
    private fun solveRadd(vararg h: Pair<Heir, Int>) = Faraid.solve(mapOf(*h), Madhhab.HANBALI)

    private fun assertShares(s: Solution, corrected: Long, vararg expected: Pair<Heir, Long>) {
        assertNull("لم تُحلّ: ${s.unsupported}", s.unsupported)
        assertEquals("المصحّ", corrected, s.corrected)
        for ((h, v) in expected) assertEquals("سهم $h", v, s.sharesPerHead[h] ?: 0)
        // حارس: مجموع السهام = المصحّ، فلا سهم يضيع ولا يُخترع
        assertEquals(corrected, s.total())
    }

    // ── الفروض والتعصيب ──────────────────────────────────────────────────────
    @Test fun `زوجة وابن`() =
        assertShares(solve(WIFE to 1, SON to 1), 8, WIFE to 1, SON to 7)

    @Test fun `زوج وابن وبنت`() =
        assertShares(solve(HUSBAND to 1, SON to 1, DAUGHTER to 1), 4, HUSBAND to 1, SON to 2, DAUGHTER to 1)

    @Test fun `بنتان وأم وأب`() =
        assertShares(solve(DAUGHTER to 2, MOTHER to 1, FATHER to 1), 6, DAUGHTER to 2, MOTHER to 1, FATHER to 1)

    @Test fun `بنت وأب وأم — للأب السدس فرضا والباقي تعصيبا`() =
        assertShares(solve(DAUGHTER to 1, FATHER to 1, MOTHER to 1), 6, DAUGHTER to 3, MOTHER to 1, FATHER to 2)

    @Test fun `بنت وبنت ابن وأخت شقيقة — عصبة مع الغير`() =
        assertShares(solve(DAUGHTER to 1, SON_DAUGHTER to 1, FULL_SISTER to 1), 6,
            DAUGHTER to 3, SON_DAUGHTER to 1, FULL_SISTER to 2)

    @Test fun `أم وأخوان لأم وأخ شقيق`() =
        assertShares(solve(MOTHER to 1, MAT_SIBLING to 2, FULL_BROTHER to 1), 6,
            MOTHER to 1, MAT_SIBLING to 1, FULL_BROTHER to 3)

    // ── العمريّتان ───────────────────────────────────────────────────────────
    @Test fun `العمرية الأولى — زوج وأم وأب`() =
        assertShares(solve(HUSBAND to 1, MOTHER to 1, FATHER to 1), 6, HUSBAND to 3, MOTHER to 1, FATHER to 2)

    @Test fun `العمرية الثانية — زوجة وأم وأب`() =
        assertShares(solve(WIFE to 1, MOTHER to 1, FATHER to 1), 4, WIFE to 1, MOTHER to 1, FATHER to 2)

    @Test fun `ولد فالأم سدس لا ثلث الباقي`() =
        assertShares(solve(HUSBAND to 1, MOTHER to 1, FATHER to 1, SON to 1), 12,
            HUSBAND to 3, MOTHER to 2, FATHER to 2, SON to 5)

    // ── العول ────────────────────────────────────────────────────────────────
    @Test fun `زوج وأختان شقيقتان — عالت من ستة إلى سبعة`() {
        val s = solve(HUSBAND to 1, FULL_SISTER to 2)
        assertEquals(6, s.base)
        assertEquals(7, s.awl)
        assertShares(s, 7, HUSBAND to 3, FULL_SISTER to 2)
    }

    @Test fun `المنبرية — زوجة وبنتان وأبوان عالت من أربعة وعشرين إلى سبعة وعشرين`() {
        val s = solve(WIFE to 1, DAUGHTER to 2, FATHER to 1, MOTHER to 1)
        assertEquals(24, s.base)
        assertEquals(27, s.awl)
        assertShares(s, 27, WIFE to 3, DAUGHTER to 8, FATHER to 4, MOTHER to 4)
    }

    @Test fun `الشريحية — زوج وأم وأخت شقيقة عالت من ستة إلى ثمانية`() {
        // الأم لها الثلث لا السدس: الإخوة واحدٌ لا جمع
        val s = solve(HUSBAND to 1, MOTHER to 1, FULL_SISTER to 1)
        assertEquals(6, s.base)
        assertEquals(8, s.awl)
        assertShares(s, 8, HUSBAND to 3, MOTHER to 2, FULL_SISTER to 3)
    }

    @Test fun `زوج وأم وأختان لأب — عالت من ستة إلى ثمانية`() {
        val s = solve(HUSBAND to 1, MOTHER to 1, PAT_SISTER to 2)
        assertEquals(8, s.awl)
        assertShares(s, 8, HUSBAND to 3, MOTHER to 1, PAT_SISTER to 2)
    }

    // ── الردّ ────────────────────────────────────────────────────────────────
    @Test fun `أم وبنت — ردّ`() {
        val s = solveRadd(MOTHER to 1, DAUGHTER to 1)
        assertTrue(s.radd)
        assertEquals(Unsupported.RADD, solve(MOTHER to 1, DAUGHTER to 1).unsupported)   // بلا مذهبٍ يُعلن
        assertShares(s, 4, MOTHER to 1, DAUGHTER to 3)
    }

    @Test fun `زوج وأم — الباقي يُردّ على الأم لا على الزوج`() {
        val s = solveRadd(HUSBAND to 1, MOTHER to 1)
        assertTrue(s.radd)
        assertShares(s, 2, HUSBAND to 1, MOTHER to 1)
    }

    @Test fun `زوج وحده — الردّ على الزوجين خلاف يُعلن`() =
        assertEquals(Unsupported.RADD_ALA_ZAWJ, solve(HUSBAND to 1).unsupported)

    @Test fun `زوجة وبنت وأم — الردّ على غير الزوجة`() {
        val s = solveRadd(WIFE to 1, DAUGHTER to 1, MOTHER to 1)
        assertTrue(s.radd)
        // للزوجة الثمن، والباقي (٧/٨) يُردّ على البنت والأم أرباعاً: ٣ للبنت و١ للأم من كل ٤
        assertShares(s, 32, WIFE to 4, DAUGHTER to 21, MOTHER to 7)
    }

    // ── التصحيح والانكسار ────────────────────────────────────────────────────
    @Test fun `ثلاثة بنين — انكسار على الرؤوس فتصحّ من أربعة وعشرين`() =
        assertShares(solve(WIFE to 1, SON to 3), 24, WIFE to 3, SON to 7)

    @Test fun `زوجتان وأربع بنات وأب وأم`() {
        val s = solve(WIFE to 2, DAUGHTER to 4, FATHER to 1, MOTHER to 1)
        assertEquals(24, s.base)
        assertEquals(27, s.awl)
        assertShares(s, 54, WIFE to 3, DAUGHTER to 8, FATHER to 8, MOTHER to 8)
    }

    // ── الحجب ────────────────────────────────────────────────────────────────
    @Test fun `الابن يحجب الإخوة وبني الابن`() {
        val s = solve(SON to 1, FULL_BROTHER to 1, SON_SON to 1, MAT_SIBLING to 1)
        assertShares(s, 1, SON to 1)
        assertTrue(s.blocked.any { it.heir == FULL_BROTHER && it.by == SON })
        assertTrue(s.blocked.any { it.heir == SON_SON && it.by == SON })
    }

    @Test fun `الأب يحجب الإخوة والجد والجدة لأب`() {
        val s = solve(FATHER to 1, FULL_BROTHER to 2, GRANDFATHER to 1)
        assertShares(s, 1, FATHER to 1)
        assertTrue(s.blocked.any { it.heir == GRANDFATHER && it.by == FATHER })
    }

    @Test fun `الأم تحجب الجدة`() {
        val s = solve(MOTHER to 1, GRANDMOTHER_MAT to 1, SON to 1)
        assertShares(s, 6, MOTHER to 1, SON to 5)
        assertTrue(s.blocked.any { it.heir == GRANDMOTHER_MAT && it.by == MOTHER })
    }

    @Test fun `البنت لا تحجب ولد الأم إلا بكونها فرعا وارثا`() {
        val s = solve(DAUGHTER to 1, MAT_SIBLING to 2, FATHER to 1)
        assertTrue(s.blocked.any { it.heir == MAT_SIBLING })
        assertShares(s, 6, DAUGHTER to 3, FATHER to 3)
    }

    @Test fun `الأخت لأب تأخذ تكملة الثلثين مع شقيقة واحدة`() =
        assertShares(solve(FULL_SISTER to 1, PAT_SISTER to 1, HUSBAND to 1), 7,
            HUSBAND to 3, FULL_SISTER to 3, PAT_SISTER to 1)

    @Test fun `الشقيقتان تحجبان الأخت لأب`() {
        val s = solveRadd(FULL_SISTER to 2, PAT_SISTER to 1, FULL_BROTHER to 0, MOTHER to 1)
        assertTrue(s.blocked.any { it.heir == PAT_SISTER && it.by == FULL_SISTER })
    }

    @Test fun `الأخ لأب يعصّب أخته فلا تُحجب بالشقيقتين`() {
        val s = solve(FULL_SISTER to 2, PAT_SISTER to 1, PAT_BROTHER to 1)
        assertShares(s, 9, FULL_SISTER to 3, PAT_BROTHER to 2, PAT_SISTER to 1)
    }

    // ── ما لا يُدعم: يُعلن ولا يُقرَّب ────────────────────────────────────────
    @Test fun `الجد مع الإخوة يُعلن خلافا لا يُحسب`() =
        assertEquals(Unsupported.JADD_MA_AL_IKHWA, solve(GRANDFATHER to 1, FULL_BROTHER to 1).unsupported)

    @Test fun `المشرّكة تُعلن خلافا`() =
        assertEquals(Unsupported.MUSHARRAKA,
            solve(HUSBAND to 1, MOTHER to 1, MAT_SIBLING to 2, FULL_BROTHER to 1).unsupported)

    @Test fun `لا ورثة`() = assertEquals(Unsupported.NO_HEIRS, solve().unsupported)

    // ── الجد مقام الأب حين لا إخوة ───────────────────────────────────────────
    @Test fun `الجد يقوم مقام الأب إذا لم يكن إخوة`() =
        assertShares(solve(GRANDFATHER to 1, DAUGHTER to 1, MOTHER to 1), 6,
            DAUGHTER to 3, MOTHER to 1, GRANDFATHER to 2)

    // ── بنت الابن ────────────────────────────────────────────────────────────
    @Test fun `بنتان تحجبان بنت الابن إلا بابن ابن يعصّبها`() {
        val s = solveRadd(DAUGHTER to 2, SON_DAUGHTER to 1)
        assertTrue(s.blocked.any { it.heir == SON_DAUGHTER && it.by == DAUGHTER })
        val t = solve(DAUGHTER to 2, SON_DAUGHTER to 1, SON_SON to 1)
        assertShares(t, 9, DAUGHTER to 3, SON_SON to 2, SON_DAUGHTER to 1)
    }
}
