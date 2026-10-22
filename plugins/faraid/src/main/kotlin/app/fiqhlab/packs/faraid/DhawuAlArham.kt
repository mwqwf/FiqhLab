package app.fiqhlab.packs.faraid

import app.fiqhlab.packs.faraid.Heir.BROTHER_DAUGHTER
import app.fiqhlab.packs.faraid.Heir.DAUGHTER
import app.fiqhlab.packs.faraid.Heir.DAUGHTER_DAUGHTER
import app.fiqhlab.packs.faraid.Heir.DAUGHTER_SON
import app.fiqhlab.packs.faraid.Heir.FATHER
import app.fiqhlab.packs.faraid.Heir.FULL_BROTHER
import app.fiqhlab.packs.faraid.Heir.FULL_SISTER
import app.fiqhlab.packs.faraid.Heir.HUSBAND
import app.fiqhlab.packs.faraid.Heir.MAT_AUNT
import app.fiqhlab.packs.faraid.Heir.MAT_GRANDFATHER
import app.fiqhlab.packs.faraid.Heir.MAT_UNCLE
import app.fiqhlab.packs.faraid.Heir.MOTHER
import app.fiqhlab.packs.faraid.Heir.PAT_AUNT
import app.fiqhlab.packs.faraid.Heir.SISTER_DAUGHTER
import app.fiqhlab.packs.faraid.Heir.SISTER_SON
import app.fiqhlab.packs.faraid.Heir.WIFE

/**
 * توريث ذوي الأرحام (M5.1 · D-117) — **نطاقٌ محدودٌ معلَن**: تسعةُ أصنافٍ بقرابةٍ شقيقةٍ معيّنة،
 * ولا يُدخَل هنا إلا تركةٌ ليس فيها وارثٌ غيرُ الزوجين (ما سواها يُحجبون فيه في `Faraid.solve`).
 *
 * • **بلا مذهب:** `Unsupported.DHAWU_AL_ARHAM` — لا يُقرَّب.
 * • **المالكية والشافعية** (المشهور المتقدّم): لا يرثون، والمالُ أو ما فضل عن أحد الزوجين لبيت
 *   المال. «فذهب مالك والشافعي وأكثر فقهاء الأمصار وزيد بن ثابت … إلى أنه لا ميراث لهم»
 *   (بداية المجتهد، كتاب الفرائض ص284)، و«كان زيد لا يورثهم ويجعل الباقي لبيت المال، وبه قال
 *   مالك والأوزاعي والشافعي» (المغني 7/83).
 * • **الحنفية** (أهل القرابة، «على ترتيب العصبات» — بداية المجتهد ص284؛ المغني 7/87): أقربُ
 *   الأصناف يحوز الباقي: الفروعُ (أولاد البنات) ثم فروعُ الأبوين (أولاد الإخوة والأخوات) ثم فروعُ
 *   الجدّين (العمّات والأخوال والخالات)، وللذكر مثل حظّ الأنثيين («ابن أخت معه أخته أو ابن بنت
 *   معه أخته: … عند أهل القرابة المال بينهما على ثلاثة» — المغني 7/96). وفي فروع الجدّين إن
 *   اختلفت الجهتان فالثلثان لقرابة الأب والثلث لقرابة الأم (السراجية، الصنف الرابع).
 * • **الحنابلة** (أهل التنزيل): «يُنزَّل كلُّ واحدٍ منهم منزلةَ من يمتّ به من الورثة … فإن كانوا
 *   جماعةً قسمتَ المال بين من يمتّون به فما حصل لكلّ وارثٍ جُعل لمن يمتّ به، فإن بقي … رُدّ
 *   عليهم» (المغني 7/86)، و«الصحيح من ذلك تنزيلُ العمّة أباً والخالة أمّاً» (7/86)، ويُسوّى بين
 *   ذكرهم وأنثاهم (روايةُ الأثرم وحنبل، واختيار أبي بكر — 7/95). ومع أحد الزوجين: له فرضُه
 *   كاملاً «من غير حجبٍ ولا معاولة»، والباقي بينهم «كما يرثون المال إذا انفردوا» (7/93).
 *
 * ⛔ **وما لم يُتحقَّق حكمُه في مذهبه يُعلن ولا يُقرَّب** (القائمة في D-117 وفي الاختبار).
 */
object DhawuAlArham {

    val ALL = listOf(DAUGHTER_SON, DAUGHTER_DAUGHTER, SISTER_SON, SISTER_DAUGHTER, BROTHER_DAUGHTER,
        MAT_UNCLE, MAT_AUNT, PAT_AUNT, MAT_GRANDFATHER)

    // ── أصناف أهل القرابة بترتيبها ────────────────────────────────────────────
    private val FURU = listOf(DAUGHTER_SON, DAUGHTER_DAUGHTER)                 // الصنف الأول
    private val USUL = listOf(MAT_GRANDFATHER)                                  // الصنف الثاني
    private val FURU_ABAWAYN = listOf(SISTER_SON, SISTER_DAUGHTER, BROTHER_DAUGHTER)   // الصنف الثالث
    private val FURU_JADDAYN = listOf(PAT_AUNT, MAT_UNCLE, MAT_AUNT)            // الصنف الرابع

    // ── التنزيل: كلُّ صنفٍ ومَن يُنزَّل منزلتَه ───────────────────────────────────
    private val TANZIL: List<Pair<Heir, List<Heir>>> = listOf(
        DAUGHTER to listOf(DAUGHTER_SON, DAUGHTER_DAUGHTER),
        FULL_SISTER to listOf(SISTER_SON, SISTER_DAUGHTER),
        FULL_BROTHER to listOf(BROTHER_DAUGHTER),
        MOTHER to listOf(MAT_GRANDFATHER, MAT_UNCLE, MAT_AUNT),
        FATHER to listOf(PAT_AUNT),
    )
    private val TANZIL_CODE = mapOf(
        DAUGHTER to "rahm:tanzil_bint", FULL_SISTER to "rahm:tanzil_ukht", FULL_BROTHER to "rahm:tanzil_akh",
        MOTHER to "rahm:tanzil_umm", FATHER to "rahm:tanzil_ab",
    )
    /** الواسطةُ التي قد تتعدّد ولا تُعرف من التركة: بنتٌ أو بنتان؟ أختٌ أو أختان؟ */
    val MULTI_INTERMEDIARY = setOf(DAUGHTER, FULL_SISTER, FULL_BROTHER)

    val PART_CODES = listOf("rahm:qaraba", "rahm:qaraba_jihat_al_ab", "rahm:qaraba_jihat_al_umm") + TANZIL_CODE.values

    private val OUT = Solution(unsupported = Unsupported.DHAWU_AL_ARHAM)

    /**
     * تركةٌ ليس فيها إلا ذوو أرحامٍ مدعومون وأحدُ الزوجين أو لا أحد.
     *
     * `wasait` (اختياريّ): **عددُ المُدلى بهم** في كلّ واسطةٍ تتعدّد (`MULTI_INTERMEDIARY`): كم بنتاً أو
     * أختاً أو أخاً يُدلي بهم مَن في التركة من فروعهم — «ثلاث بنات أخ» من أخٍ واحدٍ أم من ثلاثة؟ ولا
     * يُستعمل إلا عند أهل التنزيل، ولا يكفي وحده إلا إذا عيّن القسمةَ على الوسائط: واسطةٌ واحدةٌ للكلّ
     * (`1`)، أو لكلّ فرعٍ واسطتُه (`= عددهم`)؛ وما بينهما (ثلاثةٌ من أختين) لا يُعرف مَن لأيّتهما فيُعلن.
     * وبلا هذا الحقل يبقى الإعلانُ كما كان (R-04: لا تقريب).
     */
    fun solve(c: Map<Heir, Int>, madhhab: Madhhab?, wasait: Map<Heir, Int> = emptyMap()): Solution {
        require(c.keys.all { it.isRahm || it.isSpouse }) { "ذوو الأرحام لا يُقسَم لهم مع وارثٍ غير الزوجين" }
        val n = { h: Heir -> c[h] ?: 0 }
        val present = ALL.filter { n(it) > 0 }
        // ⛔ المُدلى بهم مدخلٌ لا يُصحَّح: واسطةٌ بلا فرعٍ في التركة، أو أكثرُ من فروعها، محالٌ يُرفض
        for ((via, w) in wasait) {
            val k = TANZIL.firstOrNull { it.first == via && via in MULTI_INTERMEDIARY }?.second?.sumOf { n(it) }
                ?: throw IllegalArgumentException("واسطةٌ لا يُعدّ لها المُدلى بهم: $via")
            require(w in 1..k) { "عددُ المُدلى بهم من $via ($w) خارج 1..$k" }
        }
        if (madhhab == null) return OUT
        val parts = mutableListOf<Part>()
        fun add(code: String, share: Fraction, members: List<Heir>, equal: Boolean) {
            val m = members.associateWith { n(it) }.filterValues { it > 0 }
            if (m.isEmpty() || share.isZero) return
            val maleWeight = if (!equal && m.keys.any { !it.male } && m.keys.any { it.male }) 2L else 1L
            val heads = m.entries.sumOf { (h, k) -> (if (h.male) maleWeight else 1L) * k }
            parts += Part(code, m, heads, share, maleWeight)
        }
        // فرضُ أحد الزوجين كاملاً: ذوو الأرحام ليسوا فرعاً وارثاً فلا يحجبونه نقصاناً، ولا عول
        val spouse = when {
            n(HUSBAND) > 0 -> Fraction(1, 2).also { add("fard:zawj", it, listOf(HUSBAND), false) }
            n(WIFE) > 0 -> Fraction(1, 4).also { add("fard:zawja", it, listOf(WIFE), false) }
            else -> Fraction.ZERO
        }
        val rest = Fraction.ONE - spouse
        val blocked = mutableListOf<Hajb>()

        return when (madhhab) {
            Madhhab.MALIKI, Madhhab.SHAFII ->
                finish(parts, blocked, listOf(Khilaf.ARHAM_LA_YARITHUN), madhhab, bayt = rest, excluded = present)

            Madhhab.HANAFI -> {
                // أبو الأم: تُروى عن أبي حنيفة تقدمتُه على أولاد البنات (المغني 7/87)، ولم يُتحقَّق
                // موضعُه من الصنف الثالث والرابع في مصادر المخزن ⇒ لا يُقسَم له إلا منفرداً.
                if (n(MAT_GRANDFATHER) > 0 && present.size > 1) return OUT
                val winner = listOf(FURU, USUL, FURU_ABAWAYN, FURU_JADDAYN).first { cls -> cls.any { n(it) > 0 } }
                val here = winner.filter { n(it) > 0 }
                // أولادُ الأخ مع أولاد الأخت: أبو يوسف بالأبدان ومحمدٌ بالأصول، والفتوى مختلَفٌ في
                // نقلها ⇒ لا يُرجَّح هنا (والأخواتُ وحدهنّ أصولٌ متّفقةُ الصفة فيتّفق القولان).
                if (winner == FURU_ABAWAYN && n(BROTHER_DAUGHTER) > 0 && (n(SISTER_SON) + n(SISTER_DAUGHTER)) > 0) return OUT
                present.filter { it !in winner }.forEach { blocked += Hajb(it, here.first()) }
                val pat = here.filter { it == PAT_AUNT }
                val mat = here.filter { it == MAT_UNCLE || it == MAT_AUNT }
                if (winner == FURU_JADDAYN && pat.isNotEmpty() && mat.isNotEmpty()) {
                    // اختلفت الجهتان: الثلثان لقرابة الأب، والثلث لقرابة الأم
                    add("rahm:qaraba_jihat_al_ab", rest * Fraction(2, 3), pat, false)
                    add("rahm:qaraba_jihat_al_umm", rest * Fraction(1, 3), mat, false)
                } else {
                    add("rahm:qaraba", rest, here, false)
                }
                finish(parts, blocked, listOf(Khilaf.ARHAM_QARABA), madhhab)
            }

            Madhhab.HANBALI -> {
                val lines = TANZIL.map { (via, who) -> via to who.filter { n(it) > 0 } }.filter { it.second.isNotEmpty() }.toMap()
                // أبو الأم مع الخال والخالة: «فإن أسقط بعضهم بعضاً … فأسقط الأخوال، لأن الأب يسقط
                // الإخوة والأخوات» (المغني 7/88) — فنصيبُ الأم كلُّه لأبيها.
                val mat = lines[MOTHER].orEmpty()
                val umm: List<Heir> = when {
                    MAT_GRANDFATHER in mat -> {
                        mat.filter { it != MAT_GRANDFATHER }.forEach { blocked += Hajb(it, MAT_GRANDFATHER) }
                        listOf(MAT_GRANDFATHER)
                    }
                    // ⛔ الخال مع الخالة: روايةُ التسوية (الأثرم وحنبل) وروايةُ «للخال الثلثان»
                    // (المروذي)، ونصُّ الخرقي — متن المغني نفسِه — استثناهما من التسوية (7/95).
                    MAT_UNCLE in mat && MAT_AUNT in mat -> return OUT
                    else -> mat
                }
                // ⛔ أولادُ بنتٍ أو أختٍ أو أخٍ بعددٍ: «قسمتَ المال بين أمهاتهنّ على عددهنّ» (7/97)،
                // وعددُ الوسائط لا تحمله التركة. فيُقبل إذا لم يُغيّر الجوابَ: صنفٌ منفردٌ فيه اثنان؛
                // أو إذا سُمّي عددُ المُدلى بهم (`wasait`) فعيّن القسمة: واحدٌ للكلّ أو لكلٍّ واسطتُه —
                // «ثلاث بنات أخ وثلاث بني أخت … إن كانا من أب أو من أبوين فلبنات الأخ الثلثان ولبني
                // الأخت الثلث وتصح من تسعة عند المنزّلين» (المغني ص101).
                for ((via, who) in lines) if (via in MULTI_INTERMEDIARY) {
                    val k = who.sumOf { n(it) }
                    val w = wasait[via]
                    if (w == null) {
                        if (k > 1 && (lines.size > 1 || k > 2)) return OUT
                    } else if (w != 1 && w != k) return OUT
                }
                // المسألةُ المفترضة: الوسائطُ ورثةً بعددهم المسمّى (وإلا فواحد) — تُحلّ بالحلّال نفسه على مذهب أحمد
                val hyp = Faraid.solve(lines.keys.associateWith { wasait[it] ?: 1 }, Madhhab.HANBALI)
                if (!hyp.solved) return OUT
                for ((via, who0) in lines) {
                    val who = if (via == MOTHER) umm else who0
                    // نصيبُ الوسائط كلِّهم في الجهة (رأسٌ × عددُهم)، ثم يُسوّى بين فروعهم
                    val f = Fraction((hyp.sharesPerHead[via] ?: 0) * (wasait[via] ?: 1), hyp.corrected)
                    if (f.isZero) {
                        // حُجبت الواسطةُ في المسألة المفترضة (الأبُ يحجب الإخوة): فيُحجب مَن أدلى بها
                        // بمن يُدلي بحاجبها — «فإن كان مكان الخالة عمّة حجبت بنتَ الأخ» (7/88)
                        val by = hyp.blocked.firstOrNull { it.heir == via }?.by ?: return OUT
                        val byRahm = lines[by]?.firstOrNull() ?: return OUT
                        who.forEach { blocked += Hajb(it, byRahm) }
                    } else {
                        add(TANZIL_CODE.getValue(via), rest * f, who, equal = true)
                    }
                }
                finish(parts, blocked, listOf(Khilaf.ARHAM_TANZIL), madhhab)
            }
        }
    }

    /**
     * الأصل والتصحيح والسهام. لا عول هنا ولا ردّ بالمعنى الاصطلاحي (الباقي يُقسم بين ذوي الأرحام
     * كلّه)، و`bayt` ما يذهب لبيت المال من المال (عند من لا يورّثهم).
     */
    private fun finish(
        parts: List<Part>, blocked: List<Hajb>, khilaf: List<String>, madhhab: Madhhab,
        bayt: Fraction = Fraction.ZERO, excluded: List<Heir> = emptyList(),
    ): Solution {
        val dens = parts.map { it.share.d } + if (bayt.isPositive) listOf(bayt.d) else emptyList()
        val base = dens.fold(1L) { a, d -> Fraction.lcm(a, d) }
        val raw = parts.map { (it.share * base).n }
        var factor = 1L
        for ((i, p) in parts.withIndex()) factor = Fraction.lcm(factor, p.heads / Fraction.gcd(raw[i], p.heads).coerceAtLeast(1))
        val corrected = base * factor
        val perHead = mutableMapOf<Heir, Long>()
        for ((i, p) in parts.withIndex()) {
            val unit = raw[i] * factor / p.heads
            for (h in p.members.keys) perHead[h] = unit * if (h.male) p.maleWeight else 1
        }
        // الأصلُ المعروض: إن كان الباقي كلُّه لصنفٍ واحدٍ بلا فرضٍ فعددُ رؤوسهم بسهامها (كالعصبة، D-115)
        val asl = if (parts.size == 1 && !bayt.isPositive) {
            corrected / perHead.values.fold(0L) { a, v -> Fraction.gcd(a, v) }.coerceAtLeast(1)
        } else base
        return Solution(parts, asl, 0, corrected, perHead, blocked, emptyList(), false, (bayt * corrected).n,
            madhhab = madhhab, khilaf = khilaf, excluded = excluded)
    }
}
