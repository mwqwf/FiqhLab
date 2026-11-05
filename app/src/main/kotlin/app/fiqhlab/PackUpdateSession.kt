package app.fiqhlab

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import app.fiqhlab.engine.UpdateResult
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.ensureActive
import kotlin.coroutines.coroutineContext

internal data class PackUpdateEntry(val packId: String, val result: UpdateResult)

/** حصيلة كل حزمة ببياناتها لا بلغة العرض؛ لا يخفي نجاحٌ فشلاً أو العكس. */
internal class PackUpdateSession(
    packIds: List<String>,
    private val isCurrent: () -> Boolean = { true },
) : AutoCloseable {
    private val ids = packIds.toList()
    private var closed = false
    var running by mutableStateOf(false); private set
    var results by mutableStateOf<List<PackUpdateEntry>>(emptyList()); private set

    /** تُستدعى من نطاق الواجهة. القفل المنطقي يسبق أول تعليق، لا إطار تعطيل الزر. */
    suspend fun run(update: suspend (String) -> UpdateResult) {
        if (closed || running || !isCurrent()) return
        running = true
        results = emptyList()
        try {
            for (id in ids) {
                coroutineContext.ensureActive()
                if (closed || !isCurrent()) return
                val result = try {
                    update(id)
                } catch (cancelled: CancellationException) {
                    throw cancelled
                } catch (_: Exception) {
                    // التعذر خارج PackUpdater أيضاً لا يسقط الشاشة ولا يكشف الاستثناء.
                    UpdateResult(UpdateResult.Outcome.REJECTED)
                }
                coroutineContext.ensureActive()
                if (closed || !isCurrent()) return
                results = results + PackUpdateEntry(id, result)
            }
        } finally {
            running = false
        }
    }

    // لا نتراجع عن تثبيت بدأ بالفعل؛ يمنع الإغلاق نشر نتيجته وبدء الحزمة التالية.
    override fun close() { closed = true }
}
