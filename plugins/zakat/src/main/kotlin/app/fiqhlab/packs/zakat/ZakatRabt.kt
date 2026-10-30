package app.fiqhlab.packs.zakat

import app.fiqhlab.engine.Json

/**
 * جسرُ أوجه الزكاة إلى مصادرها (D-226): `claims/zakat/khilaf_map.jsonl` كما شُحن في الحزمة
 * (`zakat/khilaf_map.jsonl`، وبصمتُه `khilaf_map` في بيانها) — يُقرأ **نصّاً** كجسر المواريث
 * (`KhilafMap.parse`): الإضافةُ لا تقرأ ملفات، والتطبيقُ يمرّره.
 *
 * يحرسه في المصنع `zakat_khilaf`: كلُّ ربطٍ قولٌ ≥R2 من مسألةٍ في الحزمة **يشهد للقيمة نفسها** التي يُسندها
 * `MadhahibGhayrMarbuta` لذلك المذهب. وهنا يُتحقَّق من ذلك ثانيةً عند الاستعمال: ربطٌ قيمتُه غيرُ قيمة المحرّك
 * لا يربط شيئاً (الجسرُ لا يغيّر الحساب، بل يأذن بعرضه أو لا).
 *
 * ⛔ لا ترجيح: الربطُ يقول «هذه القيمةُ قولُ هذا المذهب بموضعه»، لا «هي الراجحة».
 */
class ZakatRabt(private val links: Map<String, Map<Madhhab, List<Ref>>>) {

    /** قولٌ يشهد لقيمة وجهٍ في مذهب: مسألتُه وقولُه والقيمةُ التي يشهد لها. */
    data class Ref(val masalaId: String, val qawlId: String, val value: String, val why: String = "")

    /** شاهدُ (الوجه، المذهب، القيمة) إن رُبط بها؛ وإلا `null`. */
    fun ref(key: String, m: Madhhab, value: String): Ref? =
        links[key]?.get(m)?.firstOrNull { it.value == value }

    /**
     * شاهدٌ على أنّ القيمة قولٌ قيل (لأيّ مذهب) — لاختيارٍ صريحٍ لقيمة الوجه: لا يُعرض اختيارُ قيمةٍ
     * لم يثبت أنّ أحداً من المذاهب قال بها بموضعٍ ≥R2. والترتيبُ ترتيبُ المذاهب لا تفضيل.
     */
    fun anyRef(key: String, value: String): Pair<Madhhab, Ref>? =
        Madhhab.entries.firstNotNullOfOrNull { m -> ref(key, m, value)?.let { m to it } }

    /** عددُ (وجه × مذهب) المربوطة بقيمة المحرّك نفسها — كما يعدّها `zakat_khilaf`. */
    fun boundPairs(): Int = links.entries.sumOf { (k, byM) ->
        byM.count { (m, refs) -> val v = MadhahibGhayrMarbuta.of(k, m)?.value; v != null && refs.any { it.value == v } }
    }

    companion object {
        val EMPTY = ZakatRabt(emptyMap())

        private fun madhhab(s: String) = Madhhab.entries.firstOrNull { it.name.equals(s, ignoreCase = true) }

        /** صفوفُ `KhilafLink`: يُقرأ `links` وحده (و`unlinked`/`candidates` تقريرٌ للمصنع لا ربط). */
        @Suppress("UNCHECKED_CAST")
        fun parse(jsonl: String): ZakatRabt {
            val out = mutableMapOf<String, MutableMap<Madhhab, List<Ref>>>()
            jsonl.lineSequence().map { it.trim() }.filter { it.isNotEmpty() }.forEach { line ->
                val o = Json.parse(line) as? Map<String, Any?> ?: return@forEach
                val key = o["code"] as? String ?: return@forEach
                (o["links"] as? Map<String, Any?>).orEmpty().forEach { (k, v) ->
                    val m = madhhab(k) ?: return@forEach
                    val refs = (v as? List<Any?>).orEmpty().mapNotNull { r ->
                        val e = r as? Map<String, Any?> ?: return@mapNotNull null
                        val value = e["value"] as? String ?: return@mapNotNull null
                        Ref(e["masala_id"] as? String ?: return@mapNotNull null,
                            e["qawl_id"] as? String ?: return@mapNotNull null, value, e["why"] as? String ?: "")
                    }
                    if (refs.isNotEmpty()) out.getOrPut(key) { mutableMapOf() }[m] = refs
                }
            }
            return ZakatRabt(out)
        }
    }
}
