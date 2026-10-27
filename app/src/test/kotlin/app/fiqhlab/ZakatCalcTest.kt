package app.fiqhlab

import app.fiqhlab.packs.zakat.Awjuh
import app.fiqhlab.packs.zakat.Hal
import app.fiqhlab.packs.zakat.Kasr
import app.fiqhlab.packs.zakat.Madhhab
import app.fiqhlab.packs.zakat.Naw
import app.fiqhlab.packs.zakat.Sinf
import app.fiqhlab.packs.zakat.Wajib
import app.fiqhlab.packs.zakat.WahdaWazn
import app.fiqhlab.packs.zakat.ZakatExplain
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * منطقُ حاسبة الزكاة في الواجهة (§ك · D-199): قراءةُ الأعداد وشرحُ خطئها، وبناءُ مدخلات المحرّك من حال
 * الشاشة، والتقريرُ من المحرّك القائم (لا حسابَ ثانٍ)، وطلبُ الناقص بعينه، وصياغةُ الأرقام والعملات.
 * ⛔ كلُّ حلٍّ هنا بـ`allowUnbound` لأنّ الأوجهَ غيرُ مربوطة بعد — كما في بناء المطوّر وحده.
 */
class ZakatCalcTest {

    private fun k(s: String) = Kasr.parse(s)

    /** وزنُ المثقال 4.25 غ (نصابُ الذهب 85 غ): وجهٌ غيرُ مربوطٍ يُسمّى صراحةً. */
    private val MITHQAL = Awjuh.MITHQAL_GRAMS.key to "G4_25"

    private fun report(f: ZakatForm): ZakatReport {
        val c = checkZakat(f)
        assertTrue("مدخلٌ سليم: ${c.fieldErrors}", c.ok)
        return buildZakatReport(f, c.input!!, allowUnbound = true)
    }

    /** مترجمٌ صوريّ: المفتاحُ ووسائطه كما هي (فتُرى الوسائطُ المصوغة). */
    private val fake: Tr = { key, args -> if (args.isEmpty()) key else key + "(" + args.joinToString("|") + ")" }

    @Test
    fun numbersAreReadAsPeopleWriteThem() {
        assertEquals(k("12345.678"), parseNum("١٢٬٣٤٥٫٦٧٨").value)
        assertEquals(k("1250.5"), parseNum("1,250.50").value)
        assertEquals(k("12"), parseNum("۱۲").value)
        assertEquals(k("0.5"), parseNum(".5").value)
        assertEquals(k("7"), parseNum(" 7. ").value)
        assertEquals(k("0.000123456789"), parseNum("0.000123456789").value)
        assertTrue(parseNum("  ").empty)
        assertEquals(ZakatError.NEGATIVE, parseNum("-5").error)
        assertEquals(ZakatError.FORMAT, parseNum("مئة").error)
        assertEquals(ZakatError.FORMAT, parseNum("1.2.3").error)
        assertEquals(ZakatError.DECIMALS, parseNum("0.1234567890123").error)
        assertEquals(ZakatError.LARGE, parseNum("1234567890123456789").error)
    }

    @Test
    fun fieldsAreCheckedWithReasons() {
        val c = checkZakat(ZakatForm(
            naqd = listOf(MablaghIn("100", "EUR")),
            dhahab = listOf(QitaIn("10"), QitaIn("5", naqawa = "25"), QitaIn("5", naqawa = "1200", bilAlf = true)),
            ghanam = AnamIn("40.5"),
            zuru = listOf(ZarIn("1000", saqy = Saqy.MUKHTALAT)),
            sarf = mapOf("EUR" to "0"),
        ))
        assertFalse(c.ok)
        assertEquals(ZakatError.UMLA_REQUIRED, c.fieldErrors["umla"])
        assertEquals(ZakatError.NAQAWA_REQUIRED, c.fieldErrors["dhahab:0:naqawa"])
        assertEquals(ZakatError.QIRAT, c.fieldErrors["dhahab:1:naqawa"])
        assertEquals(ZakatError.PERMILLE, c.fieldErrors["dhahab:2:naqawa"])
        assertEquals(ZakatError.INTEGER, c.fieldErrors["ghanam"])
        assertEquals(ZakatError.NISBA_REQUIRED, c.fieldErrors["zar:0:nisba"])
        assertEquals(ZakatError.ZERO, c.fieldErrors["sarf:EUR"])
        assertNull(c.input)
    }

    /** ذهبٌ عيار 21 بالأونصة التروية: الخالصُ = 4 × 31.1034768 × 21/24 غ، والواجبُ ربعُ عشره، وقيمتُه بسعر الخالص. */
    @Test
    fun gold21KaratInTroyOunces() {
        val f = ZakatForm(umla = "SAR", dhahab = listOf(QitaIn("4", WahdaWazn.OUNCE_TROY, "21")), asarDhahab = MablaghIn("300"),
            awjuh = mapOf(MITHQAL, Awjuh.MAGHSHUSH.key to "KHALIS", Awjuh.WAQAS_NAQD.key to "HISAB"))
        val r = report(f)
        val s = r.result[Sinf.DHAHAB]!!
        assertEquals(Hal.WAJIB, s.hal)
        assertEquals(Wazn(k("124.4139072"), k("108.8621688")), r.wazn[Sinf.DHAHAB.name])
        assertEquals(listOf(listOf(Wajib(Naw.DHAHAB_GHRAM, k("2.72155422")))), s.khiyarat)
        assertEquals(k("816.466266"), s.qima)
        assertEquals("816.47", s.qimaMuqarraba)
        assertEquals("816.47", r.result.majmuMuqarrab)
        // ولا يُفترض وجهٌ: بلا مذهبٍ ولا اختيارٍ يطلب المحرّكُ «المغشوش» بعينه (عيارٌ دون الخالص)
        val pending = report(f.copy(awjuh = mapOf(MITHQAL))).pending
        assertEquals(listOf(Awjuh.MAGHSHUSH.key), pending)
        // والشافعيّةُ يحسمونه، ووزنُ المثقال يبقى اختياراً صريحاً (لا قيمةَ لمذهبٍ فيه)
        assertEquals(Hal.WAJIB, report(f.copy(madhhab = Madhhab.SHAFII, awjuh = mapOf(MITHQAL))).result[Sinf.DHAHAB]!!.hal)
        assertEquals(listOf(Awjuh.MITHQAL_GRAMS.key), report(f.copy(madhhab = Madhhab.SHAFII, awjuh = emptyMap())).pending)
    }

    /** خليطُ ثلاث عملات بعملة تقريرٍ واحدة وأسعار صرفٍ يُدخلها المستخدم. */
    @Test
    fun threeCurrenciesMixed() {
        val f = ZakatForm(umla = "SAR",
            naqd = listOf(MablaghIn("1000", "USD"), MablaghIn("500", "EUR"), MablaghIn("20000")),
            sarf = mapOf("USD" to "3.75", "EUR" to "4.1"),
            asarFidda = MablaghIn("3"),
            awjuh = mapOf(Awjuh.NISAB_NAQD.key to "FIDDA", Awjuh.DIRHAM_GRAMS.key to "G2_975", Awjuh.WAQAS_NAQD.key to "HISAB"))
        assertEquals(listOf("EUR", "USD"), f.neededRates)
        val r = report(f)
        val s = r.result[Sinf.NAQD]!!
        assertEquals(Hal.WAJIB, s.hal)
        // 3750 + 2050 + 20000 = 25800، والنصابُ 595 غ × 3 = 1785
        assertEquals(listOf("25800", "1785"), s.sababArgs)
        assertEquals(k("645"), s.qima)
        assertEquals("645.00", r.result.majmuMuqarrab)
        // والعملةُ نفسُها عملةَ التقرير لا يُطلب لها سعر
        assertEquals(emptyList<String>(), f.copy(naqd = listOf(MablaghIn("5", "SAR"))).neededRates)
    }

    /** الدينارُ الكويتيّ بثلاث خانات: الدقيقُ 308.64195 والمقرَّبُ للعرض 308.642. */
    @Test
    fun kuwaitiDinarThreeDecimals() {
        val f = ZakatForm(umla = "KWD", naqd = listOf(MablaghIn("12345.678")), asarDhahab = MablaghIn("25"),
            awjuh = mapOf(MITHQAL, Awjuh.NISAB_NAQD.key to "DHAHAB", Awjuh.WAQAS_NAQD.key to "HISAB"))
        val r = report(f)
        assertEquals(k("308.64195"), r.result.majmuNaqdan)
        assertEquals("308.642", r.result.majmuMuqarrab)
        val en = ZakatFormat("en", fake)
        assertTrue(en.money(r.result.majmuNaqdan!!, "KWD"), en.money(r.result.majmuNaqdan!!, "KWD").contains("308.642"))
        // والدقيقُ يُعرض كاملاً بلا تقريب
        assertTrue(en.num(r.result.majmuNaqdan!!).contains("308.64195"))
    }

    /** سعرُ صرفٍ ناقص: لا يُخمَّن؛ الصنفُ «ناقص» بمفتاح العملة، ويُسمّى في التقرير باسمها العربيّ. */
    @Test
    fun missingRateIsDeclared() {
        val f = ZakatForm(umla = "USD", naqd = listOf(MablaghIn("100", "EUR"), MablaghIn("50")))
        assertEquals(listOf("EUR"), f.neededRates)
        val r = report(f)
        val s = r.result[Sinf.NAQD]!!
        assertEquals(Hal.NAQIS, s.hal)
        assertEquals(setOf("sarf.EUR"), s.missing)
        assertNull(r.result.majmuNaqdan)
        val ar = ZakatFormat("ar", fake)
        val lines = ar.missingLines(r)
        assertEquals(1, lines.size)
        assertFalse("رمزٌ لاتينيّ في السطر: $lines", Regex("EUR|USD").containsMatchIn(lines.single()))
        assertTrue(lines.single(), lines.single().contains("يورو"))
        // ومتى أُدخل السعرُ حُسب
        assertNull(report(f.copy(sarf = mapOf("EUR" to "1.08"))).result[Sinf.NAQD]!!.missing.firstOrNull())
    }

    /** ضمُّ الذهب إلى النقد: كلٌّ دون نصابه، ومضمومين بالقيمة يبلغانه (والأجزاءُ كذلك)؛ وبلا ضمٍّ لا شيء. */
    @Test
    fun goldAndCashCombined() {
        val base = ZakatForm(umla = "SAR", naqd = listOf(MablaghIn("5000")), dhahab = listOf(QitaIn("70", naqawa = "24")),
            asarDhahab = MablaghIn("250"), awjuh = mapOf(MITHQAL, Awjuh.NISAB_NAQD.key to "DHAHAB", Awjuh.WAQAS_NAQD.key to "HISAB"))
        fun with(d: String) = report(base.copy(awjuh = base.awjuh + (Awjuh.DAMM.key to d))).result
        val qima = with("DAMM_BIL_QIMA")
        assertEquals(Hal.WAJIB, qima[Sinf.NAQD]!!.hal)
        assertEquals(Hal.WAJIB, qima[Sinf.DHAHAB]!!.hal)
        assertEquals("damm_qima", qima[Sinf.NAQD]!!.sabab)
        // 5000/40 + 70 × 250 / 40 = 125 + 437.5
        assertEquals(k("562.5"), qima.majmuNaqdan)
        assertEquals("562.50", qima.majmuMuqarrab)
        assertEquals(Hal.WAJIB, with("DAMM_BIL_AJZA")[Sinf.DHAHAB]!!.hal)
        val none = with("LA_DAMM")
        assertEquals(Hal.DUNA_NISAB, none[Sinf.NAQD]!!.hal)
        assertEquals(Hal.DUNA_NISAB, none[Sinf.DHAHAB]!!.hal)
        assertEquals(Kasr.ZERO, none.majmuNaqdan)
    }

    /** خطواتُ الشرح تُقسم على الأصناف بترتيبها، والأوجهُ المؤثّرةُ ما استُعمل وما توقّف عليه الحكم. */
    @Test
    fun stepsSplitPerSinfAndRelevantAwjuh() {
        val f = ZakatForm(umla = "SAR", madhhab = Madhhab.HANBALI, naqd = listOf(MablaghIn("30000")),
            dhahab = listOf(QitaIn("100", naqawa = "21", huliy = true)), asarDhahab = MablaghIn("300"), asarFidda = MablaghIn("3"),
            ghanam = AnamIn("45"), nufus = "5", awjuh = mapOf(MITHQAL, Awjuh.DIRHAM_GRAMS.key to "G2_975"))
        val r = report(f)
        assertEquals(r.result.asnaf.size, r.bySinf.size)
        r.bySinf.forEachIndexed { i, seg ->
            assertEquals("zakat_step_hal_${r.result.asnaf[i].hal.name.lowercase()}", seg.first().textKey)
        }
        assertEquals(Hal.LA_ZAKAT, r.result[Sinf.HULIY_DHAHAB]!!.hal)
        assertEquals(listOf(listOf(Wajib(Naw.SHAT, Kasr.ONE))), r.result[Sinf.GHANAM]!!.khiyarat)
        assertEquals(listOf(listOf(Wajib(Naw.SAA, k("5")))), r.result[Sinf.FITR]!!.khiyarat)
        assertTrue(Awjuh.HULIY.key in relevantAwjuh(r.result))
        // الحليُّ يختلف فيه الحنفيّة: فالمقارنةُ تُحمل
        assertNotNull(r.compare)
        assertEquals(Hal.WAJIB, r.compare!!.getValue(Madhhab.HANAFI)[Sinf.HULIY_DHAHAB]!!.hal)
        val fmt = ZakatFormat("ar", fake)
        val gold = fmt.sinfLines(r, r.result.asnaf.indexOfFirst { it.sinf == Sinf.HULIY_DHAHAB })
        assertTrue(gold.toString(), gold.any { it.startsWith("zakat_r_khalis(") })
        // وأوجهُ وعاء الأثمان تُسرد مرّةً عند أوّل أصنافه، ويُحال إليه فيما بعده
        assertTrue(gold.toString(), gold.any { it.startsWith("zakat_r_awjuh_same(") })
        assertTrue(fmt.sinfLines(r, 0).any { it.startsWith("zakat_step_wajh(") })
    }

    /** ⛔ بلا إذنٍ بغير المربوط (خارج بناء المطوّر) لا يُعرض حسابٌ حسمه وجهٌ غيرُ مربوط. */
    @Test
    fun unboundIsWithheldOutsideDevBuild() {
        val f = ZakatForm(umla = "SAR", madhhab = Madhhab.HANBALI, naqd = listOf(MablaghIn("30000")), asarDhahab = MablaghIn("300"),
            awjuh = mapOf(MITHQAL))
        val c = checkZakat(f)
        val r = buildZakatReport(f, c.input!!, allowUnbound = false)
        assertEquals(Hal.GHAYR_MARBUT, r.result[Sinf.NAQD]!!.hal)
        assertNull(r.result.majmuNaqdan)
    }

    @Test
    fun numbersAreFormattedExactlyThenRounded() {
        val ar = ZakatFormat("ar", fake)
        assertEquals("⁨١٢٬٣٤٥٫٦٧٨⁩", ar.num(k("12345.678")))
        assertEquals("⁨٢٥/٣ (≈ ٨٫٣٣٣٣٣٣)⁩", ar.num(Kasr.of(25, 3)))
        val en = ZakatFormat("en", fake)
        assertEquals("⁨1,000⁩", en.num(k("1000")))
        assertEquals("308.64195", exactDecimal(k("308.64195")))
        assertNull(exactDecimal(Kasr.of(1, 3)))
        // الريالُ الإيرانيّ في ISO خانتان والينُ صفر
        assertTrue(en.money(k("1234.5"), "JPY").startsWith("⁨1,235⁩"))
        // وبلا عملةٍ مسمّاة: الدقيقُ وحده
        assertEquals(en.num(k("12.345")), en.money(k("12.345"), "XXX"))
    }

    /** وكلُّ مفتاحٍ يطلبه الشرحُ من نوع ما يُكتب: لا مفتاحَ في الشرح خارج `allTextKeys`. */
    @Test
    fun explainKeysAreAllKnown() {
        val f = ZakatForm(umla = "SAR", madhhab = Madhhab.HANAFI, naqd = listOf(MablaghIn("30000"), MablaghIn("10", "EUR")),
            zuru = listOf(ZarIn("900")), ibil = AnamIn("130"), rikaz = listOf(MablaghIn("1000")), nufus = "3", fitrBurr = true)
        val keys = ZakatExplain.allTextKeys()
        for (s in report(f).steps) assertTrue(s.textKey, s.textKey in keys)
    }
}
