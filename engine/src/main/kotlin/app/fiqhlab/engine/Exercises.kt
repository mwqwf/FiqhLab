package app.fiqhlab.engine

import kotlin.random.Random

/** قوالب التمارين الأحد عشر (ARCHITECTURE) — تطابق `ExerciseTemplate.kind` في المخطط. */
enum class Kind(val code: String, val level: String) {
    FACTS("facts", "student"),
    SHART_MANI_SABAB("shart_mani_sabab", "student"),
    HUKM_ON_MATN("hukm_on_matn", "simple"),
    ILLA("illa", "student"),
    WHAT_IF("what_if", "advanced"),
    ISTIDLAL_ORDER("istidlal_order", "advanced"),
    SABAB_TYPE("sabab_type", "advanced"),
    ATTRIBUTION("attribution", "student"),
    QAIDA_APPLY("qaida_apply", "advanced"),
    USUL_TAGGING("usul_tagging", "advanced"),
    STEPWISE("stepwise", "student"),
}

/** خيار يُعرض بمرجعه (رمز L0 أو معرّف كيان أو مفتاح نص) — الواجهة تترجمه، والمحرك بلا نص (INV-11). */
data class Option(val ref: String)

sealed interface Answer {
    data class Choice(val refs: Set<String>) : Answer
    data class Order(val refs: List<String>) : Answer
    data class Steps(val steps: List<Step>) : Answer
}

data class Exercise(
    val kind: Kind,
    val level: String,
    val masalaId: String?,
    val scope: String?,
    val facts: Facts,
    /** ما يُسأل عنه بالتحديد (متغيّر «ماذا لو؟»، أو الحكم المسؤول عن نسبته…). */
    val focus: Map<String, Any?>,
    val options: List<Option>,
    val correct: Answer,
    val multi: Boolean = false,
    /** المهارة التي يقيسها التمرين (لنموذج المتعلم). */
    val skill: String,
)

/**
 * مولّد التمارين العام (M4.3). لا فرع لباب بعينه: كل قالب يقرأ من الرسم والمقيِّم وحدهما.
 * حتمي بالبذرة: البذرة نفسها تعطي التمرين نفسه.
 */
class ExerciseGen(private val g: Graph, private val ev: Evaluators, seed: Int) {
    private val rnd = Random(seed)

    private fun domain(v: Entity): List<Any?> = when (v.str("type")) {
        "bool" -> listOf(true, false)
        "enum" -> v.strs("values")
        "int" -> listOf(0L, 1L, 2L)
        else -> emptyList()
    }

    /** كل الوقائع الممكنة لمسألة (متغيّراتها قليلة بطبعها)، مرتّبة عشوائياً بالبذرة. */
    private fun scenarios(masalaId: String): Sequence<Facts> {
        val vars = factVariables(g, masalaId)   // متغيّرُ الجواب ليس واقعةً تُفرض (P-012)
        val domains = vars.map { domain(g.require(it)) }
        if (domains.any { it.isEmpty() }) return emptySequence()
        var all: List<Facts> = listOf(emptyMap())
        for ((i, d) in domains.withIndex()) all = all.flatMap { f -> d.map { f + (vars[i] to it) } }
        return all.shuffled(rnd).asSequence()
    }

    /** واقعة محسومة الحكم على هذا النطاق. */
    fun scenario(masalaId: String, scope: String): Facts? =
        scenarios(masalaId).firstOrNull { ev.evaluate(g, masalaId, scope, it).known }

    private fun skill(masalaId: String?, kind: Kind) = "skill:${kind.code}" + (masalaId?.let { "@$it" } ?: "")

    private fun ex(kind: Kind, m: String?, scope: String?, facts: Facts, focus: Map<String, Any?>,
                   options: Collection<String>, correct: Answer, multi: Boolean = false) =
        Exercise(kind, kind.level, m, scope, facts, focus, options.shuffled(rnd).map(::Option), correct, multi, skill(m, kind))

    private fun hukmOptions(masalaId: String, right: String): Set<String> {
        val pool = g.tables(masalaId).flatMap { t -> t.rows.map { it.then } }.toMutableSet()
        pool += right
        for (h in listOf("WAJIB", "HARAM", "JAIZ", "THABIT", "MUNTAFI", "SAHIH", "BATIL")) {
            if (pool.size >= 3) break
            pool += h
        }
        return pool
    }

    // 1. استخراج الوقائع المؤثرة (مع وقائع مقحمة من مسائل أخرى)
    fun facts(masalaId: String, scope: String): Exercise? {
        val f = scenario(masalaId, scope) ?: return null
        val decisive = WhatIf.decisive(g, ev, masalaId, scope, f)
        if (decisive.isEmpty()) return null
        val own = g.require(masalaId).strs("variables").toSet()
        val foreign = g.of("Variable").filter { it.strOrNull("role") != JAWAB }.map { it.str("id") }
            .filter { it !in own }.shuffled(rnd).take(2)
        val shown = f + foreign.associateWith { v -> domain(g.require(v)).firstOrNull() }
        return ex(Kind.FACTS, masalaId, scope, shown, emptyMap(), shown.keys, Answer.Choice(decisive), multi = true)
    }

    // 2. شرط أم مانع أم سبب (من دور المتغيّر المنصوص في الرسم)
    fun shartManiSabab(variableId: String): Exercise? {
        val role = g.require(variableId).strOrNull("role")?.takeIf { it in FACT_ROLES } ?: return null   // لا `jawab`
        return ex(Kind.SHART_MANI_SABAB, null, null, emptyMap(), mapOf("variable" to variableId),
            listOf("shart", "mani", "sabab"), Answer.Choice(setOf(role)))
    }

    // 3. الحكم على متن أو مذهب مسمّى (D-003)
    fun hukmOnMatn(masalaId: String, scope: String): Exercise? {
        val f = scenario(masalaId, scope) ?: return null
        val v = ev.evaluate(g, masalaId, scope, f)
        return ex(Kind.HUKM_ON_MATN, masalaId, scope, f, emptyMap(), hukmOptions(masalaId, v.hukm), Answer.Choice(setOf(v.hukm)))
    }

    // 4. العلّة من بدائل ذات مشتِّتات (علل أقوال أخرى)
    fun illa(qawlId: String): Exercise? {
        val q = g.require(qawlId)
        val right = q.strOrNull("rationale_key") ?: return null
        val distract = g.of("Qawl").mapNotNull { it.strOrNull("rationale_key") }.filter { it != right }.distinct().shuffled(rnd).take(3)
        if (distract.isEmpty()) return null
        return ex(Kind.ILLA, q.str("masala_id"), q.str("madhhab"), emptyMap(), mapOf("qawl" to qawlId),
            distract + right, Answer.Choice(setOf(right)))
    }

    // 5. ماذا لو؟ — تغيير يقلب الحكم، يحسبه المحرك
    fun whatIf(masalaId: String, scope: String): Exercise? {
        // الانقلابُ إلى **مجهول** ليس سؤالاً (INV-06)، فتُجرَّب الوقائع حتى تُوجد واقعةٌ نقيضُها مغطّى
        var found: Pair<Facts, Change>? = null
        for (cand in scenarios(masalaId)) {
            if (!ev.evaluate(g, masalaId, scope, cand).known) continue
            val flip = WhatIf.changes(g, ev, masalaId, scope, cand).filter { it.flips && it.after.known }.shuffledOrNull()
            if (flip != null) {
                found = cand to flip
                break
            }
        }
        val (f, c) = found ?: return null
        return ex(Kind.WHAT_IF, masalaId, scope, f, mapOf("variable" to c.variable, "to" to c.to),
            hukmOptions(masalaId, c.after.hukm) + c.before.hukm, Answer.Choice(setOf(c.after.hukm)))
    }

    // 6. ترتيب سلسلة الاستدلال: الدليل ← وجه الدلالة ← القول
    fun istidlalOrder(istidlalId: String): Exercise {
        val i = g.require(istidlalId)
        val chain = listOf(i.str("dalil_id"), i.str("wajh_key"), i.str("qawl_id"))
        return ex(Kind.ISTIDLAL_ORDER, g.require(i.str("qawl_id")).str("masala_id"), null, emptyMap(), emptyMap(),
            chain, Answer.Order(chain))
    }

    // 7. نوع سبب الخلاف
    fun sababType(sababId: String): Exercise {
        val s = g.require(sababId)
        val right = s.str("type")
        val others = SABAB_TYPES.filter { it != right }.shuffled(rnd).take(3)
        return ex(Kind.SABAB_TYPE, s.str("masala_id"), null, emptyMap(), mapOf("sabab" to sababId),
            others + right, Answer.Choice(setOf(right)))
    }

    // 8. نسبة القول إلى مذهبه: من قال بهذا الحكم؟
    fun attribution(masalaId: String): Exercise? {
        val qs = g.qawlsOf(masalaId)
        // ⛔ بالمفتاح المركّب (الرمز والقيمة، P-012): «واجب: نصيب أربعة» و«واجب: نصيب ذكر» قولان لا قولٌ واحد
        val byHukm = qs.groupBy { rulingKey(it) }
        if (byHukm.size < 2) return null // لا خلاف فلا سؤال نسبة
        val key = byHukm.keys.shuffled(rnd).first()
        val sample = byHukm.getValue(key).first()
        // الخيارُ هو المذهبُ إن انفرد فيه قولٌ واحد، وإلا فالقولُ نفسُه: قائلو `other` (الجمهور، ابن مسعود…)
        // أو روايتا مذهبٍ قد يختلفون، فلو جُمعوا في خيارٍ واحدٍ لصُحّح نسبةُ حكمٍ إلى من قال بنقيضه
        val perMadhhab = qs.groupingBy { it.str("madhhab") }.eachCount()
        fun key(q: Entity) = q.str("madhhab").takeIf { perMadhhab[it] == 1 } ?: q.str("id")
        val focus = mapOf("hukm" to rulingOf(sample)) + (valueOf(sample)?.let { (v, x) -> mapOf("value_var" to v, "value" to x) } ?: emptyMap())
        return ex(Kind.ATTRIBUTION, masalaId, null, emptyMap(), focus,
            qs.map(::key).distinct(), Answer.Choice(byHukm.getValue(key).mapTo(HashSet(), ::key)),
            multi = true)
    }

    // 9. تطبيق القاعدة واستثناؤها: أيّ هذه المسائل مستثناة؟
    fun qaidaApply(qaidaId: String): Exercise? {
        val exceptions = g.require(qaidaId).strs("exceptions").toSet()
        val applied = g.of("Edge").filter { it.str("to") == qaidaId && it.str("type") == "applies_qaida" }.map { it.str("from") }
        if (exceptions.isEmpty() || applied.isEmpty()) return null
        return ex(Kind.QAIDA_APPLY, null, null, emptyMap(), mapOf("qaida" to qaidaId),
            exceptions + applied, Answer.Choice(exceptions), multi = true)
    }

    // 10. وسم النص الأصولي: الوسم دعوى asl_link على الدليل، ونصّها رمز من القائمة
    fun usulTagging(claimId: String): Exercise? {
        val c = g.require(claimId)
        val tag = c.str("statement")
        if (c.str("kind") != "asl_link" || tag !in USUL_TAGS) return null
        return ex(Kind.USUL_TAGGING, null, null, emptyMap(), mapOf("text" to c.str("subject_ref")),
            USUL_TAGS.filter { it != tag }.shuffled(rnd).take(3) + tag, Answer.Choice(setOf(tag)))
    }

    // 11. الحلّ بالخطوات (للحزم ذات الإضافة الحسابية)
    fun stepwise(masalaId: String, solver: StepSolver, facts: Facts): Exercise {
        val steps = solver.steps(g, masalaId, facts)
        return ex(Kind.STEPWISE, masalaId, null, facts, emptyMap(), emptyList(), Answer.Steps(steps))
    }

    private fun <T> List<T>.shuffledOrNull(): T? = if (isEmpty()) null else this[rnd.nextInt(size)]

    companion object {
        val SABAB_TYPES = listOf("thubut_khabar", "umum_khusus", "itlaq_taqyid", "taarud_qiyas_khabar",
            "ishtirak_lafzi", "mafhum", "haqiqa_majaz", "naskh", "taarud_adilla")
        val USUL_TAGS = listOf("amm", "khass", "mutlaq", "muqayyad", "mujmal", "mubayyan", "nass", "zahir", "mafhum")

        @Suppress("UNCHECKED_CAST")
        fun rulingOf(qawl: Entity): String = (qawl["ruling"] as Map<String, Any?>)["hukm"] as String

        /** دورُ متغيّر الجواب (P-012): قيمتُه في `ruling.value` لا في قيد، فليس واقعةً تُفرض ولا تُغيَّر. */
        const val JAWAB = "jawab"
        val FACT_ROLES = setOf("shart", "mani", "sabab")

        /** قيمةُ الجواب (`ruling.value`): (المتغيّر، القيمة)، أو null لقولٍ جوابُه الرمزُ وحده. */
        @Suppress("UNCHECKED_CAST")
        fun valueOf(qawl: Entity): Pair<String, String>? {
            val v = (qawl["ruling"] as? Map<String, Any?>)?.get("value") as? Map<String, Any?> ?: return null
            val variable = v["var"] as? String ?: return null
            return variable to (v["value"]?.toString() ?: return null)
        }

        /**
         * مفتاحُ الحكم المركّب: الرمزُ والقيمة معاً (كـ`claims.ruling_key` في المصنع). به يُقال «اتفاق» أو «خلاف»
         * ويُجمع القائلون — ⛔ لا بالرمز وحده، وإلا صار «واجب: نصيب أربعة» و«واجب: نصيب ذكر» اتفاقاً كاذباً.
         */
        fun rulingKey(qawl: Entity): String = rulingOf(qawl) + (valueOf(qawl)?.let { (v, x) -> "=$v:$x" } ?: "")

        /** متغيّراتُ المسألة التي هي **وقائع** (بلا متغيّر الجواب): منها تُبنى الوقائعُ و«ماذا لو؟». */
        fun factVariables(g: Graph, masalaId: String): List<String> =
            g.require(masalaId).strs("variables").filter { g[it]?.strOrNull("role") != JAWAB }
    }
}
