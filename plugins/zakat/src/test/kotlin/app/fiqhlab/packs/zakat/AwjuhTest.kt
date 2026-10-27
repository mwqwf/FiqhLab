package app.fiqhlab.packs.zakat

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * الأوجهُ وحالُ ربطها: ⛔ لا وجهَ ولا نسبةَ مذهبٍ مربوطةٌ الآن، والمحرّكُ يرفض العرضَ بغير `allowUnbound`.
 * فإن رُبط وجهٌ يوماً سقط هذا الاختبارُ عمداً ليُراجع: الربطُ يكون بدعوى R2+ (`claimRef`) لا بقلب علم.
 */
class AwjuhTest {

    @Test fun `المفاتيح فريدة وثابتة الشكل`() {
        val keys = Awjuh.ALL.map { it.key }
        assertEquals(keys.size, keys.toSet().size)
        keys.forEach { assertTrue(it, Regex("""zakat\.[a-z0-9_]+""").matches(it)) }
        Awjuh.ALL.forEach { w ->
            assertTrue("${w.key}: قيمٌ أقلّ من اثنتين", w.values.size >= 2)
            assertEquals(w.values.size, w.values.toSet().size)
            w.values.forEach { v -> assertTrue("${w.key}=$v", Regex("""[A-Z0-9_]+""").matches(v)) }
        }
        // المفاتيحُ التي سمّاها التكليف حاضرة
        for (k in listOf("zakat.huliy", "zakat.damm_dhahab_fidda", "zakat.nisab_naqd", "zakat.dayn_yamna", "zakat.dayn_marju", "zakat.awqas",
            "zakat.nisab_zuru", "zakat.mithqal_grams", "zakat.dirham_grams", "zakat.crypto", "zakat.ashum")) {
            assertNotNull(k, Awjuh.ALL.firstOrNull { it.key == k })
        }
    }

    @Test fun `كل الاوجه ونسبها غير مربوطة الآن`() {
        Awjuh.ALL.forEach {
            assertFalse("${it.key} مربوط بلا دعوى", it.bound)
            assertEquals(null, it.claimRef)
        }
        MadhahibGhayrMarbuta.TABLE.values.flatMap { it.values }.forEach {
            assertFalse(it.bound)
            assertEquals(null, it.claimRef)
        }
    }

    @Test fun `جدول المذاهب يغطي كل وجه بالمذاهب الاربعة وقيمه من قيم الوجه`() {
        assertEquals(Awjuh.ALL.map { it.key }.toSet(), MadhahibGhayrMarbuta.TABLE.keys)
        for (w in Awjuh.ALL) {
            val row = MadhahibGhayrMarbuta.TABLE.getValue(w.key)
            assertEquals(Madhhab.entries.toSet(), row.keys)
            row.values.mapNotNull { it.value }.forEach { assertTrue("${w.key}=$it", it in w.values) }
        }
    }

    private val gold = ZakatInput(huliyDhahab = listOf(T.gold("100")))

    @Test fun `بلا مذهب موقوف وبمذهب بلا اذن غير مربوط وبالاذن يحسب`() {
        assertEquals(Hal.KHILAF_MAWQUF, Zakat.solve(gold)[Sinf.HULIY_DHAHAB]!!.hal)
        val refused = Zakat.solve(gold, Ikhtiyar(Madhhab.SHAFII))[Sinf.HULIY_DHAHAB]!!
        assertEquals(Hal.GHAYR_MARBUT, refused.hal)
        assertEquals(Awjuh.HULIY.key, refused.mawqufBi)
        val dev = Zakat.solve(gold, Ikhtiyar(Madhhab.SHAFII, allowUnbound = true))[Sinf.HULIY_DHAHAB]!!
        assertEquals(Hal.LA_ZAKAT, dev.hal)
        assertEquals(listOf(WajhUse(Awjuh.HULIY.key, "LA_TAJIB", Masdar.MADHHAB, Madhhab.SHAFII, bound = false)), dev.awjuh)
    }

    @Test fun `القيمة الصريحة تقدم على المذهب ولا تعفي من الربط`() {
        val explicit = mapOf(Awjuh.HULIY.key to "TAJIB", Awjuh.WAQAS_NAQD.key to "HISAB") + T.AWZAN.toMap()
        assertEquals(Hal.GHAYR_MARBUT, Zakat.solve(gold, Ikhtiyar(Madhhab.SHAFII, explicit))[Sinf.HULIY_DHAHAB]!!.hal)
        val r = Zakat.solve(gold, Ikhtiyar(Madhhab.SHAFII, explicit, allowUnbound = true))[Sinf.HULIY_DHAHAB]!!
        assertEquals(Hal.WAJIB, r.hal)
        assertEquals(Masdar.IKHTIYAR, r.awjuh.first { it.key == Awjuh.HULIY.key }.masdar)
    }

    @Test fun `قيمة مذهب مجهولة تبقى موقوفة ولو بالاذن`() {
        // نصابُ النقد عند المالكيّة: لا قيمةَ في الجدول
        val r = Zakat.solve(ZakatInput(naqd = T.m("5000"), asar = Asar.of(Kasr.of(100), Kasr.of(2))), Ikhtiyar(Madhhab.MALIKI, allowUnbound = true))
        assertEquals(Hal.KHILAF_MAWQUF, r[Sinf.NAQD]!!.hal)
        assertEquals(Awjuh.NISAB_NAQD.key, r[Sinf.NAQD]!!.mawqufBi)
    }

    @Test fun `اوزان المثقال والدرهم والنوازل لا قيمة لمذهب فيها`() {
        for (w in listOf(Awjuh.MITHQAL_GRAMS, Awjuh.DIRHAM_GRAMS, Awjuh.CRYPTO, Awjuh.ASHUM)) {
            assertTrue(w.key, MadhahibGhayrMarbuta.TABLE.getValue(w.key).values.all { it.value == null })
        }
    }

    @Test fun `قيمة خارج قيم الوجه ترفض`() {
        assertTrue(runCatching { Zakat.solve(gold, Ikhtiyar(awjuh = mapOf(Awjuh.HULIY.key to "NAAM"))) }.isFailure)
        assertTrue(runCatching { Zakat.solve(gold, Ikhtiyar(awjuh = mapOf("zakat.ghayr_mawjud" to "X"))) }.isFailure)
    }

    @Test fun `ما اتفق عليه يحسب بلا وجه ولا اذن`() {
        val r = Zakat.solve(ZakatInput(ibil = Anam(25), baqar = Anam(30), ghanam = Anam(40), nufus = 3,
            zuru = listOf(Zar(Kasr.of(300)))))
        assertTrue(r.asnaf.all { it.hal == Hal.WAJIB && it.awjuh.isEmpty() })
    }

    @Test fun `المقارنة بين المذاهب جنبا الى جنب`() {
        val all = Zakat.solveAll(gold.copy(huliyDhahab = listOf(T.gold("85"))), allowUnbound = true)
        // الحنفيّةُ يزكّون الحليّ فيُحتاج وزنُ المثقال — وهو تقديرٌ معاصرٌ لا قولُ مذهب، فيبقى موقوفاً حتى يُختار
        assertEquals(Hal.KHILAF_MAWQUF, all.getValue(Madhhab.HANAFI)[Sinf.HULIY_DHAHAB]!!.hal)
        assertEquals(Awjuh.MITHQAL_GRAMS.key, all.getValue(Madhhab.HANAFI)[Sinf.HULIY_DHAHAB]!!.mawqufBi)
        assertEquals(Hal.LA_ZAKAT, all.getValue(Madhhab.HANBALI)[Sinf.HULIY_DHAHAB]!!.hal)
        assertTrue(Zakat.solveAll(gold).values.all { it[Sinf.HULIY_DHAHAB]!!.hal == Hal.GHAYR_MARBUT })
    }
}
