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

    /** مفتاح نصّ جهة المجهول (منتقي الجهة في الشاشة · سؤال التمرين). */
    fun jihaKey(j: Jiha) = "faraid_jiha_${j.name.lowercase()}"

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
            // ذو رحمٍ مع صاحب فرضٍ أو عاصب: لا يُقال «محجوبٌ به» مجرّدةً — يُقال لماذا (D-117)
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

    private fun majhulKey(m: Majhul) = when (m) {
        is KhunthaMushkil -> heirKey(Heir.KHUNTHA)
        is Haml -> heirKey(Heir.HAML)
        is Mafqud -> heirKey(m.heir)
    }

    /**
     * شرح مسألةٍ فيها مجهول الحال (M5.1 بالتقدير): موضع الخلاف، فالطريقة، فالأحوال بمصحّاتها،
     * فالجامعة، فما يُعطاه كلٌّ الآن، فالموقوف. وما امتنع يُقال **لماذا** امتنع.
     */
    fun explainTaqdir(estate: Estate, majhul: Majhul, madhhab: Madhhab? = null): List<Explained> {
        val t = runCatching { Taqdir.solve(estate, majhul, madhhab) }.getOrNull()
            ?: return listOf(Explained("faraid_step_invalid"))
        if (!t.solved) {
            val key = when {
                majhul is Haml && t.unsupported == Unsupported.HAML -> "faraid_step_taqdir_haml_bila_madhhab"
                majhul is KhunthaMushkil && t.unsupported == Unsupported.KHUNTHA && madhhab == Madhhab.HANBALI &&
                    majhul.yurjaIttidah == null -> "faraid_step_taqdir_khuntha_raja"
                majhul is KhunthaMushkil && t.unsupported == Unsupported.KHUNTHA -> "faraid_step_taqdir_khuntha_tasawi"
                else -> "faraid_step_unsupported_${t.unsupported!!.name.lowercase()}"
            }
            return listOf(Explained(key))
        }
        val out = mutableListOf<Explained>()
        t.khilaf.forEach { k ->
            out += Explained("faraid_step_khilaf", listOf("faraid_${k.substringAfter(':')}", "madhhab_${t.madhhab!!.name.lowercase()}"),
                khilaf = k)
        }
        out += Explained("faraid_step_taqdir_${t.method}", listOf(majhulKey(majhul)), rule = "qaida:faraid.taqdir.${t.method}")
        if (majhul is KhunthaMushkil && madhhab == null) out += Explained("faraid_step_taqdir_bila_madhhab", rule = "qaida:faraid.taqdir.akhdhar_waqf")
        if (majhul is Mafqud) out += Explained("faraid_step_mafqud_mudda", listOf(majhulKey(majhul)), rule = "qaida:faraid.mafqud.mudda")
        t.ahwal.forEach { h ->
            val c = h.solution.corrected.toString()
            out += when {
                h.code == "haml_0_0" -> Explained("faraid_step_hal_haml_mayyit", listOf(c), rule = "qaida:faraid.taqdir.ahwal")
                h.code.startsWith("haml_") -> {
                    val (m, f) = h.code.removePrefix("haml_").split('_')
                    Explained("faraid_step_hal_haml", listOf(m, f, c), rule = "qaida:faraid.taqdir.ahwal")
                }
                else -> Explained("faraid_step_hal_${h.code}", listOf(majhulKey(majhul), c), rule = "qaida:faraid.taqdir.ahwal")
            }
        }
        if (t.ahwal.size > 1) out += Explained("faraid_step_jamia", listOf(t.jamia.toString()), rule = "qaida:faraid.taqdir.jamia")
        t.laHadd.forEach { out += Explained("faraid_step_haml_la_hadd", listOf(heirKey(it)), khilaf = Khilaf.HAML_LA_HADD) }
        t.given.forEach { (h, v) -> out += Explained("faraid_step_taqdir_yuta", listOf(heirKey(h), v.toString(), t.jamia.toString())) }
        if (majhul is KhunthaMushkil) {
            out += Explained("faraid_step_taqdir_yuta", listOf(majhulKey(majhul), t.majhulGiven.toString(), t.jamia.toString()))
        }
        if (t.baytAlMal > 0) {
            out += Explained("faraid_step_bayt_al_mal", listOf(t.baytAlMal.toString(), t.jamia.toString()),
                rule = "qaida:faraid.bayt_al_mal", khilaf = Khilaf.BAYT_AL_MAL)
        }
        if (t.mawquf > 0) out += Explained("faraid_step_mawquf", listOf(t.mawquf.toString(), t.jamia.toString()), rule = "qaida:faraid.waqf")
        return out
    }

    /** مفاتيح شرح التقدير (M5.1) — تُضمّ إلى `allTextKeys`. */
    val TAQDIR_KEYS = TaqdirMethod.ALL.map { "faraid_step_taqdir_$it" } + listOf(
        "faraid_step_taqdir_bila_madhhab", "faraid_step_taqdir_haml_bila_madhhab", "faraid_step_taqdir_khuntha_raja",
        "faraid_step_taqdir_khuntha_tasawi", "faraid_step_mafqud_mudda",
        "faraid_step_hal_dhakar", "faraid_step_hal_untha", "faraid_step_hal_haml", "faraid_step_hal_haml_mayyit",
        "faraid_step_hal_hayat", "faraid_step_hal_mawt", "faraid_step_jamia", "faraid_step_haml_la_hadd",
        "faraid_step_taqdir_yuta", "faraid_step_mawquf",
    )

    /** كل مفاتيح النصوص التي قد يطلبها الشرح — ليتحقق مولّد النصوص أن لا مفتاح بلا لغتيه. */
    fun allTextKeys(): Set<String> {
        val keys = LinkedHashSet<String>()
        keys += listOf("faraid_step_invalid", "faraid_step_khilaf", "faraid_step_hajb", "faraid_step_hajb_rahm",
            "faraid_step_rahm_la_yarith", "faraid_step_istighraq",
            "faraid_step_asl", "faraid_step_awl", "faraid_step_radd", "faraid_step_bayt_al_mal",
            "faraid_step_tashih", "faraid_step_sahm")
        keys += TAQDIR_KEYS
        Unsupported.entries.forEach { keys += "faraid_step_unsupported_${it.name.lowercase()}" }
        PART_CODES.forEach { keys += "faraid_step_${it.replace(':', '_').replace('+', '_')}" }
        Heir.entries.forEach { keys += heirKey(it) }
        Jiha.entries.forEach { keys += jihaKey(it) }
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
        DhawuAlArham.PART_CODES                                                            // ذوو الأرحام (D-117)

    val KHILAF_CODES = listOf(Khilaf.JADD_HAJB_IKHWA, Khilaf.JADD_MUQASAMA, Khilaf.MUADDA, Khilaf.AKDARIYYA, Khilaf.MALIKIYYA,
        Khilaf.TASHRIK, Khilaf.NO_TASHRIK, Khilaf.JADDA_TARITH_MAA_IBNIHA, Khilaf.JADDA_MAHJUBA_BI_IBNIHA,
        Khilaf.RADD, Khilaf.BAYT_AL_MAL, Khilaf.ARHAM_QARABA, Khilaf.ARHAM_TANZIL, Khilaf.ARHAM_LA_YARITHUN,
        Khilaf.KHUNTHA_ASWA, Khilaf.KHUNTHA_AKHDHAR, Khilaf.KHUNTHA_NISF,
        Khilaf.HAML_WAHID, Khilaf.HAML_ITHNAN, Khilaf.HAML_LA_HADD, Khilaf.HAML_WAQF_AL_QISMA)
}
