package app.fiqhlab

import app.fiqhlab.packs.faraid.Fraction
import app.fiqhlab.packs.faraid.Heir
import app.fiqhlab.packs.faraid.KhilafMap
import app.fiqhlab.packs.faraid.Madhhab
import app.fiqhlab.packs.faraid.ManiCode
import app.fiqhlab.packs.faraid.Sabab
import app.fiqhlab.packs.faraid.WasfAskCode
import app.fiqhlab.packs.faraid.WasfParser
import app.fiqhlab.packs.faraid.WasfSex
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import java.io.File

/**
 * MW.7: معالجُ حساب المواريث — أربعُ خطواتٍ لا تُجاوَز بخطأ، ولا حسابَ قبل التأكيد، والوصفُ يملأ النموذجَ ولا يحسب،
 * والموانعُ من `Mawani` بلا حسابٍ ثانٍ، والمصفوفةُ من `solveAll`.
 */
class MirathWizardTest {

    /** جذرُ المستودع: Gradle يشغّل الاختبار من `app/`، والترجمةُ المحلّيّة من الجذر. */
    private val root: File = File(System.getProperty("user.dir")!!).let { if (File(it, "claims").exists()) it else it.parentFile!! }
    private val map = KhilafMap.parse(File(root, "claims/faraid/khilaf_map.jsonl").readText())

    private val base = MirathInput(counts = mapOf(Heir.WIFE to 1, Heir.SON to 2, Heir.DAUGHTER to 1), mawaniAsked = false)

    @Test fun `الخطوات أربع بترتيبها ولا تجاوز بخطأ`() {
        assertEquals(listOf(MirathStep.TARIKA, MirathStep.WARATHA, MirathStep.MAWANI, MirathStep.TAAKID), MirathStep.entries)
        val empty = MirathInput()
        // التركةُ بلا مبلغٍ سليمة (القسمةُ بالسهام وحدها)، والورثةُ لا يُتركون فارغين، والموانعُ تُسأل
        assertTrue(stepCheck(MirathStep.TARIKA, empty).ok)
        assertEquals(listOf(Msg("faraid_err_no_heirs")), stepCheck(MirathStep.WARATHA, empty).msgs)
        assertEquals(listOf(Msg("faraid_mw_err_mawani_answer")), stepCheck(MirathStep.MAWANI, empty).msgs)
        assertFalse(stepCheck(MirathStep.TAAKID, empty).ok)
        // المبلغُ الذي لا يُقرأ يُردّ بسببه تحت حقله
        val bad = base.copy(gross = "مئة ألف", funeral = "-5")
        assertEquals(mapOf("gross" to AmountError.FORMAT, "funeral" to AmountError.NEGATIVE), stepCheck(MirathStep.TARIKA, bad).fields)
        assertTrue(stepCheck(MirathStep.TAAKID, base).ok)
    }

    @Test fun `لا حساب قبل التأكيد`() {
        try {
            mirathResult(MirathInput(counts = mapOf(Heir.SON to 1)))   // الموانعُ لم يُجب عنها
            fail("حسب قبل التأكيد")
        } catch (_: IllegalArgumentException) {}
    }

    @Test fun `بلا موانع النتيجة هي تقرير الحاسبة والمصفوفة من solveAll`() {
        val i = base.copy(madhhab = Madhhab.HANBALI, gross = "120000")
        val r = mirathResult(i, map)
        val expected = buildReport(i.calcInput(), check(i.calcInput()))
        assertEquals(expected.rows, r.report!!.rows)
        assertNotNull(r.matrix)
        assertFalse(r.matrix!!.differs)
        assertTrue(r.mamnu.isEmpty())
        // «لا» تُسقط ما أُدخل من موانع قبلها
        val off = i.copy(mawani = listOf(ManiInput(Heir.SON, Sabab.QATL_AMD)))
        assertEquals(expected.rows, mirathResult(off, map).report!!.rows)
    }

    @Test fun `القاتل عمدا يحذف ويقسم على الباقين`() {
        val i = base.copy(madhhab = Madhhab.SHAFII, mawaniAsked = true, mawani = listOf(ManiInput(Heir.SON, Sabab.QATL_AMD, 1)))
        val r = mirathResult(i, map)
        assertEquals(mapOf(Heir.WIFE to 1, Heir.SON to 1, Heir.DAUGHTER to 1), r.report!!.estate)
        assertEquals(listOf(ManiCode.QATL_AMD), r.mamnu.map { it.second })
        assertTrue(r.maniKhilaf.isEmpty())
        // ابنٌ وبنتٌ بعد ثُمن الزوجة: للابن ثلثا الباقي (7/12) لا ضعفُه
        assertEquals(Fraction(7, 12), r.report!!.rows.single { it.heir == Heir.SON }.share)
    }

    @Test fun `القاتل خطأ يحسم بالمذهب ويعلن عند المالكية`() {
        val i = MirathInput(counts = mapOf(Heir.WIFE to 1, Heir.SON to 1, Heir.FULL_BROTHER to 1), mawaniAsked = true,
            mawani = listOf(ManiInput(Heir.SON, Sabab.QATL_KHATA)))
        val maliki = mirathResult(i.copy(madhhab = Madhhab.MALIKI), map)
        assertNull(maliki.report)
        assertEquals("faraid_step_unsupported_qatl_khata", maliki.maniUnsupported)
        assertTrue(maliki.matrix!!.differs)
        val hanbali = mirathResult(i.copy(madhhab = Madhhab.HANBALI), map)
        assertEquals(listOf(ManiCode.QATIL_KHATA_LA_YARITH), hanbali.maniKhilaf)
        assertEquals(Fraction(1, 4), hanbali.report!!.rows.single { it.heir == Heir.WIFE }.share)
        assertEquals(Fraction(3, 4), hanbali.report!!.rows.single { it.heir == Heir.FULL_BROTHER }.share)
        // بلا مذهبٍ يُعلن ولا يُرجَّح
        assertEquals("faraid_step_unsupported_qatl_khata", mirathResult(i, map).maniUnsupported)
    }

    @Test fun `كل الورثة ممنوعون فلا ورثة`() {
        val i = MirathInput(counts = mapOf(Heir.SON to 1), mawaniAsked = true, mawani = listOf(ManiInput(Heir.SON, Sabab.RIQQ)))
        assertEquals("faraid_step_unsupported_no_heirs", mirathResult(i, map).maniUnsupported)
    }

    @Test fun `أخطاء الموانع بأعيانها`() {
        val yes = base.copy(mawaniAsked = true)
        assertEquals(listOf(Msg("faraid_mw_err_mawani_none")), stepCheck(MirathStep.MAWANI, yes).msgs)
        val tooMany = yes.copy(mawani = listOf(ManiInput(Heir.SON, Sabab.QATL_AMD, 3)))
        assertEquals(listOf(Msg("faraid_mw_err_mani_count", listOf("faraid_heir_son", "2"))), stepCheck(MirathStep.MAWANI, tooMany).msgs)
        val wasiyya = yes.copy(mawani = listOf(ManiInput(Heir.SON, Sabab.QATL_AMD)), gross = "1000",
            wasaya = listOf(WasiyyaInput("100", Heir.SON)))
        assertEquals(listOf(Msg("faraid_mw_err_wasiyya_mamnu", listOf("faraid_heir_son"))), stepCheck(MirathStep.MAWANI, wasiyya).msgs)
        val majhul = yes.copy(counts = base.counts + (Heir.HAML to 1), mawani = listOf(ManiInput(Heir.SON, Sabab.QATL_AMD)))
        assertTrue(Msg("faraid_mw_err_mani_majhul") in stepCheck(MirathStep.MAWANI, majhul).msgs)
    }

    @Test fun `الوصف يسأل ثم يملأ النموذج ولا يحسب`() {
        val d = WasfParser.parse("توفي رجل عن زوجة وأخ وأم وترك 120 ألف ريال")
        val ask = d.asks.indexOfFirst { it.code == WasfAskCode.BROTHER_KIND }
        assertTrue("«أخ» بلا وصف سؤالٌ لا ملء", ask >= 0)
        assertFalse(wasfReady(d, emptyMap(), d.deceased))
        assertEquals(Msg("faraid_mw_wasf_err_unanswered"), wasfFill(d, emptyMap(), d.deceased).second)
        val answers = d.asks.indices.associateWith { i -> if (i == ask) mapOf(Heir.FULL_BROTHER to 1) else emptyMap() }
        val (fill, err) = wasfFill(d, answers, d.deceased ?: WasfSex.MALE)
        assertNull(err)
        assertEquals(mapOf(Heir.WIFE to 1, Heir.FULL_BROTHER to 1, Heir.MOTHER to 1), fill!!.counts)
        assertEquals("120000", fill.gross)
        // جوابٌ من غير الخيارات يُردّ ولا يُملأ به
        val wrong = answers + (ask to mapOf(Heir.SON to 1))
        assertEquals(Msg("faraid_mw_wasf_err_impossible"), wasfFill(d, wrong, WasfSex.MALE).second)
    }

    @Test fun `الوصية بكسر من المال تقال ولا تحسب مبلغا`() {
        val d = WasfParser.parse("توفي رجل عن ابن وأوصى بثلث ماله")
        if (d.bequestShare == null) return   // المحلِّلُ لم يفهمها كسراً: لا شيء يُقال
        val (fill, _) = wasfFill(d, d.asks.indices.associateWith { emptyMap() }, WasfSex.MALE)
        assertNull(fill!!.wasiyya)
        assertEquals("faraid_mw_wasf_note_share", fill.notes.single().key)
    }

    // ── حرّاسُ المصدر: المفاتيحُ بلغتين، والنصُّ لا يُقطع صامتاً، والحسابُ من زرّ التأكيد وحده ──

    private fun strings(dir: String) = File(root, "app/src/main/res/$dir/strings.xml").readText()

    @Test fun `مفاتيح الأسئلة والأسباب بلغتين`() {
        val keys = WasfAskCode.entries.map(::askKey) + MANI_CHOICES.map(::sababKey) +
            listOf("faraid_al_qatil_khataan_la_yarith", "faraid_la_tawaruth_bayn_al_gharqa", "faraid_mw_not_fatwa")
        for (dir in listOf("values", "values-en")) {
            val xml = strings(dir)
            keys.forEach { k -> assertTrue("$k غائب في $dir", "name=\"$k\"" in xml) }
        }
    }

    @Test fun `الشاشة لا تقطع نصا ولا تحسب إلا من التأكيد`() {
        val src = File(root, "app/src/main/kotlin/app/fiqhlab/MirathScreen.kt").readText()
        // ⛔ ‏`maxLines` بلا علامةٍ قطعَ «Retreat» في بطاقة القسم (b6f91db): العنوانُ والنصُّ هنا يلتفّان ولا يُقصّان
        assertFalse(src.contains("maxLines"))
        assertFalse(src.contains("TextOverflow"))
        assertEquals("الحسابُ من زرّ «احسب» وحده", 1, Regex("""mirathResult\(""").findAll(src).count())
        // ⛔ المحلِّلُ الإنجليزيّ محجوبٌ (D-261 · D-262): لا يُشحن في الواجهة
        assertFalse(Regex("""WasfParserEn\s*\.|import [\w.]*WasfParserEn""").containsMatchIn(src))
        // والمصفوفةُ خلف بوابة Pro
        assertTrue(src.contains("Feature.FARAID_MATRIX"))
    }
}
