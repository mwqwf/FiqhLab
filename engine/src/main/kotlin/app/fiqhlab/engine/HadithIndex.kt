package app.fiqhlab.engine

/**
 * MH.5 (D-284): الفهرسُ العكسيّ «من الحديث إلى مسائله» — جدولُ `<pack>/hadith_index.jsonl` الذي يكتبه
 * `pack build` بجانب الرسم (بصمتُه `hadith_index` في البيان). كلُّ صفٍّ متنٌ واحدٌ جمعه المصنعُ بمطابقةٍ مطبَّعةٍ
 * تامّة لا بنموذج، وأعضاؤه مواضعُه عبر الحزم: (الحزمة، الدليل، القول، المسألة).
 *
 * ⛔ لا يُعرض عضوٌ ليس في الرسم المدمج: مسألةٌ محجوبةٌ أو حزمةٌ غيرُ محمّلة لا تظهر رابطاً إلى فراغ.
 * والفهرسُ حكايةُ مواضع لا حكمٌ على الحديث (INV-06).
 */
class HadithIndex private constructor(private val byDalil: Map<String, List<Member>>) {
    data class Member(val pack: String, val dalilId: String, val qawlId: String, val masalaId: String)

    /** مسائلُ أخرى ساق فيها المؤلفون متنَ [dalilId]: غيرُ [masalaId]، وكلُّ عضوٍ بمسألته وقوله ودليله في الرسم، بلا تكرار. */
    fun otherMasail(g: Graph, dalilId: String, masalaId: String): List<String> =
        byDalil[dalilId].orEmpty()
            .filter { it.masalaId != masalaId && g[it.masalaId] != null && g[it.qawlId] != null && g[it.dalilId] != null }
            .map { it.masalaId }.distinct()

    companion object {
        val EMPTY = HadithIndex(emptyMap())

        /** يقرأ نصوصَ الجدول (واحداً لكلّ حزمة) ويدمجها؛ والصفُّ المعطوب يُتخطّى ولا يُسقط الباقي. */
        @Suppress("UNCHECKED_CAST")
        fun parse(texts: List<String>): HadithIndex {
            val groups = LinkedHashMap<String, LinkedHashSet<Member>>()
            for (text in texts) for (line in text.lineSequence()) {
                if (line.isBlank()) continue
                val row = runCatching { Json.parse(line) as Map<String, Any?> }.getOrNull() ?: continue
                val key = row["key"] as? String ?: continue
                val members = (row["members"] as? List<*>).orEmpty().mapNotNull { m ->
                    val e = m as? Map<String, Any?> ?: return@mapNotNull null
                    Member(e["pack"] as? String ?: return@mapNotNull null, e["dalil_id"] as? String ?: return@mapNotNull null,
                        e["qawl_id"] as? String ?: return@mapNotNull null, e["masala_id"] as? String ?: return@mapNotNull null)
                }
                groups.getOrPut(key) { LinkedHashSet() }.addAll(members)
            }
            val byDalil = HashMap<String, List<Member>>()
            for (members in groups.values) for (m in members) byDalil[m.dalilId] = (byDalil[m.dalilId].orEmpty() + members).distinct()
            return HadithIndex(byDalil)
        }
    }
}
