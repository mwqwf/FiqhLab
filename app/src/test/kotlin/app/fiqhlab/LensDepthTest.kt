package app.fiqhlab

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize

import androidx.compose.material3.Surface
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.unit.LayoutDirection
import app.fiqhlab.engine.Capabilities
import app.fiqhlab.engine.Plan
import app.fiqhlab.engine.str
import com.github.takahirom.roborazzi.RoborazziOptions
import com.github.takahirom.roborazzi.RoborazziTaskType
import com.github.takahirom.roborazzi.captureRoboImage
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.File

/**
 * **شرطُ P1 السادس مقيساً لا موصوفاً:** العدساتُ الأربع تعمل — و«أرني أعمق» **يزيد** ولا يُبدّل.
 *
 * كان الشرطُ يُقرأ في الخارطة ويُصدَّق بالنظر إلى الشاشة. وهذا حارسٌ يقيسه: **كلُّ عدسةٍ تعرض
 * شيئاً يختلف عمّا قبلها**، فإن تطابقت صورتان فإحدى العدستين لا تُضيف شيئاً — وذلك عيبٌ في
 * المحتوى (M5.7) يُكشف هنا لا عند المستخدم.
 *
 * ⛔⛔ **ومقياسٌ رُفض بعد تجربته: «الأعمقُ أثقلُ بايتاً».** جُرّب فقال إنّ «متقدّم» أنقصُ من
 * «طالب» (122842 ⇐ 124685 بايت) — **وهو يقيس ضغطَ PNG لا المحتوى**: جدولُ مقارنةٍ بخلايا
 * قصيرة يُضغط أحسنَ من نثرٍ أطول. وكاد يُبلَّغ به عن عيبٍ ليس في التطبيق.
 * ⭐ **والدرس: مقياسٌ سهلُ الحساب ليس مقياساً — والحارسُ الكاذبُ يُهدر وقتاً ويُتّهم به بريء.**
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
// ⚠️ بطول الصفحة كلّها لا أوّلِ شاشة (2026-09-30): حين حُذف وسمُ العدسة المعلّق من رأس المسألة
//    تطابقت «طالب» و«متقدّم» في أوّل 891dp — فقد كان الوسمُ وحده يفرّقهما هناك، وإضافةُ «متقدّم»
//    (جدولُ المقارنة) تحت الطيّة. والشرطُ «أرني أعمق يزيد» يُقاس على ما يُضاف أينما كان في الصفحة.
@Config(sdk = [34], qualifiers = "w411dp-h2600dp-xhdpi")
class LensDepthTest {

    private val out = File(System.getProperty("java.io.tmpdir"), "lens-depth").also { it.mkdirs() }

    @Composable
    private fun Masala(lens: String) {
        val ctx = LocalContext.current.localized("ar")
        val data = Packs.loadBundled(ctx)
        val ui = UiState(Prefs(ctx)).also { it.lang = "ar"; it.lens = lens; it.plan = Plan.PRO }
        CompositionLocalProvider(
            LocalContext provides ctx,
            LocalResources provides ctx.resources,
            LocalLayoutDirection provides LayoutDirection.Rtl,
        ) {
            FiqhTheme(dark = false) {
                Surface(Modifier.fillMaxSize()) {
                    Box(Modifier.fillMaxSize()) {
                        val id = data.masailOf(data.babs.first().str("id")).first().str("id")
                        MasalaScreen(data, ui, id, {}, {})
                    }
                }
            }
        }
    }

    @Test
    fun everyLensShowsSomethingDifferentFromTheOneBeforeIt() {
        val shots = Capabilities.LENSES.map { lens ->
            val f = File(out, "$lens.png")
            // ⛔ تسجيلٌ دائماً لا تحقّق: هذه اللقطاتُ مقياسٌ مؤقّتٌ تُقارَن فيما بينها، لا مرجعيّةٌ
            //    محفوظة. وفي وضع التحقّق الافتراضيّ (بلا `FIQHLAB_RECORD`) كان Roborazzi يبحث عن
            //    «الأصل» في المجلّد المؤقّت فلا يجده فيسقط الاختبارُ في كلّ بيئةٍ نظيفة.
            captureRoboImage(f.path, RoborazziOptions(taskType = RoborazziTaskType.Record)) { Masala(lens) }
            assertTrue("لم تُلتقط لقطةُ $lens", f.exists() && f.length() > 0)
            lens to f.readBytes()
        }
        for ((prev, next) in shots.zipWithNext()) {
            assertFalse(
                "عدسةُ «${next.first}» تعرض ما تعرضه «${prev.first}» حرفاً بحرف — " +
                    "و«أرني أعمق» يجب أن يُغيّر ما يراه القارئ (شرطُ P1 السادس · M5.7)",
                next.second.contentEquals(prev.second),
            )
        }
        // ولا تتطابق عدستان **غيرُ متجاورتين** أيضاً: أربعُ عدساتٍ يجب أن تكون أربعَ شاشات
        val distinct = shots.map { it.second.toList() }.distinct()
        assertEquals("عدستان تعرضان الشيءَ نفسَه", shots.size, distinct.size)
    }
}
