package app.fiqhlab.packs.zakat

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.util.Locale

/** العملاتُ الحاليّة كلُّها، والتحويلُ بأسعار المستخدم بلا تخمين، والتقريبُ للعرض وحده بلا تراكم. */
class UmlatTest {
    private val hisab = Awjuh.WAQAS_NAQD.key to "HISAB"
    private val nn = Awjuh.NISAB_NAQD.key to "DHAHAB"

    @Test fun `قائمة ISO 4217 من المنصة بخاناتها`() {
        val all = Umlat.all()
        assertTrue("القائمة قصيرة: ${all.size}", all.size >= 150)
        val d = all.associate { it.code to it.digits }
        for (c in listOf("KWD", "BHD", "OMR", "JOD", "LYD", "TND", "IQD")) assertEquals(c, 3, d[c])
        assertEquals(0, d["JPY"])
        for (c in listOf("USD", "EUR", "SAR", "EGP", "GBP", "AED")) assertEquals(c, 2, d[c])
        assertEquals(-1, d["XXX"])
        assertTrue(Umlat.all().first { it.code == "SAR" }.name(Locale.ENGLISH).isNotBlank())
    }

    @Test fun `التقريب نصف فاكثر يرفع وبخانات العملة`() {
        assertEquals("308.642", Taqrib.round(T.k("308.64195"), 3))
        assertEquals("0.01", Taqrib.round(T.k("0.005"), 2))
        assertEquals("0.00", Taqrib.round(T.k("0.0049999"), 2))
        assertEquals("30864", Taqrib.round(T.k("30864.175"), 0))
        assertEquals("30865", Taqrib.round(T.k("30864.5"), 0))
        assertEquals("1.000", Taqrib.round(T.k("0.9995"), 3))
        assertEquals("0.333", Taqrib.round(Kasr.of(1, 3), 3))
        assertNull(Taqrib.forUmla(T.k("1"), "XXX"))
    }

    @Test fun `لا يتراكم خطأ التقريب بين الاصناف`() {
        // ثلاثةُ أصنافٍ كلٌّ واجبُه نصفُ سنت: كلٌّ يُعرض 0.01، والمجموعُ الدقيق 0.015 يُعرض 0.02 لا 0.03
        val r = T.solveW(ZakatInput(umla = "USD", naqd = T.m("0.2"), crypto = listOf(Haqiba(Mablagh(T.k("0.2")))),
            ashum = listOf(Haqiba(Mablagh(T.k("0.2")))), asar = Asar.of(dhahab = T.k("0.007"))),
            nn, hisab, Awjuh.CRYPTO.key to "NAQD", Awjuh.ASHUM.key to "URUD")
        assertEquals(listOf("0.01", "0.01", "0.01"), r.asnaf.map { it.qimaMuqarraba })
        assertEquals(T.k("0.015"), r.majmuNaqdan)
        assertEquals("0.02", r.majmuMuqarrab)
        // وعلى المسائل المولَّدة: المجموعُ المقرَّب = تقريبُ المجموع الدقيق دائماً، والدقيقُ = مجموعُ الدقائق
        val probs = java.io.File(T.root(), "qa/fixtures/zakat_diff/problems.jsonl").readLines().filter { it.isNotBlank() }
        var checked = 0
        for (line in probs) {
            @Suppress("UNCHECKED_CAST")
            val p = app.fiqhlab.engine.Json.parse(line) as Map<String, Any?>
            val res = Zakat.solve(ZakatData.input(p), Ikhtiyar(null, ZakatData.awjuh(p["awjuh"]) + T.AWZAN.toMap() +
                mapOf(Awjuh.NISAB_NAQD.key to "ANFA", Awjuh.WAQAS_NAQD.key to "HISAB"), true))
            val t = res.majmuNaqdan ?: continue
            assertEquals(Taqrib.forUmla(t, res.umla), res.majmuMuqarrab)
            assertEquals(t, res.asnaf.filter { it.sinf in NAQDI && it.hal == Hal.WAJIB }.map { it.qima!! }.sumKasr())
            checked++
        }
        assertTrue("مسائلُ قليلةٌ بمجموع: $checked", checked >= 300)
    }

    @Test fun `ثلاث عملات باسعار صرف المستخدم`() {
        val inp = ZakatInput(umla = "SAR", sarf = mapOf("USD" to T.k("3.75"), "EUR" to T.k("4.0625")),
            naqd = T.m("5000", "USD") + T.m("3000", "EUR") + T.m("4000"), asar = Asar.of(dhahab = T.k("300")))
        val r = T.solveW(inp, nn, hisab)
        assertEquals(listOf("69875/2", "25500"), r[Sinf.NAQD]!!.sababArgs)        // 18750 + 12187.5 + 4000
        assertEquals("873.44", r.majmuMuqarrab)
        // سعرُ الذهب بعملةٍ أخرى يُحوَّل كذلك
        val usdGold = T.solveW(inp.copy(asar = Asar(Mablagh(T.k("80"), "USD"))), nn, hisab)
        assertEquals(listOf("69875/2", "25500"), usdGold[Sinf.NAQD]!!.sababArgs)
    }

    @Test fun `نقص سعر الصرف يرفض بمفتاحه ولا يخمن`() {
        val inp = ZakatInput(umla = "SAR", sarf = mapOf("USD" to T.k("3.75")),
            naqd = T.m("5000", "USD") + T.m("3000", "EUR"), rikaz = T.m("100", "GBP"), ibil = Anam(5))
        val r = T.solveW(inp, nn, hisab, Awjuh.RIKAZ_NISAB.key to "LA_NISAB")
        assertEquals(Hal.NAQIS, r[Sinf.NAQD]!!.hal)
        assertEquals(setOf("sarf.EUR", "sarf.GBP"), r[Sinf.NAQD]!!.missing)
        assertEquals(Hal.NAQIS, r[Sinf.RIKAZ]!!.hal)
        assertEquals(Hal.WAJIB, r[Sinf.IBIL]!!.hal)                               // الأنعامُ لا تتأثّر
        assertNull(r.majmuNaqdan)
        assertTrue(ZakatExplain.explain(r).any { it.textKey == "zakat_step_naqis_sarf" && it.args == listOf("EUR") })
        // ومبلغٌ صفريٌّ بعملةٍ بلا سعر لا يطلب سعراً
        val zero = T.solveW(inp.copy(naqd = T.m("5000", "USD") + T.m("0", "EUR"), rikaz = emptyList()), nn, hisab)
        assertTrue(zero[Sinf.NAQD]!!.missing.none { it.startsWith("sarf.") })        // وما نقص هنا سعرُ الذهب وحده
    }

    @Test fun `الدينار الكويتي والين`() {
        val kwd = T.solveW(ZakatInput(umla = "KWD", naqd = T.m("12345.678"), asar = Asar.of(dhahab = T.k("18"))), nn, hisab)
        assertEquals("308.642", kwd.majmuMuqarrab)
        assertEquals(T.k("308.64195"), kwd.majmuNaqdan)                           // الدقيقُ محفوظٌ معه
        val jpy = T.solveW(ZakatInput(umla = "JPY", naqd = T.m("1234567"), asar = Asar.of(dhahab = T.k("9000"))), nn, hisab)
        assertEquals("30864", jpy.majmuMuqarrab)
    }
}
