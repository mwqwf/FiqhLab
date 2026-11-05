package app.fiqhlab

import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.runtime.saveable.Saver
import androidx.compose.runtime.saveable.rememberSaveable
import java.util.UUID

/** مسودة بلاغ فقط؛ لا تحفظ جلسة تدريب أو تعيد تشغيل طلب تحضير بعد إنشاء النشاط. */
class ReportDraftState internal constructor(saved: List<String> = emptyList()) {
    internal data class Draft(val token: String, val ref: String, val note: String, val content: List<String>)
    private var draft by mutableStateOf(saved.takeIf { it.size == 9 && it[0] == "1" }?.let {
        Draft(it[1], it[2], it[3], it.drop(4))
    })
    private var data: Loaded? = null
    private var prefs: Prefs? = null
    private var active = true

    private fun content(data: Loaded, prefs: Prefs) = listOf(prefs.pack, data.manifest.id,
        data.manifest.version.toString(), data.manifest.sha256, data.manifest.dev.toString())

    internal fun bind(data: Loaded, prefs: Prefs) {
        // الهوية الحية تحرس استبدال الرسم ولو تساوى البيان؛ والبصمة تحرس الاستعادة في نشاط جديد.
        if (this.data != null && (this.data !== data || this.prefs !== prefs)) draft = null
        this.data = data
        this.prefs = prefs
        current()
    }

    internal fun current(): Draft? {
        val value = draft ?: return null
        val d = data ?: return null
        val p = prefs ?: return null
        if (!active || value.content != content(d, p) || d.graph.entityType(value.ref) != "Masala") {
            // الرفض يُستهلك نهائياً، فلا تعود المسودة إن رجع اختيار الحزمة لاحقاً.
            draft = null
            return null
        }
        return value
    }

    internal fun owns(data: Loaded, prefs: Prefs): Boolean =
        active && this.data === data && this.prefs === prefs

    internal fun clear() { draft = null }

    internal fun open(ref: String) {
        if (current() != null) return
        val d = data ?: return
        val p = prefs ?: return
        if (active && d.graph.entityType(ref) == "Masala")
            draft = Draft(UUID.randomUUID().toString(), ref, "", content(d, p))
    }

    internal fun edit(token: String, note: String) {
        current()?.takeIf { it.token == token }?.let { draft = it.copy(note = note) }
    }

    internal fun dismiss(token: String) {
        if (current()?.token == token) draft = null
    }

    internal fun submit(token: String) {
        val value = current()?.takeIf { it.token == token } ?: return
        // استهلاك الهوية قبل الكتابة يمنع نقرتين في الإطار نفسه أو ردّ نداء قديم.
        draft = null
        prefs!!.addReport(value.ref, value.note)
    }

    internal fun deactivate() { active = false }

    internal fun save(): List<String> = current()?.let {
        listOf("1", it.token, it.ref, it.note) + it.content
    } ?: listOf("0") // قيمة صريحة غير null: لا يُترك stateSaver يعيد لقطة قديمة مرفوضة.

    internal companion object {
        val StateSaver = Saver<ReportDraftState, List<String>>(
            save = { it.save() }, restore = { ReportDraftState(it) })
    }
}

@Composable
internal fun rememberReportDraft(data: Loaded, prefs: Prefs): ReportDraftState {
    // بلا مدخلات للحفظ: تتولى bind إبطال المسودة، ولا نخزن مسودة مستقلة لكل حزمة.
    val state = rememberSaveable(saver = ReportDraftState.StateSaver) { ReportDraftState() }
    state.bind(data, prefs)
    DisposableEffect(state) { onDispose { state.deactivate() } }
    return state
}
