package app.fiqhlab.packs.faraid

/**
 * المناسخات: أن يموت أحد الورثة قبل قسمة التركة الأولى، فيُقسم نصيبه على ورثته هو.
 *
 * الجامعة: إن انقسم سهم الميت الثاني على مصحّ مسألته فالجامعة مصحُّ الأولى، وإلا ضُربت الأولى
 * في (مصحّ الثانية ÷ موافقتها لسهمه)، وضُربت سهامُ كلٍّ في ما يخصّه.
 *
 * والمتوفَّى الثاني **رأسٌ واحد** من صنفه، فيبقى من صنفه في المسألة الأولى ما سواه.
 */
data class Munasakha(
    val first: Solution,
    val second: Solution,
    val jamia: Long,
    /** `first:<HEIR>` و`second:<HEIR>` — ولا يُجمع مَن ورث فيهما معاً إلا عند العرض. */
    val shares: Map<String, Long>,
) {
    val solved get() = first.solved && second.solved
}

object Munasakhat {

    /** مفتاحُ سهام بيت المال في `shares` — ليس وارثاً. */
    const val BAYT_AL_MAL = "bayt_al_mal"

    /**
     * @param first التركة الأولى (وفيها المتوفَّى الثاني رأسٌ من صنفه).
     * @param deceased صنف الوارث الذي مات قبل القسمة.
     * @param second ورثة المتوفَّى الثاني.
     * @param madhhab يُحسم به موضعُ الخلاف في المسألتين. وكان لا يُمرَّر، فتُرفض كلُّ مناسخةٍ
     *   فيها موضعُ خلافٍ ولو سمّى المستخدمُ مذهبه (تدقيق 2026-09-29).
     */
    fun solve(first: Estate, deceased: Heir, second: Estate, madhhab: Madhhab? = null): Munasakha {
        require((first[deceased] ?: 0) > 0) { "المتوفَّى الثاني ليس من ورثة الأولى: $deceased" }
        val s1 = Faraid.solve(first, madhhab)
        val share = s1.sharesPerHead[deceased] ?: 0
        require(s1.solved) { "الأولى لم تُحلّ: ${s1.unsupported}" }
        require(share > 0) { "لا مناسخة: المتوفَّى الثاني لا سهم له" }
        val s2 = Faraid.solve(second, madhhab)
        if (!s2.solved) return Munasakha(s1, s2, 0, emptyMap())

        val mult = s2.corrected / Fraction.gcd(share, s2.corrected).coerceAtLeast(1)   // الموافقة أو التباين
        val jamia = s1.corrected * mult
        val shares = mutableMapOf<String, Long>()
        for ((h, v) in s1.sharesPerHead) {
            val heads = if (h == deceased) (first[h] ?: 0) - 1 else (first[h] ?: 0)
            if (heads > 0) shares["first:${h.name}"] = v * mult
        }
        val fromDead = share * mult                                   // سهم الميت الثاني بعد الضرب
        for ((h, v) in s2.sharesPerHead) shares["second:${h.name}"] = v * fromDead / s2.corrected
        // بيتُ المال (لا ردّ عند المالكية والشافعية) يأخذ من الجامعة سهامَه من المسألتين
        val bayt = s1.baytAlMal * mult + s2.baytAlMal * fromDead / s2.corrected
        if (bayt > 0) shares[BAYT_AL_MAL] = bayt
        return Munasakha(s1, s2, jamia, shares)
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
