package app.fiqhlab.packs.faraid

import java.math.BigInteger

/**
 * وصيّةٌ بمبلغٍ مرسَل (دراهمَ معدودة) بالوحدة الصغرى للعملة.
 *
 * `to`: صنفُ القريب الموصى له إن كان من أقارب الميّت المذكورين في التركة، و`null` للأجنبيّ
 * (جهةُ برٍّ، صديق…). ⭐ و«الوارث» يُعرف **عند الموت لا عند الوصية**: قريبٌ محجوبٌ أو ساقطٌ في
 * هذه المسألة بهذا المذهب ليس وارثاً، فوصيّتُه كوصيّة الأجنبيّ في حدود الثلث. فالجدّةُ لأبٍ مع
 * الأب وارثةٌ عند الحنابلة محجوبةٌ عند غيرهم، والوصيّةُ لها تتبع ذلك (المسألة نفسُها تُحلّ أولاً).
 */
data class Wasiyya(val amount: BigInteger, val to: Heir? = null) {
    init {
        require(amount.signum() >= 0) { "وصيّةٌ سالبة" }
    }
}

/**
 * التركةُ بالمبلغ (MW.1 · P-015 §ب A1–A3 · D-144): كلُّ المبالغ أعدادٌ صحيحةٌ **بالوحدة الصغرى**
 * للعملة (هللة، قرش، فلس، سنت…) فلا كسرَ في المُدخَل ولا فاصلةَ عائمة.
 *
 * - `gross`: التركةُ الإجماليّة يوم الموت.
 * - `minorPerMajor`: عددُ الوحدات الصغرى في الوحدة الكبرى (100 للريال والجنيه، 1000 للدينار
 *   الكويتيّ والأردنيّ، 1 لما لا كسرَ له). للعرض وحده؛ الحسابُ كلُّه بالصغرى.
 * - `funeral`: مؤنُ التجهيز (الغسل والكفن والحمل والدفن) بالمعروف.
 * - `debts`: الديونُ **المرسلة في الذمّة** (للآدميّين ولله كالزكاة الواجبة جملةً واحدة).
 * - `securedDebts`: الديونُ **المتعلّقة بعين التركة** (كالمرهون بها). تقديمُها على التجهيز أو
 *   تأخيرُها عنه خلافٌ بين المذاهب؛ فإن كفت التركةُ التجهيزَ وهذه الديون معاً لم يؤثّر الترتيبُ فتُقضى
 *   كسائر الدين، وإلا رُتّبت بالمذهب المسمّى (`TarikaCode.daynBiAynOrder`، D-227)، وبلا مذهبٍ أو عند
 *   الحنفيّة (لا نصَّ لهم في المخزن) **أُعلنت** `TarikaUnsupported.DAYN_BI_AYN` ولم يُقسَم شيء.
 * - `wasaya`: الوصايا بمبالغها.
 */
data class Tarika(
    val gross: BigInteger,
    val minorPerMajor: Long = 100,
    val funeral: BigInteger = BigInteger.ZERO,
    val debts: BigInteger = BigInteger.ZERO,
    val wasaya: List<Wasiyya> = emptyList(),
    val securedDebts: BigInteger = BigInteger.ZERO,
) {
    init {
        require(gross.signum() >= 0) { "تركةٌ سالبة" }
        require(minorPerMajor > 0) { "وحدةٌ صغرى غير موجبة" }
        require(funeral.signum() >= 0 && debts.signum() >= 0 && securedDebts.signum() >= 0) { "حقٌّ سالب" }
    }

    /** المبلغُ نفسُه مضروباً في `k` (لخاصّيّة الثبات A6). */
    fun scaled(k: BigInteger) = copy(
        gross = gross * k, funeral = funeral * k, debts = debts * k, securedDebts = securedDebts * k,
        wasaya = wasaya.map { it.copy(amount = it.amount * k) },
    )
}

/** رموزُ خطوات قسمة التركة (L0 لا نصوص، INV-11): كلٌّ مفتاحُ نصٍّ في الحزمة عند العرض (MW.7). */
object TarikaCode {
    const val TAJHIZ = "tarika:tajhiz"                                   // أُخرجت مؤنُ التجهيز أولاً
    const val TAJHIZ_LA_YAKFI = "tarika:al_tarika_la_takfi_al_tajhiz"   // لم تكفِ التركةُ التجهيزَ: الباقي على مَن تلزمه نفقته لا على التركة
    const val DAYN = "tarika:dayn"                                       // ثم قُضيت الديون
    const val ISTIGHRAQ = "tarika:istighraq_al_dayn"                     // استغرق الدينُ ما بقي: لا وصيّةَ ولا إرث
    const val WASIYYA = "tarika:wasiyya_fi_hadd_al_thuluth"              // نُفّذت الوصايا لغير وارثٍ في حدود ثلث الباقي
    const val WASIYYA_MUHASSA = "tarika:wasaya_tatahassas_al_thuluth"    // زادت الوصايا على الثلث فتحاصّته بنسبة مبالغها
    const val WASIYYA_ZAIDA = "tarika:wasiyya_zaida_mawqufa_ala_al_ijaza" // وما زاد على الثلث موقوفٌ على إجازة الورثة: يُعلن ولا يُفترض
    const val IRTH = "tarika:irth"                                       // ثم قُسم الباقي على الورثة بالحلّ

    /**
     * ⛔ **الوصيّةُ لوارثٍ: خلافٌ يُحكى ولا يُحسم.** الحديثُ «لا وصيّةَ لوارث»، والجمهورُ على أنها
     * موقوفةٌ على إجازة سائر الورثة، وقيل باطلةٌ ولو أجازوها (المغني، كتاب الوصايا). فلا تُنفَّذ
     * هنا ولا تُلغى: **تُوقَف** ويُعلن رمزُ موضعها، ويُبيَّن ما يكون لو رُدّت.
     */
    const val WASIYYA_LI_WARITH = "khilaf:al_wasiyya_li_warith"

    /**
     * ⛔ **ترتيبُ الدين المتعلّق بعين التركة مع مؤن التجهيز** حين لا تكفيهما التركةُ معاً (D-227) — خلافٌ
     * بين المذاهب يُحسم بالمذهب المسمّى وحده، ولا يُحسم بلا مذهب (`TarikaUnsupported.DAYN_BI_AYN`):
     * - `DAYN_AL_AYN_QABLA_AL_TAJHIZ` (المالكيّة والشافعيّة): يُخرج الحقُّ المتعلّق بالعين أوّلاً ثم التجهيزُ
     *   ممّا بقي — «يخرج من تركة الميت حقٌّ تعلّق بعينٍ كالمرهون … ثم مؤن تجهيزه» (الخرشي ص198)، و«فيقدّم
     *   الحقُّ المتعلّق بعين التركة على مؤن التجهيز خلافاً للحنابلة» (حاشية الباجوري ص44).
     * - `AL_TAJHIZ_QABLA_DAYN_AL_AYN` (الحنابلة): «بُدئ بتكفينه وتجهيزه مقدّماً على ما سواه» (الشرح الكبير ص4).
     * ⛔ والحنفيّة: لا نصَّ لهم في هذا في المخزن ⇒ يبقى `DAYN_BI_AYN` معلَناً (INV-06).
     * والرمزان في `claims/faraid/khilaf_map.jsonl` بلا ربطٍ بسببٍ مكتوب حتى يُستخرج قولٌ ≥R2 لكلّ مذهب.
     */
    const val DAYN_AL_AYN_QABLA_AL_TAJHIZ = "khilaf:dayn_al_ayn_qabla_al_tajhiz"
    const val AL_TAJHIZ_QABLA_DAYN_AL_AYN = "khilaf:al_tajhiz_qabla_dayn_al_ayn"

    /** أيُّ الحقّين يُقدَّم في هذا المذهب حين يتزاحمان؟ `null`: لا مذهبَ أو لا نصّ ⇒ يُعلن `DAYN_BI_AYN`. */
    fun daynBiAynOrder(madhhab: Madhhab?): String? = when (madhhab) {
        Madhhab.MALIKI, Madhhab.SHAFII -> DAYN_AL_AYN_QABLA_AL_TAJHIZ
        Madhhab.HANBALI -> AL_TAJHIZ_QABLA_DAYN_AL_AYN
        Madhhab.HANAFI, null -> null
    }
}

/** ما لا تُقسَم فيه التركةُ بالمبلغ بعدُ: يُعلن برمزه ولا يُقرَّب (A7). */
enum class TarikaUnsupported {
    /** دينٌ متعلّقٌ بعين التركة والتركةُ لا تكفيه مع التجهيز: أيُّهما يُقدَّم؟ بلا مذهبٍ أو عند الحنفيّة (لا نصّ) يُعلن. */
    DAYN_BI_AYN,

    /**
     * وصيّةٌ زائدةٌ على الثلث (أو لوارث) وفي المسألة فاضلٌ لبيت المال (مشهور مالك والشافعي): مَن يُجيز
     * عن بيت المال؟ لم يُربط بموضعه بعد، فلا يُقسَم الموقوف صامتاً.
     */
    WASIYYA_MAA_BAYT_AL_MAL,
}

/**
 * قسمةُ التركة بالمبلغ. **كلُّ مبلغٍ هنا كسرٌ دقيقٌ بالوحدة الصغرى** (`BigFraction`)، و:
 *
 * `funeralPaid + debtsPaid + Σ wasayaExecuted + mawquf + heritable = gross` (حين لا امتناع)،
 * و`heritable = Σ byHeir + baytAlMal` — مساواةً تامّةً لا تقريباً (A2).
 *
 * `perHead` نصيبُ الرأس الواحد من كلّ صنف، و`byHeir` نصيبُ الصنف كلّه (`perHead × عدده`).
 * و`refusedPerHead`/`refusedBaytAlMal`: ما يُضاف إلى كلٍّ **إن رُدّ الموقوفُ كلُّه** فرجع إرثاً.
 */
data class TarikaResult(
    val tarika: Tarika,
    val solution: Solution? = null,
    val unsupported: TarikaUnsupported? = null,
    val funeralPaid: BigInteger = BigInteger.ZERO,
    /** ما لم تكفه التركةُ من التجهيز: ليس على التركة (بل على مَن تلزمه النفقة)، يُعلن. */
    val funeralUnpaid: BigInteger = BigInteger.ZERO,
    val debtsPaid: BigInteger = BigInteger.ZERO,
    /** ما بقي من الدين بعد استغراق التركة: لا يُطالَب به الورثةُ من أموالهم، يُعلن. */
    val debtsUnpaid: BigInteger = BigInteger.ZERO,
    /** الباقي بعد التجهيز والدين: منه يُحسب الثلث. */
    val baqi: BigInteger = BigInteger.ZERO,
    val thuluth: BigFraction = BigFraction.ZERO,
    /** المنفَّذُ من كلّ وصيّةٍ بترتيب `tarika.wasaya`. */
    val wasayaExecuted: List<BigFraction> = emptyList(),
    /** الموقوفُ من كلّ وصيّةٍ على إجازة الورثة بترتيب `tarika.wasaya` (الزائدُ على الثلث، والوصيّةُ لوارث كلُّها). */
    val wasayaMawquf: List<BigFraction> = emptyList(),
    val heritable: BigFraction = BigFraction.ZERO,
    val perHead: Map<Heir, BigFraction> = emptyMap(),
    val byHeir: Map<Heir, BigFraction> = emptyMap(),
    /** عددُ رؤوس كلّ صنفٍ وارث (من التركة نفسها). */
    val heads: Map<Heir, Int> = emptyMap(),
    val baytAlMal: BigFraction = BigFraction.ZERO,
    val refusedPerHead: Map<Heir, BigFraction> = emptyMap(),
    val refusedBaytAlMal: BigFraction = BigFraction.ZERO,
    /** استغرق الدينُ التركة: **لا إرث** (لا أصفارٌ صامتة لكلّ وارث). */
    val istighraq: Boolean = false,
    /** خطواتُ القسمة ورموزُ ما أُعلن (`TarikaCode`)، بترتيبها. */
    val codes: List<String> = emptyList(),
) {
    /** قُسمت التركة: لا امتناعَ من الحلّال ولا من طبقة المبلغ. والاستغراقُ قسمةٌ تامّة (لا إرث). */
    val solved get() = unsupported == null && (istighraq || solution?.solved == true)
    val mawquf: BigFraction get() = wasayaMawquf.sumExact()
    val wasayaTotal: BigFraction get() = wasayaExecuted.sumExact()

    /** حارسُ A2: مجموعُ كلّ ما خرج من التركة = الإجماليّ، بلا باقٍ ضائع. */
    fun accounted(): BigFraction =
        BigFraction.of(funeralPaid + debtsPaid) + wasayaTotal + mawquf + byHeir.values.sumExact() + baytAlMal

    /**
     * الوحداتُ الصغرى التي لا تنقسم عند الصرف: مجموعُ كسور الوحدة **في نصيب كلّ رأسٍ** (فكلُّ
     * رأسٍ يُصرف له وحده) وفي بيت المال — عددٌ صحيحٌ حين يكون الموروث صحيحاً. ⛔ **يُعرض ولا يُوزَّع**: لا يُعطى لأحدٍ بالتقريب
     * ولا يُسقَط؛ والأنصبةُ نفسُها تبقى كسوراً صريحة («3 و1/7»).
     */
    fun undividedMinor(): BigFraction =
        perHead.entries.map { (h, v) -> v.rest * (heads[h] ?: 0).toLong() }.sumExact() + baytAlMal.rest
}

/**
 * ترتيبُ الحقوق المتعلّقة بالتركة ثم الإرث (MW.1 · P-015 A3):
 *
 * ١. **مؤنُ التجهيز** أوّلاً من رأس المال؛ فإن لم تكفِ التركةُ أُعلن الباقي ولم يُحمَّل عليها.
 *    ⛔ إلا أن يزاحمها دينٌ متعلّقٌ بعين التركة فلا تكفيهما: فعند المالكيّة والشافعيّة يُقضى المتعلّقُ بالعين
 *    قبلها (`TarikaCode.DAYN_AL_AYN_QABLA_AL_TAJHIZ`)، وعند الحنابلة بعدها (`AL_TAJHIZ_QABLA_DAYN_AL_AYN`)،
 *    وبلا مذهبٍ أو عند الحنفيّة يُعلن `DAYN_BI_AYN` (D-227).
 * ٢. **الديون** من الباقي؛ فإن استغرقته ⇐ **لا وصيّةَ ولا إرث** (`istighraq`)، ويُعلن ما بقي من
 *    الدين. ⛔ والمسألةُ نفسُها لا تُحلّ حينئذٍ أصلاً: الاستغراقُ يمنع الإرثَ أيّاً كان الورثة.
 * ٣. **الوصايا لغير وارث** في حدود **ثلث الباقي بعد التجهيز والدين** — الثلثُ كسرٌ دقيق لا يُقرَّب
 *    إلى الوحدة الصغرى. فإن زادت تحاصّت الثلثَ بنسبة مبالغها (والمبالغُ المرسلة يُضرب بها كلِّها
 *    عند الجميع، ومنها استثنى أبو حنيفة أصلَه في الوصيّة بأكثر من الثلث)، **وما زاد موقوفٌ على
 *    إجازة الورثة: يُعلن ولا يُفترض** — فلا يُعطى للموصى له ولا للورثة، بل يُبيَّن ما يكون لكلٍّ
 *    إن رُدّ.
 * ٤. **الوصيّةُ لوارثٍ** (عند الموت): خلافٌ يُحكى (`TarikaCode.WASIYYA_LI_WARITH`)، موقوفةٌ كلُّها
 *    ولا تدخل في حساب الثلث.
 * ٥. **الإرث**: الباقي يُقسم بسهام الحلّال القائم (`Faraid.solve`) بلا تغيير فيه:
 *    نصيبُ الرأس = الموروث × سهمُ الرأس ÷ المصحّ، كسراً دقيقاً.
 */
object TarikaSolver {

    fun solve(estate: Estate, tarika: Tarika, madhhab: Madhhab? = null): TarikaResult {
        Faraid.validate(estate)
        val codes = mutableListOf<String>()
        val gross = tarika.gross
        val zero = BigInteger.ZERO

        // ── الدينُ المتعلّق بالعين حين يزاحم التجهيز: يُرتَّب بالمذهب المسمّى، وإلا يُعلن ولا يُرجَّح (D-227) ──
        // ⛔ ولا تزاحمَ بلا تجهيز: دينٌ بالعين وحده يزيد على التركة استغراقٌ لا موضعُ خلاف (D-236)
        val clash = tarika.securedDebts.signum() > 0 && tarika.funeral.signum() > 0 && tarika.funeral + tarika.securedDebts > gross
        val order = if (clash) TarikaCode.daynBiAynOrder(madhhab) else null
        if (clash && order == null) return TarikaResult(tarika, unsupported = TarikaUnsupported.DAYN_BI_AYN)
        if (order != null) codes += order
        // المتعلّقُ بالعين قبل التجهيز (المالكيّة والشافعيّة): يُقضى من رأس المال أوّلاً، والتجهيزُ ممّا بقي
        val ayn = if (order == TarikaCode.DAYN_AL_AYN_QABLA_AL_TAJHIZ) tarika.securedDebts.min(gross) else BigInteger.ZERO
        if (ayn.signum() > 0) codes += TarikaCode.DAYN

        // ── ١. التجهيز ──
        val funeralPaid = tarika.funeral.min(gross - ayn)
        val funeralUnpaid = tarika.funeral - funeralPaid
        if (funeralPaid.signum() > 0) codes += TarikaCode.TAJHIZ
        if (funeralUnpaid.signum() > 0) codes += TarikaCode.TAJHIZ_LA_YAKFI
        val afterFuneral = gross - ayn - funeralPaid

        // ── ٢. الدين (المرسلُ والمتعلّقُ بالعين سواءٌ بعد التجهيز إذا كفت التركةُ الاثنين) ──
        val debts = tarika.debts + tarika.securedDebts
        val rest = (debts - ayn).min(afterFuneral)
        val debtsPaid = ayn + rest
        val debtsUnpaid = debts - debtsPaid
        if (rest.signum() > 0 && TarikaCode.DAYN !in codes) codes += TarikaCode.DAYN
        val baqi = afterFuneral - rest
        val base = TarikaResult(
            tarika, funeralPaid = funeralPaid, funeralUnpaid = funeralUnpaid,
            debtsPaid = debtsPaid, debtsUnpaid = debtsUnpaid, baqi = baqi,
        )
        // لم يبقَ شيء: إن كان بسبب الدين فهو الاستغراق؛ وتركةٌ صفرٌ أصلاً أو أكلها التجهيز كذلك لا إرث فيها
        if (baqi.signum() == 0) {
            if (debts.signum() > 0) codes += TarikaCode.ISTIGHRAQ
            return base.copy(
                istighraq = true, codes = codes,
                wasayaExecuted = tarika.wasaya.map { BigFraction.ZERO },
                wasayaMawquf = tarika.wasaya.map { BigFraction.ZERO },
            )
        }

        // ── المسألة نفسُها (الحلّال القائم بلا تغيير) ──
        val s = Faraid.solve(estate, madhhab)
        if (!s.solved) return base.copy(solution = s, codes = codes)

        // ── ٣ و٤. الوصايا ──
        val thuluth = BigFraction.of(baqi, BigInteger.valueOf(3))
        val isHeir = { w: Wasiyya -> w.to != null && (s.sharesPerHead[w.to] ?: 0L) > 0L }
        val ajnabi = tarika.wasaya.filter { !isHeir(it) }.fold(zero) { a, w -> a + w.amount }
        val ratio = if (BigFraction.of(ajnabi) <= thuluth) BigFraction.ONE else thuluth / BigFraction.of(ajnabi)
        val executed = tarika.wasaya.map { w -> if (isHeir(w)) BigFraction.ZERO else BigFraction.of(w.amount) * ratio }
        val mawqufEach = tarika.wasaya.mapIndexed { i, w -> BigFraction.of(w.amount) - executed[i] }
        if (executed.any { it.isPositive }) codes += TarikaCode.WASIYYA
        if (ratio < BigFraction.ONE) codes += listOf(TarikaCode.WASIYYA_MUHASSA, TarikaCode.WASIYYA_ZAIDA)
        if (tarika.wasaya.any { isHeir(it) && it.amount.signum() > 0 }) codes += TarikaCode.WASIYYA_LI_WARITH
        val mawquf = mawqufEach.sumExact()
        // الموقوفُ مع بيت المال: مَن يُجيز عن بيت المال؟ يُعلن ولا يُقسَم
        if (mawquf.isPositive && s.baytAlMal > 0) {
            return base.copy(solution = s, unsupported = TarikaUnsupported.WASIYYA_MAA_BAYT_AL_MAL, codes = codes)
        }
        // ⛔ والموقوفُ قد يزيد على الموروث (وصيّةٌ لوارثٍ بأكثر من الباقي بعد الثلث): يبقى موقوفاً
        //    كلُّه حتى يُجاز أو يُردّ، ولا يُقتطع من مالٍ ليس في التركة. فيُقيَّد بما بقي.
        val available = BigFraction.of(baqi) - executed.sumExact()
        val held = if (mawquf > available) available else mawquf
        val heldEach = if (mawquf.isZero) mawqufEach else mawqufEach.map { it * (held / mawquf) }

        // ── ٥. الإرث ──
        codes += TarikaCode.IRTH
        val heritable = available - held
        val corrected = BigInteger.valueOf(s.corrected)
        fun split(pool: BigFraction): Pair<Map<Heir, BigFraction>, BigFraction> {
            val unit = pool / BigFraction.of(corrected)
            val ph = s.sharesPerHead.filterValues { it > 0 }.mapValues { (_, v) -> unit * v }
            return ph to unit * s.baytAlMal
        }
        val (perHead, bayt) = split(heritable)
        val (refused, refusedBayt) = split(held)
        val count = { h: Heir -> estate[h] ?: 0 }
        val byHeir = perHead.mapValues { (h, v) -> v * count(h).toLong() }
        return base.copy(
            solution = s, thuluth = thuluth, wasayaExecuted = executed, wasayaMawquf = heldEach,
            heritable = heritable, perHead = perHead, byHeir = byHeir, baytAlMal = bayt,
            heads = perHead.keys.associateWith(count),
            refusedPerHead = refused, refusedBaytAlMal = refusedBayt, codes = codes,
        )
    }
}
