package app.fiqhlab

import app.fiqhlab.packs.faraid.BigFraction
import app.fiqhlab.packs.faraid.Fraction
import app.fiqhlab.packs.faraid.Heir
import app.fiqhlab.packs.faraid.Jiha
import app.fiqhlab.packs.faraid.Madhhab
import app.fiqhlab.packs.faraid.TarikaCode
import app.fiqhlab.packs.faraid.sumExact
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.math.BigInteger

/**
 * منطقُ حاسبة المواريث في الواجهة (§ي · D-194): قراءةُ المبالغ وشرحُ خطئها، والتحقّقُ من الورثة،
 * وبناءُ التقرير من المحرّك القائم (لا حسابَ ثانٍ)، وتنبيهاتُ الثلث والوصيّة لوارث، وصياغةُ نصّ المشاركة.
 */
class FaraidCalcTest {

    private fun minor(s: String) = parseAmount(s).minor

    @Test
    fun amountsAreReadAsPeopleWriteThem() {
        assertEquals(BigInteger.valueOf(15_000_000), minor("150000"))
        assertEquals(BigInteger.valueOf(15_000_050), minor("١٥٠٬٠٠٠٫٥"))
        assertEquals(BigInteger.valueOf(125_050), minor("1,250.50"))
        assertEquals(BigInteger.valueOf(1_200), minor("۱۲"))
        assertEquals(BigInteger.valueOf(50), minor(".5"))
        assertEquals(BigInteger.valueOf(700), minor(" 7 "))
        assertTrue(parseAmount("").empty)
        assertTrue(parseAmount("   ").empty)
    }

    @Test
    fun badAmountsAreExplainedNotGuessed() {
        assertEquals(AmountError.NEGATIVE, parseAmount("-5").error)
        assertEquals(AmountError.NEGATIVE, parseAmount("−٥").error)
        assertEquals(AmountError.FORMAT, parseAmount("abc").error)
        assertEquals(AmountError.FORMAT, parseAmount("1.2.3").error)
        assertEquals(AmountError.DECIMALS, parseAmount("1.234").error)
        assertEquals(AmountError.LARGE, parseAmount("1234567890123456").error)
        assertNull(parseAmount("123456789012345").error)
    }

    @Test
    fun heirsAreCheckedWithReasons() {
        assertEquals(listOf(Msg("faraid_err_no_heirs")), check(CalcInput(emptyMap())).heirErrors)
        assertEquals("faraid_err_husband_wife",
            check(CalcInput(mapOf(Heir.HUSBAND to 1, Heir.WIFE to 1))).heirErrors.single().key)
        assertEquals(Msg("faraid_err_single", listOf("faraid_heir_father")),
            check(CalcInput(mapOf(Heir.FATHER to 2))).heirErrors.single())
        assertEquals("faraid_err_wives", check(CalcInput(mapOf(Heir.WIFE to 5))).heirErrors.single().key)
        assertEquals("faraid_taqdir_one_only",
            check(CalcInput(mapOf(Heir.SON to 1, Heir.HAML to 1, Heir.KHUNTHA to 1))).heirErrors.single().key)
        // مفقودٌ زوجٌ والزوجةُ في التركة: لا يكون
        assertEquals(Msg("faraid_err_mafqud_conflict", listOf("faraid_heir_husband")),
            check(CalcInput(mapOf(Heir.WIFE to 1, Heir.MAFQUD to 1), mafqud = Heir.HUSBAND)).heirErrors.single())
        assertTrue(check(CalcInput(mapOf(Heir.WIFE to 4, Heir.SON to 3))).ok)
        // والعدّادُ لا يتجاوز ما يكون
        assertEquals(1, maxCount(Heir.FATHER)); assertEquals(4, maxCount(Heir.WIFE)); assertEquals(1, maxCount(Heir.HAML))
    }

    @Test
    fun amountFieldsAreChecked() {
        val c = check(CalcInput(mapOf(Heir.SON to 1), funeral = "100", wasaya = listOf(WasiyyaInput(""), WasiyyaInput("1.999"))))
        assertEquals(AmountError.GROSS_REQUIRED, c.fieldErrors["gross"])
        assertEquals(AmountError.WASIYYA_EMPTY, c.fieldErrors[wasiyyaField(0)])
        assertEquals(AmountError.DECIMALS, c.fieldErrors[wasiyyaField(1)])
        assertNull(c.tarika)
        val ok = check(CalcInput(mapOf(Heir.SON to 1), gross = "1000", debts = "10.5", wasaya = listOf(WasiyyaInput("20", Heir.SON))))
        assertTrue(ok.ok)
        assertEquals(BigInteger.valueOf(100_000), ok.tarika!!.gross)
        assertEquals(BigInteger.valueOf(1_050), ok.tarika!!.debts)
        assertEquals(Heir.SON, ok.tarika!!.wasaya.single().to)
        // الموصى له قريبٌ حُذف من الورثة: لم يعد في التركة فهو كغير الوارث
        assertNull(check(CalcInput(mapOf(Heir.SON to 1), gross = "1", wasaya = listOf(WasiyyaInput("1", Heir.WIFE)))).tarika!!.wasaya.single().to)
    }

    private fun report(input: CalcInput): FaraidReport {
        val c = check(input)
        assertTrue("مدخلٌ سليم: ${c.fieldErrors} ${c.heirErrors}", c.ok)
        return buildReport(input, c)
    }

    private fun row(r: FaraidReport, h: Heir) = r.rows.single { it.heir == h }

    @Test
    fun plainReportSharesFromTheSolver() {
        val r = report(CalcInput(mapOf(Heir.WIFE to 1, Heir.SON to 2)))
        assertNull(r.unsupported)
        assertEquals(Fraction(1, 8), row(r, Heir.WIFE).share)
        assertEquals(Fraction(7, 8), row(r, Heir.SON).share)
        assertNull(row(r, Heir.SON).amount)
        assertNull("لا خلافَ بين المذاهب هنا", r.matrix)
    }

    @Test
    fun awlIsReported() {
        val r = report(CalcInput(mapOf(Heir.HUSBAND to 1, Heir.FULL_SISTER to 2, Heir.MOTHER to 1)))
        val s = r.solution!!
        assertEquals(6L, s.base); assertEquals(8L, s.awl)
        assertEquals(Fraction(3, 8), row(r, Heir.HUSBAND).share)
        assertEquals(Fraction(1, 2), row(r, Heir.FULL_SISTER).share)
        val f = ReportFormat("en") { k, a -> "$k(${a.joinToString("|")})" }
        assertTrue(f.baseLines(r).any { it.startsWith("faraid_r_awl(6|8)") })
    }

    @Test
    fun amountsDebtsAndBequestsAreAccountedExactly() {
        // زوجةٌ وابنٌ وبنت · تركةُ 120000 · تجهيزٌ 3000 · دينٌ 9000 · وصيّةٌ لأجنبيٍّ 40000 ولابنٍ 5000
        val r = report(CalcInput(mapOf(Heir.WIFE to 1, Heir.SON to 1, Heir.DAUGHTER to 1),
            gross = "120000", funeral = "3000", debts = "9000",
            wasaya = listOf(WasiyyaInput("40000"), WasiyyaInput("5000", Heir.SON))))
        val t = r.tarika!!
        assertTrue(t.solved)
        assertTrue(TarikaCode.WASIYYA_ZAIDA in t.codes)
        assertTrue(TarikaCode.WASIYYA_LI_WARITH in t.codes)
        // الباقي 108000 وثلثُه 36000 يُنفَّذ، والموقوفُ 4000 + 5000
        assertEquals(BigFraction.of(3_600_000), t.wasayaExecuted.sumExact())
        assertEquals(BigFraction.of(900_000), t.mawquf)
        // حارسُ A2: لا ضائعَ من التركة
        val out = BigFraction.of(t.funeralPaid + t.debtsPaid) + t.wasayaTotal + t.mawquf +
            r.rows.mapNotNull { it.amount }.sumExact()
        assertEquals(BigFraction.of(12_000_000), out)
        assertEquals(BigFraction.of(787_500), row(r, Heir.WIFE).amount)   // ثُمن الموروث 63000
        assertEquals(listOf("faraid_warn_thuluth", "faraid_warn_li_warith"), r.warnings.map { it.key })
        assertEquals(listOf("faraid_heir_son"), r.warnings[1].args)
    }

    @Test
    fun bequestToANonInheritingRelativeIsLikeAStranger() {
        val r = report(CalcInput(mapOf(Heir.SON to 1, Heir.FULL_BROTHER to 1), gross = "900",
            wasaya = listOf(WasiyyaInput("100", Heir.FULL_BROTHER))))
        assertEquals(listOf(Msg("faraid_warn_not_heir", listOf("faraid_heir_full_brother"))), r.warnings)
        assertEquals(BigFraction.of(10_000), r.tarika!!.wasayaExecuted.single())
    }

    @Test
    fun debtsConsumingTheEstateLeaveNoInheritance() {
        val r = report(CalcInput(mapOf(Heir.SON to 1), gross = "1000", debts = "1500"))
        assertTrue(r.tarika!!.istighraq)
        assertEquals(listOf("faraid_r_istighraq"), r.warnings.map { it.key })
        assertEquals(BigFraction.ZERO, row(r, Heir.SON).amount)
    }

    @Test
    fun disagreementWithoutSchoolIsDeclaredAndCompared() {
        // جدٌّ وأخٌ شقيقٌ وزوجة: الحنفيّة يحجبون الأخ بالجدّ، والثلاثة على المقاسمة
        val r = report(CalcInput(mapOf(Heir.WIFE to 1, Heir.GRANDFATHER to 1, Heir.FULL_BROTHER to 1)))
        assertEquals("faraid_step_unsupported_jadd_ma_al_ikhwa", r.unsupported)
        assertTrue(r.rows.isEmpty())
        val m = r.matrix!!
        val brother = m.rows.single { it.heir == Heir.FULL_BROTHER }
        assertTrue(brother.differs)
        assertTrue(brother.cells.getValue(Madhhab.HANAFI).blocked)
        assertEquals(Fraction(3, 8), brother.cells.getValue(Madhhab.HANBALI).share)
        // وبمذهبٍ مسمّى يُحسب، والمقارنةُ باقيةٌ تحته
        val h = report(CalcInput(mapOf(Heir.WIFE to 1, Heir.GRANDFATHER to 1, Heir.FULL_BROTHER to 1), madhhab = Madhhab.HANAFI))
        assertNull(h.unsupported)
        assertEquals(Fraction(3, 4), row(h, Heir.GRANDFATHER).share)
        assertNotNull(h.matrix)
    }

    @Test
    fun hamlIsComputedByTaqdirAndHeldShareShown() {
        val input = CalcInput(mapOf(Heir.WIFE to 1, Heir.FATHER to 1, Heir.HAML to 1), madhhab = Madhhab.HANBALI, jiha = Jiha.WALAD)
        val r = report(input)
        assertNull(r.unsupported)
        assertNotNull(r.taqdir)
        val mawquf = r.rows.single { it.kind == ShareRow.Kind.MAWQUF }
        val total = r.rows.fold(Fraction.ZERO) { a, x -> a + x.share }
        assertTrue("ما يُعطى الآن والموقوفُ يستوعبان التركة: $total", total.n == 1L && total.d == 1L)
        assertTrue(mawquf.share.isPositive)
        // وبمبلغ: يُقال إنّ قسمة المال مع الحمل لا تُحسب بعدُ، ولا يُقرَّب
        val withAmount = report(input.copy(gross = "1000"))
        assertEquals(listOf("faraid_r_taqdir_no_amount"), withAmount.warnings.map { it.key })
        assertTrue(withAmount.rows.all { it.amount == null })
        // وبلا مذهبٍ يُعلَن امتناعُه بسببه
        assertEquals("faraid_step_taqdir_haml_bila_madhhab", report(input.copy(madhhab = null)).unsupported)
    }

    private val fake: Tr = { k, a -> if (a.isEmpty()) k else "$k(${a.joinToString("|")})" }
    private fun plain(s: String) = s.replace("⁨", "").replace("⁩", "")

    @Test
    fun numbersAreFormattedPerLanguageWithoutRounding() {
        val en = ReportFormat("en", fake)
        val ar = ReportFormat("ar", fake)
        assertEquals("1,234,567.89", plain(en.money(BigFraction.of(123_456_789))))
        assertEquals("١٬٢٣٤٬٥٦٧٫٨٩", plain(ar.money(BigFraction.of(123_456_789))))
        assertEquals("0.05", plain(en.money(BigFraction.of(5))))
        // ما دون أصغر وحدةٍ كسرٌ صريح لا يُقرَّب
        assertEquals("faraid_r_amount_rest(0.03|1/3)", plain(en.money(BigFraction.of(10, 3))))
        assertEquals("33.33%", plain(en.pct(Fraction(1, 3))))
        assertEquals("٣٣٫٣٣٪", plain(ar.pct(Fraction(1, 3))))
        assertEquals("12.5%", plain(en.pct(Fraction(1, 8))))
        assertEquals("١/٨", plain(ar.frac(Fraction(1, 8))))
    }

    @Test
    fun shareTextHasEverySectionAndTheDisclaimers() {
        val r = report(CalcInput(mapOf(Heir.WIFE to 1, Heir.SON to 1, Heir.DAUGHTER to 1, Heir.FULL_BROTHER to 1),
            gross = "120000", funeral = "3000", debts = "9000", wasaya = listOf(WasiyyaInput("40000"))))
        val text = ReportFormat("en", fake).text(r, "student")
        val order = listOf("faraid_r_text_title", "faraid_dev_only", "faraid_madhhab_line", "faraid_r_heirs_line",
            "faraid_r_shares", "faraid_r_base", "faraid_r_tarika", "faraid_warn_thuluth", "faraid_r_hajb",
            "faraid_steps", "not_fatwa")
        val at = order.map { text.indexOf(it) }
        assertTrue("كلُّ قسمٍ حاضرٌ بترتيبه: $at\n$text", at.all { it >= 0 } && at == at.sorted())
        // والمقارنةُ تُضاف حين تختلف المذاهب
        val k = report(CalcInput(mapOf(Heir.WIFE to 1, Heir.GRANDFATHER to 1, Heir.FULL_BROTHER to 1)))
        val kt = ReportFormat("en", fake).text(k, "student")
        assertTrue(kt.contains("faraid_r_compare") && kt.contains("faraid_r_causes(faraid_jadd_yahjub_al_ikhwa"))
        assertTrue(kt.contains("faraid_step_unsupported_jadd_ma_al_ikhwa"))
    }
}
