package app.fiqhlab

import android.content.ComponentName
import android.content.Context
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.*
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.ExternalResource
import org.junit.rules.RuleChain
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** لا نبدل إلا سرد أسماء الأصول؛ مسار MainActivity والتحميل والزر وإعادة الإنشاء إنتاجي. */
class LabRecoveryMainActivity : MainActivity() {
    companion object { val destroyedInstances = java.util.Collections.newSetFromMap(java.util.IdentityHashMap<LabRecoveryMainActivity, Boolean>()) }
    override fun onDestroy() { destroyedInstances.add(this); super.onDestroy() }
    override fun bundledPackNames(ctx: Context): List<String> { return listOf("dev", "faraid", "hajj", "salah", "sawm", "zakat") }
}

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "ar-rSA-w411dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class LabRecoveryMainActivityTest {
    private val compose = createAndroidComposeRule<LabRecoveryMainActivity>()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val skill = "skill:hukm_on_matn@masala:zakat.b229zakat.zakat_jewelry"
    @get:Rule val rules: RuleChain = RuleChain.outerRule(object : ExternalResource() {
        override fun before() {
            LabRecoveryMainActivity.destroyedInstances.clear()
            val info = shadowOf(ctx.packageManager).addActivityIfNotPresent(ComponentName(ctx, LabRecoveryMainActivity::class.java))
            info.exported = true
            info.theme = R.style.Theme_FiqhLab
            val p = Prefs(ctx)
            p.onboarded = true; p.lang = "ar"; p.lens = "student"; p.madhhab = "hanafi"
            p.saveLearner(mapOf(skill to LearnerModel.update(LearnerState(skill), Grade(false, 0.0, emptyList()), today())))
            p.addReport("masala:test", "ملاحظة محفوظة للاختبار")
            p.countExercise(today())
        }
    }).around(compose)

    private fun openLab() {
        compose.waitUntil(20_000) { compose.onAllNodesWithText(ctx.getString(R.string.tab_lab)).fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText(ctx.getString(R.string.tab_lab)).performClick()
        compose.onNodeWithText(ctx.getString(R.string.start_session)).performScrollTo().performClick()
    }
    private fun waitForRecovery() {
        compose.waitUntil(20_000) { compose.onAllNodesWithTag("lab_open_real_content").fetchSemanticsNodes().isNotEmpty() }
    }

    @Test fun productionButtonRestartsMainActivityAndThenBuildsRealVerifiedSession() {
        openLab(); waitForRecovery()
        val old = compose.activity
        val savedLearner = Prefs(ctx).learner().toMap()
        val savedReports = Prefs(ctx).reports()
        compose.onNodeWithTag("lab_open_real_content").performScrollTo().assertIsDisplayed().performClick()
        // Robolectric's Activity flags may lag recreation. Prove the actual onDestroy callback,
        // a distinct resumed Activity and its real loaded reference UI instead of polling isDestroyed.
        compose.waitUntil(30_000) { compose.activity !== old }
        compose.waitUntil(30_000) { compose.onAllNodesWithText(ctx.getString(R.string.search_hint)).fetchSemanticsNodes().isNotEmpty() }
        compose.runOnIdle {
            assertTrue(LabRecoveryMainActivity.destroyedInstances.contains(old))
            assertEquals(androidx.lifecycle.Lifecycle.State.RESUMED, compose.activity.lifecycle.currentState)
        }
        compose.onNodeWithText(ctx.getString(R.string.dev_banner)).assertDoesNotExist()
        val p = Prefs(ctx)
        assertEquals("faraid", p.pack); assertEquals(savedLearner, p.learner()); assertEquals(savedReports, p.reports())
        assertEquals(1, p.doneToday(today())); assertTrue(p.onboarded)
        assertEquals("ar", p.lang); assertEquals("student", p.lens); assertEquals("hanafi", p.madhhab)
        openLab()
        compose.waitUntil(30_000) { compose.onAllNodesWithTag("lab_check").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithTag("lab_open_real_content").assertDoesNotExist()
        val d = Packs.loadBundled(ctx, listOf("dev", "faraid", "hajj", "salah", "sawm", "zakat"), p.pack)
        assertFalse(d.manifest.dev)
        assertTrue(buildSession(d, UiState(p), null, false, 7).all { ExerciseVerifier(d.graph, d.ev).verify(it).ok })
        assertEquals(1, p.doneToday(today()))
    }

    @Test fun systemBackInTheClickTurnCannotChangePacksBeforeDisposal() {
        openLab(); waitForRecovery()
        val old = compose.activity
        val click = compose.onNodeWithTag("lab_open_real_content").fetchSemanticsNode()
            .config[SemanticsActions.OnClick].action!!
        compose.mainClock.autoAdvance = false
        compose.runOnIdle {
            click()
            old.onBackPressedDispatcher.onBackPressed()
            assertEquals("dev", Prefs(ctx).pack)
        }
        compose.mainClock.advanceTimeByFrame()
        compose.mainClock.autoAdvance = true
        compose.waitForIdle()
        compose.onNodeWithText(ctx.getString(R.string.start_session)).assertExists()
        assertSame(old, compose.activity); assertFalse(old.isDestroyed)
        assertEquals("dev", Prefs(ctx).pack); assertEquals(1, Prefs(ctx).doneToday(today()))
    }
    @Test
    @Config(qualifiers = "ar-rSA-w411dp-h320dp-xhdpi")
    fun recoveryButtonRemainsReachableOnAShortScreen() {
        openLab(); waitForRecovery()
        compose.onNodeWithTag("lab_open_real_content").performScrollTo().assertIsDisplayed()
        assertEquals("dev", Prefs(ctx).pack)
    }

}
