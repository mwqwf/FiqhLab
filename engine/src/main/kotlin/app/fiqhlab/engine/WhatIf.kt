package app.fiqhlab.engine

/** تغيير واقعة واحدة وأثره على الحكم (M4.6). */
data class Change(val variable: String, val from: Any?, val to: Any?, val before: Verdict, val after: Verdict) {
    val flips get() = before.hukm != after.hukm
}

/** مولّد «ماذا لو؟»: يغيّر كل متغيّر تقرؤه المسألة إلى كل بديل ممكن ويحسب الحكم الجديد. */
object WhatIf {
    fun alternatives(variable: Entity, current: Any?): List<Any?> = when (variable.str("type")) {
        "bool" -> listOf(current != true)
        "enum" -> variable.strs("values").filter { it != current }
        "int" -> (current as? Number)?.toLong()?.let { listOf(it + 1, maxOf(0, it - 1)).filter { x -> x != it } } ?: listOf(0L, 1L)
        else -> emptyList()
    }

    fun changes(graph: Graph, ev: Evaluators, masalaId: String, scope: String, facts: Facts): List<Change> {
        val before = ev.evaluate(graph, masalaId, scope, facts)
        // متغيّرُ الجواب (P-012) ليس واقعةً: تغييرُه لا يُسأل عنه «ماذا لو؟»
        return ExerciseGen.factVariables(graph, masalaId).flatMap { vid ->
            alternatives(graph.require(vid), facts[vid]).map { alt ->
                Change(vid, facts[vid], alt, before, ev.evaluate(graph, masalaId, scope, facts + (vid to alt)))
            }
        }
    }

    /** الوقائع المؤثرة: ما لو تغيّر لتغيّر الحكم. أساس قالب «استخراج الوقائع» وكشف الخطأ. */
    fun decisive(graph: Graph, ev: Evaluators, masalaId: String, scope: String, facts: Facts): Set<String> =
        changes(graph, ev, masalaId, scope, facts).filter { it.flips }.mapTo(LinkedHashSet()) { it.variable }
}
