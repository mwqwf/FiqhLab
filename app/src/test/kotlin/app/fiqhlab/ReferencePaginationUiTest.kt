package app.fiqhlab

import android.content.Context
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Surface
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.test.*
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.unit.LayoutDirection
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.*
import com.github.takahirom.roborazzi.captureRoboImage
import org.junit.Assert.*
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.File

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "w411dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class ReferencePaginationUiTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private lateinit var position: ReferencePosition
    private var opened: Screen? = null

    @Before fun reset() {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
    }

    private fun label(n: Int, lang: String) = if (lang == "ar") "نتيجة ${digits(n.toString().padStart(3, '0'), lang)}" else "Result ${n.toString().padStart(3, '0')}"
    private fun data(count: Int): Loaded {
        fun text(id: String, key: String, owner: String, body: String, lang: String): Entity = mapOf(
            "entity" to "Text", "id" to id, "key" to key, "owner_ref" to owner,
            "body" to body, "lang" to lang, "level" to "student",
        )
        val rows = buildList<Entity> {
            add(mapOf("entity" to "Bab", "id" to "bab:test", "name_key" to "text:bab"))
            add(text("text:bab.ar", "text:bab", "bab:test", "باب الاختبار", "ar"))
            add(text("text:bab.en", "text:bab", "bab:test", "Test chapter", "en"))
            for (n in 1..count) {
                val id = "masala:$n"
                val key = "text:$n"
                add(mapOf("entity" to "Masala", "id" to id, "bab_id" to "bab:test", "title_key" to key, "variables" to emptyList<String>()))
                for (lang in listOf("ar", "en")) add(text("$key.$lang", key, id, label(n, lang), lang))
            }
        }
        return Loaded(PackManifest.parse("""{"id":"test","version":1,"engine_min":1,"dev":true,"sha256":"fixture"}"""),
            Graph.fromJsonl(rows.joinToString("\n", transform = Json::write)))
    }

    private fun show(lang: String = "ar", count: Int = 65) {
        val data = data(count)
        val prefs = Prefs(ctx).apply { this.lang = lang }
        position = ReferencePosition(if (lang == "ar") "نتيجة" else "Result")
        compose.setContent {
            val localized = ctx.localized(lang)
            CompositionLocalProvider(LocalContext provides localized, LocalResources provides localized.resources,
                LocalLayoutDirection provides if (lang == "ar") LayoutDirection.Rtl else LayoutDirection.Ltr) {
                FiqhTheme(lang = lang) {
                    Surface(Modifier.fillMaxSize()) { ReferenceTab(data, UiState(prefs), position = position) { opened = it } }
                }
            }
        }
    }

    private fun capture(name: String) {
        val file = File(File(System.getProperty("user.dir")!!).parentFile, "qa/screenshots/$name.png")
        compose.onRoot().captureRoboImage(file.path)
    }

    private fun allPages(lang: String) {
        show(lang)
        compose.onNodeWithText(label(30, lang)).assertExists()
        compose.onNodeWithText(label(31, lang)).assertDoesNotExist()
        compose.onNodeWithTag("reference-result-count").assertTextEquals(digits(ctx.localized(lang)
            .getString(R.string.search_results_shown, 30, 65), lang))
        compose.onNodeWithTag("reference-result-count").assert(
            SemanticsMatcher.expectValue(SemanticsProperties.LiveRegion, LiveRegionMode.Polite))
        capture("reference_count_$lang")
        compose.onNodeWithTag("reference-more-results").performScrollTo().assertIsDisplayed()
        capture("reference_more_$lang")
        compose.onNodeWithTag("reference-more-results").performClick()
        compose.onNodeWithText(label(60, lang)).assertExists()
        compose.onNodeWithText(label(61, lang)).assertDoesNotExist()
        compose.onNodeWithTag("reference-result-count").assertTextEquals(digits(ctx.localized(lang)
            .getString(R.string.search_results_shown, 60, 65), lang))
        compose.onNodeWithTag("reference-more-results").performScrollTo().performClick()
        compose.onNodeWithTag("reference-more-results").assertDoesNotExist()
        compose.onNodeWithText(label(65, lang)).performScrollTo().performClick()
        compose.runOnIdle { assertEquals(Screen.Masala("masala:65"), opened) }
        compose.onNodeWithTag("reference-result-count").assertTextEquals(digits(ctx.localized(lang)
            .getString(R.string.search_results_shown, 65, 65), lang))
    }

    @Test fun `كل النتائج متاحة بالدفعات في الواجهة العربية`() = allPages("ar")
    @Test fun `كل النتائج متاحة بالدفعات في الواجهة الإنجليزية`() = allPages("en")

    @Test fun `تغيير البحث بعد توسيعه يخفي النتائج القديمة ويبدأ بثلاثين`() {
        show()
        compose.onNodeWithTag("reference-more-results").performScrollTo().performClick()
        compose.onNodeWithText(label(31, "ar")).assertExists()
        compose.onNode(hasSetTextAction()).performScrollTo().performTextReplacement("غيرموجود")
        compose.onNodeWithTag("reference-more-results").assertDoesNotExist()
        compose.onNodeWithTag("reference-result-count").assertDoesNotExist()
        compose.onNodeWithText(ctx.localized("ar").getString(R.string.no_results)).assertExists()
        compose.onNodeWithText(label(31, "ar")).assertDoesNotExist()
        compose.onNode(hasSetTextAction()).performTextReplacement("نتيجة")
        compose.onNodeWithText(label(30, "ar")).assertExists()
        compose.onNodeWithText(label(31, "ar")).assertDoesNotExist()
    }

    @Test fun `ثلاثون نتيجة لا تعرض زر زيادة ولا عدادا مضللا`() {
        show(count = 30)
        compose.onNodeWithText(label(30, "ar")).assertExists()
        compose.onNodeWithTag("reference-more-results").assertDoesNotExist()
        compose.onNodeWithTag("reference-result-count").assertDoesNotExist()
    }

    @Test fun `نقرتان متتابعتان لا تضاعفان النتائج أو تتجاوزان العدد`() {
        show()
        compose.onNodeWithTag("reference-more-results").performScrollTo().performClick()
        compose.onNodeWithTag("reference-more-results").performScrollTo().performClick()
        compose.runOnIdle { repeat(20) { position.showMore(65) } }
        compose.onAllNodesWithText(label(65, "ar")).assertCountEquals(1)
        compose.onNodeWithTag("reference-more-results").assertDoesNotExist()
        compose.runOnIdle { assertEquals(65, position.visibleResultLimit) }
    }
}
