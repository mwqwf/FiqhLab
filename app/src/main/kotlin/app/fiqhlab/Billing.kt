package app.fiqhlab

import android.app.Activity
import android.content.Context
import app.fiqhlab.engine.Entitlements
import app.fiqhlab.engine.Plan
import app.fiqhlab.engine.PurchaseFact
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
 * فالتطبيق كلّه يعمل بلا إنترنت (INV-07). والاستثناءُ الوحيد [needsSync]: مشتركٌ أو شراءٌ لم يُقَرّ به
 * يُعاد استعلامُه عند عودة التطبيق إلى الواجهة (MainActivity.onResume) — وهو ربطٌ محليٌّ بخدمة Play
 * على الجهاز لا نداءٌ منّا إلى الإنترنت، ولا يمسّ المستخدمَ المجانيّ (تدقيق Play 2026-09-30، الملاحظة 29).
 * ⛔ ولا منتجات في Play بعد، فالشاشة تقول ذلك ولا تدّعي عطلاً (`available == false`).
 */
class Billing private constructor(private val app: Context) : PurchasesUpdatedListener {

    /**
     * [period]: دورةُ الفوترة بصيغة ISO 8601 من Play (`P1M`، `P1Y`)، و[trialPeriod]: مدّةُ المرحلة المجانية (`P7D`).
     * تُعرضان على زرّ الخطة قبل الشراء كما تشترط سياسةُ اشتراكات Play (تدقيق 2026-09-30).
     */
    data class Offer(
        val id: String, val price: String, val token: String?, val lifetime: Boolean, val trial: Boolean,
        val period: String? = null, val trialPeriod: String? = null,
    )

    private val _offers = MutableStateFlow<List<Offer>>(emptyList())
    val offers: StateFlow<List<Offer>> = _offers.asStateFlow()

    /** null = لم يُسأل بعد · true = Play يعمل · false = متعذّر (لا متجر ولا شبكة). */
    private val _available = MutableStateFlow<Boolean?>(null)
    val available: StateFlow<Boolean?> = _available.asStateFlow()

    /** الخطة حالةٌ تُراقَب لا قراءةٌ من التفضيلات: الشراء يظهر أثره بلا إعادة تشغيل. */
    private val _plan = MutableStateFlow(Prefs(app).plan)
    val plan: StateFlow<Plan> = _plan.asStateFlow()

    /**
     * ما يُقال للمستخدم بعد شراءٍ أو استرجاع: **اسمُ مفتاح** لا نصّ (INV-11)، تترجمه شاشة الاشتراك.
     * `pending` دفعٌ معلَّق · `restored` وُجد اشتراك · `none` لا مشتريات · `error` تعذّر الشراء.
     */
    private val _notice = MutableStateFlow<String?>(null)
    val notice: StateFlow<String?> = _notice.asStateFlow()

    /** يُمسح الإشعار عند فتح شاشة الاشتراك، فلا يُعرض جوابُ زيارةٍ سابقة. */
    fun clearNotice() { _notice.value = null }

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

    /** @param userAsked زرّ «استرجاع المشتريات»: يُقال للمستخدم ما وُجد بدل صمتٍ يظنّه عطلاً. */
    fun refresh(prefs: Prefs, userAsked: Boolean = false) = connect {
        // ⚠️ الاستعلامان (اشتراكٌ ومنتجٌ مرّةً واحدة) يُجمعان ثم يُحكم مرّةً واحدة: كان كلٌّ منهما
        // يحكم وحده، فاستعلامُ INAPP الفارغ يسحب Pro من مشترٍ فعليّ بحسب ترتيب ردّي Play.
        // ⚠️ ويُحفظ **أيُّ الاستعلامين نجح**: الخطأ العابر كان يُعدّ جواباً فيُسحب Pro من مشتركٍ يدفع
        // (القرار في `Entitlements.resolve` بالمحرك، مختبَراً بلا جهاز).
        val gathered = mutableListOf<Purchase>()
        val answeredOk = mutableSetOf<String>()
        var answered = 0
        for (type in listOf(BillingClient.ProductType.SUBS, BillingClient.ProductType.INAPP)) {
            client.queryPurchasesAsync(QueryPurchasesParams.newBuilder().setProductType(type).build()) { r, p ->
                synchronized(gathered) {
                    if (r.responseCode == BillingClient.BillingResponseCode.OK) {
                        gathered += p
                        answeredOk += type
                    }
                    answered++
                    if (answered == 2) {
                        handle(gathered.toList(), prefs, fromQuery = true,
                            subsAnswered = BillingClient.ProductType.SUBS in answeredOk,
                            inappAnswered = BillingClient.ProductType.INAPP in answeredOk)
                        if (userAsked) _notice.value = when {
                            answeredOk.isEmpty() -> "error"
                            prefs.plan == Plan.PRO -> "restored"
                            gathered.any { it.purchaseState == Purchase.PurchaseState.PENDING } -> "pending"
                            else -> "none"
                        }
                    }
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
                        val free = offer.pricingPhases.pricingPhaseList.firstOrNull { it.priceAmountMicros == 0L }
                        Offer(base, paid.formattedPrice, offer.offerToken, lifetime = false, trial = free != null,
                            period = paid.billingPeriod, trialPeriod = free?.billingPeriod)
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

    /**
     * نتيجةُ الشراء بكلّ حالاتها لا بـOK وحدها (تدقيق Play 2026-09-30، الملاحظة 30):
     * المملوكُ من قبل (جهازٌ آخر أو شراءٌ سابق) يُستعلم عنه فيُفتح · والإلغاءُ صمت · والمعلَّقُ يُقال
     * («يُفتح حين يكتمل الدفع» ولا يمنح شيئاً قبل ذلك) · وما سوى ذلك خطأٌ يُقال ولا يُبتلع.
     */
    override fun onPurchasesUpdated(r: BillingResult, purchases: MutableList<Purchase>?) {
        when (r.responseCode) {
            BillingClient.BillingResponseCode.OK -> if (purchases != null) {
                handle(purchases, Prefs(app), fromQuery = false)
                if (purchases.any { it.purchaseState == Purchase.PurchaseState.PENDING }) _notice.value = "pending"
            }
            BillingClient.BillingResponseCode.ITEM_ALREADY_OWNED -> refresh(Prefs(app), userAsked = true)
            BillingClient.BillingResponseCode.USER_CANCELED -> Unit
            else -> _notice.value = "error"
        }
    }

    /**
     * القرارُ كلُّه في المحرك (`Entitlements.resolve`): من الاستعلام لا يُسحب إلا ما شهد استعلامُه الناجح
     * بغيابه — فمدى الحياة المستردُّ يُسحب، والخطأ العابر لا يسحب شيئاً. ومن إشعار الشراء لا يُسحب شيء.
     */
    private fun handle(
        purchases: List<Purchase>, prefs: Prefs, fromQuery: Boolean,
        subsAnswered: Boolean = false, inappAnswered: Boolean = false,
    ) {
        val facts = purchases.map {
            PurchaseFact(it.products, it.purchaseState == Purchase.PurchaseState.PURCHASED, it.isAcknowledged, it.purchaseToken)
        }
        val d = Entitlements.resolve(facts, PRODUCT_SUB, PRODUCT_LIFETIME, prefs.lifetime, fromQuery, subsAnswered, inappAnswered)
        prefs.lifetime = d.lifetime
        d.plan?.let { plan ->
            prefs.plan = plan
            _plan.value = plan      // الواجهة تقرأ من هنا فتتبدّل فوراً بلا إعادة تشغيل
            planChanges.value = plan // ولكلّ الشاشات ولو لم تُفتح شاشة الاشتراك (مزامنة onResume)
        }
        // ⛔ الشراء غير المُقَرّ به يُسترَدّ آلياً بعد ثلاثة أيام. وكلُّ استعلامٍ يُعيد الإقرارَ بما لم يُقَرّ
        //    به (`Entitlements.resolve`)، ونتيجةُ الإقرار تُفحص: الفاشلُ يُحفظ رمزُه فيُعاد الاستعلامُ عند
        //    عودة التطبيق إلى الواجهة حتى يُقَرّ، والناجحُ يُمحى (كان الردّ يُهمَل: `{ }`).
        if (fromQuery) {
            // ما لم يَعُد في قائمة «غير المُقَرّ به» من استعلامٍ كامل قد أُقرّ أو زال: لا يُطارَد بعدُ
            prefs.pendingAck = prefs.pendingAck.filter { it in d.acknowledge }.toSet()
        }
        d.acknowledge.forEach { token ->
            prefs.pendingAck = prefs.pendingAck + token
            client.acknowledgePurchase(AcknowledgePurchaseParams.newBuilder().setPurchaseToken(token).build()) { r ->
                if (r.responseCode == BillingClient.BillingResponseCode.OK) prefs.pendingAck = prefs.pendingAck - token
            }
        }
    }

    companion object {
        const val PRODUCT_SUB = "fiqhlab_pro"
        const val PRODUCT_LIFETIME = "fiqhlab_founders_lifetime"
        const val BASE_MONTHLY = "monthly"
        const val BASE_YEARLY = "annual"

        @Volatile private var instance: Billing? = null

        /**
         * تبدّلُ الخطة بعد أيّ استعلام، بلا إنشاء عميل الفوترة: يراقبه `FiqhApp` فتنزل الخطةُ أو ترتفع في
         * كلّ الشاشات. (العميلُ نفسُه لا يُبنى إلا عند الحاجة، فلا يُنشأ في لقطات Robolectric.)
         */
        val planChanges = MutableStateFlow<Plan?>(null)

        /**
         * هل يلزم الاستعلامُ عند العودة إلى الواجهة؟ مشتركٌ (ليُسحب ما أُلغي أو استُردّ) أو شراءٌ لم يُقَرّ به
         * (ليُقَرّ قبل الأيام الثلاثة). والمجانيُّ بلا شيءٍ معلّق لا يمسّ خدمة Play أصلاً.
         */
        fun needsSync(prefs: Prefs): Boolean = prefs.plan == Plan.PRO || prefs.lifetime || prefs.pendingAck.isNotEmpty()
        fun get(ctx: Context): Billing =
            instance ?: synchronized(this) { instance ?: Billing(ctx.applicationContext).also { instance = it } }

        /** صفحة إدارة الاشتراك في Play (إلغاءٌ أو تغيير خطة) — واجبٌ في سياسة Play. */
        fun manageUrl(ctx: Context) =
            "https://play.google.com/store/account/subscriptions?sku=$PRODUCT_SUB&package=${ctx.packageName}"
    }
}
