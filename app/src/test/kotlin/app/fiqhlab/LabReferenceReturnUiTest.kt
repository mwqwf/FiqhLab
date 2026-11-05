package app.fiqhlab

import android.content.Context
import androidx.activity.OnBackPressedDispatcher
import androidx.activity.compose.LocalOnBackPressedDispatcherOwner
import androidx.compose.runtime.*
import androidx.compose.material3.Surface
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.*
import org.junit.Assert.*
import org.junit.Before
import org.junit.After
import java.util.TimeZone
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** اختبار مكدس التنقل الفعلي، لا شاشة مختبر تبقى ظاهرة داخل مضيف اختباري. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "ar-rSA-w411dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class LabReferenceReturnUiTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext<Context>().localized("ar")
    private lateinit var back: OnBackPressedDispatcher
    private lateinit var prefs: Prefs
    private lateinit var ui: UiState
    private lateinit var currentData: MutableState<Loaded>
    private val originalZone = TimeZone.getDefault()
    private val graphText = """
        {"entity":"Bab","id":"bab:test"}
        {"entity":"Variable","id":"var:a","type":"bool","role":"shart","trust":"R2"}
        {"entity":"Masala","id":"masala:safe","bab_id":"bab:test","variables":["var:a"]}
        {"entity":"Qawl","id":"q:yes","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"WAJIB","conditions":{"var":"var:a","op":"eq","value":true}}}
        {"entity":"Qawl","id":"q:no","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"JAIZ","conditions":{"var":"var:a","op":"eq","value":false}}}
        {"entity":"DecisionTable","masala_id":"masala:safe","source_scope":"hanafi","rows":[{"when":{"var":"var:a","op":"eq","value":true},"then":"WAJIB","qawl_id":"q:yes"},{"when":{"var":"var:a","op":"eq","value":false},"then":"JAIZ","qawl_id":"q:no"}],"default":"UNKNOWN"}
    """.trimIndent()
    private fun withLongQuestion(graph: String = graphText): Loaded {
        val question = Json.write(mapOf("entity" to "Text", "id" to "text:return.ar.simple",
            "key" to "question:return", "owner_ref" to "masala:safe", "lang" to "ar", "level" to "simple",
            "body" to (1..35).joinToString("\n") { "فقرة اختبار التمرير رقم $it." }))
        val text = graph.replace("\"variables\":[\"var:a\"]}", "\"variables\":[\"var:a\"],\"question_key\":\"question:return\"}")
        return Loaded(PackManifest("test", 1, 1, true, ""), Graph.fromJsonl(text + "\n" + question))
    }
    private val data get() = Loaded(PackManifest("test", 1, 1, true, ""), Graph.fromJsonl(graphText))

    @Before fun reset() {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
        prefs = Prefs(ctx).apply { onboarded = true; lang = "ar"; lens = "simple" }
    }
    @After fun restoreTimeZone() { TimeZone.setDefault(originalZone) }
    private fun show(d: Loaded = data) {
        currentData = mutableStateOf(d)
        ui = UiState(prefs)
        val c = ctx
        compose.setContent {
            back = LocalOnBackPressedDispatcherOwner.current!!.onBackPressedDispatcher
            CompositionLocalProvider(LocalContext provides c, LocalResources provides c.resources) {
                FiqhTheme(dark = false, lang = "ar") { Surface { AppBody(currentData.value, ui) } }
            }
        }
        compose.onNodeWithText(ctx.getString(R.string.tab_lab)).performClick()
        compose.onNodeWithText(ctx.getString(R.string.start_session)).performClick()
        ready()
    }
    private fun ready() = compose.waitUntil(20_000) {
        compose.onAllNodesWithTag("lab_check").fetchSemanticsNodes().isNotEmpty()
    }
    private fun wrongAnswer() {
        // HARAM مشتت خاطئ دائماً هنا، مهما اختلفت بذرة الإنتاج أو الواقعة المختارة.
        compose.onNodeWithText(data.texts.hukm("HARAM", "ar")).performScrollTo().performClick()
        compose.onNodeWithTag("lab_check").performScrollTo().performClick()
    }
    private fun scrollPosition() = compose.onNodeWithTag("lab_scroll").fetchSemanticsNode()
        .config[SemanticsProperties.VerticalScrollAxisRange].value()

    @Test fun lastFreeSlotReturnsToSameCorrectionAndDiagnosisWithoutCountingAgain() {
        repeat(9) { prefs.countExercise(today()) }
        show(withLongQuestion()); wrongAnswer()
        compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertExists()
        val diagnosis = "• " + ctx.getString(R.string.err_wrong_hukm)
        compose.onNodeWithText(diagnosis).assertExists()
        val before = prefs.learner()
        val correction = compose.onNodeWithText(ctx.getString(R.string.right_answer, ""), substring = true)
            .fetchSemanticsNode().config[SemanticsProperties.Text].single().text
        compose.onNodeWithText(ctx.getString(R.string.open_masala)).performScrollTo()
        val scroll = scrollPosition()
        assertTrue("يجب تحريك التمرير قبل اختبار استعادته", scroll > 0)
        compose.onNodeWithText(ctx.getString(R.string.open_masala)).performClick()
        compose.onNodeWithTag("lab_next").assertDoesNotExist()
        compose.runOnIdle { back.onBackPressed() }
        compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertExists()
        compose.onNodeWithText(diagnosis).assertExists()
        compose.onNodeWithText(correction).assertExists()
        compose.onNodeWithText(data.texts.hukm("HARAM", "ar")).assertIsSelected()
        assertEquals(scroll, scrollPosition(), 0.5f)
        compose.runOnIdle {
            assertEquals(10, prefs.doneToday(today()))
            assertEquals(1, prefs.learner().values.sumOf { it.attempts })
            assertEquals(before, prefs.learner())
        }
        compose.onNodeWithTag("lab_next").performScrollTo().performClick()
        compose.onNodeWithText(ctx.getString(R.string.session_done)).assertExists()
        compose.runOnIdle { assertEquals(10, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
    }

    private fun action(tag: String): () -> Boolean = compose.onNodeWithTag(tag)
        .fetchSemanticsNode().config[SemanticsActions.OnClick].action!!
    private fun openAction(): () -> Boolean = compose.onNodeWithText(ctx.getString(R.string.open_masala))
        .fetchSemanticsNode().config[SemanticsActions.OnClick].action!!
    private fun progress() = compose.onNode(SemanticsMatcher.keyIsDefined(SemanticsProperties.ProgressBarRangeInfo))
        .fetchSemanticsNode().config[SemanticsProperties.ProgressBarRangeInfo].current
    private fun reference() = compose.onNodeWithText(ctx.getString(R.string.open_masala)).performScrollTo().performClick()
    private fun returnBack() = compose.runOnIdle { back.onBackPressed() }
    private fun twoQuestions(): Loaded {
        val second = graphText.lineSequence().filter { it.contains("Masala") || it.contains("Qawl") || it.contains("DecisionTable") }
            .joinToString("\n").replace("masala:safe", "masala:second").replace("q:", "q2:")
        return withLongQuestion(graphText + "\n" + second)
    }

    @Test fun secondQuestionKeepsItsIndexSelectionCorrectionAndScrollAcrossTwoVisits() {
        show(twoQuestions())
        assertEquals(0.5f, progress(), 0.001f)
        wrongAnswer()
        compose.onNodeWithTag("lab_next").performScrollTo().performClick()
        assertEquals(1f, progress(), 0.001f)
        wrongAnswer()
        val before = prefs.learner()
        repeat(2) {
            compose.onNodeWithText(ctx.getString(R.string.open_masala)).performScrollTo()
            val scroll = scrollPosition()
            assertTrue("يجب تحريك التمرير قبل اختبار استعادته", scroll > 0)
            reference(); returnBack()
            assertEquals(1f, progress(), 0.001f)
            compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertExists()
            compose.onNodeWithText(data.texts.hukm("HARAM", "ar")).assertIsSelected()
            assertEquals(scroll, scrollPosition(), 0.5f)
        }
        compose.onNodeWithTag("lab_next").performScrollTo().performClick()
        compose.onNodeWithText(ctx.getString(R.string.session_done)).assertExists()
        compose.runOnIdle { assertEquals(2, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
    }

    @Test fun repeatedReferenceAndStaleCheckNextAndBackCannotActWhileInactiveOrRemoved() {
        show()
        compose.onNodeWithText(data.texts.hukm("HARAM", "ar")).performScrollTo().performClick()
        val check = action("lab_check")
        compose.runOnIdle { check() }
        val next = action("lab_next"); val open = openAction()
        val leave = compose.onNodeWithContentDescription(ctx.getString(R.string.back))
            .fetchSemanticsNode().config[SemanticsActions.OnClick].action!!
        val before = prefs.learner()
        // جميعها في الإطار نفسه: حارس الهوية يجب أن يسبق إعادة التركيب.
        compose.runOnIdle { open(); open(); next(); check(); leave() }
        compose.onNodeWithTag("lab_next").assertDoesNotExist()
        compose.runOnIdle { open(); next(); check(); leave() }
        returnBack()
        compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertExists()
        compose.onNodeWithTag("lab_next").assertExists()
        returnBack()
        compose.runOnIdle { open(); next(); check(); leave() }
        compose.onNodeWithText(ctx.getString(R.string.start_session)).assertExists()
        compose.onNodeWithText(ctx.getString(R.string.start_session)).performClick()
        ready()
        compose.runOnIdle { open(); next(); check(); leave() }
        compose.onNodeWithTag("lab_check").assertIsNotEnabled()
        compose.runOnIdle { assertEquals(1, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
    }

    private fun invalidateWhileAway(change: () -> Unit, restore: () -> Unit = {}) {
        show(); wrongAnswer()
        val oldNext = action("lab_next"); val oldOpen = openAction()
        val before = prefs.learner()
        reference()
        compose.runOnIdle { change(); oldNext(); oldOpen() }
        compose.onNodeWithTag("lab_loading").assertDoesNotExist()
        compose.runOnIdle { restore() }
        returnBack(); ready()
        compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertDoesNotExist()
        compose.runOnIdle { oldNext(); oldOpen() }
        compose.onNodeWithTag("lab_check").assertIsNotEnabled()
        compose.runOnIdle { assertEquals(1, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
    }

    @Test fun contentIdentityChangeWhileAwayDiscardsTheCorrection() = invalidateWhileAway({
        currentData.value = Loaded(currentData.value.manifest, currentData.value.graph)
    })

    @Test fun planChangedAndRestoredWhileAwayCannotResurrectTheOldSession() =
        invalidateWhileAway({ ui.plan = Plan.PRO }, { ui.plan = Plan.FREE })

    @Test fun lensChangedAndRestoredWhileAwayCannotResurrectTheOldSession() =
        invalidateWhileAway({ ui.lens = "student" }, { ui.lens = "simple" })

    @Test fun madhhabChangedAndRestoredWhileAwayCannotResurrectTheOldSession() =
        invalidateWhileAway({ ui.madhhab = "hanafi" }, { ui.madhhab = null })

    @Test fun learnerRestorationWhileAwayDiscardsTheCorrectionWithoutReplay() =
        invalidateWhileAway({ ui.reload() })

    @Test fun selectedPackChangedWhileAwayDiscardsTheCorrection() =
        invalidateWhileAway({ prefs.pack = "sawm" })

    @Test fun dayChangeWhileAwayDiscardsCorrectionAndDoesNotReplayYesterdayAttempt() {
        TimeZone.setDefault(TimeZone.getTimeZone("GMT-18:00"))
        val oldDay = today()
        show(); wrongAnswer(); reference()
        val before = prefs.learner()
        compose.runOnIdle { TimeZone.setDefault(TimeZone.getTimeZone("GMT+18:00")) }
        assertTrue(today() > oldDay)
        returnBack(); ready()
        compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertDoesNotExist()
        compose.onNodeWithTag("lab_check").assertIsNotEnabled()
        compose.runOnIdle {
            assertEquals(1, prefs.doneToday(oldDay)); assertEquals(0, prefs.doneToday(today()))
            assertEquals(before, prefs.learner())
        }
    }

    @Test fun lowerTrustContentWhileAwayDoesNotShowOrRegradeTheOldCorrection() {
        show(); wrongAnswer(); reference()
        val before = prefs.learner()
        compose.runOnIdle {
            currentData.value = Loaded(currentData.value.manifest, Graph.fromJsonl(graphText.replace("R2", "R1")))
        }
        returnBack()
        compose.waitUntil(20_000) { compose.onAllNodesWithText(ctx.getString(R.string.no_exercises)).fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertDoesNotExist()
        compose.runOnIdle { assertEquals(1, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
    }

    @Test fun nestedLabAndReferenceVisitsKeepIndependentCorrections() {
        show(); wrongAnswer(); reference()
        compose.onNodeWithTag("practice_this").performScrollTo().performClick()
        ready()
        compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertDoesNotExist()
        wrongAnswer(); reference(); returnBack()
        compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertExists()
        compose.onNodeWithTag("lab_next").performScrollTo().performClick()
        compose.onNodeWithText(ctx.getString(R.string.session_done)).assertExists()
        returnBack(); returnBack()
        compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertExists()
        compose.onNodeWithTag("lab_next").performScrollTo().performClick()
        compose.onNodeWithText(ctx.getString(R.string.session_done)).assertExists()
        compose.runOnIdle { assertEquals(2, prefs.doneToday(today())); assertEquals(2, prefs.learner().values.sumOf { it.attempts }) }
    }

    @Test fun orderedAnswerKeepsItsVisibleRanksAndDiagnosisWhenTemporarilyHidden() {
        val links = """
            {"entity":"Dalil","id":"dalil:test","kind":"hadith","ref":"synthetic"}
            {"entity":"Istidlal","id":"istidlal:test","qawl_id":"q:yes","dalil_id":"dalil:test","wajh_key":"text:wajh","trust":"R2"}
        """.trimIndent()
        val d = Loaded(data.manifest, Graph.fromJsonl(graphText + "\n" + links))
        val ex = ExerciseGen(d.graph, d.ev, 7).istidlalOrder("istidlal:test")
        assertTrue(ExerciseVerifier(d.graph, d.ev, Trust.TRAINING).verify(ex).ok)
        val u = UiState(prefs).also { it.plan = Plan.PRO; it.lens = "advanced" }
        var visible by mutableStateOf(true)
        val c = ctx
        compose.setContent {
            CompositionLocalProvider(LocalContext provides c, LocalResources provides c.resources) {
                FiqhTheme(dark = false, lang = "ar") { Surface {
                    LabReadyScreen(d, u, listOf(ex), { visible = false }, {},
                        active = visible, isCurrent = { visible })
                } }
            }
        }
        val picked = (ex.correct as Answer.Order).refs.reversed()
        picked.forEach { compose.onNodeWithText(d.texts.label(it, "ar")).performScrollTo().performClick() }
        compose.onNodeWithTag("lab_check").performScrollTo().performClick()
        val before = prefs.learner()
        reference()
        compose.onNodeWithTag("lab_next").assertDoesNotExist()
        compose.runOnIdle { visible = true }
        picked.forEachIndexed { index, ref ->
            compose.onNodeWithText("${index + 1}. " + d.texts.label(ref, "ar")).assertIsSelected()
        }
        compose.onNodeWithText("• " + ctx.getString(R.string.err_wrong_order)).assertExists()
        compose.runOnIdle { assertEquals(1, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
    }

    @Test fun equalRouteArgumentsStillOwnDifferentTransientLifetimes() {
        val first = Screen.Lab("masala:safe", seed = 7)
        val second = Screen.Lab("masala:safe", seed = 7)
        assertEquals(first, second)
        assertNotSame(first.routeKey, second.routeKey)
        assertNotSame(first.routeKey, first.copy().routeKey)
    }
}
