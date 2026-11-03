package app.fiqhlab

import android.content.Context
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Surface
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.packs.faraid.Heir
import app.fiqhlab.packs.faraid.KhilafMap
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** اختبارات تفاعل عربية فقط، بلا تسجيل لقطات أو تعديل مراجعها. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "ar-rSA-w411dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class WasfComposeRegressionTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext<Context>().localized("ar")
    private val known = "توفي رجل عن زوجة وابن وترك 120 ألف ريال"
    private val ambiguous = "توفي رجل عن زوجة وأخ وأم وترك 120 ألف ريال"
    private fun button(id: Int) = compose.onNodeWithText(ctx.getString(id))
    private fun click(id: Int) { button(id).performScrollTo().performClick() }
    private fun editor() = compose.onAllNodes(hasSetTextAction())[0]
    private fun show(s: MirathState) {
        val context = ctx
        val data = Packs.loadBundled(context)
        val ui = UiState(Prefs(context)).also { it.lang = "ar" }
        compose.setContent {
            CompositionLocalProvider(LocalContext provides context,
                LocalResources provides context.resources, LocalLayoutDirection provides LayoutDirection.Rtl) {
                FiqhTheme(dark = false, lang = "ar") {
                    Surface(Modifier.fillMaxSize()) { MirathScreen(data, ui, s, KhilafMap.EMPTY, {}, {}) }
                }
            }
        }
    }
    private fun seeded() = MirathState().apply {
        wasfOpen = true
        gross = "900000"; funeral = "120"; debts = "340"
        counts[Heir.DAUGHTER] = 2
    }

    @Test fun editInvalidatesPreviewThenReparseFillsCurrentDescription() {
        val s = seeded()
        val before = s.input()
        show(s)
        editor().performTextReplacement(known)
        click(R.string.faraid_mw_wasf_parse)
        button(R.string.faraid_mw_wasf_fill).assertIsEnabled()
        compose.runOnIdle { assertEquals(before, s.input()); assertNotNull(s.draft) }
        editor().performTextReplacement("توفي رجل عن زوجة وابن")
        button(R.string.faraid_mw_wasf_fill).assertDoesNotExist()
        button(R.string.faraid_mw_wasf_understood).assertDoesNotExist()
        compose.runOnIdle {
            assertNull(s.draft); assertTrue(s.answers.isEmpty()); assertNull(s.deceased)
            assertEquals(before, s.input()); assertNull(s.result)
        }
        click(R.string.faraid_mw_wasf_parse)
        click(R.string.faraid_mw_wasf_fill)
        compose.runOnIdle {
            assertEquals(mapOf(Heir.WIFE to 1, Heir.SON to 1), s.counts.toMap())
            assertEquals(before.gross, s.gross); assertEquals(before.funeral, s.funeral)
            assertEquals(before.debts, s.debts); assertNull(s.result); assertNull(s.draft)
            assertTrue(s.wasfNotes.isNotEmpty())
        }
        button(R.string.faraid_mw_wasf_fill).assertDoesNotExist()
        editor().performTextReplacement("")
        button(R.string.faraid_mw_wasf_parse).assertIsNotEnabled()
        compose.runOnIdle { assertTrue(s.wasfNotes.isEmpty()); assertEquals(1, s.counts[Heir.SON]) }
    }

    @Test fun reparseSameTextClearsAnswerAndRecomposesDisabledFill() {
        val s = seeded()
        show(s)
        editor().performTextReplacement(ambiguous)
        click(R.string.faraid_mw_wasf_parse)
        button(R.string.faraid_mw_wasf_fill).assertIsNotEnabled()
        click(R.string.faraid_heir_full_brother)
        button(R.string.faraid_mw_wasf_fill).assertIsEnabled()
        val first = compose.runOnIdle { s.draft!! }
        click(R.string.faraid_mw_wasf_parse)
        button(R.string.faraid_mw_wasf_fill).assertIsNotEnabled()
        compose.runOnIdle {
            assertNotSame(first, s.draft); assertTrue(s.answers.isEmpty())
            assertEquals(mapOf(Heir.DAUGHTER to 2), s.counts.toMap())
        }
    }

    /** لوحة النتيجة تخفي المحرر: هذا فحص للحالة الحقيقية مع Compose، لا رحلة تحرير مرئية. */
    @Test fun programmaticDescriptionEditPreservesExistingResultAndManualInput() {
        val s = seeded().apply { mawaniAsked = false }
        val before = s.input()
        val result = mirathResult(before)
        s.result = result
        show(s)
        compose.runOnIdle {
            s.wasfText = known; s.parseWasf(); s.wasfText = ""
            assertEquals(before, s.input()); assertSame(result, s.result); assertNull(s.draft)
        }
        button(R.string.faraid_mw_edit).assertExists()
        button(R.string.faraid_mw_wasf_parse).assertDoesNotExist()
    }
}
