package app.fiqhlab

import android.content.Context
import androidx.compose.foundation.layout.Column
import androidx.compose.material3.Text
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.test.assertTextEquals
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.packs.faraid.Heir
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** تبديل الموارد داخل التركيب نفسه، بلا إعادة تشغيل النشاط أو تغيير لغة النظام. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "en-rUS-w411dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class LocalizedResourcesTest {
    @get:Rule val compose = createComposeRule()

    @Test fun arabicEnglishArabicUpdatesStringsPluralsAndDigits() = verifySwitches(localizeContext = true)

    // يلتقط الرجوع إلى موارد السياق أو LocalConfiguration بدلاً من الموارد المزوَّدة.
    @Test fun providedResourcesOverrideTheSystemContextLanguage() = verifySwitches(localizeContext = false)

    private fun verifySwitches(localizeContext: Boolean) {
        val base = ApplicationProvider.getApplicationContext<Context>().localized("en")
        var lang by mutableStateOf("ar")
        compose.setContent {
            val localized = remember(lang) { base.localized(lang) }
            CompositionLocalProvider(
                LocalContext provides if (localizeContext) localized else base,
                LocalResources provides localized.resources,
            ) {
                FiqhTheme(dark = false, lang = lang) {
                    Column {
                        Text(stringResource(R.string.tab_lab), Modifier.testTag("localized_title"))
                        Text(pluralResource(R.plurals.masail_count, 3), Modifier.testTag("localized_plural"))
                        HeirCounter(Heir.SON, 3) {}
                    }
                }
            }
        }
        for (next in listOf("ar", "en", "ar")) {
            compose.runOnIdle { lang = next }
            val expected = base.localized(next).resources
            compose.onNodeWithTag("localized_title").assertTextEquals(expected.getString(R.string.tab_lab))
            compose.onNodeWithTag("localized_plural").assertTextEquals(expected.getQuantityString(R.plurals.masail_count, 3, 3))
            compose.onNodeWithText(if (next == "ar") "٣" else "3").assertExists()
        }
    }
}
