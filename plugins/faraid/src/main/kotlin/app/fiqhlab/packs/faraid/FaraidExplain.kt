package app.fiqhlab.packs.faraid

/**
 * M5.6 شرح الخطوات: كل خطوةٍ ← مفتاحُ نصٍّ ووسائطُه، وقاعدتُها، وموضعُ الخلاف إن كان.
 * لا نصّ هنا (INV-11): الواجهة تملأ المفتاح `faraid_step_<…>` بلغتها، وتعرض الوارث بمفتاح
 * `faraid_heir_<HEIR>`.
 *
 * ⛔ `claimRef` فارغٌ حتى M5.3: الإحالة إلى الموضع تكون إلى دعوى R2 فما فوق، ولا تُخترع قبلها.
 */
data class Explained(
    val textKey: String,
    val args: List<String> = emptyList(),
    /** القاعدة التي تحكم الخطوة (`qaida:faraid.*`) — ثابتة المعرّف (INV-08). */
    val rule: String? = null,
    /** رمز موضع الخلاف (`khilaf:*`) إن حسمته هذه الخطوة بمذهبٍ مسمّى. */
    val khilaf: String? = null,
    val claimRef: String? = null,
)

object FaraidExplain {

    private fun heirKey(h: Heir) = "faraid_heir_${h.name.lowercase()}"

    /** قاعدة كل نصيب برمزه. */
    private fun ruleOf(code: String): String = "qaida:faraid." + code.substringBefore('+').replace(':', '.')

    fun explain(estate: Estate, madhhab: Madhhab? = null): List<Explained> {
        val s = runCatching { Faraid.solve(estate, madhhab) }.getOrNull()
            ?: return listOf(Explained("faraid_step_invalid"))
        if (!s.solved) return listOf(Explained("faraid_step_unsupported_${s.unsupported!!.name.lowercase()}"))
        val out = mutableListOf<Explained>()
        s.khilaf.forEach { k ->
            out += Explained("faraid_step_khilaf", listOf("faraid_${k.substringAfter(':')}", "madhhab_${s.madhhab!!.name.lowercase()}"),
                khilaf = k)
        }
        s.blocked.forEach { b ->
            // ذو رحمٍ مع صاحب فرضٍ أو عاصب: لا يُقال «محجوبٌ به» مجرّدةً — يُقال لماذا (D-100)
            val key = if (b.heir.isRahm && !b.by.isRahm) "faraid_step_hajb_rahm" else "faraid_step_hajb"
            out += Explained(key, listOf(heirKey(b.heir), heirKey(b.by)), rule = "qaida:faraid.hajb.${b.heir.name.lowercase()}")
        }
        s.excluded.forEach { h ->
            out += Explained("faraid_step_rahm_la_yarith", listOf(heirKey(h)), rule = "qaida:faraid.rahm.la_yarith",
                khilaf = Khilaf.ARHAM_LA_YARITHUN)
        }
        s.exhausted.forEach { h -> out += Explained("faraid_step_istighraq", listOf(heirKey(h)), rule = "qaida:faraid.istighraq") }
        s.parts.forEach { p ->
            val who = p.members.keys.joinToString(",") { heirKey(it) }
            out += Explained("faraid_step_${p.code.replace(':', '_').replace('+', '_')}", listOf(who, p.share.toString()), rule = ruleOf(p.code))
        }
        out += Explained("faraid_step_asl", listOf(s.base.toString()), rule = "qaida:faraid.asl")
        if (s.awl > 0) out += Explained("faraid_step_awl", listOf(s.base.toString(), s.awl.toString()), rule = "qaida:faraid.awl")
        if (s.radd) out += Explained("faraid_step_radd", emptyList(), rule = "qaida:faraid.radd", khilaf = Khilaf.RADD)
        if (s.baytAlMal > 0) {
            out += Explained("faraid_step_bayt_al_mal", listOf(s.baytAlMal.toString(), s.corrected.toString()),
                rule = "qaida:faraid.bayt_al_mal", khilaf = Khilaf.BAYT_AL_MAL)
        }
        val pot = if (s.awl > 0) s.awl else s.base
        if (s.corrected != pot) {
            out += Explained("faraid_step_tashih", listOf(pot.toString(), (s.corrected / pot).toString(), s.corrected.toString()),
                rule = "qaida:faraid.tashih")
        }
        s.sharesPerHead.forEach { (h, v) ->
            out += Explained("faraid_step_sahm", listOf(heirKey(h), v.toString(), s.corrected.toString()))
        }
        return out
    }

    /** كل مفاتيح النصوص التي قد يطلبها الشرح — ليتحقق مولّد النصوص أن لا مفتاح بلا لغتيه. */
    fun allTextKeys(): Set<String> {
        val keys = LinkedHashSet<String>()
        keys += listOf("faraid_step_invalid", "faraid_step_khilaf", "faraid_step_hajb", "faraid_step_hajb_rahm",
            "faraid_step_rahm_la_yarith", "faraid_step_istighraq",
            "faraid_step_asl", "faraid_step_awl", "faraid_step_radd", "faraid_step_bayt_al_mal",
            "faraid_step_tashih", "faraid_step_sahm")
        Unsupported.entries.forEach { keys += "faraid_step_unsupported_${it.name.lowercase()}" }
        PART_CODES.forEach { keys += "faraid_step_${it.replace(':', '_').replace('+', '_')}" }
        Heir.entries.forEach { keys += heirKey(it) }
        Madhhab.entries.forEach { keys += "madhhab_${it.name.lowercase()}" }
        KHILAF_CODES.forEach { keys += "faraid_${it.substringAfter(':')}" }
        return keys
    }

    /** رموز الأنصبة التي يُخرجها الحلّال (يحرسها اختبارٌ يطابقها بما يظهر فعلاً). */
    val PART_CODES = listOf(
        "fard:zawj", "fard:zawja", "fard:umm", "fard:umm_thuluth_al_baqi", "fard:jadda", "fard:bint", "fard:bint_ibn",
        "fard:ab", "fard:ukht_shaqiqa", "fard:ukht_li_ab", "fard:walad_umm", "fard:walad_umm+tashrik",
        "taseeb:ab_wa_fard", "taseeb:bil_ghayr", "taseeb:maa_al_ghayr", "taseeb:bil_nafs",
        "jadd:muqasama", "jadd:thuluth_al_mal", "jadd:thuluth_al_baqi", "jadd:sudus", "jadd:malikiyya", "akdariyya",
        "taseeb:ikhwa_maa_al_jadd", "taseeb:akhawat_maa_al_jadd", "taseeb:ikhwa_li_ab_baqi", "taseeb:ikhwa_li_ab_maa_al_jadd",
    ).flatMap { if (it.startsWith("fard:")) listOf(it, "$it+radd") else listOf(it) } +  // الردّ على أصحاب الفروض وحدهم
        DhawuAlArham.PART_CODES                                                            // ذوو الأرحام (D-100)

    val KHILAF_CODES = listOf(Khilaf.JADD_HAJB_IKHWA, Khilaf.JADD_MUQASAMA, Khilaf.MUADDA, Khilaf.AKDARIYYA, Khilaf.MALIKIYYA,
        Khilaf.TASHRIK, Khilaf.NO_TASHRIK, Khilaf.JADDA_TARITH_MAA_IBNIHA, Khilaf.JADDA_MAHJUBA_BI_IBNIHA,
        Khilaf.RADD, Khilaf.BAYT_AL_MAL, Khilaf.ARHAM_QARABA, Khilaf.ARHAM_TANZIL, Khilaf.ARHAM_LA_YARITHUN)
}
