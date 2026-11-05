package app.fiqhlab

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import app.fiqhlab.engine.*

/** One live, verified session. Old callbacks cannot advance, grade or persist a replaced question. */
internal class LabAnswerSession(
    private val data: Loaded,
    val exercises: List<Exercise>,
    private val plan: Plan,
    private val lens: String,
    private val prefs: Prefs,
    private val isCurrent: () -> Boolean = { true },
) : AutoCloseable {
    var index by mutableStateOf(0); private set
    var grade by mutableStateOf<Grade?>(null); private set
    var blocked by mutableStateOf<LabEmptyReason?>(null); private set
    private var closed = false
    private val verifier = ExerciseVerifier(data.graph, data.ev, Trust.TRAINING)
    private val grader = Grader(data.graph, data.ev)

    @Synchronized fun canInteract(expectedIndex: Int): Boolean =
        !closed && isCurrent() && expectedIndex == index

    @Synchronized fun submit(expectedIndex: Int, answer: Answer, day: Long): Boolean {
        if (!canInteract(expectedIndex) || grade != null || blocked != null) return false
        val ex = exercises.getOrNull(index) ?: return false
        val kinds = LabPlanner(data.graph, data.ev).kinds(LabRequest(plan = plan, lens = lens))
        if (ex.kind !in kinds || !verifier.verify(ex).ok) { blocked = LabEmptyReason.NO_VERIFIED_EXERCISES; return false }
        val refs = ex.options.map { it.ref }.toSet()
        val valid = when (answer) {
            is Answer.Choice -> ex.correct is Answer.Choice && answer.refs.isNotEmpty() && refs.containsAll(answer.refs) && (ex.multi || answer.refs.size == 1)
            is Answer.Order -> ex.correct is Answer.Order && answer.refs.toSet() == refs && answer.refs.size == refs.size
            is Answer.Steps -> false
        }
        if (!valid) return false
        val result = grader.grade(ex, answer)
        if (!prefs.recordLabGrade(day, plan, ex, result)) { blocked = LabEmptyReason.QUOTA; return false }
        grade = result
        return true
    }

    @Synchronized fun next(expectedIndex: Int): Boolean {
        if (!canInteract(expectedIndex) || grade == null) return false
        index++; grade = null; blocked = null
        return true
    }
    @Synchronized override fun close() { closed = true }
}
