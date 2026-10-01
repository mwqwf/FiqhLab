package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * حرّاس على ثلاث علل كشفتها مراجعةٌ نقدية مستقلّة (D-036)، وكلّها من جنسٍ واحد:
 * **حكمٌ جازمٌ يصدر حيث يجب أن يُعلن الجهل، أو حزمةٌ تُقبل حيث يجب أن تُرفض.**
 */
class EngineFixesTest {

    private fun table(vararg rows: Pair<String, String>) = DecisionTable(
        "masala:m", "scope",
        rows.mapIndexed { i, (expr, then) -> Row(Expr.parse(expr), then, "qawl:q$i") },
    )

    @Test fun `واقعةٌ حاضرةٌ قيمتها فارغة تجعل الحكم مجهولاً ولا يتجاوزها صفٌّ صادق`() {
        val t = table(
            """{"var":"var:x","op":"eq","value":true}""" to "WAJIB",
            """{"const":true}""" to "JAIZ",
        )
        val v = TableEvaluator.evaluate(t, mapOf("var:x" to null))
        assertEquals("الصفّ المجهول لا يُتجاوز بالسكوت (INV-06)", Verdict.UNKNOWN, v.hukm)
        assertTrue("المتغيّر الفارغ يُسمّى في الناقص", "var:x" in v.missing)
        // والغائب كالفارغ
        assertEquals(Verdict.UNKNOWN, TableEvaluator.evaluate(t, emptyMap()).hukm)
        // وبواقعةٍ معلومة يُحكم
        assertEquals("WAJIB", TableEvaluator.evaluate(t, mapOf("var:x" to true)).hukm)
        assertEquals("JAIZ", TableEvaluator.evaluate(t, mapOf("var:x" to false)).hukm)
    }

    // ── تحديث الحزم: هويّةٌ مختلفة أو رسمٌ مثبَّتٌ فاسد ──
    private class MemStore : PackStore {
        val files = LinkedHashMap<String, ByteArray>()
        override fun read(name: String) = files[name]
        override fun write(name: String, bytes: ByteArray) { files[name] = bytes }
        override fun delete(name: String) { files.remove(name) }
    }

    private fun pack(id: String, version: Int, body: String): MutableMap<String, ByteArray> {
        val data = body.encodeToByteArray()
        val manifest = """{"id":"$id","version":$version,"engine_min":${EngineInfo.SCHEMA_VERSION},"dev":true,
            "sha256":"${Sha256.hex(data)}","chunks":[{"path":"g.000","sha256":"${Sha256.hex(data)}"}]}"""
        return mutableMapOf(PackUpdater.MANIFEST to manifest.encodeToByteArray(), "g.000" to data)
    }

    private fun fetcher(files: Map<String, ByteArray>) = PackFetcher { files[it] }

    private val line = """{"entity":"Masala","id":"masala:m","bab_id":"bab:b","name_key":"text:m","variables":[]}""" + "\n"

    @Test fun `حزمةٌ بهويّةٍ أخرى تُرفض ولا تستبدل المثبّتة`() {
        val store = MemStore()
        PackUpdater.update(store, fetcher(pack("faraid", 1, line)))
        val r = PackUpdater.update(store, fetcher(pack("salah", 2, line + line)))
        assertEquals(UpdateResult.Outcome.REJECTED, r.outcome)
        assertTrue(r.reason!!.contains("هويّة"))
        assertEquals("faraid", PackIndex.parse(store.read(PackUpdater.MANIFEST)!!.decodeToString()).manifest.id)
    }

    @Test fun `رسمٌ مثبَّتٌ فاسد يُعاد تركيبه ولا يُقال محدَّث`() {
        val store = MemStore()
        PackUpdater.update(store, fetcher(pack("faraid", 1, line)))
        store.write(PackUpdater.GRAPH, "مفسود".encodeToByteArray())          // فسادٌ على القرص
        val r = PackUpdater.update(store, fetcher(pack("faraid", 1, line)))  // النسخة نفسها
        assertEquals(UpdateResult.Outcome.UPDATED, r.outcome)
        assertEquals("أُعيد التركيب من القطعة المحليّة بلا تنزيل", 1, r.reusedChunks)
        assertEquals(line, store.read(PackUpdater.GRAPH)!!.decodeToString())
    }

    // ── JSON: ما ليس JSON لا يُكتب، وما ليس JSON لا يُقرأ بخطأٍ غامض ──
    @Test fun `عددٌ لا نهائي أو ليس عدداً لا يُكتب`() {
        for (bad in listOf(Double.NaN, Double.POSITIVE_INFINITY, Double.NEGATIVE_INFINITY)) {
            var threw = false
            try { Json.write(mapOf("x" to bad)) } catch (e: IllegalArgumentException) { threw = true }
            assertTrue("كُتب $bad في JSON", threw)
        }
        assertEquals("""{"x":1.5}""", Json.write(mapOf("x" to 1.5)))
    }

    @Test fun `مدخلٌ مبتور أو هروبٌ فاسد يُعطي خطأ JSON مفهوماً`() {
        for (bad in listOf("[", "{", """["\u12"]""", """["\u-12f"]""", "[1-2]", "[1.2.3]")) {
            var ok = false
            try { Json.parse(bad) } catch (e: IllegalArgumentException) { ok = true }
            assertTrue("لم يُرفض: $bad", ok)
        }
        assertEquals(listOf("ن"), Json.parse("""["ن"]"""))
    }

    @Test fun `صعوبة البداية في FSRS مطابقةٌ للنسخة 4_5`() {
        // D0(4) = 1 بعد القصّ، وD0(1) = w4؛ وكانت الصيغة الخطّية تعطي 3.93 و7.62
        val easy = Fsrs.review(Card(), 4, today = 0)
        val again = Fsrs.review(Card(), 1, today = 0)
        assertEquals(1.0, easy.difficulty, 1e-9)
        assertEquals(5.1618, again.difficulty, 1e-4)
        assertTrue(easy.due > 0)
    }

    @Test fun `ماذا لو لا تُولَّد بجوابٍ مجهول`() {
        val g = Graph.fromJsonl(
            """{"entity":"Masala","id":"masala:m","bab_id":"bab:b","name_key":"text:m","variables":["var:a"]}""" + "\n" +
                """{"entity":"Variable","id":"var:a","name_key":"text:a","type":"bool"}""" + "\n" +
                """{"entity":"DecisionTable","masala_id":"masala:m","source_scope":"maliki","rows":[{"when":{"var":"var:a","op":"eq","value":true},"then":"WAJIB","qawl_id":"qawl:q"}]}""" + "\n" +
                """{"entity":"Qawl","id":"qawl:q","masala_id":"masala:m","madhhab":"maliki","ruling":{"hukm":"WAJIB"}}""" + "\n",
        )
        // تغيير a إلى false يسقط الحكم إلى مجهول (لا صفَّ يغطّيه) فلا يصلح تمريناً
        assertNull(ExerciseGen(g, Evaluators(), seed = 1).whatIf("masala:m", "maliki"))
    }

    @Test fun `سؤالُ النسبة لا يجمع قائلَين مختلفَين تحت مذهبٍ واحد`() {
        // الجمهور وابن مسعود كلاهما `other` وحكماهما متناقضان؛ والحنفيّةُ قولٌ واحدٌ فيبقى خيارُها باسمها
        val g = Graph.fromJsonl(
            """{"entity":"Masala","id":"masala:m","bab_id":"bab:b","name_key":"text:m","variables":[]}""" + "\n" +
                """{"entity":"Qawl","id":"qawl:o1","masala_id":"masala:m","madhhab":"other","ruling":{"hukm":"THABIT"}}""" + "\n" +
                """{"entity":"Qawl","id":"qawl:o2","masala_id":"masala:m","madhhab":"other","ruling":{"hukm":"MUNTAFI"}}""" + "\n" +
                """{"entity":"Qawl","id":"qawl:h","masala_id":"masala:m","madhhab":"hanafi","ruling":{"hukm":"THABIT"}}""" + "\n",
        )
        for (seed in 1..6) {
            val ex = ExerciseGen(g, Evaluators(), seed).attribution("masala:m")!!
            val refs = ex.options.map { it.ref }.toSet()
            assertEquals(setOf("qawl:o1", "qawl:o2", "hanafi"), refs)
            val right = (ex.correct as Answer.Choice).refs
            if (ex.focus["hukm"] == "THABIT") assertEquals(setOf("qawl:o1", "hanafi"), right)
            else assertEquals(setOf("qawl:o2"), right)
        }
    }
}
