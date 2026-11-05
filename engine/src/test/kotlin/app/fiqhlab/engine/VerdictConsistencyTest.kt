package app.fiqhlab.engine

import org.junit.Assert.*
import org.junit.Test

/** المقيّم مصدر حساب لا شهادة على القول؛ هذه النقائض تختبرهما مستقلّين. */
class VerdictConsistencyTest {
    private val m = "masala:safe"
    private val yes = mapOf("var" to "var:a", "op" to "eq", "value" to true)
    private val no = mapOf("var" to "var:a", "op" to "eq", "value" to false)
    private val ev = Evaluators()

    private fun graph(scope: String = "hanafi", change: (Map<String, Any?>) -> Map<String, Any?>? = { it }): Graph {
        val entities = listOf(
            mapOf("entity" to "Bab", "id" to "bab:safe"),
            mapOf("entity" to "Masala", "id" to m, "bab_id" to "bab:safe", "variables" to listOf("var:a")),
            mapOf("entity" to "Variable", "id" to "var:a", "type" to "bool", "role" to "shart"),
            mapOf("entity" to "Variable", "id" to "var:noise", "type" to "bool", "role" to "shart"),
            mapOf("entity" to "Qawl", "id" to "q:a", "masala_id" to m, "madhhab" to "hanafi", "trust" to "R2",
                "ruling" to mapOf("hukm" to "WAJIB", "conditions" to yes)),
            mapOf("entity" to "Qawl", "id" to "q:b", "masala_id" to m, "madhhab" to "hanafi", "trust" to "R2",
                "ruling" to mapOf("hukm" to "JAIZ", "conditions" to no)),
            mapOf("entity" to "DecisionTable", "masala_id" to m, "source_scope" to scope, "rows" to listOf(
                mapOf("when" to yes, "then" to "WAJIB", "qawl_id" to "q:a"),
                mapOf("when" to no, "then" to "JAIZ", "qawl_id" to "q:b"))),
        )
        return Graph.fromJsonl(entities.mapNotNull(change).joinToString("\n", transform = Json::write))
    }

    private fun exercises(scope: String = "hanafi"): List<Exercise> = listOf(
        Exercise(Kind.HUKM_ON_MATN, "simple", m, scope, mapOf("var:a" to true), emptyMap(),
            listOf(Option("WAJIB"), Option("JAIZ")), Answer.Choice(setOf("WAJIB")), skill = SkillId.of(Kind.HUKM_ON_MATN, m)),
        Exercise(Kind.WHAT_IF, "advanced", m, scope, mapOf("var:a" to true), mapOf("variable" to "var:a", "to" to false),
            listOf(Option("WAJIB"), Option("JAIZ")), Answer.Choice(setOf("JAIZ")), skill = SkillId.of(Kind.WHAT_IF, m)),
        Exercise(Kind.FACTS, "student", m, scope, mapOf("var:a" to true, "var:noise" to true), emptyMap(),
            listOf(Option("var:a"), Option("var:noise")), Answer.Choice(setOf("var:a")), multi = true, skill = SkillId.of(Kind.FACTS, m)),
    )

    private fun rejected(g: Graph, selected: List<Exercise> = exercises(), evaluators: Evaluators = ev) {
        selected.forEach { ex ->
            val v = ExerciseVerifier(g, evaluators).verify(ex)
            assertTrue("${ex.kind}: $v", ExerciseVerifier.VERDICT_MISMATCH in v.reasons)
        }
    }

    @Test fun `قول صحيح بشرطه يقبل في القوالب الثلاثة والنطاق المرقم`() {
        for (scope in listOf("hanafi", "hanafi.2")) {
            val g = graph(scope)
            exercises(scope).forEach { ex -> assertTrue(ExerciseVerifier(g, ev).verify(ex).toString(), ExerciseVerifier(g, ev).verify(ex).ok) }
        }
    }

    @Test fun `مقيّم يربط حكما بقول مخالف يرفض ولو كانت رتبته R2`() {
        rejected(graph { if (it["id"] == "q:a") it + ("ruling" to mapOf("hukm" to "HARAM", "conditions" to yes)) else it })
    }

    @Test fun `قول لمسألة أخرى أو مذهب آخر أو نوع كيان آخر يرفض`() {
        for ((field, value) in listOf("masala_id" to "masala:foreign", "madhhab" to "shafii", "entity" to "Sabab")) {
            rejected(graph { if (it["id"] == "q:a") it + (field to value) else it })
        }
        rejected(graph { if (it["id"] == "q:a") null else it })
    }

    @Test fun `الشرط المفقود والفارغ والتالف لا يعني شرطا صادقا`() {
        for (ruling in listOf(
            mapOf("hukm" to "WAJIB"),
            mapOf("hukm" to "WAJIB", "conditions" to null),
            mapOf("hukm" to "WAJIB", "conditions" to "true"),
            mapOf("hukm" to "WAJIB", "conditions" to emptyMap<String, Any?>()),
        )) rejected(graph { if (it["id"] == "q:a") it + ("ruling" to ruling) else it })
    }

    @Test fun `شرط القول الكاذب أو المجهول يرفض وإن صدق صف الجدول`() {
        for (condition in listOf(no, mapOf("var" to "var:missing", "op" to "eq", "value" to true))) {
            rejected(graph { if (it["id"] == "q:a") it + ("ruling" to mapOf("hukm" to "WAJIB", "conditions" to condition)) else it })
        }
    }

    @Test fun `التحقق يشمل الحكم بعد التغيير وليس حكم البداية وحده`() {
        val selected = exercises().filter { it.kind != Kind.HUKM_ON_MATN }
        for (ruling in listOf(
            mapOf("hukm" to "HARAM", "conditions" to no),
            mapOf("hukm" to "JAIZ", "conditions" to yes),
            mapOf("hukm" to "JAIZ"),
            mapOf("hukm" to "JAIZ", "conditions" to null),
        )) rejected(graph { if (it["id"] == "q:b") it + ("ruling" to ruling) else it }, selected)
    }

    @Test fun `الإضافة الحسابية لا تتجاوز حارس القول`() {
        val plugin = object : Evaluator {
            override fun evaluate(graph: Graph, masalaId: String, scope: String, facts: Facts) =
                if (facts["var:a"] == true) Verdict("WAJIB", "q:b") else Verdict("JAIZ", "q:a")
        }
        rejected(graph(), evaluators = Evaluators(mapOf("bab:safe" to plugin)))
    }

    @Test fun `حكم إضافة بلا معرف قول ليس جوابا موثقا`() {
        val plugin = object : Evaluator {
            override fun evaluate(graph: Graph, masalaId: String, scope: String, facts: Facts) =
                Verdict(if (facts["var:a"] == true) "WAJIB" else "JAIZ")
        }
        rejected(graph(), evaluators = Evaluators(mapOf("bab:safe" to plugin)))
    }
}
