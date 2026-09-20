package app.fiqhlab

import android.content.Intent
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.LinearProgressIndicator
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
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import app.fiqhlab.engine.Capabilities
import app.fiqhlab.engine.ExerciseGen
import androidx.compose.runtime.rememberCoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import app.fiqhlab.engine.Feature
import app.fiqhlab.engine.Texts
import app.fiqhlab.engine.str
import app.fiqhlab.engine.strOrNull
import app.fiqhlab.engine.strs

val MADHHABS = listOf("hanafi", "maliki", "shafii", "hanbali", "zahiri")

/** لغات الواجهة المدعومة (L5) — يحرسها الاسترجاع فلا تُكتب لغةٌ بلا موارد. */
val LANGS = listOf("ar", "en")

/**
 * عزل اتجاه نصٍّ مضمَّن في جملةٍ بالاتجاه الآخر (M6.9): مقتطفٌ عربيّ داخل واجهةٍ إنجليزية —
 * أو حرفنةٌ لاتينية داخل جملةٍ عربية — يُحاط بـFSI/PDI فلا تنقلب علامات الترقيم ولا الأرقام.
 */
fun bidi(s: String): String = "\u2068" + s + "\u2069"

/** نص واجهة بمعرّف ديناميكي (رموز L0 ← موارد L5)، ويرجع إلى الرمز إن غاب. */
@Composable
fun codeText(prefix: String, code: String): String {
    val ctx = LocalContext.current
    val id = ctx.resources.getIdentifier("${prefix}_$code", "string", ctx.packageName)
    return if (id != 0) ctx.getString(id) else code
}

@Composable
fun Title(text: String) = Text(text, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)

@Composable
fun Section(text: String) = Text(text, style = MaterialTheme.typography.titleMedium, modifier = Modifier.padding(top = 16.dp, bottom = 4.dp))

@Composable
fun DevBanner() = Text(
    stringResource(R.string.dev_banner),
    Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.errorContainer).padding(8.dp),
    color = MaterialTheme.colorScheme.onErrorContainer, style = MaterialTheme.typography.labelMedium,
)

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun <T> Chips(options: List<T>, selected: (T) -> Boolean, label: @Composable (T) -> String, onPick: (T) -> Unit) {
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        options.forEach { o -> FilterChip(selected = selected(o), onClick = { onPick(o) }, label = { Text(label(o)) }) }
    }
}

// ── البدء: اللغة، ثم العدسة، ثم المذهب اختيارياً (M6.10) ──
@Composable
fun Onboarding(data: Loaded, ui: UiState) {
    Column(Modifier.padding(20.dp).verticalScroll(rememberScrollState())) {
        Title(stringResource(R.string.app_name))
        Text(stringResource(R.string.tagline))
        Section(stringResource(R.string.pick_language))
        Chips(listOf("ar", "en"), { it == ui.lang }, { codeText("lang", it) }) { ui.lang = it; ui.prefs.lang = it }
        Section(stringResource(R.string.pick_lens))
        LensPicker(ui)
        Section(stringResource(R.string.pick_madhhab))
        MadhhabPicker(data, ui)
        Spacer(Modifier.height(24.dp))
        Button({ ui.prefs.onboarded = true; ui.onboarded = true }, Modifier.fillMaxWidth()) { Text(stringResource(R.string.start)) }
        Text(stringResource(R.string.not_fatwa), style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 12.dp))
    }
}

@Composable
fun LensPicker(ui: UiState) {
    Capabilities.LENSES.forEach { lens ->
        // العدسة المدفوعة تُعرض بوسمها ولا تُختار: لا تُخفى (INV-12) ولا تُفتح مجاناً
        val allowed = ui.canUse(lens)
        val pick = { if (allowed) { ui.lens = lens; ui.prefs.lens = lens } }
        Row(Modifier.fillMaxWidth().clickable(enabled = allowed) { pick() }.padding(vertical = 6.dp)) {
            FilterChip(selected = ui.lens == lens, enabled = allowed, onClick = { pick() },
                label = { Text(codeText("lens", lens) + if (allowed) "" else " — " + stringResource(R.string.pro_only)) })
            Text(codeText("lens_desc", lens), Modifier.padding(start = 8.dp, top = 8.dp).weight(1f), style = MaterialTheme.typography.bodySmall)
        }
    }
}

@Composable
fun MadhhabPicker(data: Loaded, ui: UiState) {
    Chips(listOf<String?>(null) + MADHHABS, { it == ui.madhhab },
        { m -> if (m == null) stringResource(R.string.no_madhhab) else data.texts.madhhab(m, ui.lang) }) {
        ui.madhhab = it; ui.prefs.madhhab = it
    }
}

// ── المرجع: البحث والأبواب (M6.2) ──
@Composable
fun ReferenceTab(data: Loaded, ui: UiState, go: (Screen) -> Unit) {
    var q by remember { mutableStateOf("") }
    Column(Modifier.padding(16.dp).verticalScroll(rememberScrollState())) {
        OutlinedTextField(q, { q = it }, Modifier.fillMaxWidth(), label = { Text(stringResource(R.string.search_hint)) }, singleLine = true)
        if (q.isNotBlank()) {
            val hits = data.search.search(q) // بحث متعدد اللغات: العربي واللاتيني معاً
            if (hits.isEmpty()) Text(stringResource(R.string.no_results), Modifier.padding(top = 12.dp))
            hits.take(30).forEach { ref -> ResultRow(data, ui, ref, go) }
        } else {
            data.babs.forEach { bab ->
                Section(data.texts.label(bab.str("id"), ui.lang))
                data.masailOf(bab.str("id")).forEach { m ->
                    Text(data.texts.label(m.str("id"), ui.lang), Modifier.fillMaxWidth().clickable { go(Screen.Masala(m.str("id"))) }.padding(vertical = 10.dp))
                    HorizontalDivider()
                }
            }
        }
    }
}

@Composable
private fun ResultRow(data: Loaded, ui: UiState, ref: String, go: (Screen) -> Unit) {
    val target = when {
        ref.startsWith("masala:") -> ref
        ref.startsWith("qawl:") -> data.graph[ref]?.str("masala_id")
        else -> null
    }
    Column(Modifier.fillMaxWidth().clickable(enabled = target != null) { target?.let { go(Screen.Masala(it)) } }.padding(vertical = 10.dp)) {
        Text(data.texts.label(ref, ui.lang))
        if (ref.startsWith("term:")) {
            val t = data.graph[ref]
            if (t != null) Text("${bidi(t.str("ar"))} · ${bidi(t.strs("translit").joinToString())}", style = MaterialTheme.typography.bodySmall)
        }
    }
    HorizontalDivider()
}

// ── صفحة المسألة بالعدسات، و«أرني أعمق»، والروابط إلى المختبر، وبلاغ الخطأ ──
@Composable
fun MasalaScreen(data: Loaded, ui: UiState, id: String, go: (Screen) -> Unit, back: () -> Unit) {
    val m = data.graph.require(id)
    val t = data.texts
    var depth by remember(id, ui.plan) { mutableStateOf(Capabilities.LENSES.indexOf(ui.allowedLens).coerceAtLeast(0)) }
    var report by remember { mutableStateOf(false) }
    val lens = Capabilities.LENSES[depth]
    val qawls = data.graph.qawlsOf(id)
    val plan = ui.plan
    Column(Modifier.padding(16.dp).verticalScroll(rememberScrollState())) {
        TextButton(back) { Text(stringResource(R.string.back)) }
        Title(t.label(id, ui.lang, lens))
        t.text(m.strOrNull("question_key"), ui.lang, lens)?.let { Text(it, Modifier.padding(top = 4.dp)) }
        Text(codeText("lens", lens), style = MaterialTheme.typography.labelMedium, modifier = Modifier.padding(top = 8.dp))

        // الميسَّر: لا ترجيح ولا إخفاء للخلاف (INV-12)، وبعبارة «الأقوال المدخلة» لا «اتفقوا» ما لم تحمله دعوى
        Section(stringResource(R.string.summary))
        val hukms = qawls.map { ExerciseGen.rulingOf(it) }.distinct()
        val words = Texts.Words(stringResource(R.string.w_and), stringResource(R.string.w_or), stringResource(R.string.w_not),
            stringResource(R.string.yes), stringResource(R.string.no))
        val shared = remember(id) { t.sharedConditions(qawls) }
        // الحكم لا يُعرض مجرّداً من قيده (INV-12)
        val cond: (app.fiqhlab.engine.Entity) -> String = { q -> t.conditions(t.conditionOf(q), ui.lang, words, shared) }
        val withCond = stringResource(R.string.when_cond, "%s")
        ui.madhhab?.let { mine ->
            qawls.firstOrNull { it.str("madhhab") == mine }?.let {
                Text(stringResource(R.string.your_madhhab, t.madhhab(mine, ui.lang), t.hukm(ExerciseGen.rulingOf(it), ui.lang)) +
                    cond(it).takeIf { c -> c.isNotEmpty() }?.let { c -> " — " + withCond.format(c) }.orEmpty())
            }
        }
        when {
            qawls.isEmpty() -> Text(t.hukm("UNKNOWN", ui.lang))
            hukms.size == 1 -> Text(stringResource(R.string.all_entered, t.hukm(hukms[0], ui.lang)))
            else -> Text(stringResource(R.string.khilaf) + " " +
                qawls.joinToString(" · ") { "${t.label(it.str("id"), ui.lang)}: ${t.hukm(ExerciseGen.rulingOf(it), ui.lang)}" })
        }
        if (qawls.any { cond(it).isNotEmpty() } && depth == 0) Text(stringResource(R.string.khilaf_note), style = MaterialTheme.typography.bodySmall)

        if (depth >= 1) {
            Section(stringResource(R.string.opinions))
            qawls.forEach { q ->
                Card(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
                    Column(Modifier.padding(12.dp)) {
                        Text(t.renderQawl(q.str("id"), ui.lang, lens))
                        cond(q).takeIf { it.isNotEmpty() }?.let { Text(withCond.format(it), style = MaterialTheme.typography.bodyMedium) }
                        Text(codeText("trust", q.str("trust").replace("+", "_plus")), style = MaterialTheme.typography.labelSmall)
                        t.text(q.strOrNull("rationale_key"), ui.lang, lens)?.let {
                            Text(stringResource(R.string.rationale, it), style = MaterialTheme.typography.bodySmall)
                        }
                    }
                }
            }
            data.graph.of("Sabab").filter { it.str("masala_id") == id }.forEach {
                Text(stringResource(R.string.sabab, codeText("sabab", it.str("type"))))
            }
        }
        if (depth >= 2) {
            Section(stringResource(R.string.compare))
            qawls.forEach { q ->
                Row(Modifier.fillMaxWidth().padding(vertical = 2.dp)) {
                    Text(t.label(q.str("id"), ui.lang), Modifier.weight(1f))
                    Text(t.hukm(ExerciseGen.rulingOf(q), ui.lang), Modifier.weight(1f))
                    Text(codeText("rank", q.str("rank_in_madhhab")), Modifier.weight(1f))
                    Text(q.str("trust"), Modifier.weight(0.5f))
                }
            }
        }
        if (depth >= 3) {
            Section(stringResource(R.string.loci))
            val claims = qawls.flatMap { it.strs("claims") }.mapNotNull { data.graph[it] }
            if (claims.isEmpty()) Text(t.hukm("UNKNOWN", ui.lang)) // INV-06: لا يُستنتج بالسكوت
            claims.forEach { c ->
                Text(c.str("statement"))
                c.strs("locus_ids").mapNotNull { data.graph[it] }.forEach { l ->
                    Text("${bidi(l.strs("path").joinToString(" > "))} · ${l["vol"] ?: ""}/${l["page"] ?: ""}", style = MaterialTheme.typography.bodySmall)
                    l.strOrNull("excerpt")?.let { Text("«${bidi(it)}»") } // المقتطف العربي الأصلي في كل لغة (INV-11)
                }
            }
        }

        Spacer(Modifier.height(12.dp))
        if (depth < 3) {
            val next = Capabilities.LENSES[depth + 1]
            val allowed = Capabilities.lensAllowed(plan, next)
            OutlinedButton({ if (allowed) depth++ }, Modifier.fillMaxWidth(), enabled = allowed) {
                Text(if (allowed) stringResource(R.string.show_deeper) else stringResource(R.string.pro_only))
            }
        }
        Button({ go(Screen.Lab(id)) }, Modifier.fillMaxWidth()) { Text(stringResource(R.string.practice_this)) }
        TextButton({ report = true }) { Text(stringResource(R.string.report_error)) }
        Text(stringResource(R.string.not_fatwa), style = MaterialTheme.typography.bodySmall)
    }
    if (report) ReportDialog(ui, id) { report = false }
}

@Composable
fun ReportDialog(ui: UiState, ref: String, close: () -> Unit) {
    var note by remember { mutableStateOf("") }
    AlertDialog(onDismissRequest = close, title = { Text(stringResource(R.string.report_error)) },
        text = { OutlinedTextField(note, { note = it }, label = { Text(stringResource(R.string.report_hint)) }) },
        confirmButton = {
            Button({ ui.prefs.addReport("$ref\t$note"); close() }) { Text(stringResource(R.string.save)) }
        },
        dismissButton = { TextButton(close) { Text(stringResource(R.string.cancel)) } })
}

// ── خريطة المستوى (M6.4): المستوى الأول مجاني، والتفصيل في Pro ──
@Composable
fun LevelMap(data: Loaded, ui: UiState, go: (Screen) -> Unit) {
    val states = remember { ui.prefs.learner() }
    Column(Modifier.padding(16.dp).verticalScroll(rememberScrollState())) {
        Title(stringResource(R.string.tab_level))
        data.babs.forEach { bab ->
            val masail = data.masailOf(bab.str("id")).map { it.str("id") }.toSet()
            val mine = states.values.filter { s -> masail.any { s.skill.endsWith("@$it") } }
            val mastery = if (mine.isEmpty()) 0.0 else mine.map { it.mastery }.average()
            Text(data.texts.label(bab.str("id"), ui.lang), Modifier.padding(top = 12.dp))
            LinearProgressIndicator(progress = { mastery.toFloat() }, modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp))
        }
        Section(stringResource(R.string.detailed_map))
        if (!Capabilities.allows(ui.prefs.plan, Feature.LEVEL_MAP_DETAILED)) {
            Text(stringResource(R.string.pro_only))
        } else {
            states.values.sortedBy { it.mastery }.forEach { s ->
                Text("${s.skill} · ${(s.mastery * 100).toInt()}% · ${s.errors.entries.joinToString { "${it.key}×${it.value}" }}")
            }
        }
    }
}

// ── الإعدادات: اللغة والعدسة والمذهب والنسخ الاحتياطي (M6.7) ──
@Composable
fun SettingsTab(data: Loaded, ui: UiState, go: (Screen) -> Unit) {
    val ctx = LocalContext.current
    var restore by remember { mutableStateOf("") }
    var restored by remember { mutableStateOf<Boolean?>(null) }
    Column(Modifier.padding(16.dp).verticalScroll(rememberScrollState())) {
        Section(stringResource(R.string.pick_language))
        Chips(listOf("ar", "en"), { it == ui.lang }, { codeText("lang", it) }) { ui.lang = it; ui.prefs.lang = it }
        Section(stringResource(R.string.pick_lens))
        LensPicker(ui)
        Section(stringResource(R.string.pick_madhhab))
        MadhhabPicker(data, ui)
        // مبدّل الحزمة: في حزمة التطوير وحدها، لمعاينة محتوًى حقيقيّ قبل M5.3 (D-041)
        if (data.manifest.dev) {
            Section(stringResource(R.string.dev_pack_picker))
            val packs = remember { Packs.available(ctx) }
            Chips(packs, { it == ui.prefs.pack }, { it }) { ui.prefs.pack = it }
            Text(stringResource(R.string.dev_pack_note), style = MaterialTheme.typography.bodySmall)
        }
        Section(stringResource(R.string.pro_title))
        Button({ go(Screen.Pro) }) { Text(stringResource(R.string.pro_title)) }
        Section(stringResource(R.string.updates))
        var updating by remember { mutableStateOf(false) }
        var updateMsg by remember { mutableStateOf<String?>(null) }
        val scope = rememberCoroutineScope()
        Button({
            updating = true
            scope.launch {
                // الشبكة على خيطٍ خلفيّ، والحزمة الجديدة تظهر بعد إعادة التشغيل (M6.1)
                val r = withContext(Dispatchers.IO) { Updater.update(ctx) }
                val id = ctx.resources.getIdentifier("update_${r.outcome.name.lowercase()}", "string", ctx.packageName)
                updateMsg = (if (id != 0) ctx.getString(id) else r.outcome.name) + (r.reason?.let { " — $it" } ?: "")
                updating = false
            }
        }, enabled = !updating) { Text(stringResource(R.string.check_updates)) }
        updateMsg?.let { Text(it) }
        Section(stringResource(R.string.backup))
        Button({
            val send = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, ui.prefs.backup())
            ctx.startActivity(Intent.createChooser(send, null))
        }) { Text(stringResource(R.string.export_backup)) }
        OutlinedTextField(restore, { restore = it }, Modifier.fillMaxWidth(), label = { Text(stringResource(R.string.paste_backup)) })
        OutlinedButton({
            restored = ui.prefs.restore(restore)
            if (restored == true) ui.reload()   // وإلا بقيت الشاشة على القديم فيظنّ أنه لم يعمل
        }) { Text(stringResource(R.string.restore_backup)) }
        restored?.let { Text(stringResource(if (it) R.string.restored_ok else R.string.restored_bad)) }
        Section(stringResource(R.string.about))
        Text(stringResource(R.string.plan_label, codeText("plan", ui.plan.name.lowercase())))
        Text(stringResource(R.string.pack_label, data.manifest.id, data.manifest.version))
        Text(stringResource(R.string.reports_label, ui.prefs.reports().size))
        Text(stringResource(R.string.not_fatwa), style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = 8.dp))
    }
}

