package app.fiqhlab.engine

/** منطق ثلاثي القيم للعالم المفتوح (INV-06): ما لم يُعرف لا يُستنتج بالسكوت. */
enum class Tri {
    TRUE, FALSE, UNKNOWN;

    fun not(): Tri = when (this) {
        TRUE -> FALSE
        FALSE -> TRUE
        UNKNOWN -> UNKNOWN
    }

    companion object {
        fun of(b: Boolean) = if (b) TRUE else FALSE
    }
}

/** الوقائع: متغيّر ← قيمة. المتغيّر الغائب مجهول لا منفي. */
typealias Facts = Map<String, Any?>

/**
 * لغة الشروط `Expr` (M1.3) — تطابق `$defs/Expr` في factory/schema/fiqhlab.schema.json.
 * all · any · not · const · {var, op, value} بالعمليات eq ne in lt le gt ge has.
 */
sealed interface Expr {
    fun eval(facts: Facts): Tri

    /** المتغيّرات التي يقرؤها الشرط (لـ«ماذا لو؟» وتشخيص الوقائع المؤثرة). */
    fun vars(): Set<String>

    data class All(val items: List<Expr>) : Expr {
        override fun eval(facts: Facts): Tri {
            var unknown = false
            for (e in items) {
                when (e.eval(facts)) {
                    Tri.FALSE -> return Tri.FALSE
                    Tri.UNKNOWN -> unknown = true
                    Tri.TRUE -> {}
                }
            }
            return if (unknown) Tri.UNKNOWN else Tri.TRUE
        }

        override fun vars() = items.flatMapTo(LinkedHashSet()) { it.vars() }
    }

    data class AnyOf(val items: List<Expr>) : Expr {
        override fun eval(facts: Facts): Tri {
            var unknown = false
            for (e in items) {
                when (e.eval(facts)) {
                    Tri.TRUE -> return Tri.TRUE
                    Tri.UNKNOWN -> unknown = true
                    Tri.FALSE -> {}
                }
            }
            return if (unknown) Tri.UNKNOWN else Tri.FALSE
        }

        override fun vars() = items.flatMapTo(LinkedHashSet()) { it.vars() }
    }

    data class Not(val inner: Expr) : Expr {
        override fun eval(facts: Facts) = inner.eval(facts).not()
        override fun vars() = inner.vars()
    }

    data class Const(val value: Boolean) : Expr {
        override fun eval(facts: Facts) = Tri.of(value)
        override fun vars() = emptySet<String>()
    }

    data class Cmp(val variable: String, val op: String, val value: Any?) : Expr {
        override fun eval(facts: Facts): Tri {
            val v = facts[variable] ?: return Tri.UNKNOWN
            return Tri.of(
                when (op) {
                    "eq" -> same(v, value)
                    "ne" -> !same(v, value)
                    "in" -> (value as List<*>).any { same(v, it) }
                    "has" -> (v as Collection<*>).any { same(it, value) }
                    "lt" -> num(v) < num(value)
                    "le" -> num(v) <= num(value)
                    "gt" -> num(v) > num(value)
                    "ge" -> num(v) >= num(value)
                    else -> throw IllegalArgumentException("عملية غير معروفة: $op")
                },
            )
        }

        override fun vars() = setOf(variable)

        private fun num(x: Any?): Double = (x as Number).toDouble()

        private fun same(a: Any?, b: Any?): Boolean =
            if (a is Number && b is Number) a.toDouble() == b.toDouble() else a == b
    }

    companion object {
        private val OPS = setOf("eq", "ne", "in", "lt", "le", "gt", "ge", "has")

        fun parse(json: String): Expr = from(Json.parse(json))

        @Suppress("UNCHECKED_CAST")
        fun from(node: Any?): Expr {
            val m = node as? Map<String, Any?> ?: throw IllegalArgumentException("Expr: كائن متوقع")
            return when {
                "all" in m -> All((m["all"] as List<Any?>).map(::from))
                "any" in m -> AnyOf((m["any"] as List<Any?>).map(::from))
                "not" in m -> Not(from(m["not"]))
                "const" in m -> Const(m["const"] as Boolean)
                "var" in m -> {
                    val op = m["op"] as String
                    require(op in OPS) { "Expr: عملية غير معروفة $op" }
                    Cmp(m["var"] as String, op, m["value"])
                }
                else -> throw IllegalArgumentException("Expr: صيغة غير معروفة ${m.keys}")
            }
        }
    }
}
