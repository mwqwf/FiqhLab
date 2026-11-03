package app.fiqhlab

import app.fiqhlab.engine.*
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/** Snapshot of a loaded pack. Replace it (and revision) whenever pack bytes/evaluators change. */
data class LabContent(val revision: String, val graph: Graph, val evaluators: Evaluators)

/** UI input has deliberately no minTrust switch: production always requires R2. */
data class LabSessionInput(
    val seed: Int,
    val plan: Plan = Plan.FREE,
    val lens: String = "student",
    val madhhab: String? = null,
    val masalaId: String? = null,
    val targeted: Boolean = false,
    val doneToday: Int = 0,
    val today: Long,
    val size: Int = 5,
    val learner: Map<String, LearnerState> = emptyMap(),
)

data class LabTicket(val generation: Long, val revision: String, val seed: Int)
enum class LabEmptyReason { QUOTA, NO_VERIFIED_EXERCISES }
enum class LabFailure { TARGETED_REQUIRES_PRO, PREPARATION_FAILED }
sealed interface LabPreparation {
    data object Idle : LabPreparation
    data class Loading(val ticket: LabTicket) : LabPreparation
    data class Ready(val ticket: LabTicket, val session: LabSession) : LabPreparation
    data class Empty(val ticket: LabTicket, val reason: LabEmptyReason) : LabPreparation
    data class Failed(val ticket: LabTicket, val reason: LabFailure) : LabPreparation
}

/**
 * Preparation only; not yet wired into LabScreen. No preferences, quota or learner writes.
 * Heavy planning and verification run on a serial Default lane, never the caller/UI thread.
 * A superseded synchronous call may finish, but queued cancelled calls do not fan out CPU work.
 * Each load supersedes the previous one. Cancellation alone cannot stop synchronous planning,
 * so generation checks additionally reject late results after replacement, Back or Close.
 * No session/catalog cache: learner/day/content changes cannot reuse a stale result.
 * Future UI must call load on every content/plan/lens/day/quota/goal change and close on disposal.
 */
class LabSessionAdapter internal constructor(
    parent: CoroutineScope,
    private val dispatcher: CoroutineDispatcher,
    private val prepare: (LabContent, Map<String, LearnerState>, LabRequest, Int) -> LabSession,
) : AutoCloseable {
    constructor(parent: CoroutineScope) : this(parent, Dispatchers.Default.limitedParallelism(1),
        { content, states, request, seed -> LabPlanner(content.graph, content.evaluators).session(states, request, seed) })

    private val owner = SupervisorJob(parent.coroutineContext[Job])
    private val scope = CoroutineScope(parent.coroutineContext + owner)
    private val lock = Any()
    private var generation = 0L
    private var closed = false
    private var pending: Job? = null
    private val mutableState = MutableStateFlow<LabPreparation>(LabPreparation.Idle)
    val state: StateFlow<LabPreparation> = mutableState.asStateFlow()

    // Cleanup only. Unconfined runs this tiny cancellation handler even while CPU planning
    // is still finishing; it never runs the planner or touches Android/Compose.
    private val lifecycle = scope.launch(Dispatchers.Unconfined, start = CoroutineStart.UNDISPATCHED) {
        try { awaitCancellation() } finally {
            synchronized(lock) {
                closed = true
                ++generation
                mutableState.value = LabPreparation.Idle
            }
        }
    }

    fun load(content: LabContent, input: LabSessionInput): LabTicket = synchronized(lock) {
        check(!closed && scope.isActive) { "Lab adapter is closed" }
        require(content.revision.isNotBlank()) { "Content revision is required" }
        val ticket = LabTicket(++generation, content.revision, input.seed)
        pending?.cancel()
        // Copy mutable preference maps before dispatch. Graph/evaluators are loaded snapshots.
        val states = input.learner.mapValues { (_, s) -> s.copy(errors = s.errors.toMap()) }
        val lens = input.lens.takeIf { it in Capabilities.LENSES } ?: "student"
        val request = LabRequest(input.plan,
            if (Capabilities.lensAllowed(input.plan, lens)) lens else "student",
            input.madhhab, input.masalaId, input.targeted, input.doneToday.coerceAtLeast(0),
            input.today, input.size.coerceIn(0, 5), Trust.TRAINING)
        if (input.targeted && !Capabilities.allows(input.plan, Feature.TARGETED_PRACTICE)) {
            mutableState.value = LabPreparation.Failed(ticket, LabFailure.TARGETED_REQUIRES_PRO)
            return@synchronized ticket
        }
        val cap = if (input.plan == Plan.PRO) request.size else
            minOf(request.size, Capabilities.FREE_DAILY_EXERCISES - request.doneToday).coerceAtLeast(0)
        if (cap == 0) {
            mutableState.value = LabPreparation.Empty(ticket,
                if (request.size > 0) LabEmptyReason.QUOTA else LabEmptyReason.NO_VERIFIED_EXERCISES)
            return@synchronized ticket
        }
        mutableState.value = LabPreparation.Loading(ticket)
        pending = scope.launch(dispatcher) {
            try {
                val result = prepare(content, states, request, ticket.seed)
                ensureActive()
                // Defence at the app boundary, including plan/lens and fixed R2, before display.
                val verifier = ExerciseVerifier(content.graph, content.evaluators, Trust.TRAINING)
                val allowedKinds = LabPlanner(content.graph, content.evaluators).kinds(request).toSet()
                val accepted = result.items.asSequence().filter { item ->
                    ensureActive()
                    item.exercise.kind in allowedKinds &&
                        (request.masalaId == null || item.exercise.masalaId == request.masalaId) &&
                        verifier.verify(item.exercise).ok
                }.distinctBy { it.exercise.skill }.take(cap).toList()
                val safe = LabSession(accepted, result.rejected.toMap())
                publish(ticket, if (accepted.isEmpty()) LabPreparation.Empty(ticket, LabEmptyReason.NO_VERIFIED_EXERCISES)
                    else LabPreparation.Ready(ticket, safe))
            } catch (e: CancellationException) {
                throw e
            } catch (_: Exception) {
                publish(ticket, LabPreparation.Failed(ticket, LabFailure.PREPARATION_FAILED))
            }
        }
        ticket
    }

    private fun publish(ticket: LabTicket, next: LabPreparation) = synchronized(lock) {
        if (!closed && scope.isActive && ticket.generation == generation) mutableState.value = next
    }

    /** Back/goal change can invalidate a request while keeping this adapter available for reopening. */
    fun cancel() = synchronized(lock) {
        ++generation
        pending?.cancel()
        pending = null
        mutableState.value = LabPreparation.Idle
    }

    override fun close() = synchronized(lock) {
        closed = true
        cancel()
        owner.cancel()
    }
}
