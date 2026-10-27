package app.fiqhlab.packs.faraid

/**
 * المناسخات: أن يموت أحد الورثة قبل قسمة التركة الأولى، فيُقسم نصيبه على ورثته هو.
 *
 * الجامعة: إن انقسم سهم الميت الثاني على مصحّ مسألته فالجامعة مصحُّ الأولى، وإلا ضُربت الأولى
 * في (مصحّ الثانية ÷ موافقتها لسهمه)، وضُربت سهامُ كلٍّ في ما يخصّه.
 *
 * وهي خطواتُ كتب الفرائض نفسُها (المغني، كتاب الفرائض، ص90 — الورقة 94 في المخزن؛ والرحبيّة «وإن تكن ليست
 * عليها تنقسم فارجع إلى الوفق»): صحِّح الأولى واعرف سهامَ الميّت الثاني منها، وصحِّح مسألتَه، ثمّ قابِل
 * سهامَه بمصحّ مسألته — **تنقسم** فالجامعةُ مصحُّ الأولى، أو **توافق** فيُضرب وفقُ مسألته في الأولى، أو
 * **تباين** فتُضرب كلُّها فيها؛ فمَن له شيءٌ من الأولى أخذه مضروباً فيما ضُربت فيه، ومَن له شيءٌ من الثانية
 * أخذه مضروباً في وفق سهام الميّت (أو كلِّها، أو سهامِه ÷ مسألته في الانقسام). (`Nisba` · `firstMult` · `secondMult`)
 *
 * والمتوفَّى الثاني **رأسٌ واحد** من صنفه، فيبقى من صنفه في المسألة الأولى ما سواه.
 *
 * ⛔ **مناسخةٌ واحدةٌ لا أكثر:** موتُ ثالثٍ قبل القسمة يُعلن `Unsupported.MUNASAKHAT_MUTAADDIDA`
 * (`MunasakhatMutaaddida`) ولا تُجمع جوامعُه بالتقريب.
 */

/** النسبةُ بين سهام الميّت الثاني من الأولى ومصحّ مسألته — بها تُعرف الجامعة. */
enum class Nisba {
    /** تنقسم سهامُه على مسألته: الجامعةُ مصحُّ الأولى بلا ضرب. */
    INQISAM,

    /** تتوافقان بقاسمٍ أكبرَ من واحد (`Munasakha.wafq`): يُضرب وفقُ مسألته في الأولى. */
    TAWAFUQ,

    /** تتباينان: تُضرب مسألتُه كلُّها في الأولى. */
    TABAYUN,
}

data class Munasakha(
    val first: Solution,
    val second: Solution,
    val jamia: Long,
    /** `first:<HEIR>` و`second:<HEIR>` — ولا يُجمع مَن ورث فيهما معاً إلا عند العرض. */
    val shares: Map<String, Long>,
    /** سهامُ الميّت الثاني (رأساً واحداً) من مصحّ الأولى؛ صفرٌ حين لم تُحلّ الأولى. */
    val sihamMayyit: Long = 0,
) {
    val solved get() = first.solved && second.solved

    /** سببُ الامتناع: الأولى أوّلاً (فما لم تُحلّ لا يُعرف سهمُ الميّت منها) ثمّ الثانية. */
    val unsupported: Unsupported? get() = first.unsupported ?: second.unsupported

    /** «الوفق»: القاسمُ المشترك الأكبر بين سهامه ومصحّ مسألته (واحدٌ في التباين)؛ صفرٌ إن لم تُحلّا. */
    val wafq: Long get() = if (solved) Fraction.gcd(sihamMayyit, second.corrected) else 0

    val nisba: Nisba?
        get() = when {
            !solved -> null
            sihamMayyit % second.corrected == 0L -> Nisba.INQISAM
            wafq > 1 -> Nisba.TAWAFUQ
            else -> Nisba.TABAYUN
        }

    /** ما تُضرب فيه الأولى وسهامُ ورثتها: وفقُ مسألة الثاني، أو كلُّها في التباين، وواحدٌ في الانقسام. */
    val firstMult: Long get() = if (solved) second.corrected / wafq else 0

    /** ما تُضرب فيه سهامُ ورثة الثاني: وفقُ سهامه، أو كلُّها في التباين، وسهامُه ÷ مسألتِه في الانقسام. */
    val secondMult: Long get() = if (solved) sihamMayyit / wafq else 0

    /** سهمُ الرأس من الجامعة لكلّ صنفٍ بقي من ورثة الأولى (والميّتُ الثاني رأسٌ خرج من صنفه). */
    val firstShares: Map<Heir, Long> get() = side("first:")

    /** سهمُ الرأس من الجامعة لكلّ صنفٍ من ورثة الثاني. */
    val secondShares: Map<Heir, Long> get() = side("second:")

    /** سهامُ بيت المال من الجامعة (من المسألتين). */
    val baytAlMal: Long get() = shares[Munasakhat.BAYT_AL_MAL] ?: 0

    private fun side(prefix: String): Map<Heir, Long> =
        shares.filterKeys { it.startsWith(prefix) }.mapKeys { Heir.valueOf(it.key.removePrefix(prefix)) }

    /**
     * قسمةُ مالٍ (`pool` بالوحدة الصغرى) بسهام الجامعة كسراً دقيقاً: لكلّ مفتاحٍ في `shares` نصيبُ
     * **الرأس** = المال × سهمُه ÷ الجامعة (وبيتُ المال كلُّه). ⛔ لا يُقرَّب شيء (`BigFraction`).
     */
    fun divide(pool: BigFraction): Map<String, BigFraction> {
        require(solved && jamia > 0) { "لا تُقسم مناسخةٌ لم تُحلّ" }
        return shares.mapValues { (_, v) -> pool * BigFraction.of(v, jamia) }
    }
}

/**
 * مالُ المناسخة: الموروثُ من تركة الأوّل بعد التجهيز والديون والوصايا (`TarikaResult.heritable`) يُقسم
 * بسهام الجامعة، والموقوفُ على الإجازة (`TarikaResult.mawquf`) يُبيَّن ما يُزاد لكلّ رأسٍ منه إن رُدّ.
 */
data class MunasakhaMal(
    /** نصيبُ الرأس من الموروث لكلّ مفتاحٍ في `Munasakha.shares` (وبيتُ المال كلُّه). */
    val perHead: Map<String, BigFraction> = emptyMap(),
    /** ما يُزاد لكلّ رأسٍ إن رُدّ الموقوفُ كلُّه فرجع إرثاً (صفرٌ حين لا موقوف). */
    val refusedPerHead: Map<String, BigFraction> = emptyMap(),
    /** امتناعٌ معلَن: لا أنصبةَ معه. */
    val unsupported: TarikaUnsupported? = null,
)

object Munasakhat {

    /** مفتاحُ سهام بيت المال في `shares` — ليس وارثاً. */
    const val BAYT_AL_MAL = "bayt_al_mal"

    /**
     * @param first التركة الأولى (وفيها المتوفَّى الثاني رأسٌ من صنفه).
     * @param deceased صنف الوارث الذي مات قبل القسمة.
     * @param second ورثة المتوفَّى الثاني.
     * @param madhhab يُحسم به موضعُ الخلاف في المسألتين. وكان لا يُمرَّر، فتُرفض كلُّ مناسخةٍ
     *   فيها موضعُ خلافٍ ولو سمّى المستخدمُ مذهبه (تدقيق 2026-09-29).
     *
     * ⛔ والأولى إن لم تُحلّ (خلافٌ بلا مذهبٍ أو ما لا يُحسب) **تُعلن ولا تُرمى** كالثانية تماماً
     * (`Munasakha.unsupported`)؛ وكانت ترمي استثناءً فيبلغ `MunasakhatMutaaddida` رمزَها ميّتاً (2026-10-27).
     * أمّا ميّتٌ ليس من ورثة الأولى أو لا سهمَ له فيها فمدخلٌ لا مناسخةَ فيه أصلاً: يُرفض.
     */
    fun solve(first: Estate, deceased: Heir, second: Estate, madhhab: Madhhab? = null): Munasakha {
        require((first[deceased] ?: 0) > 0) { "المتوفَّى الثاني ليس من ورثة الأولى: $deceased" }
        val s1 = Faraid.solve(first, madhhab)
        if (!s1.solved) return Munasakha(s1, Faraid.solve(second, madhhab), 0, emptyMap())
        val share = s1.sharesPerHead[deceased] ?: 0
        require(share > 0) { "لا مناسخة: المتوفَّى الثاني لا سهم له" }
        val s2 = Faraid.solve(second, madhhab)
        if (!s2.solved) return Munasakha(s1, s2, 0, emptyMap(), share)

        val mult = s2.corrected / Fraction.gcd(share, s2.corrected).coerceAtLeast(1)   // الموافقة أو التباين
        val jamia = Math.multiplyExact(s1.corrected, mult)
        val shares = mutableMapOf<String, Long>()
        for ((h, v) in s1.sharesPerHead) {
            val heads = if (h == deceased) (first[h] ?: 0) - 1 else (first[h] ?: 0)
            if (heads > 0) shares["first:${h.name}"] = Math.multiplyExact(v, mult)
        }
        val fromDead = Math.multiplyExact(share, mult)                 // سهم الميت الثاني بعد الضرب
        for ((h, v) in s2.sharesPerHead) shares["second:${h.name}"] = Math.multiplyExact(v, fromDead) / s2.corrected
        // بيتُ المال (لا ردّ عند المالكية والشافعية) يأخذ من الجامعة سهامَه من المسألتين
        val bayt = Math.addExact(Math.multiplyExact(s1.baytAlMal, mult), Math.multiplyExact(s2.baytAlMal, fromDead) / s2.corrected)
        if (bayt > 0) shares[BAYT_AL_MAL] = bayt
        return Munasakha(s1, s2, jamia, shares, share)
    }

    /**
     * يقسم مالَ تركة الأوّل بسهام الجامعة (`tr` = `TarikaSolver.solve` على الأولى بمذهبها نفسِه).
     * `null` حين لا قسمةَ أصلاً: المناسخةُ أو التركةُ لم تُحلّا، أو استغرق الدينُ التركة (فلا إرث).
     *
     * ⛔ وموقوفٌ على الإجازة مع بيت مالٍ في الجامعة (من إحدى المسألتين) ⇐ `WASIYYA_MAA_BAYT_AL_MAL`
     * كما في التركة الواحدة: مَن يُجيز عن بيت المال؟ لم يُربط بموضعه بعد، فلا يُقسم شيء.
     */
    fun mal(m: Munasakha, tr: TarikaResult): MunasakhaMal? {
        if (!m.solved || !tr.solved || tr.istighraq) return null
        if (tr.mawquf.isPositive && m.baytAlMal > 0) return MunasakhaMal(unsupported = TarikaUnsupported.WASIYYA_MAA_BAYT_AL_MAL)
        return MunasakhaMal(m.divide(tr.heritable), m.divide(tr.mawquf))
    }

    /** حارس: مجموع السهام (بعدد الرؤوس) = الجامعة. */
    fun total(m: Munasakha, first: Estate, deceased: Heir, second: Estate): Long {
        var t = 0L
        for ((k, v) in m.shares) {
            if (k == BAYT_AL_MAL) { t += v; continue }
            val (which, name) = k.split(":")
            val h = Heir.valueOf(name)
            val count = if (which == "first") (first[h] ?: 0) - (if (h == deceased) 1 else 0) else (second[h] ?: 0)
            t += v * count
        }
        return t
    }
}
