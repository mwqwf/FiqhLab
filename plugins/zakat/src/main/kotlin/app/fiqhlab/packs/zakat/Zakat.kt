package app.fiqhlab.packs.zakat

/**
 * محرّكُ حاسبة الزكاة (MZ · §ك): لكلّ صنفٍ هل بلغ النصاب ولماذا، والواجبُ قدراً ونوعاً، ومجموعُ
 * الواجب نقداً — بكسورٍ تامّة (`Kasr`) بلا تقريب ولا شبكة.
 *
 * **ترتيبُ الحساب** (ويطابقه التنفيذُ الثاني في `factory/fiqhlab_factory/zakat_diff.py` حرفاً بحرف، فلا
 * يُغيَّر أحدُهما بلا الآخر):
 *
 * ١. **وعاءُ الأثمان** — النقد والعروض (`NAQD`)، والذهب، وحليُّ الذهب، والفضّة، وحليُّ الفضّة:
 *    - لم يحُل الحول ⇐ كلُّها «لا زكاة» بسببه.
 *    - الحليّ (`zakat.huliy`) إن وُجد: تجب ⇐ يُعدّ مع جنسه؛ لا تجب ⇐ «لا زكاة».
 *    - المعدودُ من كلّ قطعة: خالصُها (الغرامُ × العيار)؛ وإن كان فيها ما عيارُه فوق النصف ودون الخالص
 *      استُشير `zakat.maghshush` (الغالبُ ⇒ يُعدّ وزنُها كلُّه). والقيمةُ نقداً على الخالص دائماً.
 *    - الدينُ المرجوُّ وغيرُ المرجوّ يُضمّان إلى النقد إن كان وجهُهما «يُزكّى الآن».
 *    - الدينُ الحالُّ (`zakat.dayn_yamna`) إن منع: يُخصم بالترتيب من النقد فالذهب فحليّه فالفضّة فحليّها،
 *      والمعدنُ بقيمة خالصه (فيلزم سعرُه)، ويُنقص المعدودُ بنسبة ما خُصم. ما استُغرق ⇐ «لا زكاة».
 *    - الأجناسُ الباقية (نقد · ذهب · فضّة): جنسٌ واحد ⇐ بنصابه؛ وأكثرُ ⇐ `zakat.damm_dhahab_fidda`:
 *      لا ضمّ ⇒ كلُّ جنسٍ وحده؛ بالأجزاء ⇒ مجموعُ «الأنصبة» (الذهبُ بوزنه/نصابه، والفضّةُ كذلك، والنقدُ
 *      بقيمته/نصاب النقد)؛ بالقيمة ⇒ (النقد + المعدودُ × السعر) / نصاب النقد.
 *    - نصابُ النقد (`zakat.nisab_naqd`) لا يُطلب إلا حيث يلزم: نصابُ الذهب وزناً × سعره، أو الفضّة،
 *      أو الأدنى منهما.
 *    - بلغ (≥ 1) ⇐ ربعُ العشر من المعدود؛ وإن لم يكن خمسةُ أمثال المقدار عدداً صحيحاً استُشير
 *      `zakat.waqas_naqd` (الأخماس ⇒ يُعدّ ما بلغ خُمسَ نصابٍ كاملاً فقط).
 * ٢. **الزروع**: الجنس (`zakat.ajnas_zuru` إن اختلفت قيمُه لأوصافه) ← النصاب خمسةُ أوسق (`zakat.nisab_zuru`
 *    فيما دونها) ← العشرُ أو نصفُه أو ثلاثةُ أرباعه، وما بينها `zakat.saqy_mukhtalat`.
 * ٣. **الإبل والبقر والغنم** بجداولها (`Maqadir`) وأوجهها؛ المعلوفةُ `zakat.anam_malufa`.
 * ٤. **الركاز** الخُمس (`zakat.rikaz_nisab`). ٥. **الفطرة** صاعٌ لكلّ نفس (ومن البُرّ `zakat.fitr_burr`).
 *
 * ⛔ وجهٌ لم يُحسم ⇐ الصنفُ (أو الوعاءُ كلُّه) «موقوف» برمز الوجه؛ وغيرُ مربوطٍ بلا إذن ⇐ «غيرُ مربوط»؛
 * وسعرٌ لازمٌ غائب ⇐ «ناقص». لا يُخترع شيءٌ من ذلك (INV-06).
 */
object Zakat {

    private val HALF = Kasr.of(1, 2)
    private val FIVE = Kasr.of(5)

    fun solve(input: ZakatInput, ikh: Ikhtiyar = Ikhtiyar()): ZakatResult {
        input.validate()
        val h = Hasim(ikh)
        val out = mutableListOf<SinfResult>()
        out += athman(input, h)
        input.zuru.forEachIndexed { i, z ->
            if (z.miqdar.isPositive) out += unit(h, Sinf.ZAR, i) { zar(z, i, input.awzan, h) }
        }
        if (input.ibil.adad > 0) out += unit(h, Sinf.IBIL) { ibil(input.ibil, input.haulTamm, h) }
        if (input.baqar.adad > 0) out += unit(h, Sinf.BAQAR) { baqar(input.baqar, input.haulTamm, h) }
        if (input.ghanam.adad > 0) out += unit(h, Sinf.GHANAM) { ghanam(input.ghanam, input.haulTamm, h) }
        if (input.rikaz.isPositive) out += unit(h, Sinf.RIKAZ) { rikaz(input, h) }
        if (input.nufus > 0) out += unit(h, Sinf.FITR) { fitr(input, h) }
        return ZakatResult(out, majmu(out), out.flatMapTo(LinkedHashSet()) { it.missing }, ikh, input.awzan)
    }

    /** يحلّ بالمذاهب الأربعة جنباً إلى جنب (للمقارنة حيث يغيّر الخلافُ الناتج). */
    fun solveAll(input: ZakatInput, allowUnbound: Boolean = false): Map<Madhhab, ZakatResult> =
        Madhhab.entries.associateWith { solve(input, Ikhtiyar(it, allowUnbound = allowUnbound)) }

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

    // ── ١. وعاءُ الأثمان ────────────────────────────────────────────────────────────────
    private enum class Jins { NAQD, DHAHAB, FIDDA }

    private class Comp(val sinf: Sinf, val jins: Jins, var counted: Kasr, var pure: Kasr)

    private fun grams(q: List<Qita>) = q.map { it.gram }.sumKasr()
    private fun purity(q: Qita, jins: Jins) = Kasr.of(q.iyar.toLong(), if (jins == Jins.DHAHAB) 24L else 1000L)

    private fun nisabGram(j: Jins, a: Awzan) = if (j == Jins.DHAHAB) Maqadir.nisabDhahabGram(a) else Maqadir.nisabFiddaGram(a)
    private fun price(j: Jins, asar: Asar) = if (j == Jins.DHAHAB) asar.dhahab else asar.fidda
    private fun priceKey(j: Jins) = if (j == Jins.DHAHAB) "asar.dhahab" else "asar.fidda"
    private fun needPrice(j: Jins, asar: Asar): Kasr = price(j, asar) ?: throw Tawaqquf(Hal.NAQIS, missing = setOf(priceKey(j)))

    /** نصابُ النقد والعروض بالعملة: يُطلب وجهُه وسعرُه حين يلزم فقط. */
    private fun nisabNaqd(input: ZakatInput, h: Hasim): Kasr {
        val a = input.awzan
        return when (h.get(Awjuh.NISAB_NAQD)) {
            "DHAHAB" -> Maqadir.nisabDhahabGram(a) * needPrice(Jins.DHAHAB, input.asar)
            "FIDDA" -> Maqadir.nisabFiddaGram(a) * needPrice(Jins.FIDDA, input.asar)
            else -> {
                val miss = listOf(Jins.DHAHAB, Jins.FIDDA).filter { price(it, input.asar) == null }.map(::priceKey).toSet()
                if (miss.isNotEmpty()) throw Tawaqquf(Hal.NAQIS, missing = miss)
                (Maqadir.nisabDhahabGram(a) * input.asar.dhahab!!).min(Maqadir.nisabFiddaGram(a) * input.asar.fidda!!)
            }
        }
    }

    private fun athman(input: ZakatInput, h: Hasim): List<SinfResult> {
        val cashIn = input.naqd + input.urud + input.daynMarju + input.daynGhayrMarju
        val present = buildList {
            if (cashIn.isPositive) add(Sinf.NAQD)
            if (grams(input.dhahab).isPositive) add(Sinf.DHAHAB)
            if (grams(input.huliyDhahab).isPositive) add(Sinf.HULIY_DHAHAB)
            if (grams(input.fidda).isPositive) add(Sinf.FIDDA)
            if (grams(input.huliyFidda).isPositive) add(Sinf.HULIY_FIDDA)
        }
        if (present.isEmpty()) return emptyList()
        if (!input.haulTamm) return present.map { SinfResult(it, hal = Hal.LA_ZAKAT, sabab = "haul") }
        h.begin()
        return try {
            athmanBody(input, present, h).map { it.copy(awjuh = h.current()) }
        } catch (t: Tawaqquf) {
            present.map { SinfResult(it, hal = t.hal, mawqufBi = t.wajh, missing = t.missing, awjuh = h.current()) }
        }
    }

    private fun athmanBody(input: ZakatInput, present: List<Sinf>, h: Hasim): List<SinfResult> {
        val done = LinkedHashMap<Sinf, SinfResult>()
        // الحليّ
        val huliy = Sinf.HULIY_DHAHAB in present || Sinf.HULIY_FIDDA in present
        val huliyIn = huliy && h.get(Awjuh.HULIY) == "TAJIB"
        if (huliy && !huliyIn) {
            for (s in listOf(Sinf.HULIY_DHAHAB, Sinf.HULIY_FIDDA)) if (s in present) done[s] = SinfResult(s, hal = Hal.LA_ZAKAT, sabab = "huliy")
        }
        val pieces = buildList {
            if (Sinf.DHAHAB in present) add(Triple(Sinf.DHAHAB, Jins.DHAHAB, input.dhahab))
            if (Sinf.HULIY_DHAHAB in present && huliyIn) add(Triple(Sinf.HULIY_DHAHAB, Jins.DHAHAB, input.huliyDhahab))
            if (Sinf.FIDDA in present) add(Triple(Sinf.FIDDA, Jins.FIDDA, input.fidda))
            if (Sinf.HULIY_FIDDA in present && huliyIn) add(Triple(Sinf.HULIY_FIDDA, Jins.FIDDA, input.huliyFidda))
        }
        // المغشوش: لا يُستشار إلا إن غيّر المعدودَ (عيارٌ فوق النصف ودون الخالص)
        val mixed = pieces.any { (_, j, qs) -> qs.any { it.gram.isPositive && purity(it, j) > HALF && purity(it, j) < Kasr.ONE } }
        val ghalib = mixed && h.get(Awjuh.MAGHSHUSH) == "GHALIB"
        // النقدُ والعروضُ والديونُ المضمومة
        var cash = input.naqd + input.urud
        if (input.daynMarju.isPositive && h.get(Awjuh.DAYN_MARJU) == "YUZAKKA_AL_AN") cash += input.daynMarju
        if (input.daynGhayrMarju.isPositive && h.get(Awjuh.DAYN_GHAYR_MARJU) == "YUZAKKA_AL_AN") cash += input.daynGhayrMarju
        val comps = mutableListOf<Comp>()
        if (Sinf.NAQD in present) {
            if (cash.isPositive) comps += Comp(Sinf.NAQD, Jins.NAQD, cash, cash)
            else done[Sinf.NAQD] = SinfResult(Sinf.NAQD, hal = Hal.LA_ZAKAT, sabab = "dayn_kharij")
        }
        for ((s, j, qs) in pieces) {
            var counted = Kasr.ZERO
            var pure = Kasr.ZERO
            for (q in qs) {
                val p = purity(q, j)
                pure += q.gram * p
                counted += if (ghalib && p > HALF) q.gram else q.gram * p
            }
            comps += Comp(s, j, counted, pure)
        }
        // الدينُ الحالّ
        if (input.daynAlayh.isPositive && comps.isNotEmpty() && h.get(Awjuh.DAYN_YAMNA) == "YAMNA_FI_AL_ATHMAN") {
            var rest = input.daynAlayh
            for (c in comps) {
                if (!rest.isPositive) break
                val value = if (c.jins == Jins.NAQD) c.pure else c.pure * needPrice(c.jins, input.asar)
                val take = rest.min(value)
                val factor = (value - take) / value
                c.counted *= factor
                c.pure *= factor
                rest -= take
            }
        }
        val live = comps.filter { it.counted.isPositive }
        comps.filter { !it.counted.isPositive }.forEach { done[it.sinf] = SinfResult(it.sinf, hal = Hal.LA_ZAKAT, sabab = "dayn_istighraq") }
        // الأجناس والضمّ
        val genera = Jins.entries.filter { j -> live.any { it.jins == j } }
        val groups: List<List<Jins>> = when {
            genera.isEmpty() -> emptyList()
            genera.size == 1 -> listOf(genera)
            h.get(Awjuh.DAMM) == "LA_DAMM" -> genera.map { listOf(it) }
            else -> listOf(genera)
        }
        val multiMode = if (genera.size > 1) h.get(Awjuh.DAMM) else null
        val a = input.awzan
        for (g in groups) {
            val members = live.filter { it.jins in g }
            fun total(j: Jins) = members.filter { it.jins == j }.map { it.counted }.sumKasr()
            val units: Kasr
            val sabab: String
            val args: List<Kasr>
            if (g.size == 1) {
                val j = g[0]
                if (j == Jins.NAQD) {
                    val t = nisabNaqd(input, h)
                    units = total(j) / t; sabab = "qima"; args = listOf(total(j), t)
                } else {
                    val ng = nisabGram(j, a)
                    units = total(j) / ng; sabab = "wazn"; args = listOf(total(j), ng)
                }
            } else if (multiMode == "DAMM_BIL_AJZA") {
                var u = Kasr.ZERO
                for (j in g) u += if (j == Jins.NAQD) total(j) / nisabNaqd(input, h) else total(j) / nisabGram(j, a)
                units = u; sabab = "damm_ajza"; args = listOf(u)
            } else {
                val t = nisabNaqd(input, h)
                var v = Kasr.ZERO
                for (j in g) v += if (j == Jins.NAQD) total(j) else total(j) * needPrice(j, input.asar)
                units = v / t; sabab = "damm_qima"; args = listOf(v, t)
            }
            val sargs = args.map { it.toString() }
            if (units < Kasr.ONE) {
                members.forEach { done[it.sinf] = SinfResult(it.sinf, hal = Hal.DUNA_NISAB, nisab = false, sabab = sabab, sababArgs = sargs) }
                continue
            }
            var f = Kasr.ONE
            val five = units * FIVE
            if (!five.isInteger && h.get(Awjuh.WAQAS_NAQD) == "AKHMAS") f = Kasr.of(five.floor) / five
            for (c in members) {
                val share = Maqadir.RUBU_AL_USHR * f
                val (naw, qima, miss) = when (c.jins) {
                    Jins.NAQD -> Triple(Naw.NAQD, c.counted * share, emptySet())
                    else -> {
                        val p = price(c.jins, input.asar)
                        Triple(if (c.jins == Jins.DHAHAB) Naw.DHAHAB_GHRAM else Naw.FIDDA_GHRAM,
                            p?.let { c.pure * share * it }, if (p == null) setOf(priceKey(c.jins)) else emptySet())
                    }
                }
                done[c.sinf] = SinfResult(c.sinf, hal = Hal.WAJIB, nisab = true, sabab = sabab, sababArgs = sargs,
                    khiyarat = listOf(listOf(Wajib(naw, c.counted * share))), qima = qima, missing = miss)
            }
        }
        return present.map { done[it]!! }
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
    private fun rikaz(input: ZakatInput, h: Hasim): SinfResult {
        val r = input.rikaz
        val khums = r * Maqadir.KHUMS
        if (h.get(Awjuh.RIKAZ_NISAB) == "LA_NISAB") {
            return SinfResult(Sinf.RIKAZ, hal = Hal.WAJIB, sabab = "khums", sababArgs = listOf(r.toString()),
                khiyarat = listOf(listOf(Wajib(Naw.NAQD, khums))), qima = khums)
        }
        val t = nisabNaqd(input, h)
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
