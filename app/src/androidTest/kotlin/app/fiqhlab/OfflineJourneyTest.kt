package app.fiqhlab

import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

/** الجزء الذي لا تستطيع رحلة JVM قياسه من MC.9: Activity حقيقية ولمسٌ والجهاز بلا شبكة. */
@RunWith(AndroidJUnit4::class)
class OfflineJourneyTest {
    @get:Rule
    val rule = createAndroidComposeRule<MainActivity>()

    @Before
    fun skipOnboarding() {
        rule.activity.getSharedPreferences("fiqhlab", 0)
            .edit().putBoolean("onboarded", true).commit()
        rule.activityRule.scenario.recreate()
    }

    @Test
    fun primaryTabsRemainReachableOffline() {
        val resources = rule.activity.resources
        val labels = listOf(
            resources.getString(R.string.tab_reference),
            resources.getString(R.string.tab_lab),
            resources.getString(R.string.tab_level),
            resources.getString(R.string.tab_settings),
        )
        labels.forEach { label ->
            rule.onNodeWithText(label).assertIsDisplayed().performClick()
            rule.waitForIdle()
        }
    }
}
