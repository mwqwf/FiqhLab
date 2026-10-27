package app.fiqhlab

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.packs.zakat.Awjuh
import app.fiqhlab.packs.zakat.Madhhab
import app.fiqhlab.packs.zakat.Umlat
import app.fiqhlab.packs.zakat.WahdaWazn
import app.fiqhlab.packs.zakat.ZakatExplain
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import java.io.File

/**
 * نصُّ تقرير الزكاة بالموارد الحقيقيّة: كلُّ مفتاحٍ يطلبه المحرّكُ له نصُّه في اللغتين، ولا حرفَ لاتينيّاً
 * ولا رقمَ لاتينيّاً في التقرير العربيّ (INV-11) — ومنه أسماءُ العملات كلِّها — والإنذارُ و«ليست فتوى»
 * يُشاركان معه.
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class ZakatReportTextTest {

    private fun fmt(lang: String): ZakatFormat {
        val ctx = ApplicationProvider.getApplicationContext<Context>().localized(lang)
        return ZakatFormat(lang, keyResolver(ctx))
    }

    private fun text(lang: String, f: ZakatForm): String {
        val c = checkZakat(f)
        assertTrue("مدخلٌ سليم: ${c.fieldErrors}", c.ok)
        return fmt(lang).text(buildZakatReport(f, c.input!!, allowUnbound = true))
    }

    private val w = mapOf(Awjuh.MITHQAL_GRAMS.key to "G4_25", Awjuh.DIRHAM_GRAMS.key to "G2_975")

    private val cases = listOf(
        // ذهبٌ عيار 21 بالأونصة وحليٌّ، ونقدٌ بثلاث عملات، وغنمٌ وفطرة — الحنابلة (والمقارنةُ تُحمل للحليّ)
        ZakatForm(umla = "SAR", madhhab = Madhhab.HANBALI,
            naqd = listOf(MablaghIn("20000"), MablaghIn("1000", "USD"), MablaghIn("500", "EUR")),
            sarf = mapOf("USD" to "3.75", "EUR" to "4.1"),
            dhahab = listOf(QitaIn("4", WahdaWazn.OUNCE_TROY, "21"), QitaIn("30", naqawa = "750", bilAlf = true, huliy = true)),
            asarDhahab = MablaghIn("300"), asarFidda = MablaghIn("3"), ghanam = AnamIn("45"), nufus = "5", awjuh = w),
        // الدينارُ الكويتيّ بثلاث خانات، وأسهمٌ ومشفّرةٌ بالدولار
        ZakatForm(umla = "KWD", naqd = listOf(MablaghIn("12345.678")), asarDhahab = MablaghIn("25"),
            ashum = listOf(HaqibaIn("2000", "USD", lilTijara = true)), crypto = listOf(HaqibaIn("1500", "USD")), sarf = mapOf("USD" to "0.307"),
            awjuh = w + mapOf(Awjuh.NISAB_NAQD.key to "DHAHAB", Awjuh.WAQAS_NAQD.key to "HISAB", Awjuh.DAMM.key to "DAMM_BIL_QIMA",
                Awjuh.CRYPTO.key to "NAQD", Awjuh.ASHUM.key to "URUD")),
        // سعرُ صرفٍ ناقص، ثمّ سعرُ ذهبٍ ناقص: يُعلن كلٌّ بعينه
        ZakatForm(umla = "USD", naqd = listOf(MablaghIn("100", "EUR")), dhahab = listOf(QitaIn("100", naqawa = "24"))),
        ZakatForm(umla = "SAR", dhahab = listOf(QitaIn("100", naqawa = "24")), awjuh = w + (Awjuh.WAQAS_NAQD.key to "HISAB")),
        // بلا مذهب: خلافٌ موقوف، وزروعٌ وإبلٌ وركاز بالحنفيّة
        ZakatForm(umla = "EGP", naqd = listOf(MablaghIn("90000")), dhahab = listOf(QitaIn("100", naqawa = "18"))),
        ZakatForm(umla = "JPY", madhhab = Madhhab.HANAFI, zuru = listOf(ZarIn("900"), ZarIn("50", saqy = Saqy.MUKHTALAT, nisba = "30")),
            ibil = AnamIn("130"), baqar = AnamIn("50"), rikaz = listOf(MablaghIn("100000")), nufus = "3", fitrBurr = true),
        // بلا عملة تقرير: القيمُ دقيقةٌ بلا تقريب
        ZakatForm(rikaz = listOf(MablaghIn("1000")), madhhab = Madhhab.MALIKI),
    )

    @Test
    fun arabicReportHasNoLatinAndNoRawKeys() {
        for (f in cases) {
            val t = text("ar", f)
            val latin = Regex("[A-Za-z]").findAll(t).map { it.value }.toList()
            assertTrue("حرفٌ لاتينيٌّ في التقرير العربيّ ${latin.distinct()}:\n$t", latin.isEmpty())
            assertTrue(t, t.contains("ليست فتوى") && t.contains("تجريبي"))
            assertFalse("رقمٌ لاتينيّ:\n$t", Regex("[0-9]").containsMatchIn(t))
        }
    }

    @Test
    fun englishReportResolvesEveryKey() {
        for (f in cases) {
            val t = text("en", f)
            assertFalse("مفتاحٌ لم يُترجم:\n$t", Regex("""\b(zakat|madhhab)_[a-z_0-9]+""").containsMatchIn(t))
            assertTrue(t, t.contains("Zakat report") && t.contains("Experimental"))
        }
    }

    /** أسماءُ العملات كلِّها عربيّةٌ في الواجهة العربية: لا رمزَ ISO لاتينيّاً ولا اسمَ لاتينيّاً. */
    @Test
    fun everyCurrencyNameIsArabic() {
        val ar = fmt("ar")
        val bad = Umlat.all().map { it.code to ar.umla(it.code) }.filter { Regex("[A-Za-z]").containsMatchIn(it.second) }
        assertTrue("أسماءٌ لاتينيّة: $bad", bad.isEmpty())
    }

    /** كلُّ مفتاحٍ في `ZakatExplain.allTextKeys()` له نصٌّ في اللغتين، والعربيُّ بلا حرفٍ لاتينيّ. */
    @Test
    fun everyEngineKeyHasBothLanguages() {
        val res = File(System.getProperty("user.dir")!!, "src/main/res")
        fun read(folder: String) = Regex("""<string name="([^"]+)">(.*?)</string>""", RegexOption.DOT_MATCHES_ALL)
            .findAll(File(res, "$folder/strings.xml").readText()).associate { it.groupValues[1] to it.groupValues[2] }
        val ar = read("values")
        val en = read("values-en")
        val keys = ZakatExplain.allTextKeys()
        val missingAr = keys.filter { it !in ar }
        val missingEn = keys.filter { it !in en }
        assertTrue("بلا عربيّة: $missingAr", missingAr.isEmpty())
        assertTrue("بلا إنجليزيّة: $missingEn", missingEn.isEmpty())
        val latin = ar.filterKeys { it.startsWith("zakat_") }.filterValues { Regex("[A-Za-z]").containsMatchIn(it.replace(Regex("%\\d+\\\$[sd]"), "")) }
        assertTrue("حرفٌ لاتينيٌّ في نصٍّ عربيّ: $latin", latin.isEmpty())
    }
}
