package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * أسماءُ أصحاب الأقوال بلغة العرض (D-143) على **الحزمة المشحونة نفسِها**.
 *
 * العلّةُ التي كشفتها لقطاتُ المتجر الإنجليزية: كان `holder` يُعرض عربيّاً وسط الجملة الإنجليزية
 * («إجماع علماء المسلمين: affirmed»، «What is the ruling for the عامة من ورث ذوي الأرحام…»)،
 * لأن الاسمَ مقتبسٌ من الكتاب ولا ترجمةَ له في الحزمة. والحارسُ هنا: لا حرفَ عربيّاً فيما يبنيه
 * المحرّك من هذا الحقل بالإنجليزية، والعربيةُ كما سمّاها الكتاب حرفاً، وما لم يُترجم يبقى أصلُه محفوظاً.
 */
class HolderNamesTest {
    private val arabic = Regex("[\\u0600-\\u06FF\\u0750-\\u077F\\u08A0-\\u08FF\\uFB50-\\uFDFF\\uFE70-\\uFEFF]")

    private val graph: Graph by lazy {
        PackLoader.load(File("../packs/faraid/manifest.json").readText(), File("../packs/faraid/graph.jsonl").readBytes()).second
    }

    @Test
    fun englishHolderNamesCarryNoArabicLetters() {
        val t = Texts(graph)
        val qawls = graph.of("Qawl")
        assertTrue("الحزمةُ المشحونة بلا أقوال", qawls.isNotEmpty())
        val cited = "the scholars cited here"
        var translated = 0
        for (q in qawls) {
            val id = q.str("id")
            val name = t.holderName(id, "en")
            name?.let { assertTrue("$id: «$it» فيه حرفٌ عربيّ", !arabic.containsMatchIn(it)); translated++ }
            val line = t.renderQawl(id, "en", cited = cited).substringBefore(" — ")
            assertTrue("$id: «$line» فيه حرفٌ عربيّ", !arabic.containsMatchIn(line))
            // ما لم يُترجم لا يضيع: أصلُه العربيُّ محفوظٌ ليُعرض سطراً مستقلاً
            val holder = q.strOrNull("holder")
            if (name == null && !holder.isNullOrBlank()) assertNotNull("$id: لا اسمَ ولا أصل", t.holderOriginal(id, "en"))
        }
        assertTrue("معجمُ المعسكرات لم يترجم شيئاً", translated > 0)
    }

    @Test
    fun arabicKeepsTheBooksWordingAndHasNoSeparateOriginal() {
        val t = Texts(graph)
        for (q in graph.of("Qawl")) {
            val id = q.str("id")
            val holder = q.strOrNull("holder")?.takeIf { it.isNotBlank() } ?: continue
            assertEquals(holder, t.holderName(id, "ar"))
            assertEquals(holder, t.label(id, "ar"))
            assertNull(t.holderOriginal(id, "ar"))
        }
    }

    @Test
    fun fixedCampsAreTranslatedAndOthersFallBack() {
        val t = Texts(graph)
        val byHolder = graph.of("Qawl").filter { !it.strOrNull("holder").isNullOrBlank() }.associateBy { it.str("holder") }
        byHolder["إجماع علماء المسلمين"]?.let {
            assertEquals("the consensus of Muslim scholars", t.holderName(it.str("id"), "en"))
            assertNull(t.holderOriginal(it.str("id"), "en"))
        }
        byHolder["عامة من ورث ذوي الأرحام من الصحابة وغيرهم"]?.let {
            assertNull("اسمٌ مقتبسٌ بلا ترجمةٍ في المعجم لا يُترجَم", t.holderName(it.str("id"), "en"))
            assertEquals("عامة من ورث ذوي الأرحام من الصحابة وغيرهم", t.holderOriginal(it.str("id"), "en"))
        }
    }

    @Test
    fun campLexiconIsNotSearchable() {
        val s = SearchIndex(graph)
        assertTrue(s.search("jumhur").none { it.startsWith(Texts.CAMP) })
    }
}
