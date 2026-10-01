package app.fiqhlab

import android.content.Context
import androidx.compose.ui.test.assertCountEquals
import androidx.compose.ui.test.hasClickAction
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithTag
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.test.core.app.ApplicationProvider
import org.junit.Assert.assertEquals
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

/**
 * قسمُ الخطط في شاشة Pro حين تُرجع الفوترةُ **صفرَ عروض** (منتجاتٌ مسوّدةٌ في Play، أو خطأُ اتصال، أو
 * حسابُ تاجرٍ غيرُ مفعّل): حالةٌ صريحة وزرُّ «أعد المحاولة» وحده — **ولا زرَّ شراءٍ فارغاً أو معطّلاً**
 * يراه مراجعُ Google فيرفض التطبيقَ بحجّة «وظيفة معطّلة / وصف مضلّل».
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class ProPlansTest {

    @get:Rule val compose = createComposeRule()

    private val ctx: Context get() = ApplicationProvider.getApplicationContext()

    private fun show(offers: List<Billing.Offer>, available: Boolean?, retry: () -> Unit = {}) =
        compose.setContent { FiqhTheme(dark = false) { ProPlans(offers, available, buy = {}, retry = retry) } }

    @Test
    fun noOffersShowsAnExplicitStateWithoutBuyButtons() {
        var retried = 0
        show(emptyList(), available = true) { retried++ }
        compose.onNodeWithTag(TAG_PRO_EMPTY).assertExists()
        compose.onNodeWithText(ctx.getString(R.string.pro_no_products)).assertExists()
        compose.onAllNodesWithTag(TAG_PRO_BUY).assertCountEquals(0)
        // لا «استرجاع المشتريات» بجوار «أعد المحاولة»: زرٌّ واحدٌ قابلٌ للنقر في القسم كلّه
        compose.onAllNodes(hasClickAction()).assertCountEquals(1)
        compose.onNodeWithTag(TAG_PRO_RETRY).performClick()
        assertEquals("«أعد المحاولة» يعيد الاستعلام", 1, retried)
    }

    @Test
    fun storeUnavailableSaysSoAndStillHasNoBuyButtons() {
        show(emptyList(), available = false)
        compose.onNodeWithText(ctx.getString(R.string.pro_unavailable)).assertExists()
        compose.onAllNodesWithTag(TAG_PRO_BUY).assertCountEquals(0)
        compose.onNodeWithTag(TAG_PRO_RETRY).assertExists()
    }

    @Test
    fun beforeTheFirstAnswerItIsTheSameExplicitState() {
        // available == null: لم يُجب Play بعد (أو انقطع قبل الإعداد) — لا أزرارَ فارغة ولا انتظارَ صامت
        show(emptyList(), available = null)
        compose.onNodeWithTag(TAG_PRO_EMPTY).assertExists()
        compose.onAllNodesWithTag(TAG_PRO_BUY).assertCountEquals(0)
    }

    @Test
    fun offersShowOneBuyButtonEachAndNoEmptyState() {
        show(
            listOf(
                Billing.Offer("annual", "24.99 US$", "t1", lifetime = false, trial = true, period = "P1Y", trialPeriod = "P7D"),
                Billing.Offer("monthly", "3.99 US$", "t2", lifetime = false, trial = false, period = "P1M"),
            ),
            available = true,
        )
        compose.onAllNodesWithTag(TAG_PRO_BUY).assertCountEquals(2)
        compose.onAllNodesWithTag(TAG_PRO_EMPTY).assertCountEquals(0)
        compose.onAllNodesWithTag(TAG_PRO_RETRY).assertCountEquals(0)
        compose.onNodeWithText(ctx.getString(R.string.pro_restore)).assertExists()
    }
}
