package app.fiqhlab.packs.zakat

/**
 * قراءةُ المدخلات من خريطةٍ (ناتج `engine.Json.parse` أو وقائع `Facts`) وكتابةُ الناتج صفّاً مسطّحاً —
 * الصيغةُ نفسُها التي يولّدها المصنعُ ويقرؤها (`factory/fiqhlab_factory/zakat_diff.py`)، فهي عقدٌ بين التنفيذين.
 *
 * ⛔ الأعدادُ غيرُ الصحيحة **نصوصٌ** («12.75» · «7/10»): العددُ العائمُ يُرفض كي لا يدخل الحسابَ تقريب.
 *
 * المفاتيح: `naqd` · `urud` · `dayn_marju` · `dayn_ghayr_marju` · `dayn_alayh` · `rikaz` (أعداد)،
 * `dhahab` · `fidda` · `huliy_dhahab` · `huliy_fidda` (قوائم `[غرام، عيار]`)، `asar` (`{dhahab, fidda}`)،
 * `haul` (منطقيّ، افتراضُه صادق)، `zuru` (قائمة `{q, u: SAA|KG, p, qut, idd, kayl}`)، `ibil` · `baqar` ·
 * `ghanam` (`[عدد، سائمة]`)، `nufus` · `fitr_burr`، `awzan` (`{mithqal, saa}` اختياريّ).
 */
object ZakatData {

    fun kasr(v: Any?, key: String = "?"): Kasr = when (v) {
        null -> Kasr.ZERO
        is String -> Kasr.parse(v)
        is Long -> Kasr.of(v)
        is Int -> Kasr.of(v.toLong())
        is Kasr -> v
        else -> throw IllegalArgumentException("عددٌ لا يُقبل في $key: $v (الكسورُ نصوصٌ لا أعدادٌ عائمة)")
    }

    private fun int(v: Any?): Int = when (v) {
        null -> 0
        is Long -> v.toInt()
        is Int -> v
        is String -> v.toInt()
        else -> throw IllegalArgumentException("عددٌ صحيحٌ لا يُقبل: $v")
    }

    private fun bool(v: Any?, default: Boolean): Boolean = (v as? Boolean) ?: default

    @Suppress("UNCHECKED_CAST")
    private fun qitaat(v: Any?): List<Qita> = (v as? List<Any?>).orEmpty().map {
        val p = it as List<Any?>
        Qita(kasr(p[0], "gram"), int(p[1]))
    }

    @Suppress("UNCHECKED_CAST")
    private fun anam(v: Any?): Anam {
        val p = v as? List<Any?> ?: return Anam(0)
        return Anam(int(p[0]), bool(p.getOrNull(1), true))
    }

    @Suppress("UNCHECKED_CAST")
    fun input(m: Map<String, Any?>): ZakatInput {
        val asar = m["asar"] as? Map<String, Any?> ?: emptyMap()
        val awzan = m["awzan"] as? Map<String, Any?>
        return ZakatInput(
            naqd = kasr(m["naqd"], "naqd"), urud = kasr(m["urud"], "urud"),
            daynMarju = kasr(m["dayn_marju"], "dayn_marju"), daynGhayrMarju = kasr(m["dayn_ghayr_marju"], "dayn_ghayr_marju"),
            daynAlayh = kasr(m["dayn_alayh"], "dayn_alayh"),
            dhahab = qitaat(m["dhahab"]), fidda = qitaat(m["fidda"]),
            huliyDhahab = qitaat(m["huliy_dhahab"]), huliyFidda = qitaat(m["huliy_fidda"]),
            asar = Asar(asar["dhahab"]?.let { kasr(it) }, asar["fidda"]?.let { kasr(it) }),
            haulTamm = bool(m["haul"], true),
            zuru = (m["zuru"] as? List<Any?>).orEmpty().map {
                val z = it as Map<String, Any?>
                Zar(kasr(z["q"], "q"), if (z["u"] == "KG") Wahda.KG else Wahda.SAA, z["p"]?.let { p -> kasr(p, "p") } ?: Kasr.ONE,
                    bool(z["qut"], true), bool(z["idd"], true), bool(z["kayl"], true))
            },
            ibil = anam(m["ibil"]), baqar = anam(m["baqar"]), ghanam = anam(m["ghanam"]),
            rikaz = kasr(m["rikaz"], "rikaz"), nufus = int(m["nufus"]), fitrBurr = bool(m["fitr_burr"], false),
            awzan = if (awzan == null) Awzan() else Awzan(
                awzan["mithqal"]?.let { kasr(it) } ?: Awzan().mithqalGram, awzan["saa"]?.let { kasr(it) } ?: Awzan().saaKg),
        )
    }

    @Suppress("UNCHECKED_CAST")
    fun awjuh(v: Any?): Map<String, String> = (v as? Map<String, Any?>).orEmpty().mapValues { it.value as String }

    private fun q(s: String) = "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"") + "\""

    /**
     * الناتجُ صفّاً مسطّحاً للمقارنة: لكلّ صنفٍ `h` الحال · `n` النصاب · `s` السبب · `sa` وسائطه ·
     * `k` البدائل (`[[نوع، قدر]…]`) · `v` القيمة نقداً · `a` الأوجه («مفتاح=قيمة») · `m` الوجهُ الموقوفُ عليه ·
     * `x` النواقص؛ و`t` المجموعُ نقداً.
     */
    fun row(r: ZakatResult): String {
        val asnaf = r.asnaf.joinToString(",") { s ->
            val k = s.khiyarat.joinToString(",", "[", "]") { alt -> alt.joinToString(",", "[", "]") { "[${q(it.naw.name)},${q(it.qadr.toString())}]" } }
            val a = s.awjuh.joinToString(",", "[", "]") { q("${it.key}=${it.value}") }
            val x = s.missing.sorted().joinToString(",", "[", "]") { q(it) }
            "${q(s.key)}:{\"h\":${q(s.hal.name)},\"n\":${s.nisab},\"s\":${q(s.sabab)}," +
                "\"sa\":${s.sababArgs.joinToString(",", "[", "]") { q(it) }},\"k\":$k," +
                "\"v\":${s.qima?.let { q(it.toString()) } ?: "null"},\"a\":$a,\"m\":${s.mawqufBi?.let(::q) ?: "null"},\"x\":$x}"
        }
        return "{\"r\":{$asnaf},\"t\":${r.majmuNaqdan?.let { q(it.toString()) } ?: "null"}}"
    }
}
