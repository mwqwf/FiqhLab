package app.fiqhlab

import android.content.Context
import android.os.Looper
import androidx.activity.ComponentActivity
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.*
import kotlinx.coroutines.*
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Robolectric
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class LabContentRecoveryTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    // قيد Robolectric معروف: فتح البايتات ممكن وسرد جذر الأصول فارغ. هذا ليس اختبار اكتشاف على هاتف.
    private val ids = listOf("dev", "faraid", "hajj", "salah", "sawm", "zakat")
    private fun real() = Packs.loadBundled(ctx, ids, "faraid")
    private fun tiny(dev: Boolean = false) = Loaded(PackManifest("test", 1, 1, dev, "test"), Graph.fromJsonl(""))

    @Test fun choiceExcludesSamplesAndDoesNotChangeTheDefault() {
        val p = Prefs(ctx)
        assertEquals("dev", p.pack)
        val recovery = LabContentRecovery(listOf("zakat", "dev", "faraid_preview", "faraid"), { tiny() }, {})
        assertEquals("faraid", recovery.choice)
        assertEquals("dev", PackChoice.choose(p.pack, ids))
        assertEquals("dev", p.pack)
    }

    @Test fun absentRealPacksCannotStartLoading() = runBlocking {
        var called = false
        for (all in listOf(emptyList(), listOf("dev", "faraid_preview"))) {
            val r = LabContentRecovery(all, { called = true; tiny() }, { called = true })
            assertNull(r.choice); r.open()
        }
        assertFalse(called)
    }

    @Test fun realBytesRemainVerifiedWithR2AndQuotaGuards() {
        val p = Prefs(ctx)
        val dev = Packs.loadBundled(ctx, ids, "dev")
        assertTrue(dev.manifest.dev)
        assertTrue(buildSession(dev, UiState(p), null, false, 7).isEmpty())
        val d = real()
        assertFalse(d.manifest.dev)
        assertEquals(1086, d.graph.of("Masala").size)
        assertEquals("dev", p.pack) // التحقق المسبق لم يكتب الاختيار
        for (plan in Plan.entries) {
            val u = UiState(p).also { it.plan = plan; it.lens = "student" }
            val session = buildSession(d, u, null, false, 7)
            assertEquals(5, session.size)
            assertTrue(session.all { ExerciseVerifier(d.graph, d.ev, Trust.TRAINING).verify(it).ok })
        }
        repeat(Capabilities.FREE_DAILY_EXERCISES) { p.countExercise(today()) }
        val free = UiState(p).also { it.plan = Plan.FREE; it.lens = "expert" }
        assertEquals("student", free.allowedLens)
        assertTrue(buildSession(d, free, null, false, 7).isEmpty())
        assertTrue(buildSession(d, free, null, true, 7).isEmpty())
        assertTrue(p.learner().isEmpty())
    }

    @Test fun renamedDevCannotMasqueradeAsRealContent() = runBlocking {
        var activated = false
        val r = LabContentRecovery(listOf("looks_real"), { tiny(dev = true) }, { activated = true })
        r.open()
        assertTrue(r.failed); assertFalse(activated); assertFalse(r.loading)
    }

    @Test fun duplicateAndStaleCallbacksCannotActivateTwice() = runBlocking {
        val gate = CompletableDeferred<Loaded>(); var prepared = 0; var activated = 0
        val r = LabContentRecovery(ids, { prepared++; gate.await() }, { activated++ })
        val first = launch(start = CoroutineStart.UNDISPATCHED) { r.open() }
        r.open(); assertTrue(r.loading); assertEquals(1, prepared)
        gate.complete(tiny()); first.join(); r.open()
        assertEquals(1, prepared); assertEquals(1, activated)
    }

    @Test fun closingWhileLoadingNeverActivates() = runBlocking {
        val gate = CompletableDeferred<Loaded>(); var activated = false
        val r = LabContentRecovery(ids, { gate.await() }, { activated = true })
        val job = launch(start = CoroutineStart.UNDISPATCHED) { r.open() }
        r.close(); gate.complete(tiny()); job.join(); r.open()
        assertFalse(activated); assertFalse(r.failed)
    }

    @Test fun cancelledLoadingNeverActivates() = runBlocking {
        var activated = false
        val r = LabContentRecovery(ids, { awaitCancellation() }, { activated = true })
        val job = launch(start = CoroutineStart.UNDISPATCHED) { r.open() }
        job.cancelAndJoin()
        assertFalse(activated); assertFalse(r.failed); assertFalse(r.loading)
    }

    @Test fun preparationFailureIsRetryableWithoutChangingSelectionOrLearner() = runBlocking {
        val p = Prefs(ctx); var calls = 0
        val r = LabContentRecovery(ids, { if (++calls == 1) error("فشل تحقّق") else tiny() }, { p.pack = it })
        r.open(); assertTrue(r.failed); assertEquals("dev", p.pack)
        r.open(); assertFalse(r.failed); assertEquals("faraid", p.pack)
        assertEquals(0, p.doneToday(today())); assertTrue(p.learner().isEmpty())
    }
    @Test fun liveContextInvalidationBeforeDisposalPreventsActivation() = runBlocking {
        val gate = CompletableDeferred<Loaded>(); var current = true; var activated = false
        val r = LabContentRecovery(ids, { gate.await() }, { activated = true }, { current })
        val job = launch(start = CoroutineStart.UNDISPATCHED) { r.open() }
        current = false // تغير السياق الحي قبل التخلص من الشاشة
        gate.complete(tiny()); job.join()
        assertFalse(activated); assertFalse(r.failed)
        r.open(); assertFalse(r.loading)
    }

    @Test fun completeActivityRestartPreservesAllNonPackPreferences() {
        val controller = Robolectric.buildActivity(ComponentActivity::class.java).setup()
        val old = controller.get()
        val p = Prefs(old)
        p.lang = "ar"; p.lens = "student"; p.plan = Plan.PRO; p.madhhab = "hanafi"
        p.countExercise(today())
        var closed = false
        restartWithRealContent(old.localized("ar"), "faraid") { closed = true }
        shadowOf(Looper.getMainLooper()).idle()
        assertTrue(closed); assertTrue(old.isDestroyed)
        assertNotSame(old, controller.get())
        val fresh = Prefs(controller.get())
        assertEquals("faraid", fresh.pack); assertEquals("ar", fresh.lang)
        assertEquals("student", fresh.lens); assertEquals(Plan.PRO, fresh.plan)
        assertEquals("hanafi", fresh.madhhab); assertEquals(1, fresh.doneToday(today()))
        assertTrue(fresh.learner().isEmpty())
        controller.pause().stop().destroy()
    }

    @Test fun missingOrFinishingActivityCannotPersistAChoice() {
        val p = Prefs(ctx)
        assertTrue(runCatching { restartWithRealContent(ctx, "faraid") {} }.isFailure)
        assertEquals("dev", p.pack)
        val controller = Robolectric.buildActivity(ComponentActivity::class.java).setup()
        val activity = controller.get(); activity.finish()
        assertTrue(runCatching { restartWithRealContent(activity, "faraid") {} }.isFailure)
        assertEquals("dev", p.pack)
        controller.pause().stop().destroy()
    }

    @Test fun restartFailureRestoresPreviousChoice() {
        val controller = Robolectric.buildActivity(FailingRecreateActivity::class.java).setup()
        val activity = controller.get(); val p = Prefs(activity)
        p.pack = "dev"
        var invalidated = false
        assertTrue(runCatching { restartWithRealContent(activity, "faraid") { invalidated = true } }.isFailure)
        assertFalse(invalidated)
        assertEquals("dev", p.pack)
        controller.pause().stop().destroy()
    }

}

class FailingRecreateActivity : ComponentActivity() {
    override fun recreate() { error("رفض إعادة الإنشاء") }
}
