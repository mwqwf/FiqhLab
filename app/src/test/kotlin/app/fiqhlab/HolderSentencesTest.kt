package app.fiqhlab

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.ExerciseGen
import app.fiqhlab.engine.PackLoader
import app.fiqhlab.engine.str
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

/**
 * **لا حرفَ عربيّاً وسط جملةٍ إنجليزية يبنيها التطبيقُ من صاحب القول (D-143).**
 *
 * كشفته لقطاتُ المتجر الإنجليزية: «إجماع علماء المسلمين: affirmed» في بطاقة القول، و«What is the ruling
 * for the عامة من ورث ذوي الأرحام من الصحابة وغيرهم in this case?» في المختبر. فالحارسُ يبني بالموارد
 * الإنجليزية الحقيقية **كلَّ** جملةٍ من هذه الحقول على الحزمة المشحونة — أسئلةَ المختبر الأربعة لكلّ جدول
 * قرار، وسطرَ القائل وحكمِه لكلّ قول — ويُسقط عند أوّل حرفٍ عربيّ. والعربيةُ تبقى كما سمّاها الكتاب.
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class HolderSentencesTest {
    private val arabic = Regex("[\\u0600-\\u06FF\\u0750-\\u077F\\u08A0-\\u08FF\\uFB50-\\uFDFF\\uFE70-\\uFEFF]")

    private fun shipped(ctx: Context): Loaded {
        val (m, g) = PackLoader.load(
            ctx.assets.open("faraid/manifest.json").use { it.readBytes().decodeToString() },
            ctx.assets.open("faraid/graph.jsonl").use { it.readBytes() })
        check(!m.dev) { "يُختبر على الحزمة المشحونة لا حزمة التطوير" }
        return Loaded(m, g)
    }

    @Test
    fun englishSentencesFromHoldersHaveNoArabicLetters() {
        val ctx = ApplicationProvider.getApplicationContext<Context>().localized("en")
        val data = shipped(ctx)
        val cited = ctx.getString(R.string.scope_other)
        val bad = mutableListOf<String>()
        fun check(where: String, s: String) { if (arabic.containsMatchIn(s)) bad += "$where: $s" }

        var scopes = 0
        for (m in data.graph.of("Masala")) {
            val id = m.str("id")
            for (tb in data.graph.tables(id)) {
                val scope = scopeNameOf(data, "en", id, tb.scope, cited)
                scopes++
                check("$id/${tb.scope} q_hukm", ctx.getString(R.string.q_hukm, scope))
                check("$id/${tb.scope} q_facts", ctx.getString(R.string.q_facts, scope))
                check("$id/${tb.scope} q_illa", ctx.getString(R.string.q_illa, scope))
                check("$id/${tb.scope} q_what_if", ctx.getString(R.string.q_what_if, "x", "y", scope))
            }
            for (q in data.graph.qawlsOf(id)) {
                val name = qawlName(data, "en", q.str("id"), cited)
                check("${q.str("id")} header", "${bidi(lead(name))}: ${data.texts.hukm(ExerciseGen.rulingOf(q), "en")}")
            }
        }
        assertTrue("لا جداولَ قرارٍ في الحزمة", scopes > 0)
        assertTrue("${bad.size} جملةً إنجليزية فيها حرفٌ عربيّ:\n" + bad.take(10).joinToString("\n"), bad.isEmpty())
    }

    @Test
    fun arabicNamesStayAsTheBookWroteThem() {
        val ctx = ApplicationProvider.getApplicationContext<Context>().localized("ar")
        val data = shipped(ctx)
        val cited = ctx.getString(R.string.scope_other)
        for (q in data.graph.of("Qawl")) {
            val holder = q["holder"] as? String ?: continue
            if (holder.isBlank()) continue
            assertEquals(holder, qawlName(data, "ar", q.str("id"), cited))
            assertEquals(null, originalsLine(data, "ar", listOf(q.str("id"))))
        }
    }
}
