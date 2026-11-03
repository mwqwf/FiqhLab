package app.fiqhlab.engine

/** من أين جاء التمرين في الجلسة — يُعرض للطالب سببَ اختياره، ويقيس الخطّاط به نفسه. */
enum class Origin { FOCUS, WEAK, DUE, CONTINUE, NEW }

data class LabItem(val exercise: Exercise, val origin: Origin)

/**
 * طلب جلسة المختبر. أعلام الخطة والحصّة تُطبَّق هنا في المحرك لا في الواجهة (M4.10).
 * `minTrust` رتبة التدريب (R2) ولا تنزل إلا لحزمة التطوير غير المشحونة (`manifest.dev`)،
 * وحارس الإصدار يرفض شحن تلك الحزمة أصلاً.
 */
data class LabRequest(
    val plan: Plan = Plan.FREE,
    val lens: String = "student",
    val madhhab: String? = null,
    val masalaId: String? = null,
    val targeted: Boolean = false,
    val doneToday: Int = 0,
    val today: Long = 0,
    val size: Int = 5,
    val minTrust: Int = Trust.TRAINING,
)

data class LabSession(
    val items: List<LabItem>,
    /** أسباب رفض ما ولّده المولّد ولم يجتز المدقّق (`reject:*` ← عدده). */
    val rejected: Map<String, Int>,
) {
    val exercises get() = items.map { it.exercise }
}

/**
 * خطّاط جلسة المختبر (M6.3) — عامّ لا يعرف باباً (INV-05):
 * «تمرّن على خطئك» (Pro) ← المستحقّ اليوم بجدولة FSRS ← متابعة ما بدأه ← مسائل جديدة بترتيب
 * مسار الخريطة. وكل تمرين يمرّ على `ExerciseVerifier` قبل أن يُعرض، وما رُفض يُعدّ ولا يُعرض.
 */
class LabPlanner(private val g: Graph, private val ev: Evaluators) {

    /** الأنواع المسموحة بالعدسة (مستوى النوع لا يعلو العدسة، M4.9) وبالخطة (M4.10). */
    fun kinds(req: LabRequest): List<Kind> {
        val lens = Capabilities.LENSES.indexOf(req.lens).coerceAtLeast(0)
        return Kind.entries.filter { Capabilities.LENSES.indexOf(it.level) <= lens && Capabilities.exerciseAllowed(req.plan, it, 0) }
            .sortedBy { Capabilities.LENSES.indexOf(it.level) }
    }

    private fun scopes(masalaId: String, madhhab: String?): List<String> {
        val all = g.tables(masalaId).map { it.scope }.sorted()
        return if (madhhab != null && madhhab in all) listOf(madhhab) + (all - madhhab) else all
    }

    /** مجال المثبّتات نفسه في ExerciseGen؛ البحث هنا كسول فلا تبنى كل التوافيق في الذاكرة. */
    private fun domain(v: Entity): List<Any?> = when (v.str("type")) {
        "bool" -> listOf(true, false)
        "enum" -> v.strs("values")
        "int" -> listOf(0L, 1L, 2L)
        else -> emptyList()
    }

    private fun scenarios(m: String): Sequence<Facts> {
        val variables = ExerciseGen.factVariables(g, m)
        fun visit(at: Int, facts: Facts): Sequence<Facts> = sequence {
            if (at == variables.size) yield(facts)
            else {
                val id = variables[at]
                for (value in domain(g.require(id))) yieldAll(visit(at + 1, facts + (id to value)))
            }
        }
        return visit(0, emptyMap())
    }

    private fun hukmOptions(m: String, vararg included: String): List<Option> {
        val refs = g.tables(m).flatMap { it.rows.map { row -> row.then } }.toMutableSet()
        refs += included
        for (ref in listOf("WAJIB", "HARAM", "JAIZ", "THABIT", "MUNTAFI", "SAHIH", "BATIL")) {
            if (refs.size >= 3) break
            refs += ref
        }
        return refs.map(::Option)
    }

    /**
     * إذا وقعت العينة العشوائية على R1 لا تضيع مهارة لها واقعة R2 صحيحة.
     * نبحث عن شاهد آمن ضمن مجال المولّد الحالي، ثم يدققه المسار نفسه بلا خفض الرتبة.
     */
    private fun factualCandidates(kind: Kind, m: String, scope: String): Sequence<Exercise> = sequence {
        for (facts in scenarios(m)) {
            val before = ev.evaluate(g, m, scope, facts)
            if (!before.known) continue
            fun candidate(shown: Facts, focus: Map<String, Any?>, options: List<Option>, right: Set<String>, multi: Boolean = false) =
                Exercise(kind, kind.level, m, scope, shown, focus, options, Answer.Choice(right), multi, SkillId.of(kind, m))
            when (kind) {
                Kind.HUKM_ON_MATN -> yield(candidate(facts, emptyMap(), hukmOptions(m, before.hukm), setOf(before.hukm)))
                Kind.FACTS -> {
                    val changes = WhatIf.changes(g, ev, m, scope, facts)
                    if (changes.any { !it.after.known }) continue
                    val right = changes.filter { it.flips }.mapTo(LinkedHashSet()) { it.variable }
                    if (right.isEmpty()) continue
                    val foreign = g.factVariableIds.filter { it !in g.require(m).strs("variables") && domain(g.require(it)).isNotEmpty() }.take(2)
                    val shown = facts + foreign.associateWith { domain(g.require(it)).firstOrNull() }
                    yield(candidate(shown, emptyMap(), shown.keys.map(::Option), right, multi = true))
                }
                Kind.WHAT_IF -> for (change in WhatIf.changes(g, ev, m, scope, facts)) {
                    if (change.flips && change.after.known)
                        yield(candidate(facts, mapOf("variable" to change.variable, "to" to change.to),
                            hukmOptions(m, before.hukm, change.after.hukm), setOf(change.after.hukm)))
                }
                else -> {}
            }
        }
    }

    /** مرشّحو نوعٍ على مسألة (قبل التدقيق). ما لا يرتبط بمسألة يُلتمس من كياناتها المتصلة. */
    private fun raw(gen: ExerciseGen, kind: Kind, m: String, madhhab: String?): Sequence<Exercise> = sequence {
        if (!TrainingEligibility.masala(g, m)) return@sequence
        if (kind == Kind.FACTS && !TrainingEligibility.factsDomain(g, m)) return@sequence
        if (kind in setOf(Kind.HUKM_ON_MATN, Kind.WHAT_IF) && !TrainingEligibility.hukm(g, m)) return@sequence
        val qawls = g.qawlsOf(m)
        val qawlIds = qawls.map { it.str("id") }.toSet()
        val istidlals = g.of("Istidlal").filter { it.str("qawl_id") in qawlIds }
        when (kind) {
            Kind.HUKM_ON_MATN, Kind.FACTS, Kind.WHAT_IF -> scopes(m, madhhab).forEach { s ->
                val sampled = when (kind) {
                    Kind.HUKM_ON_MATN -> gen.hukmOnMatn(m, s)
                    Kind.FACTS -> gen.facts(m, s)
                    else -> gen.whatIf(m, s)
                }
                sampled?.let { yield(it) }
                yieldAll(factualCandidates(kind, m, s))
            }
            Kind.ATTRIBUTION -> gen.attribution(m)?.let { yield(it) }
            Kind.ILLA -> qawls.sortedBy { if (it.str("madhhab") == madhhab) 0 else 1 }.forEach { q ->
                gen.illa(q.str("id"))?.let { yield(it) }
                val right = q.strOrNull("rationale_key") ?: return@forEach
                // لا تسقط المهارة لأن عينة المشتتات احتوت علّة قول توأم صحيحة هي الأخرى.
                val twins = qawls.filter { it.str("madhhab") == q.str("madhhab") &&
                    ExerciseGen.rulingKey(it) == ExerciseGen.rulingKey(q) }
                    .mapNotNull { it.strOrNull("rationale_key") }.toSet()
                val distractors = g.of("Qawl").mapNotNull { it.strOrNull("rationale_key") }
                    .filter { it !in twins }.distinct().take(3)
                if (distractors.isNotEmpty()) yield(Exercise(Kind.ILLA, Kind.ILLA.level, m, q.str("madhhab"),
                    emptyMap(), mapOf("qawl" to q.str("id")), (distractors + right).map(::Option),
                    Answer.Choice(setOf(right)), skill = SkillId.of(Kind.ILLA, m)))
            }
            Kind.ISTIDLAL_ORDER -> istidlals.forEach { yield(gen.istidlalOrder(it.str("id"))) }
            Kind.SABAB_TYPE -> g.of("Sabab").filter { it.strOrNull("masala_id") == m }.forEach { yield(gen.sababType(it.str("id"))) }
            Kind.SHART_MANI_SABAB -> g.require(m).strs("variables").forEach { v -> gen.shartManiSabab(v)?.let { yield(it) } }
            Kind.QAIDA_APPLY -> g.of("Qaida").filter { q ->
                m in q.strs("exceptions") || g.of("Edge").any { it.str("type") == "applies_qaida" && it.str("from") == m && it.str("to") == q.str("id") }
            }.forEach { q -> gen.qaidaApply(q.str("id"))?.let { yield(it) } }
            Kind.USUL_TAGGING -> {
                val dalils = istidlals.map { it.str("dalil_id") }.toSet()
                g.of("Claim").filter { it.strOrNull("subject_ref") in dalils }.forEach { c -> gen.usulTagging(c.str("id"))?.let { yield(it) } }
            }
            Kind.STEPWISE -> {} // يحتاج حلّالَ الحزمة ووقائعها، فيُبنى في مختبر الإضافة لا هنا
        }
    }

    /** أوّل تمرين مدقَّق من هذا النوع على هذه المسألة، مع تسجيل أسباب ما رُفض. */
    fun verified(gen: ExerciseGen, verifier: ExerciseVerifier, kind: Kind, m: String, madhhab: String?,
                 rejected: MutableMap<String, Int>? = null): Exercise? {
        if (!TrainingEligibility.masala(g, m)) {
            rejected?.let { it[ExerciseVerifier.INELIGIBLE_MASALA] = (it[ExerciseVerifier.INELIGIBLE_MASALA] ?: 0) + 1 }
            return null
        }
        for (ex in raw(gen, kind, m, madhhab)) {
            val v = verifier.verify(ex)
            if (v.ok) return ex
            rejected?.let { r -> v.reasons.forEach { r[it] = (r[it] ?: 0) + 1 } }
        }
        return null
    }

    /**
     * فهرس المهارات المتاحة فعلاً لكل مسألة: ما يولَّد له تمرينٌ **يجتاز المدقّق** بهذه الرتبة.
     * مقام الإتقان في الخريطة، فلا تُحسب مسألةٌ متقَنةً بمهارةٍ لا تمرين لها.
     * المهارات العامة بلا معرّف مسألة لا تثبت إتقان المسألة؛ تبقى متاحة في التدريب الموجّه فقط.
     */
    fun catalog(minTrust: Int = Trust.TRAINING, lens: String = "expert",
                rejected: MutableMap<String, Int>? = null): Map<String, Set<String>> {
        // المقام ثابت للمحتوى والعدسة والرتبة؛ بذرة الجلسة تغيّر السؤال ولا تغيّر إتقان المتعلم.
        val gen = ExerciseGen(g, ev, 0)
        val verifier = ExerciseVerifier(g, ev, minTrust)
        val ks = kinds(LabRequest(plan = Plan.PRO, lens = lens, minTrust = minTrust))
        return g.of("Masala").associate { e ->
            val m = e.str("id")
            m to ks.mapNotNullTo(LinkedHashSet()) { k ->
                verified(gen, verifier, k, m, null, rejected)?.takeIf { it.masalaId == m }?.skill
            }
        }
    }

    fun session(states: Map<String, LearnerState>, req: LabRequest, seed: Int): LabSession {
        val gen = ExerciseGen(g, ev, seed)
        val verifier = ExerciseVerifier(g, ev, req.minTrust)
        val kinds = kinds(req)
        val cap = if (Capabilities.allows(req.plan, Feature.UNLIMITED_EXERCISES)) req.size.coerceAtLeast(0)
        else minOf(req.size, Capabilities.FREE_DAILY_EXERCISES - req.doneToday.coerceAtLeast(0)).coerceAtLeast(0)
        val rejected = LinkedHashMap<String, Int>()
        val items = mutableListOf<LabItem>()
        val usedSkills = HashSet<String>()

        fun add(ex: Exercise?, origin: Origin): Boolean {
            if (ex == null || items.size >= cap || !usedSkills.add(ex.skill)) return false
            items += LabItem(ex, origin)
            return true
        }

        fun bySkill(skill: String, origin: Origin) {
            val (kind, m) = SkillId.parse(skill) ?: return
            if (kind !in kinds) return
            val masail = if (m != null) listOf(m) else g.of("Masala").map { it.str("id") }
            for (x in masail) if (g[x] != null) {
                val ex = verified(gen, verifier, kind, x, req.madhhab, rejected)
                if (ex != null && ex.skill == skill) { add(ex, origin); return }
            }
        }

        if (req.masalaId != null) {
            for (k in kinds) add(verified(gen, verifier, k, req.masalaId, req.madhhab, rejected), Origin.FOCUS)
            return LabSession(items, rejected)
        }
        if (req.targeted && Capabilities.allows(req.plan, Feature.TARGETED_PRACTICE)) {
            LearnerModel.weaknesses(states.values, 10).map { it.first }.distinct().forEach { if (items.size < cap) bySkill(it, Origin.WEAK) }
        }
        LearnerModel.due(states.values.filter { it.attempts > 0 }, req.today).forEach { if (items.size < cap) bySkill(it.skill, Origin.DUE) }
        // المتابعة ثم الجديد بترتيب مسار الخريطة: في كل دورةٍ من كل مسألةٍ تمرينٌ واحد بأيسر نوعٍ
        // لم يُتقَن ولم يُعرض، حتى تمتلئ الجلسة أو لا يبقى جديد
        if (items.size < cap) {
            val catalog = catalog(req.minTrust, req.lens, rejected)
            val path = LearnerMap.build(g, states, req.today, catalog, pathLimit = Int.MAX_VALUE).path
                .filter { it.masalaId != null }
                // أُضيفت المهارة المستحقة أعلاه، لكن بقية مهارات مسألتها لا تسقط من متابعة الجلسة.
                .map { if (it.origin == Origin.DUE) PathStep(null, it.masalaId, Origin.CONTINUE) else it }
                .distinctBy { it.masalaId }
            do {
                val before = items.size
                for (step in path) {
                    if (items.size >= cap) break
                    val m = step.masalaId!!
                    for (k in kinds) {
                        val skill = SkillId.of(k, m)
                        if (skill in usedSkills) continue
                        states[skill]?.let { st -> if (LearnerMap.status(st, req.today) == MapStatus.MASTERED) continue }
                        if (add(verified(gen, verifier, k, m, req.madhhab, rejected), step.origin)) break
                    }
                }
            } while (items.size in (before + 1) until cap)
        }
        return LabSession(items, rejected)
    }
}

/** صيغة معرّف المهارة العامّة `skill:<kind>@<masala>` كما يولّدها `ExerciseGen` (ثابتة، INV-08). */
object SkillId {
    fun of(kind: Kind, masalaId: String?) = "skill:${kind.code}" + (masalaId?.let { "@$it" } ?: "")

    /** نوع المهارة ومسألتها، أو `null` لمهارةٍ ليست من قوالب المحرك (مهارات الحزم مثل `skill:faraid.*`). */
    fun parse(skill: String): Pair<Kind, String?>? {
        if (!skill.startsWith("skill:")) return null
        val body = skill.removePrefix("skill:")
        val code = body.substringBefore('@')
        val kind = Kind.entries.firstOrNull { it.code == code } ?: return null
        return kind to body.substringAfter('@', "").ifEmpty { null }
    }
}

