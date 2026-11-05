package app.fiqhlab

import app.fiqhlab.engine.*
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.first
import org.junit.Assert.*
import org.junit.Test
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicReference

class LevelMapAdapterTest {
    private fun content(trust: String = "R2") = LabContent(trust, Graph.fromJsonl("""
        {"entity":"Bab","id":"bab:test"}
        {"entity":"Variable","id":"var:a","type":"bool","role":"shart","trust":"$trust"}
        {"entity":"Masala","id":"masala:safe","bab_id":"bab:test","variables":["var:a"]}
        {"entity":"Qawl","id":"q:yes","masala_id":"masala:safe","madhhab":"hanafi","trust":"$trust","ruling":{"hukm":"WAJIB","conditions":{"var":"var:a","op":"eq","value":true}}}
        {"entity":"Qawl","id":"q:no","masala_id":"masala:safe","madhhab":"hanafi","trust":"$trust","ruling":{"hukm":"JAIZ","conditions":{"var":"var:a","op":"eq","value":false}}}
        {"entity":"DecisionTable","masala_id":"masala:safe","source_scope":"hanafi","rows":[{"when":{"var":"var:a","op":"eq","value":true},"then":"WAJIB","qawl_id":"q:yes"},{"when":{"var":"var:a","op":"eq","value":false},"then":"JAIZ","qawl_id":"q:no"}],"default":"UNKNOWN"}
    """.trimIndent()), Evaluators())
    private val skill = SkillId.of(Kind.HUKM_ON_MATN, "masala:safe")
    private fun input(lens: String = "student", day: Long = 10, plan: Plan = Plan.FREE,
                      states: Map<String, LearnerState> = emptyMap()) = LevelMapInput(plan, lens, day, states)
    private fun ready(a: LevelMapAdapter): LevelMapPreparation = runBlocking {
        withTimeout(10_000) { a.state.first { it is LevelMapPreparation.Ready || it == LevelMapPreparation.Failed } }
    }
    private fun await(latch: CountDownLatch) = assertTrue("انتهى انتظار العامل", latch.await(10, TimeUnit.SECONDS))
    private fun mastered() = LearnerState(skill, 1.0, Card(1.0, 5.0, 11, 10, 3), attempts = 3)

    @Test fun allAvailableSkillsFormTheDenominatorNotOnlyPractisedOnes() {
        val view = prepareLevelMap(content(), input(states = mapOf(skill to mastered()))).view
        val m = view.babs.single().masail.single()
        assertTrue(m.total > 1); assertEquals(1, m.seen)
        assertEquals(1.0 / m.total, m.mastery, 0.000001)
        assertEquals(m.mastery, view.babs.single().mastery, 0.000001)
    }
    @Test fun unverifiedDataAndOrphanSkillsNeverEnterMastery() {
        val view = prepareLevelMap(content("R1"), input(states = mapOf(skill to mastered()))).view
        assertEquals(0, view.babs.single().masail.single().total)
        assertEquals(1, view.orphans); assertEquals(0.0, view.overall, 0.0)
        val orphan = mastered().copy(skill = "skill:unknown@masala:safe")
        val other = prepareLevelMap(content(), input(states = mapOf(orphan.skill to orphan))).view
        assertEquals(1, other.orphans); assertEquals(0.0, other.overall, 0.0)
    }
    @Test fun todayChangesRecallAndDueStatusWithoutWritingTheLearner() {
        val states = mapOf(skill to mastered())
        val recent = prepareLevelMap(content(), input("simple", 10, states = states)).view
        val late = prepareLevelMap(content(), input("simple", 100, states = states)).view
        assertTrue(late.overall < recent.overall)
        assertEquals(MapStatus.DUE, late.babs.single().masail.single().skills.single().status)
        assertEquals(1.0, states.getValue(skill).mastery, 0.0)
    }
    @Test fun freeCannotUseExpertDenominatorAndInvalidLensIsNormalized() {
        val c = content()
        val student = prepareLevelMap(c, input())
        assertEquals(student, prepareLevelMap(c, input("expert")))
        assertEquals(student, prepareLevelMap(c, input("unknown", plan = Plan.PRO)))
        val pro = prepareLevelMap(c, input("expert", plan = Plan.PRO))
        assertEquals("expert", pro.lens)
        assertTrue(pro.view.babs.single().masail.single().total > student.view.babs.single().masail.single().total)
    }
    @Test fun noAttemptsCannotContributeMastery() {
        val v = prepareLevelMap(content(), input(states = mapOf(skill to mastered().copy(attempts = 0)))).view
        assertEquals(0.0, v.overall, 0.0)
    }
    @Test fun aLateSupersededPreparationCannotReplaceTheNewContent() {
        val parent = CoroutineScope(SupervisorJob() + Dispatchers.Default)
        val executor = Executors.newFixedThreadPool(2).asCoroutineDispatcher()
        val entered = CountDownLatch(1); val release = CountDownLatch(1); val done = CountDownLatch(1)
        val a = LevelMapAdapter(parent, executor) { c, i ->
            if (c.revision == "R2") { entered.countDown(); await(release) }
            prepareLevelMap(c, i).also { if (c.revision == "R2") done.countDown() }
        }
        try {
            a.load(content(), input()); await(entered)
            a.load(content("R1"), input()); val new = ready(a) as LevelMapPreparation.Ready
            assertEquals(0, new.view.babs.single().masail.single().total)
            release.countDown(); await(done)
            assertEquals(new, a.state.value)
        } finally { release.countDown(); a.close(); parent.cancel(); executor.close() }
    }
    @Test fun closeAndParentCancellationPreventLatePublication() {
        for (cancelParent in listOf(false, true)) {
            val parent = CoroutineScope(SupervisorJob() + Dispatchers.Default)
            val executor = Executors.newSingleThreadExecutor().asCoroutineDispatcher()
            val entered = CountDownLatch(1); val release = CountDownLatch(1); val done = CountDownLatch(1)
            val a = LevelMapAdapter(parent, executor) { c, i -> entered.countDown(); await(release); prepareLevelMap(c, i).also { done.countDown() } }
            try {
                a.load(content(), input()); await(entered)
                if (cancelParent) parent.cancel() else a.close()
                release.countDown(); await(done)
                assertEquals(LevelMapPreparation.Idle, a.state.value)
                try { a.load(content(), input()); fail("قبل طلبًا بعد الإغلاق") } catch (_: IllegalStateException) { }
            } finally { release.countDown(); a.close(); parent.cancel(); executor.close() }
        }
    }
    @Test fun inputIsCopiedAndWorkLeavesTheCallerThread() {
        val parent = CoroutineScope(SupervisorJob() + Dispatchers.Default)
        val executor = Executors.newSingleThreadExecutor().asCoroutineDispatcher()
        val entered = CountDownLatch(1); val release = CountDownLatch(1)
        val seen = AtomicReference<LevelMapInput>(); val thread = AtomicReference<Thread>()
        val errors = mutableMapOf("err:test" to 2)
        val states = mutableMapOf(skill to mastered().copy(errors = errors))
        val a = LevelMapAdapter(parent, executor) { c, i -> thread.set(Thread.currentThread()); entered.countDown(); await(release); seen.set(i); prepareLevelMap(c, i) }
        try {
            a.load(content(), input(states = states)); await(entered)
            errors["err:test"] = 99; states.clear(); release.countDown(); ready(a)
            assertNotSame(Thread.currentThread(), thread.get())
            assertEquals(2, seen.get().learner.getValue(skill).errors["err:test"])
        } finally { release.countDown(); a.close(); parent.cancel(); executor.close() }
    }
    @Test fun failureIsExplicitAndARetryCanRecover() {
        val parent = CoroutineScope(SupervisorJob() + Dispatchers.Default)
        var fail = true
        val a = LevelMapAdapter(parent, Dispatchers.Default) { c, i -> if (fail) error("تفصيل داخلي") else prepareLevelMap(c, i) }
        try {
            a.load(content(), input()); assertEquals(LevelMapPreparation.Failed, ready(a))
            fail = false; a.load(content(), input()); assertTrue(ready(a) is LevelMapPreparation.Ready)
        } finally { a.close(); parent.cancel() }
    }
}
