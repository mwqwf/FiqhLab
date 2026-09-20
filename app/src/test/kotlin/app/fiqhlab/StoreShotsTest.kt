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
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.File

/**
 * لقطاتُ المتجر الستّ **من مسار JVM نفسِه** (M7.4 · MC.6) — فتُعاد صناعتُها بلا محاكٍ ولا جهاز.
 *
 * **لماذا يهمّ؟** لقطاتُ المتجر كانت تُصنع على المحاكي، فكانت كلُّ إعادةٍ لها تحتاج جهازاً.
 * ومن هنا تُبنى في أي بيئة، وبأبعادٍ **مقيسةٍ في الاختبار نفسِه**: `360dp × 640dp` عند `xxhdpi`
 * تساوي **1080×1920 بكسل** بالضبط.
 *
 * ⛔ **وحارسُ لوحة منبر مكتوبٌ هنا حرفاً:** Play يرفض لقطةً نسبتُها أطولُ من 2:1
 * (‏1920/1080 = 1.78 ✓). والاختبارُ يقيس النسبةَ ويسقط إن تجاوزت، فلا يُكتشف الرفضُ عند الرفع.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [34], qualifiers = "w360dp-h640dp-xxhdpi")
class StoreShotsTest {

    private val root = File(System.getProperty("user.dir")!!).parentFile!!
    private val dir = File(root, "store_assets/screenshots").also { it.mkdirs() }

    @Composable
    private fun Screen(body: @Composable (Loaded, UiState) -> Unit) {
        val ctx = LocalContext.current.localized("ar")
        val data = Packs.loadBundled(ctx)
        val ui = UiState(Prefs(ctx)).also { it.lang = "ar"; it.plan = app.fiqhlab.engine.Plan.PRO }
        CompositionLocalProvider(
            LocalContext provides ctx,
            LocalResources provides ctx.resources,
            LocalLayoutDirection provides LayoutDirection.Rtl,
        ) {
            MaterialTheme { Surface(Modifier.fillMaxSize()) { Box(Modifier.fillMaxSize()) { body(data, ui) } } }
        }
    }

    private fun shot(n: Int, name: String, body: @Composable (Loaded, UiState) -> Unit): File {
        val f = File(dir, "%02d-%s.png".format(n, name))
        captureRoboImage(f.path) { Screen(body) }
        return f
    }

    private fun size(f: File): Pair<Int, Int> {
        val b = f.readBytes()
        fun int(at: Int) = ((b[at].toInt() and 0xff) shl 24) or ((b[at + 1].toInt() and 0xff) shl 16) or
            ((b[at + 2].toInt() and 0xff) shl 8) or (b[at + 3].toInt() and 0xff)
        return int(16) to int(20)   // عرضُ PNG وارتفاعُه من ترويسة IHDR
    }

    @Test
    fun sixStoreShotsAtTheSizePlayAccepts() {
        val files = listOf(
            shot(1, "reference") { d, u -> ReferenceTab(d, u) {} },
            shot(2, "masala") { d, u ->
                MasalaScreen(d, u, d.masailOf(d.babs.first()["id"] as String).first()["id"] as String, {}, {})
            },
            shot(3, "lab") { d, u -> LabScreen(d, u, null, false, {}, {}, seed = 7) },
            shot(4, "level-map") { d, u -> LevelMap(d, u) {} },
            shot(5, "settings") { d, u -> SettingsTab(d, u) {} },
            shot(6, "onboarding") { d, u -> Onboarding(d, u) },
        )
        for (f in files) {
            assertTrue("لم تُكتب ${f.name} — Roborazzi معطَّلٌ بلا record/verify", f.exists())
            val (w, h) = size(f)
            assertEquals("عرضُ ${f.name}", 1080, w)
            assertEquals("ارتفاعُ ${f.name}", 1920, h)
            val ratio = maxOf(w, h).toDouble() / minOf(w, h)
            assertTrue("نسبةُ ${f.name} = $ratio وPlay يرفض ما جاوز 2:1", ratio <= 2.0)
        }
    }
}
