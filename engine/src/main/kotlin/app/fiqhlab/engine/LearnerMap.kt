package app.fiqhlab.engine

/** حال المهارة أو المسألة في الخريطة. */
enum class MapStatus { NEW, LEARNING, DUE, MASTERED }

data class SkillView(
    val skill: String,
    val kind: Kind?,
    val masalaId: String?,
    /** الإتقان **الآن**: المكتسب مضروباً في احتمال الاستذكار بعد ما مضى من أيام (FSRS). */
    val mastery: Double,
    val status: MapStatus,
    val due: Long?,
    val attempts: Int,
    val errors: Map<String, Int>,
)

data class MasalaView(
    val id: String,
    val babId: String,
    val mastery: Double,
    val status: MapStatus,
    /** مهاراتٌ جُرّبت من مهارات المسألة المتاحة، ومقامُها ما له تمرينٌ مدقَّق فعلاً. */
    val seen: Int,
    val total: Int,
    val skills: List<SkillView>,
)

data class BabView(val id: String, val mastery: Double, val masail: List<MasalaView>, val packSkills: List<SkillView>)

data class LevelView(val level: String, val mastery: Double, val skills: Int)

data class PathStep(val skill: String?, val masalaId: String?, val origin: Origin)

data class LearnerMapView(
    val babs: List<BabView>,
    val levels: List<LevelView>,
    /** العدسة المقترحة (اقتراحٌ لا حجب: الطالب يختار عدسته، INV-10). */
    val suggestedLens: String,
    /** «ماذا أتعلّم الآن؟»: المستحقّ الأضعف أولاً، ثم المتابعة، ثم الجديد بترتيبٍ حتميّ. */
    val path: List<PathStep>,
    /** «تمرّن على خطئك»: المهارة ونمط خطئها الأكثر تكراراً. */
    val weaknesses: List<Pair<String, String>>,
    /** مهاراتٌ محفوظة خارج الفهرس المتاح الآن: تُعدّ ولا ترفع الإتقان أو تقترح تدريباً محجوباً. */
    val orphans: Int,
) {
    val overall get() = babs.filter { b -> b.masail.any { it.total > 0 } || b.packSkills.isNotEmpty() }
        .map { it.mastery }.let { if (it.isEmpty()) 0.0 else it.average() }
}

/**
 * خريطة المتعلم (M6.4) — عامّةٌ لا تعرف باباً (INV-05)، ومحلّيةٌ بلا إنترنت (INV-07).
 * تبني من حالات نموذج المتعلم ومن فهرس المهارات المدقَّقة (`LabPlanner.catalog`) صورةً صادقة:
 * لا تُحسب مسألةٌ متقَنةً بمهارةٍ واحدة من خمس، ولا يبقى إتقانٌ قديمٌ كاملاً وقد مضى عليه النسيان.
 */
object LearnerMap {
    const val MASTERED = 0.8
    /** أدنى المراجعات لإعلان الإتقان: إصابةٌ واحدة قد تكون حظاً. */
    const val MASTERED_REPS = 2
    const val LEVEL_READY = 0.7
    const val LEVEL_EVIDENCE = 3

    fun current(st: LearnerState, today: Long): Double {
        if (st.attempts <= 0 || !st.mastery.isFinite()) return 0.0
        val mastery = st.mastery.coerceIn(0.0, 1.0)
        val last = st.card.lastReview ?: return mastery
        if (st.card.stability <= 0.0 || !st.card.stability.isFinite()) return mastery
        val elapsed = (today - last).coerceAtLeast(0).toDouble()
        return mastery * Fsrs.retrievability(elapsed, st.card.stability)
    }

    fun status(st: LearnerState?, today: Long): MapStatus = when {
        st == null || st.attempts <= 0 -> MapStatus.NEW
        st.card.due <= today -> MapStatus.DUE
        current(st, today) >= MASTERED && st.card.reps >= MASTERED_REPS -> MapStatus.MASTERED
        else -> MapStatus.LEARNING
    }

    private fun view(skill: String, st: LearnerState?, today: Long): SkillView {
        val parsed = SkillId.parse(skill)
        return SkillView(skill, parsed?.first, parsed?.second, st?.let { current(it, today) } ?: 0.0,
            status(st, today), st?.card?.due?.takeIf { st.attempts > 0 }, st?.attempts ?: 0, st?.errors ?: emptyMap())
    }

    /**
     * @param catalog مهارات كل مسألة المتاحة (من `LabPlanner.catalog`).
     * @param packSkills مهارات إضافات الحزم لكل باب (مثل `skill:faraid.*` لباب الفرائض).
     */
    fun build(
        g: Graph,
        states: Map<String, LearnerState>,
        today: Long,
        catalog: Map<String, Set<String>>,
        packSkills: Map<String, List<String>> = emptyMap(),
        pathLimit: Int = 10,
    ): LearnerMapView {
        val masailById = g.of("Masala").associateBy { it.str("id") }
        val babIds = g.of("Bab").map { it.str("id") }.toSet()
        val claimedByPack = packSkills.filterKeys { it in babIds }.values.flatten().toSet()

        val babs = g.of("Bab").map { bab ->
            val babId = bab.str("id")
            val masail = masailById.values.filter { it.str("bab_id") == babId }.map { e ->
                val id = e.str("id")
                // المهارة العامة لا تشهد أن الطالب جرّب هذه المسألة، ولو أضافها فهرس خارجي إليها.
                val available = if (TrainingEligibility.masala(g, id))
                    catalog[id].orEmpty().filterTo(LinkedHashSet()) { SkillId.parse(it)?.second == id }
                else emptySet()
                val skills = available.sorted().map { view(it, states[it], today) }
                val scored = skills.filter { it.skill in available }
                val mastery = if (available.isEmpty()) 0.0 else scored.sumOf { it.mastery } / available.size
                val seen = scored.count { it.attempts > 0 }
                val status = when {
                    skills.none { it.attempts > 0 } -> MapStatus.NEW
                    skills.any { it.status == MapStatus.DUE } -> MapStatus.DUE
                    available.isNotEmpty() && scored.all { it.status == MapStatus.MASTERED } -> MapStatus.MASTERED
                    else -> MapStatus.LEARNING
                }
                MasalaView(id, babId, mastery, status, seen, available.size, skills)
            }.sortedBy { it.id }
            val pack = (packSkills[babId] ?: emptyList()).distinct().map { view(it, states[it], today) }
            // الباب: كل مسألةٍ لها تمرين وحدة، وكل مهارة إضافةٍ وحدة
            val units = masail.filter { it.total > 0 }.map { it.mastery } + pack.map { it.mastery }
            BabView(babId, if (units.isEmpty()) 0.0 else units.average(), masail, pack)
        }

        val availableSkills = babs.flatMap { b -> b.masail.flatMap { m -> m.skills.map { it.skill } } }.toSet() + claimedByPack
        val known = states.keys.filter { it in availableSkills }
        val levels = Capabilities.LENSES.map { level ->
            val mine = known.mapNotNull { s -> SkillId.parse(s)?.first?.takeIf { it.level == level }?.let { states.getValue(s) } }
                .filter { it.attempts > 0 }
            LevelView(level, if (mine.isEmpty()) 0.0 else mine.map { current(it, today) }.average(), mine.size)
        }
        var suggested = Capabilities.LENSES.first()
        for ((i, lv) in levels.withIndex()) {
            if (i == levels.lastIndex) break
            if (lv.skills >= LEVEL_EVIDENCE && lv.mastery >= LEVEL_READY) suggested = Capabilities.LENSES[i + 1] else break
        }

        return LearnerMapView(
            babs, levels, suggested,
            path(g, babs, states, today, pathLimit),
            LearnerModel.weaknesses(states.filterKeys { it in known }.values),
            states.size - known.size,
        )
    }

    private fun path(g: Graph, babs: List<BabView>, states: Map<String, LearnerState>, today: Long, limit: Int): List<PathStep> {
        val out = mutableListOf<PathStep>()
        val masail = babs.flatMap { it.masail }.filter { it.total > 0 }
        // ١) المستحقّ اليوم، الأضعف أولاً (FSRS)
        val present = masail.flatMap { m -> m.skills.map { it.skill } }.toSet() + babs.flatMap { b -> b.packSkills.map { it.skill } }
        LearnerModel.due(states.filterKeys { it in present }.values.filter { it.attempts > 0 }, today).forEach { st ->
            out += PathStep(st.skill, SkillId.parse(st.skill)?.second, Origin.DUE)
        }
        // ٢) المتابعة: ما بدأه ولم يُتقنه، الأضعف أولاً
        masail.filter { it.status == MapStatus.LEARNING }.sortedWith(compareBy({ it.mastery }, { it.id }))
            .forEach { out += PathStep(null, it.id, Origin.CONTINUE) }
        // ٣) الجديد: ما يشبه مسألةً بدأها أولاً (جسرٌ من المعلوم)، ثم الأقلّ متغيّراتٍ، ثم المعرّف
        val started = masail.filter { it.status != MapStatus.NEW }.map { it.id }.toSet()
        val bridged = started.flatMap { s -> g.similarTo(s).map { it.str("to") } }.toSet()
        masail.filter { it.status == MapStatus.NEW }
            .sortedWith(compareBy({ if (it.id in bridged) 0 else 1 }, { g.require(it.id).strs("variables").size }, { it.id }))
            .forEach { out += PathStep(null, it.id, Origin.NEW) }
        return out.distinctBy { it.skill to it.masalaId }.take(limit.coerceAtLeast(0))
    }
}

