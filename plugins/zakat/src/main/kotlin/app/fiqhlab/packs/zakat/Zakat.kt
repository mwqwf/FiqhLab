package app.fiqhlab.packs.zakat

/**
 * محرّكُ حاسبة الزكاة (MZ · §ك): لكلّ صنفٍ هل بلغ النصاب ولماذا، والواجبُ قدراً ونوعاً، ومجموعُ
 * الواجب نقداً بعملة التقرير — بكسورٍ تامّة (`Kasr`) بلا فاصلةٍ عائمة ولا شبكة؛ والتقريبُ للعرض وحده
 * بخانات العملة (`Taqrib`)، والمجموعُ يُقرَّب من الدقيق مرّةً واحدة فلا يتراكم خطأ.
 *
 * **ترتيبُ الحساب** (ويطابقه التنفيذُ الثاني في `factory/fiqhlab_factory/zakat_diff.py` حرفاً بحرف، فلا
 * يُغيَّر أحدُهما بلا الآخر):
 *
 * ٠. **العملات**: كلُّ مبلغٍ موجبٍ بعملةٍ غيرِ عملة التقرير يلزمه سعرُ صرفٍ يُدخله المستخدم؛ وما نقص منها
 *    يجعل الأصنافَ النقديّة كلَّها «ناقصة» بمفاتيح `sarf.<رمز>` جميعاً — لا يُخمَّن سعر.
 * ١. **وعاءُ الأثمان** — النقد والعروض والديون (`NAQD`)، والعملاتُ المشفّرة، والأسهم، والذهب وحليُّه،
 *    والفضّة وحليُّها:
 *    - لم يحُل الحول ⇐ كلُّها «لا زكاة» بسببه؛ ثمّ نقصُ أسعار الصرف (٠).
 *    - الحليّ (`zakat.huliy`) إن وُجد: تجب ⇐ يُعدّ مع جنسه؛ لا تجب ⇐ «لا زكاة».
 *    - المعدودُ من كلّ قطعة: محتواها الخالص (الوزنُ بالغرام × النقاوة)؛ وإن كان فيها ما نقاوتُه فوق
 *      النصف ودون الخالص استُشير `zakat.maghshush` (الغالبُ ⇒ يُعدّ وزنُها كلُّه). والقيمةُ نقداً على
 *      الخالص دائماً. ووزنُ ما أُدخل بالمثقال يستشير `zakat.mithqal_grams`.
 *    - الدينُ المرجوُّ وغيرُ المرجوّ يُضمّان إلى النقد إن كان وجهُهما «يُزكّى الآن».
 *    - العملاتُ المشفّرة (`zakat.crypto`) والأسهم (`zakat.ashum`): كلُّ محفظةٍ مكوّنٌ من جنس النقد بقيمته
 *      أو بحصّته الزكويّة، أو «لا زكاة» بالنيّة؛ وحصّةٌ لازمةٌ غائبة ⇐ «ناقص» (`ashum.hissa`).
 *    - الدينُ الحالُّ (`zakat.dayn_yamna`) إن منع: يُخصم بالترتيب من النقد فالمشفّرة فالأسهم فالذهب فحليّه
 *      فالفضّة فحليّها، والمعدنُ بقيمة خالصه (فيلزم سعرُه)، ويُنقص المعدودُ بنسبة ما خُصم.
 *    - الأجناسُ الباقية (نقد · ذهب · فضّة): جنسٌ واحد ⇐ بنصابه؛ وأكثرُ ⇐ `zakat.damm_dhahab_fidda`.
 *    - نصابُ الذهب عشرون مثقالاً × `zakat.mithqal_grams`، والفضّة مئتا درهم × `zakat.dirham_grams`؛
 *      ونصابُ النقد (`zakat.nisab_naqd`) لا يُطلب إلا حيث يلزم.
 *    - بلغ (≥ 1) ⇐ ربعُ العشر من المعدود؛ وإن لم يكن خمسةُ أمثال المقدار عدداً صحيحاً استُشير
 *      `zakat.waqas_naqd` (الأخماس ⇒ يُعدّ ما بلغ خُمسَ نصابٍ كاملاً فقط).
 * ٢. **الزروع**: الجنس (`zakat.ajnas_zuru` إن اختلفت قيمُه لأوصافه) ← النصاب خمسةُ أوسق (`zakat.nisab_zuru`
 *    فيما دونها) ← العشرُ أو نصفُه أو ثلاثةُ أرباعه، وما بينها `zakat.saqy_mukhtalat`.
 * ٣. **الإبل والبقر والغنم** بجداولها (`Maqadir`) وأوجهها؛ المعلوفةُ `zakat.anam_malufa`.
 * ٤. **الركاز** الخُمس (`zakat.rikaz_nisab`). ٥. **الفطرة** صاعٌ لكلّ نفس (ومن البُرّ `zakat.fitr_burr`).
 *
 * ⛔ وجهٌ لم يُحسم ⇐ الصنفُ (أو الوعاءُ كلُّه) «موقوف» برمز الوجه؛ وغيرُ مربوطٍ بلا إذن ⇐ «غيرُ مربوط»؛
 * ومدخلٌ لازمٌ غائب ⇐ «ناقص». لا يُخترع شيءٌ من ذلك (INV-06).
 */
object Zakat {

    private val HALF = Kasr.of(1, 2)
    private val FIVE = Kasr.of(5)

    fun solve(input: ZakatInput, ikh: Ikhtiyar = Ikhtiyar()): ZakatResult {
        input.validate()
        val h = Hasim(ikh)
        val s = Sarf(input)
        val out = mutableListOf<SinfResult>()
        out += athman(input, h, s)
        input.zuru.forEachIndexed { i, z ->
            if (z.miqdar.isPositive) out += unit(h, Sinf.ZAR, i) { zar(z, i, input.awzan, h) }
        }
        if (input.ibil.adad > 0) out += unit(h, Sinf.IBIL) { ibil(input.ibil, input.haulTamm, h) }
        if (input.baqar.adad > 0) out += unit(h, Sinf.BAQAR) { baqar(input.baqar, input.haulTamm, h) }
        if (input.ghanam.adad > 0) out += unit(h, Sinf.GHANAM) { ghanam(input.ghanam, input.haulTamm, h) }
        if (input.rikaz.any { it.qadr.isPositive }) out += unit(h, Sinf.RIKAZ) { s.check(); rikaz(input, h, s) }
        if (input.nufus > 0) out += unit(h, Sinf.FITR) { fitr(input, h) }
        val rounded = out.map { it.copy(qimaMuqarraba = Taqrib.forUmla(it.qima, input.umla)) }
        val total = majmu(rounded)
        return ZakatResult(rounded, total, rounded.flatMapTo(LinkedHashSet()) { it.missing }, ikh, input.awzan, input.umla,
            Taqrib.forUmla(total, input.umla))
    }

    /** يحلّ بالمذاهب الأربعة جنباً إلى جنب (للمقارنة حيث يغيّر الخلافُ الناتج). */
    fun solveAll(input: ZakatInput, allowUnbound: Boolean = false, rabt: ZakatRabt = ZakatRabt.EMPTY): Map<Madhhab, ZakatResult> =
        Madhhab.entries.associateWith { solve(input, Ikhtiyar(it, allowUnbound = allowUnbound, rabt = rabt)) }

    private fun majmu(out: List<SinfResult>): Kasr? {
        val naqdi = out.filter { it.sinf in NAQDI }
        if (naqdi.any { it.hal == Hal.KHILAF_MAWQUF || it.hal == Hal.GHAYR_MARBUT || it.hal == Hal.NAQIS }) return null
        val wajib = naqdi.filter { it.hal == Hal.WAJIB }
        if (wajib.any { it.qima == null }) return null
        return wajib.map { it.qima!! }.sumKasr()
    }

    /** وحدةُ حسابٍ لصنفٍ واحد: ما رُفع من توقّفٍ يصير حالَ الصنف بوجهه أو نقصه. */
    private inline fun unit(h: Hasim, sinf: Sinf, index: Int = 0, block: () -> SinfResult): SinfResult {
        h.begin()
        return try {
            block().copy(awjuh = h.current())
        } catch (t: Tawaqquf) {
            SinfResult(sinf, index, t.hal, mawqufBi = t.wajh, missing = t.missing, awjuh = h.current())
        }
    }

    // ── ٠. العملات ──────────────────────────────────────────────────────────────────────
    /** محوّلُ المبالغ إلى عملة التقرير بأسعار المستخدم، بلا تخمين. */
    private class Sarf(private val input: ZakatInput) {
        /** أسعارُ صرفٍ ناقصةٌ لعملاتٍ مستعملةٍ فعلاً (مبلغٌ موجب). */
        val naqis: Set<String> = input.mabaligh
            .filter { it.qadr.isPositive && it.umla != null && it.umla != input.umla && it.umla !in input.sarf }
            .mapTo(sortedSetOf()) { "sarf.${it.umla}" }

        fun check() {
            if (naqis.isNotEmpty()) throw Tawaqquf(Hal.NAQIS, missing = naqis)
        }

        fun of(m: Mablagh): Kasr =
            if (m.umla == null || m.umla == input.umla || m.qadr.isZero) m.qadr else m.qadr * input.sarf.getValue(m.umla)

        fun sum(ms: List<Mablagh>): Kasr = ms.map(::of).sumKasr()
    }

    // ── ١. وعاءُ الأثمان ────────────────────────────────────────────────────────────────
    private enum class Jins { NAQD, DHAHAB, FIDDA }

    private class Comp(val sinf: Sinf, val index: Int, val jins: Jins, var counted: Kasr, var pure: Kasr)

    private fun price(j: Jins, input: ZakatInput, s: Sarf): Kasr? = (if (j == Jins.DHAHAB) input.asar.dhahab else input.asar.fidda)?.let(s::of)
    private fun priceKey(j: Jins) = if (j == Jins.DHAHAB) "asar.dhahab" else "asar.fidda"
    private fun needPrice(j: Jins, input: ZakatInput, s: Sarf): Kasr =
        price(j, input, s) ?: throw Tawaqquf(Hal.NAQIS, missing = setOf(priceKey(j)))

    /** وزنُ المثقال بالغرام بحسب وجهه (تقديرٌ لا نصّ). */
    private fun mithqal(h: Hasim): Kasr = Awjuh.MITHQAL_GRAM.getValue(h.get(Awjuh.MITHQAL_GRAMS))

    /** وزنُ الدرهم بالغرام بحسب وجهه. */
    private fun dirham(h: Hasim): Kasr =
        if (h.get(Awjuh.DIRHAM_GRAMS) == "G2_975") Kasr.parse("2.975") else mithqal(h) * Maqadir.DIRHAM_MIN_MITHQAL

    private fun nisabGram(j: Jins, h: Hasim): Kasr =
        if (j == Jins.DHAHAB) mithqal(h) * Maqadir.NISAB_DHAHAB_MITHQAL else dirham(h) * Maqadir.NISAB_FIDDA_DIRHAM

    private fun gram(q: Qita, h: Hasim): Kasr = q.wazn * when (q.wahda) {
        WahdaWazn.GRAM -> Kasr.ONE
        WahdaWazn.KG -> Maqadir.KG_GRAM
        WahdaWazn.OUNCE_TROY -> Maqadir.OUNCE_TROY_GRAM
        WahdaWazn.TOLA -> Maqadir.TOLA_GRAM
        WahdaWazn.MITHQAL -> mithqal(h)
    }

    /** نصابُ النقد والعروض بعملة التقرير: يُطلب وجهُه وأوزانُه وسعرُه حين يلزم فقط. */
    private fun nisabNaqd(input: ZakatInput, h: Hasim, s: Sarf): Kasr = when (h.get(Awjuh.NISAB_NAQD)) {
        "DHAHAB" -> nisabGram(Jins.DHAHAB, h) * needPrice(Jins.DHAHAB, input, s)
        "FIDDA" -> nisabGram(Jins.FIDDA, h) * needPrice(Jins.FIDDA, input, s)
        else -> {
            val miss = listOf(Jins.DHAHAB, Jins.FIDDA).filter { price(it, input, s) == null }.map(::priceKey).toSet()
            if (miss.isNotEmpty()) throw Tawaqquf(Hal.NAQIS, missing = miss)
            val g = nisabGram(Jins.DHAHAB, h) * price(Jins.DHAHAB, input, s)!!
            g.min(nisabGram(Jins.FIDDA, h) * price(Jins.FIDDA, input, s)!!)
        }
    }

    private fun athman(input: ZakatInput, h: Hasim, s: Sarf): List<SinfResult> {
        fun grams(q: List<Qita>) = q.map { it.wazn }.sumKasr()
        val present = buildList {
            if ((input.naqd + input.urud + input.daynMarju + input.daynGhayrMarju).any { it.qadr.isPositive }) add(Sinf.NAQD to 0)
            input.crypto.forEachIndexed { i, c -> if (c.qima.qadr.isPositive) add(Sinf.CRYPTO to i) }
            input.ashum.forEachIndexed { i, c -> if (c.qima.qadr.isPositive) add(Sinf.ASHUM to i) }
            if (grams(input.dhahab).isPositive) add(Sinf.DHAHAB to 0)
            if (grams(input.huliyDhahab).isPositive) add(Sinf.HULIY_DHAHAB to 0)
            if (grams(input.fidda).isPositive) add(Sinf.FIDDA to 0)
            if (grams(input.huliyFidda).isPositive) add(Sinf.HULIY_FIDDA to 0)
        }
        if (present.isEmpty()) return emptyList()
        if (!input.haulTamm) return present.map { (si, i) -> SinfResult(si, i, Hal.LA_ZAKAT, sabab = "haul") }
        h.begin()
        return try {
            s.check()
            athmanBody(input, present, h, s).map { it.copy(awjuh = h.current()) }
        } catch (t: Tawaqquf) {
            present.map { (si, i) -> SinfResult(si, i, t.hal, mawqufBi = t.wajh, missing = t.missing, awjuh = h.current()) }
        }
    }

    private fun athmanBody(input: ZakatInput, present: List<Pair<Sinf, Int>>, h: Hasim, s: Sarf): List<SinfResult> {
        val done = LinkedHashMap<Pair<Sinf, Int>, SinfResult>()
        fun has(si: Sinf) = present.any { it.first == si }
        // الحليّ
        val huliy = has(Sinf.HULIY_DHAHAB) || has(Sinf.HULIY_FIDDA)
        val huliyIn = huliy && h.get(Awjuh.HULIY) == "TAJIB"
        if (huliy && !huliyIn) {
            for (si in listOf(Sinf.HULIY_DHAHAB, Sinf.HULIY_FIDDA)) if (has(si)) done[si to 0] = SinfResult(si, hal = Hal.LA_ZAKAT, sabab = "huliy")
        }
        val pieces = buildList {
            if (has(Sinf.DHAHAB)) add(Triple(Sinf.DHAHAB, Jins.DHAHAB, input.dhahab))
            if (has(Sinf.HULIY_DHAHAB) && huliyIn) add(Triple(Sinf.HULIY_DHAHAB, Jins.DHAHAB, input.huliyDhahab))
            if (has(Sinf.FIDDA)) add(Triple(Sinf.FIDDA, Jins.FIDDA, input.fidda))
            if (has(Sinf.HULIY_FIDDA) && huliyIn) add(Triple(Sinf.HULIY_FIDDA, Jins.FIDDA, input.huliyFidda))
        }
        // المغشوش: لا يُستشار إلا إن غيّر المعدودَ (نقاوةٌ فوق النصف ودون الخالص)
        val mixed = pieces.any { (_, _, qs) -> qs.any { it.wazn.isPositive && it.naqawa.nisba > HALF && it.naqawa.nisba < Kasr.ONE } }
        val ghalib = mixed && h.get(Awjuh.MAGHSHUSH) == "GHALIB"
        // وزنُ المثقال لا يُطلب للتحويل إلا إن أُدخل بالمثقال وزنٌ موجب
        if (pieces.any { (_, _, qs) -> qs.any { it.wazn.isPositive && it.wahda == WahdaWazn.MITHQAL } }) mithqal(h)
        // النقدُ والعروضُ والديونُ المضمومة
        var cash = s.sum(input.naqd) + s.sum(input.urud)
        val marju = s.sum(input.daynMarju)
        if (marju.isPositive && h.get(Awjuh.DAYN_MARJU) == "YUZAKKA_AL_AN") cash += marju
        val ghayr = s.sum(input.daynGhayrMarju)
        if (ghayr.isPositive && h.get(Awjuh.DAYN_GHAYR_MARJU) == "YUZAKKA_AL_AN") cash += ghayr
        val comps = mutableListOf<Comp>()
        if (has(Sinf.NAQD)) {
            if (cash.isPositive) comps += Comp(Sinf.NAQD, 0, Jins.NAQD, cash, cash)
            else done[Sinf.NAQD to 0] = SinfResult(Sinf.NAQD, hal = Hal.LA_ZAKAT, sabab = "dayn_kharij")
        }
        // العملاتُ المشفّرة
        if (has(Sinf.CRYPTO)) {
            val way = h.get(Awjuh.CRYPTO)
            for ((si, i) in present.filter { it.first == Sinf.CRYPTO }) {
                val c = input.crypto[i]
                if (way == "BI_NIYYA" && !c.lilTijara) done[si to i] = SinfResult(si, i, Hal.LA_ZAKAT, sabab = "niyya")
                else s.of(c.qima).let { comps += Comp(si, i, Jins.NAQD, it, it) }
            }
        }
        // الأسهم
        if (has(Sinf.ASHUM)) {
            val way = h.get(Awjuh.ASHUM)
            for ((si, i) in present.filter { it.first == Sinf.ASHUM }) {
                val c = input.ashum[i]
                val v = when {
                    way == "URUD" || c.lilTijara -> s.of(c.qima)
                    else -> s.of(c.hissa ?: throw Tawaqquf(Hal.NAQIS, missing = setOf("ashum.hissa")))
                }
                if (v.isPositive) comps += Comp(si, i, Jins.NAQD, v, v)
                else done[si to i] = SinfResult(si, i, Hal.LA_ZAKAT, sabab = "hissa")
            }
        }
        for ((si, j, qs) in pieces) {
            var counted = Kasr.ZERO
            var pure = Kasr.ZERO
            for (q in qs) {
                val g = gram(q, h)
                val p = q.naqawa.nisba
                pure += g * p
                counted += if (ghalib && p > HALF) g else g * p
            }
            comps += Comp(si, 0, j, counted, pure)
        }
        // الدينُ الحالّ
        val debt = s.sum(input.daynAlayh)
        if (debt.isPositive && comps.isNotEmpty() && h.get(Awjuh.DAYN_YAMNA) == "YAMNA_FI_AL_ATHMAN") {
            var rest = debt
            for (c in comps) {
                if (!rest.isPositive) break
                val value = if (c.jins == Jins.NAQD) c.pure else c.pure * needPrice(c.jins, input, s)
                val take = rest.min(value)
                val factor = (value - take) / value
                c.counted *= factor
                c.pure *= factor
                rest -= take
            }
        }
        val live = comps.filter { it.counted.isPositive }
        comps.filter { !it.counted.isPositive }.forEach { done[it.sinf to it.index] = SinfResult(it.sinf, it.index, Hal.LA_ZAKAT, sabab = "dayn_istighraq") }
        // الأجناس والضمّ
        val genera = Jins.entries.filter { j -> live.any { it.jins == j } }
        val groups: List<List<Jins>> = when {
            genera.isEmpty() -> emptyList()
            genera.size == 1 -> listOf(genera)
            h.get(Awjuh.DAMM) == "LA_DAMM" -> genera.map { listOf(it) }
            else -> listOf(genera)
        }
        val multiMode = if (genera.size > 1) h.get(Awjuh.DAMM) else null
        for (g in groups) {
            val members = live.filter { it.jins in g }
            fun total(j: Jins) = members.filter { it.jins == j }.map { it.counted }.sumKasr()
            val units: Kasr
            val sabab: String
            val args: List<Kasr>
            if (g.size == 1) {
                val j = g[0]
                if (j == Jins.NAQD) {
                    val t = nisabNaqd(input, h, s)
                    units = total(j) / t; sabab = "qima"; args = listOf(total(j), t)
                } else {
                    val ng = nisabGram(j, h)
                    units = total(j) / ng; sabab = "wazn"; args = listOf(total(j), ng)
                }
            } else if (multiMode == "DAMM_BIL_AJZA") {
                var u = Kasr.ZERO
                for (j in g) u += if (j == Jins.NAQD) total(j) / nisabNaqd(input, h, s) else total(j) / nisabGram(j, h)
                units = u; sabab = "damm_ajza"; args = listOf(u)
            } else {
                val t = nisabNaqd(input, h, s)
                var v = Kasr.ZERO
                for (j in g) v += if (j == Jins.NAQD) total(j) else total(j) * needPrice(j, input, s)
                units = v / t; sabab = "damm_qima"; args = listOf(v, t)
            }
            val sargs = args.map { it.toString() }
            if (units < Kasr.ONE) {
                members.forEach { done[it.sinf to it.index] = SinfResult(it.sinf, it.index, Hal.DUNA_NISAB, nisab = false, sabab = sabab, sababArgs = sargs) }
                continue
            }
            var f = Kasr.ONE
            val five = units * FIVE
            if (!five.isInteger && h.get(Awjuh.WAQAS_NAQD) == "AKHMAS") f = Kasr.of(five.floor) / five
            val share = Maqadir.RUBU_AL_USHR * f
            for (c in members) {
                val (naw, qima, miss) = when (c.jins) {
                    Jins.NAQD -> Triple(Naw.NAQD, c.counted * share, emptySet())
                    else -> {
                        val p = price(c.jins, input, s)
                        Triple(if (c.jins == Jins.DHAHAB) Naw.DHAHAB_GHRAM else Naw.FIDDA_GHRAM,
                            p?.let { c.pure * share * it }, if (p == null) setOf(priceKey(c.jins)) else emptySet())
                    }
                }
                done[c.sinf to c.index] = SinfResult(c.sinf, c.index, Hal.WAJIB, nisab = true, sabab = sabab, sababArgs = sargs,
                    khiyarat = listOf(listOf(Wajib(naw, c.counted * share))), qima = qima, missing = miss)
            }
        }
        return present.map { done.getValue(it) }
    }

    // ── ٢. الزروع ───────────────────────────────────────────────────────────────────────
    private fun zar(z: Zar, i: Int, a: Awzan, h: Hasim): SinfResult {
        val byValue = mapOf("KULL_KHARIJ" to true, "QUT_MUDDAKHAR" to (z.qut && z.yuddakhar), "MAKIL_MUDDAKHAR" to (z.yukal && z.yuddakhar))
        val include = if (byValue.values.toSet().size == 1) byValue.values.first() else byValue.getValue(h.get(Awjuh.AJNAS_ZURU))
        if (!include) return SinfResult(Sinf.ZAR, i, Hal.LA_ZAKAT, sabab = "jins")
        val saa = if (z.wahda == Wahda.SAA) z.miqdar else z.miqdar / a.saaKg
        val nisab = Maqadir.NISAB_ZURU_SAA
        var reached: Boolean? = true
        var sabab = "awsuq"
        if (saa < nisab) {
            if (h.get(Awjuh.NISAB_ZURU) == "KHAMSAT_AWSUQ") {
                return SinfResult(Sinf.ZAR, i, Hal.DUNA_NISAB, nisab = false, sabab = "awsuq", sababArgs = listOf(saa.toString(), nisab.toString()))
            }
            reached = null; sabab = "la_nisab"
        }
        val p = z.bilaKulfa
        val rate = when {
            p == Kasr.ONE -> Maqadir.USHR
            p.isZero -> Maqadir.NISF_AL_USHR
            p == HALF -> Maqadir.THALATHAT_ARBA_AL_USHR
            h.get(Awjuh.SAQY_MUKHTALAT) == "AGHLAB" -> if (p > HALF) Maqadir.USHR else Maqadir.NISF_AL_USHR
            else -> p * Maqadir.USHR + (Kasr.ONE - p) * Maqadir.NISF_AL_USHR
        }
        val args = if (reached == true) listOf(saa, nisab, rate) else listOf(saa, rate)
        val naw = if (z.wahda == Wahda.SAA) Naw.SAA else Naw.KG
        return SinfResult(Sinf.ZAR, i, Hal.WAJIB, nisab = reached, sabab = sabab, sababArgs = args.map { it.toString() },
            khiyarat = listOf(listOf(Wajib(naw, z.miqdar * rate))))
    }

    // ── ٣. الأنعام ──────────────────────────────────────────────────────────────────────
    /** يُسقط الأنعامَ لحولٍ لم يتمّ أو علفٍ عند من لا يزكّيها؛ وإلا `null`. */
    private fun anamMani(sinf: Sinf, a: Anam, haul: Boolean, h: Hasim): SinfResult? = when {
        !haul -> SinfResult(sinf, hal = Hal.LA_ZAKAT, sabab = "haul")
        !a.saima && h.get(Awjuh.ANAM_MALUFA) == "LA_ZAKAT" -> SinfResult(sinf, hal = Hal.LA_ZAKAT, sabab = "malufa")
        else -> null
    }

    private fun wajib(vararg p: Pair<Naw, Int>) = p.filter { it.second > 0 }.map { Wajib(it.first, Kasr.of(it.second)) }

    /**
     * كلُّ تفكيكٍ للعدد إلى `x·a + y·b` يبلغ أقصى ما يُغطّى منه (والباقي وقص): البدائلُ المتساويةُ في
     * التغطية كلُّها (مئتا بعير: خمسُ بنات لبون أو أربعُ حقاق)، بترتيب `x` تصاعديّاً.
     */
    internal fun tafkik(n: Int, a: Int, na: Naw, b: Int, nb: Naw): List<List<Wajib>> {
        var best = -1
        val found = mutableListOf<Pair<Int, Int>>()
        for (x in 0..n / a) {
            val y = (n - x * a) / b
            val c = x * a + y * b
            if (c > best) { best = c; found.clear() }
            if (c == best) found += x to y
        }
        return found.map { (x, y) -> wajib(na to x, nb to y) }
    }

    private fun jadwal(sinf: Sinf, table: List<Maqadir.Hadd>, n: Int): SinfResult? = Maqadir.lookup(table, n)?.let {
        SinfResult(sinf, hal = Hal.WAJIB, nisab = true, sabab = "jadwal",
            sababArgs = listOf(n.toString(), it.min.toString(), it.max.toString()), khiyarat = listOf(it.wajib))
    }

    private fun dunaNisab(sinf: Sinf, n: Int, nisab: Int) =
        SinfResult(sinf, hal = Hal.DUNA_NISAB, nisab = false, sabab = "adad", sababArgs = listOf(n.toString(), nisab.toString()))

    private fun ibil(a: Anam, haul: Boolean, h: Hasim): SinfResult {
        anamMani(Sinf.IBIL, a, haul, h)?.let { return it }
        val n = a.adad
        if (n < Maqadir.NISAB_IBIL) return dunaNisab(Sinf.IBIL, n, Maqadir.NISAB_IBIL)
        jadwal(Sinf.IBIL, Maqadir.IBIL, n)?.let { return it }
        val k = when (h.get(Awjuh.IBIL_FAWQ_120)) {
            "ISTINAF" -> listOf(istinaf(n))
            "ARBAIN_KHAMSIN_MIN_130" -> if (n < 130) listOf(wajib(Naw.HIQQA to 2))
                else tafkik(n, Maqadir.IBIL_ARBAIN, Naw.BINT_LABUN, Maqadir.IBIL_KHAMSIN, Naw.HIQQA)
            else -> tafkik(n, Maqadir.IBIL_ARBAIN, Naw.BINT_LABUN, Maqadir.IBIL_KHAMSIN, Naw.HIQQA)
        }
        return SinfResult(Sinf.IBIL, hal = Hal.WAJIB, nisab = true, sabab = "fawq_120", sababArgs = listOf(n.toString()), khiyarat = k)
    }

    /**
     * استئنافُ الفريضة فيما زاد على العشرين ومئة: حقّتان، ثمّ في كلّ خمسٍ شاةٌ إلى خمسٍ وأربعين ومئة
     * فبنتُ مخاض، ثمّ ثلاثُ حقاقٍ في الخمسين ومئة؛ ثمّ يُستأنف في كلّ خمسين: شاةٌ في كلّ خمس، فبنتُ
     * مخاضٍ بخمسٍ وعشرين، فبنتُ لبونٍ بستٍّ وثلاثين، فحقّةٌ بستٍّ وأربعين.
     */
    private fun istinaf(n: Int): List<Wajib> {
        val (hiqaq, r, firstBand) = if (n < 150) Triple(2, n - 120, true) else Triple(n / 50, n % 50, false)
        return when {
            r < 5 -> wajib(Naw.HIQQA to hiqaq)
            r < 25 -> wajib(Naw.HIQQA to hiqaq, Naw.SHAT to r / 5)
            firstBand || r < 36 -> wajib(Naw.HIQQA to hiqaq, Naw.BINT_MAKHAD to 1)
            r < 46 -> wajib(Naw.HIQQA to hiqaq, Naw.BINT_LABUN to 1)
            else -> wajib(Naw.HIQQA to hiqaq + 1)
        }
    }

    private fun baqar(a: Anam, haul: Boolean, h: Hasim): SinfResult {
        anamMani(Sinf.BAQAR, a, haul, h)?.let { return it }
        val n = a.adad
        if (n < Maqadir.NISAB_BAQAR) return dunaNisab(Sinf.BAQAR, n, Maqadir.NISAB_BAQAR)
        if (n in 41..59 && h.get(Awjuh.AWQAS) == "HISAB") {
            val q = Kasr.ONE + Kasr.of((n - 40).toLong(), 40)
            return SinfResult(Sinf.BAQAR, hal = Hal.WAJIB, nisab = true, sabab = "awqas_hisab", sababArgs = listOf(n.toString()),
                khiyarat = listOf(listOf(Wajib(Naw.MUSINNA, q))))
        }
        jadwal(Sinf.BAQAR, Maqadir.BAQAR, n)?.let { return it }
        return SinfResult(Sinf.BAQAR, hal = Hal.WAJIB, nisab = true, sabab = "thalathin_arbain", sababArgs = listOf(n.toString()),
            khiyarat = tafkik(n, Maqadir.BAQAR_THALATHIN, Naw.TABI, Maqadir.BAQAR_ARBAIN, Naw.MUSINNA))
    }

    private fun ghanam(a: Anam, haul: Boolean, h: Hasim): SinfResult {
        anamMani(Sinf.GHANAM, a, haul, h)?.let { return it }
        val n = a.adad
        if (n < Maqadir.NISAB_GHANAM) return dunaNisab(Sinf.GHANAM, n, Maqadir.NISAB_GHANAM)
        jadwal(Sinf.GHANAM, Maqadir.GHANAM, n)?.let { return it }
        if (n < 400) {
            val k = if (h.get(Awjuh.GHANAM_301) == "ARBAA_BI_301") 4 else 3
            return SinfResult(Sinf.GHANAM, hal = Hal.WAJIB, nisab = true, sabab = "ghanam_301", sababArgs = listOf(n.toString()),
                khiyarat = listOf(wajib(Naw.SHAT to k)))
        }
        return SinfResult(Sinf.GHANAM, hal = Hal.WAJIB, nisab = true, sabab = "kull_mia", sababArgs = listOf(n.toString()),
            khiyarat = listOf(wajib(Naw.SHAT to n / Maqadir.GHANAM_MIA)))
    }

    // ── ٤. الركاز ٥. الفطرة ─────────────────────────────────────────────────────────────
    private fun rikaz(input: ZakatInput, h: Hasim, s: Sarf): SinfResult {
        val r = s.sum(input.rikaz)
        val khums = r * Maqadir.KHUMS
        if (h.get(Awjuh.RIKAZ_NISAB) == "LA_NISAB") {
            return SinfResult(Sinf.RIKAZ, hal = Hal.WAJIB, sabab = "khums", sababArgs = listOf(r.toString()),
                khiyarat = listOf(listOf(Wajib(Naw.NAQD, khums))), qima = khums)
        }
        val t = nisabNaqd(input, h, s)
        val args = listOf(r.toString(), t.toString())
        if (r < t) return SinfResult(Sinf.RIKAZ, hal = Hal.DUNA_NISAB, nisab = false, sabab = "khums_nisab", sababArgs = args)
        return SinfResult(Sinf.RIKAZ, hal = Hal.WAJIB, nisab = true, sabab = "khums_nisab", sababArgs = args,
            khiyarat = listOf(listOf(Wajib(Naw.NAQD, khums))), qima = khums)
    }

    private fun fitr(input: ZakatInput, h: Hasim): SinfResult {
        val q = if (input.fitrBurr && h.get(Awjuh.FITR_BURR) == "NISF_SAA") Maqadir.SAA_AL_FITR * HALF else Maqadir.SAA_AL_FITR
        return SinfResult(Sinf.FITR, hal = Hal.WAJIB, sabab = "fitr", sababArgs = listOf(input.nufus.toString(), q.toString()),
            khiyarat = listOf(listOf(Wajib(Naw.SAA, q * input.nufus))))
    }
}
