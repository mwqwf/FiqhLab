package app.fiqhlab

import android.content.Context
import androidx.activity.OnBackPressedDispatcher
import androidx.activity.compose.LocalOnBackPressedDispatcherOwner
import androidx.compose.runtime.*
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.PackLoader
import org.junit.Assert.*
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "ar-rSA-w411dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class ReferenceReturnUiTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private lateinit var back: OnBackPressedDispatcher
    private lateinit var data: Loaded
    private lateinit var prefs: Prefs
    private lateinit var current: MutableState<Loaded>
    private lateinit var currentPrefs: MutableState<Prefs>
    private val query = "زكاة"
    @Before fun reset() {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
        val (manifest, graph) = PackLoader.load(
            ctx.assets.open("zakat/manifest.json").use { it.readBytes().decodeToString() },
            ctx.assets.open("zakat/graph.jsonl").use { it.readBytes() })
        data = Loaded(manifest, graph)
    }
    private fun show() {
        prefs = Prefs(ctx).apply { onboarded = true; lang = "ar" }
        current = mutableStateOf(data)
        currentPrefs = mutableStateOf(prefs)
        compose.setContent {
            back = LocalOnBackPressedDispatcherOwner.current!!.onBackPressedDispatcher
            FiqhApp(current.value, currentPrefs.value)
        }
    }
    private fun result(index: Int): SemanticsNodeInteraction {
        val id = data.search.search(query).take(30).filter { it.startsWith("masala:") }[index]
        return compose.onAllNodesWithText(data.texts.label(id, "ar"))
            .filter(hasClickAction() and !hasSetTextAction()).onFirst()
    }
    private fun returnBack() {
        compose.onNode(hasSetTextAction()).assertDoesNotExist()
        compose.runOnIdle { back.onBackPressed() }
        compose.onNode(hasSetTextAction()).assertExists()
    }
    private fun scrollPosition(): Float = compose.onNode(hasScrollAction()).fetchSemanticsNode()
        .config[SemanticsProperties.VerticalScrollAxisRange].value()

    @Test fun searchSurvivesOpeningResultAndReturningTwice() {
        show()
        compose.onNode(hasSetTextAction()).performTextInput(query)
        repeat(2) { index ->
            result(index).performScrollTo().performClick()
            returnBack()
            compose.onNode(hasSetTextAction()).assertTextEquals(query)
        }
    }

    private fun expandBeforeContextChange() {
        compose.onNodeWithTag("reference-more-results").performScrollTo().performClick()
        val id = data.search.search(query).drop(30).first { it.startsWith("masala:") }
        compose.onAllNodesWithText(data.texts.label(id, "ar"))
            .filter(hasClickAction() and !hasSetTextAction()).assertCountEquals(1)
    }

    private fun assertFirstBatchAfterContextChange(search: String = query, lang: String = "ar") {
        compose.onNode(hasSetTextAction()).performTextInput(search)
        val hits = current.value.search.search(search)
        assertTrue("البحث يتيح دفعة ثانية لاختبار إعادة ضبطها", hits.size > 30)
        compose.onNodeWithTag("reference-result-count").assertTextEquals(digits(ctx.localized(lang)
            .getString(R.string.search_results_shown, 30, hits.size), lang))
        val id = hits.drop(30).first { it.startsWith("masala:") }
        compose.onAllNodesWithText(current.value.texts.label(id, lang))
            .filter(hasClickAction() and !hasSetTextAction()).assertCountEquals(0)
    }

    private fun assertFreshReference() {
        assertEquals("", compose.onNode(hasSetTextAction()).fetchSemanticsNode()
            .config[SemanticsProperties.EditableText].text)
        assertEquals(0f, scrollPosition(), 0.5f)
        val oldTitle = data.texts.label(data.search.search(query).first { it.startsWith("masala:") }, "ar")
        compose.onAllNodesWithText(oldTitle).filter(hasClickAction() and !hasSetTextAction()).assertCountEquals(0)
    }

    @Test fun switchingTabsClearsSearchAndScroll() {
        show()
        compose.onNode(hasSetTextAction()).performTextInput(query)
        expandBeforeContextChange()
        result(15).performScrollTo()
        assertTrue(scrollPosition() > 0)
        compose.onNodeWithText(ctx.localized("ar").getString(R.string.tab_settings)).performClick()
        compose.onNodeWithText(ctx.localized("ar").getString(R.string.tab_reference)).performClick()
        assertFreshReference()
        assertFirstBatchAfterContextChange()
    }

    @Test fun languageSwitchAwayFromReferenceDoesNotRestoreOldResults() {
        show()
        compose.onNode(hasSetTextAction()).performTextInput(query)
        expandBeforeContextChange()
        result(15).performScrollTo()
        compose.onNodeWithText(ctx.localized("ar").getString(R.string.tab_settings)).performClick()
        compose.onNodeWithText("English").performClick()
        compose.onNodeWithText(ctx.localized("en").getString(R.string.tab_reference)).performClick()
        assertFreshReference()
        assertFirstBatchAfterContextChange(lang = "en")
    }

    @Test fun replacementWithIdenticalManifestClearsOldSearchAndScroll() {
        show()
        compose.onNode(hasSetTextAction()).performTextInput(query)
        expandBeforeContextChange()
        result(15).performScrollTo().performClick()
        // الهوية جديدة ولو بقي البيان والرسم متطابقين؛ لا استعادة لسياق المحتوى السابق.
        compose.runOnIdle { current.value = Loaded(data.manifest, data.graph) }
        returnBack()
        assertFreshReference()
        assertFirstBatchAfterContextChange()
    }

    @Test fun selectedPackChangeWhileInCaseClearsOldSearchAndScroll() {
        show()
        compose.onNode(hasSetTextAction()).performTextInput(query)
        expandBeforeContextChange()
        result(15).performScrollTo().performClick()
        compose.runOnIdle { prefs.pack = "sawm" }
        returnBack()
        assertFreshReference()
        assertFirstBatchAfterContextChange()
    }

    @Test fun languageChangeWithSameTabClearsSearchAndScroll() {
        show()
        compose.onNode(hasSetTextAction()).performTextInput(query)
        expandBeforeContextChange()
        result(15).performScrollTo().performClick()
        // إعادة قراءة التفضيلات لا تبدّل التبويب ولا هوية المحتوى، فتعزل مفتاح اللغة.
        compose.runOnIdle {
            prefs.lang = "en"
            currentPrefs.value = Prefs(ctx)
        }
        returnBack()
        assertFreshReference()
        compose.onNodeWithText(ctx.localized("en").getString(R.string.search_hint)).assertExists()
        assertFirstBatchAfterContextChange(lang = "en")
    }

    @Test fun differentContentWhileReferenceVisibleClearsOldResults() {
        show()
        compose.onNode(hasSetTextAction()).performTextInput(query)
        expandBeforeContextChange()
        result(15).performScrollTo()
        val (manifest, graph) = PackLoader.load(
            ctx.assets.open("sawm/manifest.json").use { it.readBytes().decodeToString() },
            ctx.assets.open("sawm/graph.jsonl").use { it.readBytes() })
        compose.runOnIdle { current.value = Loaded(manifest, graph) }
        assertFreshReference()
        // بادئة واسعة لضمان بقاء أكثر من دفعة في الحزمة الجديدة أيضاً.
        assertFirstBatchAfterContextChange(search = "ال")
        compose.onNode(hasSetTextAction()).assertTextEquals("ال")
        val newId = current.value.search.search("ال").take(30).first { it.startsWith("masala:") }
        compose.onAllNodesWithText(current.value.texts.label(newId, "ar"))
            .filter(hasClickAction() and !hasSetTextAction()).onFirst().performScrollTo().performClick()
        returnBack()
        compose.onNode(hasSetTextAction()).assertTextEquals("ال")
    }

    @Test fun resultScrollSurvivesOpeningAndReturning() {
        show()
        compose.onNode(hasSetTextAction()).performTextInput(query)
        result(15).performScrollTo()
        val before = scrollPosition()
        assertTrue("يجب إثبات تمرير المرجع قبل فتح النتيجة", before > 0)
        result(15).performClick()
        returnBack()
        assertEquals("العودة تحفظ موضع النتيجة", before, scrollPosition(), 0.5f)
    }

    @Test fun laterResultPageSurvivesOpeningAndReturning() {
        show()
        compose.onNode(hasSetTextAction()).performTextInput(query)
        compose.onNodeWithTag("reference-more-results").performScrollTo().performClick()
        val id = data.search.search(query).drop(30).take(30).first { it.startsWith("masala:") }
        fun later() = compose.onAllNodesWithText(data.texts.label(id, "ar"))
            .filter(hasClickAction() and !hasSetTextAction()).onFirst()
        later().performScrollTo()
        val before = scrollPosition()
        later().performClick()
        returnBack()
        compose.onNode(hasSetTextAction()).assertTextEquals(query)
        later().assertIsDisplayed()
        assertEquals("العودة تحفظ الدفعة وموضع نتيجتها", before, scrollPosition(), 0.5f)
    }
}
