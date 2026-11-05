package app.fiqhlab

import app.fiqhlab.engine.*
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.first
import org.junit.Assert.*
import org.junit.Test
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicReference
import kotlin.coroutines.CoroutineContext

class LabSessionAdapterTest {
    private val graphText = """
        {"entity":"Bab","id":"bab:test"}
        {"entity":"Variable","id":"var:a","type":"bool","role":"shart","trust":"R2"}
        {"entity":"Masala","id":"masala:safe","bab_id":"bab:test","variables":["var:a"]}
        {"entity":"Qawl","id":"q:yes","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"WAJIB","conditions":{"var":"var:a","op":"eq","value":true}}}
        {"entity":"Qawl","id":"q:no","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"JAIZ","conditions":{"var":"var:a","op":"eq","value":false}}}
        {"entity":"DecisionTable","masala_id":"masala:safe","source_scope":"hanafi","rows":[{"when":{"var":"var:a","op":"eq","value":true},"then":"WAJIB","qawl_id":"q:yes"},{"when":{"var":"var:a","op":"eq","value":false},"then":"JAIZ","qawl_id":"q:no"}],"default":"UNKNOWN"}
    """.trimIndent()
    private val content = LabContent("revision:1", Graph.fromJsonl(graphText), Evaluators())
    private fun input(seed: Int = 9) = LabSessionInput(seed = seed, today = 12, masalaId = "masala:safe")
    private fun session(c: LabContent = content) = LabPlanner(c.graph, c.evaluators)
        .session(emptyMap(), LabRequest(plan = Plan.PRO, masalaId = "masala:safe"), 9)
    private fun terminal(a: LabSessionAdapter): LabPreparation = runBlocking {
        withTimeout(10_000) { a.state.first { it !is LabPreparation.Loading && it != LabPreparation.Idle } }
    }
    private fun await(latch: CountDownLatch) = assertTrue("Timed out", latch.await(10, TimeUnit.SECONDS))
    private fun withAdapter(
        prepare: (LabContent, Map<String, LearnerState>, LabRequest, Int) -> LabSession =
            { c, s, r, seed -> LabPlanner(c.graph, c.evaluators).session(s, r, seed) },
        completed: CountDownLatch? = null,
        test: (LabSessionAdapter) -> Unit,
    ) {
        val parent = CoroutineScope(SupervisorJob() + Dispatchers.Default)
        val dispatcher = Executors.newFixedThreadPool(2).asCoroutineDispatcher()
        val tracked = object : CoroutineDispatcher() {
            override fun dispatch(context: CoroutineContext, block: Runnable) = dispatcher.dispatch(context, Runnable {
                try { block.run() } finally { completed?.countDown() }
            })
        }
        val adapter = LabSessionAdapter(parent, tracked, prepare)
        try { test(adapter) } finally { adapter.close(); parent.cancel(); dispatcher.close() }
    }

    @Test fun `preparation leaves caller thread and produces only R2 verified items`() {
        val caller = Thread.currentThread()
        val worker = AtomicReference<Thread>()
        withAdapter({ c, s, r, seed ->
            worker.set(Thread.currentThread())
            LabPlanner(c.graph, c.evaluators).session(s, r, seed)
        }) { a ->
            val ticket = a.load(content, input())
            val ready = terminal(a) as LabPreparation.Ready
            assertNotSame(caller, worker.get())
            assertEquals(ticket, ready.ticket)
            assertTrue(ready.session.items.isNotEmpty())
            assertTrue(ready.session.items.all { ExerciseVerifier(content.graph, content.evaluators).verify(it.exercise).ok })
        }
    }

    @Test fun `free quota stops before scheduling and pro may continue`() {
        val calls = AtomicInteger()
        withAdapter({ _, _, _, _ -> calls.incrementAndGet(); session() }) { a ->
            a.load(content, input().copy(doneToday = 10))
            assertEquals(LabEmptyReason.QUOTA, (terminal(a) as LabPreparation.Empty).reason)
            assertEquals(0, calls.get())
            a.load(content, input().copy(doneToday = 100, plan = Plan.PRO))
            assertTrue(terminal(a) is LabPreparation.Ready)
            assertEquals(1, calls.get())
        }
    }

    @Test fun `remaining quota caps even an overfull planner result`() {
        withAdapter({ _, _, _, _ -> session() }) { a ->
            a.load(content, input().copy(doneToday = 9))
            assertEquals(1, (terminal(a) as LabPreparation.Ready).session.items.size)
        }
    }

    @Test fun `request fixes trust lens quota seed and goal without mutating learner`() {
        val seen = AtomicReference<LabRequest>()
        val seedSeen = AtomicInteger()
        val statesSeen = AtomicReference<Map<String, LearnerState>>()
        val errors = mutableMapOf("wrong" to 2)
        val learner = mutableMapOf("skill:x" to LearnerState("skill:x", errors = errors, attempts = 3))
        val entered = CountDownLatch(1); val release = CountDownLatch(1)
        withAdapter({ _, s, r, seed -> seen.set(r); statesSeen.set(s); seedSeen.set(seed); entered.countDown(); await(release); session() }) { a ->
            a.load(content, input(42).copy(lens = "expert", size = 900, doneToday = -1, learner = learner))
            await(entered); errors["wrong"] = 99; learner.clear(); release.countDown(); terminal(a)
            assertEquals(Trust.TRAINING, seen.get().minTrust)
            assertEquals("student", seen.get().lens)
            assertEquals("masala:safe", seen.get().masalaId)
            assertEquals(5, seen.get().size)
            assertEquals(0, seen.get().doneToday)
            assertEquals(42, seedSeen.get())
            assertEquals(2, statesSeen.get().getValue("skill:x").errors["wrong"])
        }
    }

    @Test fun `unknown lens falls back safely and pro preserves valid lens`() {
        val seen = AtomicReference<LabRequest>()
        withAdapter({ _, _, r, _ -> seen.set(r); session() }) { a ->
            a.load(content, input().copy(plan = Plan.PRO, lens = "bogus")); terminal(a)
            assertEquals("student", seen.get().lens)
            a.load(content, input().copy(plan = Plan.PRO, lens = "expert")); terminal(a)
            assertEquals("expert", seen.get().lens)
        }
    }

    @Test fun `targeted free request never silently becomes ordinary session`() {
        val calls = AtomicInteger()
        withAdapter({ _, _, _, _ -> calls.incrementAndGet(); session() }) { a ->
            a.load(content, input().copy(targeted = true))
            assertEquals(LabFailure.TARGETED_REQUIRES_PRO, (terminal(a) as LabPreparation.Failed).reason)
            assertEquals(0, calls.get())
            a.load(content, input().copy(targeted = true, plan = Plan.PRO))
            assertTrue(terminal(a) is LabPreparation.Ready)
        }
    }

    @Test fun `new content wins even if old synchronous planner ignores cancellation`() {
        val entered = CountDownLatch(1); val release = CountDownLatch(1); val oldDone = CountDownLatch(1)
        val completed = CountDownLatch(2)
        withAdapter({ c, _, _, _ ->
            if (c.revision == "revision:1") { entered.countDown(); await(release); oldDone.countDown() }
            session()
        }, completed) { a ->
            a.load(content, input(1)); await(entered)
            val second = a.load(content.copy(revision = "revision:2"), input(2))
            assertEquals(second, (terminal(a) as LabPreparation.Ready).ticket)
            release.countDown(); await(oldDone); await(completed)
            assertEquals(second, (a.state.value as LabPreparation.Ready).ticket)
        }
    }

    @Test fun `Back discards late result and reopening creates fresh ticket`() {
        val entered = CountDownLatch(1); val release = CountDownLatch(1); val done = CountDownLatch(1)
        val completed = CountDownLatch(1)
        val calls = AtomicInteger()
        withAdapter({ _, _, _, _ ->
            if (calls.incrementAndGet() == 1) { entered.countDown(); await(release); done.countDown() }
            session()
        }, completed) { a ->
            val first = a.load(content, input()); await(entered); a.cancel()
            assertEquals(LabPreparation.Idle, a.state.value)
            release.countDown(); await(done); await(completed)
            assertEquals(LabPreparation.Idle, a.state.value)
            val second = a.load(content, input())
            assertTrue(second.generation > first.generation)
            assertEquals(second, (terminal(a) as LabPreparation.Ready).ticket)
        }
    }

    @Test fun `close is terminal and does not cancel parent scope`() {
        val parent = CoroutineScope(SupervisorJob() + Dispatchers.Default)
        val a = LabSessionAdapter(parent)
        a.close()
        assertTrue(parent.isActive)
        assertThrows(IllegalStateException::class.java) { a.load(content, input()) }
        parent.cancel()
    }

    @Test fun `error becomes bounded state and next request can recover`() {
        val calls = AtomicInteger()
        withAdapter({ _, _, _, _ -> if (calls.incrementAndGet() == 1) error("private error") else session() }) { a ->
            a.load(content, input())
            assertEquals(LabFailure.PREPARATION_FAILED, (terminal(a) as LabPreparation.Failed).reason)
            a.load(content, input())
            assertTrue(terminal(a) is LabPreparation.Ready)
        }
    }

    @Test fun `boundary rejects forged result rather than relaxing R2 or blocked masala`() {
        for (text in listOf(graphText.replace("R2", "R1"), graphText.replace("\"variables\":[\"var:a\"]", "\"variables\":[\"var:a\"],\"tags\":[\"unformulated:held\"]"))) {
            withAdapter({ _, _, _, _ -> session() }) { a ->
                a.load(content.copy(graph = Graph.fromJsonl(text)), input())
                assertEquals(LabEmptyReason.NO_VERIFIED_EXERCISES, (terminal(a) as LabPreparation.Empty).reason)
            }
        }
    }

    @Test fun `boundary rejects wrong goal and deduplicates skills`() {
        withAdapter({ _, _, _, _ -> session().let { it.copy(items = it.items + it.items) } }) { a ->
            a.load(content, input())
            val ready = terminal(a) as LabPreparation.Ready
            assertEquals(ready.session.items.size, ready.session.items.map { it.exercise.skill }.distinct().size)
            a.load(content, input().copy(masalaId = "masala:other"))
            assertTrue(terminal(a) is LabPreparation.Empty)
        }
    }

    @Test fun `no cached session survives quota lens or content replacement`() {
        val calls = AtomicInteger()
        withAdapter({ _, _, _, _ -> calls.incrementAndGet(); session() }) { a ->
            val first = a.load(content, input()); terminal(a)
            val next = a.load(content, input().copy(lens = "simple")); terminal(a)
            assertNotEquals(first, next)
            assertEquals(2, calls.get())
            a.load(content.copy(revision = "revision:changed"), input().copy(doneToday = 10))
            assertTrue(terminal(a) is LabPreparation.Empty)
        }
    }
    @Test fun `parent cancellation during blocked CPU work immediately clears Loading`() {
        val parent = CoroutineScope(SupervisorJob() + Dispatchers.Default)
        val dispatcher = Executors.newSingleThreadExecutor().asCoroutineDispatcher()
        val entered = CountDownLatch(1); val release = CountDownLatch(1)
        val a = LabSessionAdapter(parent, dispatcher) { _, _, _, _ -> entered.countDown(); await(release); session() }
        try {
            a.load(content, input()); await(entered)
            parent.cancel()
            assertEquals(LabPreparation.Idle, a.state.value)
            assertThrows(IllegalStateException::class.java) { a.load(content, input()) }
        } finally { release.countDown(); a.close(); dispatcher.close() }
    }

    @Test fun `parent cancellation after Ready clears result and already cancelled parent cannot load`() {
        val parent = CoroutineScope(SupervisorJob() + Dispatchers.Default)
        val a = LabSessionAdapter(parent)
        a.load(content, input()); assertTrue(terminal(a) is LabPreparation.Ready)
        parent.cancel()
        assertEquals(LabPreparation.Idle, a.state.value)
        val b = LabSessionAdapter(parent)
        assertEquals(LabPreparation.Idle, b.state.value)
        assertThrows(IllegalStateException::class.java) { b.load(content, input()) }
        a.close(); b.close()
    }

    @Test fun `serial lane skips cancelled queued request and delivers only latest`() {
        val parent = CoroutineScope(SupervisorJob() + Dispatchers.Default)
        val entered = CountDownLatch(1); val release = CountDownLatch(1)
        val seeds = java.util.Collections.synchronizedList(mutableListOf<Int>())
        val a = LabSessionAdapter(parent, Dispatchers.Default.limitedParallelism(1)) { _, _, _, seed ->
            seeds.add(seed)
            if (seed == 1) { entered.countDown(); await(release) }
            session()
        }
        try {
            a.load(content, input(1)); await(entered)
            a.load(content, input(2))
            val latest = a.load(content, input(3))
            release.countDown()
            assertEquals(latest, (terminal(a) as LabPreparation.Ready).ticket)
            assertEquals(listOf(1, 3), seeds.toList())
        } finally { release.countDown(); a.close(); parent.cancel() }
    }

    @Test fun `same seed is stable but a new ticket is always allocated`() {
        withAdapter { a ->
            a.load(content, input(42))
            val first = terminal(a) as LabPreparation.Ready
            a.load(content, input(42))
            val second = terminal(a) as LabPreparation.Ready
            assertEquals(first.session, second.session)
            assertNotEquals(first.ticket, second.ticket)
        }
    }

    @Test fun `zero and negative size avoid planning and blank revision rejects early`() {
        val calls = AtomicInteger()
        withAdapter({ _, _, _, _ -> calls.incrementAndGet(); session() }) { a ->
            for (size in listOf(0, -1)) {
                a.load(content, input().copy(size = size))
                assertEquals(LabEmptyReason.NO_VERIFIED_EXERCISES, (terminal(a) as LabPreparation.Empty).reason)
            }
            assertThrows(IllegalArgumentException::class.java) { a.load(content.copy(revision = ""), input()) }
            assertEquals(0, calls.get())
        }
    }

    @Test fun `late failure cannot overwrite newer successful content`() {
        val entered = CountDownLatch(1); val release = CountDownLatch(1); val completed = CountDownLatch(2)
        withAdapter({ _, _, _, seed ->
            if (seed == 1) { entered.countDown(); await(release); error("late failure") }
            session()
        }, completed) { a ->
            a.load(content, input(1)); await(entered)
            val latest = a.load(content.copy(revision = "new"), input(2))
            terminal(a); release.countDown(); await(completed)
            assertEquals(latest, (a.state.value as LabPreparation.Ready).ticket)
        }
    }

}
