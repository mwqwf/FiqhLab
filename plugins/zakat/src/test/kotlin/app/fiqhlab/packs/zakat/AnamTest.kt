package app.fiqhlab.packs.zakat

import app.fiqhlab.packs.zakat.Naw.BINT_LABUN
import app.fiqhlab.packs.zakat.Naw.BINT_MAKHAD
import app.fiqhlab.packs.zakat.Naw.HIQQA
import app.fiqhlab.packs.zakat.Naw.JADHAA
import app.fiqhlab.packs.zakat.Naw.MUSINNA
import app.fiqhlab.packs.zakat.Naw.SHAT
import app.fiqhlab.packs.zakat.Naw.TABI
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** الأنعام: جداولُ كتاب الصدقة وحديث معاذ، وأوجهُ ما فوقها، والسومُ والحول. */
class AnamTest {

    private fun ibil(n: Int, vararg aw: Pair<String, String>) = T.solve(ZakatInput(ibil = Anam(n)), *aw)[Sinf.IBIL]!!
    private fun baqar(n: Int, vararg aw: Pair<String, String>) = T.solve(ZakatInput(baqar = Anam(n)), *aw)[Sinf.BAQAR]!!
    private fun ghanam(n: Int, vararg aw: Pair<String, String>) = T.solve(ZakatInput(ghanam = Anam(n)), *aw)[Sinf.GHANAM]!!

    @Test fun `جدول الإبل الى عشرين ومئة متصل بلا فجوة ولا تداخل`() {
        var expect = 5
        for (h in Maqadir.IBIL) {
            assertEquals("فجوة قبل ${h.min}", expect, h.min)
            assertTrue(h.max >= h.min)
            expect = h.max + 1
        }
        assertEquals(121, expect)
    }

    @Test fun `كل عدد من الإبل حتى عشرين ومئة يحسب بلا وجه`() {
        for (n in 1..120) {
            val r = Zakat.solve(ZakatInput(ibil = Anam(n)))[Sinf.IBIL]!!       // بلا مذهب ولا إذن
            assertEquals("$n", if (n < 5) Hal.DUNA_NISAB else Hal.WAJIB, r.hal)
            assertTrue("$n استشار وجهاً", r.awjuh.isEmpty())
        }
    }

    @Test fun `الإبل عند حدود الجدول`() {
        assertEquals(T.wajib(SHAT to "1"), ibil(5).khiyarat)
        assertEquals(T.wajib(SHAT to "4"), ibil(24).khiyarat)
        assertEquals(T.wajib(BINT_MAKHAD to "1"), ibil(25).khiyarat)
        assertEquals(T.wajib(BINT_LABUN to "1"), ibil(36).khiyarat)
        assertEquals(T.wajib(HIQQA to "1"), ibil(46).khiyarat)
        assertEquals(T.wajib(JADHAA to "1"), ibil(61).khiyarat)
        assertEquals(T.wajib(BINT_LABUN to "2"), ibil(76).khiyarat)
        assertEquals(T.wajib(HIQQA to "2"), ibil(91).khiyarat)
        assertEquals(T.wajib(HIQQA to "2"), ibil(120).khiyarat)
        assertEquals(Hal.DUNA_NISAB, ibil(4).hal)
    }

    @Test fun `ما فوق العشرين ومئة موقوف بلا مذهب`() {
        val r = Zakat.solve(ZakatInput(ibil = Anam(121)))[Sinf.IBIL]!!
        assertEquals(Hal.KHILAF_MAWQUF, r.hal)
        assertEquals(Awjuh.IBIL_FAWQ_120.key, r.mawqufBi)
    }

    @Test fun `الاربعينات والخمسينات والتخيير في المئتين`() {
        val ak = Awjuh.IBIL_FAWQ_120.key to "ARBAIN_KHAMSIN"
        assertEquals(T.wajib(BINT_LABUN to "3"), ibil(121, ak).khiyarat)
        assertEquals(T.wajib(BINT_LABUN to "2", HIQQA to "1"), ibil(130, ak).khiyarat)
        val two = ibil(200, ak).khiyarat
        assertEquals(2, two.size)
        assertTrue(two.contains(listOf(Wajib(BINT_LABUN, T.k("5")))) && two.contains(listOf(Wajib(HIQQA, T.k("4")))))
        // أربعمئة: ثلاثة بدائل (عشرُ بنات لبون · خمسٌ وأربعُ حقاق · ثماني حقاق)
        assertEquals(3, ibil(400, ak).khiyarat.size)
    }

    @Test fun `استئناف الفريضة`() {
        val ist = Awjuh.IBIL_FAWQ_120.key to "ISTINAF"
        assertEquals(T.wajib(HIQQA to "2"), ibil(124, ist).khiyarat)
        assertEquals(T.wajib(HIQQA to "2", SHAT to "1"), ibil(125, ist).khiyarat)
        assertEquals(T.wajib(HIQQA to "2", BINT_MAKHAD to "1"), ibil(145, ist).khiyarat)
        assertEquals(T.wajib(HIQQA to "3"), ibil(150, ist).khiyarat)
        assertEquals(T.wajib(HIQQA to "3", BINT_LABUN to "1"), ibil(186, ist).khiyarat)
        assertEquals(T.wajib(HIQQA to "4"), ibil(196, ist).khiyarat)
        assertEquals(T.wajib(HIQQA to "4", SHAT to "1"), ibil(205, ist).khiyarat)
        assertEquals(T.wajib(HIQQA to "5"), ibil(250, ist).khiyarat)
    }

    @Test fun `البقر بالثلاثينات والاربعينات`() {
        assertEquals(Hal.DUNA_NISAB, baqar(29).hal)
        assertEquals(T.wajib(TABI to "1"), baqar(30).khiyarat)
        assertEquals(T.wajib(MUSINNA to "1"), baqar(40).khiyarat)
        assertEquals(T.wajib(TABI to "2"), baqar(60).khiyarat)
        assertEquals(T.wajib(TABI to "1", MUSINNA to "1"), baqar(70).khiyarat)
        assertEquals(2, baqar(120).khiyarat.size)
        // الأربعون والستّون لا يستشيران الوقص؛ وما بينهما يستشيره
        assertTrue(Zakat.solve(ZakatInput(baqar = Anam(40)))[Sinf.BAQAR]!!.awjuh.isEmpty())
        assertEquals(Hal.KHILAF_MAWQUF, Zakat.solve(ZakatInput(baqar = Anam(45)))[Sinf.BAQAR]!!.hal)
        assertEquals(T.wajib(MUSINNA to "9/8"), baqar(45, Awjuh.AWQAS.key to "HISAB").khiyarat)
        assertEquals(T.wajib(MUSINNA to "1"), baqar(45, Awjuh.AWQAS.key to "AFW").khiyarat)
    }

    @Test fun `الغنم`() {
        assertEquals(Hal.DUNA_NISAB, ghanam(39).hal)
        assertEquals(T.wajib(SHAT to "1"), ghanam(120).khiyarat)
        assertEquals(T.wajib(SHAT to "2"), ghanam(121).khiyarat)
        assertEquals(T.wajib(SHAT to "3"), ghanam(201).khiyarat)
        assertEquals(T.wajib(SHAT to "3"), ghanam(300).khiyarat)
        assertEquals(T.wajib(SHAT to "4"), ghanam(301, Awjuh.GHANAM_301.key to "ARBAA_BI_301").khiyarat)
        assertEquals(T.wajib(SHAT to "3"), ghanam(399, Awjuh.GHANAM_301.key to "ARBAA_BI_400").khiyarat)
        assertEquals(T.wajib(SHAT to "4"), ghanam(400).khiyarat)
        assertEquals(T.wajib(SHAT to "9"), ghanam(999).khiyarat)
    }

    @Test fun `المعلوفة والحول`() {
        val malufa = ZakatInput(ghanam = Anam(100, saima = false))
        assertEquals(Hal.KHILAF_MAWQUF, Zakat.solve(malufa)[Sinf.GHANAM]!!.hal)
        assertEquals(Hal.LA_ZAKAT, T.solve(malufa, Awjuh.ANAM_MALUFA.key to "LA_ZAKAT")[Sinf.GHANAM]!!.hal)
        assertEquals(Hal.WAJIB, T.solve(malufa, Awjuh.ANAM_MALUFA.key to "TAJIB")[Sinf.GHANAM]!!.hal)
        val r = Zakat.solve(ZakatInput(ghanam = Anam(100, saima = false), haulTamm = false))[Sinf.GHANAM]!!
        assertEquals(Hal.LA_ZAKAT, r.hal)
        assertEquals("haul", r.sabab)
    }

    @Test fun `التفكيك يجد كل البدائل المتساوية`() {
        val alts = Zakat.tafkik(240, 40, BINT_LABUN, 50, HIQQA)
        // 240 = 6×40 = 1×40 + 4×50
        assertEquals(setOf(listOf(Wajib(BINT_LABUN, T.k("6"))), listOf(Wajib(BINT_LABUN, T.k("1")), Wajib(HIQQA, T.k("4")))), alts.toSet())
    }
}
