package app.fiqhlab

import android.app.Activity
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
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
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
    LaunchedEffect(Unit) { billing.refresh(ui.prefs) }
    LaunchedEffect(plan) { ui.plan = plan }      // الشراء يظهر أثره في كل الشاشات بلا إعادة تشغيل
    Column(Modifier.padding(16.dp).verticalScroll(rememberScrollState())) {
        TextButton(back) { Text(stringResource(R.string.back)) }
        Text(stringResource(R.string.pro_title), style = MaterialTheme.typography.titleLarge)
        Text(stringResource(R.string.plan_label, codeText("plan", plan.name.lowercase())))

        Section(stringResource(R.string.pro_free_forever))
        Feature.entries.filter { !it.pro }.forEach { Text("• " + codeText("feature", it.name.lowercase())) }
        Section(stringResource(R.string.pro_included))
        Feature.entries.filter { it.pro }.forEach { Text("• " + codeText("feature", it.name.lowercase())) }
        Text(stringResource(R.string.free_daily, Capabilities.FREE_DAILY_EXERCISES),
            style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 4.dp))

        Section(stringResource(R.string.pro_plans))
        when {
            available == false -> Text(stringResource(R.string.pro_unavailable))
            offers.isEmpty() -> Text(stringResource(R.string.pro_no_products))
            else -> offers.forEach { o ->
                Button({ (ctx as? Activity)?.let { billing.buy(it, o) } }, Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
                    Text(codeText("offer", if (o.lifetime) "lifetime" else o.id) + " — " + o.price +
                        (if (o.trial) " · " + stringResource(R.string.pro_trial) else ""))
                }
            }
        }
        // سياسة اشتراكات Play: ما يحدث بعد التجربة يُقال بجوار زرّ الشراء لا في صفحةٍ بعيدة
        if (offers.any { it.trial }) Text(stringResource(R.string.pro_trial_terms), style = MaterialTheme.typography.bodySmall)
        if (plan == Plan.PRO) {
            OutlinedButton({ ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(Billing.manageUrl(ctx)))) }, Modifier.fillMaxWidth()) {
                Text(stringResource(R.string.pro_manage))
            }
        }
        OutlinedButton({ billing.refresh(ui.prefs) }, Modifier.fillMaxWidth()) { Text(stringResource(R.string.pro_restore)) }

        // M7.3: الخصوصية والشروط ومبدأ «لسنا جهة إفتاء» — مدمجةً في التصميم لا في صفحةٍ بعيدة
        Section(stringResource(R.string.privacy_title))
        Text(stringResource(R.string.privacy_body))
        TextButton({ runCatching { ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(PRIVACY_URL))) } }) {
            Text(stringResource(R.string.privacy_full))
        }
        Section(stringResource(R.string.terms_title))
        Text(stringResource(R.string.terms_body))
        Spacer(Modifier.height(8.dp))
        Text(stringResource(R.string.not_fatwa), style = MaterialTheme.typography.bodySmall)
    }
}
