package app.fiqhlab

import android.content.Context
import androidx.compose.material3.Surface
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.semantics.SemanticsActions
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.*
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
class LabUiRegressionTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext<Context>().localized("ar")
    private val graphText = """
        {"entity":"Bab","id":"bab:test"}
        {"entity":"Variable","id":"var:a","type":"bool","role":"shart","trust":"R2"}
        {"entity":"Masala","id":"masala:safe","bab_id":"bab:test","variables":["var:a"]}
        {"entity":"Qawl","id":"q:yes","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"WAJIB","conditions":{"var":"var:a","op":"eq","value":true}}}
        {"entity":"Qawl","id":"q:no","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"JAIZ","conditions":{"var":"var:a","op":"eq","value":false}}}
        {"entity":"DecisionTable","masala_id":"masala:safe","source_scope":"hanafi","rows":[{"when":{"var":"var:a","op":"eq","value":true},"then":"WAJIB","qawl_id":"q:yes"},{"when":{"var":"var:a","op":"eq","value":false},"then":"JAIZ","qawl_id":"q:no"}],"default":"UNKNOWN"}
    """.trimIndent()
    private fun data(trust: String = "R2") = Loaded(PackManifest("test", 1, 1, true, ""), Graph.fromJsonl(graphText.replace("R2", trust)))
    private fun state() = UiState(Prefs(ctx)).also { it.plan = Plan.FREE; it.lens = "simple"; it.lang = "ar" }
    private fun show(body: @Composable () -> Unit) {
        val c = ctx
        compose.setContent { CompositionLocalProvider(LocalContext provides c, LocalResources provides c.resources) {
            FiqhTheme(dark = false, lang = "ar") { Surface { body() } }
        } }
    }
    private fun ready() { compose.waitUntil(20_000) { compose.onAllNodesWithTag("lab_check").fetchSemanticsNodes().isNotEmpty() } }
    private fun pick(d: Loaded, u: UiState) {
        val ex = buildSession(d, u, "masala:safe", false, 7).first()
        val correct = (ex.correct as Answer.Choice).refs.single()
        compose.onNodeWithText(d.texts.hukm(correct, "ar")).performScrollTo().performClick()
    }
    private fun clickAction(tag: String): () -> Boolean = compose.onNodeWithTag(tag)
        .fetchSemanticsNode().config[SemanticsActions.OnClick].action!!

    @Test fun liveAsyncScreenGradesOnceAndPreservesSeedAcrossRecomposition() {
        val d = data(); val u = state(); var extra by mutableStateOf(false)
        show { if (extra) androidx.compose.material3.Text("extra"); LabScreen(d, u, "masala:safe", false, {}, {}, seed = 7) }
        ready(); pick(d, u)
        val check = clickAction("lab_check")
        compose.runOnIdle { assertTrue(check()); check(); extra = true }
        compose.onNodeWithTag("lab_next").assertExists()
        compose.runOnIdle { assertEquals(1, u.prefs.doneToday(today())); assertEquals(1, u.prefs.learner().values.sumOf { it.attempts }) }
        val next = clickAction("lab_next")
        compose.runOnIdle { next(); next(); check() }
        compose.runOnIdle { assertEquals(1, u.prefs.doneToday(today())) }
    }

    @Test fun replacingContentWithR1HidesOldQuestionAndDisablesCapturedCheck() {
        var d by mutableStateOf(data()); val u = state()
        show { LabScreen(d, u, "masala:safe", false, {}, {}, seed = 7) }
        ready(); pick(d, u); val old = clickAction("lab_check")
        compose.runOnIdle { d = data("R1") }
        compose.waitUntil(20_000) { compose.onAllNodesWithText(ctx.getString(R.string.no_exercises)).fetchSemanticsNodes().isNotEmpty() }
        compose.runOnIdle { old(); assertEquals(0, u.prefs.doneToday(today())); assertTrue(u.prefs.learner().isEmpty()) }
    }

    @Test fun disposalAndReopenRejectOldCallbacksWithoutPersisting() {
        val d = data(); val u = state(); var open by mutableStateOf(true)
        show { if (open) LabScreen(d, u, "masala:safe", false, {}, { open = false }, seed = 7) }
        ready(); pick(d, u); val old = clickAction("lab_check")
        compose.runOnIdle { open = false }
        compose.runOnIdle { old(); assertEquals(0, u.prefs.doneToday(today())); open = true }
        ready(); compose.runOnIdle { old(); assertEquals(0, u.prefs.doneToday(today())) }
    }

    @Test fun quotaIsRecheckedWhenAnotherSessionConsumesTheLastSlot() {
        val d = data(); val u = state(); repeat(9) { u.prefs.countExercise(today()) }
        show { LabScreen(d, u, "masala:safe", false, {}, {}, seed = 7) }
        ready(); pick(d, u); val check = clickAction("lab_check")
        compose.runOnIdle { u.prefs.countExercise(today()); check(); assertEquals(10, u.prefs.doneToday(today())); assertTrue(u.prefs.learner().isEmpty()) }
        compose.onNodeWithText(ctx.getString(R.string.quota_reached)).assertExists()
    }

    @Test fun liveContextChangeRejectsCheckEvenBeforeRecomposition() {
        val d = data(); val u = state()
        show { LabScreen(d, u, "masala:safe", false, {}, {}, seed = 7) }
        ready(); pick(d, u); val check = clickAction("lab_check")
        compose.runOnIdle { u.lens = "student"; check(); assertEquals(0, u.prefs.doneToday(today())) }
        ready()
    }

    @Test fun restoreRevisionInvalidatesCapturedQuestion() {
        val d = data(); val u = state()
        show { LabScreen(d, u, "masala:safe", false, {}, {}, seed = 7) }
        ready(); pick(d, u); val old = clickAction("lab_check")
        compose.runOnIdle { u.reload(); old(); assertTrue(u.prefs.learner().isEmpty()) }
        ready()
    }
    @Test fun defaultSeedSurvivesOrdinaryParentRecomposition() {
        val d = data(); val u = state(); var extra by mutableStateOf(false)
        show { if (extra) androidx.compose.material3.Text("extra"); LabScreen(d, u, "masala:safe", false, {}, {}) }
        ready()
        compose.onNodeWithText(d.texts.hukm("WAJIB", "ar")).performScrollTo().performClick()
        compose.onNodeWithTag("lab_check").performScrollTo().performClick()
        compose.runOnIdle { extra = true }
        compose.onNodeWithTag("lab_next").assertExists()
        compose.runOnIdle { assertEquals(1, u.prefs.doneToday(today())) }
    }

    @Test fun planDowngradeCannotUseCapturedProCheckBeforeRecomposition() {
        val d = data(); val u = state().also { it.plan = Plan.PRO }; repeat(10) { u.prefs.countExercise(today()) }
        show { LabScreen(d, u, "masala:safe", false, {}, {}, seed = 7) }
        ready(); pick(d, u); val check = clickAction("lab_check")
        compose.runOnIdle { u.plan = Plan.FREE; check(); assertEquals(10, u.prefs.doneToday(today())); assertTrue(u.prefs.learner().isEmpty()) }
        compose.waitUntil(20_000) { compose.onAllNodesWithText(ctx.getString(R.string.quota_reached)).fetchSemanticsNodes().isNotEmpty() }
    }

}
