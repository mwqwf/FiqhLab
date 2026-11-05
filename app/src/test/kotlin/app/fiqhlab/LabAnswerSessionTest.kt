package app.fiqhlab

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.*
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit

/** Local grade/advance/transaction contract, not authentication or multi-process storage. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class LabAnswerSessionTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val day = 20395L
    private val graphText = """
        {"entity":"Bab","id":"bab:test"}
        {"entity":"Variable","id":"var:a","type":"bool","role":"shart","trust":"R2"}
        {"entity":"Masala","id":"masala:safe","bab_id":"bab:test","variables":["var:a"]}
        {"entity":"Qawl","id":"q:yes","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"WAJIB","conditions":{"var":"var:a","op":"eq","value":true}}}
        {"entity":"Qawl","id":"q:no","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"JAIZ","conditions":{"var":"var:a","op":"eq","value":false}}}
        {"entity":"DecisionTable","masala_id":"masala:safe","source_scope":"hanafi","rows":[{"when":{"var":"var:a","op":"eq","value":true},"then":"WAJIB","qawl_id":"q:yes"},{"when":{"var":"var:a","op":"eq","value":false},"then":"JAIZ","qawl_id":"q:no"}],"default":"UNKNOWN"}
    """.trimIndent()
    private fun loaded(text: String = graphText) = Loaded(
        PackManifest("synthetic:lab-answer", 1, 1, true, "test-only"), Graph.fromJsonl(text))
    private fun exercise(d: Loaded = loaded()) = LabPlanner(d.graph, d.ev)
        .session(emptyMap(), LabRequest(plan = Plan.PRO, lens = "student", masalaId = "masala:safe", today = day), 17)
        .exercises.first { it.kind == Kind.HUKM_ON_MATN }
    private fun session(d: Loaded = loaded(), ex: List<Exercise> = listOf(exercise(d)),
        plan: Plan = Plan.FREE, prefs: Prefs = Prefs(ctx)) = LabAnswerSession(d, ex, plan, "student", prefs)
    private fun assertNoWrites(p: Prefs = Prefs(ctx)) {
        assertEquals(0, p.doneToday(day)); assertTrue(p.learner().isEmpty())
    }
    @Before fun reset() {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
    }

    @Test fun correctSubmissionCountsOnceDespiteRepeatedCallback() {
        val d = loaded(); val ex = exercise(d); val p = Prefs(ctx); val s = session(d, listOf(ex), prefs = p)
        assertTrue(s.submit(0, ex.correct, day))
        assertFalse(s.submit(0, ex.correct, day))
        assertTrue(s.grade!!.correct); assertEquals(1, p.doneToday(day))
        assertEquals(1, p.learner().getValue(ex.skill).attempts)
    }

    @Test fun wrongButValidAnswerCountsOnceAndRecordsAnError() {
        val d = loaded(); val ex = exercise(d); val p = Prefs(ctx); val s = session(d, listOf(ex), prefs = p)
        val right = (ex.correct as Answer.Choice).refs
        val wrong = ex.options.first { it.ref !in right }.ref
        assertTrue(s.submit(0, Answer.Choice(setOf(wrong)), day))
        assertFalse(s.grade!!.correct); assertFalse(s.submit(0, ex.correct, day))
        assertEquals(1, p.doneToday(day)); assertEquals(1, p.learner().getValue(ex.skill).attempts)
        assertTrue(p.learner().getValue(ex.skill).errors.isNotEmpty())
    }

    @Test fun nextCannotSkipUnansweredOrAdvanceTwiceOrUseOldIndex() {
        val d = loaded(); val ex = exercise(d); val p = Prefs(ctx); val s = session(d, listOf(ex, ex), prefs = p)
        assertFalse(s.next(0)); assertEquals(0, s.index)
        assertTrue(s.submit(0, ex.correct, day)); assertTrue(s.next(0))
        assertFalse(s.next(0)); assertFalse(s.next(1)); assertFalse(s.submit(0, ex.correct, day))
        assertEquals(1, s.index); assertNull(s.grade); assertEquals(1, p.doneToday(day))
        assertTrue(s.submit(1, ex.correct, day)); assertTrue(s.next(1)); assertEquals(2, s.index)
        assertFalse(s.submit(2, ex.correct, day)); assertEquals(2, p.doneToday(day))
    }

    @Test fun closeRejectsOldGradeAndAdvanceCallbacks() {
        val d = loaded(); val ex = exercise(d); val s = session(d, listOf(ex))
        s.close(); s.close()
        assertFalse(s.submit(0, ex.correct, day)); assertFalse(s.next(0)); assertNoWrites()
        val graded = session(d, listOf(ex, ex)); assertTrue(graded.submit(0, ex.correct, day))
        graded.close(); assertFalse(graded.next(0)); assertFalse(graded.submit(1, ex.correct, day))
        assertEquals(1, Prefs(ctx).doneToday(day))
    }

    @Test fun quotaExhaustedAfterPreparationPreventsLearnerAndCounterWrites() {
        val d = loaded(); val ex = exercise(d); val p = Prefs(ctx); val s = session(d, listOf(ex), prefs = p)
        repeat(Capabilities.FREE_DAILY_EXERCISES) { Prefs(ctx).countExercise(day) }
        assertFalse(s.submit(0, ex.correct, day)); assertEquals(LabEmptyReason.QUOTA, s.blocked); assertNull(s.grade)
        assertEquals(Capabilities.FREE_DAILY_EXERCISES, p.doneToday(day)); assertTrue(p.learner().isEmpty())
    }

    @Test fun separatePrefsInstancesCannotConsumeTheLastSlotTwice() {
        val d = loaded(); val ex = exercise(d)
        repeat(Capabilities.FREE_DAILY_EXERCISES - 1) { Prefs(ctx).countExercise(day) }
        val first = session(d, listOf(ex), prefs = Prefs(ctx)); val second = session(d, listOf(ex), prefs = Prefs(ctx))
        val start = CountDownLatch(1); val pool = Executors.newFixedThreadPool(2)
        try {
            val results = listOf(first, second).map { s -> pool.submit<Boolean> {
                check(start.await(10, TimeUnit.SECONDS)); s.submit(0, ex.correct, day)
            } }
            start.countDown()
            assertEquals(1, results.count { it.get(10, TimeUnit.SECONDS) })
        } finally { start.countDown(); pool.shutdownNow() }
        val p = Prefs(ctx)
        assertEquals(Capabilities.FREE_DAILY_EXERCISES, p.doneToday(day))
        assertEquals(1, p.learner().getValue(ex.skill).attempts)
    }

    @Test fun directPreferenceTransactionAlsoRechecksQuotaBeforeEitherWrite() {
        val p = Prefs(ctx); val ex = exercise()
        repeat(Capabilities.FREE_DAILY_EXERCISES) { p.countExercise(day) }
        assertFalse(p.recordLabGrade(day, Plan.FREE, ex, Grade(true, 1.0, emptyList())))
        assertTrue(p.learner().isEmpty()); assertEquals(Capabilities.FREE_DAILY_EXERCISES, p.doneToday(day))
        assertTrue(p.recordLabGrade(day, Plan.PRO, ex, Grade(true, 1.0, emptyList())))
        assertEquals(Capabilities.FREE_DAILY_EXERCISES + 1, p.doneToday(day))
        assertEquals(1, p.learner().getValue(ex.skill).attempts)
    }

    @Test fun newLocalDayHasIndependentQuota() {
        val p = Prefs(ctx); val d = loaded(); val ex = exercise(d)
        repeat(Capabilities.FREE_DAILY_EXERCISES) { p.countExercise(day - 1) }
        assertTrue(session(d, listOf(ex), prefs = p).submit(0, ex.correct, day))
        assertEquals(1, p.doneToday(day)); assertEquals(1, p.learner().getValue(ex.skill).attempts)
    }

    @Test fun lowerTrustGraphRejectsAnOtherwiseValidCopiedExercise() {
        val ex = exercise(); val d = loaded(graphText.replace("R2", "R1")); val s = session(d, listOf(ex))
        assertFalse(s.submit(0, ex.correct, day)); assertEquals(LabEmptyReason.NO_VERIFIED_EXERCISES, s.blocked); assertNoWrites()
    }

    @Test fun unformulatedMasalaRejectsExerciseWithoutLearning() {
        val ex = exercise(); val d = loaded(graphText.replace("\"variables\":[\"var:a\"]", "\"variables\":[\"var:a\"],\"tags\":[\"unformulated:held\"]"))
        val s = session(d, listOf(ex)); assertFalse(s.submit(0, ex.correct, day)); assertEquals(LabEmptyReason.NO_VERIFIED_EXERCISES, s.blocked); assertNoWrites()
    }

    @Test fun forgedAnswerKeyIsRejectedEvenWhenGraderWouldAcceptIt() {
        val d = loaded(); val original = exercise(d)
        val right = (original.correct as Answer.Choice).refs
        val forged = original.copy(correct = Answer.Choice(setOf(original.options.first { it.ref !in right }.ref)))
        assertTrue(Grader(d.graph, d.ev).grade(forged, forged.correct).correct)
        val s = session(d, listOf(forged)); assertFalse(s.submit(0, forged.correct, day)); assertEquals(LabEmptyReason.NO_VERIFIED_EXERCISES, s.blocked); assertNoWrites()
    }

    @Test fun emptyForeignAndMultipleChoicesDoNotWriteOrConsumeQuestion() {
        val d = loaded(); val ex = exercise(d); val s = session(d, listOf(ex))
        assertFalse(s.submit(0, Answer.Choice(emptySet()), day))
        assertFalse(s.submit(0, Answer.Choice(setOf("not-an-option")), day))
        assertFalse(s.submit(0, Answer.Choice(ex.options.map { it.ref }.toSet()), day))
        assertNull(s.grade); assertNull(s.blocked); assertNoWrites()
        assertTrue(s.submit(0, ex.correct, day)); assertEquals(1, Prefs(ctx).doneToday(day))
    }

    @Test fun mismatchedAnswerShapeIsRejectedWithoutCastFailureOrWrites() {
        val d = loaded(); val ex = exercise(d); val s = session(d, listOf(ex))
        assertTrue(ex.correct is Answer.Choice)
        assertFalse(s.submit(0, Answer.Order(ex.options.map { it.ref }), day))
        assertNull(s.grade); assertNoWrites()
        assertTrue(s.submit(0, ex.correct, day))
    }

    @Test fun wrongExpectedIndexCannotPersistEvenBeforeFirstGrade() {
        val d = loaded(); val ex = exercise(d); val s = session(d, listOf(ex))
        assertFalse(s.submit(-1, ex.correct, day)); assertFalse(s.submit(1, ex.correct, day))
        assertFalse(s.next(-1)); assertFalse(s.next(1)); assertNoWrites()
    }
    @Test fun invalidatedInputRejectsGradeAndNextBeforeComposeDisposal() {
        val d = loaded(); val ex = exercise(d); val p = Prefs(ctx)
        var live = true
        val first = LabAnswerSession(d, listOf(ex, ex), Plan.FREE, "student", p) { live }
        live = false
        assertFalse(first.submit(0, ex.correct, day)); assertNoWrites(p)
        live = true
        assertTrue(first.submit(0, ex.correct, day))
        live = false
        assertFalse(first.next(0)); assertEquals(0, first.index)
        assertFalse(first.submit(0, ex.correct, day)); assertEquals(1, p.doneToday(day))
    }

}
