package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * شجرةُ التصفّح تُشتقّ من مواضع المصادر حتميّاً، على حزمتين مختلفتَي الطبيعة مدموجتين رسماً واحداً (INV-05):
 * حزمةٌ حسابيّة (مواريثُ بمتغيّرٍ معدود) وأخرى غيرُ حسابيّة (عبادةٌ بمتغيّرٍ منطقيّ)، ولا اسمَ بابٍ في المحرّك.
 */
class BrowseTreeTest {
    private fun pack(id: String, lines: List<String>): Pair<String, ByteArray> {
        val bytes = lines.joinToString("\n").toByteArray()
        return """{"id": "$id", "version": 1, "engine_min": 1, "dev": true, "sha256": "${Sha256.hex(bytes)}"}""" to bytes
    }

    private fun locus(id: String, src: String, path: List<String>, page: Int) =
        """{"entity": "Locus", "id": "$id", "source_id": "$src", "page": $page, "path": ${path.joinToString(", ", "[", "]") { "\"$it\"" }}, "excerpt": "…"}"""

    private fun claim(id: String, loci: List<String>) =
        """{"entity": "Claim", "id": "$id", "kind": "attribution", "status": "active", "locus_ids": ${loci.joinToString(", ", "[", "]") { "\"$it\"" }}}"""

    private fun qawl(id: String, masala: String, claims: List<String>, hukm: String = "JAIZ") =
        """{"entity": "Qawl", "id": "$id", "masala_id": "$masala", "madhhab": "hanbali", "trust": "R1", "claims": ${claims.joinToString(", ", "[", "]") { "\"$it\"" }}, "ruling": {"hukm": "$hukm", "conditions": true}}"""

    private fun masala(id: String, bab: String) =
        """{"entity": "Masala", "id": "$id", "bab_id": "$bab", "title_key": "text:$id.title", "status": "active", "variables": []}"""

    private val common = listOf("""{"entity": "Source", "id": "src:k1", "title": "الكتاب الأوّل"}""",
        """{"entity": "Source", "id": "src:k2", "title": "الكتاب الثاني"}""")

    /** حزمةٌ حسابيّة: بابٌ واحد، كتابٌ واحد، بابان فرعيّان؛ ومسألةٌ تُحكى في البابين، وأخرى بلا موضعٍ بعد. */
    private val arith = pack("arith", common + listOf(
        """{"entity": "Bab", "id": "bab:x", "name_key": "text:bab.x"}""",
        masala("masala:x.one", "bab:x"), masala("masala:x.two", "bab:x"), masala("masala:x.none", "bab:x"),
        locus("loc:x1", "src:k1", listOf("كتاب س", "باب الأوّل", "فصل"), 10),
        locus("loc:x2", "src:k1", listOf("كتاب س", "باب الأوّل"), 11),
        locus("loc:x3", "src:k2", listOf("كتاب س", "باب الثاني"), 50),
        locus("loc:x4", "src:k2", listOf("كتاب س", "باب الثاني"), 51),
        locus("loc:x5", "src:k2", listOf("كتاب س", "باب الثاني"), 52),
        claim("claim:x1", listOf("loc:x1", "loc:x2")), claim("claim:x2", listOf("loc:x3", "loc:x4", "loc:x5")),
        claim("claim:x3", listOf("loc:x3", "loc:missing")),
        qawl("qawl:x.one.a", "masala:x.one", listOf("claim:x1")),
        qawl("qawl:x.one.b", "masala:x.one", listOf("claim:x2"), "HARAM"),
        qawl("qawl:x.two.a", "masala:x.two", listOf("claim:x3")),
        qawl("qawl:x.none.a", "masala:x.none", listOf("claim:nowhere")),
    ))

    /** حزمةٌ غيرُ حسابيّة: بابُها مستقلّ، وموضعُها بكتابٍ وحده بلا بابٍ فرعيّ، وموضعٌ بمسارٍ فارغ. */
    private val ibada = pack("ibada", common + listOf(
        """{"entity": "Bab", "id": "bab:y", "name_key": "text:bab.y"}""",
        masala("masala:y.one", "bab:y"),
        locus("loc:y1", "src:k2", listOf("كتاب ص"), 7),
        locus("loc:y2", "src:k2", emptyList(), 8),
        claim("claim:y1", listOf("loc:y1", "loc:y2")),
        qawl("qawl:y.one.a", "masala:y.one", listOf("claim:y1")),
    ))

    private val graph = PackLoader.loadAll(listOf(arith, ibada)).second
    private val tree = BrowseTree.build(graph)

    @Test fun `جذرٌ لكلّ بابٍ بترتيب الرسم، وكلٌّ يرى مسائلَه وحدها`() {
        assertEquals(listOf("bab:x", "bab:y"), tree.babIds)
        assertEquals(setOf("masala:x.one", "masala:x.two", "masala:x.none"), tree.root("bab:x")!!.allMasail().toSet())
        assertEquals(listOf("masala:y.one"), tree.root("bab:y")!!.allMasail())
        assertNull(tree.root("bab:z"))
    }

    @Test fun `الكتابُ ثمّ البابُ من مقاطع المسار، والعمقُ مبتورٌ عند اثنين`() {
        val kitab = tree.node("bab:x", listOf("كتاب س"))!!
        assertEquals(listOf("باب الأوّل", "باب الثاني"), kitab.children.map { it.segment })
        assertNull(tree.node("bab:x", listOf("كتاب س", "باب الأوّل", "فصل")))   // لا عقدةَ ثالثة
        assertEquals(listOf("masala:x.one"), tree.node("bab:x", listOf("كتاب س", "باب الأوّل"))!!.masalaIds)
    }

    @Test fun `المسألةُ تظهر تحت كلّ بابٍ حُكيت فيه، والعدُّ لا يكرّرها`() {
        val second = tree.node("bab:x", listOf("كتاب س", "باب الثاني"))!!
        assertEquals(listOf("masala:x.one", "masala:x.two"), second.masalaIds)
        val kitab = tree.node("bab:x", listOf("كتاب س"))!!
        assertEquals(2, kitab.count)                      // x.one مرّةً واحدة وإن وردت في بابين
        assertEquals(3, tree.root("bab:x")!!.count)       // ومعها التي بلا موضع
    }

    @Test fun `ما لا موضعَ له يبقى في الجذر بلا مسارٍ مخترَع`() {
        assertEquals(listOf("masala:x.none"), tree.root("bab:x")!!.masalaIds)
        assertEquals(emptyList<List<String>>(), tree.pathsOf("masala:x.none"))
        assertEquals(emptyList<List<String>>(), tree.pathsOf("masala:unknown"))
    }

    @Test fun `الموضعُ الرئيسُ أكثرُها مواضعَ، ثمّ الأسبقُ ظهوراً`() {
        assertEquals(listOf(listOf("كتاب س", "باب الثاني"), listOf("كتاب س", "باب الأوّل")), tree.pathsOf("masala:x.one"))
        assertEquals(listOf(listOf("كتاب س", "باب الثاني")), tree.pathsOf("masala:x.two"))
    }

    @Test fun `المصادرُ بترتيب أوّل ظهور وتصعد إلى الكتاب`() {
        assertEquals(listOf("src:k1"), tree.node("bab:x", listOf("كتاب س", "باب الأوّل"))!!.sourceIds)
        assertEquals(listOf("src:k1", "src:k2"), tree.node("bab:x", listOf("كتاب س"))!!.sourceIds)
    }

    @Test fun `مسارٌ بكتابٍ وحده يضع المسألةَ في الكتاب، والمسارُ الفارغُ يُهمَل`() {
        val root = tree.root("bab:y")!!
        assertEquals(emptyList<String>(), root.masalaIds)
        val kitab = tree.node("bab:y", listOf("كتاب ص"))!!
        assertEquals(listOf("masala:y.one"), kitab.masalaIds)
        assertTrue(kitab.children.isEmpty())
        assertEquals(listOf(listOf("كتاب ص")), tree.pathsOf("masala:y.one"))
    }

    @Test fun `حتميّة — البناءُ مرّتين يعطي الشجرةَ نفسَها`() {
        assertEquals(tree.root("bab:x"), BrowseTree.build(graph).root("bab:x"))
        assertEquals(tree.root("bab:y"), BrowseTree.build(PackLoader.loadAll(listOf(arith, ibada)).second).root("bab:y"))
    }

    @Test fun `عمقٌ أكبر يفتح الفصلَ، وعمقٌ أدنى يُرفض`() {
        val deep = BrowseTree.build(graph, depth = 3)
        assertNotNull(deep.node("bab:x", listOf("كتاب س", "باب الأوّل", "فصل")))
        try { BrowseTree.build(graph, depth = 0); error("قُبل عمقٌ صفر") } catch (e: IllegalArgumentException) { assertTrue(e.message!!.contains("عمق")) }
    }

    /** على مثبّتة الواجهة الحقيقيّة: كلُّ مسألةٍ موضوعةٌ تحت كتابها وبابها، والعدُّ يطابق المسائل. */
    @Test fun `مثبّتةُ الواجهة — المسائلُ كلُّها تحت كتابٍ وبابٍ من المصادر`() {
        val g = Graph.fromJsonl(File("../app/src/test/resources/fixtures/faraid_ui.jsonl").readText())
        val t = BrowseTree.build(g)
        val bab = g.of("Bab").single().str("id")
        val root = t.root(bab)!!
        assertEquals(g.of("Masala").size, root.count)
        assertTrue(root.masalaIds.isEmpty())                       // لا مسألةَ بلا موضع
        val kitab = root.children.single()
        assertTrue(kitab.children.size >= 2)                      // بابان فرعيّان على الأقلّ
        for (m in g.of("Masala")) assertEquals(1, t.pathsOf(m.str("id")).size)
        assertEquals(g.of("Masala").map { it.str("id") }.toSet(), root.allMasail().toSet())
    }
}
