package app.fiqhlab

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

/** جلسة التدريب التجريبي: لا يُصحَّح السؤال ولا يُتجاوز أكثر من مرة، ولا يعمل إجراء سياق منتهٍ. */
internal class FaraidAnswerSession(seed: Int, private val isCurrent: () -> Boolean) : AutoCloseable {
    var seed by mutableStateOf(seed); private set
    var result by mutableStateOf<List<String>?>(null); private set
    private var closed = false
    private var submitting = false

    @Synchronized private fun canInteract(expectedSeed: Int): Boolean =
        !closed && !submitting && isCurrent() && seed == expectedSeed

    @Synchronized fun submit(expectedSeed: Int, gradeAndRecord: () -> List<String>): Boolean {
        if (!canInteract(expectedSeed) || result != null) return false
        submitting = true
        try {
            result = gradeAndRecord()
            return true
        } finally { submitting = false }
    }

    @Synchronized fun next(expectedSeed: Int): Boolean {
        if (!canInteract(expectedSeed) || result == null) return false
        seed++; result = null
        return true
    }

    @Synchronized override fun close() { closed = true }
}
