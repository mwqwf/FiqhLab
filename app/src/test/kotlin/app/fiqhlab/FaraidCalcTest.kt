package app.fiqhlab

import app.fiqhlab.packs.faraid.BigFraction
import app.fiqhlab.packs.faraid.Fraction
import app.fiqhlab.packs.faraid.Heir
import app.fiqhlab.packs.faraid.Jiha
import app.fiqhlab.packs.faraid.Madhhab
import app.fiqhlab.packs.faraid.TarikaCode
import app.fiqhlab.packs.faraid.TarikaUnsupported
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

    // ── الدينُ المتعلّقُ بعين التركة (§ي (٢)) ──

    @Test
    fun securedDebtShowsTheOrderAndIsDeclaredWhenItCompetesWithTheFuneral() {
        // دينٌ برهنٍ 30000 وتجهيزٌ 5000 ودينٌ مرسلٌ 10000 من تركةٍ 100000: كفت التركةُ الأوّلين فلا أثرَ لترتيبهما
        val ok = report(CalcInput(mapOf(Heir.WIFE to 1, Heir.SON to 1), gross = "100000", funeral = "5000", debts = "10000",
            secured = "30000"))
        val t = ok.tarika!!
        assertTrue(t.solved)
        assertEquals(BigInteger.valueOf(500_000), t.funeralPaid)
        assertEquals(BigInteger.valueOf(4_000_000), t.debtsPaid)        // المرسلُ والمتعلّقُ بالعين معاً
        assertEquals(BigFraction.of(5_500_000), t.heritable)
        assertEquals(BigFraction.of(687_500), row(ok, Heir.WIFE).amount)  // ثُمن 55000
        assertEquals(listOf("faraid_r_gross(100,000.00)", "faraid_r_order", "faraid_r_secured(30,000.00)",
            "faraid_r_funeral_with_secured(5,000.00)", "faraid_r_debts_with_secured(40,000.00)", "faraid_r_baqi(55,000.00)",
            "faraid_r_heritable(55,000.00)"), ReportFormat("en", fake).tarikaLines(ok).map(::plain))
        // وإن لم تكفِ التركةُ التجهيزَ والدينَ المتعلّقَ بعينها معاً: أيُّهما يُقدَّم؟ خلافٌ لم يُربط فيُعلن ولا يُقسم
        val clash = report(CalcInput(mapOf(Heir.SON to 1), gross = "1000", funeral = "300", secured = "800"))
        assertEquals(TarikaUnsupported.DAYN_BI_AYN, clash.tarika!!.unsupported)
        assertTrue(clash.rows.all { it.amount == null })
        assertEquals(listOf("faraid_r_gross(1,000.00)", "faraid_r_order", "faraid_tarika_unsupported_dayn_bi_ayn"),
            ReportFormat("en", fake).tarikaLines(clash).map(::plain))
        // وبالمذهب المسمّى يُرتَّبان (D-227)، والتقريرُ يقول أيَّهما قُدّم وعند مَن — لا «لا أثرَ للترتيب» (D-236)
        val shafii = report(CalcInput(mapOf(Heir.SON to 1), madhhab = Madhhab.SHAFII, gross = "1000", funeral = "300", secured = "800"))
        assertTrue(shafii.tarika!!.istighraq)
        assertEquals(BigInteger.valueOf(80_000), shafii.tarika!!.debtsPaid)
        assertEquals(BigInteger.valueOf(20_000), shafii.tarika!!.funeralPaid)
        assertEquals(listOf("faraid_r_gross(1,000.00)", "faraid_r_order_bi_madhhab", "faraid_r_secured_awwalan(800.00|madhhab_shafii)",
            "faraid_r_funeral_with_secured(200.00)", "faraid_r_funeral_unpaid(100.00)", "faraid_r_istighraq"),
            ReportFormat("en", fake).tarikaLines(shafii).map(::plain))
        val hanbali = report(CalcInput(mapOf(Heir.SON to 1), madhhab = Madhhab.HANBALI, gross = "1000", funeral = "300", secured = "800"))
        assertEquals(listOf("faraid_r_gross(1,000.00)", "faraid_r_order_bi_madhhab", "faraid_r_tajhiz_awwalan(800.00|madhhab_hanbali)",
            "faraid_r_funeral_with_secured(300.00)", "faraid_r_debts_with_secured(700.00)", "faraid_r_debts_unpaid(100.00)",
            "faraid_r_istighraq"), ReportFormat("en", fake).tarikaLines(hanbali).map(::plain))
        // والحنفيّةُ لا نصَّ لهم في المخزن: يبقى معلَناً
        val hanafi = report(CalcInput(mapOf(Heir.SON to 1), madhhab = Madhhab.HANAFI, gross = "1000", funeral = "300", secured = "800"))
        assertEquals(TarikaUnsupported.DAYN_BI_AYN, hanafi.tarika!!.unsupported)
        // وكفت التركةُ الاثنين ولا دينَ مرسل: يُذكر المقضيُّ من المتعلّق بالعين ولا يُسكت عنه
        val noDebt = report(CalcInput(mapOf(Heir.SON to 1), madhhab = Madhhab.HANBALI, gross = "1000", funeral = "100", secured = "300"))
        assertEquals(listOf("faraid_r_gross(1,000.00)", "faraid_r_order", "faraid_r_secured(300.00)",
            "faraid_r_funeral_with_secured(100.00)", "faraid_r_debts_with_secured(300.00)", "faraid_r_baqi(600.00)",
            "faraid_r_heritable(600.00)"), ReportFormat("en", fake).tarikaLines(noDebt).map(::plain))
        // والدينُ المتعلّقُ بالعين وحده إن استغرق التركةَ فهو استغراق: لا إرث (لا «لم يبقَ بعد التجهيز شيء»)
        val all = report(CalcInput(mapOf(Heir.SON to 1), gross = "1000", secured = "1000"))
        assertTrue(all.tarika!!.istighraq)
        assertEquals(listOf("faraid_r_istighraq"), all.warnings.map { it.key })
        assertEquals("faraid_r_istighraq", plain(ReportFormat("en", fake).tarikaLines(all).last()))
        // ويُشترط مبلغُ التركة قبله كسائر الحقوق، ويُشرح خطؤه تحت حقله
        assertEquals(AmountError.GROSS_REQUIRED, check(CalcInput(mapOf(Heir.SON to 1), secured = "10")).fieldErrors["gross"])
        assertEquals(AmountError.NEGATIVE, check(CalcInput(mapOf(Heir.SON to 1), gross = "10", secured = "-1")).fieldErrors["secured"])
    }

    // ── المناسخة (§ي (٢)) ──

    /**
     * المأمونيّة (المغني، كتاب الفرائض ص90) والميّتُ الأوّل رجل، على مذهب أحمد: أبوان وابنتان، ثمّ ماتت إحدى البنتين عن
     * جدّها (الأب) وجدّتها (الأم) وأختها (البنت الباقية) — «تصحّ المسألتان من أربعةٍ وخمسين».
     */
    private val mamuniyya = CalcInput(mapOf(Heir.FATHER to 1, Heir.MOTHER to 1, Heir.DAUGHTER to 2), madhhab = Madhhab.HANBALI,
        munasakha = MunasakhaInput(Heir.DAUGHTER, mapOf(Heir.GRANDFATHER to 1, Heir.GRANDMOTHER_PAT to 1, Heir.FULL_SISTER to 1),
            same = mapOf(Heir.GRANDFATHER to Heir.FATHER, Heir.GRANDMOTHER_PAT to Heir.MOTHER, Heir.FULL_SISTER to Heir.DAUGHTER)))

    @Test
    fun munasakhaMamuniyyaReportAddsUpTheSamePersons() {
        val r = report(mamuniyya)
        assertNull(r.unsupported)
        assertEquals(54L, r.munasakha!!.result!!.jamia)
        // الأولى من 6 (الأب 1، الأم 1، لكلّ بنتٍ 2) × 9، والثانية من 18 (الجدّة 3، الجدّ 10، الأخت 5) × 1:
        // البنت الباقية 18 + 5 = 23، والأب 9 + 10 = 19، والأم 9 + 3 = 12 — بترتيب الأصناف
        assertEquals(listOf(Heir.DAUGHTER, Heir.FATHER, Heir.MOTHER), r.rows.map { it.heir })
        assertEquals(listOf(23L, 19L, 12L), r.rows.map { it.siham })
        assertEquals(listOf(Fraction(23, 54), Fraction(19, 54), Fraction(2, 9)), r.rows.map { it.share })   // 12/54 مختصراً
        assertTrue(r.rows.all { it.side == ShareRow.Side.BOTH })
        assertEquals(listOf(Heir.FULL_SISTER, Heir.GRANDFATHER, Heir.GRANDMOTHER_PAT), r.rows.map { it.thaniya })
        val f = ReportFormat("en", fake)
        assertEquals(listOf("faraid_r_m_ula(6|6)", "faraid_r_m_siham(faraid_heir_daughter|2)", "faraid_r_m_thaniya(6|18)",
            "faraid_r_m_tawafuq(faraid_wafq_2|9|1)", "faraid_r_m_jamia(6|9|54)"), f.baseLines(r).map(::plain))
        assertEquals("faraid_r_siham_both(18|5|23)", plain(f.sihamText(r.rows.first())!!))
        assertEquals("faraid_r_row_both(faraid_r_heir_count(faraid_heir_daughter|1)|faraid_heir_full_sister)", plain(f.rowName(r.rows.first())))
        assertEquals("faraid_r_m_base", plain(f.baseTitle(r)))
        // وبلا روابط «هو نفسُه»: ستّةُ صفوف — ثلاثةٌ من الأولى ثمّ ثلاثةٌ من الثانية — والمجموعُ الجامعةُ نفسُها
        val apart = report(mamuniyya.copy(munasakha = mamuniyya.munasakha!!.copy(same = emptyMap())))
        assertEquals(listOf(18L, 9L, 9L, 10L, 3L, 5L), apart.rows.map { it.siham })
        assertEquals(listOf(ShareRow.Side.ULA, ShareRow.Side.ULA, ShareRow.Side.ULA,
            ShareRow.Side.THANIYA, ShareRow.Side.THANIYA, ShareRow.Side.THANIYA), apart.rows.map { it.side })
        val sum = apart.rows.fold(Fraction.ZERO) { a, x -> a + x.share }
        assertTrue("الصفوفُ تستوعب التركة: $sum", sum.n == 1L && sum.d == 1L)
        // والمقارنةُ تُحمل: الحنفيّةُ يحجبون الأختَ بالجدّ فيختلف نصيبُ البنت والأب
        assertNotNull(r.munasakha!!.compare)
    }

    @Test
    fun munasakhaDividesTheMoneyByTheJamiaAndHoldsWhatAwaitsConsent() {
        // المغني: امرأةٌ وبنتٌ وأخ، ثمّ ماتت البنت عن زوجٍ وأمٍّ (هي الزوجة) وابنتين — الجامعة 104؛ والتركة 1040
        val input = CalcInput(mapOf(Heir.WIFE to 1, Heir.DAUGHTER to 1, Heir.FULL_BROTHER to 1), gross = "1040",
            munasakha = MunasakhaInput(Heir.DAUGHTER, mapOf(Heir.HUSBAND to 1, Heir.MOTHER to 1, Heir.DAUGHTER to 2),
                same = mapOf(Heir.MOTHER to Heir.WIFE)))
        val r = report(input)
        assertEquals(104L, r.munasakha!!.result!!.jamia)
        // الزوجة (وهي الأمّ في الثانية): 13 + 8 = 21 سهماً = 210.00؛ والأخ 39 = 390.00؛ والزوج 12؛ ولكلّ بنتٍ 16
        val wife = r.rows.single { it.heir == Heir.WIFE }
        assertEquals(21L, wife.siham)
        assertEquals(BigFraction.of(21_000), wife.amount)
        assertEquals(BigFraction.of(39_000), r.rows.single { it.heir == Heir.FULL_BROTHER }.amount)
        val daughters = r.rows.single { it.side == ShareRow.Side.THANIYA && it.heir == Heir.DAUGHTER }
        assertEquals(2, daughters.count)
        assertEquals(BigFraction.of(16_000), daughters.perHead)
        assertEquals(BigFraction.of(104_000), r.rows.mapNotNull { it.amount }.sumExact())
        assertTrue(ReportFormat("en", fake).tarikaLines(r).any { plain(it) == "faraid_r_m_heritable" })
        // ووصيّةٌ لأجنبيٍّ 500 فوق ثلث 1040: يُنفَّذ الثلث، والموقوفُ يُبيَّن ما يُزاد لكلّ صفٍّ منه إن رُدّ بسهام الجامعة
        val w = report(input.copy(wasaya = listOf(WasiyyaInput("500"))))
        val mawquf = w.tarika!!.mawquf
        assertTrue(mawquf.isPositive)
        assertEquals(mawquf, w.rows.map { (it.refusedPerHead ?: BigFraction.ZERO) * it.count.toLong() }.sumExact())
        assertEquals(mawquf * BigFraction.of(21, 104), w.rows.single { it.heir == Heir.WIFE }.refusedPerHead)
        val lines = ReportFormat("en", fake).tarikaLines(w).map(::plain)
        assertTrue(lines.any { it.startsWith("faraid_r_mawquf_ijaza(") })
        assertTrue(lines.any { it.startsWith("  faraid_r_refused_line(faraid_r_row_both(") })
    }

    @Test
    fun munasakhaDeclaresWhatItCannotSettleAndComparesTheSchools() {
        // بلا مذهب: الجدُّ مع الأخت في الثانية موضعُ خلاف ⇒ يُعلن بسببه، والمقارنةُ تحسبها بكلّ مذهب
        val r = report(mamuniyya.copy(madhhab = null))
        assertEquals("faraid_r_m_thaniya_unsupported", r.unsupported)
        assertEquals(listOf("faraid_step_unsupported_jadd_ma_al_ikhwa"), r.unsupportedArgs)
        assertTrue(r.rows.isEmpty())
        val c = r.munasakha!!.compare!!
        // الحنفيّة: الجامعة 18 — الأب 3 + الجدّ 5 = 8/18، والأمّ 3 + 1 = 4/18، والبنت 6 + 0 = 6/18؛ والثلاثة: 19 · 12 · 23 من 54
        assertEquals(listOf(true, true, false), c.differs)   // البنت · الأب · الأم (الأمُّ 2/9 عند الكلّ)
        assertEquals(Fraction(4, 9), c.cells[1].getValue(Madhhab.HANAFI).share)
        assertEquals(Fraction(19, 54), c.cells[1].getValue(Madhhab.HANBALI).share)
        assertEquals(Fraction(1, 3), c.cells[0].getValue(Madhhab.HANAFI).share)
        assertTrue("khilaf:jadd_yahjub_al_ikhwa" in c.causes && "khilaf:jadd_muqasama" in c.causes)
        assertTrue(c.laSahm.isEmpty())
        // والأولى نفسُها بلا مذهبٍ في موضع خلاف ⇒ تُعلن برمزها
        val u1 = report(CalcInput(mapOf(Heir.GRANDFATHER to 1, Heir.FULL_BROTHER to 1, Heir.FULL_SISTER to 1),
            munasakha = MunasakhaInput(Heir.FULL_BROTHER, mapOf(Heir.SON to 1))))
        assertEquals("faraid_step_unsupported_jadd_ma_al_ikhwa", u1.unsupported)
        assertNotNull(u1.munasakha!!.compare)
    }

    @Test
    fun aDeceasedHeirWithNoShareMeansNoMunasakha() {
        // أخٌ محجوبٌ بالابن مات قبل القسمة: لا سهمَ له في الأولى ⇒ لا مناسخة، وتُقسم الأولى وحدها ويُقال ذلك
        val r = report(CalcInput(mapOf(Heir.SON to 1, Heir.FULL_BROTHER to 1), munasakha = MunasakhaInput(Heir.FULL_BROTHER, mapOf(Heir.SON to 2))))
        assertTrue(r.munasakha!!.laSahm)
        assertNull(r.unsupported)
        assertEquals(Fraction.ONE, row(r, Heir.SON).share)
        assertEquals("faraid_r_m_la_sahm(faraid_heir_full_brother)", plain(ReportFormat("en", fake).laSahmLine(r)!!))
        assertEquals("faraid_step_munasakha_la_sahm", r.steps.last().textKey)
        // وأمُّ الأب مع الأب: ترث عند الحنابلة وحدهم ⇒ لا مناسخةَ بموتها عند الثلاثة، والمقارنةُ تقول ذلك
        val g = report(CalcInput(mapOf(Heir.FATHER to 1, Heir.GRANDMOTHER_PAT to 1, Heir.SON to 1), madhhab = Madhhab.HANBALI,
            munasakha = MunasakhaInput(Heir.GRANDMOTHER_PAT, mapOf(Heir.SON to 1), same = mapOf(Heir.SON to Heir.FATHER))))
        assertTrue(!g.munasakha!!.laSahm)
        assertEquals(listOf(Madhhab.HANAFI, Madhhab.MALIKI, Madhhab.SHAFII), g.munasakha!!.compare!!.laSahm)
    }

    @Test
    fun munasakhaInputsAreCheckedWithReasons() {
        val base = mapOf(Heir.WIFE to 1, Heir.SON to 2)
        assertEquals(listOf("faraid_err_munasakha_who", "faraid_err_munasakha_heirs"),
            check(CalcInput(base, munasakha = MunasakhaInput())).munasakhaErrors.map { it.key })
        assertTrue(!check(CalcInput(base, munasakha = MunasakhaInput())).ok)
        // ميّتٌ ليس من ورثة الأولى (حُذف بعد اختياره) كمَن لم يُختر
        assertEquals("faraid_err_munasakha_who",
            check(CalcInput(base, munasakha = MunasakhaInput(Heir.FATHER, mapOf(Heir.SON to 1)))).munasakhaErrors.single().key)
        // ورثةُ الثاني المحالون (زوجٌ وزوجة) يُشرحون كورثة الأولى
        assertEquals("faraid_err_husband_wife",
            check(CalcInput(base, munasakha = MunasakhaInput(Heir.SON, mapOf(Heir.HUSBAND to 1, Heir.WIFE to 1)))).munasakhaErrors.single().key)
        // ومع مجهول الحال لا تُحسب
        assertTrue(check(CalcInput(base + (Heir.HAML to 1), munasakha = MunasakhaInput(Heir.SON, mapOf(Heir.SON to 1))))
            .munasakhaErrors.any { it.key == "faraid_err_munasakha_majhul" })
        // «هو نفسُه»: أخوان شقيقان للميّت، والباقي من الأبناء في الأولى واحد ⇒ خطأٌ مشروح
        val over = check(CalcInput(base, munasakha = MunasakhaInput(Heir.SON, mapOf(Heir.FULL_BROTHER to 2), mapOf(Heir.FULL_BROTHER to Heir.SON))))
        assertEquals(Msg("faraid_err_munasakha_same", listOf("faraid_heir_son", "1")), over.munasakhaErrors.single())
        // والمحالُ جنساً لا يُعرض ولا يُعتبر: الأمُّ في الثانية لا تكون إلا الزوجةَ هنا، والأختُ لا تكون الابن
        assertEquals(listOf(Heir.WIFE), sameCandidates(base, Heir.SON, Heir.MOTHER))
        assertTrue(validSame(base, MunasakhaInput(Heir.SON, mapOf(Heir.FULL_SISTER to 1), mapOf(Heir.FULL_SISTER to Heir.SON))).isEmpty())
        // وصحيحٌ: ابنٌ مات عن أمّه (الزوجة) وأخيه (الابن الباقي) وبنته
        assertTrue(check(CalcInput(base, munasakha = MunasakhaInput(Heir.SON, mapOf(Heir.MOTHER to 1, Heir.FULL_BROTHER to 1, Heir.DAUGHTER to 1),
            mapOf(Heir.MOTHER to Heir.WIFE, Heir.FULL_BROTHER to Heir.SON)))).ok)
    }

    @Test
    fun munasakhaShareTextHasItsSectionsInOrder() {
        val text = ReportFormat("en", fake).text(report(mamuniyya.copy(gross = "5400")), "student")
        val order = listOf("faraid_r_heirs_line", "faraid_r_munasakha_line", "faraid_r_shares", "faraid_r_siham_both", "faraid_r_m_base",
            "faraid_r_m_jamia", "faraid_r_tarika", "faraid_r_m_heritable", "faraid_steps", "faraid_step_munasakha_tawafuq",
            "faraid_step_munasakha_jamia", "faraid_r_compare", "not_fatwa")
        val at = order.map { text.indexOf(it) }
        assertTrue("كلُّ قسمٍ حاضرٌ بترتيبه: $at\n$text", at.all { it >= 0 } && at == at.sorted())
        val k = ReportFormat("en", fake).text(report(mamuniyya.copy(madhhab = null)), "student")
        assertTrue(k.contains("faraid_r_m_thaniya_unsupported(faraid_step_unsupported_jadd_ma_al_ikhwa)"))
        assertTrue(k.contains("faraid_r_causes("))
    }
}
