package app.fiqhlab.packs.faraid

import app.fiqhlab.packs.faraid.Heir.DAUGHTER
import app.fiqhlab.packs.faraid.Heir.FULL_BROTHER
import app.fiqhlab.packs.faraid.Heir.FULL_SISTER
import app.fiqhlab.packs.faraid.Heir.HUSBAND
import app.fiqhlab.packs.faraid.Heir.MOTHER
import app.fiqhlab.packs.faraid.Heir.SON
import app.fiqhlab.packs.faraid.Heir.SON_DAUGHTER
import app.fiqhlab.packs.faraid.Heir.WIFE
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.random.Random

/**
 * M5.1 بالتقدير: الخنثى المشكل، والحمل، والمفقود. كلُّ رقمٍ هنا محسوبٌ يدوياً بالأحوال والجامعة
 * كما في كتب الفرائض، ثم يُقارَن بالحلّال — لا العكس.
 */
class TaqdirTest {

    private fun check(
        t: TaqdirSolution, estate: Estate, jamia: Long, given: Map<Heir, Long>, majhul: Long, mawquf: Long,
    ) {
        assertTrue("لم تُحلّ: ${t.unsupported}", t.solved)
        assertEquals("الجامعة", jamia, t.jamia)
        given.forEach { (h, v) -> assertEquals("عطاء $h", v, t.given[h]) }
        assertEquals("عطاء المجهول", majhul, t.majhulGiven)
        assertEquals("الموقوف", mawquf, t.mawquf)
        assertEquals("السهام لا تستوفي الجامعة", t.jamia, t.total(estate))
    }

    // ── الخنثى المشكل ─────────────────────────────────────────────────────────────
    private val ibnWaKhuntha = mapOf(SON to 1)
    private val khunthaWalad = KhunthaMushkil(Jiha.WALAD)

    @Test fun `ابنٌ وولدٌ خنثى عند الشافعية — الأضرّ ويوقف السدس`() {
        // ذكراً: من 2 (1·1) · أنثى: من 3 (2·1) · الجامعة 6: للابن 3 وللخنثى 2 ويوقف 1
        val t = Taqdir.solve(ibnWaKhuntha, khunthaWalad, Madhhab.SHAFII)
        check(t, ibnWaKhuntha, 6, mapOf(SON to 3), 2, 1)
        assertEquals(listOf(Khilaf.KHUNTHA_AKHDHAR), t.khilaf)
    }

    @Test fun `ابنٌ وولدٌ خنثى عند المالكية — نصف النصيبين من اثني عشر`() {
        // الجامعة 6 × حالين = 12: للابن 3+4 = 7، وللخنثى 3+2 = 5
        check(Taqdir.solve(ibnWaKhuntha, khunthaWalad, Madhhab.MALIKI), ibnWaKhuntha, 12, mapOf(SON to 7), 5, 0)
    }

    @Test fun `ابنٌ وولدٌ خنثى عند الحنفية — أسوأ حاليه أنثى بلا إيقاف`() {
        val t = Taqdir.solve(ibnWaKhuntha, khunthaWalad, Madhhab.HANAFI)
        check(t, ibnWaKhuntha, 3, mapOf(SON to 2), 1, 0)
        assertEquals(TaqdirMethod.ASWA_AL_HALAYN, t.method)
    }

    @Test fun `الحنابلة بحسب رجاء الاتضاح ولا يُحسم بلا بيانه`() {
        check(Taqdir.solve(ibnWaKhuntha, KhunthaMushkil(Jiha.WALAD, true), Madhhab.HANBALI), ibnWaKhuntha, 6, mapOf(SON to 3), 2, 1)
        check(Taqdir.solve(ibnWaKhuntha, KhunthaMushkil(Jiha.WALAD, false), Madhhab.HANBALI), ibnWaKhuntha, 12, mapOf(SON to 7), 5, 0)
        assertEquals(Unsupported.KHUNTHA, Taqdir.solve(ibnWaKhuntha, khunthaWalad, Madhhab.HANBALI).unsupported)
    }

    @Test fun `بلا مذهب — الأقلّ المتيقَّن ويوقف الباقي ولا خلاف يُحسم`() {
        val t = Taqdir.solve(ibnWaKhuntha, khunthaWalad)
        check(t, ibnWaKhuntha, 6, mapOf(SON to 3), 2, 1)
        assertTrue(t.khilaf.isEmpty())
    }

    @Test fun `زوجٌ وأمٌّ وخنثى شقيق في المذاهب الثلاثة`() {
        val e = mapOf(HUSBAND to 1, MOTHER to 1)
        val k = KhunthaMushkil(Jiha.SHAQIQ)
        // ذكراً: من 6 (3·2·1) · أنثى: تعول إلى 8 (3·2·3) · الجامعة 24
        check(Taqdir.solve(e, k, Madhhab.SHAFII), e, 24, mapOf(HUSBAND to 9, MOTHER to 6), 4, 5)
        check(Taqdir.solve(e, k, Madhhab.HANAFI), e, 6, mapOf(HUSBAND to 3, MOTHER to 2), 1, 0)
        check(Taqdir.solve(e, k, Madhhab.MALIKI), e, 48, mapOf(HUSBAND to 21, MOTHER to 14), 13, 0)
    }

    // ── الحمل ────────────────────────────────────────────────────────────────────
    private val zawjaWaIbn = mapOf(WIFE to 1, SON to 1)
    private val hamlWalad = Haml(Jiha.WALAD)

    @Test fun `زوجةٌ حاملٌ وابن عند الحنابلة — ذكران أوفر فللابن ثلث الباقي`() {
        // الأحوال: ميّت 8 · ذكر 16 · أنثى 24 · ذكران 24 · أنثيان 32 · ذكر وأنثى 40 ⇒ الجامعة 480
        val t = Taqdir.solve(zawjaWaIbn, hamlWalad, Madhhab.HANBALI)
        check(t, zawjaWaIbn, 480, mapOf(WIFE to 60, SON to 140), 0, 280)
        assertEquals(6, t.ahwal.size)
        assertEquals(listOf(Khilaf.HAML_ITHNAN), t.khilaf)
    }

    @Test fun `وعند الحنفية يوقف نصيب واحد`() {
        // ميّت 8 · ذكر 16 · أنثى 24 ⇒ 48: للزوجة 6 وللابن 21 (نصف الباقي) ويوقف 21
        check(Taqdir.solve(zawjaWaIbn, hamlWalad, Madhhab.HANAFI), zawjaWaIbn, 48, mapOf(WIFE to 6, SON to 21), 0, 21)
    }

    @Test fun `وعند الشافعية لا حدّ لعدده فلا يُعطى الابن شيئاً`() {
        val t = Taqdir.solve(zawjaWaIbn, hamlWalad, Madhhab.SHAFII)
        check(t, zawjaWaIbn, 480, mapOf(WIFE to 60, SON to 0), 0, 420)
        assertEquals(listOf(SON), t.laHadd)
    }

    private fun share(t: TaqdirSolution, h: Heir) = Fraction(t.given.getValue(h), t.jamia).toString()

    @Test fun `مثال المغني ص195 — امرأةٌ حاملٌ وبنت — للمرأة الثمن، وللبنت خمس الباقي، ولا شيء لها في المشهور عن الشافعي`() {
        // «امرأة حامل وبنت للمرأة الثمن والبنت خمس الباقي … ولا يدفع اليها شيء في المشهور عن الشافعي»
        // — المغني ص195. البنتُ «شريكةُ» الحمل (ص194: «لا يدفع إلى شركائه شيء لأن الحمل لا حدّ له»)،
        // والمرأةُ ممّن ينقصه الحمل فتُعطى أقلَّ ما يصيبها (الثمن) عند الجميع.
        val e = mapOf(WIFE to 1, DAUGHTER to 1)
        val h = Taqdir.solve(e, hamlWalad, Madhhab.HANBALI)
        assertEquals("1/8", share(h, WIFE))
        assertEquals("7/40", share(h, DAUGHTER))   // خُمس الباقي (7/8 ÷ 5)
        val s = Taqdir.solve(e, hamlWalad, Madhhab.SHAFII)
        assertEquals("1/8", share(s, WIFE))
        assertEquals("0", share(s, DAUGHTER))
        assertEquals(listOf(DAUGHTER), s.laHadd)
    }

    @Test fun `مثال المغني ص196 — أبوان وامرأةٌ حامل — ثلاثةٌ وثمانيةٌ من سبعةٍ وعشرين، ولا يُحرم من ثبت أقلُّه`() {
        // «فاذا خلف أبوين وامرأة حاملا فللمرأة ثلاثة من سبعة وعشرين وللابوين ثمانية منها ويوقف ستة عشر،
        // ويستوى ههنا قول من وقف نصيب أربعة» — المغني ص196. والأبوان والمرأة ليسوا شركاءَ الحمل:
        // أقلُّهم ثابتٌ بالعول من بنتين فصاعداً، فلا يدخلون في «لا حدّ له» عند الشافعية.
        val e = mapOf(Heir.FATHER to 1, MOTHER to 1, WIFE to 1)
        for (m in listOf(Madhhab.HANBALI, Madhhab.SHAFII)) {
            val t = Taqdir.solve(e, hamlWalad, m)
            assertEquals("$m", "1/9", share(t, WIFE))            // 3/27
            assertEquals("$m", "4/27", share(t, Heir.FATHER))
            assertEquals("$m", "4/27", share(t, MOTHER))
            assertEquals("$m", "16/27", Fraction(t.mawquf, t.jamia).toString())
            assertTrue("$m", t.laHadd.isEmpty())
        }
    }

    @Test fun `وعند المالكية تؤخَّر القسمة كلّها`() {
        val t = Taqdir.solve(zawjaWaIbn, hamlWalad, Madhhab.MALIKI)
        check(t, zawjaWaIbn, 1, mapOf(WIFE to 0, SON to 0), 0, 1)
        assertEquals(TaqdirMethod.WAQF_AL_QISMA, t.method)
    }

    @Test fun `والحمل بلا مذهب يُعلن ولا يُقسم`() {
        assertEquals(Unsupported.HAML, Taqdir.solve(zawjaWaIbn, hamlWalad).unsupported)
    }

    @Test fun `حمل الأم من غير الأب — ولد أمٍّ يُنقص الأم ولا حدّ يُخترع للأخ`() {
        val e = mapOf(MOTHER to 1, FULL_BROTHER to 1)
        // ميّت: 3 (1·2) · واحد: 6 (1·1·4) · اثنان: 6 (1·2·3) ⇒ الحنابلة: للأم 1 وللأخ 3 ويوقف 2 من 6
        check(Taqdir.solve(e, Haml(Jiha.LI_UMM), Madhhab.HANBALI), e, 6, mapOf(MOTHER to 1, FULL_BROTHER to 3), 0, 2)
        check(Taqdir.solve(e, Haml(Jiha.LI_UMM), Madhhab.HANAFI), e, 6, mapOf(MOTHER to 1, FULL_BROTHER to 4), 0, 1)
        // الشافعية: الثلث لولد الأم لا يزيد بزيادتهم، فللأخ نصفٌ ثابت — لا يُحرم بلا سبب
        val s = Taqdir.solve(e, Haml(Jiha.LI_UMM), Madhhab.SHAFII)
        check(s, e, 6, mapOf(MOTHER to 1, FULL_BROTHER to 3), 0, 2)
        assertTrue(s.laHadd.isEmpty())
    }

    @Test fun `حملٌ من ابن الابن يعصّب بنت الابن — لا تُعطى شيئاً لاحتمال موته`() {
        val e = mapOf(DAUGHTER to 2, SON_DAUGHTER to 1, FULL_BROTHER to 1)
        check(Taqdir.solve(e, Haml(Jiha.WALAD_IBN), Madhhab.HANBALI), e, 180,
            mapOf(DAUGHTER to 60, SON_DAUGHTER to 0, FULL_BROTHER to 0), 0, 60)
    }

    // ── المفقود ──────────────────────────────────────────────────────────────────
    @Test fun `زوجٌ وأختٌ شقيقة وأخٌ شقيق مفقود`() {
        val e = mapOf(HUSBAND to 1, FULL_SISTER to 1)
        // حيّاً: 6 (3·2·1) · ميّتاً: 2 (1·1) ⇒ 6: للزوج 3 وللأخت 1 ويوقف 2
        val t = Taqdir.solve(e, Mafqud(FULL_BROTHER))
        check(t, e, 6, mapOf(HUSBAND to 3, FULL_SISTER to 1), 0, 2)
        assertEquals(TaqdirMethod.AKHDHAR_WAQF, t.method)
    }

    @Test fun `ابنٌ مفقود يحجب الأخ في حال حياته`() {
        val e = mapOf(WIFE to 1, FULL_BROTHER to 1)
        check(Taqdir.solve(e, Mafqud(SON)), e, 8, mapOf(WIFE to 1, FULL_BROTHER to 0), 0, 7)
    }

    @Test fun `أخٌ مفقود مع أخٍ معلوم يحجب الأمّ إلى السدس`() {
        val e = mapOf(MOTHER to 1, FULL_BROTHER to 1)
        check(Taqdir.solve(e, Mafqud(FULL_BROTHER)), e, 12, mapOf(MOTHER to 2, FULL_BROTHER to 5), 0, 5)
    }

    @Test fun `المفقود مع خلافٍ في إحدى حاليه يتبع المذهب`() {
        val e = mapOf(DAUGHTER to 1)
        // ميّتاً تنفرد البنت: الردّ خلافٌ لا يُحسم بلا مذهب
        assertEquals(Unsupported.RADD, Taqdir.solve(e, Mafqud(SON)).unsupported)
        check(Taqdir.solve(e, Mafqud(SON), Madhhab.HANBALI), e, 3, mapOf(DAUGHTER to 1), 0, 2)
        val m = Taqdir.solve(e, Mafqud(SON), Madhhab.MALIKI)
        check(m, e, 6, mapOf(DAUGHTER to 2), 0, 4)
        assertEquals(0L, m.baytAlMal)
    }

    @Test fun `المفقود وحده — يوقف المال كلّه`() {
        val t = Taqdir.solve(emptyMap(), Mafqud(SON))
        assertTrue(t.solved)
        assertEquals(t.jamia, t.mawquf)
    }

    // ── حرّاس ────────────────────────────────────────────────────────────────────
    @Test fun `الرمز المجرّد لا يُخلط بالمجهول المسمّى`() {
        assertThrows(IllegalArgumentException::class.java) { Taqdir.solve(mapOf(Heir.HAML to 1), hamlWalad, Madhhab.HANBALI) }
        assertThrows(IllegalArgumentException::class.java) { Taqdir.solve(mapOf(SON to 1), Mafqud(Heir.KHUNTHA)) }
    }

    private fun randomCases(n: Int, seed: Int): List<Pair<Estate, Majhul>> {
        val rnd = Random(seed)
        val pool = Heir.entries.filter { it !in listOf(Heir.HAML, Heir.MAFQUD, Heir.KHUNTHA, Heir.DHU_RAHM, Heir.JADDA_BAIDA) }
        val single = setOf(HUSBAND, Heir.FATHER, MOTHER, Heir.GRANDFATHER, Heir.GRANDMOTHER_MAT, Heir.GRANDMOTHER_PAT)
        return List(n) {
            val e = mutableMapOf<Heir, Int>()
            repeat(rnd.nextInt(0, 5)) { val h = pool[rnd.nextInt(pool.size)]; e[h] = if (h in single) 1 else rnd.nextInt(1, 4) }
            if (HUSBAND in e && WIFE in e) e.remove(WIFE)
            val j = Jiha.entries[rnd.nextInt(Jiha.entries.size)]
            val m: Majhul = when (rnd.nextInt(3)) {
                0 -> KhunthaMushkil(j, rnd.nextBoolean())
                1 -> Haml(j)
                else -> Mafqud(pool[rnd.nextInt(pool.size)])
            }
            e to m
        }
    }

    @Test fun `حارس خاصّية — السهام تستوفي الجامعة والعطاء لا يزيد على أقلّ الأحوال`() {
        var compared = 0
        for ((e, m) in randomCases(3000, 11)) for (md in listOf(null) + Madhhab.entries) {
            val t = runCatching { Taqdir.solve(e, m, md) }.getOrNull() ?: continue   // تركة محالة
            if (!t.solved) continue
            compared++
            assertEquals("$e $m $md", t.jamia, t.total(e))
            assertTrue("موقوفٌ سالب: $e $m $md", t.mawquf >= 0)
            if (t.method == TaqdirMethod.AKHDHAR_WAQF) for ((h, v) in t.given) for (hal in t.ahwal) {
                val inHal = (hal.solution.sharesPerHead[h] ?: 0) * (t.jamia / hal.solution.corrected)
                assertTrue("أُعطي $h فوق حاله ${hal.code}: $e $m $md", v <= inHal)
            }
            if (t.method == TaqdirMethod.ASWA_AL_HALAYN || t.method == TaqdirMethod.NISF) assertEquals(0L, t.mawquf)
        }
        // ⭐ شرط العدد الأدنى ليس زينة (D-083): حارسٌ لا يقارن شيئاً لا يحرس شيئاً
        assertTrue("لم تُقارن إلا $compared حالة", compared > 3000)
    }

    @Test fun `حارس خاصّية — الخنثى بلا مذهب لا يُعطي أحداً فوق ما يعطيه أيُّ مذهب`() {
        // ⛔ «الأقلّ المتيقَّن» بلا مذهب وعدٌ بأنه حدٌّ أدنى على الأقوال كلّها — فيُمتحن
        var compared = 0
        for ((e, m) in randomCases(3000, 17)) {
            if (m !is KhunthaMushkil) continue
            val floor = runCatching { Taqdir.solve(e, m) }.getOrNull()?.takeIf { it.solved } ?: continue
            for (md in Madhhab.entries) {
                val t = Taqdir.solve(e, m, md).takeIf { it.solved } ?: continue
                compared++
                for (h in e.keys) assertTrue("$e $m $md: $h",
                    Fraction(floor.given.getValue(h), floor.jamia) <= Fraction(t.given.getValue(h), t.jamia))
                assertTrue("$e $m $md: الخنثى", Fraction(floor.majhulGiven, floor.jamia) <= Fraction(t.majhulGiven, t.jamia))
            }
        }
        assertTrue("لم تُقارن إلا $compared حالة", compared > 500)
    }

    @Test fun `كل مفتاح يخرجه شرح التقدير له نصّ ولا إحالة قبل M5_3`() {
        val keys = FaraidExplain.allTextKeys()
        for ((e, m) in randomCases(1500, 23)) for (md in listOf(null) + Madhhab.entries) {
            for (x in FaraidExplain.explainTaqdir(e, m, md)) {
                assertTrue("مفتاح بلا نصّ: ${x.textKey} في $e $m", x.textKey in keys)
                x.args.filter { it.startsWith("faraid_") || it.startsWith("madhhab_") }
                    .forEach { assertTrue("وسيط بلا نصّ: $it", it in keys) }
                assertTrue(x.claimRef == null)
            }
        }
    }

    @Test fun `الشرح يقول لماذا امتنع الحمل بلا مذهب والخنثى الحنبلي بلا بيان`() {
        assertEquals("faraid_step_taqdir_haml_bila_madhhab", FaraidExplain.explainTaqdir(zawjaWaIbn, hamlWalad).single().textKey)
        assertEquals("faraid_step_taqdir_khuntha_raja",
            FaraidExplain.explainTaqdir(ibnWaKhuntha, khunthaWalad, Madhhab.HANBALI).single().textKey)
        val x = FaraidExplain.explainTaqdir(zawjaWaIbn, hamlWalad, Madhhab.SHAFII)
        assertTrue(x.any { it.textKey == "faraid_step_haml_la_hadd" })
        assertTrue(x.any { it.textKey == "faraid_step_mawquf" && it.args == listOf("420", "480") })
    }

    @Test fun `المقيِّم — يرث يقيناً أو لا يرث أو حكمه موقوف`() {
        val g = app.fiqhlab.engine.Graph.fromJsonl("")
        fun v(facts: Map<String, Any>) = FaraidPlugin.evaluate(g, "masala:x", "hanbali", facts).hukm
        val base = mapOf("faraid:WIFE" to 1, "faraid:FULL_BROTHER" to 1, "faraid:majhul" to "HAML:WALAD", "faraid:madhhab" to "HANBALI")
        assertEquals("THABIT", v(base + ("faraid:subject" to "WIFE")))
        assertEquals(app.fiqhlab.engine.Verdict.UNKNOWN, v(base + ("faraid:subject" to "FULL_BROTHER")))
        // الحنفية في الخنثى: قسمةٌ باتّة، فالحكم بما أُعطي
        val k = mapOf("faraid:SON" to 1, "faraid:majhul" to "KHUNTHA:WALAD", "faraid:madhhab" to "HANAFI", "faraid:subject" to "KHUNTHA")
        assertEquals("THABIT", v(k))
        val steps = FaraidPlugin.taqdirSteps(zawjaWaIbn, hamlWalad, Madhhab.HANBALI)
        assertTrue(steps.any { it.code == "faraid:mawquf" && it.value == 280L })
    }

    @Test fun `لكل مهارة تقدير مسألة تولد حتميا`() {
        for (skill in FaraidSkills.TAQDIR) {
            val p = FaraidDrill.taqdirProblem(skill, seed = 3, madhhab = Madhhab.HANBALI)
            assertNotNull("لا مسألة لمهارة $skill", p)
            assertTrue(skill in FaraidSkills.ofTaqdir(Taqdir.solve(p!!.first, p.second, Madhhab.HANBALI)))
            assertEquals("غير حتمي: $skill", p, FaraidDrill.taqdirProblem(skill, seed = 3, madhhab = Madhhab.HANBALI))
        }
        assertFalse("مهارات التقدير لا تدخل مجمّع تمارين التركة الواحدة", FaraidSkills.TAQDIR.any { it in FaraidSkills.ALL })
    }

    // ── التمارين (M6): مجمّعٌ منفصلٌ يُضمّ إلى مجمّع التركة الواحدة ولا يدخله ─────────────
    @Test fun `مجمّع الشاشة يضمّ مهارات التقدير ولكلّ مهارةٍ فيه مسألة بكلّ مذهب`() {
        for (m in listOf(null) + Madhhab.entries) {
            val pool = FaraidDrill.pool(m)
            assertTrue("مهارات التقدير غائبة عن مجمّع $m", FaraidSkills.TAQDIR.any { it in pool })
            assertEquals("الحمل بلا مذهب يُعلن ولا يُمرَّن عليه", m != null, FaraidSkills.HAML in pool)
            for (skill in pool.filter { FaraidDrill.isTaqdir(it) }) {
                val p = FaraidDrill.taqdirProblem(skill, seed = 5, madhhab = m)
                assertNotNull("لا مسألة لمهارة $skill بمذهب $m", p)
                val t = Taqdir.solve(p!!.first, p.second, m)
                // الجواب الصحيح لا يُخطَّأ
                assertTrue(FaraidDiagnosis.diagnoseTaqdir(p.first, p.second, m, FaraidDiagnosis.answerOfTaqdir(t, p.first)).isEmpty())
            }
        }
        assertFalse(FaraidSkills.TAQDIR.any { it in FaraidSkills.ALL })
    }

    @Test fun `مشخّص التقدير يسمّي البناء على حالٍ واحدة`() {
        // ابنٌ وخنثى عند الشافعية: الصحيح للابن 3/6 وللخنثى 2/6؛ ومن أعطاه نصيبه في حال الأنوثة (2/3) بنى على حال
        val ok = mapOf(SON to Fraction(1, 2), Heir.KHUNTHA to Fraction(1, 3))
        assertTrue(FaraidDiagnosis.diagnoseTaqdir(ibnWaKhuntha, khunthaWalad, Madhhab.SHAFII, ok).isEmpty())
        val one = mapOf(SON to Fraction(2, 3), Heir.KHUNTHA to Fraction(1, 3))
        // (وهو جوابُ الحنفية أيضاً — أسوأ حاليه أنثى — فيُسمّى الخلطُ معه)
        assertEquals(listOf(FaraidErrors.TAQDIR_HAL_WAHID, FaraidErrors.MIXED_MADHHAB),
            FaraidDiagnosis.diagnoseTaqdir(ibnWaKhuntha, khunthaWalad, Madhhab.SHAFII, one))
        // جوابُ المالكية (7/12 و5/12) على سؤالٍ شافعيّ: خلطٌ بين المذاهب
        val maliki = mapOf(SON to Fraction(7, 12), Heir.KHUNTHA to Fraction(5, 12))
        assertTrue(FaraidErrors.MIXED_MADHHAB in FaraidDiagnosis.diagnoseTaqdir(ibnWaKhuntha, khunthaWalad, Madhhab.SHAFII, maliki))
        val bad = mapOf(SON to Fraction(1, 7), Heir.KHUNTHA to Fraction(1, 7))
        assertEquals(listOf(FaraidErrors.WRONG_SHARE), FaraidDiagnosis.diagnoseTaqdir(ibnWaKhuntha, khunthaWalad, Madhhab.SHAFII, bad))
    }
}
