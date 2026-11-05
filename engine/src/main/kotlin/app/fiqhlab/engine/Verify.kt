package app.fiqhlab.engine

/** رتبة الثقة (TRUST_MODEL): R0 مرفوض · R1 محكيّ · R2 متعاضد (يدخل التدريب) · R3 فما فوق. */
object Trust {
    /** أدنى رتبة تدخل مفتاح التصحيح في المختبر (TRUST_MODEL: «R2 … ويدخل التدريب»). */
    const val TRAINING = 2

    fun rank(code: String?): Int = when (code) {
        "R1" -> 1
        "R2" -> 2
        "R3", "R3+" -> 3
        "R4" -> 4
        else -> 0
    }

    /**
     * رتبة كيانٍ من الرسم: حقلُ `trust` إن وُجد، وإلا أدنى رتب دعاواه.
     * ⛔ وكيانٌ بلا رتبةٍ ولا دعوى يُقرأ R0: الصمتُ ليس شهادة (كما في `PackManifest.audit`).
     */
    fun of(g: Graph, e: Entity?): Int {
        if (e == null || !usable(g, e)) return 0
        val claims = e.strs("claims")
        e.strOrNull("trust")?.let { return rank(it) }
        if (claims.isEmpty()) return 0
        return claims.minOf { id -> g[id]?.takeIf(::active)?.let { rank(it.strOrNull("trust")) } ?: 0 }
    }

    /** الغياب مسموح للأنواع التي لا تحمل status؛ وأي حالة غير active ليست إذن تدريب. */
    fun active(e: Entity): Boolean = e["status"] == null || e["status"] == "active"

    /** عتبة المثبّتات لا تبيح مصدراً مفقوداً أو دعوى متقاعدة. */
    fun usable(g: Graph, e: Entity): Boolean = active(e) && e.strs("claims").all { id -> g[id]?.let(::active) == true }
}

/** حواجز المسألة الحديثة (D-128 وP-012)، قبل التوليد وعند تدقيق تمرين منفرد. */
object TrainingEligibility {
    fun masala(g: Graph, id: String): Boolean = g[id]?.let { m ->
        g.entityType(id) == "Masala" && Trust.active(m) &&
            m.strs("tags").none { it.startsWith("unformulated:") }
    } == true

    /** جواب «كل الوقائع المؤثرة» لا يُثبت بعينات عددية أو مجال بدائل غير ممثَّل. */
    fun factsDomain(g: Graph, id: String): Boolean = ExerciseGen.factVariables(g, id).all {
        g[it]?.strOrNull("type") in setOf("bool", "enum")
    }

    fun hukm(g: Graph, id: String): Boolean {
        val qs = g.qawlsOf(id)
        val splitCondition = qs.size > 1 && qs.map(ExerciseGen::rulingKey).distinct().size == 1 &&
            qs.map { (it["ruling"] as? Map<*, *>)?.get("conditions") }.distinct().size > 1
        return !splitCondition && qs.none { ExerciseGen.valueOf(it) != null }
    }
}

/** حكم المدقّق على تمرين: يُعرض أو يُرفض، ومع الرفض رموزُ أسبابه (`reject:*`) بلا نص (INV-11). */
data class Verification(val reasons: List<String>) {
    val ok get() = reasons.isEmpty()
}

/**
 * مدقّق التمارين (M6.3): **كل سؤال وجواب يُتحقق منه آلياً قبل أن يراه الطالب، والشك رفض.**
 *
 * لا يثق بالمولّد: يعيد حساب مفتاح الجواب من الرسم والمقيِّم بطريقٍ مستقلّ، ويتحقق أن الخيارات
 * تحمل جواباً واحداً لا يلتبس، وأن المصحِّح يقبل المفتاح ويردّ كل مشتِّت، وأن مصادر المفتاح
 * لا تنزل عن رتبة التدريب. وما لا يُقطع بصحته لا يصير تمريناً — ولا يُخفَّف شرطٌ ليمرّ.
 */
class ExerciseVerifier(private val g: Graph, private val ev: Evaluators, private val minTrust: Int = Trust.TRAINING) {
    private val grader = Grader(g, ev)

    fun verify(ex: Exercise): Verification {
        val out = LinkedHashSet<String>()
        runCatching { structure(ex, out) }.onFailure { out += MALFORMED }
        if (out.isEmpty()) runCatching { key(ex, out) }.onFailure { out += MALFORMED }
        if (out.isEmpty()) runCatching { graderAgrees(ex, out) }.onFailure { out += MALFORMED }
        if (out.isEmpty()) runCatching { trust(ex, out) }.onFailure { out += MALFORMED }
        return Verification(out.toList())
    }

    // ── ١) البنية: خيارات متمايزة، والمفتاح منها، والمفرد مفرد ──
    private fun structure(ex: Exercise, out: MutableSet<String>) {
        if (ex.level != ex.kind.level || ex.skill != SkillId.of(ex.kind, ex.masalaId)) out += MALFORMED
        val global = ex.kind in setOf(Kind.SHART_MANI_SABAB, Kind.QAIDA_APPLY, Kind.USUL_TAGGING)
        if (global != (ex.masalaId == null)) out += MALFORMED
        val scoped = ex.kind in setOf(Kind.HUKM_ON_MATN, Kind.FACTS, Kind.ILLA, Kind.WHAT_IF)
        if (scoped != (ex.scope != null)) out += MALFORMED
        if (ex.masalaId != null && !TrainingEligibility.masala(g, ex.masalaId)) out += INELIGIBLE_MASALA
        val correctType = when (ex.kind) {
            Kind.ISTIDLAL_ORDER -> ex.correct is Answer.Order
            Kind.STEPWISE -> ex.correct is Answer.Steps
            else -> ex.correct is Answer.Choice
        }
        if (!correctType) out += MALFORMED
        if (ex.facts.keys.any { g[it]?.strOrNull("role") == ExerciseGen.JAWAB }) out += ANSWER_AS_FACT
        if (ex.facts.any { (id, value) -> !validFact(id, value) }) out += INVALID_FACT
        val refs = ex.options.map { it.ref }
        if (refs.size != refs.toSet().size) out += DUPLICATE_OPTION
        when (val c = ex.correct) {
            is Answer.Choice -> {
                if (refs.size < 2) out += TOO_FEW_OPTIONS
                if (c.refs.isEmpty()) out += EMPTY_KEY
                if (!refs.containsAll(c.refs)) out += KEY_NOT_IN_OPTIONS
                if (!ex.multi && c.refs.size != 1) out += SINGLE_WITH_MANY
                if (ex.multi && c.refs.size == refs.size) out += TRIVIAL // «كلها صحيحة» لا يميّز
            }
            is Answer.Order -> {
                if (c.refs.size < 2) out += TOO_FEW_OPTIONS
                if (c.refs.toSet() != refs.toSet() || c.refs.size != refs.size) out += KEY_NOT_IN_OPTIONS
            }
            is Answer.Steps -> if (c.steps.isEmpty()) out += EMPTY_KEY
        }
    }

    // ── ٢) إعادة حساب المفتاح من الرسم لا من المولّد ──
    private fun key(ex: Exercise, out: MutableSet<String>) {
        val c = ex.correct
        val refs = (c as? Answer.Choice)?.refs
        val options = ex.options.map { it.ref }.toSet()
        when (ex.kind) {
            Kind.HUKM_ON_MATN -> {
                val m = ex.masalaId!!
                if (!TrainingEligibility.hukm(g, m)) out += INCOMPLETE_RULING
                if (!ex.facts.keys.containsAll(ExerciseGen.factVariables(g, m))) out += HIDDEN_FACT
                val v = ev.evaluate(g, m, ex.scope!!, ex.facts)
                if (!v.known) out += UNKNOWN_VERDICT else if (refs != setOf(v.hukm)) out += KEY_MISMATCH
                verifyVerdict(v, m, ex.scope, ex.facts, out)
            }
            Kind.WHAT_IF -> {
                val m = ex.masalaId!!
                if (!TrainingEligibility.hukm(g, m)) out += INCOMPLETE_RULING
                if (!ex.facts.keys.containsAll(ExerciseGen.factVariables(g, m))) out += HIDDEN_FACT
                val variable = ex.focus["variable"] as String
                val to = ex.focus["to"]
                if (variable !in ExerciseGen.factVariables(g, m)) out += KEY_MISMATCH
                if (to !in WhatIf.alternatives(g.require(variable), ex.facts[variable])) out += KEY_MISMATCH
                val before = ev.evaluate(g, m, ex.scope!!, ex.facts)
                val after = ev.evaluate(g, m, ex.scope, ex.facts + (variable to to))
                verifyVerdict(before, m, ex.scope, ex.facts, out)
                verifyVerdict(after, m, ex.scope, ex.facts + (variable to to), out)
                when {
                    !before.known || !after.known -> out += UNKNOWN_VERDICT
                    before.hukm == after.hukm -> out += NO_FLIP
                    refs != setOf(after.hukm) -> out += KEY_MISMATCH
                }
            }
            Kind.FACTS -> {
                val m = ex.masalaId!!
                if (!TrainingEligibility.factsDomain(g, m)) {
                    out += UNSUPPORTED_FACT_DOMAIN
                    return
                }
                val own = ExerciseGen.factVariables(g, m).toSet()
                val ownFacts = ex.facts.filterKeys { it in own }
                if (ownFacts.keys != own) out += HIDDEN_FACT
                val before = ev.evaluate(g, m, ex.scope!!, ownFacts)
                if (!before.known) out += UNKNOWN_VERDICT
                verifyVerdict(before, m, ex.scope, ownFacts, out)
                // المقحَمةُ من مسائل أخرى لا أثر لها بتعريفها: لو أثّرت لكان السؤال ملتبساً
                val changes = WhatIf.changes(g, ev, m, ex.scope, ownFacts)
                changes.forEach { verifyVerdict(it.after, m, ex.scope, ownFacts + (it.variable to it.to), out) }
                // جواب متعدد كامل يحتاج إثبات التأثير وعدم التأثير؛ المجهول لا يثبت أياً منهما.
                if (changes.any { !it.after.known }) out += UNKNOWN_VERDICT
                val decisive = changes.filter { it.before.known && it.after.known && it.flips }.mapTo(LinkedHashSet()) { it.variable }
                if (refs != decisive || refs.any { it !in own }) out += KEY_MISMATCH
                if (options != ex.facts.keys) out += KEY_NOT_IN_OPTIONS
            }
            Kind.ATTRIBUTION -> {
                val m = ex.masalaId!!
                val hukm = ex.focus["hukm"] as String
                val qs = g.qawlsOf(m)
                val valueVar = ex.focus["value_var"] as? String
                val value = ex.focus["value"] as? String
                if ((valueVar == null) != (value == null)) out += MALFORMED
                val askedValue = if (valueVar != null && value != null) valueVar to value else null
                // P-012: الرمز والقيمة معاً، وخيار القول حين يكثر القائلون داخل المذهب الواحد.
                val perMadhhab = qs.groupingBy { it.str("madhhab") }.eachCount()
                fun option(q: Entity) = q.str("madhhab").takeIf { perMadhhab[it] == 1 } ?: q.str("id")
                val right = qs.filter { ExerciseGen.rulingOf(it) == hukm && ExerciseGen.valueOf(it) == askedValue }
                    .mapTo(HashSet(), ::option)
                if (right.isEmpty() || refs != right) out += KEY_MISMATCH
                if (options != qs.mapTo(HashSet(), ::option)) out += KEY_NOT_IN_OPTIONS
            }
            Kind.ILLA -> {
                val q = g.require(ex.focus["qawl"] as String)
                if (q.str("masala_id") != ex.masalaId || q.str("madhhab") != ex.scope) out += KEY_MISMATCH
                val right = q.strOrNull("rationale_key")
                if (right == null || refs != setOf(right)) out += KEY_MISMATCH
                // مشتِّتٌ هو علّةُ قولٍ آخر بالحكم نفسه في المسألة نفسها على المذهب نفسه: جوابٌ ثانٍ صحيح
                val twins = g.qawlsOf(q.str("masala_id")).filter {
                    it.str("madhhab") == q.str("madhhab") && ExerciseGen.rulingKey(it) == ExerciseGen.rulingKey(q)
                }.mapNotNullTo(HashSet()) { it.strOrNull("rationale_key") }
                if ((options - setOfNotNull(right)).any { it in twins }) out += AMBIGUOUS
            }
            Kind.SHART_MANI_SABAB -> {
                val variable = ex.focus["variable"] as String
                val role = g.require(variable).strOrNull("role")
                if (g.of("Masala").none { variable in it.strs("variables") && TrainingEligibility.masala(g, it.str("id")) })
                    out += INELIGIBLE_MASALA
                if (role !in ROLES || refs != setOf(role)) out += KEY_MISMATCH
                if (options != ROLES) out += KEY_NOT_IN_OPTIONS
            }
            Kind.ISTIDLAL_ORDER -> {
                val chain = (c as Answer.Order).refs
                if (!usableDalil(chain.first())) out += UNAVAILABLE_SOURCE
                if (istidlalOf(chain) == null || g[chain.last()]?.strOrNull("masala_id") != ex.masalaId) out += KEY_MISMATCH
            }
            Kind.SABAB_TYPE -> {
                val sabab = g.require(ex.focus["sabab"] as String)
                val type = sabab.strOrNull("type")
                if (sabab.strOrNull("masala_id") != ex.masalaId) out += KEY_MISMATCH
                if (type !in ExerciseGen.SABAB_TYPES || refs != setOf(type)) out += KEY_MISMATCH
                if (!ExerciseGen.SABAB_TYPES.containsAll(options)) out += KEY_NOT_IN_OPTIONS
            }
            Kind.QAIDA_APPLY -> {
                val qaida = ex.focus["qaida"] as String
                val exceptions = g.require(qaida).strs("exceptions").toSet()
                val applied = appliedOf(qaida).map { it.str("from") }.toSet()
                if ((exceptions + applied).any { !TrainingEligibility.masala(g, it) }) out += INELIGIBLE_MASALA
                // مسألةٌ مستثناةٌ ومطبَّقٌ عليها معاً: الرسم متناقض فلا سؤال
                if ((exceptions intersect applied).isNotEmpty()) out += AMBIGUOUS
                if (refs != exceptions) out += KEY_MISMATCH
                if (options != exceptions + applied) out += KEY_NOT_IN_OPTIONS
            }
            Kind.USUL_TAGGING -> {
                val text = ex.focus["text"] as String
                if (!usableDalil(text)) out += UNAVAILABLE_SOURCE
                val linked = g.of("Istidlal").filter { it.str("dalil_id") == text && Trust.usable(g, it) }
                    .mapNotNull { g[it.str("qawl_id")]?.takeIf { q -> Trust.usable(g, q) }?.strOrNull("masala_id") }
                if (linked.none { TrainingEligibility.masala(g, it) }) out += INELIGIBLE_MASALA
                val tags = usulClaimsOf(text).mapTo(HashSet()) { it.str("statement") }
                if (tags.size > 1) out += AMBIGUOUS
                if (tags.size != 1 || refs != tags) out += KEY_MISMATCH
                if (!ExerciseGen.USUL_TAGS.containsAll(options)) out += KEY_NOT_IN_OPTIONS
            }
            Kind.STEPWISE -> {
                // المصحّح يقارن الخطوات بالمفتاح نفسه؛ لا شاهد مستقل هنا. يتولى مدقّق الإضافة حسابها.
                out += UNSUPPORTED_KIND
            }
        }
    }

    /** رتبة القول لا تصحّح حكماً مناقضاً له أو شرطاً مجهولاً، ولو أعاده مقيّم الإضافة بثقة. */
    private fun verifyVerdict(v: Verdict, masalaId: String, scope: String, facts: Facts, out: MutableSet<String>) {
        if (!v.known) return
        val id = v.qawlId
        val q = id?.let(g::get)
        val ruling = q?.get("ruling") as? Map<*, *>
        val condition = ruling?.get("conditions")
        val matches = id != null && q != null && g.entityType(id) == "Qawl" &&
            q.strOrNull("masala_id") == masalaId && q.strOrNull("madhhab") == scope.substringBefore('.') &&
            ruling?.get("hukm") == v.hukm && condition != null &&
            runCatching { Expr.from(condition).eval(facts) == Tri.TRUE }.getOrDefault(false)
        if (!matches) out += VERDICT_MISMATCH
    }

    // ── ٣) المصحِّح يقبل المفتاح نفسه (فلا تمرينَ لا يُنال جوابُه الصحيح) ──
    private fun graderAgrees(ex: Exercise, out: MutableSet<String>) {
        val g = grader.grade(ex, ex.correct)
        if (!g.correct || g.score != 1.0 || g.errors.isNotEmpty()) out += GRADER_REJECTS_KEY
    }

    // ── ٤) رتبة مصادر المفتاح: لا يدخل التدريبَ ما دون R2 ──
    private fun trust(ex: Exercise, out: MutableSet<String>) {
        val sources = sourcesOf(ex) ?: return
        if (sources.isEmpty() || sources.any { it == null || !Trust.usable(g, it) || Trust.of(g, it) < minTrust }) out += LOW_TRUST
    }

    /** الكيانات التي يقوم عليها مفتاح الجواب؛ قالب الخطوات مرفوض قبل بلوغ هذا المسار. */
    fun sourcesOf(ex: Exercise): List<Entity?>? = when (ex.kind) {
        Kind.HUKM_ON_MATN -> listOf(ev.evaluate(g, ex.masalaId!!, ex.scope!!, ex.facts).qawlId?.let { g[it] })
        Kind.WHAT_IF -> {
            val variable = ex.focus["variable"] as String
            listOf(ex.facts, ex.facts + (variable to ex.focus["to"]))
                .map { f -> ev.evaluate(g, ex.masalaId!!, ex.scope!!, f).qawlId?.let { g[it] } }
        }
        Kind.FACTS -> {
            val m = ex.masalaId!!
            val scope = ex.scope!!
            val ownFacts = ex.facts.filterKeys { it in ExerciseGen.factVariables(g, m) }
            val verdicts = listOf(ev.evaluate(g, m, scope, ownFacts)) + WhatIf.changes(g, ev, m, scope, ownFacts).map { it.after }
            (g.table(m, scope)?.rows?.map { g[it.qawlId] } ?: listOf(null)) + verdicts.map { it.qawlId?.let(g::get) }
        }
        Kind.ATTRIBUTION -> g.qawlsOf(ex.masalaId!!)
        Kind.ILLA -> listOf(g[ex.focus["qawl"] as String])
        Kind.SHART_MANI_SABAB -> listOf(g[ex.focus["variable"] as String])
        Kind.ISTIDLAL_ORDER -> {
            val chain = (ex.correct as Answer.Order).refs
            listOf(istidlalOf(chain), g[chain.last()])
        }
        Kind.SABAB_TYPE -> listOf(g[ex.focus["sabab"] as String])
        Kind.QAIDA_APPLY -> (ex.focus["qaida"] as String).let { q -> listOf(g[q]) + appliedOf(q) }
        Kind.USUL_TAGGING -> usulClaimsOf(ex.focus["text"] as String)
        Kind.STEPWISE -> null
    }

    private fun istidlalOf(chain: List<String>): Entity? = g.of("Istidlal").firstOrNull {
        listOf(it.str("dalil_id"), it.str("wajh_key"), it.str("qawl_id")) == chain
    }

    /** وجود الدليل ونوعه مستقلان عن رتبة دعوى الوسم أو الاستدلال؛ Dalil نفسه لا يحمل trust. */
    private fun usableDalil(id: String): Boolean = g.entityType(id) == "Dalil" && g[id]?.let { Trust.usable(g, it) } == true

    /** لا يحوّل الجدول الافتراضي نصاً في موضع bool أو قيمةً خارج enum إلى حكم معلوم. */
    private fun validFact(id: String, value: Any?): Boolean {
        val variable = g[id] ?: return false
        if (g.entityType(id) != "Variable") return false
        return when (variable.strOrNull("type")) {
            "bool" -> value is Boolean
            "enum" -> value is String && value in variable.strs("values")
            "int" -> when (value) {
                is Byte, is Short, is Int, is Long -> true
                is Float, is Double -> (value as Number).toDouble().let {
                    it.isFinite() && it == kotlin.math.floor(it) && it >= Long.MIN_VALUE.toDouble() && it < Long.MAX_VALUE.toDouble()
                }
                else -> false
            }
            "ratio" -> value is Number && value.toDouble().isFinite()
            "set" -> value is Collection<*> && value.all { it is String && it in variable.strs("values") } && value.size == value.toSet().size
            else -> false
        }
    }

    private fun appliedOf(qaida: String) = g.of("Edge").filter { it.str("to") == qaida && it.str("type") == "applies_qaida" }

    private fun usulClaimsOf(subject: String) = g.of("Claim").filter {
        it.strOrNull("kind") == "asl_link" && it.strOrNull("subject_ref") == subject && it.strOrNull("status") != "retired"
    }

    companion object {
        val ROLES = setOf("shart", "mani", "sabab")
        const val MALFORMED = "reject:malformed"
        const val DUPLICATE_OPTION = "reject:duplicate_option"
        const val TOO_FEW_OPTIONS = "reject:too_few_options"
        const val EMPTY_KEY = "reject:empty_key"
        const val KEY_NOT_IN_OPTIONS = "reject:key_not_in_options"
        const val SINGLE_WITH_MANY = "reject:single_with_many"
        const val TRIVIAL = "reject:trivial"
        const val HIDDEN_FACT = "reject:hidden_fact"
        const val UNKNOWN_VERDICT = "reject:unknown_verdict"
        const val VERDICT_MISMATCH = "reject:verdict_mismatch"
        const val KEY_MISMATCH = "reject:key_mismatch"
        const val NO_FLIP = "reject:no_flip"
        const val AMBIGUOUS = "reject:ambiguous"
        const val GRADER_REJECTS_KEY = "reject:grader_rejects_key"
        const val LOW_TRUST = "reject:low_trust"
        const val INELIGIBLE_MASALA = "reject:ineligible_masala"
        const val INCOMPLETE_RULING = "reject:incomplete_ruling"
        const val UNSUPPORTED_KIND = "reject:unsupported_kind"
        const val ANSWER_AS_FACT = "reject:answer_as_fact"
        const val UNSUPPORTED_FACT_DOMAIN = "reject:unsupported_fact_domain"
        const val INVALID_FACT = "reject:invalid_fact"
        const val UNAVAILABLE_SOURCE = "reject:unavailable_source"
    }
}

