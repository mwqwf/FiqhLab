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
