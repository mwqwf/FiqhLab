package app.fiqhlab

import android.content.Context
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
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
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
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
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import app.fiqhlab.engine.Capabilities
import app.fiqhlab.engine.Feature
import app.fiqhlab.engine.strOrNull
import app.fiqhlab.packs.faraid.BigFraction
import app.fiqhlab.packs.faraid.FaraidExplain
import app.fiqhlab.packs.faraid.FaraidMatrix
import app.fiqhlab.packs.faraid.Heir
import app.fiqhlab.packs.faraid.HeirGroup
import app.fiqhlab.packs.faraid.Jiha
import app.fiqhlab.packs.faraid.KhilafMap
import app.fiqhlab.packs.faraid.KhilafSource
import app.fiqhlab.packs.faraid.KhunthaMushkil
import app.fiqhlab.packs.faraid.Madhhab
import app.fiqhlab.packs.faraid.Mafqud
import app.fiqhlab.packs.faraid.Sabab
import app.fiqhlab.packs.faraid.WasfAsk
import app.fiqhlab.packs.faraid.WasfAskCode
import app.fiqhlab.packs.faraid.WasfDraft
import app.fiqhlab.packs.faraid.WasfSex
import java.math.BigInteger

/*
 * MW.7 · واجهةُ حساب المواريث (P-015 · D-144 · D-285): معالجٌ من أربع خطوات (التركة ← الورثة ← الموانع ← التأكيد)
 * يُخفي ما لا يُحتاج (INV-10)، وحقلُ وصفٍ حرٍّ عربيٍّ يملأ النموذج ويسأل عند الغموض، ثم النتيجةُ على المذهب المختار
 * مجّاناً والمصفوفةُ الرباعيّة بمواضعها في Pro (D-144 (٦))، وسطرُ «حكايةٌ لا فتوى» ثابتٌ في رأس النتيجة (INV-04).
 * ⛔ في حزمة التطوير وحدها حتى M5.3 وتمامِ جسر الخلاف (D-041 · D-144 (٣)). ولا يُشحن `WasfParserEn` (D-261 · D-262).
 * ⛔ لا قطعَ للنصّ: العناوينُ والأسطرُ تلتفّ ولا تُقصّ (درسُ بطاقة القسم b6f91db).
 */

/** حالُ المعالج المرفوعة (تُبنى مملوءةً في اللقطات). `input()` يُخرجها قيماً خالصةً للمنطق. */
class MirathState(madhhab: Madhhab? = null) {
    var step by mutableStateOf(MirathStep.TARIKA)
    val counts = mutableStateMapOf<Heir, Int>()
    var madhhab by mutableStateOf(madhhab)
    var jiha by mutableStateOf(Jiha.WALAD)
    var mafqud by mutableStateOf(Heir.SON)
    var raja by mutableStateOf<Boolean?>(null)
    var gross by mutableStateOf("")
    var funeral by mutableStateOf("")
    var debts by mutableStateOf("")
    val wasaya = mutableStateListOf<WasiyyaInput>()
    var mawaniAsked by mutableStateOf<Boolean?>(null)
    val mawani = mutableStateListOf<ManiInput>()

    /** النتيجةُ بعد «احسب» وحده؛ و«عدّل المدخلات» يعيد المعالج بما فيه. */
    var result by mutableStateOf<MirathResult?>(null)

    // الوصفُ الحرّ: مطويٌّ حتى يُطلب (INV-10)، ومسودّتُه وأجوبةُ أسئلتها
    var wasfOpen by mutableStateOf(false)
    private var wasfSession by mutableStateOf(WasfSession())
    var wasfText: String
        get() = wasfSession.text
        set(value) { wasfSession = wasfSession.edit(value) }
    val draft get() = wasfSession.draft
    val answers get() = wasfSession.answers
    val deceased get() = wasfSession.deceased
    val wasfError get() = wasfSession.error
    val wasfNotes get() = wasfSession.notes

    fun input() = MirathInput(counts.toMap(), madhhab, jiha, mafqud, raja, gross, funeral, debts, wasaya.toList(),
        mawaniAsked, mawani.toList())

    /** يحلّل الوصف محلّيّاً (لا شبكة ولا تخزين، INV-07) — يملأ المسودّة لا النموذج. */
    fun parseWasf() { wasfSession = wasfSession.parse() }

    fun answerWasf(expected: WasfDraft, index: Int, counts: Map<Heir, Int>) {
        wasfSession = wasfSession.answer(expected, index, counts)
    }

    fun answerWasfSex(expected: WasfDraft, index: Int, sex: WasfSex) {
        wasfSession = wasfSession.answerSex(expected, index, sex)
    }

    fun wasfReady(expected: WasfDraft): Boolean = wasfSession.ready(expected)

    /** يبقى النداء بلا معامل متاحًا؛ زر العرض يمرر هوية المسودة التي عرضها. */
    fun fillFromWasf() { fillFromWasf(draft) }

    /** يملأ النموذج من المسودّة المؤكَّدة ويعيد المعالج إلى أوّله للمراجعة. ⛔ لا يحسب. */
    fun fillFromWasf(expected: WasfDraft?) {
        val outcome = wasfSession.fill(expected)
        wasfSession = outcome.session
        val fill = outcome.fill ?: return
        counts.clear()
        counts.putAll(fill.counts)
        fill.gross?.let { gross = it }
        fill.funeral?.let { funeral = it }
        fill.debts?.let { debts = it }
        fill.wasiyya?.let { wasaya.clear(); wasaya += WasiyyaInput(it) }
        // الموانعُ لا يذكرها الوصف: تُسأل من جديد ولا تُفترض
        mawaniAsked = null
        mawani.clear()
        step = MirathStep.TARIKA
    }
}

/** جسرُ الخلاف المشحونُ أصلاً في حزمة الفرائض (`faraid/khilaf_map.jsonl`)؛ وبدونه كلُّ رمزٍ «لم يُربط مصدره». */
fun faraidKhilafMapOf(ctx: Context): KhilafMap = runCatching {
    ctx.assets.open("faraid/khilaf_map.jsonl").use { KhilafMap.parse(it.readBytes().decodeToString()) }
}.getOrDefault(KhilafMap.EMPTY)

private fun heirKeyMw(h: Heir) = "faraid_heir_${h.name.lowercase()}"

private fun stepKey(s: MirathStep) = "faraid_mw_step_${s.name.lowercase()}"

@Composable
private fun mwLang(): String = LocalResources.current.configuration.locales[0].language

@Composable
fun MirathScreen(
    data: Loaded, ui: UiState, initial: MirathState? = null, khilafMap: KhilafMap? = null,
    go: (Screen) -> Unit, back: () -> Unit,
) {
    val ctx = LocalContext.current
    val state = remember { initial ?: MirathState(madhhabOf(ui)) }
    val map = remember(khilafMap) { khilafMap ?: faraidKhilafMapOf(ctx) }
    val fmt = ReportFormat(mwLang(), keyResolver(ctx))
    Page(stringResource(R.string.faraid_mw_title), back) { pad ->
        Column(Modifier.padding(pad).padding(horizontal = Spacing.screen).verticalScroll(rememberScrollState())) {
            Spacer(Modifier.height(Spacing.l))
            // ⛔ لا يُرفع قبل M5.3 وتمامِ جسر الخلاف (D-041 · D-144 (٣))
            NoticeBar(stringResource(R.string.faraid_dev_only), error = true)
            val r = state.result
            if (r != null) MirathResultPane(data, ui, state, r, fmt, go) else MirathWizardPane(state, map, fmt, go)
            Spacer(Modifier.height(Spacing.xl))
        }
    }
}

// ── المعالج ──────────────────────────────────────────────────────────────────────────

@Composable
private fun MirathWizardPane(state: MirathState, map: KhilafMap, fmt: ReportFormat, go: (Screen) -> Unit) {
    val input = state.input()
    val step = state.step
    val sc = stepCheck(step, input)
    val total = MirathStep.entries.size
    Text(fmt.t("faraid_mw_step", listOf("${step.ordinal + 1}", "$total", stepKey(step))),
        Modifier.padding(top = Spacing.m).semantics { heading() }, style = MaterialTheme.typography.titleMedium)
    LinearProgressIndicator(progress = { (step.ordinal + 1f) / total }, modifier = Modifier.fillMaxWidth().padding(vertical = Spacing.s))

    when (step) {
        MirathStep.TARIKA -> TarikaStep(state, sc, fmt)
        MirathStep.WARATHA -> WarathaStep(state, input, fmt)
        MirathStep.MAWANI -> MawaniStep(state, input, fmt)
        MirathStep.TAAKID -> TaakidStep(state, input, fmt)
    }

    sc.msgs.forEach {
        Text(fmt.t(it), Modifier.padding(top = Spacing.xs), color = MaterialTheme.colorScheme.error,
            style = MaterialTheme.typography.bodySmall)
    }
    var failed by remember { mutableStateOf(false) }
    if (failed) NoticeBar(stringResource(R.string.faraid_err_fix_first), error = true)
    Row(Modifier.padding(top = Spacing.m), horizontalArrangement = Arrangement.spacedBy(Spacing.s)) {
        if (step.ordinal > 0) OutlinedButton({ state.step = MirathStep.entries[step.ordinal - 1] }) {
            Text(stringResource(R.string.faraid_mw_prev))
        }
        if (step != MirathStep.TAAKID) {
            Button({ state.step = MirathStep.entries[step.ordinal + 1] }, enabled = sc.ok) { Text(stringResource(R.string.faraid_mw_next)) }
        } else {
            // ⛔ الموضعُ الوحيد الذي يُحسب فيه شيء: بعد التأكيد وبمدخلٍ سليمٍ كلِّه
            Button({
                val r = runCatching { mirathResult(input, map) }.getOrNull()
                failed = r == null
                state.result = r
            }, enabled = sc.ok) { Text(stringResource(R.string.faraid_mw_calc)) }
        }
    }
    if (!sc.ok) {
        Text(stringResource(R.string.faraid_mw_fix_first), Modifier.padding(top = Spacing.xs),
            style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
    TextButton({ go(Screen.Faraid) }, Modifier.padding(top = Spacing.m)) { Text(stringResource(R.string.faraid_mw_advanced)) }
}

/** الخطوة ١: الوصفُ الحرّ (مطويّاً)، ثم مبلغُ التركة وحقوقُها — كلُّها اختياريّة. */
@Composable
private fun TarikaStep(state: MirathState, sc: StepCheck, fmt: ReportFormat) {
    WasfSection(state, fmt)
    GroupTitle(stringResource(R.string.faraid_section_tarika))
    Text(stringResource(R.string.faraid_mw_tarika_hint), style = MaterialTheme.typography.bodySmall,
        color = MaterialTheme.colorScheme.onSurfaceVariant)
    AmountField(state.gross, stringResource(R.string.faraid_tarika_gross), sc.fields["gross"]) { state.gross = it }
    AmountField(state.funeral, stringResource(R.string.faraid_tarika_funeral), sc.fields["funeral"]) { state.funeral = it }
    AmountField(state.debts, stringResource(R.string.faraid_tarika_debts), sc.fields["debts"]) { state.debts = it }
    state.wasaya.forEachIndexed { i, w ->
        AmountField(w.amount, fmt.t("faraid_wasiyya_amount", listOf("${i + 1}")), sc.fields[wasiyyaField(i)]) {
            state.wasaya[i] = w.copy(amount = it)
        }
        TextButton({ state.wasaya.removeAt(i) }) { Text(stringResource(R.string.faraid_wasiyya_remove)) }
    }
    OutlinedButton({ state.wasaya.add(WasiyyaInput()) }) { Text(stringResource(R.string.faraid_wasiyya_add)) }
}

/** حقلُ الوصف: يُفتح بزرّ، ويُحلَّل محلّيّاً، ويعرض ما فهمه بنداً بنداً ويسأل، ثم يملأ النموذج ولا يحسب. */
@Composable
private fun WasfSection(state: MirathState, fmt: ReportFormat) {
    if (!state.wasfOpen) {
        OutlinedButton({ state.wasfOpen = true }, Modifier.padding(top = Spacing.xs)) { Text(stringResource(R.string.faraid_mw_wasf_open)) }
    } else {
        GroupTitle(stringResource(R.string.faraid_mw_wasf_title))
        OutlinedTextField(state.wasfText, { state.wasfText = it }, Modifier.fillMaxWidth(),
            placeholder = { Text(stringResource(R.string.faraid_mw_wasf_hint)) }, minLines = 3)
        Button({ state.parseWasf() }, Modifier.padding(top = Spacing.s), enabled = state.wasfText.isNotBlank()) {
            Text(stringResource(R.string.faraid_mw_wasf_parse))
        }
        state.draft?.let { WasfDraftView(state, it, fmt) }
    }
    state.wasfError?.let { Spacer(Modifier.height(Spacing.s)); NoticeBar(fmt.t(it), error = true) }
    state.wasfNotes.forEach { Spacer(Modifier.height(Spacing.s)); NoticeBar(fmt.t(it)) }
}

@Composable
private fun WasfDraftView(state: MirathState, d: WasfDraft, fmt: ReportFormat) {
    Text(stringResource(R.string.faraid_mw_wasf_understood), Modifier.padding(top = Spacing.m), style = MaterialTheme.typography.titleSmall)
    if (d.items.isEmpty()) Text(stringResource(R.string.faraid_mw_wasf_nothing), style = MaterialTheme.typography.bodyMedium)
    d.items.forEach { Text("• " + fmt.t("faraid_mw_wasf_item", listOf(fmt.heirCount(it.heir, it.count), quoted(it.span)))) }
    val minor = BigInteger.valueOf(MINOR_PER_MAJOR)
    listOf("faraid_mw_wasf_money_gross" to d.estate, "faraid_mw_wasf_money_funeral" to d.funeral,
        "faraid_mw_wasf_money_debt" to d.debt, "faraid_mw_wasf_money_bequest" to d.bequest).forEach { (key, m) ->
        m?.let { Text("• " + fmt.t(key, listOf(fmt.money(BigFraction.of(it.units * minor))))) }
    }
    if (d.unparsed.isNotEmpty()) {
        Text(fmt.t("faraid_mw_wasf_unparsed", listOf(quoted(d.unparsed.joinToString(" ")))), Modifier.padding(top = Spacing.xs),
            style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
    if (d.asks.isNotEmpty()) {
        Text(stringResource(R.string.faraid_mw_wasf_questions), Modifier.padding(top = Spacing.m), style = MaterialTheme.typography.titleSmall)
        d.asks.forEachIndexed { i, ask -> AskView(state, d, i, ask, fmt) }
    }
    Button({ state.fillFromWasf(d) }, Modifier.padding(top = Spacing.m), enabled = state.wasfReady(d)) {
        Text(stringResource(R.string.faraid_mw_wasf_fill))
    }
}

/** اسمُ حقل المبلغ المتعارض (رمزُ المحلِّل لاتينيٌّ فلا يُعرض، INV-11). */
private fun moneyFieldKey(span: String) = when (span) {
    "DEBT" -> "faraid_tarika_debts"
    "FUNERAL" -> "faraid_tarika_funeral"
    "BEQUEST" -> "faraid_tarika_wasaya"
    else -> "faraid_tarika_gross"
}

/** سؤالُ توضيحٍ واحد: نصُّه بما ذُكر، وخياراتُه رقائق، والعددُ إن احتيج — ولا اختيارَ افتراضيّاً (لا يُخمَّن). */
@Composable
private fun AskView(state: MirathState, d: WasfDraft, i: Int, ask: WasfAsk, fmt: ReportFormat) {
    val arg = when {
        ask.code == WasfAskCode.AMOUNT_CONFLICT -> moneyFieldKey(ask.span)
        ask.span.isBlank() -> "…"
        else -> quoted(ask.span)
    }
    Text(fmt.t(askKey(ask.code), listOf(arg)), Modifier.padding(top = Spacing.s), style = MaterialTheme.typography.bodyMedium)
    when {
        ask.code == WasfAskCode.DECEASED_SEX -> Chips(WasfSex.entries, { it == state.deceased },
            { stringResource(if (it == WasfSex.MALE) R.string.faraid_mw_sex_male else R.string.faraid_mw_sex_female) }) {
            state.answerWasfSex(d, i, it)
        }
        ask.options.isEmpty() -> Chips(listOf(Unit), { i in state.answers }, { stringResource(R.string.faraid_mw_ask_later) }) {
            state.answerWasf(d, i, emptyMap())
        }
        else -> {
            val picked = state.answers[i]
            Chips(listOf<Heir?>(null) + ask.options, { h -> if (h == null) picked?.isEmpty() == true else picked?.containsKey(h) == true },
                { h -> h?.let { keyText(heirKeyMw(it)) } ?: stringResource(R.string.faraid_mw_ask_none) }) { h ->
                state.answerWasf(d, i, if (h == null) emptyMap() else mapOf(h to (ask.count ?: 1).coerceIn(1, maxCount(h))))
            }
            val chosen = picked?.entries?.firstOrNull()
            if (chosen != null && maxCount(chosen.key) > 1) {
                HeirCounter(chosen.key, chosen.value) { n -> state.answerWasf(d, i, if (n > 0) mapOf(chosen.key to n) else emptyMap()) }
            }
        }
    }
}

/** الخطوة ٢: الورثةُ أقساماً (ذوو الأرحام والحالاتُ الخاصّة مطويّة)، ولمن الوصيّةُ إن كانت. */
@Composable
private fun WarathaStep(state: MirathState, input: MirathInput, fmt: ReportFormat) {
    Text(stringResource(R.string.faraid_mw_waratha_hint), style = MaterialTheme.typography.bodySmall,
        color = MaterialTheme.colorScheme.onSurfaceVariant)
    HeirSections(state.counts, groups = HeirGroup.entries - HeirGroup.SPECIAL)

    // الحملُ والمفقودُ والخنثى: مطويّةٌ حتى تُطلب أو يُدخل منها أحد (والوصفُ قد يُدخلها)
    var open by remember { mutableStateOf(false) }
    val entered = MAJHUL_HEIRS.any { (state.counts[it] ?: 0) > 0 }
    Row(Modifier.fillMaxWidth().padding(top = Spacing.m), verticalAlignment = Alignment.CenterVertically) {
        Text(stringResource(R.string.faraid_mw_special), Modifier.weight(1f), style = MaterialTheme.typography.titleSmall,
            color = MaterialTheme.colorScheme.primary)
        if (!entered) TextButton({ open = !open }) {
            Text(stringResource(if (open) R.string.faraid_group_hide else R.string.faraid_group_show))
        }
    }
    HorizontalDivider()
    if (open || entered) {
        MAJHUL_HEIRS.forEach { h -> HeirCounter(h, state.counts[h] ?: 0) { state.counts[h] = it } }
        MirathMajhulPickers(state, input)
    }

    if (state.wasaya.isNotEmpty()) {
        val relatives = input.estate.keys.filter { it !in MAJHUL_HEIRS }.sortedBy { it.ordinal }
        GroupTitle(stringResource(R.string.faraid_tarika_wasaya))
        state.wasaya.forEachIndexed { i, w ->
            Text(fmt.t("faraid_wasiyya_amount", listOf("${i + 1}")) + " — " + stringResource(R.string.faraid_wasiyya_to),
                Modifier.padding(top = Spacing.xs), style = MaterialTheme.typography.labelLarge)
            Chips(listOf<Heir?>(null) + relatives, { it == w.to?.takeIf { h -> h in relatives } },
                { h -> h?.let { keyText(heirKeyMw(it)) } ?: stringResource(R.string.faraid_wasiyya_ajnabi) }) { state.wasaya[i] = w.copy(to = it) }
        }
    }
}

/** منتقي الجهة للمجهول (كما في الحاسبة): لا يظهر إلا حين يُدخَل حملٌ أو مفقودٌ أو خنثى. */
@Composable
private fun MirathMajhulPickers(state: MirathState, input: MirathInput) {
    val majhul = check(input.calcInput()).majhul ?: return
    if (majhul is Mafqud) {
        Text(stringResource(R.string.faraid_taqdir_mafqud_who), style = MaterialTheme.typography.labelLarge)
        Chips(MAFQUD_CHOICES, { it == state.mafqud }, { keyText(heirKeyMw(it)) }) { state.mafqud = it }
        return
    }
    Text(stringResource(R.string.faraid_taqdir_jiha), style = MaterialTheme.typography.labelLarge)
    Chips(Jiha.entries, { it == state.jiha }, { keyText(FaraidExplain.jihaKey(it)) }) { state.jiha = it }
    // رجاءُ الاتضاح لا يغيّر الحساب إلا عند الحنابلة
    if (majhul is KhunthaMushkil && state.madhhab == Madhhab.HANBALI) {
        Text(stringResource(R.string.faraid_taqdir_raja), style = MaterialTheme.typography.labelLarge)
        Chips(listOf(true, false), { it == state.raja },
            { stringResource(if (it) R.string.faraid_taqdir_raja_yes else R.string.faraid_taqdir_raja_no) }) { state.raja = it }
    }
}

/** الخطوة ٣: سؤالٌ واحد «هل في الورثة مانع؟»، ولا تفصيلَ إلا بعد «نعم» (INV-10). */
@Composable
private fun MawaniStep(state: MirathState, input: MirathInput, fmt: ReportFormat) {
    Text(stringResource(R.string.faraid_mw_mawani_q), Modifier.padding(top = Spacing.s), style = MaterialTheme.typography.bodyMedium)
    Chips(listOf(false, true), { it == state.mawaniAsked },
        { stringResource(if (it) R.string.faraid_mw_yes else R.string.faraid_mw_no) }) { state.mawaniAsked = it }
    if (state.mawaniAsked != true) return
    Text(stringResource(R.string.faraid_mw_mawani_hint), Modifier.padding(top = Spacing.s), style = MaterialTheme.typography.bodySmall,
        color = MaterialTheme.colorScheme.onSurfaceVariant)
    input.estate.filterKeys { it !in MAJHUL_HEIRS }.forEach { (h, n) ->
        val current = state.mawani.firstOrNull { it.heir == h }
        Text(fmt.heirCount(h, n), Modifier.padding(top = Spacing.m), style = MaterialTheme.typography.titleSmall)
        Chips(listOf<Sabab?>(null) + MANI_CHOICES, { it == current?.sabab },
            { s -> s?.let { keyText(sababKey(it)) } ?: stringResource(R.string.faraid_mw_mani_none) }) { s ->
            state.mawani.removeAll { it.heir == h }
            if (s != null) state.mawani += ManiInput(h, s, (current?.count ?: 1).coerceAtMost(n))
        }
        if (current != null && n > 1) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(stringResource(R.string.faraid_mw_mani_count), Modifier.weight(1f))
                TextButton({ replaceMani(state, current, current.count - 1) }, enabled = current.count > 1) { Text("−") }
                Text(fmt.num("${current.count}"), Modifier.width(Spacing.xl), textAlign = TextAlign.Center)
                TextButton({ replaceMani(state, current, current.count + 1) }, enabled = current.count < n) { Text("+") }
            }
        }
    }
}

private fun replaceMani(state: MirathState, m: ManiInput, count: Int) {
    val i = state.mawani.indexOf(m)
    if (i >= 0) state.mawani[i] = m.copy(count = count)
}

/** الخطوة ٤: ملخّصُ ما أُدخل بخطواته، والمذهبُ الذي تُعرض عليه النتيجة — ولا حسابَ قبل «احسب». */
@Composable
private fun TaakidStep(state: MirathState, input: MirathInput, fmt: ReportFormat) {
    Text(stringResource(R.string.faraid_mw_taakid_hint), style = MaterialTheme.typography.bodyMedium)
    fun money(raw: String): String? = parseAmount(raw).minor?.let { fmt.money(BigFraction.of(it)) }

    GroupTitle(stringResource(R.string.faraid_mw_step_tarika))
    val gross = money(input.gross)
    if (gross == null) Text(stringResource(R.string.faraid_mw_sum_no_amount))
    else {
        Text(fmt.t("faraid_mw_sum_gross", listOf(gross)))
        money(input.funeral)?.let { Text(fmt.t("faraid_mw_sum_funeral", listOf(it))) }
        money(input.debts)?.let { Text(fmt.t("faraid_mw_sum_debts", listOf(it))) }
        input.wasaya.forEach { w ->
            money(w.amount)?.let { Text(fmt.t("faraid_mw_sum_wasiyya", listOf(it, w.to?.let(::heirKeyMw) ?: "faraid_wasiyya_ajnabi"))) }
        }
    }

    GroupTitle(stringResource(R.string.faraid_mw_step_waratha))
    Text(fmt.t("faraid_r_heirs_line", listOf(input.estate.entries.joinToString(fmt.listSep) { (h, n) -> fmt.heirCount(h, n) })))

    GroupTitle(stringResource(R.string.faraid_mw_step_mawani))
    val active = input.activeMawani
    if (active.isEmpty()) Text(stringResource(R.string.faraid_mw_sum_no_mani))
    active.forEach { Text(fmt.t("faraid_mw_sum_mani", listOf(fmt.heirCount(it.heir, it.count), sababKey(it.sabab)))) }

    GroupTitle(stringResource(R.string.faraid_mw_madhhab_pick))
    Chips(listOf<Madhhab?>(null) + Madhhab.entries, { it == state.madhhab },
        { m -> m?.let { keyText("madhhab_${it.name.lowercase()}") } ?: stringResource(R.string.no_madhhab) }) { state.madhhab = it }
}

// ── النتيجة ──────────────────────────────────────────────────────────────────────────

@Composable
private fun MirathResultPane(data: Loaded, ui: UiState, state: MirathState, r: MirathResult, fmt: ReportFormat, go: (Screen) -> Unit) {
    OutlinedButton({ state.result = null }, Modifier.padding(top = Spacing.s)) { Text(stringResource(R.string.faraid_mw_edit)) }
    Spacer(Modifier.height(Spacing.s))
    // ⛔ INV-04 · D-144 (١): السطرُ الثابت في رأس كلّ نتيجة
    NoticeBar(stringResource(R.string.faraid_mw_not_fatwa))
    Text(stringResource(R.string.faraid_mw_r_title), Modifier.padding(top = Spacing.m).semantics { heading() },
        style = MaterialTheme.typography.titleLarge)
    Text(fmt.t("faraid_madhhab_line", listOf(r.input.madhhab?.let(fmt::madhhab) ?: stringResource(R.string.no_madhhab))),
        style = MaterialTheme.typography.labelMedium)
    Text(fmt.t("faraid_r_heirs_line", listOf(r.input.estate.entries.joinToString(fmt.listSep) { (h, n) -> fmt.heirCount(h, n) })),
        style = MaterialTheme.typography.bodyMedium)
    r.mamnu.forEach { (mani, _) ->
        Text(fmt.t("faraid_mw_r_mamnu", listOf(fmt.heirCount(mani.heir, mani.count), sababKey(mani.sabab))),
            style = MaterialTheme.typography.bodyMedium)
    }
    r.maniKhilaf.forEach {
        Text(fmt.t("faraid_mw_r_mani_khilaf", listOf("faraid_" + it.substringAfter(':'))), style = MaterialTheme.typography.bodySmall)
    }
    r.maniUnsupported?.let { Spacer(Modifier.height(Spacing.s)); NoticeBar(fmt.t(it), error = true) }
    r.report?.let { ReportBody(it, ui, fmt) }
    MatrixSection(data, ui, r, fmt, go)
}

/** التقريرُ على المذهب المختار (مجّانيّ): الأنصبةُ والأصلُ والقسمةُ والمحجوبون والخطواتُ بعدسة المستخدم. */
@Composable
private fun ReportBody(report: FaraidReport, ui: UiState, fmt: ReportFormat) {
    report.unsupported?.let { Spacer(Modifier.height(Spacing.s)); NoticeBar(fmt.t(it, report.unsupportedArgs), error = true) }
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
}

/**
 * المصفوفةُ الرباعيّة: في Pro بمواضعها (D-144 (٦))؛ وفي المجّانيّ يُقال إنّ المذاهب تختلف أو تتّفق — فلا يُخفى
 * الخلافُ (INV-12) — ومعه بابُ الاشتراك.
 */
@Composable
private fun MatrixSection(data: Loaded, ui: UiState, r: MirathResult, fmt: ReportFormat, go: (Screen) -> Unit) {
    val m = r.matrix ?: return
    if (!Capabilities.allows(ui.plan, Feature.FARAID_MATRIX)) {
        Spacer(Modifier.height(Spacing.m))
        NoticeBar(stringResource(if (m.differs) R.string.faraid_mw_r_differs_free else R.string.faraid_mw_r_agree))
        if (m.differs) OutlinedButton({ go(Screen.Pro) }, Modifier.padding(top = Spacing.s)) {
            Text(stringResource(R.string.faraid_mw_r_open_pro) + " · " + stringResource(R.string.pro_only))
        }
        return
    }
    MatrixTable(data, ui, m, fmt, r.input.madhhab, go)
}

/** اسمُ الرمز: موضعُ خلافٍ باسمه، أو امتناعُ الحساب بسببه. */
private fun codeName(code: String, fmt: ReportFormat): String = when {
    code.startsWith("khilaf:") -> fmt.t("faraid_" + code.substringAfter(':'))
    code.startsWith("unsupported:") -> fmt.t("faraid_step_unsupported_" + code.substringAfter(':').lowercase())
    else -> fmt.t("faraid_" + code.substringAfter(':'))
}

/**
 * الجدول: الورثةُ صفوفاً والمذاهبُ الأربعةُ أعمدةً بترتيبها الزمنيّ، والخليّةُ كسراً ومبلغاً؛ والخليّةُ المختلفة ملوّنةٌ
 * تحمل أرقامَ رموزها، والنقرُ عليها يُبرز موضعَها في المفتاح تحت الجدول: مسألتُه وقولُه في كلّ مذهب، أو «لم يُربط مصدره».
 * ⛔ حكايةٌ لا ترجيح: عمودُ مذهب المستخدم بلونه لا بتقديمه.
 */
@Composable
private fun MatrixTable(data: Loaded, ui: UiState, m: FaraidMatrix, fmt: ReportFormat, own: Madhhab?, go: (Screen) -> Unit) {
    val c = MaterialTheme.colorScheme
    val codes = m.sources.keys.toList()
    var selected by remember(m) { mutableStateOf<String?>(null) }
    // يسع عرضَ الهاتف (411dp ناقصاً الهامشين) بلا تمرير؛ والتمريرُ باقٍ لخطٍّ أكبر
    val nameW = 92.dp
    val cellW = 71.dp
    GroupTitle(stringResource(R.string.faraid_mw_matrix_title))
    Text(stringResource(if (m.differs) R.string.faraid_r_compare_note else R.string.faraid_mw_r_agree), style = MaterialTheme.typography.bodySmall)
    if (codes.isNotEmpty()) {
        Text(stringResource(R.string.faraid_mw_matrix_mark), style = MaterialTheme.typography.labelSmall, color = c.onSurfaceVariant)
    }
    Column(Modifier.padding(top = Spacing.s).horizontalScroll(rememberScrollState())) {
        Row(Modifier.background(c.surfaceContainer, Radius.s).padding(vertical = Spacing.s)) {
            Text(stringResource(R.string.faraid_r_col_heir), Modifier.width(nameW).padding(horizontal = Spacing.s),
                style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold)
            Madhhab.entries.forEach { md ->
                Text(fmt.madhhab(md), Modifier.width(cellW).padding(horizontal = Spacing.xs), textAlign = TextAlign.Center,
                    style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold,
                    color = if (md == own) c.primary else c.onSurface)
            }
        }
        m.rows.forEach { row ->
            Row(Modifier.padding(vertical = Spacing.xs), verticalAlignment = Alignment.Top) {
                Text(fmt.heirCount(row.heir, row.count), Modifier.width(nameW).padding(horizontal = Spacing.s),
                    style = MaterialTheme.typography.bodyMedium, fontWeight = if (row.differs) FontWeight.Bold else FontWeight.Normal)
                Madhhab.entries.forEach { md ->
                    val cell = row.cells.getValue(md)
                    // رموزُ هذه الخليّة: ما سبّب اختلافَ الصفّ وأخرجه هذا المذهب
                    val mine = row.causes.filter { md in m.sources[it].orEmpty().keys }
                    val marks = mine.joinToString(" ") { fmt.num("(${codes.indexOf(it) + 1})") }
                    val text = (if (cell.mamnu) stringResource(R.string.faraid_mw_cell_mamnu) else fmt.cell(cell)) +
                        if (marks.isEmpty()) "" else "\n" + marks
                    val lit = selected != null && selected in mine
                    var mod = Modifier.width(cellW).padding(horizontal = Spacing.xxs)
                    if (row.differs) mod = mod.background(if (lit) c.primaryContainer else c.secondaryContainer.copy(alpha = 0.5f), Radius.xs)
                    if (mine.isNotEmpty()) mod = mod.clickable { selected = if (selected == mine.first()) null else mine.first() }
                    Text(text, mod.padding(horizontal = Spacing.xxs, vertical = Spacing.xxs), textAlign = TextAlign.Center,
                        style = MaterialTheme.typography.bodySmall, color = if (md == own) c.primary else c.onSurface)
                }
            }
            HorizontalDivider(Modifier.width(nameW + cellW * 4), color = c.outlineVariant)
        }
        if (m.baytAlMalDiffers) {
            Row(Modifier.padding(vertical = Spacing.xs)) {
                Text(stringResource(R.string.faraid_r_bayt_al_mal), Modifier.width(nameW).padding(horizontal = Spacing.s),
                    style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold)
                Madhhab.entries.forEach { md ->
                    Text(fmt.frac(m.baytAlMal.getValue(md)), Modifier.width(cellW).padding(horizontal = Spacing.xs),
                        textAlign = TextAlign.Center, style = MaterialTheme.typography.bodySmall)
                }
            }
        }
    }
    if (codes.isEmpty()) return
    GroupTitle(stringResource(R.string.faraid_mw_legend))
    codes.forEachIndexed { i, code ->
        val lit = selected == code
        var mod = Modifier.fillMaxWidth().padding(top = Spacing.xs)
        if (lit) mod = mod.background(c.primaryContainer, Radius.s)
        Column(mod.padding(Spacing.s)) {
            Text(fmt.num("(${i + 1}) ") + codeName(code, fmt), style = MaterialTheme.typography.titleSmall)
            m.sources.getValue(code).forEach { (md, src) -> SourceLines(data, ui, md, src, fmt, go) }
        }
    }
}

/** مصدرُ الرمز في مذهبٍ: مسألتُه وقولُه بموضعهما (وزرٌّ إلى المسألة)، أو «لم يُربط مصدره بعد» — ولا يُكتم (A8). */
@Composable
private fun SourceLines(data: Loaded, ui: UiState, md: Madhhab, src: KhilafSource, fmt: ReportFormat, go: (Screen) -> Unit) {
    val muted = MaterialTheme.colorScheme.onSurfaceVariant
    when (src) {
        is KhilafSource.Unlinked -> Text(fmt.madhhab(md) + ": " + stringResource(R.string.faraid_mw_src_unlinked),
            style = MaterialTheme.typography.bodySmall, color = muted)
        is KhilafSource.Linked -> src.refs.forEach { ref ->
            if (data.graph[ref.masalaId] == null) {
                Text(fmt.madhhab(md) + ": " + stringResource(R.string.faraid_mw_src_not_loaded), style = MaterialTheme.typography.bodySmall,
                    color = muted)
            } else {
                val lens = ui.allowedLens
                // المتخصّصُ يرى رتبةَ القول (🔭 في سطر MW)
                val rank = data.graph[ref.qawlId]?.strOrNull("trust")?.takeIf { lens == "expert" }
                    ?.let { " · " + codeText("trust", it.replace("+", "_plus")) } ?: ""
                Text(fmt.madhhab(md) + ": " + data.texts.label(ref.masalaId, ui.lang, lens), Modifier.padding(top = Spacing.xxs),
                    style = MaterialTheme.typography.bodySmall)
                // القولُ منسوباً إلى قائله كما سمّاه الكتاب (D-021)؛ والاسمُ العربيُّ في غير العربية مقتبسٌ في سطره (D-232)
                val holder = data.texts.label(ref.qawlId, ui.lang, lens)
                val shown = if (ui.lang != "ar" && holder.any { it in '؀'..'ۿ' }) quoted(holder) else holder
                Text(shown + rank, style = MaterialTheme.typography.bodySmall, color = muted)
                TextButton({ go(Screen.Masala(ref.masalaId)) }) { Text(stringResource(R.string.faraid_mw_src_open)) }
            }
        }
    }
}
