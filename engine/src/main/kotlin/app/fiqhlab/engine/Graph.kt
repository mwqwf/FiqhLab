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

    /** نوع الكيان كما صُرِّف (`Masala`، `Qawl`، `Claim`، `Locus`…)، أو `null` إن لم يكن في الرسم. */
    fun entityType(id: String): String? = typeOf[id]

    // فهارس تُبنى مرّة عند التحميل: `of` كانت تمسح كل الكيانات في كل نداء، وهي تُنادى في حلقات (M6.8)
    private val byType: Map<String, List<Entity>> =
        typeOf.entries.groupBy({ it.value }, { byId.getValue(it.key) })
    private val tablesOf: Map<String, List<DecisionTable>> =
        (byType["DecisionTable"] ?: emptyList()).map(DecisionTable::from).groupBy { it.masalaId }
    private val qawlsByMasala: Map<String, List<Entity>> =
        (byType["Qawl"] ?: emptyList()).groupBy { it.str("masala_id") }

    fun of(type: String): List<Entity> = byType[type] ?: emptyList()

    fun tables(masalaId: String): List<DecisionTable> = tablesOf[masalaId] ?: emptyList()

    fun table(masalaId: String, scope: String): DecisionTable? =
        tables(masalaId).firstOrNull { it.scope == scope }

    fun qawlsOf(masalaId: String): List<Entity> = qawlsByMasala[masalaId] ?: emptyList()

    /**
     * معرّفاتُ المتغيّرات التي هي وقائع (لا متغيّرُ الجواب `jawab`، P-012) بترتيب الرسم — يُبنى مرّةً عند أوّل طلب.
     * كان تمرينُ «الوقائع المؤثّرة» يمسح كلَّ متغيّرات الرسم ويقرأ دورَ كلٍّ منها في كلّ نداء ليختار وقائعَ
     * مقحمة، فكان وحده ثلاثةَ أرباع زمن بناء الجلسة على الحزمة الكبيرة (D-236). والترتيبُ نفسُه محفوظ،
     * فالبذرةُ نفسُها تعطي التمرينَ نفسَه.
     */
    val factVariableIds: List<String> by lazy {
        of("Variable").filter { it.strOrNull("role") != ExerciseGen.JAWAB }.map { it.str("id") }
    }

    private val similarByMasala: Map<String, List<Entity>> =
        (byType["Edge"] ?: emptyList()).filter { it.str("type") == "similar_to" }.groupBy { it.str("from") }

    /**
     * «مسائل مشابهة» لهذه المسألة (M5.9 · D-051 §٢): حوافُّ `similar_to` صادرةً عنها.
     * ⛔ وهي **محسوبةٌ عندنا لا محكيّةٌ عن كتاب**، فتُعرض بوجه الشبه (`why`) ولا تُنسب إلى مصدر،
     * وما لا وجهَ شبهٍ فيه لا يُعرض: قرْنُ مسألتين بلا سببٍ مذكور دعوى بلا بيّنة.
     */
    fun similarTo(masalaId: String): List<Entity> =
        (similarByMasala[masalaId] ?: emptyList()).filter { it.strOrNull("why") != null }

    companion object {
        fun keyOf(type: String, e: Entity): String = when (type) {
            "DecisionTable" -> "table:${e.str("masala_id")}@${e.str("source_scope")}"
            "Edge" -> "edge:${e.str("from")}>${e.str("type")}>${e.str("to")}"
            else -> e.str("id")
        }

        /**
         * رسمٌ واحد من حزمٍ عدّة (D-177): اتّحادُ الكيانات بمعرّفاتها؛ والمشتركُ بين الحزم (المصادرُ
         * والمصطلحاتُ والأبواب من `claims/common`) واحدٌ فيها جميعاً فيُؤخذ من الأولى. والترتيبُ ترتيبُ
         * الحزم ثم ترتيبُ كلٍّ منها، فالرسمُ المدموجُ حتميّ.
         */
        fun merge(graphs: List<Graph>): Graph {
            if (graphs.size == 1) return graphs[0]
            val byId = LinkedHashMap<String, Entity>()
            val types = LinkedHashMap<String, String>()
            for (g in graphs) for ((k, e) in g.byId) if (k !in byId) {
                byId[k] = e
                types[k] = g.typeOf.getValue(k)
            }
            return Graph(byId, types)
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
