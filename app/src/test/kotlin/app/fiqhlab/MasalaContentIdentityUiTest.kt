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

/** صفحات اصطناعية فقط: لا تغيير للمحتوى العلمي أو الصور المرجعية. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "ar-rSA-w320dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class MasalaContentIdentityUiTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private lateinit var ui: UiState
    private lateinit var data: MutableState<Loaded>
    private lateinit var id: MutableState<String>
    private var backs = 0

    @Before fun reset() {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
        ui = UiState(Prefs(ctx)).apply { lang = "ar"; plan = Plan.PRO; lens = "expert" }
        data = mutableStateOf(fixture("قديم"))
        id = mutableStateOf("masala:a")
    }

    private fun fixture(version: String): Loaded {
        val rows = mutableListOf<Map<String, Any?>>(mapOf("entity" to "Bab", "id" to "bab:sample"))
        fun text(key: String, owner: String, body: String) {
            for (lang in listOf("ar", "en")) rows += mapOf("entity" to "Text", "id" to "$key.$lang", "key" to key, "owner_ref" to owner,
                "lang" to lang, "level" to "student", "kind" to "explanation", "provenance" to "human", "body" to body)
        }
        for (name in listOf("first", "second")) {
            rows += mapOf("entity" to "Variable", "id" to "var:$name", "type" to "bool", "name_key" to "text:$name")
            text("text:$name", "var:$name", if (name == "first") "قيد تجريبي أول" else "قيد تجريبي ثان")
        }
        for (letter in listOf("a", "b")) {
            val ref = "masala:$letter"
            rows += mapOf("entity" to "Masala", "id" to ref, "bab_id" to "bab:sample",
                "title_key" to "text:$letter.title", "variables" to emptyList<String>(),
                "tags" to listOf("unformulated:test"), "explain_simple_key" to "text:$letter.simple",
                "explain_expert_key" to "text:$letter.expert")
            text("text:$letter.title", ref, if (letter == "a") "المسألة الأولى" else "المسألة الثانية")
            text("text:$letter.simple", ref, "شرح ميسر $version $letter\n" + (1..28).joinToString("\n") { "سطر اختبار طويل رقم $it" })
            text("text:$letter.expert", ref, "شرح متخصص $version $letter")
            for (md in listOf("hanafi", "shafii")) {
                val variable = if (version == "قديم" || md == "hanafi") "first" else "second"
                rows += mapOf("entity" to "Qawl", "id" to "qawl:$letter.$md", "masala_id" to ref,
                    "madhhab" to md, "rank_in_madhhab" to "unknown", "trust" to "R2", "claims" to emptyList<String>(),
                    "ruling" to mapOf("hukm" to "WAJIB", "conditions" to mapOf("all" to listOf(
                        mapOf("var" to "var:$variable", "op" to "eq", "value" to true)))))
            }
            rows += mapOf("entity" to "Edge", "from" to ref, "to" to "masala:${if (letter == "a") "b" else "a"}",
                "type" to "similar_to", "why" to "variables")
        }
        return Loaded(PackManifest("fixture", 1, 1, true, "same-manifest"), Graph.fromJsonl(rows.joinToString("\n") { Json.write(it) }))
    }

    private fun show() {
        compose.setContent {
            val c = remember(ui.lang) { ctx.localized(ui.lang) }
            CompositionLocalProvider(LocalContext provides c, LocalResources provides c.resources) {
                FiqhTheme(dark = false, lang = ui.lang) {
                    val shownData = data.value
                    val shownId = id.value
                    Surface { MasalaScreen(shownData, ui, shownId,
                        { next -> id.value = (next as Screen.Masala).id }, { backs++ },
                        isCurrent = { data.value === shownData && id.value == shownId }) }
                }
            }
        }
    }
    private fun scroll() = compose.onNode(hasScrollAction()).fetchSemanticsNode()
        .config[SemanticsProperties.VerticalScrollAxisRange].value()
    private fun bottom() = compose.onNodeWithTag("report_open").performScrollTo()
    private fun backAction() = compose.onNodeWithContentDescription(ctx.localized(ui.lang).getString(R.string.back))
        .fetchSemanticsNode().config[SemanticsActions.OnClick].action!!
    private fun body(prefix: String) = compose.onNodeWithText(prefix, substring = true)

    @Test fun newMasalaStartsAtTopInsteadOfInheritingThePreviousScroll() {
        show(); bottom(); assertTrue(scroll() > 0f)
        compose.runOnIdle { id.value = "masala:b" }
        assertEquals(0f, scroll(), 0f)
        body("شرح ميسر قديم b").assertIsDisplayed()
    }

    @Test fun replacingLoadedAtSameIdUsesTheNewSimpleExplanation() {
        show(); compose.runOnIdle { data.value = fixture("جديد") }
        body("شرح ميسر جديد a").assertExists()
        body("شرح ميسر قديم a").assertDoesNotExist()
    }

    @Test fun replacingLoadedAtSameIdUsesTheNewExpertExplanation() {
        show(); compose.runOnIdle { data.value = fixture("جديد") }
        body("شرح متخصص جديد a").assertExists()
        body("شرح متخصص قديم a").assertDoesNotExist()
    }

    @Test fun replacingLoadedWithSameManifestResetsScroll() {
        show(); bottom(); assertTrue(scroll() > 0f)
        compose.runOnIdle { data.value = fixture("جديد") }
        assertEquals(0f, scroll(), 0f)
    }

    @Test fun previousPagesBackActionCannotCloseTheNewPage() {
        show(); val oldBack = backAction()
        compose.runOnIdle { id.value = "masala:b" }
        compose.runOnIdle { oldBack(); assertEquals(0, backs) }
        val currentBack = backAction()
        compose.runOnIdle { currentBack(); assertEquals(1, backs) }
    }

    @Test fun oldDeeperActionCannotChangeTheNewPageLens() {
        ui.lens = "student"; show()
        val oldDeeper = compose.onNodeWithText(ctx.localized("ar").getString(R.string.show_deeper))
            .fetchSemanticsNode().config[SemanticsActions.OnClick].action!!
        compose.runOnIdle { id.value = "masala:b" }
        compose.runOnIdle { oldDeeper(); oldDeeper() }
        body("شرح متخصص قديم b").assertDoesNotExist()
        compose.onNodeWithText(ctx.localized("ar").getString(R.string.compare)).assertDoesNotExist()
    }

    @Test fun languageRecompositionKeepsTheSamePageScroll() {
        show(); bottom(); assertTrue(scroll() > 0f)
        compose.runOnIdle { ui.lang = "en" }
        assertTrue(scroll() > 0f)
    }


    @Test fun replacingLoadedRecomputesSharedConditionsInsteadOfHidingANewQualifier() {
        show()
        compose.onAllNodesWithText("قيد تجريبي أول", substring = true).assertCountEquals(0)
        compose.runOnIdle { data.value = fixture("جديد") }
        assertTrue(compose.onAllNodesWithText("قيد تجريبي أول", substring = true).fetchSemanticsNodes().isNotEmpty())
    }

    @Test fun actualSimilarLinkStartsTheDestinationAtTopAndAllowsReturn() {
        show()
        compose.onNode(hasClickAction() and hasText("المسألة الثانية", substring = true)).performScrollTo().performClick()
        assertEquals(0f, scroll(), 0f)
        body("شرح ميسر قديم b").assertIsDisplayed()
        compose.onNode(hasClickAction() and hasText("المسألة الأولى", substring = true)).performScrollTo().performClick()
        assertEquals(0f, scroll(), 0f)
        body("شرح ميسر قديم a").assertIsDisplayed()
        compose.onNodeWithTag("report_open").performScrollTo().performClick()
        compose.onNodeWithTag("report_note").performTextInput("بلاغ بعد الرجوع")
        compose.onNodeWithTag("report_save").performClick()
        assertEquals(1, ui.prefs.reports().size)
    }


    @Test fun previousReportActionCannotOpenADraftOnTheNewPage() {
        show()
        val oldOpen = compose.onNodeWithTag("report_open").fetchSemanticsNode()
            .config[SemanticsActions.OnClick].action!!
        compose.runOnIdle { id.value = "masala:b" }
        compose.runOnIdle { oldOpen() }
        compose.onNodeWithTag("report_note").assertDoesNotExist()
        assertTrue(ui.prefs.reports().isEmpty())
    }

    @Test fun oldActionIsRejectedDuringNavigationBeforeRecomposition() {
        show()
        val oldOpen = compose.onNodeWithTag("report_open").fetchSemanticsNode()
            .config[SemanticsActions.OnClick].action!!
        compose.runOnIdle { id.value = "masala:b"; oldOpen() }
        compose.onNodeWithTag("report_note").assertDoesNotExist()
        compose.runOnIdle { id.value = "masala:a" }
        compose.onNodeWithTag("report_note").assertDoesNotExist()
        assertTrue(ui.prefs.reports().isEmpty())
    }


    @Test fun appBackStackReturnsToAFreshUsableMasalaWithoutLeakingTheChildScroll() {
        lateinit var back: OnBackPressedDispatcher
        compose.setContent {
            back = LocalOnBackPressedDispatcherOwner.current!!.onBackPressedDispatcher
            val c = ctx.localized("ar")
            CompositionLocalProvider(LocalContext provides c, LocalResources provides c.resources) {
                FiqhTheme(dark = false, lang = "ar") { Surface { AppBody(data.value, ui) } }
            }
        }
        compose.onNode(hasSetTextAction()).performTextInput("المسألة الأولى")
        compose.onAllNodesWithText("المسألة الأولى").filter(hasClickAction() and !hasSetTextAction())
            .onFirst().performScrollTo().performClick()
        compose.onNode(hasClickAction() and hasText("المسألة الثانية", substring = true)).performScrollTo().performClick()
        assertEquals(0f, scroll(), 0f)
        bottom(); assertTrue(scroll() > 0f)
        compose.runOnIdle { back.onBackPressed() }
        assertEquals(0f, scroll(), 0f)
        body("شرح ميسر قديم a").assertIsDisplayed()
        compose.runOnIdle { back.onBackPressed() }
        compose.onNode(hasSetTextAction()).assertTextContains("المسألة الأولى")
        assertTrue(ui.prefs.reports().isEmpty())
        assertTrue(ui.prefs.learner().isEmpty())
    }

    @Test fun ordinaryRecompositionKeepsTheSamePageScrollAndExplanation() {
        show(); bottom(); val offset = scroll()
        compose.runOnIdle { ui.madhhab = "hanafi" }
        assertEquals(offset, scroll(), 0f)
        body("شرح متخصص قديم a").assertExists()
    }
}
