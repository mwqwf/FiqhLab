package app.fiqhlab

import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.Button
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.delay

/** لقطة هوية الطلب؛ اللغة لا تغير الأهلية، أما المحتوى والعدسة والخطة فتُبطل الطلب القديم. */
private data class PracticeContext(
    val data: Loaded, val ui: UiState, val id: String, val day: Long,
    val plan: app.fiqhlab.engine.Plan, val lens: String, val madhhab: String?,
    val revision: Long, val pack: String,
)

/** مسار التحضير نفسه في الإنتاج؛ يُستبدل المنفذ في اختبارات سباق التنقل فقط. */
internal val LocalPracticeAdapterFactory = staticCompositionLocalOf<(CoroutineScope) -> LabSessionAdapter> {
    { LabSessionAdapter(it) }
}

/** لا نحسب شيئاً أثناء قراءة المرجع: النقر يحضّر عبر حارس المختبر نفسه قبل الانتقال. */
@Composable
internal fun PracticeLink(data: Loaded, ui: UiState, id: String, go: (Screen) -> Unit,
    createAdapter: (CoroutineScope) -> LabSessionAdapter = LocalPracticeAdapterFactory.current,
    seed: Int? = null,
    isAvailable: () -> Boolean = { true },
) {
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
    val context = PracticeContext(data, ui, id, day, ui.plan, ui.allowedLens, ui.madhhab,
        ui.learnerRevision, ui.prefs.pack)
    val latest by rememberUpdatedState(context)
    val navigate by rememberUpdatedState(go)
    val available by rememberUpdatedState(isAvailable)
    key(context, seed) {
        val stableSeed = remember { seed ?: (System.nanoTime() % 100_000).toInt() }
        val scope = rememberCoroutineScope()
        val adapter = remember { createAdapter(scope) }
        val state by adapter.state.collectAsState()
        var active by remember { mutableStateOf(true) }
        var requested by remember { mutableStateOf(false) }
        var preparedCount by remember { mutableStateOf(0) }
        fun current(): Boolean = active && available() && latest == context && ui.plan == context.plan &&
            ui.allowedLens == context.lens && ui.madhhab == context.madhhab &&
            ui.learnerRevision == context.revision && ui.prefs.pack == context.pack && today() == context.day
        fun prepare() {
            if (!current()) return
            preparedCount = ui.prefs.doneToday(day)
            adapter.load(LabContent("loaded", data.graph, data.ev),
                LabSessionInput(seed = stableSeed, plan = context.plan, lens = context.lens,
                    madhhab = context.madhhab, masalaId = id, doneToday = preparedCount,
                    today = day, learner = ui.prefs.learner()))
        }
        DisposableEffect(adapter) { onDispose { active = false; adapter.close() } }
        val ready = state as? LabPreparation.Ready
        LaunchedEffect(ready) {
            if (ready != null && current() && adapter.state.value === ready) {
                // الحصة قد تتغير أثناء التحضير؛ لا نعبر إلى المختبر بناءً على لقطة قديمة.
                if (ui.prefs.doneToday(day) != preparedCount) prepare()
                else {
                    active = false
                    adapter.cancel()
                    navigate(Screen.Lab(id, seed = ready.ticket.seed))
                }
            }
        }
        when (val value = state) {
            is LabPreparation.Empty -> {
                Text(stringResource(
                    if (value.reason == LabEmptyReason.QUOTA) R.string.quota_reached else R.string.practice_unavailable),
                    Modifier.testTag("practice_unavailable"))
                if (value.reason == LabEmptyReason.QUOTA) Button({
                    if (current() && adapter.state.value is LabPreparation.Empty) prepare()
                }, Modifier.fillMaxWidth().testTag("practice_retry")) { Text(stringResource(R.string.pro_retry)) }
            }
            is LabPreparation.Failed -> {
                Text(stringResource(R.string.practice_failed), Modifier.testTag("practice_failed"))
                Button({ if (current() && adapter.state.value is LabPreparation.Failed) prepare() },
                    Modifier.fillMaxWidth().testTag("practice_retry")) { Text(stringResource(R.string.pro_retry)) }
            }
            else -> {
                Button({
                    if (current() && !requested) {
                        requested = true
                        prepare()
                    }
                }, Modifier.fillMaxWidth().testTag("practice_this"), enabled = !requested && active) {
                    Text(stringResource(R.string.practice_this))
                }
                if (value is LabPreparation.Loading) {
                    LinearProgressIndicator(Modifier.fillMaxWidth().testTag("practice_loading"))
                    Text(stringResource(R.string.practice_preparing))
                }
            }
        }
    }
}
