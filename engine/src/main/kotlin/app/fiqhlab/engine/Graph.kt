package app.fiqhlab.engine

/** كيان من الرسم كما صُرِّف (JSON مفكوك). المحرك لا يعرف باباً بعينه (INV-05). */
typealias Entity = Map<String, Any?>

@Suppress("UNCHECKED_CAST")
fun Entity.str(k: String): String = this[k] as String

fun Entity.strOrNull(k: String): String? = this[k] as? String

@Suppress("UNCHECKED_CAST")
fun Entity.strs(k: String): List<String> = (this[k] as? List<String>) ?: emptyList()

/**
 * الرسم المعرفي في الذاكرة: كيانات بأنواعها. يُملأ من الحزمة (SQLite في التطبيق) أو من JSONL (الاختبارات).
 * مفتاح DecisionTable وEdge مشتق كما في المصنع (claims.key_of).
 */
class Graph(private val byId: Map<String, Entity>, private val typeOf: Map<String, String>) {
    operator fun get(id: String): Entity? = byId[id]

    fun require(id: String): Entity = byId[id] ?: throw NoSuchElementException("غير موجود في الرسم: $id")

    fun of(type: String): List<Entity> = typeOf.filterValues { it == type }.keys.map { byId.getValue(it) }

    fun tables(masalaId: String): List<DecisionTable> =
        of("DecisionTable").filter { it.str("masala_id") == masalaId }.map(DecisionTable::from)

    fun table(masalaId: String, scope: String): DecisionTable? =
        tables(masalaId).firstOrNull { it.scope == scope }

    fun qawlsOf(masalaId: String): List<Entity> = of("Qawl").filter { it.str("masala_id") == masalaId }

    companion object {
        fun keyOf(type: String, e: Entity): String = when (type) {
            "DecisionTable" -> "table:${e.str("masala_id")}@${e.str("source_scope")}"
            "Edge" -> "edge:${e.str("from")}>${e.str("type")}>${e.str("to")}"
            else -> e.str("id")
        }

        /** سطر لكل كيان، وفيه "entity": نوعه (صيغة claims/ في المصنع). */
        @Suppress("UNCHECKED_CAST")
        fun fromJsonl(text: String): Graph {
            val byId = LinkedHashMap<String, Entity>()
            val types = LinkedHashMap<String, String>()
            for (line in text.lineSequence()) {
                if (line.isBlank()) continue
                val m = (Json.parse(line) as Map<String, Any?>).toMutableMap()
                val type = m.remove("entity") as String
                val k = keyOf(type, m)
                byId[k] = m
                types[k] = type
            }
            return Graph(byId, types)
        }
    }
}
