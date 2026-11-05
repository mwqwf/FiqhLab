package app.fiqhlab

import android.content.Context
import androidx.compose.material3.Surface
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.remember
import androidx.compose.runtime.mutableStateOf
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.Graph
import app.fiqhlab.engine.PackManifest
import app.fiqhlab.engine.UpdateResult
import app.fiqhlab.engine.UpdateResult.Outcome
import java.util.Collections
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import org.junit.Assert.*
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** الإعدادات الفعلية مع جالب محلي فقط؛ لا شبكة ولا تعديل لأي محتوى مشحون. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "en-rUS-w411dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class SettingsUpdateBatchUiTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private lateinit var ui: UiState
    private val currentData = mutableStateOf<Loaded?>(null)
    private val updated = UpdateResult(Outcome.UPDATED, version = 2)
    private val rejected = UpdateResult(Outcome.REJECTED, reasonCode = "graph_unreadable")
    private val offline = UpdateResult(Outcome.OFFLINE, reasonCode = "manifest_fetch")

    @Before fun reset() {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
        ui = UiState(Prefs(ctx).apply { onboarded = true; lang = "en" })
    }

    private fun show(ids: List<String> = listOf("first", "second"), updater: (Context, String) -> UpdateResult) {
        val data = Loaded(PackManifest(ids.joinToString("+"), 1, 1, false, "fixture"), Graph.fromJsonl(""))
        currentData.value = data
        compose.setContent {
            val localized = remember(ui.lang) { ctx.localized(ui.lang) }
            CompositionLocalProvider(LocalContext provides localized, LocalResources provides localized.resources,
                LocalPackUpdater provides updater) {
                FiqhTheme(dark = false, lang = ui.lang) {
                    Surface { SettingsTab(currentData.value!!, ui, advancedOpen = true, go = {}) }
                }
            }
        }
        button().performScrollTo()
    }

    private fun button() = compose.onNodeWithText(ctx.localized(ui.lang).getString(R.string.check_updates))
    private fun text(result: UpdateResult, lang: String = ui.lang) =
        updateMessage(ctx.localized(lang), result.outcome.name.lowercase(), result.reasonCode)
    private fun shown(value: String) = compose.onAllNodesWithText(value, substring = true).fetchSemanticsNodes().isNotEmpty()
    private fun awaitEnabled() = compose.waitUntil(10_000) {
        !button().fetchSemanticsNode().config.contains(androidx.compose.ui.semantics.SemanticsProperties.Disabled)
    }
    private fun assertResult(result: UpdateResult, lang: String = ui.lang) {
        assertTrue("Every pack outcome must remain visible in the batch: ${result.outcome}", shown(text(result, lang)))
    }

    private fun mixed(first: UpdateResult, second: UpdateResult) {
        val requested = Collections.synchronizedList(mutableListOf<String>())
        val completed = CountDownLatch(2)
        show { _, id ->
            requested += id
            completed.countDown()
            if (id == "first") first else second
        }
        button().performClick()
        assertTrue(completed.await(10, TimeUnit.SECONDS))
        awaitEnabled()
        assertEquals(listOf("first", "second"), requested.toList())
        assertResult(first)
        assertResult(second)
        // وجود تحديث واحد يستلزم بقاء تعليمات إعادة الفتح، ولو رفضت حزمة أخرى.
        assertResult(updated)
        assertEquals(0, ui.prefs.doneToday(today()))
        assertTrue(ui.prefs.learner().isEmpty())
    }

    @Test fun updatedThenRejectedShowsBothOutcomes() = mixed(updated, rejected)
    @Test fun rejectedThenUpdatedStillShowsInstalledUpdate() = mixed(rejected, updated)
    @Test fun updatedThenOfflineShowsBothOutcomes() = mixed(updated, offline)
    @Test fun offlineThenUpdatedStillShowsInstalledUpdate() = mixed(offline, updated)

    @Test fun allUpToDateStillFinishesWithAnEnabledButton() {
        val result = UpdateResult(Outcome.UP_TO_DATE)
        val completed = CountDownLatch(2)
        show { _, _ -> completed.countDown(); result }
        button().performClick()
        assertTrue(completed.await(10, TimeUnit.SECONDS))
        awaitEnabled()
        assertResult(result)
    }

    @Test fun sameClickCallbackBeforeNextFrameStartsOnlyOneBatch() {
        val entered = CountDownLatch(1)
        val secondEntered = CountDownLatch(2)
        val release = CountDownLatch(1)
        val calls = AtomicInteger()
        show(listOf("only")) { _, _ ->
            calls.incrementAndGet()
            entered.countDown()
            secondEntered.countDown()
            check(release.await(10, TimeUnit.SECONDS))
            updated
        }
        val click = button().fetchSemanticsNode().config[SemanticsActions.OnClick].action!!
        try {
            compose.runOnIdle { click(); click() }
            assertTrue(entered.await(10, TimeUnit.SECONDS))
            secondEntered.await(1, TimeUnit.SECONDS)
            assertEquals("Disabling the next rendered button is not an entry guard", 1, calls.get())
        } finally { release.countDown() }
        awaitEnabled()
        assertResult(updated)
    }

    @Test fun unexpectedUpdaterExceptionShowsFailureAndAllowsRetry() {
        val calls = AtomicInteger()
        show(listOf("only")) { _, _ ->
            if (calls.incrementAndGet() == 1) throw IllegalStateException("internal fixture detail must not reach the UI")
            updated
        }
        button().performClick()
        awaitEnabled()
        assertTrue("Unexpected failure must become a localized result", shown(ctx.localized("en").getString(R.string.update_rejected)))
        assertFalse(shown("internal fixture detail"))
        button().performClick()
        compose.waitUntil(10_000) { calls.get() == 2 && shown(text(updated)) }
        button().assertIsEnabled()
    }

    @Test fun completedOutcomeFollowsCurrentSettingsLanguage() {
        val completed = CountDownLatch(1)
        show(listOf("only")) { _, _ -> completed.countDown(); updated }
        button().performClick()
        assertTrue(completed.await(10, TimeUnit.SECONDS))
        awaitEnabled()
        assertResult(updated, "en")
        compose.runOnIdle { ui.lang = "ar"; ui.prefs.lang = "ar" }
        assertResult(updated, "ar")
        assertFalse("Do not retain the previous language's completion text", shown(text(updated, "en")))
    }

    @Test fun completionUsesLanguageSelectedWhileUpdateWasRunning() {
        val entered = CountDownLatch(1)
        val release = CountDownLatch(1)
        show(listOf("only")) { _, _ ->
            entered.countDown()
            check(release.await(10, TimeUnit.SECONDS))
            updated
        }
        try {
            button().performClick()
            assertTrue(entered.await(10, TimeUnit.SECONDS))
            compose.runOnIdle { ui.lang = "ar"; ui.prefs.lang = "ar" }
        } finally { release.countDown() }
        awaitEnabled()
        assertResult(updated, "ar")
        assertFalse(shown(text(updated, "en")))
    }
    @Test fun collapsingSettingsStopsTheRemainingBatchAndDiscardsLateResults() {
        val entered = CountDownLatch(1)
        val release = CountDownLatch(1)
        val returned = CountDownLatch(1)
        val calls = AtomicInteger()
        show { _, _ ->
            calls.incrementAndGet()
            entered.countDown()
            try { check(release.await(10, TimeUnit.SECONDS)); updated }
            finally { returned.countDown() }
        }
        try {
            button().performClick()
            assertTrue(entered.await(10, TimeUnit.SECONDS))
            compose.onNodeWithText(ctx.getString(R.string.advanced_options)).performScrollTo().performClick()
            button().assertDoesNotExist()
        } finally { release.countDown() }
        assertTrue(returned.await(10, TimeUnit.SECONDS))
        compose.waitForIdle()
        compose.onNodeWithText(ctx.getString(R.string.advanced_options)).performClick()
        button().performScrollTo().assertIsEnabled()
        assertEquals(1, calls.get())
        assertFalse(shown(text(updated)))
    }

    @Test fun changedSelectedPackRejectsTheLateResultWithoutStartingTheNextPack() {
        val entered = CountDownLatch(1)
        val release = CountDownLatch(1)
        val calls = AtomicInteger()
        show { _, _ ->
            calls.incrementAndGet()
            entered.countDown()
            check(release.await(10, TimeUnit.SECONDS))
            updated
        }
        try {
            button().performClick()
            assertTrue(entered.await(10, TimeUnit.SECONDS))
            compose.runOnIdle { ui.prefs.pack = "replacement" }
        } finally { release.countDown() }
        awaitEnabled()
        assertEquals(1, calls.get())
        assertFalse(shown(text(updated)))
    }

    @Test fun replacingLoadedDataDoesNotMixOldResultsIntoTheNewBatch() {
        val entered = CountDownLatch(1)
        val release = CountDownLatch(1)
        val returned = CountDownLatch(1)
        val requested = Collections.synchronizedList(mutableListOf<String>())
        show { _, id ->
            requested += id
            if (id == "first") {
                entered.countDown()
                try { check(release.await(10, TimeUnit.SECONDS)); updated }
                finally { returned.countDown() }
            } else rejected
        }
        try {
            button().performClick()
            assertTrue(entered.await(10, TimeUnit.SECONDS))
            compose.runOnIdle {
                currentData.value = Loaded(PackManifest("replacement", 2, 1, false, "fixture"), Graph.fromJsonl(""))
            }
            button().assertIsEnabled()
        } finally { release.countDown() }
        assertTrue(returned.await(10, TimeUnit.SECONDS))
        button().performClick()
        compose.waitUntil(10_000) { shown(text(rejected)) }
        button().assertIsEnabled()
        assertEquals(listOf("first", "replacement"), requested.toList())
        assertFalse(shown(text(updated)))
        assertResult(rejected)
    }

}
