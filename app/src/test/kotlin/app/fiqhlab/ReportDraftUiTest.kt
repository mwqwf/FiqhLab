package app.fiqhlab

import android.content.Context
import androidx.activity.OnBackPressedDispatcher
import androidx.activity.compose.LocalOnBackPressedDispatcherOwner
import androidx.compose.material3.Surface
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.junit4.StateRestorationTester
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.*
import kotlinx.coroutines.Dispatchers
import org.junit.Assert.*
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger

@RunWith(RobolectricTestRunner::class)
// حوار النص يتجمد في Robolectric عند 411dp (#8460)، لا نرفع المهلة ولا نغير الإنتاج.
// المقارنة المعزولة موثقة في تقرير التسليم؛ هذا الاختبار يثبت السلوك عند 320dp فقط.
@Config(sdk = [34], qualifiers = "ar-rSA-w320dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class ReportDraftUiTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val id = "masala:zakat.b229zakat.zakat_jewelry"
    private lateinit var data: Loaded
    private lateinit var ui: UiState
    @Before fun reset() {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
        val (m, g) = PackLoader.load(ctx.assets.open("zakat/manifest.json").use { it.readBytes().decodeToString() },
            ctx.assets.open("zakat/graph.jsonl").use { it.readBytes() })
        data = Loaded(m, g); ui = UiState(Prefs(ctx)).apply { lang = "ar" }
    }
    @Composable private fun themed(body: @Composable () -> Unit) {
        val c = ctx.localized("ar")
        CompositionLocalProvider(LocalContext provides c, LocalResources provides c.resources) {
            FiqhTheme(dark = false, lang = "ar") { Surface { body() } }
        }
    }
    private fun open() = compose.onNodeWithTag("report_open").performScrollTo().performClick()
    private fun action(tag: String) = compose.onNodeWithTag(tag).fetchSemanticsNode()
        .config[SemanticsActions.OnClick].action!!

    @Test fun latePreparationCannotNavigateAwayFromTypedReportOrResumeAfterCancel() {
        val entered = CountDownLatch(1); val release = CountDownLatch(1); val finished = CountDownLatch(1)
        val calls = AtomicInteger(); var navigations = 0
        compose.setContent { themed {
            CompositionLocalProvider(LocalPracticeAdapterFactory provides { scope ->
                LabSessionAdapter(scope, Dispatchers.Default) { c, s, r, seed ->
                    calls.incrementAndGet(); entered.countDown()
                    try {
                        check(release.await(15, TimeUnit.SECONDS))
                        LabPlanner(c.graph, c.evaluators).session(s, r, seed)
                    } finally { finished.countDown() }
                }
            }) { MasalaScreen(data, ui, id, { navigations++ }, {}) }
        } }
        try {
            val reportClick = action("report_open")
            compose.onNodeWithTag("practice_this").performScrollTo().performClick()
            assertTrue(entered.await(10, TimeUnit.SECONDS))
            compose.runOnIdle { reportClick() }
            compose.onNodeWithTag("report_note").performTextInput("مسودة لا تضيع")
            release.countDown(); assertTrue(finished.await(10, TimeUnit.SECONDS)); compose.waitForIdle()
            compose.onNodeWithTag("report_note").assertTextContains("مسودة لا تضيع")
            assertEquals(0, navigations)
            compose.onNodeWithTag("report_cancel").performClick()
            compose.onNodeWithTag("practice_this").assertIsEnabled()
            compose.runOnIdle { assertEquals(1, calls.get()); assertEquals(0, navigations) }
        } finally { release.countDown() }
    }

    @Test fun repeatedSaveCallbackWritesExactlyOnce() {
        compose.setContent { themed { MasalaScreen(data, ui, id, {}, {}) } }
        open(); compose.onNodeWithTag("report_note").performTextInput("بلاغ واحد")
        val save = action("report_save")
        compose.runOnIdle { save(); save() }
        compose.onNodeWithTag("report_note").assertDoesNotExist()
        assertEquals(1, ui.prefs.reports().size)
    }

    @Test fun composeStateRestorationPreservesOpenDraftAndExplicitlyClearsRejection() {
        val restoration = StateRestorationTester(compose)
        var d by mutableStateOf(data)
        restoration.setContent { themed { MasalaScreen(d, ui, id, {}, {}) } }
        open(); compose.onNodeWithTag("report_note").performTextInput("مسودة محفوظة")
        restoration.emulateSavedInstanceStateRestore()
        compose.onNodeWithTag("report_note").assertTextContains("مسودة محفوظة")
        val previous = ui.prefs.pack
        compose.runOnIdle { ui.prefs.pack = "other"; d = Loaded(data.manifest, data.graph) }
        compose.onNodeWithTag("report_note").assertDoesNotExist()
        restoration.emulateSavedInstanceStateRestore()
        compose.runOnIdle { ui.prefs.pack = previous; d = data }
        restoration.emulateSavedInstanceStateRestore()
        compose.onNodeWithTag("report_note").assertDoesNotExist()
        open(); assertEquals("", compose.onNodeWithTag("report_note").fetchSemanticsNode().config[SemanticsProperties.EditableText].text)
    }
    private fun openReferenceCase() {
        compose.onNode(hasSetTextAction()).performTextInput("الحلي")
        compose.onAllNodesWithText(data.texts.label(id, "ar"))
            .filter(hasClickAction() and !hasSetTextAction()).onFirst().performScrollTo().performClick()
    }
    private fun waitForTraining() = compose.waitUntil(30_000) {
        compose.onAllNodesWithTag("lab_check").fetchSemanticsNodes().isNotEmpty()
    }

    @Test fun staleReportClickAfterBackCannotRestoreHiddenDraftOrBlockPractice() {
        ui.prefs.onboarded = true; ui.prefs.lang = "ar"
        lateinit var back: OnBackPressedDispatcher
        val restoration = StateRestorationTester(compose)
        restoration.setContent {
            back = LocalOnBackPressedDispatcherOwner.current!!.onBackPressedDispatcher
            FiqhApp(data, ui.prefs)
        }
        openReferenceCase(); val oldOpen = action("report_open")
        compose.runOnIdle { back.onBackPressed(); oldOpen() }
        compose.onNode(hasSetTextAction()).assertExists()
        compose.onNodeWithTag("report_note").assertDoesNotExist()
        compose.runOnIdle { oldOpen() }
        restoration.emulateSavedInstanceStateRestore()
        compose.onNodeWithTag("report_note").assertDoesNotExist()
        openReferenceCase()
        compose.onNodeWithTag("practice_this").performScrollTo().performClick()
        waitForTraining()
        assertEquals(0, ui.prefs.doneToday(today()))
    }

    @Test fun staleReportClickAfterPracticeNavigationCannotRestoreHiddenDraft() {
        ui.prefs.onboarded = true; ui.prefs.lang = "ar"
        val restoration = StateRestorationTester(compose)
        restoration.setContent { FiqhApp(data, ui.prefs) }
        openReferenceCase(); val oldOpen = action("report_open")
        compose.onNodeWithTag("practice_this").performScrollTo().performClick(); waitForTraining()
        compose.runOnIdle { oldOpen() }
        restoration.emulateSavedInstanceStateRestore()
        compose.onNode(hasSetTextAction()).assertExists()
        compose.onNodeWithTag("report_note").assertDoesNotExist()
        compose.onNodeWithTag("lab_check").assertDoesNotExist()
        assertTrue(ui.prefs.reports().isEmpty())
    }

}
