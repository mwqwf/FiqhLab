package app.fiqhlab

import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.platform.LocalResources
import app.fiqhlab.engine.Capabilities
import app.fiqhlab.engine.Feature
import app.fiqhlab.engine.Plan

/**
 * رابطُ سياسة الخصوصية العامّة (حقلٌ إلزاميّ في Play، وتشترط سياستُه أن تُتاح داخل التطبيق أيضاً).
 * ⛔ يُولَّد من `site/site.json` (`base_url` + `privacy.html`) ويربطه به `factory/tests/test_web_reference.py`.
 */
const val PRIVACY_URL = "https://mwqwf.github.io/fiqhlab-packs/privacy.html"

/**
 * M7.1/M7.3: ما في Pro، وشراؤه، وإدارته، مع الخصوصية والشروط ومبدأ «لسنا جهة إفتاء» في التصميم.
 * والمجاني يبقى مفيداً حقاً: المرجع والبحث لا يُحجبان (INV-13).
 */
@Composable
fun ProScreen(ui: UiState, back: () -> Unit) {
    val ctx = LocalContext.current
    val billing = remember { Billing.get(ctx) }
    val offers by billing.offers.collectAsState()
    val available by billing.available.collectAsState()
    val plan by billing.plan.collectAsState()
    val notice by billing.notice.collectAsState()
    // إشعارُ زيارةٍ سابقة لا يُعرض كأنه جوابُ الآن: يُمسح عند فتح الشاشة
    LaunchedEffect(Unit) { billing.clearNotice(); billing.refresh(ui.prefs) }
    LaunchedEffect(plan) { ui.plan = plan }      // الشراء يظهر أثره في كل الشاشات بلا إعادة تشغيل
    Page(stringResource(R.string.pro_title), back) { pad ->
    Column(Modifier.padding(pad).padding(horizontal = Spacing.screen).verticalScroll(rememberScrollState())) {
        Spacer(Modifier.height(Spacing.l))
        NoticeBar(stringResource(R.string.plan_label, codeText("plan", plan.name.lowercase())))

        Section(stringResource(R.string.pro_free_forever))
        Feature.entries.filter { !it.pro && it.shipped }.forEach { Text("• " + codeText("feature", it.name.lowercase())) }
        Section(stringResource(R.string.pro_included))
        Feature.entries.filter { it.pro && it.shipped }.forEach { Text("• " + codeText("feature", it.name.lowercase())) }
        Text(stringResource(R.string.free_daily, Capabilities.FREE_DAILY_EXERCISES),
            style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = Spacing.xs))

        Section(stringResource(R.string.pro_plans))
        ProPlans(
            offers, available,
            buy = { o -> ctx.findActivity()?.let { billing.buy(it, o) } },
            retry = { billing.refresh(ui.prefs) },
            // «استرجاع المشتريات» وحده يطلب جواباً صريحاً (`userAsked`)؛ «أعد المحاولة» استعلامٌ صامت
            restore = { billing.refresh(ui.prefs, userAsked = true) },
            notice = notice,
        )
        if (plan == Plan.PRO) {
            OutlinedButton({ runCatching { ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(Billing.manageUrl(ctx)))) } }, Modifier.fillMaxWidth()) {
                Text(stringResource(R.string.pro_manage))
            }
        }

        // M7.3: الخصوصية والشروط ومبدأ «لسنا جهة إفتاء» — مدمجةً في التصميم لا في صفحةٍ بعيدة
        Section(stringResource(R.string.privacy_title))
        Text(stringResource(R.string.privacy_body))
        TextButton({ runCatching { ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(PRIVACY_URL))) } }) {
            Text(stringResource(R.string.privacy_full))
        }
        Section(stringResource(R.string.terms_title))
        Text(stringResource(R.string.terms_body))
        Spacer(Modifier.height(Spacing.s))
        Text(stringResource(R.string.not_fatwa), style = MaterialTheme.typography.bodySmall)
        Spacer(Modifier.height(Spacing.xl))
    }
    }
}

/**
 * قسمُ الخطط وحده، بلا عميل فوترة (فيُختبر على JVM: `ProPlansTest`).
 *
 * ⛔ **صفرُ عروضٍ لا يُعرض أزرارَ شراءٍ فارغةً ولا معطّلة** — منتجاتٌ لم تُفعَّل في Play بعد، أو خطأُ
 * اتصال، أو حسابُ تاجرٍ غيرُ مفعّل، أو متجرٌ غائب: كلُّها تصير حالةً صريحة («الاشتراك غير متاح حالياً،
 * كلّ المحتوى المجاني متاح») وزرَّ «أعد المحاولة» وحده. فمراجعُ Google لا يرى «وظيفةً معطّلة» ولا
 * «وصفاً مضلّلاً». و«استرجاع المشتريات» لا يظهر إلا بجوار الخطط: «أعد المحاولة» يستعلم المشترياتِ نفسَها.
 */
@Composable
internal fun ProPlans(
    offers: List<Billing.Offer>, available: Boolean?,
    buy: (Billing.Offer) -> Unit, retry: () -> Unit,
    restore: () -> Unit = retry, notice: String? = null,
) {
    // ما قالته الفوترة بعد شراءٍ أو استرجاع (`Billing.notice`): مفتاحٌ مترجَم، وحالةٌ بلا مفتاحٍ تُسكت (INV-11)
    notice?.let { optionalText("pro_notice_$it") }?.let {
        Text(it, Modifier.padding(bottom = Spacing.xs).testTag(TAG_PRO_NOTICE), style = MaterialTheme.typography.bodyMedium)
    }
    if (offers.isEmpty()) {
        Text(
            stringResource(if (available == false) R.string.pro_unavailable else R.string.pro_no_products),
            Modifier.testTag(TAG_PRO_EMPTY),
        )
        OutlinedButton(retry, Modifier.fillMaxWidth().padding(top = Spacing.xs).testTag(TAG_PRO_RETRY)) {
            Text(stringResource(R.string.pro_retry))
        }
        return
    }
    offers.forEach { o ->
        Button({ buy(o) }, Modifier.fillMaxWidth().padding(vertical = Spacing.xs).testTag(TAG_PRO_BUY)) {
            Text(offerLabel(o))
        }
    }
    // سياسة اشتراكات Play: ما يحدث بعد التجربة يُقال بجوار زرّ الشراء لا في صفحةٍ بعيدة
    if (offers.any { it.trial }) Text(stringResource(R.string.pro_trial_terms), style = MaterialTheme.typography.bodySmall)
    OutlinedButton(restore, Modifier.fillMaxWidth().testTag(TAG_PRO_RESTORE)) { Text(stringResource(R.string.pro_restore)) }
}

internal const val TAG_PRO_EMPTY = "pro_empty"
internal const val TAG_PRO_RETRY = "pro_retry"
internal const val TAG_PRO_BUY = "pro_buy"
internal const val TAG_PRO_RESTORE = "pro_restore"
internal const val TAG_PRO_NOTICE = "pro_notice"

/**
 * وسمُ زرّ الخطة: اسمُها ثم سعرُها ودورتُه، ثم مدّةُ التجربة إن كانت (سياسة اشتراكات Play: تُقال قبل الشراء).
 * الاسمُ من دورة الفوترة لا من معرّف الخطة الخام في Console، فلا يظهر للمستخدم معرّفٌ لاتينيّ (INV-11).
 * مثال: «سنوي — 24.99 US$ كلّ سنة · تجربة مجانية مدّتها 7 أيام».
 */
@Composable
private fun offerLabel(o: Billing.Offer): String {
    val period = o.period?.lowercase()
    val name = when {
        o.lifetime -> stringResource(R.string.offer_lifetime)
        period == "p1m" -> stringResource(R.string.offer_monthly)
        period == "p1y" -> stringResource(R.string.offer_annual)
        else -> optionalText("offer_${o.id}") ?: stringResource(R.string.offer_plan)
    }
    val cycle = if (o.lifetime) stringResource(R.string.pro_one_time)
        else period?.let { optionalText("every_$it") }?.let { stringResource(R.string.pro_every, it) }
    val trial = if (!o.trial) null
        else o.trialPeriod?.lowercase()?.let { optionalText("period_$it") }?.let { stringResource(R.string.pro_trial_len, it) }
            ?: stringResource(R.string.pro_trial)
    return buildString {
        append(name).append(" — ").append(o.price)
        cycle?.let { append(' ').append(it) }
        trial?.let { append(" · ").append(it) }
    }
}

/** نصُّ مفتاحٍ إن وُجد، وإلا null (لا معرّفَ خاماً على الشاشة). */
@Composable
private fun optionalText(key: String): String? {
    val ctx = LocalContext.current
    val id = LocalResources.current.getIdentifier(key, "string", ctx.packageName)
    return if (id != 0) stringResource(id) else null
}
