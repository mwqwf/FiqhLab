package app.fiqhlab

import android.content.Context
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.LayoutDirection
import app.fiqhlab.engine.PackLoader
import com.github.takahirom.roborazzi.captureRoboImage
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.awt.image.BufferedImage
import java.io.File
import javax.imageio.ImageIO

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
    // العربيةُ للغة المتجر الافتراضية، والإنجليزيةُ لصفحة en-US — من الحزمة المشحونة نفسِها
    private fun dir(lang: String) =
        File(root, if (lang == "ar") "store_assets/screenshots" else "store_assets/screenshots_$lang").also { it.mkdirs() }

    /** أسماءُ الحزم المشحونة من `packs/` على القرص (ما يضمّه `build.gradle.kts` أصولاً)، بقاعدة الإصدار نفسِها. */
    private fun shippedIds(): List<String> =
        Packs.shipped(File(root, "packs").listFiles().orEmpty()
            .filter { File(it, "manifest.json").isFile }.map { it.name })

    /**
     * لقطاتُ المتجر من الحزم الحقيقية المشحونة **كلِّها** رسماً واحداً كما يفتحها الإصدار (D-177)، لا من حزمة
     * التطوير (تدقيق Play: لا يُعرض ما لن يُشحن). كانت تحمّل الفرائض وحدها، ورسمُ كلِّ حزمةٍ يحمل الأبوابَ الخمسة،
     * فظهرت أربعُ بطاقاتٍ «لا مسائل» في لقطة المرجع (شوط app-build 17). والسردُ من القرص لأنّ سردَ جذر الأصول
     * في Robolectric يعيد فارغاً؛ والقراءةُ من الأصول نفسِها.
     */
    private fun shippedData(ctx: Context): Loaded {
        val ids = shippedIds()
        check(ids.isNotEmpty()) { "لقطاتُ المتجر تُلتقط من حزمةٍ حقيقية — ابنِ packs/ أوّلاً" }
        val (m, g) = PackLoader.loadAll(ids.map { id ->
            ctx.assets.open("$id/manifest.json").use { it.readBytes().decodeToString() } to
                ctx.assets.open("$id/graph.jsonl").use { it.readBytes() }
        })
        check(!m.dev) { "لقطاتُ المتجر تُلتقط من حزمةٍ حقيقية لا من حزمة التطوير" }
        return Loaded(m, g)
    }

    /**
     * ⛔ حارسُ الرجوع: كلُّ بابٍ تعرضه شاشةُ المرجع في اللقطة (وعند المستخدم) له مسائل — لا بطاقةَ «لا مسائل».
     * يسقط إن عادت اللقطةُ إلى حزمةٍ واحدة، أو شُحن رسمٌ يسمّي باباً لا حزمةَ له.
     */
    @Test
    fun everyBookOnTheReferenceShotHasMasail() {
        val data = shippedData(RuntimeEnvironment.getApplication())
        assertTrue("الحزمُ المشحونة: ${shippedIds()}", shippedIds().size > 1)
        assertTrue("لا أبوابَ في الحزم المشحونة", data.babs.isNotEmpty())
        val empty = data.babs.map { it["id"] as String }.filter { data.masailOf(it).isEmpty() }
        assertTrue("أبوابٌ بلا مسائل تظهر «لا مسائل» في المرجع: $empty", empty.isEmpty())
    }

    @Composable
    private fun Screen(lang: String, pro: Boolean, body: @Composable (Loaded, UiState) -> Unit) {
        val ctx = LocalContext.current.localized(lang)
        val data = shippedData(ctx)
        // ⛔ تدقيق Play (الملاحظتان 66 و17): اللقطاتُ بالخطة المجانية كما يراها مَن نزّل التطبيق،
        // ولا تُلتقط بالاشتراك إلا لقطةُ ميزةٍ مدفوعة، وعليها وسمٌ ظاهرٌ داخل الصورة (`pro_only`).
        val plan = if (pro) app.fiqhlab.engine.Plan.PRO else app.fiqhlab.engine.Plan.FREE
        val ui = UiState(Prefs(ctx)).also { it.lang = lang; it.plan = plan }
        CompositionLocalProvider(
            LocalContext provides ctx,
            LocalResources provides ctx.resources,
            LocalLayoutDirection provides if (lang == "ar") LayoutDirection.Rtl else LayoutDirection.Ltr,
        ) {
            FiqhTheme {
                Surface(Modifier.fillMaxSize()) {
                    Column(Modifier.fillMaxSize()) {
                        Box(Modifier.fillMaxWidth().weight(1f)) { body(data, ui) }
                        if (pro) Text(
                            "★ " + stringResource(R.string.pro_only),
                            Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.primary).padding(vertical = 14.dp),
                            color = MaterialTheme.colorScheme.onPrimary,
                            style = MaterialTheme.typography.titleMedium,
                            textAlign = TextAlign.Center,
                        )
                    }
                }
            }
        }
    }

    private fun shot(
        lang: String, n: Int, name: String, pro: Boolean = false,
        body: @Composable (Loaded, UiState) -> Unit,
    ): File {
        val f = File(dir(lang), "%02d-%s.png".format(n, name))
        captureRoboImage(f.path) { Screen(lang, pro, body) }
        return f.also(::opaque)
    }

    /**
     * ⛔ Play يرفض لقطةً بقناة شفافية، وRoborazzi يكتب ARGB (نوعُ لون PNG ‏6). فتُعاد كتابتُها RGB
     * (نوع 2) بلا فقد: الشاشةُ معتمةٌ كلُّها. ولا تُمسّ إن كانت RGB أصلاً، فلا يتغيّر ملفٌّ مودَعٌ في التحقّق.
     */
    private fun opaque(f: File) {
        if (!f.exists() || f.readBytes()[25].toInt() == 2) return
        val src = ImageIO.read(f)
        val rgb = BufferedImage(src.width, src.height, BufferedImage.TYPE_INT_RGB)
        rgb.createGraphics().apply { drawImage(src, 0, 0, null); dispose() }
        check(ImageIO.write(rgb, "png", f)) { "تعذّرت كتابةُ ${f.name} بلا شفافية" }
    }

    /**
     * «مستواي» لمتعلّمٍ بلا سجلٍّ صفحةٌ فارغة، ولا تُري المتجرَ شيئاً. فيُصنع السجلُّ **بالمسار الحقيقيّ**:
     * تمارينُ من جلسات المختبر على الحزمة المشحونة، يصحّحها `Grader` ويحدّثها `LearnerModel` كما في
     * التطبيق — صوابٌ في ثلثيها وخطأٌ في ثلثها — لا أرقامٌ مكتوبةٌ باليد.
     */
    private fun practised(d: Loaded, u: UiState) {
        val grader = app.fiqhlab.engine.Grader(d.graph, d.ev)
        val states = u.prefs.learner()
        (1..4).flatMap { buildSession(d, u, null, false, seed = it) }.forEachIndexed { i, ex ->
            val right = ex.correct
            val given = when {
                i % 3 != 2 -> right
                // خيارٌ خاطئٌ إن وُجد؛ وتمرينٌ خياراتُه كلُّها صحيحةٌ يُجاب صواباً ولا يُسقط الاختبار
                right is app.fiqhlab.engine.Answer.Choice ->
                    ex.options.map { it.ref }.firstOrNull { it !in right.refs }
                        ?.let { app.fiqhlab.engine.Answer.Choice(setOf(it)) } ?: right
                else -> right
            }
            val g = grader.grade(ex, given)
            states[ex.skill] = app.fiqhlab.engine.LearnerModel.update(
                states[ex.skill] ?: app.fiqhlab.engine.LearnerState(ex.skill), g, today())
        }
        u.prefs.saveLearner(states)
    }

    private fun size(f: File): Pair<Int, Int> {
        val b = f.readBytes()
        fun int(at: Int) = ((b[at].toInt() and 0xff) shl 24) or ((b[at + 1].toInt() and 0xff) shl 16) or
            ((b[at + 2].toInt() and 0xff) shl 8) or (b[at + 3].toInt() and 0xff)
        return int(16) to int(20)   // عرضُ PNG وارتفاعُه من ترويسة IHDR
    }

    @Test
    fun sixStoreShotsAtTheSizePlayAccepts() = sixShots("ar")

    /** صفحةُ en-US كانت تعرض اللقطاتِ العربية؛ ولقطاتُ qa الإنجليزية من حزمة dev لا تُعرض في المتجر. */
    @Test
    fun sixEnglishStoreShotsFromTheShippedPack() = sixShots("en")

    private fun sixShots(lang: String) {
        val files = listOf(
            shot(lang, 1, "reference") { d, u -> ReferenceTab(d, u) {} },
            shot(lang, 2, "masala") { d, u ->
                MasalaScreen(d, u, d.masailOf(d.babs.first()["id"] as String).first()["id"] as String, {}, {})
            },
            shot(lang, 3, "lab") { d, u -> LabScreen(d, u, null, false, {}, {}, seed = 7) },
            shot(lang, 4, "level-map", pro = true) { d, u -> practised(d, u); LevelMap(d, u) {} },
            shot(lang, 5, "settings") { d, u -> SettingsTab(d, u) {} },
            shot(lang, 6, "onboarding") { d, u -> Onboarding(d, u) },
        )
        for (f in files) {
            assertTrue("لم تُكتب ${f.name} — Roborazzi معطَّلٌ بلا record/verify", f.exists())
            val (w, h) = size(f)
            assertEquals("عرضُ ${f.name}", 1080, w)
            assertEquals("ارتفاعُ ${f.name}", 1920, h)
            assertEquals("${f.name} بلا قناة شفافية (نوعُ لون PNG ‏2 = RGB)", 2, f.readBytes()[25].toInt())
            val ratio = maxOf(w, h).toDouble() / minOf(w, h)
            assertTrue("نسبةُ ${f.name} = $ratio وPlay يرفض ما جاوز 2:1", ratio <= 2.0)
        }
    }
}
