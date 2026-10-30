package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class SearchTest {
    private val g = Graph.fromJsonl(File("../qa/fixtures/m1_generality/corpus.jsonl").readText())

    @Test
    fun sharedNormalizerVectors() {
        for (line in File("../qa/fixtures/normalizer_cases.tsv").readLines(Charsets.UTF_8).filter { it.isNotBlank() }) {
            val (src, want) = line.split('\t')
            assertEquals(src, want, Normalizer.normalize(src))
        }
    }

    @Test
    fun searchVocalizedTranslitAndEnglish() {
        val idx = SearchIndex(g)
        assertTrue("masala:akdariyya" in idx.search("الأَكْدَرِيَّة"))
        assertEquals(idx.search("الاكدرية"), idx.search("الأَكْدَرِيَّة"))
        assertTrue("term:prayer" in idx.search("ṣalāt"))
        assertTrue("masala:usury.six" in idx.search("riba six", "en"))
    }

    /** السوابقُ العربيّة (D-236): الكلمةُ المجرّدة تجد صورَها بأداة التعريف وحروف العطف والجرّ. */
    @Test
    fun bareWordFindsItsProcliticForms() {
        fun text(id: String, owner: String, body: String) =
            """{"entity":"Text","id":"$id","key":"k:$id","owner_ref":"$owner","kind":"name","lang":"ar","level":"student","body":"$body"}"""
        val idx = SearchIndex(Graph.fromJsonl(listOf(
            text("t1", "masala:a", "والكتاب نافع في العلم"),
            text("t2", "masala:b", "كتاب الطهارة"),
            text("t3", "masala:c", "للأم السدس مع الولد"),
            text("t4", "masala:d", "ليس للقاتل من الميراث شيء"),
            text("t5", "masala:e", "هل يرث القاتل"),
            text("t6", "masala:f", "الله أعلم"),
        ).joinToString("\n")))
        // كانت «كتاب» لا تجد «والكتاب»، و«سدس» لا تجد «السدس»
        assertEquals(listOf("masala:b", "masala:a"), idx.search("كتاب"))   // ما طابق بالرمز نفسه أوّلاً
        assertEquals(listOf("masala:c"), idx.search("سدس"))
        assertEquals(listOf("masala:a", "masala:b"), idx.search("كتا").sorted())
        // والاستعلامُ لا يُجرَّد: «القاتل» يجد ما كان يجده بترتيبه، ولا يُقحم «للقاتل»
        assertEquals(listOf("masala:e"), idx.search("القاتل"))
        assertEquals(listOf("masala:d", "masala:e"), idx.search("قاتل").sorted())
        // «الكتاب» تجد «والكتاب» (بلا الواو) ولا تجد «كتاب» بلا تعريف
        assertEquals(listOf("masala:a"), idx.search("الكتاب"))
        // وشرطُ الأحرف الثلاثة: «الله» لا تصير «له»، و«ولد» لا تصير «لد»
        assertEquals(listOf("كتاب", "الكتاب"), SearchIndex.variants("والكتاب"))
        assertTrue(SearchIndex.variants("الله").isEmpty())
        assertTrue(SearchIndex.variants("ولد").isEmpty())
        assertTrue(idx.search("له").isEmpty())
    }

    @Test
    fun rendersSameFactInTwoLanguages() {
        val t = Texts(g)
        assertEquals("الظاهرية: جائز — ما حكم بيع غير الستة بجنسه متفاضلاً؟", t.renderQawl("qawl:usury.beyond.zahiri", "ar"))
        assertTrue(t.renderQawl("qawl:usury.beyond.zahiri", "en").startsWith("Zahiris: permissible — "))
    }

    @Test
    fun jsonRoundTrip() {
        val v = mapOf("a" to listOf(1L, "x\"y\\z\n", null, true), "ب" to 2.5)
        assertEquals(v, Json.parse(Json.write(v)))
    }
}
