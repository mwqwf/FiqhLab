package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * MH.5 (D-284): الفهرسُ العكسيّ «من الحديث إلى مسائله» — جدولُ الحزم يُدمج، ولا يُعرض إلا ما في الرسم.
 */
class HadithIndexTest {
    private val g = Graph.fromJsonl("""
        {"entity":"Masala","id":"masala:alif.a","bab_id":"bab:alif","question_key":"text:a","variables":[]}
        {"entity":"Masala","id":"masala:alif.b","bab_id":"bab:alif","question_key":"text:b","variables":[]}
        {"entity":"Masala","id":"masala:ba.c","bab_id":"bab:ba","question_key":"text:c","variables":[]}
        {"entity":"Qawl","id":"qawl:alif.a.h","masala_id":"masala:alif.a"}
        {"entity":"Qawl","id":"qawl:alif.b.h","masala_id":"masala:alif.b"}
        {"entity":"Qawl","id":"qawl:ba.c.h","masala_id":"masala:ba.c"}
        {"entity":"Dalil","id":"dalil:alif.hadith.1","kind":"hadith","ref":"src:x#p1"}
        {"entity":"Dalil","id":"dalil:alif.hadith.2","kind":"hadith","ref":"src:x#p2"}
        {"entity":"Dalil","id":"dalil:ba.hadith.3","kind":"hadith","ref":"src:y#p3"}
    """.trimIndent())

    private fun row(key: String, vararg m: List<String>) =
        """{"key":"$key","members":[""" + m.joinToString(",") { (p, d, q, s) ->
            """{"pack":"$p","dalil_id":"$d","qawl_id":"$q","masala_id":"$s"}"""
        } + "]}"

    private val a = listOf("alif", "dalil:alif.hadith.1", "qawl:alif.a.h", "masala:alif.a")
    private val b = listOf("alif", "dalil:alif.hadith.2", "qawl:alif.b.h", "masala:alif.b")
    private val c = listOf("ba", "dalil:ba.hadith.3", "qawl:ba.c.h", "masala:ba.c")
    private val gone = listOf("jim", "dalil:jim.hadith.9", "qawl:jim.z.h", "masala:jim.z")

    @Test
    fun tablesOfTwoPacksMergeAndListOtherMasailOnly() {
        // الصفُّ نفسُه يُشحن في حزمتين (كلٌّ بأعضائه)، فيُدمج بلا تكرار
        val ix = HadithIndex.parse(listOf(row("matn:k", a, b, c), row("matn:k", a, c)))
        assertEquals(listOf("masala:alif.b", "masala:ba.c"), ix.otherMasail(g, "dalil:alif.hadith.1", "masala:alif.a"))
        assertEquals(listOf("masala:alif.a", "masala:alif.b"), ix.otherMasail(g, "dalil:ba.hadith.3", "masala:ba.c"))
    }

    @Test
    fun membersOutsideTheGraphAreNeverShown() {
        val ix = HadithIndex.parse(listOf(row("matn:k", a, gone)))
        assertTrue(ix.otherMasail(g, "dalil:alif.hadith.1", "masala:alif.a").isEmpty())
    }

    @Test
    fun unrelatedDalilAndBrokenLinesGiveNothing() {
        val ix = HadithIndex.parse(listOf("{معطوب\n" + row("matn:k", a, b)))
        assertTrue(ix.otherMasail(g, "dalil:ba.hadith.3", "masala:ba.c").isEmpty())
        assertEquals(listOf("masala:alif.b"), ix.otherMasail(g, "dalil:alif.hadith.1", "masala:alif.a"))
        assertTrue(HadithIndex.EMPTY.otherMasail(g, "dalil:alif.hadith.1", "masala:alif.a").isEmpty())
    }
}
