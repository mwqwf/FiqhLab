package app.fiqhlab

import android.content.Context
import androidx.compose.material3.Surface
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.text.style.ResolvedTextDirection
import androidx.compose.ui.text.style.TextDirection
import androidx.compose.ui.unit.LayoutDirection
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

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "en-rUS-w411dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class LabQuestionUiTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    @Before fun reset() = LabQuestionFixture.clear(ctx)

    private fun show(d: Loaded, ui: UiState, exercises: List<Exercise>) {
        val base = ctx
        compose.setContent {
            val localized = remember(ui.lang) { base.localized(ui.lang) }
            CompositionLocalProvider(LocalContext provides localized, LocalResources provides localized.resources,
                LocalLayoutDirection provides if (ui.lang == "ar") LayoutDirection.Rtl else LayoutDirection.Ltr) {
                FiqhTheme(dark = false, lang = ui.lang) {
                    Surface { LabReadyScreen(d, ui, exercises, {}, {}) }
                }
            }
        }
    }

    private fun layout(): TextLayoutResult {
        val results = mutableListOf<TextLayoutResult>()
        compose.onNodeWithTag("lab_question_body").performSemanticsAction(SemanticsActions.GetTextLayoutResult) {
            assertTrue(it(results))
        }
        return results.single()
    }

    @Test fun languageChangesUpdateTheIndependentQuestionParagraph() {
        val d = LabQuestionFixture.data(listOf(LabQuestionFixture.text("السؤال العربي المستقل"),
            LabQuestionFixture.text("Independent English question", "en")))
        val ui = LabQuestionFixture.state(ctx)
        show(d, ui, listOf(LabQuestionFixture.exercise(d)))
        for ((lang, question) in listOf("ar" to "السؤال العربي المستقل", "en" to "Independent English question", "ar" to "السؤال العربي المستقل")) {
            compose.runOnIdle { ui.lang = lang }
            compose.onNodeWithTag("lab_question_body").assertTextEquals(question)
            compose.onNodeWithText(LabQuestionFixture.KEY, substring = true).assertDoesNotExist()
        }
    }

    @Test fun longArabicFallbackIsCompleteAndRtlInsideAnEnglishScreen() {
        val question = (1..60).joinToString("\n") { "هذه فقرة السؤال رقم $it، ويجب إبقاء جميع ألفاظها ظاهرة دون اختصار." }
        val d = LabQuestionFixture.data(listOf(LabQuestionFixture.text(question)))
        val ui = LabQuestionFixture.state(ctx).also { it.lang = "en" }
        show(d, ui, listOf(LabQuestionFixture.exercise(d)))
        compose.onNodeWithTag("lab_question_body").assertTextEquals(question)
        val result = layout()
        assertEquals(question, result.layoutInput.text.text)
        assertEquals(TextDirection.Content, result.layoutInput.style.textDirection)
        assertEquals(ResolvedTextDirection.Rtl, result.getParagraphDirection(0))
        assertFalse(result.hasVisualOverflow)
        assertTrue(result.lineCount >= 60)
        assertEquals(question.length, result.getLineEnd(result.lineCount - 1))
        for (line in 0 until result.lineCount) assertFalse(result.isLineEllipsized(line))
        compose.onNodeWithTag("lab_check").performScrollTo().assertIsDisplayed()
    }

    @Test fun missingQuestionOmitsTheParagraphAndDoesNotExposeTheResourceKey() {
        val d = LabQuestionFixture.data()
        show(d, LabQuestionFixture.state(ctx), listOf(LabQuestionFixture.exercise(d)))
        compose.onNodeWithTag("lab_question_body").assertDoesNotExist()
        compose.onNodeWithText(LabQuestionFixture.KEY, substring = true).assertDoesNotExist()
        compose.onNodeWithTag("lab_check").assertExists()
    }

    @Test fun nextQuestionForTheSameMasalaReturnsToTheTop() {
        val question = (1..45).joinToString("\n") { "فقرة $it من سؤال طويل لا يختصر عند عرضه." }
        val d = LabQuestionFixture.data(listOf(LabQuestionFixture.text(question)))
        val ui = LabQuestionFixture.state(ctx)
        val ex = LabQuestionFixture.exercise(d)
        // تكرار السؤال نفسه مقصود: هوية المسألة وحدها لا تكفي لإبطال موضع التمرير.
        show(d, ui, listOf(ex, ex))
        val answer = (ex.correct as Answer.Choice).refs.single()
        compose.onNodeWithText(d.texts.hukm(answer, "ar")).performScrollTo().performClick()
        compose.onNodeWithTag("lab_check").performScrollTo().performClick()
        compose.onNodeWithTag("lab_next").performScrollTo()
        val before = compose.onNodeWithTag("lab_scroll").fetchSemanticsNode().config[SemanticsProperties.VerticalScrollAxisRange]
        compose.runOnIdle { assertTrue("لم يتحرك التمرير قبل التالي", before.value() > 0f) }
        compose.onNodeWithTag("lab_next").performClick()
        compose.onNodeWithTag("lab_check").assertExists()
        val after = compose.onNodeWithTag("lab_scroll").fetchSemanticsNode().config[SemanticsProperties.VerticalScrollAxisRange]
        compose.runOnIdle {
            assertEquals(0f, after.value(), 0f)
            assertEquals(1, ui.prefs.doneToday(today()))
        }
        compose.onNodeWithTag("lab_question_body").assertTextEquals(question)
        compose.onNodeWithTag("lab_next").assertDoesNotExist()
    }
}
