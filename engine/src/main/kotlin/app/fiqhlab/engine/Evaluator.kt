package app.fiqhlab.engine

/** نتيجة التقييم. `hukm` رمز L0؛ و`UNKNOWN` معناه «لم يُنصّ عليه أو نقصت وقائع» (INV-06). */
data class Verdict(
    val hukm: String,
    val qawlId: String? = null,
    /** المتغيّرات التي لو عُرفت لحُسم الحكم (عند UNKNOWN). */
    val missing: Set<String> = emptySet(),
) {
    val known get() = hukm != UNKNOWN

    companion object {
        const val UNKNOWN = "UNKNOWN"
    }
}

data class Row(val `when`: Expr, val then: String, val qawlId: String)

/** جدول قرار مسألة على نطاق مصدر (متن أو مذهب). الصفوف مرتّبة بالأولوية. */
data class DecisionTable(val masalaId: String, val scope: String, val rows: List<Row>) {
    fun vars(): Set<String> = rows.flatMapTo(LinkedHashSet()) { it.`when`.vars() }

    companion object {
        @Suppress("UNCHECKED_CAST")
        fun from(e: Entity) = DecisionTable(
            e.str("masala_id"),
            e.str("source_scope"),
            (e["rows"] as List<Map<String, Any?>>).map {
                Row(Expr.from(it["when"]), it["then"] as String, it["qawl_id"] as String)
            },
        )
    }
}

/** واجهة الإضافات (M4.2): حزمة حسابية تضيف مقيِّمها، وغيرها يكفيها المقيِّم العام. */
interface Evaluator {
    fun evaluate(graph: Graph, masalaId: String, scope: String, facts: Facts): Verdict
}

/** حزمة ذات حلّ بالخطوات (قالب 11). الخطوة رمز وقيمة، ولا نص فيها (INV-11). */
interface StepSolver {
    fun steps(graph: Graph, masalaId: String, facts: Facts): List<Step>
}

data class Step(val code: String, val value: Any?)

/**
 * مقيِّم جداول القرار العام على العالم المفتوح (M4.1).
 * أول صف صادق يحكم، بشرط ألا يسبقه صف مجهول (فالأولوية لا تُتجاوز بالسكوت).
 */
object TableEvaluator : Evaluator {
    override fun evaluate(graph: Graph, masalaId: String, scope: String, facts: Facts): Verdict {
        val table = graph.table(masalaId, scope) ?: return Verdict(Verdict.UNKNOWN)
        return evaluate(table, facts)
    }

    fun evaluate(table: DecisionTable, facts: Facts): Verdict {
        val missing = LinkedHashSet<String>()
        // ⚠️ راية الجهالة مستقلّة عن مجموعة الناقص: واقعةٌ **حاضرةٌ قيمتها `null`** تجعل الصفّ
        // مجهولاً ولا تُضاف إلى `missing`، فكان صفٌّ صادقٌ بعده يتجاوز أولويةَ المجهول (خرق INV-06).
        var sawUnknown = false
        for (row in table.rows) {
            when (row.`when`.eval(facts)) {
                Tri.TRUE -> return if (!sawUnknown) Verdict(row.then, row.qawlId) else Verdict(Verdict.UNKNOWN, missing = missing)
                Tri.UNKNOWN -> {
                    sawUnknown = true
                    row.`when`.vars().filterTo(missing) { facts[it] == null }   // الفارغُ سببُ الجهالة كالغائب
                }
                Tri.FALSE -> {}
            }
        }
        return Verdict(Verdict.UNKNOWN, missing = missing)
    }
}

/** سجلّ المقيِّمات: الإضافة لحزمتها، والعام لغيرها. */
class Evaluators(private val plugins: Map<String, Evaluator> = emptyMap()) {
    fun forBab(babId: String): Evaluator = plugins[babId] ?: TableEvaluator

    fun evaluate(graph: Graph, masalaId: String, scope: String, facts: Facts): Verdict {
        val bab = graph.require(masalaId).str("bab_id")
        return forBab(bab).evaluate(graph, masalaId, scope, facts)
    }
}
