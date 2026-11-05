package app.fiqhlab

import android.content.Context
import android.content.Intent
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import app.fiqhlab.engine.Grade
import app.fiqhlab.engine.LearnerModel
import app.fiqhlab.engine.LearnerState
import app.fiqhlab.packs.faraid.Estate
import app.fiqhlab.packs.faraid.Explained
import app.fiqhlab.packs.faraid.FaraidDiagnosis
import app.fiqhlab.packs.faraid.FaraidDrill
import app.fiqhlab.packs.faraid.FaraidExplain
import app.fiqhlab.packs.faraid.FaraidMatrix
import app.fiqhlab.packs.faraid.FaraidSkills
import app.fiqhlab.packs.faraid.Faraid
import app.fiqhlab.packs.faraid.Fraction
import app.fiqhlab.packs.faraid.Heir
import app.fiqhlab.packs.faraid.HeirGroup
import app.fiqhlab.packs.faraid.heirsByGroup
import app.fiqhlab.packs.faraid.Haml
import app.fiqhlab.packs.faraid.Jiha
import app.fiqhlab.packs.faraid.KhunthaMushkil
import app.fiqhlab.packs.faraid.Madhhab
import app.fiqhlab.packs.faraid.Mafqud
import app.fiqhlab.packs.faraid.Majhul
import app.fiqhlab.packs.faraid.Taqdir

/**
 * مختبر المواريث (M6 فوق M5.2/M5.5/M5.6): حاسبةٌ تشرح خطواتها، وتمرينٌ يشخّص الخطأ بسببه.
 * والحاسبةُ (§ي · D-194) مدخلاتٌ كاملة — الورثةُ بأعدادهم، ثمّ التركةُ بمبلغها ومؤونة تجهيزها
 * وديونها والدينِ المتعلّق بعينها ووصاياها، ثمّ المناسخةُ (وارثٌ مات قبل القسمة وورثتُه)، ثمّ الحالاتُ الخاصّة
 * (حملٌ أو مفقودٌ أو خنثى بجهته) — وتقريرٌ احترافيّ:
 * الأنصبةُ كسراً ونسبةً ومبلغاً، والأصلُ والتصحيحُ والعولُ والردّ، والمحجوبون، والخطوات، ومقارنةُ
 * المذاهب حين تختلف، ومشاركتُه نصّاً.
 * ⛔ يظهر في حزمة التطوير وحدها بإنذار «تجريبي» (D-027): جسرُ الخلاف إلى المواضع لم يكتمل (19 من 46)،
 * ورفعُ العلم قرارٌ لاحق. والمذهب من اختيار المستخدم؛ وبلا مذهب تُعلن مواضع الخلاف ولا تُحسم.
 */
fun madhhabOf(ui: UiState): Madhhab? = ui.madhhab?.let { m -> Madhhab.entries.firstOrNull { it.name.equals(m, true) } }

/**
 * المترجِم خارج التركيب: مفتاحٌ ووسائطه ← نصٌّ بلغة السياق، والوسيطُ الذي هو مفتاحٌ (أو مفاتيحُ
 * بفاصلة) يُترجم أوّلاً. وما لا مفتاحَ له يُرجَع كما هو (ويحرسه اختبارُ «لا لاتينيّة»).
 */
fun keyResolver(ctx: Context): Tr {
    fun one(k: String): String {
        val id = ctx.resources.getIdentifier(k, "string", ctx.packageName)
        return if (id != 0) ctx.getString(id) else k
    }
    return { key, args ->
        val resolved = args.map { a ->
            if (a.startsWith("faraid_") || a.startsWith("madhhab_") || a.startsWith("zakat_")) a.split(',').joinToString("، ") { one(it) } else a
        }
        val id = ctx.resources.getIdentifier(key, "string", ctx.packageName)
        if (id != 0) ctx.getString(id, *resolved.toTypedArray()) else key
    }
}

/** نص مفتاحٍ ديناميكي بوسائطه، والوسيط الذي هو مفتاح (أو مفاتيح بفاصلة) يُترجم أولاً. */
@Composable
fun keyText(key: String, args: List<String> = emptyList()): String = keyResolver(LocalContext.current)(key, args)

private fun heirKey(h: Heir) = "faraid_heir_${h.name.lowercase()}"

/** «1/6» أو «0» ← كسر؛ وما لا يُقرأ ⇒ null (لا يُخمَّن). */
fun parseFraction(s: String): Fraction? {
    val t = s.trim().replace('٫', '/').map { c -> if (c in '٠'..'٩') '0' + (c - '٠') else c }.joinToString("")
    if (t.isEmpty()) return Fraction.ZERO
    val parts = t.split('/')
    return runCatching {
        if (parts.size == 1) Fraction(parts[0].toLong()) else Fraction(parts[0].toLong(), parts[1].toLong())
    }.getOrNull()
}

/**
 * حالُ الحاسبة كلُّها (المدخلاتُ وأيُّ الوجهين معروض) — حالةٌ مرفوعةٌ تبقى بين المدخلات والتقرير،
 * وتُبنى مملوءةً في اللقطات. `input()` يُخرجها قيماً خالصةً لـ`check` و`buildReport`.
 */
class FaraidCalcState(madhhab: Madhhab? = null) {
    val counts = mutableStateMapOf<Heir, Int>()
    var madhhab by mutableStateOf(madhhab)
    var jiha by mutableStateOf(Jiha.WALAD)
    var mafqud by mutableStateOf(Heir.SON)
    var raja by mutableStateOf<Boolean?>(null)
    var gross by mutableStateOf("")
    var funeral by mutableStateOf("")
    var debts by mutableStateOf("")
    var secured by mutableStateOf("")
    val wasaya = mutableStateListOf<WasiyyaInput>()
    var showReport by mutableStateOf(false)

    // المناسخة: مفتوحةٌ أو لا، والميّتُ الثاني، وورثتُه، ومَن منهم هو نفسُه وارثٌ في الأولى
    var munasakhaOn by mutableStateOf(false)
    var mayyit by mutableStateOf<Heir?>(null)
    val secondCounts = mutableStateMapOf<Heir, Int>()
    val same = mutableStateMapOf<Heir, Heir>()

    fun input() = CalcInput(counts.toMap(), madhhab, jiha, mafqud, raja, gross, funeral, debts, wasaya.toList(), secured,
        if (munasakhaOn) MunasakhaInput(mayyit, secondCounts.toMap(), same.toMap()) else null)

    fun clearMunasakha() {
        munasakhaOn = false; mayyit = null; secondCounts.clear(); same.clear()
    }

    fun clear() {
        counts.clear(); gross = ""; funeral = ""; debts = ""; secured = ""; wasaya.clear(); raja = null; showReport = false
        clearMunasakha()
    }
}

@Composable
fun FaraidScreen(ui: UiState, initial: FaraidCalcState? = null, back: () -> Unit) {
    var drill by remember { mutableStateOf(false) }
    val state = remember { initial ?: FaraidCalcState(madhhabOf(ui)) }
    var mounted by remember { mutableStateOf(true) }
    val madhhab = ui.madhhab
    val revision = ui.learnerRevision
    val pack = ui.prefs.pack
    val plan = ui.plan
    val lens = ui.allowedLens
    val session = remember(ui, ui.prefs, drill, madhhab, revision, pack, plan, lens) {
        FaraidAnswerSession((System.nanoTime() % 100_000).toInt()) {
            mounted && drill && ui.madhhab == madhhab && ui.learnerRevision == revision &&
                ui.prefs.pack == pack && ui.plan == plan && ui.allowedLens == lens
        }
    }
    DisposableEffect(session) { onDispose { session.close() } }
    DisposableEffect(Unit) { onDispose { mounted = false } }
    // الإغلاق فوري قبل إعادة التركيب، سواء بسهم الشاشة أو رجوع النظام.
    val leave: () -> Unit = { if (mounted) { session.close(); mounted = false; back() } }
    BackHandler { leave() }
    Page(stringResource(R.string.faraid_title), leave) { pad ->
    Column(Modifier.padding(pad).padding(horizontal = Spacing.screen).verticalScroll(rememberScrollState())) {
        Spacer(Modifier.height(Spacing.l))
        // ⛔ لا يُرفع هذا الإنذار قبل اكتمال جسر الخلاف وقرار رفع العلم (§ي)
        NoticeBar(stringResource(R.string.faraid_dev_only), error = true)
        Row(horizontalArrangement = Arrangement.spacedBy(Spacing.s)) {
            if (drill) OutlinedButton({ session.close(); drill = false }) { Text(stringResource(R.string.faraid_calc)) }
            else Button({}) { Text(stringResource(R.string.faraid_calc)) }
            if (drill) Button({}) { Text(stringResource(R.string.faraid_drill)) }
            else OutlinedButton({ if (mounted) drill = true }) { Text(stringResource(R.string.faraid_drill)) }
        }
        if (drill) {
            Text(stringResource(R.string.faraid_madhhab_line, madhhabOf(ui)?.let { keyText("madhhab_${it.name.lowercase()}") }
                ?: stringResource(R.string.no_madhhab)), style = MaterialTheme.typography.labelMedium)
            Spacer(Modifier.height(Spacing.s))
            // هوية التركيب تمنع عقدة الزر المعاد استخدامها من توجيه فعل قديم إلى السؤال الجديد.
            key(session, session.seed) { FaraidDrillPane(ui, session) }
        } else if (state.showReport) FaraidReportPane(ui, state) else FaraidInputPane(state)
        Spacer(Modifier.height(Spacing.xl))
    }
    }
}

@Composable
internal fun HeirCounter(h: Heir, count: Int, onChange: (Int) -> Unit) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(keyText(heirKey(h)), Modifier.weight(1f))
        TextButton({ onChange((count - 1).coerceAtLeast(0)) }, enabled = count > 0) { Text("−") }
        Text(digits("$count", LocalResources.current.configuration.locales[0].language), Modifier.width(Spacing.xl),
            textAlign = TextAlign.Center)
        // لا يُعدّ فوق ما يكون: الأبُ واحد، والزوجاتُ أربع (والتحقّقُ يشرح ما سوى ذلك)
        TextButton({ onChange((count + 1).coerceAtMost(maxCount(h))) }, enabled = count < maxCount(h)) { Text("+") }
    }
}

/**
 * العدسة تُنقص التفصيل ولا تُخفي خلافاً (INV-12): الميسَّر يرى الأنصبة وموضع الخلاف، والطالب يرى
 * الحجب والفروض والأصل، والمتقدّم والمتخصص يريان كل خطوة، والمتخصص معها رمز قاعدتها.
 */
fun lensSteps(lens: String, steps: List<Explained>): List<Explained> = when (lens) {
    "simple" -> steps.filter { it.textKey in SIMPLE_KEYS || it.khilaf != null || it.textKey.startsWith("faraid_step_unsupported") }
    "student" -> steps.filter { !it.textKey.startsWith("faraid_step_taseeb_ikhwa") && it.textKey != "faraid_step_tashih" }
    else -> steps
}

/**
 * ما يراه الميسَّر: الأنصبة، وفي التقدير ما يُعطاه كلٌّ الآن وما يوقف، ولماذا امتنع الحساب إن امتنع؛ وفي المناسخة
 * عنوانا المسألتين وسهامُ الميّت الثاني والجامعةُ وسهمُ كلّ وارثٍ منها (بلا النسبة والضرب: هما للطالب فما فوق).
 */
private val SIMPLE_KEYS = setOf("faraid_step_sahm", "faraid_step_taqdir_yuta", "faraid_step_mawquf",
    "faraid_step_taqdir_haml_bila_madhhab", "faraid_step_taqdir_khuntha_raja", "faraid_step_taqdir_khuntha_tasawi",
    "faraid_step_munasakha_ula", "faraid_step_munasakha_thaniya", "faraid_step_munasakha_mayyit",
    "faraid_step_munasakha_la_sahm", "faraid_step_munasakha_jamia", "faraid_step_munasakha_sahm_ula",
    "faraid_step_munasakha_sahm_thaniya")

/** رموز المجهول في أقسام الورثة: كلٌّ منها يُحسب بالتقدير (`Taqdir.solve`) بعد أن تُسمّى جهته. */
val MAJHUL_HEIRS = listOf(Heir.HAML, Heir.MAFQUD, Heir.KHUNTHA)

/** مَن يُختار مفقوداً: أشهرُ ما في كتب الفرائض، قائمةً قصيرة لا ستّةً وثلاثين صنفاً (INV-10). */
val MAFQUD_CHOICES = listOf(Heir.SON, Heir.DAUGHTER, Heir.SON_SON, Heir.HUSBAND, Heir.WIFE, Heir.FATHER,
    Heir.FULL_BROTHER, Heir.FULL_SISTER, Heir.PAT_BROTHER, Heir.MAT_SIBLING)

/**
 * المجهول المسمّى من التركة: رمزٌ واحدٌ من رموز المجهول بعددٍ واحد، بجهته المختارة؛ وإلا `null`
 * (فيُعلن الحلّالُ امتناعه بسببه كما كان).
 */
fun majhulOf(estate: Estate, jiha: Jiha, mafqud: Heir, raja: Boolean?): Majhul? {
    val m = estate.filterKeys { it in MAJHUL_HEIRS }.filterValues { it > 0 }
    if (m.size != 1 || m.values.single() != 1) return null
    return when (m.keys.single()) {
        Heir.KHUNTHA -> KhunthaMushkil(jiha, raja)
        Heir.HAML -> Haml(jiha)
        else -> Mafqud(mafqud)
    }
}

@Composable
private fun Steps(steps: List<Explained>, lens: String) {
    Text(stringResource(R.string.faraid_steps), style = MaterialTheme.typography.titleMedium, modifier = Modifier.padding(top = Spacing.m))
    lensSteps(lens, steps).forEachIndexed { i, x ->
        Text("${i + 1}. " + keyText(x.textKey, x.args), Modifier.padding(vertical = Spacing.xxs))
        // المتخصص يرى القاعدة برمزها؛ وإحالتها إلى موضعها تنتظر M5.3 (D-027)
        if (lens == "expert" && x.rule != null) {
            Text("   ${x.rule}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.outline)
        }
    }
}

/** لغةُ الواجهة من الموارد المزوَّدة، لا من إعداد لغة النظام. */
@Composable
private fun uiLang(): String = LocalResources.current.configuration.locales[0].language

// ── الوجه الأوّل: المدخلات ───────────────────────────────────────────────────────────

/** حقلُ مبلغٍ: يتحقّق من مدخله ويشرح الخطأ تحته بلغة الواجهة، وإلا ذكّر بصيغته. */
@Composable
internal fun AmountField(value: String, label: String, error: String?, onChange: (String) -> Unit) {
    OutlinedTextField(
        value, onChange, Modifier.fillMaxWidth().padding(vertical = Spacing.xxs),
        label = { Text(label) }, singleLine = true, isError = error != null,
        supportingText = { Text(if (error != null) keyText(error) else stringResource(R.string.faraid_amount_hint)) },
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Decimal),
    )
}

@Composable
private fun FaraidInputPane(state: FaraidCalcState) {
    val input = state.input()
    val checked = check(input)
    val estate = input.estate
    // التنبيهاتُ الحيّة (الثلث · الوصيّةُ لوارث · الاستغراق) من الحساب نفسه، ولا تُحسب إلا على مدخلٍ سليم
    val report = if (checked.ok) remember(input) { runCatching { buildReport(input, checked) }.getOrNull() } else null
    val fmt = ReportFormat(uiLang(), keyResolver(LocalContext.current))

    GroupTitle(stringResource(R.string.faraid_madhhab_pick))
    Chips(listOf<Madhhab?>(null) + Madhhab.entries, { it == state.madhhab },
        { m -> m?.let { keyText("madhhab_${it.name.lowercase()}") } ?: stringResource(R.string.no_madhhab) }) { state.madhhab = it }

    // النتيجةُ في متناول اليد لا تحت ستّةٍ وثلاثين صفّاً (INV-10): ملخّصُ الورثة وزرُّ التقرير أوّلاً
    if (estate.isNotEmpty()) {
        Text(fmt.t("faraid_r_heirs_line", listOf(estate.entries.sortedBy { it.key.ordinal }
            .joinToString(fmt.listSep) { (h, n) -> fmt.heirCount(h, n) })), Modifier.padding(top = Spacing.m))
        // خطأُ الورثة بجوار الزرّ المعطَّل: لا يُترك المستخدمُ يبحث عن سببه في أسفل الصفحة
        checked.heirErrors.forEach { Text(fmt.t(it), color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall) }
        ReportButtons(state, checked.ok)
    }

    GroupTitle(stringResource(R.string.faraid_section_heirs))
    HeirSections(state.counts, groups = HeirGroup.entries - HeirGroup.SPECIAL)

    GroupTitle(stringResource(R.string.faraid_section_tarika))
    Text(stringResource(R.string.faraid_tarika_hint), style = MaterialTheme.typography.bodySmall,
        color = MaterialTheme.colorScheme.onSurfaceVariant)
    val err = checked.fieldErrors
    AmountField(state.gross, stringResource(R.string.faraid_tarika_gross), err["gross"]) { state.gross = it }
    AmountField(state.funeral, stringResource(R.string.faraid_tarika_funeral), err["funeral"]) { state.funeral = it }
    AmountField(state.debts, stringResource(R.string.faraid_tarika_debts), err["debts"]) { state.debts = it }
    // الدينُ المتعلّقُ بعين التركة: يُبيَّن ترتيبُه في التقرير، ويُعلن حين يزاحم التجهيزَ (موضعُ خلافٍ لم يُربط)
    AmountField(state.secured, stringResource(R.string.faraid_tarika_secured), err["secured"]) { state.secured = it }
    Text(stringResource(R.string.faraid_tarika_wasaya), style = MaterialTheme.typography.titleSmall,
        modifier = Modifier.padding(top = Spacing.s))
    // الموصى له: غيرُ وارث، أو قريبٌ من المذكورين في التركة (ويُعرف أوارثٌ هو عند الموت من الحلّ نفسه)
    val relatives = estate.keys.filter { it !in MAJHUL_HEIRS }.sortedBy { it.ordinal }
    state.wasaya.forEachIndexed { i, w ->
        AmountField(w.amount, fmt.t("faraid_wasiyya_amount", listOf("${i + 1}")), err[wasiyyaField(i)]) {
            state.wasaya[i] = w.copy(amount = it)
        }
        Text(stringResource(R.string.faraid_wasiyya_to), style = MaterialTheme.typography.labelLarge)
        Chips(listOf<Heir?>(null) + relatives, { it == w.to?.takeIf { h -> h in relatives } },
            { h -> h?.let { keyText(heirKey(it)) } ?: stringResource(R.string.faraid_wasiyya_ajnabi) }) { state.wasaya[i] = w.copy(to = it) }
        TextButton({ state.wasaya.removeAt(i) }) { Text(stringResource(R.string.faraid_wasiyya_remove)) }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
    }
    OutlinedButton({ state.wasaya.add(WasiyyaInput()) }) { Text(stringResource(R.string.faraid_wasiyya_add)) }
    report?.warnings?.forEach { w ->
        Spacer(Modifier.height(Spacing.s))
        NoticeBar(fmt.t(w))
    }

    MunasakhaInputs(state, estate, checked, fmt)

    GroupTitle(stringResource(R.string.faraid_group_special))
    Text(stringResource(R.string.faraid_special_hint), style = MaterialTheme.typography.bodySmall,
        color = MaterialTheme.colorScheme.onSurfaceVariant)
    MAJHUL_HEIRS.forEach { h -> HeirCounter(h, state.counts[h] ?: 0) { state.counts[h] = it } }
    MajhulPickers(state, checked.majhul)

    // أخطاءُ الورثة بلغة الواجهة، ثمّ زرُّ التقرير
    if (estate.isNotEmpty()) checked.heirErrors.forEach {
        Text(fmt.t(it), color = MaterialTheme.colorScheme.error, modifier = Modifier.padding(top = Spacing.s))
    }
    if (estate.isNotEmpty() && !checked.ok) {
        Text(stringResource(R.string.faraid_err_fix_first), color = MaterialTheme.colorScheme.error,
            style = MaterialTheme.typography.labelMedium, modifier = Modifier.padding(top = Spacing.s))
    }
    Spacer(Modifier.height(Spacing.m))
    if (estate.isEmpty()) Text(stringResource(R.string.faraid_err_no_heirs), style = MaterialTheme.typography.labelMedium)
    ReportButtons(state, checked.ok && estate.isNotEmpty())
}

/**
 * المناسخة (§ي (٢)): زرٌّ يفتحها، ثمّ مَن مات قبل القسمة (من ورثة الأولى)، وورثتُه أقساماً كورثة الأولى، ثمّ لكلّ صنفٍ
 * منهم «هو نفسُه وارثٌ في الأولى؟» — اختياريٌّ ليُجمع له نصيباه، ولا يُعرض إلا ما يوافقه جنساً وبقي منه أحد.
 * ⛔ مناسخةٌ واحدةٌ بإعلانٍ صريح: المحرّكُ لا يحسب أكثرَ من ميّتٍ قبل القسمة (`MUNASAKHAT_MUTAADDIDA`).
 */
@Composable
private fun MunasakhaInputs(state: FaraidCalcState, estate: Estate, checked: Checked, fmt: ReportFormat) {
    GroupTitle(stringResource(R.string.faraid_section_munasakha))
    Text(stringResource(R.string.faraid_munasakha_hint), style = MaterialTheme.typography.bodySmall,
        color = MaterialTheme.colorScheme.onSurfaceVariant)
    if (!state.munasakhaOn) {
        OutlinedButton({ state.munasakhaOn = true }, Modifier.padding(top = Spacing.s)) { Text(stringResource(R.string.faraid_munasakha_add)) }
        return
    }
    Spacer(Modifier.height(Spacing.s))
    NoticeBar(stringResource(R.string.faraid_munasakha_one))
    Text(stringResource(R.string.faraid_munasakha_who), Modifier.padding(top = Spacing.s), style = MaterialTheme.typography.labelLarge)
    val candidates = estate.keys.filter { it !in MAJHUL_HEIRS }.sortedBy { it.ordinal }
    Chips(candidates, { it == state.mayyit }, { keyText(heirKey(it)) }) { state.mayyit = it }
    Text(stringResource(R.string.faraid_munasakha_heirs), Modifier.padding(top = Spacing.s), style = MaterialTheme.typography.titleSmall)
    HeirSections(state.secondCounts, groups = HeirGroup.entries - HeirGroup.SPECIAL)
    val second = state.secondCounts.filterValues { it > 0 }.toSortedMap(compareBy { it.ordinal })
    val mayyit = state.mayyit?.takeIf { it in candidates }
    if (mayyit != null && second.isNotEmpty()) {
        val rows = second.keys.map { it to sameCandidates(estate, mayyit, it) }.filter { it.second.isNotEmpty() }
        if (rows.isNotEmpty()) {
            Text(stringResource(R.string.faraid_munasakha_same), Modifier.padding(top = Spacing.m), style = MaterialTheme.typography.labelLarge)
            rows.forEach { (y, options) ->
                Text(fmt.heirCount(y, second.getValue(y)), Modifier.padding(top = Spacing.xs), style = MaterialTheme.typography.bodyMedium)
                Chips(listOf<Heir?>(null) + options, { it == state.same[y]?.takeIf { h -> h in options } },
                    { h -> h?.let { keyText(heirKey(it)) } ?: stringResource(R.string.faraid_munasakha_same_none) }) { h ->
                    if (h == null) state.same.remove(y) else state.same[y] = h
                }
            }
        }
    }
    checked.munasakhaErrors.forEach {
        Text(fmt.t(it), Modifier.padding(top = Spacing.xs), color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
    }
    TextButton({ state.clearMunasakha() }) { Text(stringResource(R.string.faraid_munasakha_remove)) }
}

@Composable
private fun ReportButtons(state: FaraidCalcState, enabled: Boolean) {
    Row(Modifier.padding(vertical = Spacing.s), horizontalArrangement = Arrangement.spacedBy(Spacing.s)) {
        Button({ state.showReport = true }, enabled = enabled) { Text(stringResource(R.string.faraid_show_report)) }
        TextButton({ state.clear() }) { Text(stringResource(R.string.faraid_clear)) }
    }
}

/** منتقي الجهة (M6 فوق M5.1): لا يظهر إلا حين يُدخَل حملٌ أو مفقودٌ أو خنثى. */
@Composable
private fun MajhulPickers(state: FaraidCalcState, majhul: Majhul?) {
    when {
        majhul is Mafqud -> {
            Text(stringResource(R.string.faraid_taqdir_mafqud_who), style = MaterialTheme.typography.labelLarge)
            Chips(MAFQUD_CHOICES, { it == state.mafqud }, { keyText(heirKey(it)) }) { state.mafqud = it }
        }
        majhul != null -> {
            Text(stringResource(R.string.faraid_taqdir_jiha), style = MaterialTheme.typography.labelLarge)
            Chips(Jiha.entries, { it == state.jiha }, { keyText(FaraidExplain.jihaKey(it)) }) { state.jiha = it }
            // رجاءُ الاتضاح لا يغيّر الحساب إلا عند الحنابلة: فلا يُسأل عنه غيرُهم
            if (majhul is KhunthaMushkil && state.madhhab == Madhhab.HANBALI) {
                Text(stringResource(R.string.faraid_taqdir_raja), style = MaterialTheme.typography.labelLarge)
                Chips(listOf(true, false), { it == state.raja },
                    { stringResource(if (it) R.string.faraid_taqdir_raja_yes else R.string.faraid_taqdir_raja_no) }) { state.raja = it }
            }
        }
    }
}

/**
 * الورثة أقساماً لا قائمةً واحدةً من ستّةٍ وثلاثين صنفاً (INV-10): الزوجان · الفروع · الأصول ·
 * الحواشي · ذوو الأرحام · الحالات الخاصّة. وذوو الأرحام **مطويّون افتراضاً** لأنهم لا يرثون إلا
 * حين لا صاحبَ فرضٍ ولا عصبة — ويُنشَرون بأنفسهم إن كان فيهم وارثٌ مُدخَل، فلا يُخفى ما في التركة.
 * و`groups` يختار الأقسام (الحاسبةُ تعرض «الحالات الخاصّة» بعد التركة مع منتقي جهتها).
 */
@Composable
fun HeirSections(counts: MutableMap<Heir, Int>, arhamOpen: Boolean = false, groups: List<HeirGroup> = HeirGroup.entries) {
    var open by remember { mutableStateOf(arhamOpen) }
    heirsByGroup().filter { it.first in groups }.forEach { (group, heirs) ->
        val foldable = group == HeirGroup.ARHAM
        val entered = heirs.any { (counts[it] ?: 0) > 0 }
        val shown = !foldable || open || entered
        Row(Modifier.fillMaxWidth().padding(top = Spacing.m), verticalAlignment = Alignment.CenterVertically) {
            Text(keyText("faraid_group_${group.name.lowercase()}"), Modifier.weight(1f),
                style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)
            // لا يُطوى قسمٌ فيه وارثٌ مُدخَل: الطيُّ يُخفي ما في التركة
            if (foldable && !entered) TextButton({ open = !open }) {
                Text(stringResource(if (open) R.string.faraid_group_hide else R.string.faraid_group_show) +
                    digits(" (${heirs.size})", uiLang()))
            }
        }
        HorizontalDivider()
        if (shown) heirs.forEach { h -> HeirCounter(h, counts[h] ?: 0) { counts[h] = it } }
    }
}

// ── الوجه الثاني: التقرير ────────────────────────────────────────────────────────────

/** عنوانُ قسمٍ في التقرير وأسطرُه (لا يُعرض قسمٌ فارغ). */
@Composable
internal fun ReportSection(title: String, lines: List<String>) {
    if (lines.isEmpty()) return
    GroupTitle(title)
    lines.forEach { Text(it, Modifier.padding(vertical = Spacing.xxs), style = MaterialTheme.typography.bodyMedium) }
}

@Composable
private fun FaraidReportPane(ui: UiState, state: FaraidCalcState) {
    val ctx = LocalContext.current
    val lang = uiLang()
    val fmt = ReportFormat(lang, keyResolver(ctx))
    val input = state.input()
    val checked = check(input)
    val report = if (checked.ok) remember(input) { runCatching { buildReport(input, checked) }.getOrNull() } else null
    Row(Modifier.padding(vertical = Spacing.s), horizontalArrangement = Arrangement.spacedBy(Spacing.s)) {
        OutlinedButton({ state.showReport = false }) { Text(stringResource(R.string.faraid_edit_inputs)) }
        // المشاركةُ نصّاً بورقة النظام (لا إنترنت ولا إذن): يختار المستخدمُ أين يرسله
        if (report != null) Button({
            val text = fmt.text(report, ui.lens)
            val send = Intent(Intent.ACTION_SEND).setType("text/plain")
                .putExtra(Intent.EXTRA_SUBJECT, fmt.t("faraid_r_text_title")).putExtra(Intent.EXTRA_TEXT, text)
            runCatching { ctx.startActivity(Intent.createChooser(send, null).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) }
        }) { Text(stringResource(R.string.faraid_r_share)) }
    }
    if (report == null) {
        // لا يبلغه مدخلٌ سليم؛ وإن بلغه (مدخلٌ فاسدٌ أو حسابٌ رمى) قيل ذلك ولم يُعرض شيء
        NoticeBar(stringResource(R.string.faraid_err_fix_first), error = true)
        return
    }
    Text(stringResource(R.string.faraid_r_title), style = MaterialTheme.typography.titleLarge, modifier = Modifier.padding(top = Spacing.s))
    Text(fmt.t("faraid_madhhab_line", listOf(report.madhhab?.let(fmt::madhhab) ?: stringResource(R.string.no_madhhab))),
        style = MaterialTheme.typography.labelMedium)
    Text(fmt.t("faraid_r_heirs_line", listOf(report.estate.entries.sortedBy { it.key.ordinal }
        .joinToString(fmt.listSep) { (h, n) -> fmt.heirCount(h, n) })), style = MaterialTheme.typography.bodyMedium)
    // المناسخة: مَن مات قبل القسمة وورثتُه، وإن لم يكن له سهمٌ في الأولى قيل إنّه لا مناسخة
    fmt.munasakhaLine(report)?.let { Text(it, style = MaterialTheme.typography.bodyMedium) }
    fmt.laSahmLine(report)?.let {
        Spacer(Modifier.height(Spacing.xs))
        NoticeBar(it)
    }
    val compare = report.matrix != null || report.munasakha?.compare != null
    report.unsupported?.let {
        Spacer(Modifier.height(Spacing.s))
        NoticeBar(fmt.t(it, report.unsupportedArgs), error = true)
        if (compare) Text(stringResource(R.string.faraid_r_see_compare), style = MaterialTheme.typography.labelMedium)
    }
    if (report.rows.isNotEmpty()) {
        GroupTitle(stringResource(R.string.faraid_r_shares))
        SharesTable(report, fmt)
        Text(stringResource(R.string.faraid_r_percent_note), style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
    ReportSection(fmt.baseTitle(report), fmt.baseLines(report))
    val tarika = fmt.tarikaLines(report)
    if (tarika.isNotEmpty() || report.warnings.isNotEmpty()) {
        GroupTitle(stringResource(R.string.faraid_r_tarika))
        tarika.forEach { Text(it, Modifier.padding(vertical = Spacing.xxs), style = MaterialTheme.typography.bodyMedium) }
        report.warnings.forEach { w -> Spacer(Modifier.height(Spacing.xs)); NoticeBar(fmt.t(w)) }
    }
    if (report.majhul == null && report.unsupported == null) {
        ReportSection(stringResource(R.string.faraid_r_hajb), fmt.hajbLines(report).ifEmpty { listOf(stringResource(R.string.faraid_r_no_hajb)) })
    }
    ReportSection(stringResource(R.string.faraid_steps), fmt.stepLines(report, ui.lens))
    report.matrix?.let { CompareTable(fmt.compareRows(it), fmt.causes(it), emptyList(), fmt, report.madhhab) }
    report.munasakha?.compare?.let { CompareTable(fmt.compareRows(it), fmt.causes(it), fmt.compareNotes(it), fmt, report.madhhab) }
    Text(stringResource(R.string.not_fatwa), style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = Spacing.l))
}

/** جدولُ الأنصبة: الوارثُ وعددُه · النصيبُ كسراً · النسبة · المبلغ (إن أُعطي)، ونصيبُ الرأس تحته. */
@Composable
internal fun SharesTable(r: FaraidReport, fmt: ReportFormat) {
    val money = r.rows.any { it.amount != null }
    val c = MaterialTheme.colorScheme
    Row(Modifier.fillMaxWidth().background(c.surfaceContainer, Radius.s).padding(Spacing.s)) {
        Text(stringResource(R.string.faraid_r_col_heir), Modifier.weight(1.4f), fontWeight = FontWeight.Bold, style = MaterialTheme.typography.labelLarge)
        Text(stringResource(R.string.faraid_r_col_share), Modifier.weight(0.8f), fontWeight = FontWeight.Bold, style = MaterialTheme.typography.labelLarge, textAlign = TextAlign.Center)
        Text(stringResource(R.string.faraid_r_col_percent), Modifier.weight(0.9f), fontWeight = FontWeight.Bold, style = MaterialTheme.typography.labelLarge, textAlign = TextAlign.Center)
        if (money) Text(stringResource(R.string.faraid_r_col_amount), Modifier.weight(1.3f), fontWeight = FontWeight.Bold, style = MaterialTheme.typography.labelLarge, textAlign = TextAlign.End)
    }
    r.rows.forEach { row ->
        Row(Modifier.fillMaxWidth().padding(horizontal = Spacing.s, vertical = Spacing.xs), verticalAlignment = Alignment.Top) {
            Column(Modifier.weight(1.4f)) {
                Text(fmt.rowName(row), style = MaterialTheme.typography.bodyMedium)
                // في المناسخة: سهامُ الرأس من الجامعة (ومن كلّ مسألةٍ لمن هو نفسُه فيهما)
                fmt.sihamText(row)?.let { Text(it, style = MaterialTheme.typography.labelSmall, color = c.onSurfaceVariant) }
                row.perHead?.takeIf { row.count > 1 }?.let {
                    Text(fmt.t("faraid_r_per_head", listOf(fmt.money(it))), style = MaterialTheme.typography.labelSmall, color = c.onSurfaceVariant)
                }
            }
            Text(fmt.shareText(row), Modifier.weight(0.8f), textAlign = TextAlign.Center, style = MaterialTheme.typography.bodyMedium)
            Text(fmt.pct(row.share), Modifier.weight(0.9f), textAlign = TextAlign.Center, style = MaterialTheme.typography.bodyMedium)
            if (money) Text(row.amount?.let(fmt::money) ?: "", Modifier.weight(1.3f), textAlign = TextAlign.End, style = MaterialTheme.typography.bodyMedium)
        }
        HorizontalDivider(color = c.outlineVariant)
    }
}

/**
 * مقارنةُ المذاهب جدولاً — للمسألة الواحدة (`solveAll`) وللمناسخة (`munasakhaCompare`) بصفوفٍ يصوغها `ReportFormat`:
 * الورثةُ صفوفاً والمذاهبُ الأربعةُ أعمدةً بترتيبها الزمنيّ، وعمودُ مذهب المستخدم مميَّزٌ بلونه لا مرجَّح.
 * ⛔ حكايةٌ لا ترجيح، ومواضعُ الخلاف تُسمّى ويُقال إنّ ربطها بمواضعها في كتب الفرائض لم يكتمل.
 */
@Composable
private fun CompareTable(rows: List<CompareRow>, causes: List<String>, notes: List<String>, fmt: ReportFormat, mine: Madhhab?) {
    val c = MaterialTheme.colorScheme
    // يسع عرضَ الهاتف (411dp ناقصاً الهامشين) بلا تمرير؛ والتمريرُ باقٍ لخطٍّ أكبر
    val nameW = 92.dp
    val cellW = 71.dp
    GroupTitle(stringResource(R.string.faraid_r_compare))
    Text(stringResource(R.string.faraid_r_compare_note), style = MaterialTheme.typography.bodySmall)
    Column(Modifier.padding(top = Spacing.s).horizontalScroll(rememberScrollState())) {
        Row(Modifier.background(c.surfaceContainer, Radius.s).padding(vertical = Spacing.s)) {
            Text(stringResource(R.string.faraid_r_col_heir), Modifier.width(nameW).padding(horizontal = Spacing.s),
                style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold)
            Madhhab.entries.forEach { md ->
                Text(fmt.madhhab(md), Modifier.width(cellW).padding(horizontal = Spacing.xs), textAlign = TextAlign.Center,
                    style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold,
                    color = if (md == mine) c.primary else c.onSurface)
            }
        }
        rows.forEach { row ->
            Row(Modifier.padding(vertical = Spacing.xs), verticalAlignment = Alignment.CenterVertically) {
                Text(row.name, Modifier.width(nameW).padding(horizontal = Spacing.s), style = MaterialTheme.typography.bodyMedium,
                    fontWeight = if (row.differs) FontWeight.Bold else FontWeight.Normal)
                row.cells.forEachIndexed { j, cell ->
                    Text(cell, Modifier.width(cellW).padding(horizontal = Spacing.xs), textAlign = TextAlign.Center,
                        style = MaterialTheme.typography.bodySmall,
                        color = if (Madhhab.entries[j] == mine) c.primary else c.onSurface)
                }
            }
            HorizontalDivider(Modifier.width(nameW + cellW * 4), color = c.outlineVariant)
        }
    }
    notes.forEach { Text(it, Modifier.padding(top = Spacing.s), style = MaterialTheme.typography.bodySmall) }
    causes.takeIf { it.isNotEmpty() }?.let {
        Text(fmt.t("faraid_r_causes", listOf(it.joinToString(fmt.listSep))), Modifier.padding(top = Spacing.s), style = MaterialTheme.typography.bodyMedium)
    }
    Text(stringResource(R.string.faraid_r_sources_pending), style = MaterialTheme.typography.labelSmall, color = c.onSurfaceVariant)
}

@Composable
private fun FaraidDrillPane(ui: UiState, session: FaraidAnswerSession) {
    val madhhab = madhhabOf(ui)
    val seed = session.seed
    // أضعف مهارات الباب أولاً («تمرّن على خطئك»)، وإلا مهارةٌ بحسب البذرة. والمجمّع مهاراتُ التركة
    // الواحدة ومعها مهاراتُ التقدير مجمّعاً منفصلاً (`FaraidDrill.pool`)
    val pool = FaraidDrill.pool(madhhab)
    val skill = remember(session, seed, madhhab) {
        val states = ui.prefs.learner()
        val weak = LearnerModel.weaknesses(states.values.filter { it.skill in pool }, 3).map { it.first }
        weak.firstOrNull { it in pool } ?: pool[Math.floorMod(seed, pool.size)]
    }
    // مسألة تقدير: ورثةٌ معلومون ومجهولٌ بجهته؛ وإلا تركةٌ واحدة بلا مجهول
    val taqdir = remember(session, seed, madhhab) { if (FaraidDrill.isTaqdir(skill)) FaraidDrill.taqdirProblem(skill, seed, madhhab) else null }
    val estate = remember(session, seed, madhhab) { if (FaraidDrill.isTaqdir(skill)) taqdir?.first else FaraidDrill.problem(skill, seed, madhhab) }
    val given = remember(session, seed) { mutableStateMapOf<Heir, String>() }
    val result = session.result
    if (estate == null) {
        Text(stringResource(R.string.no_exercises))
        return
    }
    val majhul = taqdir?.second
    Text(stringResource(R.string.faraid_drill_q), style = MaterialTheme.typography.titleMedium)
    estate.forEach { (h, n) -> Text("• ${bidi(keyText(heirKey(h)))} × $n") }
    // الخنثى برأسه يُسأل عن نصيبه؛ والحمل والمفقود لا يُعطيان شيئاً قبل البيان فلا يُسأل عنهما
    val asked = estate.keys.toList() + listOfNotNull(Heir.KHUNTHA.takeIf { majhul is KhunthaMushkil })
    if (majhul != null) {
        val (who, what) = when (majhul) {
            is KhunthaMushkil -> heirKey(Heir.KHUNTHA) to FaraidExplain.jihaKey(majhul.jiha)
            is Haml -> heirKey(Heir.HAML) to FaraidExplain.jihaKey(majhul.jiha)
            is Mafqud -> heirKey(Heir.MAFQUD) to heirKey(majhul.heir)
        }
        Text("• " + keyText("faraid_drill_majhul", listOf(who, what)))
        val raja = (majhul as? KhunthaMushkil)?.yurjaIttidah
        if (madhhab == Madhhab.HANBALI && raja != null) {
            Text("  " + stringResource(if (raja) R.string.faraid_taqdir_raja_yes else R.string.faraid_taqdir_raja_no))
        }
        Text(stringResource(R.string.faraid_drill_q_taqdir), style = MaterialTheme.typography.titleSmall)
    }
    Text(stringResource(if (majhul != null) R.string.faraid_answer_hint_taqdir else R.string.faraid_answer_hint),
        style = MaterialTheme.typography.labelMedium)
    asked.forEach { h ->
        OutlinedTextField(given[h] ?: "", { given[h] = it }, Modifier.fillMaxWidth().padding(vertical = Spacing.xxs),
            label = { Text(keyText(heirKey(h))) }, singleLine = true, enabled = result == null)
    }
    val parsed = asked.associateWith { parseFraction(given[it] ?: "") }
    val r = result
    if (r == null) {
        Button({
            session.submit(seed) {
                val answer = parsed.mapValues { it.value!! }
                val errors: List<String>
                val skills: Set<String>
                if (majhul != null) {
                    errors = FaraidDiagnosis.diagnoseTaqdir(estate, majhul, madhhab, answer)
                    skills = FaraidSkills.ofTaqdir(Taqdir.solve(estate, majhul, madhhab))
                } else {
                    errors = FaraidDiagnosis.diagnose(estate, madhhab, answer)
                    skills = FaraidSkills.of(Faraid.solve(estate, madhhab))
                }
                val grade = Grade(errors.isEmpty(), if (errors.isEmpty()) 1.0 else 0.0, errors)
                val states = ui.prefs.learner()
                for (s in skills) states[s] = LearnerModel.update(states[s] ?: LearnerState(s), grade, today())
                ui.prefs.saveLearner(states)
                ui.prefs.countExercise(today())
                errors
            }
        }, Modifier.fillMaxWidth(), enabled = parsed.values.all { it != null }) { Text(stringResource(R.string.check)) }
    } else {
        Text(stringResource(if (r.isEmpty()) R.string.correct else R.string.incorrect), style = MaterialTheme.typography.titleMedium)
        r.forEach { Text("• " + keyText(it.replace(':', '_'))) }
        if (r.isNotEmpty()) Steps(if (majhul != null) FaraidExplain.explainTaqdir(estate, majhul, madhhab)
            else FaraidExplain.explain(estate, madhhab), ui.lens)
        Button({ session.next(seed) }, Modifier.fillMaxWidth()) { Text(stringResource(R.string.faraid_new_problem)) }
    }
}
