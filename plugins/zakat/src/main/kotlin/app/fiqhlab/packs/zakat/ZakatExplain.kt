package app.fiqhlab.packs.zakat

/**
 * شرحُ الخطوات: كلُّ خطوةٍ ← مفتاحُ نصٍّ ووسائطُه، وقاعدتُها، والوجهُ الذي حسمها إن كان.
 * لا نصّ هنا (INV-11): الواجهةُ تملأ `zakat_step_<…>` و`zakat_sabab_<…>` بلغتها. والوسائطُ إمّا
 * أعدادٌ (كسورٌ تامّة يقرّبها العرض) أو مفاتيحُ نصٍّ أخرى تبدأ بـ`zakat_` أو `madhhab_`.
 *
 * ⛔ `claimRef` قولُ الحزمة الذي ربطه الجسرُ (`ZakatRabt`، D-226) بقيمة الوجه، وفارغٌ ما لم يُربط:
 *    الإحالةُ إلى الموضع تكون إلى قولٍ ≥R2 ولا تُخترع قبله.
 * و`ghayrMarbut = true` على كلّ خطوةٍ حسمها وجهٌ غيرُ مربوط (لا يظهر إلا بـ`allowUnbound`).
 */
data class Sharh(
    val textKey: String,
    val args: List<String> = emptyList(),
    /** القاعدة التي تحكم الخطوة (`qaida:zakat.*`) — ثابتة المعرّف (INV-08). */
    val rule: String? = null,
    /** مفتاحُ الوجه المختلَف فيه إن حسم هذه الخطوة. */
    val wajh: String? = null,
    val ghayrMarbut: Boolean = false,
    val claimRef: String? = null,
)

object ZakatExplain {

    fun sinfKey(s: Sinf) = "zakat_sinf_${s.name.lowercase()}"
    fun nawKey(n: Naw) = "zakat_naw_${n.name.lowercase()}"
    fun wajhKey(key: String) = "zakat_wajh_" + key.substringAfter("zakat.")
    fun wajhValueKey(key: String, value: String) = wajhKey(key) + "__" + value.lowercase()
    fun inputKey(missing: String) = "zakat_input_" + missing.replace('.', '_')
    fun madhhabKey(m: Madhhab) = "madhhab_${m.name.lowercase()}"

    /** رموزُ الأسباب التي قد يكتبها المحرّك (يحرسها اختبارٌ يطابقها بما يظهر فعلاً). */
    val SABAB_CODES = listOf(
        "haul", "huliy", "dayn_kharij", "dayn_istighraq", "wazn", "qima", "damm_ajza", "damm_qima",
        "malufa", "adad", "jadwal", "fawq_120", "awqas_hisab", "thalathin_arbain", "ghanam_301", "kull_mia",
        "jins", "awsuq", "la_nisab", "khums", "khums_nisab", "fitr", "niyya", "hissa",
    )

    /** قاعدةُ كلّ سبب (`qaida:zakat.*`). */
    private fun ruleOf(sinf: Sinf, sabab: String): String = "qaida:zakat.${sinf.name.lowercase()}.$sabab"

    fun explain(r: ZakatResult): List<Sharh> {
        val out = mutableListOf<Sharh>()
        // الأوجهُ التي حسمت الحسابَ أوّلاً: القارئُ يعرف بأيّ قولٍ حُسب قبل أن يرى الأرقام
        for (w in r.awjuh) {
            val by = if (w.masdar == Masdar.MADHHAB) madhhabKey(w.madhhab!!) else "zakat_ikhtiyar"
            out += Sharh("zakat_step_wajh", listOf(wajhKey(w.key), wajhValueKey(w.key, w.value), by),
                wajh = w.key, ghayrMarbut = !w.bound, claimRef = w.ref?.qawlId)
        }
        val a = r.ikhtiyar
        if (r.asnaf.any { it.sinf == Sinf.ZAR }) {
            // وزنُ الصاع بالكيلوغرام تقديرٌ معاصرٌ يُعرض صريحاً
            out += Sharh("zakat_step_awzan", listOf(r.awzan.saaKg.toString()), rule = "qaida:zakat.awzan")
        }
        for (s in r.asnaf) {
            val name = if (s.sinf in MUTAADDID) listOf(sinfKey(s.sinf), (s.index + 1).toString()) else listOf(sinfKey(s.sinf))
            val unbound = s.awjuh.any { !it.bound }
            out += Sharh("zakat_step_hal_${s.hal.name.lowercase()}", name, ghayrMarbut = unbound)
            when (s.hal) {
                Hal.KHILAF_MAWQUF -> out += Sharh("zakat_step_mawquf", listOf(wajhKey(s.mawqufBi!!)), wajh = s.mawqufBi)
                Hal.GHAYR_MARBUT -> out += Sharh("zakat_step_ghayr_marbut", listOf(wajhKey(s.mawqufBi!!)), wajh = s.mawqufBi, ghayrMarbut = true)
                Hal.NAQIS -> out += naqis(s.missing)
                else -> {
                    out += Sharh("zakat_sabab_${s.sabab}", s.sababArgs, rule = ruleOf(s.sinf, s.sabab), ghayrMarbut = unbound)
                    s.khiyarat.forEachIndexed { i, alt ->
                        for (w in alt) out += Sharh(if (i == 0) "zakat_step_wajib" else "zakat_step_wajib_aw", listOf(nawKey(w.naw), w.qadr.toString()),
                            ghayrMarbut = unbound)
                    }
                    if (s.hal == Hal.WAJIB && s.sinf in NAQDI) {
                        // القيمةُ الدقيقة كسراً، والمقرَّبةُ للعرض بخانات العملة (أو «-» لعملةٍ بلا خانات)
                        out += if (s.qima != null) Sharh("zakat_step_qima", listOf(s.qima.toString(), s.qimaMuqarraba ?: "-", r.umla))
                        else Sharh("zakat_step_qima_naqisa", s.missing.sorted().map(::inputKey))
                    }
                }
            }
        }
        if (r.asnaf.any { it.sinf in NAQDI }) {
            out += if (r.majmuNaqdan != null) Sharh("zakat_step_majmu", listOf(r.majmuNaqdan.toString(), r.majmuMuqarrab ?: "-", r.umla),
                ghayrMarbut = r.awjuh.any { !it.bound })
            else Sharh("zakat_step_majmu_naqis")
        }
        if (a.madhhab == null && a.awjuh.isEmpty() && r.asnaf.any { it.hal == Hal.KHILAF_MAWQUF }) {
            out += Sharh("zakat_step_ikhtar_madhhab")
        }
        return out
    }

    /** النقص: سعرُ صرفٍ لكلّ عملةٍ برمزها (وسيطٌ لا مفتاح)، وغيرُه بمفتاح المدخل. */
    private fun naqis(missing: Set<String>): List<Sharh> = missing.sorted().map {
        if (it.startsWith("sarf.")) Sharh("zakat_step_naqis_sarf", listOf(it.removePrefix("sarf.")))
        else Sharh("zakat_step_naqis", listOf(inputKey(it)))
    }

    val MISSING_KEYS = listOf("asar.dhahab", "asar.fidda", "ashum.hissa")

    /** كلُّ مفاتيح النصوص التي قد يطلبها الشرح — ليتحقّق مولّدُ النصوص (مرحلةُ الواجهة) أن لا مفتاحَ بلا لغتيه. */
    fun allTextKeys(): Set<String> {
        val keys = LinkedHashSet<String>()
        keys += listOf("zakat_step_wajh", "zakat_step_awzan", "zakat_step_mawquf", "zakat_step_ghayr_marbut",
            "zakat_step_naqis", "zakat_step_naqis_sarf", "zakat_step_wajib", "zakat_step_wajib_aw", "zakat_step_qima", "zakat_step_qima_naqisa",
            "zakat_step_majmu", "zakat_step_majmu_naqis", "zakat_step_ikhtar_madhhab", "zakat_ikhtiyar")
        Hal.entries.forEach { keys += "zakat_step_hal_${it.name.lowercase()}" }
        SABAB_CODES.forEach { keys += "zakat_sabab_$it" }
        Sinf.entries.forEach { keys += sinfKey(it) }
        Naw.entries.forEach { keys += nawKey(it) }
        Madhhab.entries.forEach { keys += madhhabKey(it) }
        MISSING_KEYS.forEach { keys += inputKey(it) }
        Awjuh.ALL.forEach { w ->
            keys += wajhKey(w.key)
            w.values.forEach { keys += wajhValueKey(w.key, it) }
        }
        return keys
    }
}
