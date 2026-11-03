package app.fiqhlab

import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.Capabilities
import app.fiqhlab.engine.Plan
import app.fiqhlab.engine.str
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import android.content.Context

/**
 * رحلةُ P1 كاملةً على JVM: **بحث ← مسألة ← وجهُ شبهٍ ← تمرين ← تشخيص ← خريطة** (MC.9 جزئياً).
 *
 * **لماذا هنا لا على محاكٍ؟** لأن مواصفةَ MC.9 تطلب محاكياً على Actions بـKVM، وذلك **إنفاقٌ
 * أسبوعيّ**؛ وأكثرُ ما تحرسه الرحلةُ منطقٌ خالص يعمل في الآلة الافتراضية. فهذه الرحلةُ تجري مع
 * كل فحصٍ بصفرِ كلفة، ويبقى المحاكي لما لا يُقاس إلا عليه (اللمسُ والأداءُ الحقيقيّ).
 *
 * ⛔ **ولا تُقاس هنا أرقامُ الأداء** (M6.8): بطءُ الآلة الافتراضية تنازعُ معالجٍ لا حكمٌ على
 * التطبيق — وهو نصُّ ما في `CLOUD_FIRST.md` §٧ عن المحاكي، ويصدق على JVM من باب أولى.
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class JourneyTest {

    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val data: Loaded get() = Packs.loadBundled(ctx)

    @Test
    fun theWholeP1JourneyHoldsTogether() {
        // Robolectric root assets.list("") is empty here; use actual bundled bytes for the known real packs.
        val root = java.io.File(System.getProperty("user.dir")!!).parentFile!!
        val ids = Packs.shipped(java.io.File(root, "packs").listFiles().orEmpty().filter {
            java.io.File(it, "manifest.json").isFile }.map { it.name })
        val (manifest, graph) = app.fiqhlab.engine.PackLoader.loadAll(ids.map { id ->
            ctx.assets.open("$id/manifest.json").use { it.readBytes().decodeToString() } to
                ctx.assets.open("$id/graph.jsonl").use { it.readBytes() }
        })
        val d = Loaded(manifest, graph)

        // (١) بحثٌ يجد مسألةً بالعربية — ركنُ «المرجع»
        val masalaId = "masala:zakat.b229zakat.zakat_jewelry"
        val hits = d.search.search(d.texts.label(masalaId, "ar"))
        assertTrue("البحثُ لم يجد عينة التدريب المؤهلة", masalaId in hits)

        // (٢) المسألةُ لها أقوالٌ، ولكلّ قولٍ رتبةُ ثقةٍ معروضة
        val qawls = d.graph.qawlsOf(masalaId)
        assertTrue("مسألةٌ بلا أقوال: $masalaId", qawls.isNotEmpty())
        assertTrue("قولٌ بلا رتبة", qawls.all { it.str("trust").isNotBlank() })

        // (٣) ⭐ شرطُ P1 الثاني: التنقّلُ إلى مسألةٍ تشاركها وجهَ شبه (M5.9)
        val similar = d.graph.of("Masala").map { it.str("id") }
            .flatMap { d.graph.similarTo(it) }
        assertTrue("لا حافّةَ «مسائل مشابهة» في الحزمة — ركنُ الخريطة ناقص", similar.isNotEmpty())
        for (e in similar) {
            assertEquals("حافّةٌ محسوبةٌ يجب أن تُوسَم", "computed", e.str("origin"))
            assertTrue("حافّةٌ بلا وجهِ شبهٍ تُعرض للقارئ", e.str("why").isNotBlank())
            assertNotNull("حافّةٌ إلى مسألةٍ ليست في الحزمة", d.graph[e.str("to")])
        }

        // (٤) تمرينٌ يُبنى من المسألة، وجوابُه الصحيحُ من الرسم لا من الحفظ — ركنُ «المختبر»
        val session = buildSession(d, UiState(Prefs(ctx)), masalaId, targeted = false, seed = 7)
        assertTrue("لا تمارين", session.isNotEmpty())
        val ex = session.first()
        assertTrue("تمرينٌ بلا خيارات", ex.options.isNotEmpty())
        // ⛔ والجوابُ الصحيحُ يجب أن يكون **من خياراته المعروضة**، وإلا فتمرينٌ لا يُحَلّ
        val refs = ex.options.map { it.ref }.toSet()
        when (val a = ex.correct) {
            is app.fiqhlab.engine.Answer.Choice -> {
                assertTrue("جوابٌ صحيحٌ فارغ", a.refs.isNotEmpty())
                assertTrue("جوابٌ ليس من الخيارات: ${a.refs - refs}", refs.containsAll(a.refs))
            }
            is app.fiqhlab.engine.Answer.Order -> assertTrue("ترتيبٌ فارغ", a.refs.isNotEmpty())
            is app.fiqhlab.engine.Answer.Steps -> assertTrue("خطواتٌ فارغة", a.steps.isNotEmpty())
        }

        // (٥) خطأٌ يُشخَّص إلى مهارةٍ — ركنُ «خريطة المستوى»
        assertTrue("تمرينٌ بلا مهارةٍ فلا يُشخَّص خطؤه", session.all { it.skill.isNotBlank() })
    }

    @Test
    fun theFreePlanCannotSeeTheDeepLenses() {
        // شرطُ P1 السادس: العدساتُ تعمل — والمجانيُّ لا يفتح العميقتين (M7.1)
        assertTrue(Capabilities.lensAllowed(Plan.FREE, "simple"))
        assertTrue(Capabilities.lensAllowed(Plan.FREE, "student"))
        assertFalse(Capabilities.lensAllowed(Plan.FREE, "advanced"))
        assertFalse(Capabilities.lensAllowed(Plan.FREE, "expert"))
        assertTrue(Capabilities.lensAllowed(Plan.PRO, "expert"))
    }

    @Test
    fun theJourneyWorksInBothLanguages() {
        // شرطُ P1 الخامس: العربيةُ والإنجليزيةُ كاملتان — ولا يُعرض معرّفٌ خامّ في أيّهما (INV-11)
        val d = data
        val id = d.masailOf(d.babs.first().str("id")).first().str("id")
        for (lang in listOf("ar", "en")) {
            val label = d.texts.label(id, lang)
            assertTrue("عنوانٌ فارغ بـ$lang", label.isNotBlank())
            assertFalse("معرّفٌ خامٌّ يُعرض بـ$lang: $label", label.startsWith("masala:"))
        }
    }
}
