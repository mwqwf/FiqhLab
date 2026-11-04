package app.fiqhlab

import android.content.Context
import android.os.Build
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.Plan
import java.time.Duration
import java.time.LocalDate
import java.time.ZonedDateTime
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * فحص خفيف لمسار التفضيلات واللغة واليوم على واجهات Android 24 و25، بلا Compose أو محاكٍ.
 * java.time هنا تعمل على JVM؛ نجاحها وحده لا يثبت إعادة كتابة DEX أو وجود مكتبة desugaring.
 * يلزم قرن النتيجة بـlint وفحص j$.time في ناتج Android الفعلي، وليس هذا اختبار جهاز.
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [24, 25], qualifiers = "en-rUS")
@GraphicsMode(GraphicsMode.Mode.LEGACY)
class AndroidCompatibilityTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()

    @Before fun reset() {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
    }

    @Test fun startupPreferencesAndDailyQuotaRoundTripOnSupportedOldApis() {
        assertTrue(Build.VERSION.SDK_INT in 24..25)
        val prefs = Prefs(ctx)
        assertFalse(prefs.onboarded)
        assertEquals(Plan.FREE, prefs.plan)
        assertTrue(prefs.learner().isEmpty())
        prefs.lang = "ar"
        prefs.lens = "expert"
        val ui = UiState(prefs)
        assertEquals("ar", ui.lang)
        assertEquals("student", ui.allowedLens)

        val before = LocalDate.now().toEpochDay()
        val day = today()
        val after = LocalDate.now().toEpochDay()
        assertTrue(day in before..after)
        assertEquals(0, prefs.doneToday(day))
        prefs.countExercise(day)
        assertEquals(1, Prefs(ctx).doneToday(day))
        assertEquals(0, prefs.doneToday(day + 1))

        // نفس واجهات الوقت المستعملة عند انتظار بداية اليوم التالي في شاشة المختبر والخريطة.
        val now = ZonedDateTime.now()
        val next = now.toLocalDate().plusDays(1).atStartOfDay(now.zone)
        assertTrue(Duration.between(now, next).toMillis() > 0)
        prefs.lang = "en"
        prefs.lens = "simple"
        ui.reload()
        assertEquals("en", ui.lang)
        assertEquals("simple", ui.allowedLens)
        assertEquals(1L, ui.learnerRevision)
    }

    @Test fun localizedResourcesRemainUsableWhenSwitchingArabicEnglishArabic() {
        val prefs = Prefs(ctx)
        val ui = UiState(prefs)
        for (lang in listOf("ar", "en", "ar")) {
            prefs.lang = lang
            ui.reload()
            val localized = ctx.localized(ui.lang)
            assertEquals(lang, localized.resources.configuration.locales[0].language)
            assertTrue(localized.getString(R.string.tab_lab).isNotBlank())
            assertTrue(localized.resources.getQuantityString(R.plurals.masail_count, 3, 3).isNotBlank())
        }
        assertNotEquals(ctx.localized("ar").getString(R.string.tab_lab),
            ctx.localized("en").getString(R.string.tab_lab))
    }
}
