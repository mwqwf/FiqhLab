package app.fiqhlab.packs.zakat

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** الزروعُ بالسقيين وأوجهها، والركاز، وزكاةُ الفطر. */
class ZuruRikazFitrTest {

    private fun zar(z: Zar, vararg aw: Pair<String, String>) = T.solve(ZakatInput(zuru = listOf(z)), *aw)["ZAR#0"]!!

    @Test fun `العشر ونصفه وثلاثة ارباعه بلا وجه`() {
        for ((p, w) in listOf("1" to "30", "0" to "15", "1/2" to "45/2")) {
            val r = Zakat.solve(ZakatInput(zuru = listOf(Zar(T.k("300"), bilaKulfa = T.k(p)))))["ZAR#0"]!!
            assertEquals(T.wajib(Naw.SAA to w), r.khiyarat)
            assertTrue(r.awjuh.isEmpty())
        }
    }

    @Test fun `السقي المتفاضل`() {
        val z = Zar(T.k("300"), bilaKulfa = T.k("2/3"))
        assertEquals(Hal.KHILAF_MAWQUF, Zakat.solve(ZakatInput(zuru = listOf(z)))["ZAR#0"]!!.hal)
        assertEquals(T.wajib(Naw.SAA to "30"), zar(z, Awjuh.SAQY_MUKHTALAT.key to "AGHLAB").khiyarat)
        assertEquals(T.wajib(Naw.SAA to "25"), zar(z, Awjuh.SAQY_MUKHTALAT.key to "HISAB").khiyarat)
        assertEquals(T.wajib(Naw.SAA to "15"), zar(z.copy(bilaKulfa = T.k("1/3")), Awjuh.SAQY_MUKHTALAT.key to "AGHLAB").khiyarat)
    }

    @Test fun `خمسة اوسق بالكيل والوزن`() {
        assertEquals(Hal.DUNA_NISAB, zar(Zar(T.k("299")), Awjuh.NISAB_ZURU.key to "KHAMSAT_AWSUQ").hal)
        val la = zar(Zar(T.k("299")), Awjuh.NISAB_ZURU.key to "LA_NISAB")
        assertEquals(Hal.WAJIB, la.hal)
        assertNull(la.nisab)
        assertEquals("la_nisab", la.sabab)
        // 612 كغ = 300 صاعٍ بالتقدير الشائع 2.04
        val kg = Zakat.solve(ZakatInput(zuru = listOf(Zar(T.k("612"), Wahda.KG))))["ZAR#0"]!!
        assertEquals(T.wajib(Naw.KG to "306/5"), kg.khiyarat)
        assertEquals(Hal.DUNA_NISAB, zar(Zar(T.k("611.99"), Wahda.KG), Awjuh.NISAB_ZURU.key to "KHAMSAT_AWSUQ").hal)
        // والتقديرُ مدخل: بصاعٍ 2.5 كغ تصير 612 دون النصاب
        val big = Zakat.solve(ZakatInput(zuru = listOf(Zar(T.k("612"), Wahda.KG)), awzan = Awzan(saaKg = T.k("2.5")),),
            Ikhtiyar(awjuh = mapOf(Awjuh.NISAB_ZURU.key to "KHAMSAT_AWSUQ"), allowUnbound = true))["ZAR#0"]!!
        assertEquals(Hal.DUNA_NISAB, big.hal)
    }

    @Test fun `الاجناس لا تستشار الا اذا اختلفت`() {
        assertTrue(Zakat.solve(ZakatInput(zuru = listOf(Zar(T.k("400")))))["ZAR#0"]!!.awjuh.isEmpty())   // قوتٌ مدّخرٌ مكيل
        val fakiha = Zar(T.k("400"), qut = false, yuddakhar = false, yukal = false)
        assertEquals(Hal.LA_ZAKAT, zar(fakiha, Awjuh.AJNAS_ZURU.key to "QUT_MUDDAKHAR").hal)
        assertEquals(Hal.WAJIB, zar(fakiha, Awjuh.AJNAS_ZURU.key to "KULL_KHARIJ").hal)
        val simsim = Zar(T.k("400"), qut = false, yuddakhar = true, yukal = true)
        assertEquals(Hal.WAJIB, zar(simsim, Awjuh.AJNAS_ZURU.key to "MAKIL_MUDDAKHAR").hal)
        assertEquals(Hal.LA_ZAKAT, zar(simsim, Awjuh.AJNAS_ZURU.key to "QUT_MUDDAKHAR").hal)
    }

    @Test fun `الزروع لا حول لها وكل مدخل بصفه`() {
        val r = Zakat.solve(ZakatInput(zuru = listOf(Zar(T.k("300")), Zar(T.k("0")), Zar(T.k("600"), bilaKulfa = T.k("0"))), haulTamm = false))
        assertEquals(listOf("ZAR#0", "ZAR#2"), r.asnaf.map { it.key })
        assertTrue(r.asnaf.all { it.hal == Hal.WAJIB })
    }

    @Test fun `الركاز`() {
        val la = T.solve(ZakatInput(rikaz = T.m("1000")), Awjuh.RIKAZ_NISAB.key to "LA_NISAB")
        assertEquals(T.k("200"), la[Sinf.RIKAZ]!!.qima)
        assertEquals(T.k("200"), la.majmuNaqdan)
        val nisab = T.solveW(ZakatInput(rikaz = T.m("1000"), asar = Asar.of(fidda = T.k("2"))),
            Awjuh.RIKAZ_NISAB.key to "NISAB", Awjuh.NISAB_NAQD.key to "FIDDA")
        assertEquals(Hal.DUNA_NISAB, nisab[Sinf.RIKAZ]!!.hal)                    // 1000 < 1190
        val naqis = T.solveW(ZakatInput(rikaz = T.m("1000")), Awjuh.RIKAZ_NISAB.key to "NISAB", Awjuh.NISAB_NAQD.key to "FIDDA")
        assertEquals(Hal.NAQIS, naqis[Sinf.RIKAZ]!!.hal)
        assertNull(naqis.majmuNaqdan)
    }

    @Test fun `زكاة الفطر`() {
        assertEquals(T.wajib(Naw.SAA to "7"), Zakat.solve(ZakatInput(nufus = 7))[Sinf.FITR]!!.khiyarat)
        assertEquals(Hal.KHILAF_MAWQUF, Zakat.solve(ZakatInput(nufus = 7, fitrBurr = true))[Sinf.FITR]!!.hal)
        assertEquals(T.wajib(Naw.SAA to "7/2"), T.solve(ZakatInput(nufus = 7, fitrBurr = true), Awjuh.FITR_BURR.key to "NISF_SAA")[Sinf.FITR]!!.khiyarat)
        assertEquals(T.wajib(Naw.SAA to "7"), T.solve(ZakatInput(nufus = 7, fitrBurr = true), Awjuh.FITR_BURR.key to "SAA")[Sinf.FITR]!!.khiyarat)
        // الفطرةُ والأنعامُ والزروعُ عينيّةٌ لا تدخل المجموعَ نقداً
        assertNull(Zakat.solve(ZakatInput(nufus = 7)).asnaf.first().qima)
    }
}
