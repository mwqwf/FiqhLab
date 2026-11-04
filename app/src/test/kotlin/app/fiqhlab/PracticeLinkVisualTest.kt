package app.fiqhlab

import android.content.Context
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Surface
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.unit.LayoutDirection
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.PackLoader
import com.github.takahirom.roborazzi.RoborazziOptions
import com.github.takahirom.roborazzi.RoborazziTaskType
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

/** دليل بصري للحالة النهائية من شاشة المرجع الحقيقية، لا بديل عن حارس اللقطات الموجود. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "w411dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@OptIn(com.github.takahirom.roborazzi.ExperimentalRoborazziApi::class)
class PracticeLinkVisualTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()

    @Before fun reset() {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
    }

    private fun capture(lang: String) {
        val (manifest, graph) = PackLoader.load(
            ctx.assets.open("sawm/manifest.json").use { it.readBytes().decodeToString() },
            ctx.assets.open("sawm/graph.jsonl").use { it.readBytes() })
        val data = Loaded(manifest, graph)
        val ui = UiState(Prefs(ctx)).also { it.lang = lang }
        val local = ctx.localized(lang)
        compose.setContent {
            CompositionLocalProvider(LocalContext provides local, LocalResources provides local.resources,
                LocalLayoutDirection provides if (lang == "ar") LayoutDirection.Rtl else LayoutDirection.Ltr) {
                FiqhTheme(dark = false, lang = lang) {
                    Surface(Modifier.fillMaxSize()) {
                        MasalaScreen(data, ui, "masala:sawm.b195siyam.waqt_ruya_hilal",
                            { fail("يجب أن تبقى المسألة غير المؤهلة في المرجع") }, {})
                    }
                }
            }
        }
        compose.onNodeWithTag("practice_this").performScrollTo().performClick()
        compose.waitUntil(20_000) { compose.onAllNodesWithTag("practice_unavailable").fetchSemanticsNodes().isNotEmpty() }
        compose.onNodeWithTag("practice_unavailable").performScrollTo()
            .assertIsDisplayed().assertTextEquals(local.getString(R.string.practice_unavailable))
        compose.onNodeWithTag("practice_this").assertDoesNotExist()
        val file = File("build/reports/practice-link/unavailable-$lang.png").absoluteFile
        file.parentFile!!.mkdirs()
        // تسجيل دليل مستقل في build فقط؛ لا نغيّر نمط تحقق اللقطات المرجعية أو ملفاتها.
        compose.onRoot().captureRoboImage(file.path, roborazziOptions = RoborazziOptions(taskType = RoborazziTaskType.Record))
        assertTrue(file.length() > 0)
    }

    @Test fun unavailableArabic() = capture("ar")
    @Test fun unavailableEnglish() = capture("en")
}
