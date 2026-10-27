package app.fiqhlab.packs.zakat

/**
 * قراءةُ المدخلات من خريطةٍ (ناتج `engine.Json.parse` أو وقائع `Facts`) وكتابةُ الناتج صفّاً مسطّحاً —
 * الصيغةُ نفسُها التي يولّدها المصنعُ ويقرؤها (`factory/fiqhlab_factory/zakat_diff.py`)، فهي عقدٌ بين التنفيذين.
 *
 * ⛔ الأعدادُ غيرُ الصحيحة **نصوصٌ** («12.75» · «7/10»): العددُ العائمُ يُرفض كي لا يدخل الحسابَ تقريب.
 *
 * المفاتيح:
 * - `umla` (عملةُ التقرير، ISO 4217) · `sarf` (`{رمز: سعرٌ بعملة التقرير}`).
 * - المبالغ `naqd` · `urud` · `dayn_marju` · `dayn_ghayr_marju` · `dayn_alayh` · `rikaz`: عددٌ (بعملة التقرير)
 *   أو قائمةُ `[مبلغ]` / `[مبلغ، رمز]`.
 * - المعادن `dhahab` · `fidda` · `huliy_dhahab` · `huliy_fidda`: قائمةُ `{w: الوزن، u: G|KG|OZ|TOLA|MITHQAL،
 *   k: قيراطٌ من 24 | pm: بالألف}`.
 * - `asar`: `{dhahab, fidda}` كلٌّ مبلغٌ (عددٌ أو `[مبلغ، رمز]`) لغرام الخالص.
 * - `crypto` · `ashum`: قائمةُ `{v: القيمة، t: للتجارة، h: الحصّةُ الزكويّة}`.
 * - `haul` (افتراضُه صادق) · `zuru` (`{q, u: SAA|KG, p, qut, idd, kayl}`) · `ibil` · `baqar` · `ghanam`
 *   (`[عدد، سائمة]`) · `nufus` · `fitr_burr` · `awzan` (`{saa}`).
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

    /** مبلغٌ واحد: عددٌ بعملة التقرير، أو `[مبلغ، رمز]`. */
    @Suppress("UNCHECKED_CAST")
    fun mablagh(v: Any?): Mablagh = when (v) {
        is List<*> -> Mablagh(kasr(v[0]), v.getOrNull(1) as String?)
        else -> Mablagh(kasr(v))
    }

    /** قائمةُ مبالغ: عددٌ واحد، أو قائمةُ `[مبلغ]`/`[مبلغ، رمز]`. */
    @Suppress("UNCHECKED_CAST")
    fun mabaligh(v: Any?): List<Mablagh> = when (v) {
        null -> emptyList()
        is List<*> -> v.map { mablagh(it) }
        else -> listOf(Mablagh(kasr(v)))
    }

    private val UNITS = mapOf("G" to WahdaWazn.GRAM, "KG" to WahdaWazn.KG, "OZ" to WahdaWazn.OUNCE_TROY,
        "TOLA" to WahdaWazn.TOLA, "MITHQAL" to WahdaWazn.MITHQAL)

    @Suppress("UNCHECKED_CAST")
    private fun qitaat(v: Any?): List<Qita> = (v as? List<Any?>).orEmpty().map {
        val q = it as Map<String, Any?>
        val naqawa = when {
            q["k"] != null -> Naqawa.qirat(kasr(q["k"], "k"))
            q["pm"] != null -> Naqawa.permille(kasr(q["pm"], "pm"))
            else -> throw IllegalArgumentException("قطعةٌ بلا نقاوة: $q")
        }
        Qita(kasr(q["w"], "w"), naqawa, UNITS[(q["u"] as String?) ?: "G"] ?: throw IllegalArgumentException("وحدةُ وزنٍ مجهولة: ${q["u"]}"))
    }

    @Suppress("UNCHECKED_CAST")
    private fun haqaib(v: Any?): List<Haqiba> = (v as? List<Any?>).orEmpty().map {
        val q = it as Map<String, Any?>
        Haqiba(mablagh(q["v"]), bool(q["t"], false), q["h"]?.let(::mablagh))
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
            umla = (m["umla"] as String?) ?: "XXX",
            sarf = (m["sarf"] as? Map<String, Any?>).orEmpty().mapValues { kasr(it.value, "sarf") },
            naqd = mabaligh(m["naqd"]), urud = mabaligh(m["urud"]),
            daynMarju = mabaligh(m["dayn_marju"]), daynGhayrMarju = mabaligh(m["dayn_ghayr_marju"]),
            daynAlayh = mabaligh(m["dayn_alayh"]),
            dhahab = qitaat(m["dhahab"]), fidda = qitaat(m["fidda"]),
            huliyDhahab = qitaat(m["huliy_dhahab"]), huliyFidda = qitaat(m["huliy_fidda"]),
            asar = Asar(asar["dhahab"]?.let(::mablagh), asar["fidda"]?.let(::mablagh)),
            crypto = haqaib(m["crypto"]), ashum = haqaib(m["ashum"]),
            haulTamm = bool(m["haul"], true),
            zuru = (m["zuru"] as? List<Any?>).orEmpty().map {
                val z = it as Map<String, Any?>
                Zar(kasr(z["q"], "q"), if (z["u"] == "KG") Wahda.KG else Wahda.SAA, z["p"]?.let { p -> kasr(p, "p") } ?: Kasr.ONE,
                    bool(z["qut"], true), bool(z["idd"], true), bool(z["kayl"], true))
            },
            ibil = anam(m["ibil"]), baqar = anam(m["baqar"]), ghanam = anam(m["ghanam"]),
            rikaz = mabaligh(m["rikaz"]), nufus = int(m["nufus"]), fitrBurr = bool(m["fitr_burr"], false),
            awzan = Awzan(awzan?.get("saa")?.let { kasr(it) } ?: Awzan().saaKg),
        )
    }

    @Suppress("UNCHECKED_CAST")
    fun awjuh(v: Any?): Map<String, String> = (v as? Map<String, Any?>).orEmpty().mapValues { it.value as String }

    private fun q(s: String) = "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"") + "\""
    private fun qn(s: String?) = s?.let(::q) ?: "null"

    /**
     * الناتجُ صفّاً مسطّحاً للمقارنة: لكلّ صنفٍ `h` الحال · `n` النصاب · `s` السبب · `sa` وسائطه ·
     * `k` البدائل (`[[نوع، قدر]…]`) · `v` القيمة الدقيقة · `vr` المقرَّبة للعرض · `a` الأوجه («مفتاح=قيمة») ·
     * `m` الوجهُ الموقوفُ عليه · `x` النواقص؛ و`t` المجموعُ الدقيق و`tr` المقرَّب.
     */
    fun row(r: ZakatResult): String {
        val asnaf = r.asnaf.joinToString(",") { s ->
            val k = s.khiyarat.joinToString(",", "[", "]") { alt -> alt.joinToString(",", "[", "]") { "[${q(it.naw.name)},${q(it.qadr.toString())}]" } }
            val a = s.awjuh.joinToString(",", "[", "]") { q("${it.key}=${it.value}") }
            val x = s.missing.sorted().joinToString(",", "[", "]") { q(it) }
            "${q(s.key)}:{\"h\":${q(s.hal.name)},\"n\":${s.nisab},\"s\":${q(s.sabab)}," +
                "\"sa\":${s.sababArgs.joinToString(",", "[", "]") { q(it) }},\"k\":$k," +
                "\"v\":${qn(s.qima?.toString())},\"vr\":${qn(s.qimaMuqarraba)},\"a\":$a,\"m\":${qn(s.mawqufBi)},\"x\":$x}"
        }
        return "{\"r\":{$asnaf},\"t\":${qn(r.majmuNaqdan?.toString())},\"tr\":${qn(r.majmuMuqarrab)}}"
    }
}
