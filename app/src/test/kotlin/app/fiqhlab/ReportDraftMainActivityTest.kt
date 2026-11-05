package app.fiqhlab

import android.content.ComponentName
import android.content.Context
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.PackLoader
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

/** إعادة إنشاء النشاط الإنتاجي، لا إعادة تركيب محرر النص وحده. */
@RunWith(RobolectricTestRunner::class)
// حوار النص يتجمد في Robolectric عند 411dp (#8460)، لا نرفع المهلة ولا نغير الإنتاج.
// المقارنة المعزولة موثقة في تقرير التسليم؛ هذا الاختبار يثبت السلوك عند 320dp فقط.
@Config(sdk = [34], qualifiers = "ar-rSA-w320dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class ReportDraftMainActivityTest {
    private val compose = createAndroidComposeRule<LabRecoveryMainActivity>()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val id = "masala:zakat.b229zakat.zakat_jewelry"
    @get:Rule val rules: RuleChain = RuleChain.outerRule(object : ExternalResource() {
        override fun before() {
            ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
            ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
            val info = shadowOf(ctx.packageManager).addActivityIfNotPresent(ComponentName(ctx, LabRecoveryMainActivity::class.java))
            info.exported = true; info.theme = R.style.Theme_FiqhLab
            Prefs(ctx).apply { onboarded = true; lang = "ar"; pack = "zakat" }
        }
    }).around(compose)
    private fun waitFor(tag: String) = compose.waitUntil(30_000) {
        compose.onAllNodesWithTag(tag).fetchSemanticsNodes().isNotEmpty()
    }
    private fun openCase() {
        compose.waitUntil(30_000) { compose.onAllNodes(hasSetTextAction()).fetchSemanticsNodes().isNotEmpty() }
        compose.onNode(hasSetTextAction()).performTextInput("الحلي")
        val (m, g) = PackLoader.load(ctx.assets.open("zakat/manifest.json").use { it.readBytes().decodeToString() },
            ctx.assets.open("zakat/graph.jsonl").use { it.readBytes() })
        val title = Loaded(m, g).texts.label(id, "ar")
        compose.onAllNodesWithText(title).filter(hasClickAction() and !hasSetTextAction())
            .onFirst().performScrollTo().performClick()
    }
    @Test fun activityRecreationRestoresDraftPageAndSaveStillWritesOnce() {
        openCase(); compose.onNodeWithTag("report_open").performScrollTo().performClick()
        compose.onNodeWithTag("report_note").performTextInput("بلاغ بعد إعادة النشاط")
        val old = compose.activity
        compose.activityRule.scenario.recreate()
        waitFor("report_note")
        assertNotSame(old, compose.activity)
        compose.onNodeWithTag("report_note").assertTextContains("بلاغ بعد إعادة النشاط")
        compose.onNodeWithTag("report_save").performClick()
        assertEquals(1, Prefs(ctx).reports().size)
        assertEquals(0, Prefs(ctx).doneToday(today()))
        assertTrue(Prefs(ctx).learner().isEmpty())
        compose.activityRule.scenario.recreate()
        compose.waitUntil(30_000) { compose.onAllNodes(hasSetTextAction()).fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithTag("report_note").assertDoesNotExist()
        compose.onNodeWithTag("lab_check").assertDoesNotExist()
        assertEquals(1, Prefs(ctx).reports().size)
    }
    @Test fun trainingSessionIsNotResumedByActivityRecreation() {
        openCase(); compose.onNodeWithTag("practice_this").performScrollTo().performClick()
        waitFor("lab_check")
        compose.activityRule.scenario.recreate()
        compose.waitUntil(30_000) { compose.onAllNodes(hasSetTextAction()).fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithTag("lab_check").assertDoesNotExist()
        compose.onNodeWithTag("practice_loading").assertDoesNotExist()
        assertEquals(0, Prefs(ctx).doneToday(today()))
    }
}
