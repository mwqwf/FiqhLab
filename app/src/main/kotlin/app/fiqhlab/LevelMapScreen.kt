package app.fiqhlab

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import app.fiqhlab.engine.*
import kotlinx.coroutines.delay

/** تاريخ متجدد عند العودة وعند منتصف الليل؛ لا تُثبت ذاكرة الأمس في الخريطة المفتوحة. */
@Composable
private fun levelMapDay(): Long {
    var day by remember { mutableStateOf(today()) }
    val lifecycle = LocalLifecycleOwner.current.lifecycle
    DisposableEffect(lifecycle) {
        val observer = LifecycleEventObserver { _, event -> if (event == Lifecycle.Event.ON_RESUME) day = today() }
        lifecycle.addObserver(observer)
        onDispose { lifecycle.removeObserver(observer) }
    }
    LaunchedEffect(Unit) {
        while (true) {
            val now = java.time.ZonedDateTime.now()
            delay(java.time.Duration.between(now, now.toLocalDate().plusDays(1).atStartOfDay(now.zone)).toMillis().coerceAtLeast(1))
            day = today()
        }
    }
    return day
}

@Composable
fun LevelMap(data: Loaded, ui: UiState, go: (Screen) -> Unit) {
    LevelMapAtDay(data, ui, levelMapDay())
}

@Composable
internal fun LevelMapAtDay(data: Loaded, ui: UiState, day: Long) {
    var learner by remember(ui.prefs) { mutableStateOf<Map<String, LearnerState>>(ui.prefs.learner()) }
    DisposableEffect(ui.prefs) {
        val observer = ui.prefs.observeLearner { learner = it }
        onDispose { observer.close() }
    }
    // تبديل السياق يُخفي الجواب السابق في الإطار نفسه قبل بدء حساب البديل.
    key(data, ui, ui.prefs, ui.plan, ui.allowedLens, ui.learnerRevision, learner, day) {
        val scope = rememberCoroutineScope()
        val adapter = remember { LevelMapAdapter(scope) }
        val state by adapter.state.collectAsState()
        var retry by remember { mutableStateOf(0) }
        DisposableEffect(adapter) { onDispose { adapter.close() } }
        LaunchedEffect(adapter, retry) {
            adapter.load(LabContent("loaded", data.graph, data.ev), LevelMapInput(ui.plan, ui.allowedLens, day, learner))
        }
        when (val value = state) {
            is LevelMapPreparation.Ready -> LevelMapReadyContent(data, ui, value.view, value.lens)
            LevelMapPreparation.Failed -> Column(Modifier.padding(Spacing.screen)) {
                Text(stringResource(R.string.level_map_failed), Modifier.testTag("level_map_failed"))
                Button({ retry++ }) { Text(stringResource(R.string.pro_retry)) }
            }
            else -> LinearProgressIndicator(Modifier.padding(Spacing.screen).fillMaxWidth().testTag("level_map_loading"))
        }
    }
}

/** عارض النتيجة نفسه في التطبيق واللقطات؛ لا يحسب الفهرس ولا يقرأ التفضيلات أثناء الرسم. */
@Composable
internal fun LevelMapReadyContent(data: Loaded, ui: UiState, view: LearnerMapView, lens: String,
    scrollState: ScrollState = rememberScrollState(),
    detailsHeadingModifier: Modifier = Modifier,
) {
    Column(Modifier.padding(Spacing.screen).verticalScroll(scrollState).testTag("level_map_ready")) {
        Text(stringResource(R.string.level_map_scope, codeText("lens", lens)), style = MaterialTheme.typography.bodyMedium)
        Text(stringResource(R.string.level_map_scope_hint), style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant, modifier = Modifier.padding(bottom = Spacing.m))
        view.babs.forEach { bab ->
            val eligible = bab.masail.count { it.total > 0 }
            Card(Modifier.fillMaxWidth().padding(bottom = Spacing.m).testTag("level_bab_${bab.id}"), shape = Radius.m,
                colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerLow)) {
                Column(Modifier.padding(Spacing.l)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(data.texts.label(bab.id, ui.lang), Modifier.weight(1f), style = MaterialTheme.typography.titleMedium)
                        if (eligible > 0) Text(digits(stringResource(R.string.percent, (bab.mastery * 100).toInt()), ui.lang),
                            Modifier.testTag("level_percent_${bab.id}"), style = MaterialTheme.typography.labelLarge,
                            color = MaterialTheme.colorScheme.primary)
                    }
                    if (eligible == 0) Text(stringResource(R.string.level_map_unavailable), style = MaterialTheme.typography.bodySmall)
                    else {
                        Text(digits(stringResource(R.string.level_map_coverage, eligible, bab.masail.size), ui.lang),
                            style = MaterialTheme.typography.bodySmall)
                        LinearProgressIndicator(progress = { bab.mastery.toFloat() },
                            modifier = Modifier.fillMaxWidth().padding(top = Spacing.s).height(6.dp))
                    }
                }
            }
        }
        Box(detailsHeadingModifier) { GroupTitle(stringResource(R.string.detailed_map)) }
        if (!Capabilities.allows(ui.plan, Feature.LEVEL_MAP_DETAILED)) Text(stringResource(R.string.pro_only))
        else {
            if (view.orphans > 0) Text(digits(stringResource(R.string.level_map_excluded, view.orphans), ui.lang),
                Modifier.testTag("level_map_excluded"), style = MaterialTheme.typography.bodySmall)
            val skills = view.babs.flatMap { b -> b.masail.flatMap { it.skills } }.filter { it.attempts > 0 }
                .sortedWith(compareBy({ it.mastery }, { it.skill }))
            if (skills.isEmpty()) Text(stringResource(R.string.level_map_no_attempts))
            skills.forEach { s ->
                val title = data.texts.label(s.masalaId.orEmpty(), ui.lang).takeIf { it != s.masalaId }
                    ?: stringResource(R.string.unloaded_item)
                val errs = s.errors.entries.map { (k, n) -> levelMapError(k) to n }
                    .joinToString(" · ") { (name, n) -> name + " " + bidi(digits("×$n", ui.lang)) }
                val status = stringResource(when (s.status) {
                    MapStatus.NEW -> R.string.level_map_new
                    MapStatus.LEARNING -> R.string.level_map_learning
                    MapStatus.DUE -> R.string.level_map_due
                    MapStatus.MASTERED -> R.string.level_map_mastered
                })
                ListRow(title, codeText("kind", s.kind!!.code) + " · " + status + if (errs.isEmpty()) "" else " · $errs",
                    trailing = digits(stringResource(R.string.percent, (s.mastery * 100).toInt()), ui.lang))
            }
        }
        Spacer(Modifier.height(Spacing.xl))
    }
}

/** سجل الاسترجاع قد يحتوي رمزًا قديمًا؛ لا يُعرض مفتاحه الخام للطالب. */
@Composable
private fun levelMapError(code: String): String {
    val ctx = LocalContext.current
    val id = ctx.resources.getIdentifier("err_${code.removePrefix("err:")}", "string", ctx.packageName)
    return stringResource(if (id != 0) id else R.string.level_map_other_error)
}
