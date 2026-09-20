package app.fiqhlab

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.unit.LayoutDirection
import com.github.takahirom.roborazzi.captureRoboImage
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.File

/**
 * لقطاتُ الشاشة على JVM بلا محاكٍ ولا جهاز (MC.6 · يرفع C-06أ).
 *
 * **لماذا على JVM؟** لأن المحاكيَ يحتاج جهازاً أو مشغّلاً بـKVM، وكلاهما خارجَ الجلسة السحابية.
 * وRobolectric يشغّل إطارَ أندرويد في الآلة الافتراضية للجافا، وRoborazzi يلتقط الشجرةَ المرسومة
 * — فتُبنى اللقطاتُ في `testDebugUnitTest` مع بقيّة الاختبارات.
 *
 * ⛔ **والمقصودُ من اللقطة هنا حارسٌ لا زينة:** تُقارَن بالمرجعية في `qa/screenshots/`، فإن اختلفت
 * سقط الفحص. وتحديثُ المرجعية **بعلمٍ لا صامتاً**: `FIQHLAB_RECORD=1 ./gradlew :app:testDebugUnitTest`.
 *
 * ⚠️ **ومزلقُ الخطوط** (نصّت عليه مواصفةُ MC.6): رسمُ العربية يختلف باختلاف الخطّ المتاح، فتتقلّب
 * اللقطاتُ بين بيئتين. ولذلك تُثبَّت هيئةُ الجهاز والكثافةُ واللغةُ في `@Config` لكلّ لقطة، ولا
 * يُترك شيءٌ منها إلى الافتراض.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [34], qualifiers = "w411dp-h891dp-xhdpi")
class ScreenshotTest {

    private val root = File(System.getProperty("user.dir")!!).parentFile!!

    private fun file(name: String): String =
        File(root, "qa/screenshots/$name.png").also { it.parentFile?.mkdirs() }.path

    /**
     * محتوى الشاشة بلغةٍ واتّجاه — كما يركّبه `FiqhApp` تماماً، فاللقطةُ تشهد على ما يراه المستخدم
     * لا على تركيبٍ خاصٍّ بالاختبار.
     */
    @Composable
    private fun Screen(lang: String, body: @Composable (Loaded, UiState) -> Unit) {
        val base = LocalContext.current
        val ctx = base.localized(lang)
        val data = Packs.loadBundled(ctx)
        val ui = UiState(Prefs(ctx)).also { it.lang = lang }
        val dir = if (lang == "ar") LayoutDirection.Rtl else LayoutDirection.Ltr
        CompositionLocalProvider(
            LocalContext provides ctx,
            LocalResources provides ctx.resources,
            LocalLayoutDirection provides dir,
        ) {
            MaterialTheme {
                Surface(Modifier.fillMaxSize()) { Box(Modifier.fillMaxSize()) { body(data, ui) } }
            }
        }
    }

    // ⛔ لا تُستعمل `createComposeRule` هنا: `setContent` لا تُنادى إلا **مرّةً واحدة** في
    // الاختبار الواحد (‏«has already set content»)، ولقطاتُنا عدّةٌ في الاختبار الواحد
    // (لغتان، وأربعُ عدسات). و`captureRoboImage { }` ترسم المُركَّبَ وتلتقطه بلا قاعدةٍ ولا نشاط.
    private fun capture(name: String, lang: String, body: @Composable (Loaded, UiState) -> Unit) {
        captureRoboImage(file("${name}_$lang")) { Screen(lang, body) }
    }

    // ── الشاشاتُ الستّ × اللغتين (عربيّ RTL · إنجليزيّ LTR) ──

    @Test fun onboarding() = both("onboarding") { d, u -> Onboarding(d, u) }

    @Test fun reference() = both("reference") { d, u -> ReferenceTab(d, u) {} }

    // ⛔ ببذرةٍ ثابتة: جلسةُ المختبر تُبنى بعشوائيّةٍ، ولقطةٌ متقلّبةٌ حارسٌ كاذب
    @Test fun lab() = both("lab") { d, u -> LabScreen(d, u, null, false, {}, {}, seed = 7) }

    @Test fun levelMap() = both("level_map") { d, u -> LevelMap(d, u) {} }

    @Test fun settings() = both("settings") { d, u -> SettingsTab(d, u) {} }

    @Test fun masala() = both("masala") { d, u ->
        MasalaScreen(d, u, d.masailOf(d.babs.first().let { b -> b["id"] as String }).first()["id"] as String, {}, {})
    }

    /** العدساتُ الأربعُ في صفحة المسألة (شرطُ M6.10: «أرني أعمق» يفتح طبقةً لا يبدّل صفحة). */
    @Test fun masalaLenses() {
        for (lens in listOf("simple", "student", "advanced", "expert")) {
            captureRoboImage(file("masala_lens_$lens")) {
                Screen("ar") { d, u ->
                    u.lens = lens
                    u.plan = app.fiqhlab.engine.Plan.PRO   // العدساتُ العميقةُ خلف Pro
                    val id = d.masailOf(d.babs.first()["id"] as String).first()["id"] as String
                    MasalaScreen(d, u, id, {}, {})
                }
            }
        }
    }

    private fun both(name: String, body: @Composable (Loaded, UiState) -> Unit) {
        capture(name, "ar", body)
        capture(name, "en", body)
    }
}
