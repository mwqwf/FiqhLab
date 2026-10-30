package app.fiqhlab

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.packs.faraid.Heir
import app.fiqhlab.packs.faraid.Jiha
import app.fiqhlab.packs.faraid.Madhhab
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

/**
 * نصُّ المشاركة بالموارد الحقيقيّة: كلُّ مفتاحٍ يُترجم (لا يبقى رمزٌ خامّ)، ولا حرفَ لاتينيّاً في
 * التقرير العربيّ (INV-11)، والإنذارُ و«ليست فتوى» يُشاركان معه.
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class FaraidReportTextTest {

    private fun text(lang: String, input: CalcInput, lens: String = "expert"): String {
        val ctx = ApplicationProvider.getApplicationContext<Context>().localized(lang)
        val c = check(input)
        assertTrue("مدخلٌ سليم: ${c.fieldErrors} ${c.heirErrors}", c.ok)
        return ReportFormat(lang, keyResolver(ctx)).text(buildReport(input, c), lens)
    }

    private val cases = listOf(
        // بمبلغٍ ودينٍ وتجهيزٍ ووصيّتين (لأجنبيٍّ زائدةٍ على الثلث، ولوارث) وأخٍ محجوب
        CalcInput(mapOf(Heir.WIFE to 1, Heir.SON to 1, Heir.DAUGHTER to 2, Heir.FULL_BROTHER to 1), gross = "120000",
            funeral = "3000", debts = "9000", wasaya = listOf(WasiyyaInput("40000"), WasiyyaInput("5000", Heir.SON))),
        // خلافُ الجدّ والإخوة بلا مذهب: امتناعٌ معلَن ومقارنة
        CalcInput(mapOf(Heir.WIFE to 1, Heir.GRANDFATHER to 1, Heir.FULL_BROTHER to 1), gross = "80000"),
        // العول، والردّ عند الحنابلة، وبيتُ المال عند المالكية
        CalcInput(mapOf(Heir.HUSBAND to 1, Heir.FULL_SISTER to 2, Heir.MOTHER to 1)),
        CalcInput(mapOf(Heir.MOTHER to 1, Heir.DAUGHTER to 1), madhhab = Madhhab.HANBALI),
        CalcInput(mapOf(Heir.MOTHER to 1, Heir.DAUGHTER to 1), madhhab = Madhhab.MALIKI, gross = "1000"),
        // الحملُ بالتقدير، والمفقود، والخنثى
        CalcInput(mapOf(Heir.WIFE to 1, Heir.FATHER to 1, Heir.HAML to 1), madhhab = Madhhab.HANBALI, jiha = Jiha.WALAD, gross = "100"),
        CalcInput(mapOf(Heir.WIFE to 1, Heir.SON to 1, Heir.MAFQUD to 1), madhhab = Madhhab.SHAFII, mafqud = Heir.SON),
        CalcInput(mapOf(Heir.HUSBAND to 1, Heir.KHUNTHA to 1), madhhab = Madhhab.MALIKI),
        // استغراقُ الدين
        CalcInput(mapOf(Heir.SON to 1), gross = "100", debts = "300"),
        // الدينُ المتعلّقُ بعين التركة: كفت التركةُ الاثنين، ثمّ زاحم التجهيزَ فأُعلن
        CalcInput(mapOf(Heir.WIFE to 1, Heir.SON to 1), gross = "100000", funeral = "5000", debts = "10000", secured = "30000"),
        CalcInput(mapOf(Heir.SON to 1), gross = "1000", funeral = "300", secured = "800"),
        // …وبالمذهب المسمّى يُرتَّبان: المتعلّقُ بالعين أوّلاً (الشافعيّة)، والتجهيزُ أوّلاً (الحنابلة) — D-236
        CalcInput(mapOf(Heir.SON to 1), madhhab = Madhhab.SHAFII, gross = "1000", funeral = "300", secured = "800"),
        CalcInput(mapOf(Heir.SON to 1), madhhab = Madhhab.HANBALI, gross = "1000", funeral = "300", secured = "800"),
        // المناسخة: المأمونيّة بروابط «هو نفسُه» وبمبلغ، وبلا مذهب (امتناعٌ ومقارنة)، وميّتٌ لا سهمَ له
        CalcInput(mapOf(Heir.FATHER to 1, Heir.MOTHER to 1, Heir.DAUGHTER to 2), madhhab = Madhhab.HANBALI, gross = "5400",
            munasakha = MunasakhaInput(Heir.DAUGHTER, mapOf(Heir.GRANDFATHER to 1, Heir.GRANDMOTHER_PAT to 1, Heir.FULL_SISTER to 1),
                mapOf(Heir.GRANDFATHER to Heir.FATHER, Heir.GRANDMOTHER_PAT to Heir.MOTHER, Heir.FULL_SISTER to Heir.DAUGHTER))),
        CalcInput(mapOf(Heir.FATHER to 1, Heir.MOTHER to 1, Heir.DAUGHTER to 2),
            munasakha = MunasakhaInput(Heir.DAUGHTER, mapOf(Heir.GRANDFATHER to 1, Heir.GRANDMOTHER_PAT to 1, Heir.FULL_SISTER to 1))),
        CalcInput(mapOf(Heir.FATHER to 1, Heir.GRANDMOTHER_PAT to 1, Heir.SON to 1), madhhab = Madhhab.SHAFII,
            munasakha = MunasakhaInput(Heir.GRANDMOTHER_PAT, mapOf(Heir.SON to 1), mapOf(Heir.SON to Heir.FATHER))),
        // المغني (104): وصيّةٌ فوق الثلث، فالموقوفُ يُبيَّن لكلّ صفٍّ من الجامعة؛ وفي الثانية بيتُ مالٍ عند الشافعيّة
        CalcInput(mapOf(Heir.WIFE to 1, Heir.DAUGHTER to 1, Heir.FULL_BROTHER to 1), gross = "1040", wasaya = listOf(WasiyyaInput("500")),
            munasakha = MunasakhaInput(Heir.DAUGHTER, mapOf(Heir.HUSBAND to 1, Heir.MOTHER to 1, Heir.DAUGHTER to 2), mapOf(Heir.MOTHER to Heir.WIFE))),
        CalcInput(mapOf(Heir.FATHER to 1, Heir.MOTHER to 1, Heir.DAUGHTER to 2), madhhab = Madhhab.SHAFII, gross = "900",
            wasaya = listOf(WasiyyaInput("600")),
            munasakha = MunasakhaInput(Heir.DAUGHTER, mapOf(Heir.MAT_GRANDFATHER to 1, Heir.GRANDMOTHER_MAT to 1, Heir.FULL_SISTER to 1))),
    )

    @Test
    fun arabicReportHasNoLatinAndNoRawKeys() {
        for (input in cases) {
            val t = text("ar", input)
            val latin = Regex("[A-Za-z]").findAll(t).map { it.value }.toList()
            assertTrue("حرفٌ لاتينيٌّ في التقرير العربيّ ${latin.distinct()}:\n$t", latin.isEmpty())
            assertTrue(t.contains("ليست فتوى") && t.contains("تجريبي"))
            // ولا رقمَ لاتينيّاً: الأرقامُ مشرقيّة
            assertFalse("رقمٌ لاتينيّ:\n$t", Regex("[0-9]").containsMatchIn(t))
        }
    }

    @Test
    fun englishReportResolvesEveryKey() {
        for (input in cases) {
            val t = text("en", input)
            assertFalse("مفتاحٌ لم يُترجم:\n$t", Regex("""\b(faraid|madhhab|khilaf|tarika)_[a-z_]+""").containsMatchIn(t))
            assertTrue(t.contains("Shares of the heirs") || t.contains("choose a school") || t.contains("Choose a school") ||
                t.contains("consume"))
        }
    }
}
