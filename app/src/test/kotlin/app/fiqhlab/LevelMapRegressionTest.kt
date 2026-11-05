package app.fiqhlab

import android.content.Context
import androidx.compose.material3.Surface
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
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
class LevelMapRegressionTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext<Context>().localized("ar")
    private fun content(trust: String = "R2") = Loaded(PackManifest("test", 1, 1, true, ""), Graph.fromJsonl("""
        {"entity":"Bab","id":"bab:test"}
        {"entity":"Variable","id":"var:a","type":"bool","role":"shart","trust":"$trust"}
        {"entity":"Masala","id":"masala:safe","bab_id":"bab:test","variables":["var:a"]}
        {"entity":"Qawl","id":"q:yes","masala_id":"masala:safe","madhhab":"hanafi","trust":"$trust","ruling":{"hukm":"WAJIB","conditions":{"var":"var:a","op":"eq","value":true}}}
        {"entity":"Qawl","id":"q:no","masala_id":"masala:safe","madhhab":"hanafi","trust":"$trust","ruling":{"hukm":"JAIZ","conditions":{"var":"var:a","op":"eq","value":false}}}
        {"entity":"DecisionTable","masala_id":"masala:safe","source_scope":"hanafi","rows":[{"when":{"var":"var:a","op":"eq","value":true},"then":"WAJIB","qawl_id":"q:yes"},{"when":{"var":"var:a","op":"eq","value":false},"then":"JAIZ","qawl_id":"q:no"}],"default":"UNKNOWN"}
    """.trimIndent()))
    private val skill = SkillId.of(Kind.HUKM_ON_MATN, "masala:safe")
    private fun mastered(day: Long = today()) = LearnerState(skill, 1.0,
        app.fiqhlab.engine.Card(stability = 1.0, due = day + 1, lastReview = day, reps = 3), attempts = 3)
    private fun ui() = UiState(Prefs(ctx)).also { it.plan = Plan.FREE; it.lens = "student"; it.lang = "ar" }
    private fun show(body: @Composable () -> Unit) {
        val c = ctx
        compose.setContent { CompositionLocalProvider(LocalContext provides c, LocalResources provides c.resources) {
            FiqhTheme(dark = false, lang = "ar") { Surface { body() } }
        } }
    }

    @Test fun oneMasteredSkillDoesNotMeanTheWholeChapterIsMastered() {
        val d = content(); val u = ui()
        val catalog = LabPlanner(d.graph, d.ev).catalog(lens = "student")
        assertTrue(catalog.getValue("masala:safe").size > 1)
        u.prefs.saveLearner(mapOf(skill to mastered()))
        show { LevelMap(d, u) {} }
        ready()
        compose.onAllNodesWithText(digits(ctx.getString(R.string.percent, 100), "ar")).assertCountEquals(0)
    }

    @Test fun staleSavedMasteryDoesNotIgnoreForgetting() {
        val d = content(); val u = ui().also { it.lens = "simple" }
        u.prefs.saveLearner(mapOf(skill to mastered(today() - 100)))
        show { LevelMap(d, u) {} }
        ready()
        compose.onAllNodesWithText(digits(ctx.getString(R.string.percent, 100), "ar")).assertCountEquals(0)
    }

    @Test fun unqualifiedSavedSkillCannotRaiseAChapterToOneHundredPercent() {
        val d = content("R1"); val u = ui()
        u.prefs.saveLearner(mapOf(skill to mastered()))
        show { LevelMap(d, u) {} }
        ready()
        compose.onAllNodesWithText(digits(ctx.getString(R.string.percent, 100), "ar")).assertCountEquals(0)
    }
    private fun ready() { compose.waitUntil(20_000) {
        compose.onAllNodesWithTag("level_map_ready").fetchSemanticsNodes().isNotEmpty()
    } }
    private fun expected(d: Loaded, u: UiState, day: Long = today()): String {
        val v = prepareLevelMap(LabContent("test", d.graph, d.ev), LevelMapInput(u.plan, u.allowedLens, day, u.prefs.learner())).view
        return digits(ctx.getString(R.string.percent, (v.babs.single().mastery * 100).toInt()), "ar")
    }

    @Test fun unqualifiedChapterHasAnExplanationInsteadOfAZeroPercentScore() {
        val d = content("R1"); val u = ui()
        show { LevelMap(d, u) {} }; ready()
        compose.onNodeWithText(ctx.getString(R.string.level_map_unavailable)).assertExists()
        compose.onAllNodesWithTag("level_percent_bab:test").assertCountEquals(0)
    }

    @Test fun learnerChangesWhileVisibleRefreshTheMapWithoutReloadOrWrites() {
        val d = content(); val u = ui().also { it.lens = "simple" }
        show { LevelMap(d, u) {} }; ready()
        compose.onNodeWithTag("level_percent_bab:test").assertTextEquals(digits(ctx.getString(R.string.percent, 0), "ar"))
        compose.runOnIdle { u.prefs.saveLearner(mapOf(skill to mastered())) }
        compose.waitUntil(20_000) { compose.onAllNodesWithText(expected(d, u)).fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithTag("level_percent_bab:test").assertTextEquals(expected(d, u))
        compose.runOnIdle { assertEquals(1.0, u.prefs.learner().getValue(skill).mastery, 0.0); assertEquals(0, u.prefs.doneToday(today())) }
    }

    @Test fun replacingContentAndReturningCannotKeepThePreviousPercent() {
        var d by mutableStateOf(content()); val u = ui().also { it.lens = "simple" }
        u.prefs.saveLearner(mapOf(skill to mastered()))
        show { LevelMap(d, u) {} }; ready()
        compose.onNodeWithTag("level_percent_bab:test").assertTextEquals(expected(d, u))
        compose.runOnIdle { d = content("R1") }; ready()
        compose.onAllNodesWithTag("level_percent_bab:test").assertCountEquals(0)
        compose.runOnIdle { d = content() }; ready()
        compose.onNodeWithTag("level_percent_bab:test").assertTextEquals(expected(d, u))
    }

    @Test fun liveLensAndPlanChangesRebuildTheDenominatorAndHidePaidDetails() {
        val d = content(); val u = ui().also { it.plan = Plan.PRO; it.lens = "simple" }
        u.prefs.saveLearner(mapOf(skill to mastered()))
        show { LevelMap(d, u) {} }; ready()
        compose.onNodeWithTag("level_percent_bab:test").assertTextEquals(expected(d, u))
        compose.onNode(hasText(ctx.getString(R.string.level_map_mastered), substring = true)).performScrollTo().assertIsDisplayed()
        compose.runOnIdle { u.lens = "expert" }; ready()
        compose.onNodeWithTag("level_percent_bab:test").assertTextEquals(expected(d, u))
        compose.runOnIdle { u.plan = Plan.FREE }; ready()
        compose.onNodeWithTag("level_percent_bab:test").assertTextEquals(expected(d, u))
        compose.onNodeWithText(ctx.getString(R.string.pro_only)).performScrollTo().assertIsDisplayed()
        compose.onAllNodesWithText(ctx.getString(R.string.level_map_mastered), substring = true).assertCountEquals(0)
    }

    @Test fun dayChangeUpdatesRecallAndShowsDueReviewInTheDetailedMap() {
        val d = content(); val u = ui().also { it.plan = Plan.PRO; it.lens = "simple" }
        var day by mutableStateOf(today())
        u.prefs.saveLearner(mapOf(skill to mastered(day)))
        show { LevelMapAtDay(d, u, day) }; ready()
        val before = expected(d, u, day)
        compose.runOnIdle { day += 100 }; ready()
        assertNotEquals(before, expected(d, u, day))
        compose.onNodeWithTag("level_percent_bab:test").assertTextEquals(expected(d, u, day))
        compose.onNode(hasText(ctx.getString(R.string.level_map_due), substring = true)).performScrollTo().assertIsDisplayed()
    }

    @Test fun recordsOutsideTheCatalogAreExplainedAndRemainSaved() {
        val d = content(); val u = ui().also { it.plan = Plan.PRO }
        val orphan = mastered().copy(skill = "skill:hukm_on_matn@masala:missing")
        u.prefs.saveLearner(mapOf(orphan.skill to orphan))
        show { LevelMap(d, u) {} }; ready()
        compose.onNodeWithTag("level_map_excluded").performScrollTo().assertIsDisplayed()
        compose.onAllNodesWithText(orphan.skill, substring = true).assertCountEquals(0)
        compose.runOnIdle { assertEquals(orphan, u.prefs.learner().getValue(orphan.skill)) }
    }

    @Test fun closeAndReopenReadTheNewLearnerSnapshot() {
        val d = content(); val u = ui().also { it.lens = "simple" }; var visible by mutableStateOf(true)
        show { if (visible) LevelMap(d, u) {} }; ready()
        compose.runOnIdle { visible = false }
        compose.runOnIdle { u.prefs.saveLearner(mapOf(skill to mastered())); visible = true }; ready()
        compose.onNodeWithTag("level_percent_bab:test").assertTextEquals(expected(d, u))
    }

    @Test fun aLegacyErrorCodeIsTranslatedGenericallyInsteadOfLeakingItsRawKey() {
        val d = content(); val u = ui().also { it.plan = Plan.PRO; it.lens = "simple" }
        val st = mastered().copy(errors = mapOf("err:legacy_unknown_key" to 2))
        u.prefs.saveLearner(mapOf(skill to st))
        show { LevelMap(d, u) {} }; ready()
        compose.onNode(hasText(ctx.getString(R.string.level_map_other_error), substring = true)).performScrollTo().assertIsDisplayed()
        compose.onAllNodesWithText("legacy_unknown_key", substring = true).assertCountEquals(0)
    }

}
