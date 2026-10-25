package app.fiqhlab

import app.fiqhlab.engine.Graph
import app.fiqhlab.engine.PackManifest
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * حرّاسٌ خالصة (بلا أندرويد) على سياق نتائج البحث العابر للحزم وعناوين التصفّح (§٣-ز · INV-11):
 * كلُّ نتيجةٍ تُردّ إلى مسألتها وتحمل اسمَ بابها وموضعَها الرئيس، ولا معرّفَ لاتينيّاً في شيءٍ يُعرض.
 */
class BrowseContextTest {
    private val data: Loaded by lazy {
        val manifest = """{"id": "faraid_ui", "version": 1, "engine_min": 1, "dev": true, "sha256": "fixture"}"""
        val graph = javaClass.classLoader!!.getResource("fixtures/faraid_ui.jsonl")!!.readText()
        Loaded(PackManifest.parse(manifest), Graph.fromJsonl(graph))
    }

    private val masala = "masala:faraid.b301.mirath_al_qatil"

    @Test fun `المسألةُ والقولُ والمتغيّرُ تُردّ إلى مسألةٍ واحدة، والمصطلحُ لا`() {
        assertEquals(masala, data.masalaOf(masala))
        assertEquals(masala, data.masalaOf(data.graph.qawlsOf(masala).first()["id"] as String))
        assertEquals(masala, data.masalaOf("var:faraid.b301.qatl_type"))
        assertNull(data.masalaOf("term:faraid.akdariyya"))
        assertNull(data.masalaOf("no-such"))
    }

    @Test fun `سياقُ النتيجة اسمُ الباب ثمّ الموضعُ الرئيس بلغة العرض`() {
        assertEquals("الفرائض · ${bidi("كتاب الفرائض > باب في الحجب")}", resultContext(data, "ar", masala))
        assertEquals("Inheritance · ${bidi("كتاب الفرائض > باب في الحجب")}", resultContext(data, "en", masala))
        assertEquals(resultContext(data, "ar", masala), resultContext(data, "ar", "var:faraid.b301.qatl_type"))
        assertNull(resultContext(data, "ar", "term:faraid.akdariyya"))
    }

    @Test fun `البحثُ يجد المسألةَ من سؤالها ومن اسم متغيّرها ومن المصطلح بلغتيه`() {
        assertTrue(masala in data.search.search("القاتل"))
        assertTrue(data.search.search("نوع القتل").any { data.masalaOf(it) == masala })
        assertTrue("term:faraid.akdariyya" in data.search.search("Akdariyya"))
        assertTrue("term:faraid.akdariyya" in data.search.search("الأكدرية"))
    }

    @Test fun `عناوينُ التصفّح من نصوص الحزمة ومقاطع المسار، لا من المعرّفات`() {
        assertEquals("الفرائض", browseTitle(data, "ar", "bab:faraid", emptyList()))
        assertEquals("Inheritance", browseTitle(data, "en", "bab:faraid", emptyList()))
        assertEquals("باب في الحجب", browseTitle(data, "en", "bab:faraid", listOf("كتاب الفرائض", "باب في الحجب")))
        assertEquals("مسئلة: والوارث ثلاثة", segmentTitle("مسئلة ) ( والوارث ثلاثة"))
        assertEquals("٭٭", segmentTitle("٭٭"))   // ما أفناه التهذيبُ يُعرض كما ورد لا فارغاً
        val root = data.browse.root("bab:faraid")!!
        assertEquals(listOf("كتاب الفرائض"), root.children.map { it.segment })
        assertTrue(sourcesOf(data, root)!!.contains("المغني"))
    }
}
