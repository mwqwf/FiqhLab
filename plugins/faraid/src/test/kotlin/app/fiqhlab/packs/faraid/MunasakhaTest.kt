package app.fiqhlab.packs.faraid

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.math.BigInteger
import kotlin.random.Random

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
        // سهامه 7 ومسألته 2 متباينتان: الأولى في 2 كلِّها، وسهامُ الثانية في 7 كلِّها
        assertEquals(Nisba.TABAYUN, m.nisba)
        assertEquals(7L, m.sihamMayyit)
        assertEquals(2L, m.firstMult)
        assertEquals(7L, m.secondMult)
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
        // 4 ينقسم على 4: لا ضربَ في الأولى، ولكلّ ابنٍ في الثانية سهمُه × (4 ÷ 4)
        assertEquals(Nisba.INQISAM, m.nisba)
        assertEquals(1L, m.firstMult)
        assertEquals(1L, m.secondMult)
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

    // ── مسائلُ الكتب بأرقامها: المغني، كتاب الفرائض، ص90 (الورقة 94 في `factory/store/al-mughni.jsonl`) ──

    /**
     * «رجلٌ خلّف امرأةً وبنتاً وأخاً فهي من ثمانية للبنت أربعة، ثم ماتت البنت وتركت زوجاً وأمّاً وابنتين فإنّ
     * مسألتها تعول إلى ثلاثة عشر لا تنقسم عليها سهامُها ولا توافقها، فإذا ضربتَ المسألة الأولى وهي ثمانية في
     * الثانية وهي ثلاثة عشر كانت مائةً وأربعة، فكلُّ من له شيءٌ من الأولى مضروبٌ في ثلاثة عشر، ومن له شيءٌ
     * من ثلاثة عشر مضروبٌ في أربعة.»
     *
     * باليد: الأولى من 8 — للزوجة الثمن 1، وللبنت النصف 4، وللأخ الباقي 3. الثانية من 12 وتعول إلى 13 —
     * للزوج الربع 3، وللأم السدس 2، وللبنتين الثلثان 8 (لكلٍّ 4). سهامُها 4 ومسألتُها 13 متباينتان ⇒
     * الجامعة 8 × 13 = 104: الزوجة 1×13 = 13، والأخ 3×13 = 39؛ والزوج 3×4 = 12، والأم 2×4 = 8، ولكلّ بنتٍ
     * 4×4 = 16. والمجموع 13 + 39 + 12 + 8 + 32 = 104.
     */
    @Test fun `المغني امرأة وبنت وأخ ثم ماتت البنت عن زوج وأم وابنتين من مائة وأربعة`() {
        val first = mapOf(Heir.WIFE to 1, Heir.DAUGHTER to 1, Heir.FULL_BROTHER to 1)
        val second = mapOf(Heir.HUSBAND to 1, Heir.MOTHER to 1, Heir.DAUGHTER to 2)
        val m = Munasakhat.solve(first, Heir.DAUGHTER, second)   // لا خلافَ فيهما: تُحسب بلا مذهب
        assertTrue(m.solved)
        assertEquals(8L, m.first.corrected)
        assertEquals(4L, m.sihamMayyit)
        assertEquals(12L, m.second.base)
        assertEquals(13L, m.second.awl)
        assertEquals(13L, m.second.corrected)
        assertEquals(Nisba.TABAYUN, m.nisba)
        assertEquals(13L, m.firstMult)
        assertEquals(4L, m.secondMult)
        assertEquals(104L, m.jamia)
        assertEquals(mapOf(Heir.WIFE to 13L, Heir.FULL_BROTHER to 39L), m.firstShares)
        assertEquals(mapOf(Heir.HUSBAND to 12L, Heir.MOTHER to 8L, Heir.DAUGHTER to 16L), m.secondShares)
        assertEquals(104L, Munasakhat.total(m, first, Heir.DAUGHTER, second))
    }

    /**
     * «زوجٌ وأمٌّ وستُّ أخواتٍ مفترقات، ماتت إحدى الأختين من الأم وخلّفت مَن خلّفت: فالأولى من عشرة والثانية
     * من ستة لأنها خلّفت أمّاً وأختاً لأبوين وأختين من أم، تضربها في الأولى تكن ستين ومنها تصحّ.»
     *
     * باليد: الأولى من 6 وتعول إلى 10 — للزوج النصف 3، وللأم السدس 1، وللشقيقتين الثلثان 4 (لكلٍّ 2)،
     * والأختان لأبٍ محجوبتان بالشقيقتين، وللأختين لأمٍّ الثلث 2 (لكلٍّ 1). سهامُ الميّتة 1. الثانية من 6 —
     * لأمّها السدس 1، ولأختها لأبويها (الأخت لأمٍّ الباقية) النصف 3، ولأختيها لأمّها (الشقيقتين في الأولى)
     * الثلث 2. فالواحدُ يباين الستّة ⇒ الجامعة 10 × 6 = 60: الزوج 18، والأم 6، ولكلّ شقيقةٍ 12، والأخت لأمٍّ
     * الباقية 6؛ ومن الثانية × 1: الأم 1، والأخت لأبوين 3، ولكلّ أختٍ لأمٍّ 1. والمجموع 60.
     */
    @Test fun `المغني زوج وأم وست أخوات مفترقات ثم ماتت أخت لأم من ستين`() {
        val first = mapOf(Heir.HUSBAND to 1, Heir.MOTHER to 1, Heir.FULL_SISTER to 2, Heir.PAT_SISTER to 2, Heir.MAT_SIBLING to 2)
        val second = mapOf(Heir.MOTHER to 1, Heir.FULL_SISTER to 1, Heir.MAT_SIBLING to 2)
        val m = Munasakhat.solve(first, Heir.MAT_SIBLING, second)
        assertTrue(m.solved)
        assertEquals(6L, m.first.base)
        assertEquals(10L, m.first.awl)
        assertEquals(10L, m.first.corrected)
        assertEquals(1L, m.sihamMayyit)
        assertEquals(6L, m.second.corrected)
        assertEquals(Nisba.TABAYUN, m.nisba)
        assertEquals(60L, m.jamia)
        assertEquals(mapOf(Heir.HUSBAND to 18L, Heir.MOTHER to 6L, Heir.FULL_SISTER to 12L, Heir.MAT_SIBLING to 6L), m.firstShares)
        assertTrue("الأختان لأبٍ محجوبتان: لا سهمَ لهما", Heir.PAT_SISTER !in m.firstShares)
        assertEquals(mapOf(Heir.MOTHER to 1L, Heir.FULL_SISTER to 3L, Heir.MAT_SIBLING to 1L), m.secondShares)
        assertEquals(60L, Munasakhat.total(m, first, Heir.MAT_SIBLING, second))
    }

    /**
     * **المأمونيّة** (المغني الموضعُ نفسُه): «أبوان وابنتان لم تنقسم التركة حتى ماتت إحدى البنتين: إن كان الميت
     * الأول رجلاً فالأب جدٌّ وارثٌ في الثانية لأنه أبو أب، وتصحّ المسألتان من أربعةٍ وخمسين؛ وإن كان الميت الأول
     * امرأةً فالأب أبو الأمّ في الثانية لا يرث لأنه من ذوي الأرحام، وتصحّ المسألتان من اثني عشر.» (سأل عنها
     * المأمونُ يحيى بنَ أكثم حين أراد توليته القضاء فقال: مَن الميّتُ الأوّل؟)
     *
     * باليد — الميّتُ الأوّل رجل، على مذهب أحمد (مذهبُ صاحب المغني، والجدُّ مع الأخت مقاسمةً):
     *  ١. الأولى من 6: للأب السدس 1، وللأم السدس 1، وللبنتين الثلثان 4 (لكلٍّ 2). سهامُ الميّتة 2.
     *  ٢. الثانية: جدُّها أبو أبيها، وجدّتُها أمُّ أبيها، وأختُها الشقيقة — للجدّة السدس 1 من 6، والباقي 5 بين الجدّ
     *     والأخت للذكر مثلُ حظّ الأنثيين (المقاسمةُ أحظُّ له: 10/18 فوق ثلث الباقي 5/18 والسدس 3/18) لا ينقسم
     *     على 3 ويباينها ⇒ تصحّ من 18: الجدّة 3، والجدّ 10، والأخت 5.
     *  ٣. سهامُها 2 ومسألتُها 18 تتوافقان بالنصف: وفقُ المسألة 9، ووفقُ السهام 1.
     *  ٤. الجامعة 6 × 9 = 54: من الأولى × 9 — الأب 9، والأم 9، والبنت الباقية 18؛ ومن الثانية × 1 — الجدّة 3،
     *     والجدّ 10، والأخت 5. فيجتمع للأب 19، وللأم 12، وللبنت 23 = 54.
     */
    @Test fun `المأمونية الميت الأول رجل من أربعة وخمسين`() {
        val first = mapOf(Heir.FATHER to 1, Heir.MOTHER to 1, Heir.DAUGHTER to 2)
        val second = mapOf(Heir.GRANDFATHER to 1, Heir.GRANDMOTHER_PAT to 1, Heir.FULL_SISTER to 1)
        val m = Munasakhat.solve(first, Heir.DAUGHTER, second, Madhhab.HANBALI)
        assertTrue(m.solved)
        assertEquals(6L, m.first.corrected)
        assertEquals(2L, m.sihamMayyit)
        assertEquals(6L, m.second.base)
        assertEquals(18L, m.second.corrected)
        assertEquals(mapOf(Heir.GRANDMOTHER_PAT to 3L, Heir.GRANDFATHER to 10L, Heir.FULL_SISTER to 5L), m.second.sharesPerHead)
        assertTrue(Khilaf.JADD_MUQASAMA in m.second.khilaf)
        assertEquals(Nisba.TAWAFUQ, m.nisba)
        assertEquals(2L, m.wafq)
        assertEquals(9L, m.firstMult)
        assertEquals(1L, m.secondMult)
        assertEquals(54L, m.jamia)
        assertEquals(mapOf(Heir.FATHER to 9L, Heir.MOTHER to 9L, Heir.DAUGHTER to 18L), m.firstShares)
        assertEquals(mapOf(Heir.GRANDMOTHER_PAT to 3L, Heir.GRANDFATHER to 10L, Heir.FULL_SISTER to 5L), m.secondShares)
        // مَن في المسألتين هم أنفسُهم: الأب = الجدّ، والأم = الجدّة، والبنت الباقية = الأخت
        val fs = m.firstShares
        val ss = m.secondShares
        assertEquals(listOf(19L, 12L, 23L), listOf(fs.getValue(Heir.FATHER) + ss.getValue(Heir.GRANDFATHER),
            fs.getValue(Heir.MOTHER) + ss.getValue(Heir.GRANDMOTHER_PAT), fs.getValue(Heir.DAUGHTER) + ss.getValue(Heir.FULL_SISTER)))
        assertEquals(54L, Munasakhat.total(m, first, Heir.DAUGHTER, second))
        // والمالكيّةُ والشافعيّةُ على قول زيدٍ كذلك؛ وعند الحنفيّة يحجب الجدُّ الأختَ: الثانية من 6 ⇒ الجامعة 18
        for (md in listOf(Madhhab.MALIKI, Madhhab.SHAFII)) assertEquals(54L, Munasakhat.solve(first, Heir.DAUGHTER, second, md).jamia)
        val h = Munasakhat.solve(first, Heir.DAUGHTER, second, Madhhab.HANAFI)
        assertEquals(6L, h.second.corrected)
        assertEquals(Nisba.TAWAFUQ, h.nisba)
        assertEquals(18L, h.jamia)
        assertEquals(mapOf(Heir.GRANDMOTHER_PAT to 1L, Heir.GRANDFATHER to 5L), h.secondShares)
        // وبلا مذهبٍ: الجدُّ مع الأخت موضعُ خلافٍ يُعلن ولا يُقرَّب
        val n = Munasakhat.solve(first, Heir.DAUGHTER, second)
        assertFalse(n.solved)
        assertEquals(Unsupported.JADD_MA_AL_IKHWA, n.unsupported)
        assertNull(n.nisba)
        assertTrue(n.shares.isEmpty())
    }

    /**
     * والمأمونيّة والميّتُ الأوّل امرأة: «الأب أبو الأمّ في الثانية لا يرث لأنه من ذوي الأرحام، وتصحّ المسألتان
     * من اثني عشر.» باليد على مذهب أحمد: الثانية — لجدّتها أمِّ أمِّها السدس، ولأختها النصف، ولا عاصب ⇒ يُردّ
     * الباقي عليهما بنسبة فرضيهما (1 : 3) فتصحّ من 4: الجدّة 1، والأخت 3؛ وأبو الأمّ لا يرث مع ذوات الفروض.
     * سهامُها 2 ومسألتُها 4 تتوافقان بالنصف ⇒ الجامعة 6 × 2 = 12: الأب 2، والأم 2، والبنت 4؛ والجدّة 1، والأخت 3.
     */
    @Test fun `المأمونية الميت الأول امرأة من اثني عشر`() {
        val first = mapOf(Heir.FATHER to 1, Heir.MOTHER to 1, Heir.DAUGHTER to 2)
        val second = mapOf(Heir.MAT_GRANDFATHER to 1, Heir.GRANDMOTHER_MAT to 1, Heir.FULL_SISTER to 1)
        val m = Munasakhat.solve(first, Heir.DAUGHTER, second, Madhhab.HANBALI)
        assertTrue(m.solved)
        assertEquals(4L, m.second.corrected)
        assertTrue(m.second.radd)
        assertTrue("أبو الأمّ من ذوي الأرحام لا يرث هنا", m.second.blocked.any { it.heir == Heir.MAT_GRANDFATHER })
        assertEquals(Nisba.TAWAFUQ, m.nisba)
        assertEquals(2L, m.firstMult)
        assertEquals(1L, m.secondMult)
        assertEquals(12L, m.jamia)
        assertEquals(mapOf(Heir.FATHER to 2L, Heir.MOTHER to 2L, Heir.DAUGHTER to 4L), m.firstShares)
        assertEquals(mapOf(Heir.GRANDMOTHER_MAT to 1L, Heir.FULL_SISTER to 3L), m.secondShares)
        assertEquals(12L, Munasakhat.total(m, first, Heir.DAUGHTER, second))
        // وعند الشافعيّة لا ردّ: الفاضلُ في الثانية لبيت المال (6: الجدّة 1، والأخت 3، وبيت المال 2) ⇒ الجامعة 18
        val s = Munasakhat.solve(first, Heir.DAUGHTER, second, Madhhab.SHAFII)
        assertEquals(18L, s.jamia)
        assertEquals(2L, s.baytAlMal)
        assertEquals(18L, Munasakhat.total(s, first, Heir.DAUGHTER, second))
    }

    @Test fun `الأولى بلا مذهب في موضع خلاف تعلن ولا ترمي`() {
        // جدٌّ وأخٌ وأختٌ ثمّ مات الأخ: الأولى نفسُها موضعُ خلاف — يُعلن رمزُها ولا يُرمى استثناء
        val first = mapOf(Heir.GRANDFATHER to 1, Heir.FULL_BROTHER to 1, Heir.FULL_SISTER to 1)
        val m = Munasakhat.solve(first, Heir.FULL_BROTHER, mapOf(Heir.SON to 1))
        assertFalse(m.solved)
        assertEquals(Unsupported.JADD_MA_AL_IKHWA, m.unsupported)
        assertEquals(0L, m.sihamMayyit)
        assertTrue(m.shares.isEmpty())
        val chain = MunasakhatMutaaddida.solve(first, listOf(Heir.FULL_BROTHER to mapOf(Heir.SON to 1)))
        assertEquals(Unsupported.JADD_MA_AL_IKHWA, chain.unsupported)
    }

    @Test fun `قسمة المال بسهام الجامعة كسرا دقيقا والموقوف مع بيت المال يعلن`() {
        // المغني الأوّل (104) بتركةٍ 1000.00: كلُّ رأسٍ = 100000 × سهمُه ÷ 104، والمجموعُ = المالُ بلا باقٍ
        val first = mapOf(Heir.WIFE to 1, Heir.DAUGHTER to 1, Heir.FULL_BROTHER to 1)
        val second = mapOf(Heir.HUSBAND to 1, Heir.MOTHER to 1, Heir.DAUGHTER to 2)
        val m = Munasakhat.solve(first, Heir.DAUGHTER, second)
        val tr = TarikaSolver.solve(first, Tarika(BigInteger.valueOf(100_000)))
        val mal = Munasakhat.mal(m, tr)!!
        assertNull(mal.unsupported)
        assertEquals(BigFraction.of(100_000L * 13, 104), mal.perHead["first:WIFE"])
        assertEquals(BigFraction.of(100_000L * 16, 104), mal.perHead["second:DAUGHTER"])
        val heads = mapOf("first:WIFE" to 1, "first:FULL_BROTHER" to 1, "second:HUSBAND" to 1, "second:MOTHER" to 1, "second:DAUGHTER" to 2)
        assertEquals(BigFraction.of(100_000), mal.perHead.entries.map { (k, v) -> v * (heads[k] ?: 1).toLong() }.sumExact())
        assertTrue(mal.refusedPerHead.values.all { it.isZero })
        // استغراقُ الدين: لا قسمة
        assertNull(Munasakhat.mal(m, TarikaSolver.solve(first, Tarika(BigInteger.TEN, debts = BigInteger.TEN))))
        // موقوفٌ على الإجازة وفي الجامعة بيتُ مال (من الثانية عند الشافعيّة): يُعلن ولا يُقسم
        val f2 = mapOf(Heir.FATHER to 1, Heir.MOTHER to 1, Heir.DAUGHTER to 2)
        val s2 = mapOf(Heir.MAT_GRANDFATHER to 1, Heir.GRANDMOTHER_MAT to 1, Heir.FULL_SISTER to 1)
        val ms = Munasakhat.solve(f2, Heir.DAUGHTER, s2, Madhhab.SHAFII)
        val trs = TarikaSolver.solve(f2, Tarika(BigInteger.valueOf(900), wasaya = listOf(Wasiyya(BigInteger.valueOf(600)))), Madhhab.SHAFII)
        assertTrue(trs.solved && trs.mawquf.isPositive)
        assertEquals(TarikaUnsupported.WASIYYA_MAA_BAYT_AL_MAL, Munasakhat.mal(ms, trs)!!.unsupported)
    }

    /** الشرحُ بخطوات كتاب الفرائض: الأولى ← سهامُ الميّت ← الثانية بخلافها ← النسبة ← الجامعة ← الضرب ← السهام. */
    @Test fun `شرح المناسخة بخطوات كتب الفرائض`() = explainSteps()

    private fun explainSteps() {
        val first = mapOf(Heir.FATHER to 1, Heir.MOTHER to 1, Heir.DAUGHTER to 2)
        val second = mapOf(Heir.GRANDFATHER to 1, Heir.GRANDMOTHER_PAT to 1, Heir.FULL_SISTER to 1)
        val x = FaraidExplain.explainMunasakha(first, Heir.DAUGHTER, second, Madhhab.HANBALI)
        val keys = x.map { it.textKey }
        val order = listOf("faraid_step_munasakha_ula", "faraid_step_munasakha_mayyit", "faraid_step_munasakha_thaniya",
            "faraid_step_khilaf", "faraid_step_munasakha_tawafuq", "faraid_step_munasakha_jamia", "faraid_step_munasakha_darb",
            "faraid_step_munasakha_sahm_ula", "faraid_step_munasakha_sahm_thaniya")
        val at = order.map { keys.indexOf(it) }
        assertTrue("$keys", at.all { it >= 0 } && at == at.sorted())
        assertEquals(listOf("faraid_heir_daughter", "2", "6"), x.single { it.textKey == "faraid_step_munasakha_mayyit" }.args)
        assertEquals(listOf("2", "18", "faraid_wafq_2", "9", "1"), x.single { it.textKey == "faraid_step_munasakha_tawafuq" }.args)
        assertEquals(listOf("6", "9", "54"), x.single { it.textKey == "faraid_step_munasakha_jamia" }.args)
        assertEquals(listOf("9", "1"), x.single { it.textKey == "faraid_step_munasakha_darb" }.args)
        // سهمُ كلّ رأسٍ من الجامعة بضربه: البنت الباقية 2 × 9 = 18، والجدّ 10 × 1 = 10
        assertEquals(listOf("faraid_heir_daughter", "2", "9", "18"), x.first { it.textKey == "faraid_step_munasakha_sahm_ula" }.args)
        assertEquals(listOf("faraid_heir_grandfather", "10", "1", "10"), x.first { it.textKey == "faraid_step_munasakha_sahm_thaniya" }.args)
        assertEquals(Khilaf.JADD_MUQASAMA, x.single { it.textKey == "faraid_step_khilaf" }.khilaf)
        assertTrue(x.all { it.claimRef == null })                // ⛔ لا إحالة قبل M5.3
        // وبلا مذهب: يقف الشرحُ عند امتناع الثانية بسببه
        assertEquals("faraid_step_unsupported_jadd_ma_al_ikhwa", FaraidExplain.explainMunasakha(first, Heir.DAUGHTER, second).last().textKey)
        // والتباينُ والانقسامُ بمفتاحيهما، والوفقُ فوق العشرة «بجزءٍ من»
        assertTrue(FaraidExplain.explainMunasakha(mapOf(Heir.WIFE to 1, Heir.SON to 2), Heir.SON,
            mapOf(Heir.DAUGHTER to 1, Heir.FULL_BROTHER to 1)).any { it.textKey == "faraid_step_munasakha_tabayun" })
        assertTrue(FaraidExplain.explainMunasakha(mapOf(Heir.FATHER to 1, Heir.MOTHER to 1, Heir.SON to 1), Heir.SON,
            mapOf(Heir.SON to 4)).any { it.textKey == "faraid_step_munasakha_inqisam" })
        // ولا سهمَ له (أخٌ محجوبٌ بالابن): لا مناسخة
        val la = FaraidExplain.explainMunasakha(mapOf(Heir.SON to 1, Heir.FULL_BROTHER to 1), Heir.FULL_BROTHER, mapOf(Heir.SON to 1))
        assertEquals("faraid_step_munasakha_la_sahm", la.last().textKey)
    }

    /** خصائصُ على مناسخاتٍ مولَّدة بكلّ مذهب: لا سهمَ يضيع، والنسبةُ والضربُ كما في الكتب، والمالُ يُستوفى. */
    @Test fun `خصائص المناسخة على مسائل مولدة`() = properties()

    // ⛔ الجسمُ في دالّةٍ باسمٍ لاتينيّ (انظر `DifferentialExportTest`): الدوالُّ المضمَّنة داخل دالّةٍ باسمٍ عربيّ
    //    تولّد أصنافاً بأسماءٍ عربيّة تسقط حين لا يكون ترميزُ نظام الملفات UTF-8.
    private fun properties() {
        val rnd = Random(1438)
        val pool = Heir.entries.filter { it.group != HeirGroup.SPECIAL && it != Heir.DHU_RAHM && it != Heir.JADDA_BAIDA }
        val single = setOf(Heir.HUSBAND, Heir.FATHER, Heir.MOTHER, Heir.GRANDFATHER, Heir.GRANDMOTHER_MAT,
            Heir.GRANDMOTHER_PAT, Heir.MAT_GRANDFATHER)
        fun estate(): Estate {
            val e = List(rnd.nextInt(1, 5)) { pool[rnd.nextInt(pool.size)] }.associateWith { rnd.nextInt(1, 4) }.toMutableMap()
            if (Heir.HUSBAND in e && Heir.WIFE in e) e.remove(Heir.WIFE)
            e.keys.filter { it in single }.forEach { e[it] = 1 }
            return e
        }
        var solved = 0
        val seen = mutableSetOf<Nisba>()
        val textKeys = FaraidExplain.allTextKeys()
        repeat(3_000) {
            val first = estate()
            val second = estate()
            val deceased = first.keys.toList()[rnd.nextInt(first.size)]
            for (md in listOf<Madhhab?>(null) + Madhhab.entries) {
                // كلُّ مفتاحٍ يكتبه شرحُ المناسخة (ووسائطُه المفاتيح) له نصٌّ معلَن
                for (e in FaraidExplain.explainMunasakha(first, deceased, second, md)) {
                    assertTrue("مفتاح بلا نصّ: ${e.textKey}", e.textKey in textKeys)
                    e.args.filter { it.startsWith("faraid_") || it.startsWith("madhhab_") }.flatMap { it.split(',') }
                        .forEach { assertTrue("وسيط بلا نصّ: $it", it in textKeys) }
                }
                val s1 = Faraid.solve(first, md)
                if (s1.solved && (s1.sharesPerHead[deceased] ?: 0L) == 0L) continue   // لا سهمَ له: لا مناسخة
                val m = Munasakhat.solve(first, deceased, second, md)
                if (!m.solved) {
                    assertTrue(m.shares.isEmpty() && m.unsupported != null)
                    continue
                }
                solved++
                seen += m.nisba!!
                assertEquals("$first $deceased $second $md", m.jamia, Munasakhat.total(m, first, deceased, second))
                assertEquals(m.first.corrected * m.firstMult, m.jamia)
                // سهامُ الميّت مضروبةً فيما ضُربت فيه الأولى = مسألتُه مضروبةً فيما ضُربت فيه سهامُ ورثته
                assertEquals(m.sihamMayyit * m.firstMult, m.second.corrected * m.secondMult)
                when (m.nisba) {
                    Nisba.INQISAM -> {
                        assertEquals(0L, m.sihamMayyit % m.second.corrected)
                        assertEquals(1L, m.firstMult)
                    }
                    Nisba.TAWAFUQ -> assertTrue(m.wafq > 1 && m.firstMult < m.second.corrected)
                    else -> {
                        assertEquals(1L, m.wafq)
                        assertEquals(m.second.corrected, m.firstMult)
                    }
                }
                for ((h, v) in m.firstShares) assertEquals(m.first.sharesPerHead.getValue(h) * m.firstMult, v)
                for ((h, v) in m.secondShares) assertEquals(m.second.sharesPerHead.getValue(h) * m.secondMult, v)
                // والمالُ يُستوفى بلا باقٍ ولا تقريب
                val money = BigFraction.of(BigInteger.valueOf(rnd.nextLong(1, 1_000_000_000)))
                val total = m.divide(money).entries.map { (k, v) ->
                    if (k == Munasakhat.BAYT_AL_MAL) v else {
                        val (which, name) = k.split(":")
                        val h = Heir.valueOf(name)
                        val heads = if (which == "first") (first[h] ?: 0) - (if (h == deceased) 1 else 0) else (second[h] ?: 0)
                        v * heads.toLong()
                    }
                }.sumExact()
                assertEquals(money, total)
            }
        }
        assertTrue("عيّنة صغيرة: $solved", solved > 3_000)
        assertEquals("لم تُختبر النسبُ الثلاث: $seen", Nisba.entries.toSet(), seen)
    }
}
