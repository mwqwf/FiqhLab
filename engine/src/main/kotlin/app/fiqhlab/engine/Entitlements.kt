package app.fiqhlab.engine

/**
 * M7.2 · قرارُ الاستحقاق من مشتريات Play — **منطقٌ خالص** يُختبر بلا جهاز ولا مكتبة Play.
 * التطبيقُ يترجم `Purchase` إلى [PurchaseFact] ويطبّق [Decision] كما هو، ولا يحكم بنفسه.
 *
 * نُقل من `Billing.handle` بعد كشف عطبين فيه (2026-09-29):
 *  ١. **استعلامٌ فاشلٌ كان يُحسب «لا شراء»:** كان الجوابان (الاشتراك والمنتج مرّةً واحدة) يُعدّان
 *     «أجابا» ولو ردّ أحدهما خطأً عابراً، فيُقرأ غيابُ الاشتراك انتهاءً ويُسحب Pro من مشتركٍ يدفع.
 *     الآن: لا يُسحب ما يدلّ عليه استعلامٌ إلا إذا **أجاب ذلك الاستعلامُ بنجاح**.
 *  ٢. **مدى الحياة كان لا يُسحب أبداً ولو استُردّ ثمنُه:** العلَمُ المحفوظ يُرفع ولا يُنزل.
 *     الآن: استعلامُ المنتجات مرّةً واحدة الناجحُ بلا شراءٍ فعّال هو الشاهدُ على الاسترداد فيُنزله.
 *     (منتجُ المؤسسين لا يُستهلك، فبقاؤه في الاستعلام هو بقاءُ ملكه.)
 *
 * ⛔ والشراءُ المعلَّق (PENDING) لا يمنح شيئاً ولا يُقرّ به — Play يقرّ بعد اكتمال الدفع فقط.
 */
data class PurchaseFact(
    val products: List<String>,
    /** `Purchase.PurchaseState.PURCHASED` — لا المعلَّق ولا المجهول. */
    val purchased: Boolean,
    val acknowledged: Boolean,
    val token: String,
)

object Entitlements {

    /**
     * @property plan الخطة الجديدة، أو `null` = **لا تغيير** (لا شاهد يكفي للحكم).
     * @property lifetime علَم مدى الحياة كما يُحفظ بعد القرار.
     * @property acknowledge رموزُ مشترياتٍ فعّالةٍ لم يُقرّ بها — وإلا استردّها Play آلياً بعد ثلاثة أيام.
     */
    data class Decision(val plan: Plan?, val lifetime: Boolean, val acknowledge: List<String>)

    /**
     * @param fromQuery `true` من استعلام المشتريات (قائمةٌ كاملة: الغيابُ فيها له معنى)،
     *                  و`false` من إشعار شراءٍ جديد (قائمةٌ جزئية: الغيابُ فيها لا يعني شيئاً).
     * @param subsAnswered هل أجاب استعلامُ الاشتراكات بنجاح؟ (يُهمَل إن لم يكن `fromQuery`)
     * @param inappAnswered هل أجاب استعلامُ المنتجات مرّةً واحدة بنجاح؟
     */
    fun resolve(
        purchases: List<PurchaseFact>,
        subProduct: String,
        lifetimeProduct: String,
        storedLifetime: Boolean,
        fromQuery: Boolean,
        subsAnswered: Boolean = false,
        inappAnswered: Boolean = false,
    ): Decision {
        val active = purchases.filter { p -> p.purchased && (subProduct in p.products || lifetimeProduct in p.products) }
        val hasSub = active.any { subProduct in it.products }
        val hasLifetime = active.any { lifetimeProduct in it.products }

        val lifetime = when {
            hasLifetime -> true
            fromQuery && inappAnswered -> false        // سُئل Play فلم يجده: استُردّ
            else -> storedLifetime                     // لا شاهد على الغياب: يبقى كما كان
        }
        val plan = when {
            // مدى الحياة المحفوظ يمنح Pro في الاستعلام، لا في إشعارٍ جزئيٍّ لا يخصّه
            hasSub || (lifetime && (hasLifetime || fromQuery)) -> Plan.PRO
            // الغيابُ لا يُسحب به Pro إلا من استعلامٍ **ناجحٍ** للاشتراكات
            fromQuery && subsAnswered -> Plan.FREE
            else -> null
        }
        val ack = active.filter { !it.acknowledged }.map { it.token }.distinct()
        return Decision(plan, lifetime, ack)
    }
}
