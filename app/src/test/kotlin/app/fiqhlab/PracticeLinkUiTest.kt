package app.fiqhlab

import android.content.Context
import androidx.compose.foundation.layout.Column
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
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
import java.util.concurrent.atomic.AtomicReference

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "ar-rSA-w411dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class PracticeLinkUiTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val safe = "masala:safe"
    private val sawm = "masala:sawm.b195siyam.waqt_ruya_hilal"
    private val jewelry = "masala:zakat.b229zakat.zakat_jewelry"
    private val graphText = """
        {"entity":"Bab","id":"bab:test"}
        {"entity":"Variable","id":"var:a","type":"bool","role":"shart","trust":"R2"}
        {"entity":"Masala","id":"masala:safe","bab_id":"bab:test","variables":["var:a"]}
        {"entity":"Qawl","id":"q:yes","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"WAJIB","conditions":{"var":"var:a","op":"eq","value":true}}}
        {"entity":"Qawl","id":"q:no","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"JAIZ","conditions":{"var":"var:a","op":"eq","value":false}}}
        {"entity":"DecisionTable","masala_id":"masala:safe","source_scope":"hanafi","rows":[{"when":{"var":"var:a","op":"eq","value":true},"then":"WAJIB","qawl_id":"q:yes"},{"when":{"var":"var:a","op":"eq","value":false},"then":"JAIZ","qawl_id":"q:no"}],"default":"UNKNOWN"}
    """.trimIndent()
    private fun fixture() = Loaded(PackManifest("test", 1, 1, true, ""), Graph.fromJsonl(graphText))
    private fun real(id: String): Loaded {
        val (m, g) = PackLoader.load(ctx.assets.open("$id/manifest.json").use { it.readBytes().decodeToString() },
            ctx.assets.open("$id/graph.jsonl").use { it.readBytes() })
        return Loaded(m, g)
    }
    @Before fun reset() {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
    }
    private fun show(ui: UiState, body: @Composable () -> Unit) {
        compose.setContent {
            val c = ctx.localized(ui.lang)
            CompositionLocalProvider(LocalContext provides c, LocalResources provides c.resources) {
                FiqhTheme(dark = false, lang = ui.lang) { Surface { Column { body() } } }
            }
        }
    }
    private fun waitFor(tag: String) = compose.waitUntil(20_000) {
        compose.onAllNodesWithTag(tag).fetchSemanticsNodes().isNotEmpty()
    }
    private fun click() = compose.onNodeWithTag("practice_this").performClick()
    private fun action() = compose.onNodeWithTag("practice_this").fetchSemanticsNode()
        .config[SemanticsActions.OnClick].action!!
    private fun planned(c: LabContent, s: Map<String, LearnerState>, r: LabRequest, seed: Int) =
        LabPlanner(c.graph, c.evaluators).session(s, r, seed)

    @Test fun realR1CaseStaysInReferenceAndExplainsAbsence() {
        val d = real("sawm"); val u = UiState(Prefs(ctx)); var navigations = 0
        show(u) { Text("مرجع باقٍ"); PracticeLink(d, u, sawm, { navigations++ }) }
        click(); waitFor("practice_unavailable")
        compose.onNodeWithText("مرجع باقٍ").assertExists()
        compose.onNodeWithText(ctx.localized(u.lang).getString(R.string.practice_unavailable)).assertExists()
        compose.onNodeWithTag("practice_this").assertDoesNotExist()
        compose.runOnIdle { assertEquals(0, navigations); assertEquals(0, u.prefs.doneToday(today())); assertTrue(u.prefs.learner().isEmpty()) }
    }

    @Test fun realJewelryOpensOnlyOnceAndPreservesVerifiedSeed() {
        val d = real("zakat"); val u = UiState(Prefs(ctx)); val destinations = mutableListOf<Screen>()
        show(u) { PracticeLink(d, u, jewelry, { destinations += it }, seed = 7) }
        val saved = action()
        compose.runOnIdle { saved(); saved() }
        compose.waitUntil(20_000) { destinations.isNotEmpty() }
        compose.runOnIdle { saved(); assertEquals(listOf(Screen.Lab(jewelry, seed = 7)), destinations) }
        // التحقق الثاني يستعمل البذرة نفسها، ولا يعدّ التحضير إنجاز تمرين.
        val next = destinations.single() as Screen.Lab
        assertTrue(LabPlanner(d.graph, d.ev).session(emptyMap(), LabRequest(masalaId = jewelry), next.seed!!).items.isNotEmpty())
        assertEquals(0, u.prefs.doneToday(today()))
    }

    @Test fun quotaNeverSchedulesPreparationAndIsNotReportedAsMissingContent() {
        val d = fixture(); val u = UiState(Prefs(ctx)); val calls = AtomicInteger()
        repeat(Capabilities.FREE_DAILY_EXERCISES) { u.prefs.countExercise(today()) }
        show(u) { PracticeLink(d, u, safe, { fail("لا انتقال") }, { scope ->
            LabSessionAdapter(scope, Dispatchers.Default) { c, s, r, seed -> calls.incrementAndGet(); planned(c, s, r, seed) }
        }) }
        click(); waitFor("practice_unavailable")
        compose.onNodeWithText(ctx.localized(u.lang).getString(R.string.quota_reached)).assertExists()
        assertEquals(0, calls.get())
    }

    @Test fun failureCanRetryWithoutPlanUpgradeOrMainThreadPlanning() {
        val d = fixture(); val u = UiState(Prefs(ctx)); u.lens = "expert"
        val calls = AtomicInteger(); val request = AtomicReference<LabRequest>(); val worker = AtomicReference<Thread>()
        var navigated = false
        show(u) { PracticeLink(d, u, safe, { navigated = true }, { scope ->
            LabSessionAdapter(scope, Dispatchers.Default) { c, s, r, seed ->
                worker.set(Thread.currentThread()); request.set(r)
                if (calls.incrementAndGet() == 1) error("فشل اختباري")
                planned(c, s, r, seed)
            }
        }) }
        click(); waitFor("practice_failed")
        compose.onNodeWithTag("practice_retry").performClick()
        compose.waitUntil(20_000) { navigated }
        assertEquals(2, calls.get()); assertEquals(Plan.FREE, request.get().plan)
        assertEquals("student", request.get().lens); assertEquals(Trust.TRAINING, request.get().minTrust)
        assertNotSame(android.os.Looper.getMainLooper().thread, worker.get())
    }

    @Test fun languageChangeKeepsPreparationAndLocalizesItsResult() {
        val d = fixture(); val u = UiState(Prefs(ctx)); u.lang = "ar"
        val entered = CountDownLatch(1); val release = CountDownLatch(1); val calls = AtomicInteger()
        show(u) { PracticeLink(d, u, safe, { fail("لا تمرين في هذا الاختبار") }, { scope ->
            LabSessionAdapter(scope, Dispatchers.Default) { _, _, _, _ ->
                calls.incrementAndGet(); entered.countDown(); check(release.await(15, TimeUnit.SECONDS))
                LabSession(emptyList(), emptyMap())
            }
        }) }
        try {
            click(); assertTrue(entered.await(10, TimeUnit.SECONDS))
            compose.runOnIdle { u.lang = "en" }
            compose.onNodeWithText(ctx.localized("en").getString(R.string.practice_preparing)).assertExists()
            release.countDown(); waitFor("practice_unavailable")
            compose.onNodeWithText(ctx.localized("en").getString(R.string.practice_unavailable)).assertExists()
            assertEquals(1, calls.get())
        } finally { release.countDown() }
    }

    private fun interrupted(change: String) {
        var d by mutableStateOf(fixture()); var id by mutableStateOf(safe); var visible by mutableStateOf(true)
        val u = UiState(Prefs(ctx)); val entered = CountDownLatch(1); val release = CountDownLatch(1)
        val finished = CountDownLatch(1); val calls = AtomicInteger(); var navigations = 0
        show(u) { if (visible) PracticeLink(d, u, id, { navigations++ }, { scope ->
            LabSessionAdapter(scope, Dispatchers.Default) { c, s, r, seed ->
                calls.incrementAndGet(); entered.countDown()
                try { check(release.await(15, TimeUnit.SECONDS)); planned(c, s, r, seed) }
                finally { finished.countDown() }
            }
        }) }
        try {
            val saved = action(); click(); assertTrue(entered.await(10, TimeUnit.SECONDS))
            compose.runOnIdle {
                when (change) {
                    "data" -> d = fixture()
                    "id" -> id = "masala:other"
                    "plan" -> u.plan = Plan.PRO
                    "lens" -> u.lens = "simple"
                    "madhhab" -> u.madhhab = "maliki"
                    "revision" -> u.reload()
                    "dispose" -> visible = false
                }
            }
            if (visible) compose.onNodeWithTag("practice_this").assertIsEnabled()
            compose.runOnIdle { saved() }
            release.countDown(); assertTrue(finished.await(10, TimeUnit.SECONDS))
            compose.waitForIdle()
            compose.runOnIdle { saved(); assertEquals(0, navigations); assertEquals(1, calls.get()) }
        } finally { release.countDown() }
    }

    @Test fun contentReplacementInvalidatesLateResult() = interrupted("data")
    @Test fun caseChangeInvalidatesLateResult() = interrupted("id")
    @Test fun planChangeInvalidatesLateResult() = interrupted("plan")
    @Test fun lensChangeInvalidatesLateResult() = interrupted("lens")
    @Test fun madhhabChangeInvalidatesLateResult() = interrupted("madhhab")
    @Test fun learnerReloadInvalidatesLateResult() = interrupted("revision")
    @Test fun disposalInvalidatesLateResultAndSavedClick() = interrupted("dispose")

    @Test fun quotaCanBeRetriedAfterAnExternalRestore() {
        val d = fixture(); val u = UiState(Prefs(ctx)); var navigations = 0
        repeat(Capabilities.FREE_DAILY_EXERCISES) { u.prefs.countExercise(today()) }
        show(u) { PracticeLink(d, u, safe, { navigations++ }) }
        click(); waitFor("practice_unavailable")
        compose.runOnIdle {
            ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().putInt("done", 0).commit()
        }
        compose.onNodeWithTag("practice_retry").performClick()
        compose.waitUntil(20_000) { navigations == 1 }
    }

    @Test fun actualNavigationBackDuringPreparationDoesNotReopenLab() {
        val d = real("zakat"); val p = Prefs(ctx); p.onboarded = true; p.lang = "ar"
        val u = UiState(p); val entered = CountDownLatch(1); val release = CountDownLatch(1)
        val finished = CountDownLatch(1)
        var back: androidx.activity.OnBackPressedDispatcher? = null
        val factory: (CoroutineScope) -> LabSessionAdapter = { scope ->
            LabSessionAdapter(scope, Dispatchers.Default) { c, s, r, seed ->
                entered.countDown()
                try { check(release.await(15, TimeUnit.SECONDS)); planned(c, s, r, seed) }
                finally { finished.countDown() }
            }
        }
        show(u) {
            back = androidx.activity.compose.LocalOnBackPressedDispatcherOwner.current!!.onBackPressedDispatcher
            CompositionLocalProvider(LocalPracticeAdapterFactory provides factory) { FiqhApp(d, p) }
        }
        try {
            val title = d.texts.label(jewelry, "ar")
            compose.onNode(hasSetTextAction()).performTextInput(title)
            compose.onAllNodesWithText(title).filter(hasClickAction() and !hasSetTextAction()).onFirst().performClick()
            compose.onNode(hasSetTextAction()).assertDoesNotExist()
            compose.onNodeWithText(ctx.localized("ar").getString(R.string.report_error)).assertExists()
            compose.onNodeWithTag("practice_this").performScrollTo().performClick()
            assertTrue(entered.await(10, TimeUnit.SECONDS))
            // الرجوع وتحرير النتيجة في كتلة واحدة قبل انتظار إطار التخلص من صفحة المرجع.
            compose.runOnIdle { back!!.onBackPressed(); release.countDown() }
            assertTrue(finished.await(10, TimeUnit.SECONDS)); compose.waitForIdle()
            compose.onNode(hasSetTextAction()).assertExists()
            compose.onNodeWithTag("lab_loading").assertDoesNotExist()
            compose.onNodeWithTag("lab_check").assertDoesNotExist()
        } finally { release.countDown() }
    }

    @Test fun proResultCannotNavigateAfterDowngradeWithExhaustedFreeQuota() {
        val d = fixture(); val u = UiState(Prefs(ctx)); u.plan = Plan.PRO
        repeat(Capabilities.FREE_DAILY_EXERCISES) { u.prefs.countExercise(today()) }
        val entered = CountDownLatch(1); val release = CountDownLatch(1); val finished = CountDownLatch(1)
        val calls = AtomicInteger(); var navigations = 0
        show(u) { PracticeLink(d, u, safe, { navigations++ }, { scope ->
            LabSessionAdapter(scope, Dispatchers.Default) { c, s, r, seed ->
                calls.incrementAndGet(); assertEquals(Plan.PRO, r.plan); entered.countDown()
                try { check(release.await(15, TimeUnit.SECONDS)); planned(c, s, r, seed) }
                finally { finished.countDown() }
            }
        }) }
        try {
            click(); assertTrue(entered.await(10, TimeUnit.SECONDS))
            compose.runOnIdle { u.plan = Plan.FREE }
            release.countDown(); assertTrue(finished.await(10, TimeUnit.SECONDS)); compose.waitForIdle()
            compose.runOnIdle { assertEquals(0, navigations) }
            compose.onNodeWithTag("practice_this").assertIsEnabled().performClick()
            waitFor("practice_unavailable")
            compose.onNodeWithText(ctx.localized(u.lang).getString(R.string.quota_reached)).assertExists()
            compose.runOnIdle { assertEquals(0, navigations); assertEquals(1, calls.get()) }
        } finally { release.countDown() }
    }

    @Test fun preferencePackChangeAloneInvalidatesThePendingResult() {
        val d = fixture(); val u = UiState(Prefs(ctx)); val entered = CountDownLatch(1)
        val release = CountDownLatch(1); val finished = CountDownLatch(1); var navigations = 0
        show(u) { PracticeLink(d, u, safe, { navigations++ }, { scope ->
            LabSessionAdapter(scope, Dispatchers.Default) { c, s, r, seed ->
                entered.countDown()
                try { check(release.await(15, TimeUnit.SECONDS)); planned(c, s, r, seed) }
                finally { finished.countDown() }
            }
        }) }
        try {
            val saved = action(); click(); assertTrue(entered.await(10, TimeUnit.SECONDS))
            // التفضيل ليس حالة Compose؛ لا نعتمد على إطار التخلص لإبطال النتيجة القديمة.
            compose.runOnIdle { u.prefs.pack = "sawm"; saved() }
            release.countDown(); assertTrue(finished.await(10, TimeUnit.SECONDS))
            compose.waitUntil(20_000) {
                compose.onAllNodesWithTag("practice_this").fetchSemanticsNodes().any {
                    !it.config.contains(androidx.compose.ui.semantics.SemanticsProperties.Disabled)
                }
            }
            compose.runOnIdle { saved(); assertEquals(0, navigations) }
        } finally { release.countDown() }
    }

    @Test fun quotaExhaustedDuringPreparationCannotNavigate() {
        val d = fixture(); val u = UiState(Prefs(ctx)); val entered = CountDownLatch(1); val release = CountDownLatch(1)
        var navigations = 0
        show(u) { PracticeLink(d, u, safe, { navigations++ }, { scope ->
            LabSessionAdapter(scope, Dispatchers.Default) { c, s, r, seed ->
                entered.countDown(); check(release.await(15, TimeUnit.SECONDS)); planned(c, s, r, seed)
            }
        }) }
        try {
            click(); assertTrue(entered.await(10, TimeUnit.SECONDS))
            compose.runOnIdle { repeat(Capabilities.FREE_DAILY_EXERCISES) { u.prefs.countExercise(today()) } }
            release.countDown(); waitFor("practice_unavailable")
            compose.onNodeWithText(ctx.localized(u.lang).getString(R.string.quota_reached)).assertExists()
            assertEquals(0, navigations)
        } finally { release.countDown() }
    }
}
