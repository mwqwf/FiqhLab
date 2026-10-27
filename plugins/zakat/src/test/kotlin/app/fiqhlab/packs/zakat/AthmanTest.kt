package app.fiqhlab.packs.zakat

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** وعاءُ الأثمان: النقد والعروض والذهب والفضّة والحليّ، بالنصاب والضمّ والدين والأخماس والعيار والأسعار. */
class AthmanTest {
    private val gold = Asar(dhahab = T.k("100"))
    private val both = Asar(dhahab = T.k("100"), fidda = T.k("2"))
    private val hisab = Awjuh.WAQAS_NAQD.key to "HISAB"

    @Test fun `النصاب بالاوزان التقديرية الشائعة`() {
        val a = Awzan()
        assertEquals(T.k("85"), Maqadir.nisabDhahabGram(a))
        assertEquals(T.k("595"), Maqadir.nisabFiddaGram(a))
        assertEquals(T.k("2.975"), a.dirhamGram)
        // ويتبع المدخلَ إن عُدّل المثقال
        assertEquals(T.k("84"), Maqadir.nisabDhahabGram(Awzan(mithqalGram = T.k("4.2"))))
    }

    @Test fun `الذهب عند النصاب وتحته بحبة`() {
        val at = Zakat.solve(ZakatInput(dhahab = listOf(Qita(T.k("85"), 24))))[Sinf.DHAHAB]!!
        assertEquals(Hal.WAJIB, at.hal)
        assertEquals(true, at.nisab)
        assertEquals(T.wajib(Naw.DHAHAB_GHRAM to "17/8"), at.khiyarat)
        assertNull("بلا سعرٍ لا قيمة", at.qima)
        assertEquals(setOf("asar.dhahab"), at.missing)
        val below = Zakat.solve(ZakatInput(dhahab = listOf(Qita(T.k("85") - T.k("17/288"), 24))))[Sinf.DHAHAB]!!
        assertEquals(Hal.DUNA_NISAB, below.hal)
        assertEquals("wazn", below.sabab)
    }

    @Test fun `النقد وحده يحتاج نصاب النقد وسعره`() {
        val inp = ZakatInput(naqd = T.k("10000"))
        assertEquals(Hal.KHILAF_MAWQUF, Zakat.solve(inp)[Sinf.NAQD]!!.hal)
        val naqis = T.solve(inp, Awjuh.NISAB_NAQD.key to "ANFA")[Sinf.NAQD]!!
        assertEquals(Hal.NAQIS, naqis.hal)
        assertEquals(setOf("asar.dhahab", "asar.fidda"), naqis.missing)
        val r = T.solve(inp.copy(asar = both), Awjuh.NISAB_NAQD.key to "ANFA", hisab)
        assertEquals(Hal.WAJIB, r[Sinf.NAQD]!!.hal)
        assertEquals(listOf("10000", "1190"), r[Sinf.NAQD]!!.sababArgs)          // الأنفعُ نصابُ الفضّة هنا
        assertEquals(T.k("250"), r.majmuNaqdan)
    }

    @Test fun `الضم بثلاثة اوجه`() {
        val inp = ZakatInput(dhahab = listOf(Qita(T.k("50"), 24)), fidda = listOf(Qita(T.k("300"), 1000)), asar = both)
        val la = T.solve(inp, Awjuh.DAMM.key to "LA_DAMM")
        assertEquals(Hal.DUNA_NISAB, la[Sinf.DHAHAB]!!.hal)
        assertEquals(Hal.DUNA_NISAB, la[Sinf.FIDDA]!!.hal)
        assertEquals(T.k("0"), la.majmuNaqdan)
        val ajza = T.solve(inp, Awjuh.DAMM.key to "DAMM_BIL_AJZA", hisab)
        assertEquals(listOf("130/119"), ajza[Sinf.DHAHAB]!!.sababArgs)
        assertEquals(T.k("140"), ajza.majmuNaqdan)                       // 50/40×100 + 300/40×2
        val qima = T.solve(inp, Awjuh.DAMM.key to "DAMM_BIL_QIMA", Awjuh.NISAB_NAQD.key to "DHAHAB", hisab)
        assertEquals(listOf("5600", "8500"), qima[Sinf.DHAHAB]!!.sababArgs)
        assertEquals(Hal.DUNA_NISAB, qima[Sinf.FIDDA]!!.hal)               // 5600 دون نصاب الذهب قيمةً
    }

    @Test fun `الحلي يكمل جنسه ويفصل في النتيجة`() {
        val inp = ZakatInput(dhahab = listOf(Qita(T.k("50"), 24)), huliyDhahab = listOf(Qita(T.k("40"), 24)))
        assertEquals(Hal.KHILAF_MAWQUF, Zakat.solve(inp)[Sinf.DHAHAB]!!.hal)          // الوعاءُ كلُّه موقوفٌ على الحليّ
        val la = T.solve(inp, Awjuh.HULIY.key to "LA_TAJIB")
        assertEquals(Hal.LA_ZAKAT, la[Sinf.HULIY_DHAHAB]!!.hal)
        assertEquals(Hal.DUNA_NISAB, la[Sinf.DHAHAB]!!.hal)
        val taj = T.solve(inp, Awjuh.HULIY.key to "TAJIB", hisab)
        assertEquals(T.wajib(Naw.DHAHAB_GHRAM to "1"), taj[Sinf.HULIY_DHAHAB]!!.khiyarat)
        assertEquals(T.wajib(Naw.DHAHAB_GHRAM to "5/4"), taj[Sinf.DHAHAB]!!.khiyarat)
    }

    @Test fun `العيار والمغشوش`() {
        val inp = ZakatInput(dhahab = listOf(Qita(T.k("100"), 18)), asar = gold)
        val khalis = T.solve(inp, Awjuh.MAGHSHUSH.key to "KHALIS")[Sinf.DHAHAB]!!
        assertEquals(Hal.DUNA_NISAB, khalis.hal)                           // 75 غراماً خالصاً
        val ghalib = T.solve(inp, Awjuh.MAGHSHUSH.key to "GHALIB", hisab)[Sinf.DHAHAB]!!
        assertEquals(T.wajib(Naw.DHAHAB_GHRAM to "5/2"), ghalib.khiyarat)
        assertEquals(T.k("375/2"), ghalib.qima)                            // القيمةُ على الخالص: 75/40×100
        // عيارٌ نصفٌ فما دون: الخالصُ وحده بالوجهين، فلا يُستشار المغشوش — ويبقى الوقصُ (100 من 85)
        val low = Zakat.solve(ZakatInput(dhahab = listOf(Qita(T.k("200"), 12))))[Sinf.DHAHAB]!!
        assertEquals(Hal.KHILAF_MAWQUF, low.hal)
        assertEquals(Awjuh.WAQAS_NAQD.key, low.mawqufBi)
        assertTrue(low.awjuh.none { it.key == Awjuh.MAGHSHUSH.key })
    }

    @Test fun `الدين الحال يخصم بالترتيب`() {
        val inp = ZakatInput(naqd = T.k("10000"), daynAlayh = T.k("2000"), asar = gold)
        val nn = Awjuh.NISAB_NAQD.key to "DHAHAB"
        assertEquals(Hal.DUNA_NISAB, T.solve(inp, Awjuh.DAYN_YAMNA.key to "YAMNA_FI_AL_ATHMAN", nn)[Sinf.NAQD]!!.hal)
        assertEquals(Hal.WAJIB, T.solve(inp, Awjuh.DAYN_YAMNA.key to "LA_YAMNA", nn, hisab)[Sinf.NAQD]!!.hal)
        // دينٌ يستغرق النقدَ ثمّ يُخصم من الذهب بقيمته
        val both2 = ZakatInput(naqd = T.k("1000"), dhahab = listOf(Qita(T.k("100"), 24)), daynAlayh = T.k("2000"), asar = gold)
        val r = T.solve(both2, Awjuh.DAYN_YAMNA.key to "YAMNA_FI_AL_ATHMAN", hisab)
        assertEquals(Hal.LA_ZAKAT, r[Sinf.NAQD]!!.hal)
        assertEquals("dayn_istighraq", r[Sinf.NAQD]!!.sabab)
        assertEquals(Hal.WAJIB, r[Sinf.DHAHAB]!!.hal)                      // بقي 90 غراماً
        assertEquals(T.wajib(Naw.DHAHAB_GHRAM to "9/4"), r[Sinf.DHAHAB]!!.khiyarat)
        assertEquals(T.k("225"), r.majmuNaqdan)
        // والخصمُ من المعدن بلا سعرٍ ناقص
        val noPrice = T.solve(both2.copy(asar = Asar()), Awjuh.DAYN_YAMNA.key to "YAMNA_FI_AL_ATHMAN")
        assertEquals(Hal.NAQIS, noPrice[Sinf.DHAHAB]!!.hal)
        assertNull(noPrice.majmuNaqdan)
    }

    @Test fun `الديون المرجوة وغير المرجوة`() {
        val inp = ZakatInput(daynMarju = T.k("9000"), asar = gold)
        val qabd = T.solve(inp, Awjuh.DAYN_MARJU.key to "INDA_AL_QABD")[Sinf.NAQD]!!
        assertEquals(Hal.LA_ZAKAT, qabd.hal)
        assertEquals("dayn_kharij", qabd.sabab)
        val an = T.solve(inp, Awjuh.DAYN_MARJU.key to "YUZAKKA_AL_AN", Awjuh.NISAB_NAQD.key to "DHAHAB", hisab)[Sinf.NAQD]!!
        assertEquals(T.wajib(Naw.NAQD to "225"), an.khiyarat)
        val ghayr = T.solve(ZakatInput(naqd = T.k("9000"), daynGhayrMarju = T.k("1000"), asar = gold),
            Awjuh.DAYN_GHAYR_MARJU.key to "LA_ZAKAT", Awjuh.NISAB_NAQD.key to "DHAHAB", hisab)[Sinf.NAQD]!!
        assertEquals(T.wajib(Naw.NAQD to "225"), ghayr.khiyarat)
    }

    @Test fun `الاخماس`() {
        val inp = ZakatInput(fidda = listOf(Qita(T.k("700"), 1000)))
        assertEquals(T.wajib(Naw.FIDDA_GHRAM to "119/8"), T.solve(inp, Awjuh.WAQAS_NAQD.key to "AKHMAS")[Sinf.FIDDA]!!.khiyarat)
        assertEquals(T.wajib(Naw.FIDDA_GHRAM to "35/2"), T.solve(inp, hisab)[Sinf.FIDDA]!!.khiyarat)
        // 714 = 595 × 6/5: خمسُ النصاب تامّ فلا يُستشار الوجه
        val exact = Zakat.solve(ZakatInput(fidda = listOf(Qita(T.k("714"), 1000))))[Sinf.FIDDA]!!
        assertEquals(Hal.WAJIB, exact.hal)
        assertTrue(exact.awjuh.isEmpty())
    }

    @Test fun `الحول`() {
        val r = Zakat.solve(ZakatInput(naqd = T.k("100000"), dhahab = listOf(Qita(T.k("500"), 24)), haulTamm = false))
        assertTrue(r.asnaf.all { it.hal == Hal.LA_ZAKAT && it.sabab == "haul" })
        assertEquals(T.k("0"), r.majmuNaqdan)
    }

    @Test fun `المدخل الفاسد يرفض`() {
        for (bad in listOf(ZakatInput(naqd = T.k("-1")), ZakatInput(dhahab = listOf(Qita(T.k("1"), 25))),
            ZakatInput(fidda = listOf(Qita(T.k("1"), 0))), ZakatInput(asar = Asar(dhahab = T.k("0"))))) {
            assertTrue(runCatching { Zakat.solve(bad) }.isFailure)
        }
    }
}
