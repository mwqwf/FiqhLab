package app.fiqhlab

import android.content.Context

import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.material3.Button
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.res.stringResource
import app.fiqhlab.engine.PackChoice
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import kotlin.coroutines.coroutineContext

/** اختيار صريح بعد التحقق، لا يغير الافتراضي أو رتبة التدريب أو حالة الحزم. */
internal class LabContentRecovery(
    available: List<String>,
    private val prepare: suspend (String) -> Loaded,
    private val activate: (String) -> Unit,
    private val isCurrent: () -> Boolean = { true },
) {
    val choice: String? = Packs.shipped(available).firstOrNull()
    var loading by mutableStateOf(false); private set
    var failed by mutableStateOf(false); private set
    private var active = true
    private var completed = false

    suspend fun open() {
        val id = choice ?: return
        if (!active || loading || completed || !isCurrent()) return
        loading = true
        failed = false
        try {
            val loaded = prepare(id)
            coroutineContext.ensureActive()
            check(!loaded.manifest.dev) { "المحتوى المختار ليس حزمة حقيقية" }
            if (!active || !isCurrent()) return
            activate(id)
            completed = true
        } catch (e: CancellationException) {
            throw e
        } catch (_: Exception) {
            if (active) failed = true
        } finally {
            loading = false
        }
    }

    fun close() { active = false }
}

/** الاستبدال الكامل للنشاط يبطل كائنات التنقل والجلسة؛ لا يغيّر إلا اختيار الحزمة. */
internal fun restartWithRealContent(ctx: Context, id: String, afterRestartRequested: () -> Unit) {
    val activity = checkNotNull(ctx.findActivity())
    check(!activity.isFinishing && !activity.isDestroyed)
    val prefs = Prefs(ctx)
    val previous = prefs.pack
    try {
        prefs.pack = id
        activity.recreate()
    } catch (e: Exception) {
        prefs.pack = previous
        throw e
    }
    afterRestartRequested()
}

/** حالة فراغ حزمة العينات فقط؛ الحصة والمحتوى الحقيقي يحتفظان برسالتيهما. */
@Composable
internal fun LabEmptyContent(data: Loaded, reason: LabEmptyReason, isCurrent: () -> Boolean = { true }, afterRestartRequested: () -> Unit) {
    val ctx = LocalContext.current
    val isSample = data.manifest.dev && data.manifest.id == PackChoice.DEV
    val activity = ctx.findActivity()
    val rootNames = LocalBundledPackNames.current
    val currentCheck by rememberUpdatedState(isCurrent)
    val afterRestart by rememberUpdatedState(afterRestartRequested)
    val recovery = remember(data, ctx, activity, rootNames) {
        if (!isSample || activity == null) null else {
            val all = rootNames ?: runCatching { Packs.available(ctx) }.getOrDefault(emptyList())
            LabContentRecovery(all,
                prepare = { id -> withContext(Dispatchers.Default) { Packs.loadBundled(ctx, all, id) } },
                activate = { id -> restartWithRealContent(ctx, id) { afterRestart() } },
                isCurrent = { currentCheck() })
        }
    }
    DisposableEffect(recovery) { onDispose { recovery?.close() } }
    LabEmptyMessage(isSample, reason, recovery)
}

/** نفس العارض في الإنتاج والاختبار؛ لا ينشئ تمرينًا ولا يكتب تقدمًا. */
@Composable
internal fun LabEmptyMessage(isSample: Boolean, reason: LabEmptyReason, recovery: LabContentRecovery?) {
    val scope = rememberCoroutineScope()
    if (reason == LabEmptyReason.QUOTA) {
        EmptyState(stringResource(R.string.quota_reached))
        return
    }
    if (!isSample) {
        EmptyState(stringResource(R.string.no_exercises))
        return
    }
    EmptyState(stringResource(R.string.no_exercises), stringResource(R.string.lab_dev_empty))
    if (recovery?.choice != null) {
        Spacer(Modifier.height(Spacing.m))
        Text(stringResource(R.string.lab_open_real_content_hint), style = MaterialTheme.typography.bodyMedium)
        Button({ scope.launch { recovery.open() } }, enabled = !recovery.loading,
            modifier = Modifier.testTag("lab_open_real_content")) {
            Text(stringResource(R.string.lab_open_real_content))
        }
        if (recovery.loading) LinearProgressIndicator(Modifier.testTag("lab_content_loading"))
        if (recovery.failed) Text(stringResource(R.string.lab_open_real_content_failed))
    }
}
