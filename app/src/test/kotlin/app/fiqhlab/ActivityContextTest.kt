package app.fiqhlab

import androidx.activity.ComponentActivity
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertSame
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.Robolectric
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import androidx.test.core.app.ApplicationProvider

/**
 * تدقيق Play 2026-09-30: السياقُ المترجم الذي تراه الشاشاتُ يجب أن يصل إلى النشاط الحقيقيّ،
 * وإلا لم يُفتح مسارُ الشراء، وأسقط `startActivity` التطبيقَ (التصدير وإدارة الاشتراك).
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class ActivityContextTest {

    @Test
    fun localizedContextStillReachesTheActivity() {
        val activity = Robolectric.buildActivity(ComponentActivity::class.java).setup().get()
        val ar = activity.localized("ar")
        assertSame("السياق المترجم فقد النشاط", activity, ar.findActivity())
        // ويبقى مترجماً: لغةُ الموارد لغةُ التطبيق لا لغةُ الجهاز
        assertEquals("ar", ar.resources.configuration.locales[0].language)
        assertEquals("en", activity.localized("en").resources.configuration.locales[0].language)
    }

    @Test
    fun noActivityOutsideOne() {
        // لقطاتُ Robolectric تركّب الشاشات بلا نشاط: لا انهيار، بل null
        assertNull(ApplicationProvider.getApplicationContext<android.content.Context>().localized("ar").findActivity())
    }
}
