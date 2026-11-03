package app.fiqhlab

import android.content.Context
import androidx.compose.material3.Surface
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.*
import kotlinx.coroutines.*
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "ar-rSA-w411dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class LabContentRecoveryUiTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext<Context>().localized("ar")
    private val ids = listOf("dev", "faraid", "hajj", "salah", "sawm", "zakat")
    private fun show(body: @Composable () -> Unit) {
        val c = ctx
        compose.setContent { CompositionLocalProvider(LocalContext provides c, LocalResources provides c.resources) {
            FiqhTheme(dark = false, lang = "ar") { Surface { androidx.compose.foundation.layout.Column { body() } } }
        } }
    }
    private fun action() = compose.onNodeWithTag("lab_open_real_content").fetchSemanticsNode()
        .config[SemanticsActions.OnClick].action!!

    @Test fun actualDevScreenExplainsWhyThereIsNoQuestionWithoutLoweringTrust() {
        val p = Prefs(ctx); val d = Packs.loadBundled(ctx, ids, "dev"); val u = UiState(p)
        show { LabScreen(d, u, null, false, {}, {}, seed = 7) }
        compose.waitUntil(20_000) { compose.onAllNodesWithText(ctx.getString(R.string.lab_dev_empty)).fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithTag("lab_check").assertDoesNotExist()
        compose.runOnIdle { assertEquals("dev", p.pack); assertTrue(p.learner().isEmpty()); assertEquals(0, p.doneToday(today())) }
    }

    @Test fun explicitChoiceLoadsRealBytesAndShowsVerifiedQuestion() {
        val p = Prefs(ctx); val u = UiState(p); var loaded by mutableStateOf<Loaded?>(null)
        var prepared: Loaded? = null
        val r = LabContentRecovery(ids,
            { id -> withContext(Dispatchers.Default) { Packs.loadBundled(ctx, ids, id) }.also { prepared = it } },
            { p.pack = it; loaded = prepared })
        show {
            val d = loaded
            if (d == null) LabEmptyMessage(true, LabEmptyReason.NO_VERIFIED_EXERCISES, r)
            else LabScreen(d, u, null, false, {}, {}, seed = 7)
        }
        compose.onNodeWithText(ctx.getString(R.string.lab_dev_empty)).assertExists()
        compose.onNodeWithTag("lab_open_real_content").performClick()
        compose.waitUntil(20_000) { compose.onAllNodesWithTag("lab_check").fetchSemanticsNodes().isNotEmpty() }
        compose.runOnIdle {
            assertEquals("faraid", p.pack); assertFalse(loaded!!.manifest.dev)
            assertEquals(0, p.doneToday(today())); assertTrue(p.learner().isEmpty())
            assertTrue(buildSession(loaded!!, u, null, false, 7).all { ExerciseVerifier(loaded!!.graph, loaded!!.ev).verify(it).ok })
        }
    }

    @Test fun quotaAndRealEmptyStatesDoNotOfferAContentSwitch() {
        val r = LabContentRecovery(ids, { error("لا ينفذ") }, { error("لا ينفذ") })
        show { LabEmptyMessage(true, LabEmptyReason.QUOTA, r) }
        compose.onNodeWithText(ctx.getString(R.string.quota_reached)).assertExists()
        compose.onNodeWithTag("lab_open_real_content").assertDoesNotExist()
    }

    @Test fun emptyRealContentDoesNotOfferDevelopmentRecovery() {
        val r = LabContentRecovery(ids, { error("لا ينفذ") }, {})
        show { LabEmptyMessage(false, LabEmptyReason.NO_VERIFIED_EXERCISES, r) }
        compose.onNodeWithText(ctx.getString(R.string.no_exercises)).assertExists()
        compose.onNodeWithTag("lab_open_real_content").assertDoesNotExist()
    }

    @Test fun noRealCandidateShowsExplanationWithoutDeadButton() {
        val r = LabContentRecovery(listOf("dev", "faraid_preview"), { error("لا ينفذ") }, {})
        show { LabEmptyMessage(true, LabEmptyReason.NO_VERIFIED_EXERCISES, r) }
        compose.onNodeWithText(ctx.getString(R.string.lab_dev_empty)).assertExists()
        compose.onNodeWithTag("lab_open_real_content").assertDoesNotExist()
    }

    @Test fun loadingBlocksDuplicateClicksAndDisposalBlocksActivation() {
        val gate = CompletableDeferred<Loaded>(); var calls = 0; var activated = 0
        var open by mutableStateOf(true)
        val r = LabContentRecovery(ids, { calls++; gate.await() }, { activated++ })
        show { if (open) LabEmptyMessage(true, LabEmptyReason.NO_VERIFIED_EXERCISES, r) }
        val click = action()
        compose.runOnIdle { click(); click() }
        compose.onNodeWithTag("lab_content_loading").assertExists()
        compose.onNodeWithTag("lab_open_real_content").assertIsNotEnabled()
        compose.runOnIdle { assertEquals(1, calls); open = false }
        compose.runOnIdle { gate.complete(Loaded(PackManifest("test", 1, 1, false, ""), Graph.fromJsonl(""))) }
        compose.runOnIdle { assertEquals(0, activated) }
    }

    @Test fun failureIsVisibleAndRetryDoesNotInventContentOrWriteProgress() {
        val p = Prefs(ctx); var calls = 0
        val r = LabContentRecovery(ids, { calls++; error("حزمة معطوبة") }, { p.pack = it })
        show { LabEmptyMessage(true, LabEmptyReason.NO_VERIFIED_EXERCISES, r) }
        compose.onNodeWithTag("lab_open_real_content").performClick()
        compose.onNodeWithText(ctx.getString(R.string.lab_open_real_content_failed)).assertExists()
        compose.onNodeWithTag("lab_open_real_content").performClick()
        compose.runOnIdle { assertEquals(2, calls); assertEquals("dev", p.pack); assertTrue(p.learner().isEmpty()); assertEquals(0, p.doneToday(today())) }
    }
}
