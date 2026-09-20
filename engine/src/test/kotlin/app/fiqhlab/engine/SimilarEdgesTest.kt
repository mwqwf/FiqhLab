package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * «مسائل مشابهة» في المحرك (M5.9 · D-051 §٢): محسوبةٌ لا محكيّة، وتُعرض بوجه شبهها.
 * ⛔ وحافّةٌ بلا وجهِ شبهٍ لا تُعرض: قرْنُ مسألتين بلا سببٍ مذكور دعوى بلا بيّنة.
 */
class SimilarEdgesTest {
    private val jsonl = """
        {"entity":"Masala","id":"masala:a","bab_id":"bab:f","question_key":"text:a","variables":[]}
        {"entity":"Masala","id":"masala:b","bab_id":"bab:f","question_key":"text:b","variables":[]}
        {"entity":"Masala","id":"masala:c","bab_id":"bab:f","question_key":"text:c","variables":[]}
        {"entity":"Edge","from":"masala:a","to":"masala:b","type":"similar_to","origin":"computed","why":"sabab","claims":[]}
        {"entity":"Edge","from":"masala:a","to":"masala:c","type":"similar_to","origin":"computed","claims":[]}
        {"entity":"Edge","from":"masala:a","to":"masala:c","type":"applies_qaida","claims":["claim:x"]}
    """.trimIndent()

    private val g = Graph.fromJsonl(jsonl)

    @Test
    fun similarToReturnsOnlyComputedNeighboursThatStateTheirResemblance() {
        val got = g.similarTo("masala:a")
        assertEquals(1, got.size)
        assertEquals("masala:b", got[0].str("to"))
        assertEquals("sabab", got[0].str("why"))
    }

    @Test
    fun otherEdgeTypesAreNotShownAsSimilarity() {
        assertTrue(g.similarTo("masala:a").none { it.str("type") != "similar_to" })
        assertTrue(g.similarTo("masala:b").isEmpty())
    }
}
