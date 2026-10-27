package app.fiqhlab.packs.zakat

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** وعاءُ الأثمان: النقد والعروض والذهب والفضّة والحليّ، بالنصاب والضمّ والدين والأخماس والنقاوة والأسعار. */
class AthmanTest {
    private val gold = Asar.of(dhahab = T.k("100"))
    private val both = Asar.of(dhahab = T.k("100"), fidda = T.k("2"))
    private val hisab = Awjuh.WAQAS_NAQD.key to "HISAB"

    @Test fun `الذهب عند النصاب وتحته بحبة`() {
        val at = T.solveW(ZakatInput(dhahab = listOf(T.gold("85"))))[Sinf.DHAHAB]!!
        assertEquals(Hal.WAJIB, at.hal)
        assertEquals(true, at.nisab)
        assertEquals(listOf("85", "85"), at.sababArgs)
        assertEquals(T.wajib(Naw.DHAHAB_GHRAM to "17/8"), at.khiyarat)
        assertNull("بلا سعرٍ لا قيمة", at.qima)
        assertEquals(setOf("asar.dhahab"), at.missing)
        val below = T.solveW(ZakatInput(dhahab = listOf(T.gold("85").copy(wazn = T.k("85") - T.k("17/288")))))[Sinf.DHAHAB]!!
        assertEquals(Hal.DUNA_NISAB, below.hal)
        assertEquals("wazn", below.sabab)
    }

    @Test fun `وزن المثقال والدرهم وجهان لا ثوابت`() {
        val r = Zakat.solve(ZakatInput(dhahab = listOf(T.gold("85")), fidda = listOf(T.silver("600"))))
        assertEquals(Hal.KHILAF_MAWQUF, r[Sinf.DHAHAB]!!.hal)
        assertEquals(Awjuh.DAMM.key, r[Sinf.DHAHAB]!!.mawqufBi)          // الضمّ يُستشار قبل الأنصبة
        val one = Zakat.solve(ZakatInput(dhahab = listOf(T.gold("85"))))[Sinf.DHAHAB]!!
        assertEquals(Awjuh.MITHQAL_GRAMS.key, one.mawqufBi)
        for ((v, hal) in listOf("G4_25" to Hal.WAJIB, "G4_24" to Hal.WAJIB, "G4_374" to Hal.DUNA_NISAB)) {
            assertEquals(v, hal, T.solve(ZakatInput(dhahab = listOf(T.gold("85"))), Awjuh.MITHQAL_GRAMS.key to v, hisab)[Sinf.DHAHAB]!!.hal)
        }
        // الدرهمُ بسبعة أعشار المثقال المختار: 4.24 × 0.7 × 200 = 593.6
        val s = T.solve(ZakatInput(fidda = listOf(T.silver("593.6"))), Awjuh.MITHQAL_GRAMS.key to "G4_24",
            Awjuh.DIRHAM_GRAMS.key to "SABAAT_ASHAR_MITHQAL")[Sinf.FIDDA]!!
        assertEquals(listOf("2968/5", "2968/5"), s.sababArgs)
        assertEquals(Hal.WAJIB, s.hal)
    }

    @Test fun `الاوزان بالاونصة والتولة والكيلو والمثقال والمحتوى الخالص`() {
        val oz = T.solveW(ZakatInput(dhahab = listOf(T.gold("4", 21, WahdaWazn.OUNCE_TROY))), Awjuh.MAGHSHUSH.key to "KHALIS", hisab)[Sinf.DHAHAB]!!
        assertEquals(T.k("31.1034768") * 4 * Kasr.of(21, 24), T.k(oz.sababArgs[0]))
        val kg = T.solveW(ZakatInput(fidda = listOf(T.silver("0.7", 925, WahdaWazn.KG))), Awjuh.MAGHSHUSH.key to "KHALIS", hisab)[Sinf.FIDDA]!!
        assertEquals(T.wajib(Naw.FIDDA_GHRAM to "259/16"), kg.khiyarat)                 // 647.5 / 40
        val tola = T.solveW(ZakatInput(dhahab = listOf(T.gold("7.3", 24, WahdaWazn.TOLA))), hisab)[Sinf.DHAHAB]!!
        assertEquals(T.k("7.3") * T.k("11.6638038"), T.k(tola.sababArgs[0]))
        // عشرون مثقالاً نصابٌ تامٌّ أيّاً كان وزنُ المثقال بالغرام
        for (v in Awjuh.MITHQAL_GRAMS.values) {
            val r = T.solve(ZakatInput(dhahab = listOf(T.gold("20", 24, WahdaWazn.MITHQAL))), Awjuh.MITHQAL_GRAMS.key to v)[Sinf.DHAHAB]!!
            assertEquals(v, Hal.WAJIB, r.hal)
            assertTrue(r.awjuh.none { it.key == Awjuh.WAQAS_NAQD.key })                  // مقدارٌ واحدٌ تامّ
        }
        // النقاوةُ بالألف وبقيراطٍ كسريّ
        val pm = T.solveW(ZakatInput(dhahab = listOf(Qita(T.k("100"), Naqawa.permille(916)))), Awjuh.MAGHSHUSH.key to "KHALIS", hisab)[Sinf.DHAHAB]!!
        assertEquals(T.k("91.6"), T.k(pm.sababArgs[0]))
        val half = T.solveW(ZakatInput(dhahab = listOf(Qita(T.k("100"), Naqawa.qirat(T.k("22.5"))))), Awjuh.MAGHSHUSH.key to "KHALIS", hisab)[Sinf.DHAHAB]!!
        assertEquals(T.k("93.75"), T.k(half.sababArgs[0]))
    }

    @Test fun `النقد وحده يحتاج نصاب النقد وسعره`() {
        val inp = ZakatInput(naqd = T.m("10000"))
        assertEquals(Hal.KHILAF_MAWQUF, Zakat.solve(inp)[Sinf.NAQD]!!.hal)
        val naqis = T.solveW(inp, Awjuh.NISAB_NAQD.key to "ANFA")[Sinf.NAQD]!!
        assertEquals(Hal.NAQIS, naqis.hal)
        assertEquals(setOf("asar.dhahab", "asar.fidda"), naqis.missing)
        val r = T.solveW(inp.copy(asar = both), Awjuh.NISAB_NAQD.key to "ANFA", hisab)
        assertEquals(Hal.WAJIB, r[Sinf.NAQD]!!.hal)
        assertEquals(listOf("10000", "1190"), r[Sinf.NAQD]!!.sababArgs)          // الأنفعُ نصابُ الفضّة هنا
        assertEquals(T.k("250"), r.majmuNaqdan)
    }

    @Test fun `الضم بثلاثة اوجه`() {
        val inp = ZakatInput(dhahab = listOf(T.gold("50")), fidda = listOf(T.silver("300")), asar = both)
        val la = T.solveW(inp, Awjuh.DAMM.key to "LA_DAMM")
        assertEquals(Hal.DUNA_NISAB, la[Sinf.DHAHAB]!!.hal)
        assertEquals(Hal.DUNA_NISAB, la[Sinf.FIDDA]!!.hal)
        assertEquals(T.k("0"), la.majmuNaqdan)
        val ajza = T.solveW(inp, Awjuh.DAMM.key to "DAMM_BIL_AJZA", hisab)
        assertEquals(listOf("130/119"), ajza[Sinf.DHAHAB]!!.sababArgs)
        assertEquals(T.k("140"), ajza.majmuNaqdan)                       // 50/40×100 + 300/40×2
        val qima = T.solveW(inp, Awjuh.DAMM.key to "DAMM_BIL_QIMA", Awjuh.NISAB_NAQD.key to "DHAHAB", hisab)
        assertEquals(listOf("5600", "8500"), qima[Sinf.DHAHAB]!!.sababArgs)
        assertEquals(Hal.DUNA_NISAB, qima[Sinf.FIDDA]!!.hal)               // 5600 دون نصاب الذهب قيمةً
    }

    @Test fun `الحلي يكمل جنسه ويفصل في النتيجة`() {
        val inp = ZakatInput(dhahab = listOf(T.gold("50")), huliyDhahab = listOf(T.gold("40")))
        assertEquals(Hal.KHILAF_MAWQUF, Zakat.solve(inp)[Sinf.DHAHAB]!!.hal)          // الوعاءُ كلُّه موقوفٌ على الحليّ
        val la = T.solveW(inp, Awjuh.HULIY.key to "LA_TAJIB")
        assertEquals(Hal.LA_ZAKAT, la[Sinf.HULIY_DHAHAB]!!.hal)
        assertEquals(Hal.DUNA_NISAB, la[Sinf.DHAHAB]!!.hal)
        val taj = T.solveW(inp, Awjuh.HULIY.key to "TAJIB", hisab)
        assertEquals(T.wajib(Naw.DHAHAB_GHRAM to "1"), taj[Sinf.HULIY_DHAHAB]!!.khiyarat)
        assertEquals(T.wajib(Naw.DHAHAB_GHRAM to "5/4"), taj[Sinf.DHAHAB]!!.khiyarat)
    }

    @Test fun `النقاوة والمغشوش`() {
        val inp = ZakatInput(dhahab = listOf(T.gold("100", 18)), asar = gold)
        val khalis = T.solveW(inp, Awjuh.MAGHSHUSH.key to "KHALIS")[Sinf.DHAHAB]!!
        assertEquals(Hal.DUNA_NISAB, khalis.hal)                           // 75 غراماً خالصاً
        val ghalib = T.solveW(inp, Awjuh.MAGHSHUSH.key to "GHALIB", hisab)[Sinf.DHAHAB]!!
        assertEquals(T.wajib(Naw.DHAHAB_GHRAM to "5/2"), ghalib.khiyarat)
        assertEquals(T.k("375/2"), ghalib.qima)                            // القيمةُ على الخالص: 75/40×100
        // نقاوةٌ نصفٌ فما دون: الخالصُ وحده بالوجهين، فلا يُستشار المغشوش — ويبقى الوقصُ (100 من 85)
        val low = T.solve(ZakatInput(dhahab = listOf(T.gold("200", 12))), *T.AWZAN)[Sinf.DHAHAB]!!
        assertEquals(Hal.KHILAF_MAWQUF, low.hal)
        assertEquals(Awjuh.WAQAS_NAQD.key, low.mawqufBi)
        assertTrue(low.awjuh.none { it.key == Awjuh.MAGHSHUSH.key })
    }

    @Test fun `الدين الحال يخصم بالترتيب`() {
        val inp = ZakatInput(naqd = T.m("10000"), daynAlayh = T.m("2000"), asar = gold)
        val nn = Awjuh.NISAB_NAQD.key to "DHAHAB"
        assertEquals(Hal.DUNA_NISAB, T.solveW(inp, Awjuh.DAYN_YAMNA.key to "YAMNA_FI_AL_ATHMAN", nn)[Sinf.NAQD]!!.hal)
        assertEquals(Hal.WAJIB, T.solveW(inp, Awjuh.DAYN_YAMNA.key to "LA_YAMNA", nn, hisab)[Sinf.NAQD]!!.hal)
        // دينٌ يستغرق النقدَ ثمّ يُخصم من الذهب بقيمته
        val both2 = ZakatInput(naqd = T.m("1000"), dhahab = listOf(T.gold("100")), daynAlayh = T.m("2000"), asar = gold)
        val r = T.solveW(both2, Awjuh.DAYN_YAMNA.key to "YAMNA_FI_AL_ATHMAN", hisab)
        assertEquals(Hal.LA_ZAKAT, r[Sinf.NAQD]!!.hal)
        assertEquals("dayn_istighraq", r[Sinf.NAQD]!!.sabab)
        assertEquals(Hal.WAJIB, r[Sinf.DHAHAB]!!.hal)                      // بقي 90 غراماً
        assertEquals(T.wajib(Naw.DHAHAB_GHRAM to "9/4"), r[Sinf.DHAHAB]!!.khiyarat)
        assertEquals(T.k("225"), r.majmuNaqdan)
        // والخصمُ من المعدن بلا سعرٍ ناقص
        val noPrice = T.solveW(both2.copy(asar = Asar()), Awjuh.DAYN_YAMNA.key to "YAMNA_FI_AL_ATHMAN")
        assertEquals(Hal.NAQIS, noPrice[Sinf.DHAHAB]!!.hal)
        assertNull(noPrice.majmuNaqdan)
    }

    @Test fun `الديون المرجوة وغير المرجوة`() {
        val inp = ZakatInput(daynMarju = T.m("9000"), asar = gold)
        val qabd = T.solveW(inp, Awjuh.DAYN_MARJU.key to "INDA_AL_QABD")[Sinf.NAQD]!!
        assertEquals(Hal.LA_ZAKAT, qabd.hal)
        assertEquals("dayn_kharij", qabd.sabab)
        val an = T.solveW(inp, Awjuh.DAYN_MARJU.key to "YUZAKKA_AL_AN", Awjuh.NISAB_NAQD.key to "DHAHAB", hisab)[Sinf.NAQD]!!
        assertEquals(T.wajib(Naw.NAQD to "225"), an.khiyarat)
        val ghayr = T.solveW(ZakatInput(naqd = T.m("9000"), daynGhayrMarju = T.m("1000"), asar = gold),
            Awjuh.DAYN_GHAYR_MARJU.key to "LA_ZAKAT", Awjuh.NISAB_NAQD.key to "DHAHAB", hisab)[Sinf.NAQD]!!
        assertEquals(T.wajib(Naw.NAQD to "225"), ghayr.khiyarat)
    }

    @Test fun `الاخماس`() {
        val inp = ZakatInput(fidda = listOf(T.silver("700")))
        assertEquals(T.wajib(Naw.FIDDA_GHRAM to "119/8"), T.solveW(inp, Awjuh.WAQAS_NAQD.key to "AKHMAS")[Sinf.FIDDA]!!.khiyarat)
        assertEquals(T.wajib(Naw.FIDDA_GHRAM to "35/2"), T.solveW(inp, hisab)[Sinf.FIDDA]!!.khiyarat)
        // 714 = 595 × 6/5: خمسُ النصاب تامّ فلا يُستشار الوجه
        val exact = T.solveW(ZakatInput(fidda = listOf(T.silver("714"))))[Sinf.FIDDA]!!
        assertEquals(Hal.WAJIB, exact.hal)
        assertTrue(exact.awjuh.none { it.key == Awjuh.WAQAS_NAQD.key })
    }

    @Test fun `العملات المشفرة والاسهم`() {
        val c = ZakatInput(crypto = listOf(Haqiba(Mablagh(T.k("20000")), lilTijara = false), Haqiba(Mablagh(T.k("20000")), lilTijara = true)),
            asar = gold)
        assertEquals(Hal.KHILAF_MAWQUF, Zakat.solve(c)["CRYPTO#0"]!!.hal)
        val niyya = T.solveW(c, Awjuh.CRYPTO.key to "BI_NIYYA", Awjuh.NISAB_NAQD.key to "DHAHAB", hisab)
        assertEquals(Hal.LA_ZAKAT, niyya["CRYPTO#0"]!!.hal)
        assertEquals("niyya", niyya["CRYPTO#0"]!!.sabab)
        assertEquals(T.k("500"), niyya["CRYPTO#1"]!!.qima)
        val naqd = T.solveW(c, Awjuh.CRYPTO.key to "NAQD", Awjuh.NISAB_NAQD.key to "DHAHAB", hisab)
        assertEquals(T.k("1000"), naqd.majmuNaqdan)
        val s = ZakatInput(ashum = listOf(Haqiba(Mablagh(T.k("100000")), hissa = Mablagh(T.k("40000")))), asar = gold)
        assertEquals(T.k("2500"), T.solveW(s, Awjuh.ASHUM.key to "URUD", Awjuh.NISAB_NAQD.key to "DHAHAB", hisab).majmuNaqdan)
        assertEquals(T.k("1000"), T.solveW(s, Awjuh.ASHUM.key to "BI_NIYYA", Awjuh.NISAB_NAQD.key to "DHAHAB", hisab).majmuNaqdan)
        val noHissa = T.solveW(s.copy(ashum = listOf(Haqiba(Mablagh(T.k("100000"))))), Awjuh.ASHUM.key to "BI_NIYYA")
        assertEquals(setOf("ashum.hissa"), noHissa["ASHUM#0"]!!.missing)
    }

    @Test fun `الحول`() {
        val r = Zakat.solve(ZakatInput(naqd = T.m("100000"), dhahab = listOf(T.gold("500")), haulTamm = false))
        assertTrue(r.asnaf.all { it.hal == Hal.LA_ZAKAT && it.sabab == "haul" })
        assertEquals(T.k("0"), r.majmuNaqdan)
    }

    @Test fun `المدخل الفاسد يرفض`() {
        for (bad in listOf(ZakatInput(naqd = T.m("-1")), ZakatInput(dhahab = listOf(T.gold("1", 25))),
            ZakatInput(fidda = listOf(T.silver("1", 1001))), ZakatInput(fidda = listOf(Qita(T.k("1"), Naqawa.permille(0)))),
            ZakatInput(asar = Asar.of(dhahab = T.k("0"))),
            ZakatInput(umla = "ABC"), ZakatInput(naqd = T.m("1", "QQQ")), ZakatInput(sarf = mapOf("USD" to T.k("0"))))) {
            assertTrue("$bad", runCatching { Zakat.solve(bad) }.isFailure)
        }
    }
}
