package app.fiqhlab.engine

/**
 * شجرةُ التصفّح بالكتاب والباب (M6 · §٣-ز): تُشتقّ **حتميّاً** من مواضع المصادر لا من قائمةٍ مكتوبة.
 *
 * كلُّ `Bab` في الرسم جذرٌ (وهو ما يحمله كلُّ حزمةٍ من `claims/common`)، وتحته عُقدٌ من مقاطع `Locus.path`
 * («كتاب الوضوء» ← «باب …») إلى عمقٍ محدود، وفي كلّ عقدةٍ المسائلُ التي حُكيت أقوالُها في موضعٍ بهذا المسار.
 * والمسألةُ تُدرج تحت **كلّ** بابٍ حُكيت فيه (المسألةُ الواحدة قد يذكرها كتابٌ في «الحجب» وآخر في «ميراث
 * الجدّ»)، فلا يُخفى موضعٌ ولا يُختار أحدُهما ترجيحاً (INV-03). وما لا موضعَ له بعدُ يبقى في جذر بابه مسمًّى
 * بأنّه بلا موضع، لا يُخترع له مسار (INV-06).
 *
 * ⛔ INV-05: لا اسمَ بابٍ ولا كتابٍ هنا؛ الحقولُ العامّةُ وحدها (`bab_id` · `masala_id` · `claims` · `locus_ids` ·
 * `path` · `source_id`)، والترتيبُ ترتيبُ الرسم (وهو حتميٌّ بعد الدمج، `Graph.merge`) ثمّ ترتيبُ أوّل ظهور.
 * ⛔ INV-11: المقاطعُ هنا نصُّ المصدر الخام؛ تهذيبُه للعرض (`displaySegment`) في الواجهة لا هنا.
 */
class BrowseTree private constructor(
    private val roots: Map<String, Node>,
    private val places: Map<String, List<List<String>>>,
) {
    /**
     * عقدةٌ في الشجرة: `segment` مقطعُ المسار الخام (و`null` للجذر)، و`children` العُقدُ الأعمق بترتيب أوّل ظهور،
     * و`masalaIds` المسائلُ الواقعةُ في هذه العقدة نفسها (لا في أبنائها)، و`sourceIds` المصادرُ التي وردت
     * مواضعُها في العقدة أو تحتها بترتيب أوّل ظهور. و`count` عددُ المسائل المختلفة في العقدة وما تحتها.
     */
    data class Node(
        val segment: String?,
        val children: List<Node>,
        val masalaIds: List<String>,
        val sourceIds: List<String>,
    ) {
        val count: Int by lazy { allMasail().size }

        /** كلُّ مسائل العقدة وما تحتها، مرّةً واحدةً لكلٍّ، بترتيب أوّل ظهور. */
        fun allMasail(): List<String> = (masalaIds + children.flatMap { it.allMasail() }).distinct()
    }

    /** معرّفاتُ الجذور (الأبواب) بترتيب الرسم. */
    val babIds: List<String> get() = roots.keys.toList()

    /** جذرُ بابٍ، أو `null` إن لم يكن البابُ في الرسم. */
    fun root(babId: String): Node? = roots[babId]

    /** العقدةُ عند مسارٍ تحت بابٍ (`[]` الجذر)، أو `null` إن لم يُشتقّ هذا المسارُ من المواضع. */
    fun node(babId: String, path: List<String>): Node? =
        path.fold(roots[babId]) { n, seg -> n?.children?.firstOrNull { it.segment == seg } }

    /**
     * مساراتُ مسألةٍ (مبتورةً إلى عمق الشجرة) مرتّبةً: الأكثرُ مواضعَ أوّلاً ثمّ الأسبقُ ظهوراً، فأوّلُها
     * «الموضعُ الرئيس» الذي تُعرض به المسألةُ في نتائج البحث. فارغةٌ لمسألةٍ بلا موضع.
     */
    fun pathsOf(masalaId: String): List<List<String>> = places[masalaId] ?: emptyList()

    companion object {
        /** العمقُ الافتراضيّ: الكتابُ ثمّ الباب. */
        const val DEPTH = 2

        /** يبني الشجرةَ من الرسم كلِّه (كلُّ الحزم المدموجة) إلى عمق `depth` من مقاطع المسار. */
        fun build(graph: Graph, depth: Int = DEPTH): BrowseTree {
            require(depth >= 1) { "عمقُ الشجرة واحدٌ فأكثر" }
            val builders = LinkedHashMap<String, MutableNode>()
            for (bab in graph.of("Bab")) builders[bab.str("id")] = MutableNode(null)
            val places = LinkedHashMap<String, List<List<String>>>()
            for (m in graph.of("Masala")) {
                val id = m.str("id")
                val root = builders.getOrPut(m.str("bab_id")) { MutableNode(null) }
                // المواضعُ بترتيب أوّل ظهور، وعددُ مواضع كلِّ مسارٍ مبتور، ومصادرُ كلِّ مسار
                val hits = LinkedHashMap<List<String>, Int>()
                val sources = LinkedHashMap<List<String>, LinkedHashSet<String>>()
                for (l in lociOf(graph, m)) {
                    val path = l.strs("path").take(depth)
                    if (path.isEmpty()) continue
                    hits[path] = (hits[path] ?: 0) + 1
                    l.strOrNull("source_id")?.let { sources.getOrPut(path) { LinkedHashSet() }.add(it) }
                }
                if (hits.isEmpty()) {
                    root.masail += id
                    places[id] = emptyList()
                    continue
                }
                // الموضعُ الرئيس: الأكثرُ مواضعَ أوّلاً، وعند التساوي الأسبقُ ظهوراً (ترتيبُ الخريطة ثابت)
                places[id] = hits.entries.withIndex().sortedWith(compareBy({ -it.value.value }, { it.index })).map { it.value.key }
                // والعُقدُ تُنشأ بترتيب أوّل ظهورِ المواضع، فتبقى الشجرةُ على ترتيب الكتب لا على كثرة الشواهد
                for (path in hits.keys) {
                    var node = root
                    for (seg in path) node = node.children.getOrPut(seg) { MutableNode(seg) }
                    node.masail += id
                    node.sources += sources[path].orEmpty()   // وتصعد إلى الآباء عند التجميد
                }
            }
            return BrowseTree(builders.mapValues { it.value.freeze() }, places)
        }

        /**
         * مواضعُ المسألة: مواضعُ دعاوى أقوالها (نسبةُ القول إلى قائله في كتابٍ وبابٍ وصفحة)، ومواضعُها المباشرةُ إن
         * حملت `locus_ids`. وكلُّ مرجعٍ غائبٍ من الرسم يُهمَل بلا اختراع (INV-06).
         */
        private fun lociOf(graph: Graph, m: Entity): List<Entity> {
            val direct = m.strs("locus_ids")
            val viaQawls = graph.qawlsOf(m.str("id")).flatMap { q -> q.strs("claims") }
                .mapNotNull { graph[it] }.flatMap { it.strs("locus_ids") }
            return (direct + viaQawls).filter { graph.entityType(it) == "Locus" }.mapNotNull { graph[it] }
        }
    }

    private class MutableNode(val segment: String?) {
        val children = LinkedHashMap<String, MutableNode>()
        val masail = ArrayList<String>()
        val sources = LinkedHashSet<String>()

        fun freeze(): Node {
            val kids = children.values.map { it.freeze() }
            // مصادرُ العقدة: ما ورد فيها وما ورد في أبنائها، بترتيب أوّل ظهور
            return Node(segment, kids, masail.distinct(), (sources + kids.flatMap { it.sourceIds }).distinct())
        }
    }
}
