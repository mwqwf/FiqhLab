package app.fiqhlab.packs.zakat

import app.fiqhlab.engine.Graph
import app.fiqhlab.engine.Json
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** الشرحُ بمفاتيح نصوصٍ لا نصوص (INV-11)، وربطُ المحرّك بواجهتي `Evaluator` و`StepSolver`. */
class ExplainPluginTest {

    @Test fun `كل مفتاح يكتبه الشرح معلن في allTextKeys`() = keysCovered()

    @Suppress("UNCHECKED_CAST")
    private fun keysCovered() {
        val keys = ZakatExplain.allTextKeys()
        val seenSabab = mutableSetOf<String>()
        val problems = File(T.root(), "qa/fixtures/zakat_diff/problems.jsonl").readLines().filter { it.isNotBlank() }.take(1500)
            .map { Json.parse(it) as Map<String, Any?> } +
            // والمجموعةُ الذهبيّة بأوجهها: فيها صورٌ نادرةٌ في المولَّد (حصّةُ سهمٍ صفر…)
            File(T.root(), "qa/fixtures/zakat_golden/cases.jsonl").readLines().filter { it.isNotBlank() }.map {
                val c = Json.parse(it) as Map<String, Any?>
                (c["in"] as Map<String, Any?>) + mapOf("madhhab" to c["madhhab"], "awjuh" to c["awjuh"])
            }
        for (p in problems) {
            val input = ZakatData.input(p)
            for (ikh in listOf(Ikhtiyar(), Ikhtiyar(Madhhab.HANAFI), Ikhtiyar(Madhhab.SHAFII, allowUnbound = true),
                Ikhtiyar((p["madhhab"] as String?)?.let { Madhhab.valueOf(it) }, ZakatData.awjuh(p["awjuh"]), true))) {
                val r = Zakat.solve(input, ikh)
                r.asnaf.forEach { if (it.sabab.isNotEmpty()) seenSabab += it.sabab }
                for (x in ZakatExplain.explain(r)) {
                    assertTrue("مفتاح بلا إعلان: ${x.textKey}", x.textKey in keys)
                    x.args.filter { it.startsWith("zakat_") || it.startsWith("madhhab_") }
                        .forEach { assertTrue("وسيط بلا إعلان: $it", it in keys) }
                    assertEquals("لا إحالةَ قبل الربط", null, x.claimRef)
                }
            }
        }
        // كلُّ رمز سببٍ معلنٍ يظهر فعلاً في المسائل المولَّدة (فلا يبقى في القائمة رمزٌ ميّت)
        assertEquals(ZakatExplain.SABAB_CODES.toSet(), seenSabab)
    }

    @Test fun `مفاتيح النصوص لاتينية بلا مسافات ولا نص`() {
        ZakatExplain.allTextKeys().forEach { assertTrue(it, Regex("""[a-z0-9_]+""").matches(it)) }
    }

    @Test fun `الشرح يعلم الخطوة غير المربوطة`() {
        val r = Zakat.solve(ZakatInput(huliyDhahab = listOf(T.gold("100"))), Ikhtiyar(Madhhab.HANAFI, allowUnbound = true))
        val x = ZakatExplain.explain(r)
        assertTrue(x.any { it.textKey == "zakat_step_wajh" && it.wajh == Awjuh.HULIY.key && it.ghayrMarbut })
        assertTrue(x.filter { it.textKey.startsWith("zakat_sabab_") }.all { it.ghayrMarbut })
    }

    private val g = Graph.fromJsonl("")

    @Test fun `المقيم يجيب بحال الصنف`() {
        val f = mapOf(ZakatPlugin.INPUT to ZakatInput(ibil = Anam(30), ghanam = Anam(10)))
        assertEquals("THABIT", ZakatPlugin.evaluate(g, "masala:x", "-", f + (ZakatPlugin.SUBJECT to "IBIL")).hukm)
        assertEquals("MUNTAFI", ZakatPlugin.evaluate(g, "masala:x", "-", f + (ZakatPlugin.SUBJECT to "GHANAM")).hukm)
        assertEquals("MUNTAFI", ZakatPlugin.evaluate(g, "masala:x", "-", f + (ZakatPlugin.SUBJECT to "BAQAR")).hukm)
        val huliy = mapOf(ZakatPlugin.INPUT to mapOf("huliy_dhahab" to listOf(mapOf("w" to "100", "k" to "24"))), ZakatPlugin.SUBJECT to "HULIY_DHAHAB")
        assertEquals("UNKNOWN", ZakatPlugin.evaluate(g, "masala:x", "-", huliy).hukm)
        assertEquals("UNKNOWN", ZakatPlugin.evaluate(g, "masala:x", "-", huliy + (ZakatPlugin.MADHHAB to "SHAFII")).hukm)
        assertEquals("MUNTAFI", ZakatPlugin.evaluate(g, "masala:x", "-",
            huliy + (ZakatPlugin.MADHHAB to "SHAFII") + (ZakatPlugin.ALLOW_UNBOUND to true)).hukm)
    }

    @Test fun `الخطوات رموز وقيم`() {
        val s = ZakatPlugin.steps(g, "masala:x", mapOf(ZakatPlugin.INPUT to ZakatInput(ibil = Anam(200)), ZakatPlugin.MADHHAB to "SHAFII",
            ZakatPlugin.ALLOW_UNBOUND to true))
        assertTrue(s.any { it.code == "zakat:wajh" && it.value == "zakat.ibil_fawq_120=ARBAIN_KHAMSIN" })
        assertTrue(s.any { it.code == "zakat:wajib" && it.value == "IBIL#0=HIQQA:4" })
        assertEquals("zakat:invalid", ZakatPlugin.steps(g, "masala:x", emptyMap()).single().code)
    }

    @Test fun `صف التصدير يقرؤه قارئ JSON`() {
        val r = Zakat.solve(ZakatInput(ibil = Anam(200), naqd = T.m("10.5")), Ikhtiyar(Madhhab.SHAFII, allowUnbound = true))
        val m = Json.parse(ZakatData.row(r)) as Map<*, *>
        assertTrue((m["r"] as Map<*, *>).containsKey("IBIL"))
    }
}
