package app.fiqhlab.engine

/** نتيجة التصحيح المهيكل: حتمية، والمدخل نفسه يعطي الحكم نفسه دائماً (M4.4). */
data class Grade(val correct: Boolean, val score: Double, val errors: List<String>)

/**
 * المصحِّح وكاشف أنماط الخطأ العامة (M4.4–M4.5). معرّفات الأخطاء `err:*` تطابق ErrorType في الرسم؛
 * وتضيف الحزمة أنماطها بخطوات حلّالها (`err:step:<code>`).
 */
class Grader(private val g: Graph, private val ev: Evaluators) {
    fun grade(ex: Exercise, answer: Answer): Grade = when (val right = ex.correct) {
        is Answer.Choice -> choice(ex, right.refs, (answer as Answer.Choice).refs)
        is Answer.Order -> order(right.refs, (answer as Answer.Order).refs)
        is Answer.Steps -> steps(right.steps, (answer as Answer.Steps).steps)
    }

    private fun choice(ex: Exercise, right: Set<String>, given: Set<String>): Grade {
        if (given == right) return Grade(true, 1.0, emptyList())
        val union = (right + given).size
        val score = if (ex.multi && union > 0) (right intersect given).size.toDouble() / union else 0.0
        return Grade(false, score, diagnose(ex, right, given))
    }

    private fun diagnose(ex: Exercise, right: Set<String>, given: Set<String>): List<String> = when (ex.kind) {
        Kind.FACTS -> buildList {
            if ((right - given).isNotEmpty()) add(MISSED_FACT)
            if ((given - right).isNotEmpty()) add(EXTRA_FACT)
        }
        Kind.SHART_MANI_SABAB -> listOf(if (setOf("shart", "mani") == right + given) SHART_MANI else WRONG_ROLE)
        Kind.HUKM_ON_MATN -> {
            // حكمٌ صحيح في نطاق آخر = خلط بين مذهبين أو روايتين
            val elsewhere = g.tables(ex.masalaId!!).filter { it.scope != ex.scope }
                .map { TableEvaluator.evaluate(it, ex.facts).hukm }
            if (given.any { it in elsewhere }) listOf(MIXED_SCOPES) else listOf(WRONG_HUKM)
        }
        Kind.ILLA -> listOf(WRONG_ILLA)
        Kind.WHAT_IF -> listOf(if (ev.evaluate(g, ex.masalaId!!, ex.scope!!, ex.facts).hukm in given) IGNORED_CHANGE else WRONG_HUKM)
        Kind.SABAB_TYPE -> listOf(WRONG_SABAB)
        Kind.ATTRIBUTION -> listOf(WRONG_MADHHAB)
        Kind.QAIDA_APPLY -> buildList {
            if ((right - given).isNotEmpty()) add(QAIDA_OVERGENERALIZED)
            if ((given - right).isNotEmpty()) add(QAIDA_FALSE_EXCEPTION)
        }
        Kind.USUL_TAGGING -> listOf(WRONG_USUL_TAG)
        Kind.ISTIDLAL_ORDER, Kind.STEPWISE -> emptyList()
    }

    private fun order(right: List<String>, given: List<String>): Grade {
        val hits = right.indices.count { given.getOrNull(it) == right[it] }
        val ok = hits == right.size && given.size == right.size
        return Grade(ok, hits.toDouble() / right.size, if (ok) emptyList() else listOf(WRONG_ORDER))
    }

    private fun steps(right: List<Step>, given: List<Step>): Grade {
        val firstWrong = right.indices.firstOrNull { i -> given.getOrNull(i)?.let { same(it.value, right[i].value) } != true }
        if (firstWrong == null && given.size == right.size) return Grade(true, 1.0, emptyList())
        val at = firstWrong ?: right.size
        return Grade(false, at.toDouble() / right.size, listOfNotNull(firstWrong?.let { "err:step:${right[it].code}" }))
    }

    private fun same(a: Any?, b: Any?) = if (a is Number && b is Number) a.toDouble() == b.toDouble() else a == b

    companion object {
        const val MISSED_FACT = "err:missed_fact"
        const val EXTRA_FACT = "err:extra_fact"
        const val SHART_MANI = "err:shart_mani_confusion"
        const val WRONG_ROLE = "err:wrong_role"
        const val WRONG_HUKM = "err:wrong_hukm"
        const val MIXED_SCOPES = "err:mixed_scopes"
        const val WRONG_ILLA = "err:right_hukm_wrong_illa"
        const val IGNORED_CHANGE = "err:ignored_change"
        const val WRONG_SABAB = "err:wrong_sabab"
        const val WRONG_MADHHAB = "err:wrong_madhhab"
        const val QAIDA_OVERGENERALIZED = "err:qaida_overgeneralized"
        const val QAIDA_FALSE_EXCEPTION = "err:qaida_false_exception"
        const val WRONG_USUL_TAG = "err:wrong_usul_tag"
        const val WRONG_ORDER = "err:wrong_order"
    }
}
