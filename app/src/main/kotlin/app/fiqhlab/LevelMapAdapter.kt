package app.fiqhlab

import app.fiqhlab.engine.*
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/** لقطة قراءة فقط؛ لا يكتب تحضير الخريطة تقدمًا أو حصة أو استحقاقًا. */
internal data class LevelMapInput(
    val plan: Plan,
    val lens: String,
    val day: Long,
    val learner: Map<String, LearnerState>,
)

internal sealed interface LevelMapPreparation {
    data object Idle : LevelMapPreparation
    data object Loading : LevelMapPreparation
    data class Ready(val view: LearnerMapView, val lens: String) : LevelMapPreparation
    data object Failed : LevelMapPreparation
}

/** نفس بناء الخريطة في الإنتاج واللقطات؛ الرتبة ثابتة ولا تُستنتج أهلية من سجل قديم. */
internal fun prepareLevelMap(content: LabContent, input: LevelMapInput): LevelMapPreparation.Ready {
    val requested = input.lens.takeIf { it in Capabilities.LENSES } ?: "student"
    val lens = if (Capabilities.lensAllowed(input.plan, requested)) requested else "student"
    val planner = LabPlanner(content.graph, content.evaluators)
    val kinds = planner.kinds(LabRequest(plan = input.plan, lens = lens)).toSet()
    val catalog = planner.catalog(Trust.TRAINING, lens).mapValues { (_, skills) ->
        skills.filterTo(LinkedHashSet()) { SkillId.parse(it)?.first in kinds }
    }
    return LevelMapPreparation.Ready(LearnerMap.build(content.graph, input.learner, input.day, catalog), lens)
}

private val levelMapDispatcher = Dispatchers.Default.limitedParallelism(1)

/**
 * تحضير متسلسل خارج خيط الواجهة. إلغاء coroutine لا يوقف catalog المتزامن؛
 * لذلك لا تُنشر نتيجته إن استُبدل الطلب أو أغلقت الشاشة ولو أكمل حسابه لاحقًا.
 */
internal class LevelMapAdapter internal constructor(
    parent: CoroutineScope,
    private val dispatcher: CoroutineDispatcher,
    private val prepare: (LabContent, LevelMapInput) -> LevelMapPreparation.Ready,
) : AutoCloseable {
    constructor(parent: CoroutineScope) : this(parent, levelMapDispatcher, ::prepareLevelMap)

    private val owner = SupervisorJob(parent.coroutineContext[Job])
    private val scope = CoroutineScope(parent.coroutineContext + owner)
    private val lock = Any()
    private var generation = 0L
    private var closed = false
    private var pending: Job? = null
    private val mutableState = MutableStateFlow<LevelMapPreparation>(LevelMapPreparation.Idle)
    val state: StateFlow<LevelMapPreparation> = mutableState.asStateFlow()

    private val lifecycle = scope.launch(Dispatchers.Unconfined, start = CoroutineStart.UNDISPATCHED) {
        try { awaitCancellation() } finally {
            synchronized(lock) { closed = true; ++generation; mutableState.value = LevelMapPreparation.Idle }
        }
    }

    fun load(content: LabContent, input: LevelMapInput) = synchronized(lock) {
        check(!closed && scope.isActive)
        val ticket = ++generation
        pending?.cancel()
        val snapshot = input.copy(learner = input.learner.mapValues { (_, s) -> s.copy(errors = s.errors.toMap()) })
        mutableState.value = LevelMapPreparation.Loading
        pending = scope.launch(dispatcher) {
            try {
                val result = prepare(content, snapshot)
                ensureActive()
                publish(ticket, result)
            } catch (e: CancellationException) { throw e }
            catch (_: Exception) { publish(ticket, LevelMapPreparation.Failed) }
        }
    }

    private fun publish(ticket: Long, next: LevelMapPreparation) = synchronized(lock) {
        if (!closed && scope.isActive && ticket == generation) mutableState.value = next
    }

    override fun close() = synchronized(lock) {
        closed = true
        ++generation
        pending?.cancel()
        pending = null
        mutableState.value = LevelMapPreparation.Idle
        owner.cancel()
    }
}
