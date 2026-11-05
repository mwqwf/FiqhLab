package app.fiqhlab

import app.fiqhlab.engine.*
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.first
import org.junit.Assert.*
import org.junit.Test
import java.util.Collections
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicReference
import kotlin.coroutines.CoroutineContext

/** اختبارات عقود اللقطات المحلية؛ ليست رحلة حسابات أو ربطاً بالواجهة أو حجزاً للحصة. */
class LabSessionAdapterReplacementTest {
    private val graphText = """
        {"entity":"Bab","id":"bab:test"}
        {"entity":"Variable","id":"var:a","type":"bool","role":"shart","trust":"R2"}
        {"entity":"Masala","id":"masala:safe","bab_id":"bab:test","variables":["var:a"]}
        {"entity":"Qawl","id":"q:yes","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"WAJIB","conditions":{"var":"var:a","op":"eq","value":true}}}
        {"entity":"Qawl","id":"q:no","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"JAIZ","conditions":{"var":"var:a","op":"eq","value":false}}}
        {"entity":"DecisionTable","masala_id":"masala:safe","source_scope":"hanafi","rows":[{"when":{"var":"var:a","op":"eq","value":true},"then":"WAJIB","qawl_id":"q:yes"},{"when":{"var":"var:a","op":"eq","value":false},"then":"JAIZ","qawl_id":"q:no"}],"default":"UNKNOWN"}
    """.trimIndent()
    private val content = LabContent("revision:old", Graph.fromJsonl(graphText), Evaluators())
    private val replacement = LabContent("revision:new",
        Graph.fromJsonl(graphText.replace("WAJIB", "HARAM").replace("JAIZ", "BATIL")), Evaluators())
    private fun input() = LabSessionInput(seed = 42, today = 12, lens = "simple", masalaId = "masala:safe")
    private fun plan(c: LabContent, s: Map<String, LearnerState>, r: LabRequest, seed: Int) =
        LabPlanner(c.graph, c.evaluators).session(s, r, seed)
    private fun await(latch: CountDownLatch) = assertTrue("انتهت مهلة انتظار الاختبار", latch.await(10, TimeUnit.SECONDS))
    private fun terminal(a: LabSessionAdapter): LabPreparation = runBlocking {
        withTimeout(10_000) { a.state.first { it !is LabPreparation.Loading && it != LabPreparation.Idle } }
    }
    private fun ready(a: LabSessionAdapter) = terminal(a) as LabPreparation.Ready
    private fun withAdapter(
        completed: CountDownLatch? = null,
        prepare: (LabContent, Map<String, LearnerState>, LabRequest, Int) -> LabSession = ::plan,
        test: (LabSessionAdapter, List<LabPreparation>) -> Unit,
    ) {
        val parent = CoroutineScope(SupervisorJob() + Dispatchers.Default)
        val workers = Executors.newFixedThreadPool(2).asCoroutineDispatcher()
        val tracked = object : CoroutineDispatcher() {
            override fun dispatch(context: CoroutineContext, block: Runnable) = workers.dispatch(context, Runnable {
                try { block.run() } finally { completed?.countDown() }
            })
        }
        val a = LabSessionAdapter(parent, tracked, prepare)
        val seen = Collections.synchronizedList(mutableListOf<LabPreparation>())
        val observer = parent.launch(Dispatchers.Unconfined, start = CoroutineStart.UNDISPATCHED) {
            a.state.collect { seen.add(it) }
        }
        try { test(a, seen) } finally { a.close(); observer.cancel(); parent.cancel(); workers.close() }
    }
    private fun assertNeverReady(ticket: LabTicket, seen: List<LabPreparation>) =
        assertFalse(synchronized(seen) { seen.filterIsInstance<LabPreparation.Ready>().any { it.ticket == ticket } })

    @Test fun `تبديل الرسم الفعلي يحجب النتيجة القديمة ويعيد الحكم من اللقطة الجديدة`() {
        val oldEntered = CountDownLatch(1); val newEntered = CountDownLatch(1)
        val releaseOld = CountDownLatch(1); val releaseNew = CountDownLatch(1)
        val oldFinished = CountDownLatch(1)
        val oldSession = AtomicReference<LabSession>(); val newSession = AtomicReference<LabSession>()
        assertNotSame(content.graph, replacement.graph)
        withAdapter(oldFinished, { c, s, r, seed ->
            val result = plan(c, s, r, seed)
            if (c === content) {
                oldSession.set(result); oldEntered.countDown(); await(releaseOld)
            } else {
                assertSame(replacement.graph, c.graph)
                assertSame(replacement.evaluators, c.evaluators)
                newSession.set(result); newEntered.countDown(); await(releaseNew)
            }
            result
        }) { a, seen ->
            try {
                val oldTicket = a.load(content, input()); await(oldEntered)
                val newTicket = a.load(replacement, input()); await(newEntered)
                assertEquals(LabPreparation.Loading(newTicket), a.state.value)
                releaseOld.countDown(); await(oldFinished)
                assertEquals(LabPreparation.Loading(newTicket), a.state.value)
                assertNeverReady(oldTicket, seen)
                releaseNew.countDown()
                val result = ready(a)
                assertEquals(newTicket, result.ticket)
                assertEquals(newSession.get().items, result.session.items)
                assertNotEquals(oldSession.get().items, result.session.items)
                assertEquals(1, result.session.items.size)
                val exercise = result.session.items.single().exercise
                assertTrue((exercise.correct as Answer.Choice).refs.single() in setOf("HARAM", "BATIL"))
                assertTrue(ExerciseVerifier(replacement.graph, replacement.evaluators).verify(exercise).ok)
                assertFalse(ExerciseVerifier(content.graph, content.evaluators).verify(exercise).ok)
                assertNeverReady(oldTicket, seen)
            } finally { releaseOld.countDown(); releaseNew.countDown() }
        }
    }

    @Test fun `مدقق الحد يرفض تمرين الرسم القديم ولو تشابهت معرفات الرسم الجديد`() {
        val calls = AtomicInteger()
        withAdapter(prepare = { c, s, r, seed ->
            plan(if (calls.incrementAndGet() == 1) content else c, s, r, seed)
        }) { a, _ ->
            a.load(replacement, input())
            assertEquals(LabEmptyReason.NO_VERIFIED_EXERCISES, (terminal(a) as LabPreparation.Empty).reason)
            val ticket = a.load(replacement, input())
            val result = ready(a)
            assertEquals(ticket, result.ticket)
            assertEquals(1, result.session.items.size)
            assertTrue(ExerciseVerifier(replacement.graph, replacement.evaluators).verify(result.session.items.single().exercise).ok)
        }
    }

    @Test fun `تبديل لقطة المتعلم أثناء التخطيط يستخدم ضعف المتعلم الجديد ولا يسرب السابق`() {
        val otherText = graphText.replace("masala:safe", "masala:other").replace("var:a", "var:b")
            .replace("q:yes", "q:other:yes").replace("q:no", "q:other:no")
        val shared = LabContent("revision:shared", Graph.merge(listOf(content.graph, Graph.fromJsonl(otherText))), Evaluators())
        val oldSkill = SkillId.of(Kind.HUKM_ON_MATN, "masala:safe")
        val newSkill = SkillId.of(Kind.HUKM_ON_MATN, "masala:other")
        val oldLearner = mapOf(oldSkill to LearnerState(oldSkill, errors = mapOf("old-error" to 5), attempts = 3))
        val newErrors = mutableMapOf("new-error" to 7)
        val newLearner = mutableMapOf(newSkill to LearnerState(newSkill, errors = newErrors, attempts = 1))
        val request = input().copy(plan = Plan.PRO, targeted = true, masalaId = null, size = 1)
        val enteredOld = CountDownLatch(1); val enteredNew = CountDownLatch(1)
        val releaseOld = CountDownLatch(1); val releaseNew = CountDownLatch(1); val oldFinished = CountDownLatch(1)
        val newSnapshot = AtomicReference<Map<String, LearnerState>>()
        withAdapter(oldFinished, { c, s, r, seed ->
            if (oldSkill in s) { enteredOld.countDown(); await(releaseOld) }
            else { newSnapshot.set(s); enteredNew.countDown(); await(releaseNew) }
            plan(c, s, r, seed)
        }) { a, seen ->
            try {
                val oldTicket = a.load(shared, request.copy(learner = oldLearner)); await(enteredOld)
                val newTicket = a.load(shared, request.copy(learner = newLearner)); await(enteredNew)
                newErrors["new-error"] = 99; newLearner.clear()
                releaseOld.countDown(); await(oldFinished)
                assertEquals(LabPreparation.Loading(newTicket), a.state.value)
                assertNeverReady(oldTicket, seen)
                releaseNew.countDown()
                val result = ready(a)
                assertEquals(newTicket, result.ticket)
                assertEquals(7, newSnapshot.get().getValue(newSkill).errors["new-error"])
                assertEquals(setOf(newSkill), newSnapshot.get().keys)
                assertEquals(newSkill, result.session.items.single().exercise.skill)
                assertEquals(Origin.WEAK, result.session.items.single().origin)
                assertTrue(ExerciseVerifier(shared.graph, shared.evaluators).verify(result.session.items.single().exercise).ok)
                assertNeverReady(oldTicket, seen)
            } finally { releaseOld.countDown(); releaseNew.countDown() }
        }
    }

    @Test fun `إبطال الحساب ثم تحميل مدخلات متطابقة ينشئ جيلا جديدا دون إظهار الطلب الملغى`() {
        val entered = CountDownLatch(1); val release = CountDownLatch(1); val finished = CountDownLatch(2)
        val calls = AtomicInteger()
        withAdapter(finished, { c, s, r, seed ->
            if (calls.incrementAndGet() == 1) { entered.countDown(); await(release) }
            plan(c, s, r, seed)
        }) { a, seen ->
            try {
                val oldTicket = a.load(content, input()); await(entered)
                // تبديل الحساب مسؤولية المستدعي حتى عندما تتساوى الخرائط والخطة والمدخلات.
                a.cancel()
                assertEquals(LabPreparation.Idle, a.state.value)
                val newTicket = a.load(content, input())
                val result = ready(a)
                release.countDown(); await(finished)
                assertTrue(newTicket.generation > oldTicket.generation)
                assertEquals(newTicket, result.ticket)
                assertEquals(result, a.state.value)
                assertNeverReady(oldTicket, seen)
            } finally { release.countDown() }
        }
    }

    @Test fun `إعادة التحميل بحصة مستنفدة تبطل نتيجة طلب جار ذي حصة أقدم`() {
        val entered = CountDownLatch(1); val release = CountDownLatch(1); val finished = CountDownLatch(1)
        val calls = AtomicInteger()
        withAdapter(finished, { c, s, r, seed ->
            calls.incrementAndGet(); entered.countDown(); await(release); plan(c, s, r, seed)
        }) { a, seen ->
            try {
                val oldTicket = a.load(content, input().copy(doneToday = 9)); await(entered)
                val newTicket = a.load(content, input().copy(doneToday = 10))
                val empty = LabPreparation.Empty(newTicket, LabEmptyReason.QUOTA)
                assertEquals(empty, a.state.value)
                release.countDown(); await(finished)
                assertEquals(empty, a.state.value)
                assertEquals(1, calls.get())
                assertNeverReady(oldTicket, seen)
            } finally { release.countDown() }
        }
    }

    @Test fun `الحصة لقطة لكل محول ولا تحجز المتبقي بين محولين متزامنين`() {
        val entered = CountDownLatch(2); val release = CountDownLatch(1)
        val prepare = { c: LabContent, s: Map<String, LearnerState>, r: LabRequest, seed: Int ->
            entered.countDown(); await(release); plan(c, s, r, seed)
        }
        withAdapter(prepare = prepare) { a, _ ->
            withAdapter(prepare = prepare) { b, _ ->
                try {
                    val snapshot = input().copy(doneToday = 9)
                    a.load(content, snapshot); b.load(content, snapshot); await(entered)
                    release.countDown()
                    val first = ready(a); val second = ready(b)
                    assertEquals(1, first.session.items.size)
                    assertEquals(1, second.session.items.size)
                    // هذا حد موثق للتحضير؛ الاستهلاك الذري عند قبول الإجابة ليس ضمن المحول.
                    assertEquals(2, first.session.items.size + second.session.items.size)
                    assertEquals(9, snapshot.doneToday)
                } finally { release.countDown() }
            }
        }
    }
}
