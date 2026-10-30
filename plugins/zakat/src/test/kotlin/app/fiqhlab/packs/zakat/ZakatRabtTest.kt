package app.fiqhlab.packs.zakat

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * جسرُ الأوجه (D-226): ما ربطه الجسرُ بقيمة المحرّك نفسها يُعرض بلا `allowUnbound` ويحيل إلى قوله،
 * وما سواه يبقى «غيرَ مربوط». والجسرُ الحقيقيُّ المشحونُ في الحزمة هو نفسُه في `claims/` ويطابق المحرّك.
 */
class ZakatRabtTest {

    private fun line(key: String, m: String, value: String, qawl: String = "qawl:zakat.b229zakat.huli.$m") =
        """{"entity":"KhilafLink","code":"$key","kind":"khilaf","madhahib":["hanafi","maliki","shafii","hanbali"],""" +
            """"links":{"$m":[{"masala_id":"masala:zakat.b229zakat.huli","qawl_id":"$qawl","value":"$value","why":"نصّ"}]},""" +
            """"unlinked":{},"candidates":[]}"""

    private val gold = ZakatInput(huliyDhahab = listOf(T.gold("100")))

    @Test fun `ما ربطه الجسر بقيمة المذهب يعرض بلا اذن ويحيل الى قوله`() {
        val rabt = ZakatRabt.parse(line("zakat.huliy", "shafii", "LA_TAJIB"))
        assertEquals(1, rabt.boundPairs())
        val s = Zakat.solve(gold, Ikhtiyar(Madhhab.SHAFII, rabt = rabt))[Sinf.HULIY_DHAHAB]!!
        assertEquals(Hal.LA_ZAKAT, s.hal)
        val use = s.awjuh.single()
        assertTrue(use.bound)
        assertEquals("qawl:zakat.b229zakat.huli.shafii", use.ref!!.qawlId)
        val sharh = ZakatExplain.explain(Zakat.solve(gold, Ikhtiyar(Madhhab.SHAFII, rabt = rabt)))
            .first { it.textKey == "zakat_step_wajh" }
        assertEquals(false, sharh.ghayrMarbut)
        assertEquals("qawl:zakat.b229zakat.huli.shafii", sharh.claimRef)
    }

    @Test fun `ربط مذهب لا يربط غيره ولا قيمة يخالفها المحرك`() {
        val rabt = ZakatRabt.parse(line("zakat.huliy", "shafii", "LA_TAJIB"))
        assertEquals(Hal.GHAYR_MARBUT, Zakat.solve(gold, Ikhtiyar(Madhhab.MALIKI, rabt = rabt))[Sinf.HULIY_DHAHAB]!!.hal)
        // قيمةٌ في الجسر غيرُ قيمة المحرّك لذلك المذهب لا تربط شيئاً
        val wrong = ZakatRabt.parse(line("zakat.huliy", "shafii", "TAJIB"))
        assertEquals(0, wrong.boundPairs())
        assertEquals(Hal.GHAYR_MARBUT, Zakat.solve(gold, Ikhtiyar(Madhhab.SHAFII, rabt = wrong))[Sinf.HULIY_DHAHAB]!!.hal)
    }

    @Test fun `القيمة الصريحة مربوطة ان شهد الجسر انها قول مذهب`() {
        val rabt = ZakatRabt.parse(line("zakat.huliy", "hanafi", "TAJIB"))
        val ikh = Ikhtiyar(awjuh = mapOf(Awjuh.HULIY.key to "TAJIB") + T.AWZAN.toMap(), rabt = rabt)
        val s = Zakat.solve(gold, ikh)[Sinf.HULIY_DHAHAB]!!
        // الحليُّ مربوط، ووزنُ المثقال (تقديرٌ معاصرٌ غيرُ مربوط) يحجب العرضَ — الربطُ لكلّ وجهٍ استُعمل
        assertEquals(Hal.GHAYR_MARBUT, s.hal)
        assertEquals(Awjuh.MITHQAL_GRAMS.key, s.mawqufBi)
        val dev = Zakat.solve(gold, ikh.copy(allowUnbound = true))[Sinf.HULIY_DHAHAB]!!
        assertTrue(dev.awjuh.first { it.key == Awjuh.HULIY.key }.bound)
        assertTrue(!dev.awjuh.first { it.key == Awjuh.MITHQAL_GRAMS.key }.bound)
    }

    @Test fun `الجسر عبر وقائع الاضافة نصا`() {
        val facts = mapOf(ZakatPlugin.MADHHAB to "SHAFII", ZakatPlugin.RABT to line("zakat.huliy", "shafii", "LA_TAJIB"))
        assertEquals(1, ZakatPlugin.ikhtiyarOf(facts).rabt.boundPairs())
        assertEquals(0, ZakatPlugin.ikhtiyarOf(mapOf()).rabt.boundPairs())
    }

    @Test fun `الجسر المشحون هو جسر الدعاوى ومفاتيحه مفاتيح المحرك`() {
        val claims = File(T.root(), "claims/zakat/khilaf_map.jsonl").readText()
        assertEquals(claims, File(T.root(), "packs/zakat/khilaf_map.jsonl").readText())
        val keys = Regex(""""code": "([^"]+)"""").findAll(claims).map { it.groupValues[1] }.toSet()
        assertEquals(Awjuh.ALL.map { it.key }.toSet(), keys)
        val rabt = ZakatRabt.parse(claims)
        // كلُّ ربطٍ فيه بقيمة المحرّك نفسها (يحرسه المصنع، ويُعاد هنا من جهة المحرّك)
        val pairs = claims.lines().filter { it.isNotBlank() }.sumOf { l ->
            @Suppress("UNCHECKED_CAST")
            val links = (app.fiqhlab.engine.Json.parse(l) as Map<String, Any?>)["links"] as Map<String, List<*>>
            links.count { it.value.isNotEmpty() }
        }
        assertEquals(pairs, rabt.boundPairs())
        assertNull(rabt.ref("zakat.mithqal_grams", Madhhab.HANAFI, "G4_25"))
    }
}
