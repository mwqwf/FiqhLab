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
import org.junit.Assert.*
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** استدعاءات محفوظة من سؤال سابق لا تُعاد توجيهها إلى خيارات السؤال الحالي. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "ar-rSA-w411dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class LabQuestionIdentityUiTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private lateinit var data: Loaded
    private lateinit var ui: UiState
    private lateinit var ex: Exercise
    private lateinit var visible: MutableState<Boolean>
    private var backCalls = 0

    @Before fun reset() = LabQuestionFixture.clear(ctx)

    private fun show() {
        data = LabQuestionFixture.data()
        ui = LabQuestionFixture.state(ctx)
        ex = LabQuestionFixture.exercise(data)
        visible = mutableStateOf(true)
        // السؤال المكرر وخياراته المتطابقة يكشفان إعادة استعمال عقد Compose، لا اختلاف النصوص.
        val session = listOf(ex, ex)
        val base = ctx
        compose.setContent {
            val localized = remember(ui.lang) { base.localized(ui.lang) }
            CompositionLocalProvider(LocalContext provides localized, LocalResources provides localized.resources) {
                FiqhTheme(dark = false, lang = ui.lang) {
                    Surface { LabReadyScreen(data, ui, session, {}, { backCalls++ }, active = visible.value) }
                }
            }
        }
    }
    private fun chip(ref: String) = compose.onNodeWithText(data.texts.hukm(ref, ui.lang))
    private fun chipAction(ref: String): () -> Boolean = chip(ref).fetchSemanticsNode()
        .config[SemanticsActions.OnClick].action!!
    private fun action(tag: String): () -> Boolean = compose.onNodeWithTag(tag).fetchSemanticsNode()
        .config[SemanticsActions.OnClick].action!!
    private fun correctRef() = (ex.correct as Answer.Choice).refs.single()
    private fun wrongRef() = ex.options.first { it.ref != correctRef() }.ref
    private fun check() = compose.onNodeWithTag("lab_check").performScrollTo().performClick()
    private fun next() = compose.onNodeWithTag("lab_next").performScrollTo().performClick()
    private fun completeFirst() {
        chip(correctRef()).performScrollTo().performClick()
        check(); next()
    }
    private fun assertCount(expected: Int) = compose.runOnIdle {
        assertEquals(expected, ui.prefs.doneToday(today()))
        assertEquals(expected, ui.prefs.learner().values.sumOf { it.attempts })
    }

    @Test fun oldChoiceCannotSelectAnAnswerInTheNextQuestion() {
        show()
        val old = chipAction(wrongRef())
        completeFirst()
        compose.runOnIdle { old() }
        chip(wrongRef()).assertIsNotSelected()
        compose.onNodeWithTag("lab_check").assertIsNotEnabled()
        assertCount(1)
    }

    @Test fun oldChoiceCannotReplaceTheNewQuestionsSelection() {
        show()
        val old = chipAction(wrongRef())
        completeFirst()
        chip(correctRef()).performScrollTo().performClick()
        compose.runOnIdle { old() }
        chip(correctRef()).assertIsSelected()
        chip(wrongRef()).assertIsNotSelected()
        check()
        compose.onNodeWithText(ctx.localized("ar").getString(R.string.correct)).assertExists()
        assertCount(2)
    }

    @Test fun oldChoiceIsRejectedImmediatelyAfterNextBeforeRecomposition() {
        show()
        val old = chipAction(wrongRef())
        chip(correctRef()).performScrollTo().performClick(); check()
        val advance = action("lab_next")
        compose.runOnIdle { advance(); old() }
        compose.onNodeWithTag("lab_check").assertIsNotEnabled()
        chip(wrongRef()).assertIsNotSelected()
        assertCount(1)
    }

    @Test fun oldCheckAndNextCannotGradeOrSkipTheNextQuestion() {
        show()
        chip(correctRef()).performScrollTo().performClick()
        val oldCheck = action("lab_check")
        check()
        val oldNext = action("lab_next")
        next()
        chip(correctRef()).performScrollTo().performClick()
        compose.runOnIdle { oldCheck() }
        compose.onNodeWithTag("lab_check").assertIsEnabled()
        compose.onNodeWithTag("lab_next").assertDoesNotExist()
        assertCount(1)
        check()
        compose.runOnIdle { oldNext() }
        compose.onNodeWithTag("lab_next").assertExists()
        compose.onNodeWithText(ctx.localized("ar").getString(R.string.session_done)).assertDoesNotExist()
        assertCount(2)
    }

    @Test fun oldBackCannotCloseTheNextQuestion() {
        show()
        val oldBack = compose.onNodeWithContentDescription(ctx.localized("ar").getString(R.string.back))
            .fetchSemanticsNode().config[SemanticsActions.OnClick].action!!
        completeFirst()
        compose.runOnIdle { oldBack(); assertEquals(0, backCalls) }
        chip(correctRef()).performScrollTo().performClick()
        check(); assertCount(2)
    }

    @Test fun currentQuestionCanStillChooseChangeAndGradeNormally() {
        show(); completeFirst()
        chip(wrongRef()).performScrollTo().performClick()
        chip(wrongRef()).assertIsSelected()
        chip(correctRef()).performScrollTo().performClick()
        chip(wrongRef()).assertIsNotSelected()
        chip(correctRef()).assertIsSelected()
        check(); next()
        compose.onNodeWithText(ctx.localized("ar").getString(R.string.session_done)).assertExists()
        assertCount(2)
    }

    @Test fun languageRecompositionKeepsTheCurrentQuestionSelection() {
        show()
        chip(correctRef()).performScrollTo().performClick()
        compose.runOnIdle { ui.lang = "en" }
        chip(correctRef()).assertIsSelected()
        compose.onNodeWithTag("lab_check").assertIsEnabled()
        compose.runOnIdle { ui.lang = "ar" }
        chip(correctRef()).assertIsSelected()
        check(); assertCount(1)
    }

    @Test fun temporaryHideKeepsSelectionAndRejectsHiddenChoice() {
        show()
        val old = chipAction(wrongRef())
        chip(correctRef()).performScrollTo().performClick()
        compose.runOnIdle { visible.value = false }
        compose.onNodeWithTag("lab_check").assertDoesNotExist()
        compose.runOnIdle { old() }
        compose.runOnIdle { visible.value = true }
        chip(correctRef()).assertIsSelected()
        chip(wrongRef()).assertIsNotSelected()
        check(); assertCount(1)
    }
}
