package app.fiqhlab

import android.app.Activity
import android.content.Context
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.Plan
import com.android.billingclient.api.*
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

/** عميل محلي وهمي فقط؛ لا Play فعلي ولا شراء أو إقرار أو تغيير حساب خارجي. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class BillingRefreshOrderingTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private lateinit var prefs: Prefs
    private lateinit var client: FakeClient
    private lateinit var billing: Billing
    private val ok get() = result(BillingClient.BillingResponseCode.OK)
    private val error get() = result(BillingClient.BillingResponseCode.SERVICE_UNAVAILABLE)

    @Before fun reset() {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
        Billing.planChanges.value = null
        prefs = Prefs(ctx); client = FakeClient(); billing = Billing(ctx, client)
    }
    @After fun clearSharedFlow() { Billing.planChanges.value = null }
    private fun result(code: Int) = BillingResult.newBuilder().setResponseCode(code).build()
    private fun purchase(product: String = Billing.PRODUCT_SUB, pending: Boolean = false, acknowledged: Boolean = true) = Purchase(
        """{"productIds":["$product"],"purchaseToken":"test-$product","purchaseState":${if (pending) 4 else 0},"acknowledged":$acknowledged}""", "test-signature")
    private fun bought(product: String = Billing.PRODUCT_SUB) {
        val p = purchase(product); assertEquals(Purchase.PurchaseState.PURCHASED, p.purchaseState)
        assertEquals(listOf(product), p.products)
        billing.onPurchasesUpdated(ok, mutableListOf(p))
    }
    private fun reply(index: Int, purchases: List<Purchase> = emptyList(), result: BillingResult = ok) =
        client.queries[index].onQueryPurchasesResponse(result, purchases)
    private fun refreshResult(start: Int, subs: List<Purchase> = emptyList(), inapp: List<Purchase> = emptyList()) {
        reply(start, subs); reply(start + 1, inapp)
    }
    private fun assertPlan(plan: Plan) {
        assertEquals(plan, prefs.plan); assertEquals(plan, billing.plan.value)
        assertEquals(plan, Billing.planChanges.value)
    }

    @Test fun queryStartedBeforePurchaseCannotRevokeTheNewSubscription() {
        billing.refresh(prefs)
        bought(); assertPlan(Plan.PRO)
        refreshResult(0)
        assertPlan(Plan.PRO)
    }

    @Test fun queryStartedBeforeLifetimePurchaseCannotClearLifetimeOwnership() {
        billing.refresh(prefs)
        bought(Billing.PRODUCT_LIFETIME)
        refreshResult(0)
        assertPlan(Plan.PRO); assertTrue(prefs.lifetime)
    }

    @Test fun oldEmptyRefreshCannotOverwriteTheNewerSuccessfulRefresh() {
        billing.refresh(prefs, userAsked = true)
        billing.refresh(prefs, userAsked = true)
        refreshResult(2, subs = listOf(purchase())); assertPlan(Plan.PRO)
        refreshResult(0)
        assertPlan(Plan.PRO); assertEquals("restored", billing.notice.value)
    }

    @Test fun oldActiveRefreshCannotRegrantAfterANewerConfirmedRefund() {
        bought()
        billing.refresh(prefs)
        billing.refresh(prefs, userAsked = true)
        refreshResult(2); assertPlan(Plan.FREE)
        refreshResult(0, subs = listOf(purchase()))
        assertPlan(Plan.FREE); assertEquals("none", billing.notice.value)
    }

    @Test fun oldFailedRefreshCannotReplaceTheNewRestoreNotice() {
        billing.refresh(prefs, userAsked = true)
        billing.refresh(prefs, userAsked = true)
        refreshResult(2, subs = listOf(purchase()))
        reply(0, result = error); reply(1, result = error)
        assertPlan(Plan.PRO); assertEquals("restored", billing.notice.value)
    }

    @Test fun oldPartialRefreshCannotFinishAfterAPurchaseUpdate() {
        billing.refresh(prefs)
        reply(0)
        bought()
        reply(1)
        assertPlan(Plan.PRO)
    }

    @Test fun pendingPurchaseNoticeSurvivesAnOlderRestoreCompletionWithoutGrantingPro() {
        billing.refresh(prefs, userAsked = true)
        billing.onPurchasesUpdated(ok, mutableListOf(purchase(pending = true)))
        assertEquals("pending", billing.notice.value)
        refreshResult(0)
        assertEquals(Plan.FREE, prefs.plan)
        assertEquals("pending", billing.notice.value)
    }

    @Test fun aRefreshStartedAfterPurchaseStillAppliesARealRefund() {
        bought(Billing.PRODUCT_LIFETIME)
        billing.refresh(prefs, userAsked = true)
        refreshResult(0)
        assertPlan(Plan.FREE); assertFalse(prefs.lifetime); assertEquals("none", billing.notice.value)
    }

    @Test fun currentRefreshAcceptsTheTwoProductTypesInEitherOrder() {
        billing.refresh(prefs, userAsked = true)
        reply(1, listOf(purchase(Billing.PRODUCT_LIFETIME)))
        assertEquals(Plan.FREE, prefs.plan)
        reply(0)
        assertPlan(Plan.PRO); assertTrue(prefs.lifetime); assertEquals("restored", billing.notice.value)
    }

    @Test fun duplicateProductCallbackCannotPretendTheOtherQueryAnswered() {
        bought(Billing.PRODUCT_LIFETIME)
        billing.refresh(prefs, userAsked = true)
        reply(0); reply(0)
        assertNull(billing.notice.value)
        reply(1, listOf(purchase(Billing.PRODUCT_LIFETIME)))
        assertPlan(Plan.PRO); assertTrue(prefs.lifetime); assertEquals("restored", billing.notice.value)
    }

    @Test fun duplicateCompletionCannotPublishASecondDecision() {
        billing.refresh(prefs, userAsked = true)
        refreshResult(0, subs = listOf(purchase()))
        bought(Billing.PRODUCT_LIFETIME)
        reply(0); reply(1)
        assertPlan(Plan.PRO); assertTrue(prefs.lifetime)
    }

    @Test fun failedCurrentQueriesKeepTheExistingEntitlement() {
        bought()
        billing.refresh(prefs, userAsked = true)
        reply(0, result = error); reply(1, result = error)
        assertPlan(Plan.PRO); assertEquals("error", billing.notice.value)
    }

    @Test fun onlyTheNewestRefreshQueuedDuringConnectionIsDispatched() {
        client.ready = false
        billing.refresh(prefs)
        billing.refresh(prefs, userAsked = true)
        assertEquals(1, client.connections.size)
        client.ready = true; client.connections.single().onBillingSetupFinished(ok)
        assertEquals(2, client.queries.size)
        assertEquals(2, client.catalogs.size)
        refreshResult(0, subs = listOf(purchase()))
        assertPlan(Plan.PRO); assertEquals("restored", billing.notice.value)
    }

    @Test fun purchaseBeforeConnectionFinishesDoesNotDisableTheLaterFreshQuery() {
        client.ready = false
        billing.refresh(prefs, userAsked = true)
        bought()
        client.ready = true; client.connections.single().onBillingSetupFinished(ok)
        refreshResult(0)
        assertPlan(Plan.FREE)
    }

    @Test fun cancellationDoesNotInventAnEntitlementOrError() {
        billing.onPurchasesUpdated(result(BillingClient.BillingResponseCode.USER_CANCELED), null)
        assertEquals(Plan.FREE, prefs.plan); assertNull(billing.notice.value)
        assertTrue(client.queries.isEmpty()); assertTrue(client.acknowledged.isEmpty())
    }


    private fun product(lifetime: Boolean = false, price: String = "new") : ProductDetails {
        val details = if (lifetime)
            """{"productId":"${Billing.PRODUCT_LIFETIME}","type":"inapp","oneTimePurchaseOfferDetails":{"formattedPrice":"$price","priceAmountMicros":1000000,"priceCurrencyCode":"USD"}}"""
        else
            """{"productId":"${Billing.PRODUCT_SUB}","type":"subs","subscriptionOfferDetails":[{"basePlanId":"annual","offerIdToken":"test-offer","pricingPhases":[{"formattedPrice":"$price","priceAmountMicros":1000000,"priceCurrencyCode":"USD","billingPeriod":"P1Y"}]}]}"""
        return ProductDetails::class.java.getDeclaredConstructor(String::class.java).apply { isAccessible = true }.newInstance(details)
    }
    private fun catalog(index: Int, products: List<ProductDetails> = emptyList(), result: BillingResult = ok) =
        client.catalogs[index].onProductDetailsResponse(result, QueryProductDetailsResult.create(products, emptyList()))

    @Test fun refreshDispatchesSeparateValidCatalogQueriesWithoutCrashing() {
        billing.refresh(prefs)
        assertEquals(2, client.queries.size); assertEquals(2, client.catalogs.size)
    }

    @Test fun catalogCombinesBothTypesInEitherOrder() {
        billing.refresh(prefs)
        catalog(1, listOf(product(lifetime = true)))
        assertTrue(billing.offers.value.isEmpty())
        catalog(0, listOf(product()))
        assertEquals(listOf(Billing.BASE_YEARLY, Billing.PRODUCT_LIFETIME), billing.offers.value.map { it.id })
        assertEquals("P1Y", billing.offers.value.first().period)
    }

    @Test fun successfulCatalogTypeSurvivesTheOtherTypesFailure() {
        billing.refresh(prefs)
        catalog(0, result = error); catalog(1, listOf(product(lifetime = true)))
        assertEquals(listOf(Billing.PRODUCT_LIFETIME), billing.offers.value.map { it.id })
    }

    @Test fun subscriptionCatalogSurvivesLifetimeFailure() {
        billing.refresh(prefs)
        catalog(0, listOf(product())); catalog(1, result = error)
        assertEquals(listOf(Billing.BASE_YEARLY), billing.offers.value.map { it.id })
    }

    @Test fun twoFailedCatalogQueriesKeepTheLastPrices() {
        billing.refresh(prefs)
        catalog(0, listOf(product())); catalog(1)
        val existing = billing.offers.value
        billing.refresh(prefs)
        catalog(2, result = error); catalog(3, result = error)
        assertEquals(existing, billing.offers.value)
    }

    @Test fun oldCatalogCannotReplaceNewerPrices() {
        billing.refresh(prefs); billing.refresh(prefs)
        catalog(2, listOf(product(price = "new"))); catalog(3)
        catalog(0, listOf(product(price = "old"))); catalog(1)
        assertEquals("new", billing.offers.value.single().price)
    }

    @Test fun purchaseUpdateDoesNotDisableTheInFlightCatalog() {
        billing.refresh(prefs); bought()
        catalog(0, listOf(product())); catalog(1)
        assertEquals(Billing.BASE_YEARLY, billing.offers.value.single().id)
        assertPlan(Plan.PRO)
    }

    @Test fun duplicateCatalogCallbackCannotCompleteOrChangeTheCatalog() {
        billing.refresh(prefs)
        catalog(0, listOf(product())); catalog(0)
        assertTrue(billing.offers.value.isEmpty())
        catalog(1, listOf(product(lifetime = true)))
        val existing = billing.offers.value
        catalog(0); catalog(1)
        assertEquals(2, existing.size); assertEquals(existing, billing.offers.value)
    }

    @Test fun clearedNoticeCannotBeResurrectedByAnInFlightRestore() {
        billing.refresh(prefs, userAsked = true)
        billing.clearNotice()
        refreshResult(0, subs = listOf(purchase()))
        assertPlan(Plan.PRO); assertNull(billing.notice.value)
    }

    @Test fun purchaseErrorNoticeSurvivesAnOlderRestoreWithoutBlockingReconciliation() {
        billing.refresh(prefs, userAsked = true)
        billing.onPurchasesUpdated(error, null)
        refreshResult(0, subs = listOf(purchase()))
        assertPlan(Plan.PRO); assertEquals("error", billing.notice.value)
    }

    @Test fun staleQueryDoesNotRemoveNewAcknowledgmentWork() {
        billing.refresh(prefs)
        billing.onPurchasesUpdated(ok, mutableListOf(purchase(acknowledged = false)))
        val pending = prefs.pendingAck
        assertEquals(setOf("test-${Billing.PRODUCT_SUB}"), pending)
        refreshResult(0)
        assertEquals(pending, prefs.pendingAck); assertEquals(1, client.acknowledged.size)
    }

    @Test fun olderSuccessfulQueryCannotOverrideNewerFailedRefresh() {
        bought()
        billing.refresh(prefs); billing.refresh(prefs, userAsked = true)
        reply(2, result = error); reply(3, result = error)
        refreshResult(0)
        assertPlan(Plan.PRO); assertEquals("error", billing.notice.value)
    }

    @Test fun alreadyOwnedResponseStillStartsAReconciliation() {
        billing.onPurchasesUpdated(result(BillingClient.BillingResponseCode.ITEM_ALREADY_OWNED), null)
        refreshResult(0, subs = listOf(purchase()))
        assertPlan(Plan.PRO); assertEquals("restored", billing.notice.value)
    }

    private class FakeClient : BillingClient() {
        var ready = true
        val queries = mutableListOf<PurchasesResponseListener>()
        val catalogs = mutableListOf<ProductDetailsResponseListener>()
        val connections = mutableListOf<BillingClientStateListener>()
        val acknowledged = mutableListOf<AcknowledgePurchaseParams>()
        override fun isReady() = ready
        override fun getConnectionState() = if (ready) ConnectionState.CONNECTED else ConnectionState.DISCONNECTED
        override fun startConnection(listener: BillingClientStateListener) { connections += listener }
        override fun endConnection() { ready = false }
        override fun queryPurchasesAsync(params: QueryPurchasesParams, listener: PurchasesResponseListener) { queries += listener }
        override fun queryProductDetailsAsync(params: QueryProductDetailsParams, listener: ProductDetailsResponseListener) { catalogs += listener }
        override fun acknowledgePurchase(params: AcknowledgePurchaseParams, listener: AcknowledgePurchaseResponseListener) { acknowledged += params }
        override fun isFeatureSupported(feature: String): BillingResult = error("Unexpected feature query")
        override fun launchBillingFlow(activity: Activity, params: BillingFlowParams): BillingResult = error("Real purchase flow forbidden")
        override fun consumeAsync(params: ConsumeParams, listener: ConsumeResponseListener): Unit = error("Unexpected consume")
        override fun showAlternativeBillingOnlyInformationDialog(activity: Activity, listener: AlternativeBillingOnlyInformationDialogListener): BillingResult = error("Unexpected dialog")
        override fun showExternalOfferInformationDialog(activity: Activity, listener: ExternalOfferInformationDialogListener): BillingResult = error("Unexpected dialog")
        override fun showInAppMessages(activity: Activity, params: InAppMessageParams, listener: InAppMessageResponseListener): BillingResult = error("Unexpected message")
        override fun createAlternativeBillingOnlyReportingDetailsAsync(listener: AlternativeBillingOnlyReportingDetailsListener): Unit = error("Unexpected alternative billing")
        override fun createExternalOfferReportingDetailsAsync(listener: ExternalOfferReportingDetailsListener): Unit = error("Unexpected external billing")
        override fun getBillingConfigAsync(params: GetBillingConfigParams, listener: BillingConfigResponseListener): Unit = error("Unexpected config")
        override fun isAlternativeBillingOnlyAvailableAsync(listener: AlternativeBillingOnlyAvailabilityListener): Unit = error("Unexpected alternative billing")
        override fun isExternalOfferAvailableAsync(listener: ExternalOfferAvailabilityListener): Unit = error("Unexpected external billing")
    }
}
