package app.fiqhlab

import android.app.Activity
import android.content.Context
import app.fiqhlab.engine.Plan
import com.android.billingclient.api.AcknowledgePurchaseParams
import com.android.billingclient.api.BillingClient
import com.android.billingclient.api.BillingClientStateListener
import com.android.billingclient.api.BillingFlowParams
import com.android.billingclient.api.BillingResult
import com.android.billingclient.api.PendingPurchasesParams
import com.android.billingclient.api.ProductDetails
import com.android.billingclient.api.Purchase
import com.android.billingclient.api.PurchasesUpdatedListener
import com.android.billingclient.api.QueryProductDetailsParams
import com.android.billingclient.api.QueryPurchasesParams
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/**
 * M7.2 الاشتراك عبر Play Billing، مبنيّاً على النموذج المُجرَّب في «مصحفك» (D-012):
 * منتج اشتراكٍ واحد بخطّتين ([BASE_MONTHLY]/[BASE_YEARLY])، ومنتجٌ مرّةً واحدة لخطة المؤسسين.
 *
 * ⚡ لا اتصال عند الإقلاع: يُفتح حين تُفتح شاشة الاشتراك، والحالةُ المحفوظة تكفي قبل ذلك،
 * فالتطبيق كلّه يعمل بلا إنترنت (INV-07).
 * ⛔ ولا منتجات في Play بعد، فالشاشة تقول ذلك ولا تدّعي عطلاً (`available == false`).
 */
class Billing private constructor(private val app: Context) : PurchasesUpdatedListener {

    data class Offer(val id: String, val price: String, val token: String?, val lifetime: Boolean, val trial: Boolean)

    private val _offers = MutableStateFlow<List<Offer>>(emptyList())
    val offers: StateFlow<List<Offer>> = _offers.asStateFlow()

    /** null = لم يُسأل بعد · true = Play يعمل · false = متعذّر (لا متجر ولا شبكة). */
    private val _available = MutableStateFlow<Boolean?>(null)
    val available: StateFlow<Boolean?> = _available.asStateFlow()

    /** الخطة حالةٌ تُراقَب لا قراءةٌ من التفضيلات: الشراء يظهر أثره بلا إعادة تشغيل. */
    private val _plan = MutableStateFlow(Prefs(app).plan)
    val plan: StateFlow<Plan> = _plan.asStateFlow()

    private var sub: ProductDetails? = null
    private var lifetime: ProductDetails? = null

    private val client: BillingClient = BillingClient.newBuilder(app)
        .setListener(this)
        .enablePendingPurchases(PendingPurchasesParams.newBuilder().enableOneTimeProducts().build())
        .enableAutoServiceReconnection()
        .build()

    private val waiting = mutableListOf<() -> Unit>()
    private var connecting = false

    /** ندائان قبل اكتمال الاتصال لا يفتحان اتصالين: الثاني ينتظر الأول (درس «مصحفك»). */
    @Synchronized private fun connect(then: () -> Unit) {
        if (client.isReady) { then(); return }
        waiting += then
        if (connecting) return
        connecting = true
        client.startConnection(object : BillingClientStateListener {
            override fun onBillingSetupFinished(r: BillingResult) {
                val ok = r.responseCode == BillingClient.BillingResponseCode.OK
                _available.value = ok
                val run = synchronized(this@Billing) { connecting = false; waiting.toList().also { waiting.clear() } }
                if (ok) run.forEach { it() }
            }
            override fun onBillingServiceDisconnected() { synchronized(this@Billing) { connecting = false } }
        })
    }

    fun refresh(prefs: Prefs) = connect {
        // ⚠️ الاستعلامان (اشتراكٌ ومنتجٌ مرّةً واحدة) يُجمعان ثم يُحكم مرّةً واحدة: كان كلٌّ منهما
        // يحكم وحده، فاستعلامُ INAPP الفارغ يسحب Pro من مشترٍ فعليّ بحسب ترتيب ردّي Play.
        val gathered = mutableListOf<Purchase>()
        var answered = 0
        for (type in listOf(BillingClient.ProductType.SUBS, BillingClient.ProductType.INAPP)) {
            client.queryPurchasesAsync(QueryPurchasesParams.newBuilder().setProductType(type).build()) { r, p ->
                synchronized(gathered) {
                    if (r.responseCode == BillingClient.BillingResponseCode.OK) gathered += p
                    answered++
                    if (answered == 2) handle(gathered.toList(), prefs, fromQuery = true)
                }
            }
        }
        val q = QueryProductDetailsParams.newBuilder().setProductList(
            listOf(
                QueryProductDetailsParams.Product.newBuilder()
                    .setProductId(PRODUCT_SUB).setProductType(BillingClient.ProductType.SUBS).build(),
                QueryProductDetailsParams.Product.newBuilder()
                    .setProductId(PRODUCT_LIFETIME).setProductType(BillingClient.ProductType.INAPP).build(),
            ),
        ).build()
        client.queryProductDetailsAsync(q) { r, result ->
            if (r.responseCode != BillingClient.BillingResponseCode.OK) return@queryProductDetailsAsync
            val out = mutableListOf<Offer>()
            for (pd in result.productDetailsList) {
                if (pd.productId == PRODUCT_SUB) {
                    sub = pd
                    out += pd.subscriptionOfferDetails.orEmpty().groupBy { it.basePlanId }.mapNotNull { (base, offers) ->
                        val offer = offers.firstOrNull { o -> o.pricingPhases.pricingPhaseList.any { it.priceAmountMicros == 0L } }
                            ?: offers.firstOrNull { it.offerId == null } ?: offers.first()
                        val paid = offer.pricingPhases.pricingPhaseList.lastOrNull { it.priceAmountMicros > 0L } ?: return@mapNotNull null
                        Offer(base, paid.formattedPrice, offer.offerToken, lifetime = false,
                            trial = offer.pricingPhases.pricingPhaseList.any { it.priceAmountMicros == 0L })
                    }
                } else if (pd.productId == PRODUCT_LIFETIME) {
                    lifetime = pd
                    pd.oneTimePurchaseOfferDetails?.let { out += Offer(PRODUCT_LIFETIME, it.formattedPrice, null, lifetime = true, trial = false) }
                }
            }
            _offers.value = out.sortedBy { if (it.id == BASE_YEARLY) 0 else if (it.lifetime) 2 else 1 }
        }
    }

    fun buy(activity: Activity, offer: Offer) = connect {
        val pd = (if (offer.lifetime) lifetime else sub) ?: return@connect
        val p = BillingFlowParams.ProductDetailsParams.newBuilder().setProductDetails(pd)
            .apply { offer.token?.let { setOfferToken(it) } }.build()
        client.launchBillingFlow(activity, BillingFlowParams.newBuilder().setProductDetailsParamsList(listOf(p)).build())
    }

    override fun onPurchasesUpdated(r: BillingResult, purchases: MutableList<Purchase>?) {
        if (r.responseCode == BillingClient.BillingResponseCode.OK && purchases != null) {
            handle(purchases, Prefs(app), fromQuery = false)
        }
    }

    /**
     * من الاستعلام: غياب الشراء يعني انتهاءه (إلغاءً أو استرداداً) فتُسحب Pro — إلا أن تكون
     * **مدى الحياة** فهي لا تُسحب بغياب اشتراك. ومن التحديث لا يُسحب شيء (درس «مصحفك»).
     */
    private fun handle(purchases: List<Purchase>, prefs: Prefs, fromQuery: Boolean) {
        val active = purchases.filter {
            it.purchaseState == Purchase.PurchaseState.PURCHASED && (PRODUCT_SUB in it.products || PRODUCT_LIFETIME in it.products)
        }
        val hasLifetime = prefs.lifetime || active.any { PRODUCT_LIFETIME in it.products }
        if (active.any { PRODUCT_LIFETIME in it.products }) prefs.lifetime = true
        if (active.isNotEmpty() || fromQuery) {
            val plan = if (active.isNotEmpty() || hasLifetime) Plan.PRO else Plan.FREE
            prefs.plan = plan
            _plan.value = plan      // الواجهة تقرأ من هنا فتتبدّل فوراً بلا إعادة تشغيل
        }
        // ⛔ الشراء غير المُقَرّ به يُسترَدّ آلياً بعد ثلاثة أيام
        active.filter { !it.isAcknowledged }.forEach { p ->
            client.acknowledgePurchase(AcknowledgePurchaseParams.newBuilder().setPurchaseToken(p.purchaseToken).build()) { }
        }
    }

    companion object {
        const val PRODUCT_SUB = "fiqhlab_pro"
        const val PRODUCT_LIFETIME = "fiqhlab_founders_lifetime"
        const val BASE_MONTHLY = "monthly"
        const val BASE_YEARLY = "annual"

        @Volatile private var instance: Billing? = null
        fun get(ctx: Context): Billing =
            instance ?: synchronized(this) { instance ?: Billing(ctx.applicationContext).also { instance = it } }

        /** صفحة إدارة الاشتراك في Play (إلغاءٌ أو تغيير خطة) — واجبٌ في سياسة Play. */
        fun manageUrl(ctx: Context) =
            "https://play.google.com/store/account/subscriptions?sku=$PRODUCT_SUB&package=${ctx.packageName}"
    }
}
