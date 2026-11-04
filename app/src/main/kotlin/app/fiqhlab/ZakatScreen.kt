package app.fiqhlab

import android.content.Intent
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
import androidx.compose.runtime.getValue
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
import app.fiqhlab.packs.zakat.Awjuh
import app.fiqhlab.packs.zakat.Hal
import app.fiqhlab.packs.zakat.MadhahibGhayrMarbuta
import app.fiqhlab.packs.zakat.Madhhab
import app.fiqhlab.packs.zakat.Umlat
import app.fiqhlab.packs.zakat.Wahda
import app.fiqhlab.packs.zakat.ZakatRabt
import app.fiqhlab.packs.zakat.WahdaWazn
import java.util.Currency
import java.util.Locale

/**
 * حاسبةُ الزكاة (§ك المرحلة الثانية · D-199): إدخالٌ بسيطٌ للعامّيّ — عملةُ التقرير والمذهبُ والحول، ثمّ
 * يُضاف من الأصناف ما يلزم وحده — وعمقٌ احترافيّ: كلُّ مبلغٍ بعملته وسعرُ صرفٍ يُطلب للناقص بعينه، والذهبُ
 * والفضّةُ بالوزن ووحدته والعيار، والأوجهُ التي يتوقّف عليها الحسابُ فعلاً كما يطلبها المحرّك. ثمّ تقريرٌ
 * لكلّ صنف (الوعاء والنصاب والحول والخالص والواجبُ دقيقاً ومقرَّباً والأوجهُ وما نقص) ومجموعٌ نقداً
 * مقرَّبٌ مرّةً واحدة، ومقارنةُ المذاهب حين تختلف، ومشاركتُه نصّاً.
 * ⛔ في بناء المطوّر وحده بإنذار «تجريبي» (كشاشة المواريث): الأوجهُ غيرُ مربوطةٍ بدعاوى بعد (D-199)،
 * و`allowUnbound` لا يُمرَّر إلا في هذا البناء (`dev`) وإنذارُه ظاهرٌ في الشاشة وفي نصّ المشاركة.
 */
fun zakatMadhhabOf(ui: UiState): Madhhab? = ui.madhhab?.let { m -> Madhhab.entries.firstOrNull { it.name.equals(m, true) } }

/** حالُ الحاسبة: المدخلاتُ قيماً خالصة، والأقسامُ المعروضة، وأيُّ الوجهين معروض. */
class ZakatCalcState(form: ZakatForm = ZakatForm(), shown: Set<ZakatKind> = setOf(ZakatKind.NAQD)) {
    var form by mutableStateOf(form)
    var shown by mutableStateOf(shown)
    var showReport by mutableStateOf(false)

    fun update(f: (ZakatForm) -> ZakatForm) { form = f(form) }

    /** يُضاف القسمُ ومعه حقلٌ فارغٌ يُملأ (لا قسمٌ بلا حقل). */
    fun add(k: ZakatKind) {
        if (k in shown) return
        shown = shown + k
        update {
            when (k) {
                ZakatKind.NAQD -> it.copy(naqd = it.naqd.ifEmpty { listOf(MablaghIn()) })
                ZakatKind.DHAHAB -> it.copy(dhahab = it.dhahab.ifEmpty { listOf(QitaIn()) })
                ZakatKind.FIDDA -> it.copy(fidda = it.fidda.ifEmpty { listOf(QitaIn(bilAlf = true)) })
                ZakatKind.URUD -> it.copy(urud = it.urud.ifEmpty { listOf(MablaghIn()) })
                ZakatKind.DUYUN -> it
                ZakatKind.ASHUM -> it.copy(ashum = it.ashum.ifEmpty { listOf(HaqibaIn()) })
                ZakatKind.CRYPTO -> it.copy(crypto = it.crypto.ifEmpty { listOf(HaqibaIn()) })
                ZakatKind.ANAM -> it
                ZakatKind.ZURU -> it.copy(zuru = it.zuru.ifEmpty { listOf(ZarIn()) })
                ZakatKind.RIKAZ -> it.copy(rikaz = it.rikaz.ifEmpty { listOf(MablaghIn()) })
                ZakatKind.FITR -> it
            }
        }
    }

    /** يُزال القسمُ ومدخلاتُه معه: لا يبقى في الحساب ما لا يُرى. */
    fun remove(k: ZakatKind) {
        shown = shown - k
        update {
            when (k) {
                ZakatKind.NAQD -> it.copy(naqd = emptyList())
                ZakatKind.DHAHAB -> it.copy(dhahab = emptyList(), asarDhahab = MablaghIn())
                ZakatKind.FIDDA -> it.copy(fidda = emptyList(), asarFidda = MablaghIn())
                ZakatKind.URUD -> it.copy(urud = emptyList())
                ZakatKind.DUYUN -> it.copy(daynMarju = emptyList(), daynGhayrMarju = emptyList(), daynAlayh = emptyList())
                ZakatKind.ASHUM -> it.copy(ashum = emptyList())
                ZakatKind.CRYPTO -> it.copy(crypto = emptyList())
                ZakatKind.ANAM -> it.copy(ibil = AnamIn(), baqar = AnamIn(), ghanam = AnamIn())
                ZakatKind.ZURU -> it.copy(zuru = emptyList(), saaKg = "")
                ZakatKind.RIKAZ -> it.copy(rikaz = emptyList())
                ZakatKind.FITR -> it.copy(nufus = "", fitrBurr = false)
            }
        }
    }

    /** يمحو المدخلاتِ ويُبقي عملةَ التقرير والمذهب: هما إعدادُ المستخدم لا ماله. */
    fun clear() {
        form = ZakatForm(umla = form.umla, madhhab = form.madhhab, naqd = listOf(MablaghIn()))
        shown = setOf(ZakatKind.NAQD)
        showReport = false
    }
}

@Composable
fun ZakatScreen(ui: UiState, dev: Boolean, initial: ZakatCalcState? = null, back: () -> Unit) {
    val state = remember { initial ?: ZakatCalcState(ZakatForm(madhhab = zakatMadhhabOf(ui), naqd = listOf(MablaghIn()))) }
    val fmt = ZakatFormat(zLang(), keyResolver(LocalContext.current))
    // جسرُ الأوجه من أصل الحزمة (D-226) — يُقرأ مرّةً؛ وغيابُه (معاينةٌ أو حزمةٌ قديمة) = لا وجهَ مربوط
    val ctx = LocalContext.current
    val rabt = remember { zakatRabtOf(ctx) }
    Page(stringResource(R.string.zakat_title), back) { pad ->
        Column(Modifier.padding(pad).padding(horizontal = Spacing.screen).verticalScroll(rememberScrollState())) {
            Spacer(Modifier.height(Spacing.l))
            // ⛔ لا يُرفع هذا الإنذار قبل ربط الأوجه بدعاواها (D-199 · §ك (١)–(٦))
            NoticeBar(stringResource(R.string.zakat_dev_only), error = true)
            if (state.showReport) ZakatReportPane(state, fmt, dev, rabt) else ZakatInputPane(state, fmt, dev, rabt)
            Spacer(Modifier.height(Spacing.xl))
        }
    }
}

@Composable
private fun zLang(): String = LocalResources.current.configuration.locales[0].language

/** جسرُ الأوجه المشحونُ أصلاً في الحزمة (`zakat/khilaf_map.jsonl`، بصمتُه في بيانها)؛ وبدونه لا ربط. */
private fun zakatRabtOf(ctx: android.content.Context): ZakatRabt = runCatching {
    ctx.assets.open("zakat/khilaf_map.jsonl").use { ZakatRabt.parse(it.readBytes().decodeToString()) }
}.getOrDefault(ZakatRabt.EMPTY)

/** مدخلاتٌ سليمةٌ غيرُ فارغة ⇐ تقريرٌ من المحرّك؛ وإلا `null`. */
private fun reportOf(f: ZakatForm, dev: Boolean, rabt: ZakatRabt): Pair<ZakatChecked, ZakatReport?> {
    val c = checkZakat(f)
    val input = c.input?.takeIf { c.ok && !it.isEmpty() } ?: return c to null
    return c to runCatching { buildZakatReport(f, input, dev, rabt) }.getOrNull()
}

// ── الوجه الأوّل: المدخلات ───────────────────────────────────────────────────────────

/** حقلٌ عدديّ: يشرح خطأه تحته بلغة الواجهة، وإلا ذكّر بصيغته. */
@Composable
private fun NumField(value: String, label: String, error: String?, hint: String? = null, integer: Boolean = false,
                     modifier: Modifier = Modifier.fillMaxWidth(), onChange: (String) -> Unit) {
    val support = error?.let { keyText(it) } ?: hint
    OutlinedTextField(
        value, onChange, modifier.padding(vertical = Spacing.xxs),
        label = { Text(label) }, singleLine = true, isError = error != null,
        supportingText = if (support != null) { { Text(support) } } else null,
        keyboardOptions = KeyboardOptions(keyboardType = if (integer) KeyboardType.Number else KeyboardType.Decimal),
    )
}

/** عنوانُ قسمٍ وزرُّ إزالته. */
@Composable
private fun SectionHead(title: String, onRemove: () -> Unit) {
    Row(Modifier.fillMaxWidth().padding(top = Spacing.l), verticalAlignment = Alignment.CenterVertically) {
        Text(title, Modifier.weight(1f), style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)
        TextButton(onRemove) { Text(stringResource(R.string.zakat_remove_section)) }
    }
    HorizontalDivider()
}

@Composable
private fun Hint(text: String) =
    Text(text, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)

/** العملاتُ الأكثرُ استعمالاً تُعرض أوّلاً، والبحثُ في ISO 4217 كلِّها. */
private val POPULAR = listOf("SAR", "AED", "KWD", "QAR", "BHD", "OMR", "EGP", "JOD", "IQD", "MAD", "DZD", "TRY",
    "PKR", "IDR", "MYR", "USD", "EUR", "GBP")

/**
 * منتقي العملة: الأشيعُ رقائق، والبحثُ بالاسم (بلغة الواجهة أو الإنجليزية) أو بالرمز في ISO 4217 كلِّها؛
 * والنتائجُ بأسمائها العربيّة في الواجهة العربية (لا رمزَ لاتينيّاً — INV-11).
 */
@Composable
private fun UmlaPicker(fmt: ZakatFormat, selected: String?, ofReport: Boolean, onPick: (String?) -> Unit) {
    var query by remember { mutableStateOf("") }
    val names = remember(fmt.lang) {
        Umlat.all().associate { u ->
            u.code to listOf(fmt.umla(u.code), runCatching { Currency.getInstance(u.code).getDisplayName(Locale.ENGLISH) }.getOrDefault(""))
        }
    }
    OutlinedTextField(query, { query = it }, Modifier.fillMaxWidth().padding(vertical = Spacing.xxs), singleLine = true,
        label = { Text(stringResource(R.string.zakat_umla_search)) })
    val q = query.trim().lowercase()
    val options: List<String?> = if (q.isEmpty()) POPULAR else names.filter { (code, n) ->
        code.lowercase().contains(q) || n.any { it.lowercase().contains(q) }
    }.keys.sortedBy { names.getValue(it)[0] }.take(12)
    Chips((if (ofReport) listOf<String?>(null) else emptyList()) + options, { it == selected },
        { c -> c?.let { names[it]?.get(0) ?: fmt.umla(it) } ?: stringResource(R.string.zakat_umla_of_report) }) { onPick(it); query = "" }
}

/** سطرُ العملة تحت المبلغ: اسمُها، وزرُّ تغييرها يفتح المنتقي. */
@Composable
private fun UmlaLine(fmt: ZakatFormat, umla: String?, report: String?, onPick: (String?) -> Unit) {
    var open by remember { mutableStateOf(false) }
    Row(verticalAlignment = Alignment.CenterVertically) {
        val name = umla?.let(fmt::umla) ?: (report?.let(fmt::umla) ?: stringResource(R.string.zakat_umla_of_report))
        Text(fmt.t("zakat_umla_line_field", listOf(name)), Modifier.weight(1f), style = MaterialTheme.typography.labelMedium)
        TextButton({ open = !open }) { Text(stringResource(R.string.zakat_umla_change)) }
    }
    if (open) UmlaPicker(fmt, umla, ofReport = true) { onPick(it); open = false }
}

/** مبلغٌ بعملته، وزرُّ إزالته. */
@Composable
private fun AmountRow(fmt: ZakatFormat, m: MablaghIn, label: String, error: String?, report: String?,
                      onChange: (MablaghIn) -> Unit, onRemove: (() -> Unit)?) {
    NumField(m.amount, label, error, stringResource(R.string.zakat_amount_hint)) { onChange(m.copy(amount = it)) }
    UmlaLine(fmt, m.umla, report) { onChange(m.copy(umla = it)) }
    if (onRemove != null) TextButton(onRemove) { Text(stringResource(R.string.zakat_remove)) }
}

/** قائمةُ مبالغ بعنوانها: كلُّ مبلغٍ بعملته، وزرُّ «أضف مبلغاً». */
@Composable
private fun AmountList(fmt: ZakatFormat, prefix: String, items: List<MablaghIn>, errors: Map<String, String>, report: String?,
                       set: (List<MablaghIn>) -> Unit) {
    items.forEachIndexed { i, m ->
        AmountRow(fmt, m, fmt.t("zakat_amount_n", listOf("${i + 1}")), errors["$prefix:$i"], report,
            { set(items.toMutableList().also { l -> l[i] = it }) },
            if (items.size > 1) ({ set(items.toMutableList().also { l -> l.removeAt(i) }) }) else null)
    }
    OutlinedButton({ set(items + MablaghIn()) }) { Text(stringResource(R.string.zakat_add_amount)) }
}

@Composable
private fun ZakatInputPane(state: ZakatCalcState, fmt: ZakatFormat, dev: Boolean, rabt: ZakatRabt) {
    val f = state.form
    val (checked, report) = remember(f, dev) { reportOf(f, dev, rabt) }
    val err = checked.fieldErrors

    // عملةُ التقرير أوّلاً: بها تُحسب القيمُ وتُقرَّب
    GroupTitle(stringResource(R.string.zakat_umla_title))
    Hint(stringResource(R.string.zakat_umla_hint))
    var pickReport by remember { mutableStateOf(f.umla == null) }
    if (f.umla != null) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(fmt.umla(f.umla), Modifier.weight(1f), style = MaterialTheme.typography.bodyLarge, fontWeight = FontWeight.Bold)
            TextButton({ pickReport = !pickReport }) { Text(stringResource(R.string.zakat_umla_change)) }
        }
    }
    err["umla"]?.let { Text(keyText(it), color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall) }
    if (pickReport || f.umla == null) UmlaPicker(fmt, f.umla, ofReport = false) { c -> state.update { it.copy(umla = c) }; pickReport = false }

    GroupTitle(stringResource(R.string.zakat_madhhab_pick))
    Chips(listOf<Madhhab?>(null) + Madhhab.entries, { it == f.madhhab },
        { m -> m?.let(fmt::madhhab) ?: stringResource(R.string.no_madhhab) }) { m -> state.update { it.copy(madhhab = m) } }

    GroupTitle(stringResource(R.string.zakat_haul_title))
    Chips(listOf(true, false), { it == f.haulTamm },
        { stringResource(if (it) R.string.zakat_haul_yes else R.string.zakat_haul_no) }) { h -> state.update { it.copy(haulTamm = h) } }

    // ما يُضاف من الأصناف: لا يُعرض قسمٌ لم يُطلب (INV-10)
    GroupTitle(stringResource(R.string.zakat_add_title))
    Chips(ZakatKind.entries, { it in state.shown }, { keyText("zakat_kind_${it.name.lowercase()}") }) { state.add(it) }

    val rep = f.umla
    for (k in ZakatKind.entries.filter { it in state.shown }) {
        SectionHead(keyText("zakat_kind_${k.name.lowercase()}")) { state.remove(k) }
        when (k) {
            ZakatKind.NAQD -> {
                Hint(stringResource(R.string.zakat_naqd_hint))
                AmountList(fmt, "naqd", f.naqd, err, rep) { l -> state.update { it.copy(naqd = l) } }
            }
            ZakatKind.URUD -> {
                Hint(stringResource(R.string.zakat_urud_hint))
                AmountList(fmt, "urud", f.urud, err, rep) { l -> state.update { it.copy(urud = l) } }
            }
            ZakatKind.DHAHAB, ZakatKind.FIDDA -> MetalSection(state, fmt, k == ZakatKind.DHAHAB, err)
            ZakatKind.DUYUN -> {
                Text(stringResource(R.string.zakat_dayn_marju), style = MaterialTheme.typography.titleSmall, modifier = Modifier.padding(top = Spacing.s))
                AmountList(fmt, "dayn_marju", f.daynMarju.ifEmpty { listOf(MablaghIn()) }, err, rep) { l -> state.update { it.copy(daynMarju = l) } }
                Text(stringResource(R.string.zakat_dayn_ghayr_marju), style = MaterialTheme.typography.titleSmall, modifier = Modifier.padding(top = Spacing.s))
                AmountList(fmt, "dayn_ghayr_marju", f.daynGhayrMarju.ifEmpty { listOf(MablaghIn()) }, err, rep) { l -> state.update { it.copy(daynGhayrMarju = l) } }
                Text(stringResource(R.string.zakat_dayn_alayh), style = MaterialTheme.typography.titleSmall, modifier = Modifier.padding(top = Spacing.s))
                AmountList(fmt, "dayn_alayh", f.daynAlayh.ifEmpty { listOf(MablaghIn()) }, err, rep) { l -> state.update { it.copy(daynAlayh = l) } }
            }
            ZakatKind.ASHUM, ZakatKind.CRYPTO -> HaqibaSection(state, fmt, k == ZakatKind.ASHUM, err)
            ZakatKind.ANAM -> AnamSection(state, err)
            ZakatKind.ZURU -> ZuruSection(state, fmt, err)
            ZakatKind.RIKAZ -> {
                Hint(stringResource(R.string.zakat_rikaz_hint))
                AmountList(fmt, "rikaz", f.rikaz, err, rep) { l -> state.update { it.copy(rikaz = l) } }
            }
            ZakatKind.FITR -> {
                NumField(f.nufus, stringResource(R.string.zakat_nufus), err["nufus"], integer = true) { v -> state.update { it.copy(nufus = v) } }
                Chips(listOf(true, false), { it == f.fitrBurr },
                    { stringResource(if (it) R.string.zakat_burr_yes else R.string.zakat_burr_no) }) { b -> state.update { it.copy(fitrBurr = b) } }
            }
        }
    }

    // أسعارُ الصرف: يُطلب منها ما يلزم بعينه، ولا يُخمَّن سعر
    if (f.neededRates.isNotEmpty()) {
        GroupTitle(stringResource(R.string.zakat_sarf_title))
        Hint(stringResource(R.string.zakat_sarf_hint))
        val repName = rep?.let(fmt::umla) ?: stringResource(R.string.zakat_umla_of_report)
        for (c in f.neededRates) {
            val v = f.sarf[c] ?: ""
            NumField(v, fmt.t("zakat_sarf_label", listOf(fmt.umla(c), repName)),
                err["sarf:$c"] ?: ("zakat_sarf_needed".takeIf { v.isBlank() })) { s -> state.update { it.copy(sarf = it.sarf + (c to s)) } }
        }
    }

    // الأوجهُ التي يتوقّف عليها الحسابُ في هذا المال: كما يطلبها المحرّك
    report?.let { r -> AwjuhPickers(state, fmt, r) }

    Spacer(Modifier.height(Spacing.m))
    if (!checked.ok) {
        Text(stringResource(R.string.zakat_fix_first), color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.labelMedium)
    } else if (report == null) Text(stringResource(R.string.zakat_empty), style = MaterialTheme.typography.labelMedium)
    Row(Modifier.padding(vertical = Spacing.s), horizontalArrangement = Arrangement.spacedBy(Spacing.s)) {
        Button({ state.showReport = true }, enabled = report != null) { Text(stringResource(R.string.zakat_show_report)) }
        TextButton({ state.clear() }) { Text(stringResource(R.string.zakat_clear)) }
    }
}

/** الذهبُ أو الفضّة: قطعٌ بوزنها ووحدتها وعيارها (قيراطاً أو بالألف) وحليُّها، ثمّ سعرُ غرام الخالص بعملته. */
@Composable
private fun MetalSection(state: ZakatCalcState, fmt: ZakatFormat, gold: Boolean, err: Map<String, String>) {
    val f = state.form
    val items = if (gold) f.dhahab else f.fidda
    val prefix = if (gold) "dhahab" else "fidda"
    fun set(l: List<QitaIn>) = state.update { if (gold) it.copy(dhahab = l) else it.copy(fidda = l) }
    items.forEachIndexed { i, q ->
        fun put(n: QitaIn) = set(items.toMutableList().also { it[i] = n })
        Text(fmt.t("zakat_piece_n", listOf("${i + 1}")), style = MaterialTheme.typography.labelLarge, modifier = Modifier.padding(top = Spacing.s))
        NumField(q.wazn, stringResource(R.string.zakat_wazn), err["$prefix:$i:wazn"]) { put(q.copy(wazn = it)) }
        Chips(WahdaWazn.entries, { it == q.wahda }, { keyText("zakat_wahda_${it.name.lowercase()}") }) { put(q.copy(wahda = it)) }
        NumField(q.naqawa, stringResource(if (q.bilAlf) R.string.zakat_naqawa_permille else R.string.zakat_naqawa_qirat),
            err["$prefix:$i:naqawa"], stringResource(R.string.zakat_naqawa_hint)) { put(q.copy(naqawa = it)) }
        Chips(listOf(false, true), { it == q.bilAlf },
            { stringResource(if (it) R.string.zakat_permille else R.string.zakat_qirat) }) { put(q.copy(bilAlf = it)) }
        Chips(listOf(false, true), { it == q.huliy },
            { stringResource(if (it) R.string.zakat_huliy_yes else R.string.zakat_huliy_no) }) { put(q.copy(huliy = it)) }
        if (items.size > 1) TextButton({ set(items.toMutableList().also { it.removeAt(i) }) }) { Text(stringResource(R.string.zakat_remove)) }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
    }
    OutlinedButton({ set(items + QitaIn(bilAlf = !gold)) }) { Text(stringResource(R.string.zakat_add_piece)) }
    val price = if (gold) f.asarDhahab else f.asarFidda
    Spacer(Modifier.height(Spacing.s))
    NumField(price.amount, stringResource(if (gold) R.string.zakat_asar_dhahab else R.string.zakat_asar_fidda),
        err["asar:$prefix"], stringResource(R.string.zakat_asar_hint)) { v ->
        state.update { if (gold) it.copy(asarDhahab = price.copy(amount = v)) else it.copy(asarFidda = price.copy(amount = v)) }
    }
    UmlaLine(fmt, price.umla, f.umla) { u ->
        state.update { if (gold) it.copy(asarDhahab = price.copy(umla = u)) else it.copy(asarFidda = price.copy(umla = u)) }
    }
}

/** الأسهمُ أو العملاتُ المشفّرة: القيمةُ السوقيّة بعملتها، والنيّة، وحصّةُ السهم الزكويّة إن لزمت. */
@Composable
private fun HaqibaSection(state: ZakatCalcState, fmt: ZakatFormat, ashum: Boolean, err: Map<String, String>) {
    val f = state.form
    val items = if (ashum) f.ashum else f.crypto
    val prefix = if (ashum) "ashum" else "crypto"
    fun set(l: List<HaqibaIn>) = state.update { if (ashum) it.copy(ashum = l) else it.copy(crypto = l) }
    items.forEachIndexed { i, h ->
        fun put(n: HaqibaIn) = set(items.toMutableList().also { it[i] = n })
        NumField(h.qima, fmt.t("zakat_haqiba_n", listOf("${i + 1}")), err["$prefix:$i:qima"], stringResource(R.string.zakat_haqiba_hint)) { put(h.copy(qima = it)) }
        UmlaLine(fmt, h.umla, f.umla) { put(h.copy(umla = it)) }
        Chips(listOf(true, false), { it == h.lilTijara },
            { stringResource(if (it) R.string.zakat_tijara_yes else R.string.zakat_tijara_no) }) { put(h.copy(lilTijara = it)) }
        if (ashum) NumField(h.hissa, stringResource(R.string.zakat_hissa), err["$prefix:$i:hissa"], stringResource(R.string.zakat_hissa_hint)) {
            put(h.copy(hissa = it))
        }
        if (items.size > 1) TextButton({ set(items.toMutableList().also { it.removeAt(i) }) }) { Text(stringResource(R.string.zakat_remove)) }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
    }
    OutlinedButton({ set(items + HaqibaIn()) }) { Text(stringResource(R.string.zakat_add_haqiba)) }
}

/** الإبلُ والبقرُ والغنم: العددُ والسوم. */
@Composable
private fun AnamSection(state: ZakatCalcState, err: Map<String, String>) {
    val f = state.form
    val rows = listOf(
        Triple("ibil", R.string.zakat_ibil, f.ibil), Triple("baqar", R.string.zakat_baqar, f.baqar), Triple("ghanam", R.string.zakat_ghanam, f.ghanam),
    )
    for ((id, label, a) in rows) {
        fun put(n: AnamIn) = state.update {
            when (id) { "ibil" -> it.copy(ibil = n); "baqar" -> it.copy(baqar = n); else -> it.copy(ghanam = n) }
        }
        NumField(a.adad, stringResource(label), err[id], integer = true) { put(a.copy(adad = it)) }
        Chips(listOf(true, false), { it == a.saima },
            { stringResource(if (it) R.string.zakat_saima else R.string.zakat_malufa) }) { put(a.copy(saima = it)) }
    }
}

/** الزروعُ والثمار: المقدارُ بالكيلوغرام أو الصاع، والسقي، وأوصافُ الجنس الثلاثة (موضعُ خلاف). */
@Composable
private fun ZuruSection(state: ZakatCalcState, fmt: ZakatFormat, err: Map<String, String>) {
    val f = state.form
    fun set(l: List<ZarIn>) = state.update { it.copy(zuru = l) }
    f.zuru.forEachIndexed { i, z ->
        fun put(n: ZarIn) = set(f.zuru.toMutableList().also { it[i] = n })
        NumField(z.miqdar, fmt.t("zakat_zar_n", listOf("${i + 1}")), err["zar:$i:miqdar"]) { put(z.copy(miqdar = it)) }
        Chips(listOf(Wahda.KG, Wahda.SAA), { it == z.wahda }, { keyText("zakat_zar_${it.name.lowercase()}") }) { put(z.copy(wahda = it)) }
        Chips(Saqy.entries, { it == z.saqy }, { keyText("zakat_saqy_${it.name.lowercase()}") }) { put(z.copy(saqy = it)) }
        if (z.saqy == Saqy.MUKHTALAT) NumField(z.nisba, stringResource(R.string.zakat_nisba), err["zar:$i:nisba"]) { put(z.copy(nisba = it)) }
        Chips(listOf("qut", "yuddakhar", "yukal"), {
            when (it) { "qut" -> z.qut; "yuddakhar" -> z.yuddakhar; else -> z.yukal }
        }, { keyText("zakat_$it") }) {
            put(when (it) { "qut" -> z.copy(qut = !z.qut); "yuddakhar" -> z.copy(yuddakhar = !z.yuddakhar); else -> z.copy(yukal = !z.yukal) })
        }
        if (f.zuru.size > 1) TextButton({ set(f.zuru.toMutableList().also { it.removeAt(i) }) }) { Text(stringResource(R.string.zakat_remove)) }
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
    }
    OutlinedButton({ set(f.zuru + ZarIn()) }) { Text(stringResource(R.string.zakat_add_zar)) }
    if (f.zuru.any { it.wahda == Wahda.KG }) {
        NumField(f.saaKg, stringResource(R.string.zakat_saa_kg), err["saa"], stringResource(R.string.zakat_saa_hint)) { v ->
            state.update { it.copy(saaKg = v) }
        }
    }
}

/**
 * الأوجهُ المؤثّرة في هذا المال (ما استُعمل وما توقّف عليه الحكم): لكلٍّ قيمُه، و«بحسب المذهب» إن كان
 * للمذهب المختار فيه قيمة، وإلا «لم يُحسم». ⛔ حكايةٌ لا ترجيح: لا قيمةَ مقدَّمةٌ على أخرى.
 */
@Composable
private fun AwjuhPickers(state: ZakatCalcState, fmt: ZakatFormat, r: ZakatReport) {
    val keys = relevantAwjuh(r.result)
    if (keys.isEmpty()) return
    GroupTitle(stringResource(R.string.zakat_awjuh_title))
    Hint(stringResource(R.string.zakat_awjuh_hint))
    val f = state.form
    for (key in keys) {
        val w = Awjuh.byKey(key)
        val byMadhhab = f.madhhab?.let { m -> MadhahibGhayrMarbuta.of(key, m)?.value }
        Text(fmt.wajh(key), Modifier.padding(top = Spacing.s), style = MaterialTheme.typography.labelLarge,
            fontWeight = if (key in r.pending) FontWeight.Bold else FontWeight.Normal,
            color = if (key in r.pending) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.onSurface)
        Chips(listOf<String?>(null) + w.values, { it == f.awjuh[key] }, { v ->
            when {
                v != null -> fmt.wajhValue(key, v)
                byMadhhab != null -> fmt.t("zakat_by_madhhab", listOf(fmt.madhhab(f.madhhab!!), fmt.wajhValue(key, byMadhhab)))
                else -> stringResource(R.string.zakat_ghayr_mahsum)
            }
        }) { v -> state.update { it.copy(awjuh = if (v == null) it.awjuh - key else it.awjuh + (key to v)) } }
    }
}

// ── الوجه الثاني: التقرير ────────────────────────────────────────────────────────────

@Composable
private fun ZakatReportPane(state: ZakatCalcState, fmt: ZakatFormat, dev: Boolean, rabt: ZakatRabt) {
    val ctx = LocalContext.current
    val (_, report) = remember(state.form, dev) { reportOf(state.form, dev, rabt) }
    Row(Modifier.padding(vertical = Spacing.s), horizontalArrangement = Arrangement.spacedBy(Spacing.s)) {
        OutlinedButton({ state.showReport = false }) { Text(stringResource(R.string.zakat_edit_inputs)) }
        // المشاركةُ نصّاً بورقة النظام (لا إنترنت ولا إذن): يختار المستخدمُ أين يرسله
        if (report != null) Button({
            val send = Intent(Intent.ACTION_SEND).setType("text/plain")
                .putExtra(Intent.EXTRA_SUBJECT, fmt.t("zakat_r_text_title")).putExtra(Intent.EXTRA_TEXT, fmt.text(report))
            runCatching { ctx.startActivity(Intent.createChooser(send, null).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) }
        }) { Text(stringResource(R.string.zakat_r_share)) }
    }
    if (report == null) {
        NoticeBar(stringResource(R.string.zakat_fix_first), error = true)
        return
    }
    val res = report.result
    Text(stringResource(R.string.zakat_r_title), style = MaterialTheme.typography.titleLarge, modifier = Modifier.padding(top = Spacing.s))
    fmt.headLines(report).forEach { Text(it, style = MaterialTheme.typography.labelMedium) }
    // المجموعُ أوّلاً: ما يُخرَج نقداً في متناول العين، والتفصيلُ بعده
    GroupTitle(stringResource(R.string.zakat_r_total_title))
    fmt.totalLines(report).forEachIndexed { i, line ->
        if (i == 0 && res.majmuNaqdan != null) NoticeBar(line)
        else Text(line, Modifier.padding(vertical = Spacing.xxs), style = MaterialTheme.typography.bodyMedium)
    }
    val pending = fmt.missingLines(report) + fmt.pendingLines(report)
    if (pending.isNotEmpty()) {
        GroupTitle(stringResource(R.string.zakat_r_missing_title))
        pending.forEach { Spacer(Modifier.height(Spacing.xs)); NoticeBar(it, error = true) }
    }
    res.asnaf.forEachIndexed { i, s ->
        GroupTitle(fmt.sinf(s))
        fmt.sinfLines(report, i).forEachIndexed { j, line ->
            Text(line, Modifier.padding(vertical = Spacing.xxs),
                style = if (j == 0) MaterialTheme.typography.bodyLarge else MaterialTheme.typography.bodyMedium,
                fontWeight = if (j == 0) FontWeight.Bold else FontWeight.Normal,
                color = if (j == 0 && s.hal in setOf(Hal.NAQIS, Hal.KHILAF_MAWQUF, Hal.GHAYR_MARBUT)) MaterialTheme.colorScheme.error
                else MaterialTheme.colorScheme.onSurface)
        }
    }
    report.compare?.let { CompareTable(report, it, fmt) }
    Text(stringResource(R.string.not_fatwa), style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = Spacing.l))
}

/**
 * مقارنةُ المذاهب جدولاً: الأصنافُ صفوفاً والمذاهبُ الأربعةُ أعمدة، وعمودُ مذهب المستخدم مميَّزٌ بلونه لا
 * مرجَّح. ⛔ حكايةٌ لا ترجيح، والقيمُ نفسُها غيرُ مربوطةٍ بمواضعها بعد (يُقال تحت الجدول).
 */
@Composable
private fun CompareTable(r: ZakatReport, m: Map<Madhhab, app.fiqhlab.packs.zakat.ZakatResult>, fmt: ZakatFormat) {
    val c = MaterialTheme.colorScheme
    // يسع عرضَ الهاتف (411dp ناقصاً الهامشين) بلا تمرير؛ والتمريرُ باقٍ لخطٍّ أكبر
    val nameW = 88.dp
    val cellW = 72.dp
    val mine = r.form.madhhab
    GroupTitle(stringResource(R.string.zakat_r_compare))
    Text(stringResource(R.string.zakat_r_compare_note), style = MaterialTheme.typography.bodySmall)
    Column(Modifier.padding(top = Spacing.s).horizontalScroll(rememberScrollState())) {
        Row(Modifier.background(c.surfaceContainer, Radius.s).padding(vertical = Spacing.s)) {
            Text(stringResource(R.string.zakat_r_col_sinf), Modifier.width(nameW).padding(horizontal = Spacing.s),
                style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold)
            Madhhab.entries.forEach { md ->
                Text(fmt.madhhab(md), Modifier.width(cellW).padding(horizontal = Spacing.xs), textAlign = TextAlign.Center,
                    style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Bold, color = if (md == mine) c.primary else c.onSurface)
            }
        }
        val keys = m.values.flatMap { res -> res.asnaf.map { it.key } }.distinct()
        val rows = keys.map { k -> fmt.sinf(m.values.firstNotNullOf { it[k] }) to Madhhab.entries.map { md -> fmt.cell(m.getValue(md)[k], r.result.umla) } } +
            listOf(stringResource(R.string.zakat_r_total) to Madhhab.entries.map { md ->
                m.getValue(md).majmuNaqdan?.let { fmt.money(it, r.result.umla) } ?: "—"
            })
        rows.forEach { (name, cells) ->
            Row(Modifier.padding(vertical = Spacing.xs), verticalAlignment = Alignment.CenterVertically) {
                Text(name, Modifier.width(nameW).padding(horizontal = Spacing.s), style = MaterialTheme.typography.bodyMedium)
                cells.forEachIndexed { j, cell ->
                    Text(cell, Modifier.width(cellW).padding(horizontal = Spacing.xs), textAlign = TextAlign.Center,
                        style = MaterialTheme.typography.bodySmall, color = if (Madhhab.entries[j] == mine) c.primary else c.onSurface)
                }
            }
            HorizontalDivider(Modifier.width(nameW + cellW * 4), color = c.outlineVariant)
        }
    }
    Text(stringResource(R.string.zakat_r_sources_pending), style = MaterialTheme.typography.labelSmall, color = c.onSurfaceVariant)
}
