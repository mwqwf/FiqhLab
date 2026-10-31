package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * بوابة M4: كل القوالب تعمل على الحزمة الشاهدة (سجود السهو) وعلى عيّنة المواريث والمعاملات (مثبّتات M1)
 * بالمقيِّم العام وحده، والتصحيح حتمي.
 */
class EngineGeneralityTest {
    private fun graph(name: String) = Graph.fromJsonl(File("../qa/fixtures/$name/corpus.jsonl").readText())

    private val witness = graph("witness_sahw")
    private val m1 = graph("m1_generality")
    private val ev = Evaluators() // بلا أي إضافة

    private fun roundTrip(g: Graph, ex: Exercise?) {
        assertNotNull(ex)
        val grader = Grader(g, ev)
        val ok = grader.grade(ex!!, ex.correct)
        assertTrue("${ex.kind} يجب أن يصحّ جوابه الصحيح", ok.correct)
        assertEquals(ok, grader.grade(ex, ex.correct)) // حتمي
    }

    @Test
    fun allElevenKindsOnWitnessPackWithGenericEvaluatorOnly() {
        val gen = ExerciseGen(witness, ev, seed = 7)
        val m = "masala:sahw.left_wajib"
        roundTrip(witness, gen.facts(m, "hanbali"))
        roundTrip(witness, gen.shartManiSabab("var:follower"))
        roundTrip(witness, gen.hukmOnMatn(m, "shafii"))
        roundTrip(witness, gen.illa("qawl:sahw.left_wajib.hanafi"))
        roundTrip(witness, gen.whatIf(m, "maliki"))
        roundTrip(witness, gen.istidlalOrder("istidlal:sahw.doubt.shafii"))
        roundTrip(witness, gen.sababType("sabab:sahw.doubt"))
        roundTrip(witness, gen.attribution(m))
        roundTrip(witness, gen.qaidaApply("qaida:yaqin"))
        roundTrip(witness, gen.usulTagging("claim:usul.doubt"))
        roundTrip(witness, gen.stepwise(m, CountingSolver, mapOf("var:in_prayer" to true)))
    }

    @Test
    fun sameTemplatesOnInheritanceAndSalesSample() {
        val gen = ExerciseGen(m1, ev, seed = 3)
        for (m in listOf("masala:akdariyya", "masala:umariyyatan", "masala:usury.beyond")) {
            val scope = m1.tables(m).first().scope
            roundTrip(m1, gen.hukmOnMatn(m, scope))
            roundTrip(m1, gen.facts(m, scope))
        }
        // «ماذا لو؟» لا تُولَّد إلا حيث يغطّي الجدولُ نقيضَ الواقعة (وإلا كان جوابها مجهولاً، D-036)
        roundTrip(m1, gen.whatIf("masala:usury.beyond", m1.tables("masala:usury.beyond").first().scope))
        roundTrip(m1, gen.attribution("masala:akdariyya"))
    }

    @Test
    fun deterministicBySeed() {
        val a = ExerciseGen(witness, ev, 42).hukmOnMatn("masala:sahw.doubt_count", "hanbali")
        val b = ExerciseGen(witness, ev, 42).hukmOnMatn("masala:sahw.doubt_count", "hanbali")
        assertEquals(a, b)
    }

    @Test
    fun openWorldUnknownNamesMissingFacts() {
        val v = ev.evaluate(witness, "masala:sahw.left_wajib", "hanafi", mapOf("var:in_prayer" to true))
        assertFalse(v.known)
        assertEquals(setOf("var:forgot", "var:left_wajib"), v.missing)
        assertFalse(ev.evaluate(witness, "masala:sahw.left_wajib", "no-such-scope", emptyMap()).known)
    }

    @Test
    fun genericErrorDiagnosis() {
        val g = Grader(m1, ev)
        val f = mapOf("var:same_genus" to true, "var:unequal" to true, "var:in_six" to false,
            "var:measured" to false, "var:food" to true, "var:staple" to false)
        val ex = Exercise(Kind.HUKM_ON_MATN, "simple", "masala:usury.beyond", "hanafi", f, emptyMap(),
            listOf(Option("HARAM"), Option("JAIZ")), Answer.Choice(setOf(Verdict.UNKNOWN)), skill = "s")
        // الشافعية تحرّمه لأنه مطعوم: من أجاب HARAM على المتن الحنفي خلط بين مذهبين
        assertEquals(listOf(Grader.MIXED_SCOPES), g.grade(ex, Answer.Choice(setOf("HARAM"))).errors)

        val facts = ExerciseGen(witness, ev, 1).facts("masala:sahw.left_wajib", "hanafi")!!
        val errs = Grader(witness, ev).grade(facts, Answer.Choice(facts.facts.keys)).errors
        assertTrue(Grader.EXTRA_FACT in errs)
        val sms = ExerciseGen(witness, ev, 1).shartManiSabab("var:in_prayer")!!
        assertEquals(listOf(Grader.SHART_MANI), Grader(witness, ev).grade(sms, Answer.Choice(setOf("mani"))).errors)
    }

    @Test
    fun whatIfFindsDecisiveFacts() {
        val f = mapOf("var:in_prayer" to true, "var:forgot" to true, "var:follower" to true)
        assertEquals(setOf("var:in_prayer", "var:forgot", "var:follower"),
            WhatIf.decisive(witness, ev, "masala:sahw.follower", "shafii", f))
    }

    @Test
    fun stepwiseGradesFirstWrongStep() {
        val ex = ExerciseGen(witness, ev, 1).stepwise("masala:sahw.left_wajib", CountingSolver, emptyMap())
        val wrong = Answer.Steps(listOf(Step("base", 1L), Step("double", 3L)))
        val gr = Grader(witness, ev).grade(ex, wrong)
        assertFalse(gr.correct)
        assertEquals(listOf("err:step:double"), gr.errors)
    }

    @Test
    fun learnerModelAndScheduling() {
        var st = LearnerState("skill:x")
        st = LearnerModel.update(st, Grade(true, 1.0, emptyList()), today = 0)
        val first = st.card.due
        st = LearnerModel.update(st, Grade(true, 1.0, emptyList()), today = first)
        assertTrue("الفاصل يطول بالنجاح", st.card.due - first > first)
        st = LearnerModel.update(st, Grade(false, 0.0, listOf(Grader.WRONG_HUKM)), today = st.card.due)
        assertEquals(1, st.card.lapses)
        assertTrue(st.mastery in 0.0..1.0)
        assertEquals(listOf("skill:x" to Grader.WRONG_HUKM), LearnerModel.weaknesses(listOf(st)))
    }

    @Test
    fun capabilityFlags() {
        assertTrue(Capabilities.allows(Plan.FREE, Feature.SEARCH))
        assertFalse(Capabilities.allows(Plan.FREE, Feature.TARGETED_PRACTICE))
        assertFalse(Capabilities.lensAllowed(Plan.FREE, "expert"))
        assertTrue(Capabilities.exerciseAllowed(Plan.FREE, Kind.HUKM_ON_MATN, 9))
        assertFalse(Capabilities.exerciseAllowed(Plan.FREE, Kind.HUKM_ON_MATN, 10))
        assertFalse(Capabilities.exerciseAllowed(Plan.FREE, Kind.WHAT_IF, 0))
        assertTrue(Capabilities.exerciseAllowed(Plan.PRO, Kind.WHAT_IF, 99))
        // ⛔ شاشةُ الاشتراك لا تبيع إلا ما في الإصدار ويحجبه فحصُ خطةٍ فعلاً (تدقيق Play 2026-09-30):
        //    من يشحن ميزةً جديدة يضيفها هنا بعد أن يربطها بـ`Capabilities.allows` أو `lensAllowed`.
        assertEquals(
            setOf(Feature.UNLIMITED_EXERCISES, Feature.TARGETED_PRACTICE, Feature.LEVEL_MAP_DETAILED, Feature.DEEP_LENSES),
            Feature.entries.filter { it.pro && it.shipped }.toSet(),
        )
        assertFalse(Feature.SOLVER_SHORT_STEPS.shipped)   // الحلّال مخفيٌّ في الإصدار حتى M5.3
        // MH.5 (D-284): الفهرسُ العكسيّ في Pro، ولا يُباع قبل أن يُشحن متنٌ مجموع
        assertFalse(Capabilities.allows(Plan.FREE, Feature.HADITH_INDEX))
        assertTrue(Capabilities.allows(Plan.PRO, Feature.HADITH_INDEX))
        assertFalse(Feature.HADITH_INDEX.shipped)
        // MW.7: المصفوفةُ الرباعيّة في Pro، ولا تُباع والحاسبةُ في حزمة التطوير
        assertFalse(Capabilities.allows(Plan.FREE, Feature.FARAID_MATRIX))
        assertTrue(Capabilities.allows(Plan.PRO, Feature.FARAID_MATRIX))
        assertFalse(Feature.FARAID_MATRIX.shipped)
    }

    /** إضافة حسابية اختبارية: تثبت أن قالب الخطوات يعمل عبر الواجهة لا عبر فرع في المحرك. */
    private object CountingSolver : StepSolver {
        override fun steps(graph: Graph, masalaId: String, facts: Facts) = listOf(Step("base", 1L), Step("double", 2L))
    }
}
