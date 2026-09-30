package app.fiqhlab.packs.faraid

/**
 * M5.1 — **الحالات النادرة بالتقدير**: الخنثى المشكل، والحمل، والمفقود.
 *
 * الطريقة المعروفة في كتب الفرائض واحدةٌ في أصلها: تُحلّ المسألةُ في **كل حالٍ ممكنةٍ** للمجهول
 * (ذكراً وأنثى، أو حيّاً وميّتاً، أو بعدد الحمل المقدَّر)، ثم تُجمع الأحوال في **جامعة** (المضاعف
 * المشترك الأصغر لمصحّاتها)، ثم يُعطى كل وارثٍ بحسب المذهب — **الأقلَّ** في الأحوال (معاملته
 * بالأضرّ) ويوقف الباقي، أو **نصفَ مجموع** ما له في حالَي الخنثى، أو يُحسم على **أسوأ حالَي**
 * الخنثى — والموقوف يُحفظ حتى يتبيّن الحال.
 *
 * ⛔ **ولا شيء هنا يُقرَّب:** الحساب بأعدادٍ صحيحة، وكل حالٍ يحلّها `Faraid.solve` نفسُه بمذهبه،
 * فإن امتنعت حالٌ واحدة (خلافٌ بلا مذهب، أو ذو رحم) امتنعت المسألةُ كلُّها برمزها — لأن الأقلَّ
 * لا يُعرف قبل أن تُعرف الأحوالُ جميعاً. وما لم نتيقّن حكمَه يُعلن ولا يُخترع:
 *  - خناثى متعدّدون (في عدد أحوالهم وطريقة قسمتهم خلافٌ لم نتحقّق منه) ⇐ `Unsupported.KHUNTHA`.
 *  - الخنثى عند الحنابلة بلا بيانِ «أيُرجى اتضاحُه؟» ⇐ `Unsupported.KHUNTHA`.
 *  - الحمل بلا مذهب (لا حدَّ أدنى متّفقٌ عليه: المالكية يوقفون القسمة كلّها) ⇐ `Unsupported.HAML`.
 *  - جهاتٌ غير الأولاد وأولاد الابن والإخوة (كابن الأخ والعمّ): أنثاها من ذوي الأرحام ⇐ غير ممثَّلة.
 *
 * ⛔ **ولا يُبنى على هذا عرضٌ للمستخدم قبل M5.3** (دعاوى R2 بمواضعها)، كسائر الحلّال (D-027).
 */

/** جهة الوارث مجهول الحال: صنفُ ذكرِها وصنفُ أنثاها في `Heir` (ولد الأم ذكره كأنثاه). */
enum class Jiha(val male: Heir, val female: Heir) {
    WALAD(Heir.SON, Heir.DAUGHTER),                    // ولد الميت
    WALAD_IBN(Heir.SON_SON, Heir.SON_DAUGHTER),        // ولد ابنه
    SHAQIQ(Heir.FULL_BROTHER, Heir.FULL_SISTER),       // أخٌ أو أختٌ شقيقة
    LI_AB(Heir.PAT_BROTHER, Heir.PAT_SISTER),          // أخٌ أو أختٌ لأب
    LI_UMM(Heir.MAT_SIBLING, Heir.MAT_SIBLING),        // ولد الأم: لا أثر للذكورة فيه
}

/** الوارث مجهول الحال — واحدٌ في المسألة. */
sealed interface Majhul {
    /** رمزه في `Unsupported` حين تمتنع مسألته. */
    val code: Unsupported
}

/**
 * خنثى مشكلٌ واحدٌ في جهة. `yurjaIttidah`: أيُرجى اتضاحُه (صغيرٌ لم يبلغ)؟ لا يُحتاج إليه إلا عند
 * الحنابلة (يُرجى ⇐ الأضرّ والإيقاف، لا يُرجى ⇐ نصف الميراثين)، و`null` عندهم = لا يُحسم.
 */
data class KhunthaMushkil(val jiha: Jiha, val yurjaIttidah: Boolean? = null) : Majhul {
    override val code get() = Unsupported.KHUNTHA
}

/** حملٌ في جهة: ولدُ الميت، أو ولدُ ابنه، أو أخوه (شقيقاً أو لأب أو لأم). عددُه وجنسُه مجهولان. */
data class Haml(val jiha: Jiha) : Majhul {
    override val code get() = Unsupported.HAML
}

/** مفقودٌ واحدٌ من صنفٍ من الورثة (قد يكون معه من صنفه معلومو الحال في التركة). */
data class Mafqud(val heir: Heir) : Majhul {
    override val code get() = Unsupported.MAFQUD
}

/**
 * حالٌ مقدَّرة: رمزها، وتركتها كاملةً بالمجهول فيها، وحلّها.
 * الرموز: الخنثى `dhakar`/`untha` · الحمل `haml_<ذكور>_<إناث>` (و`haml_0_0` = انفصل ميّتاً أو لا حمل)
 * · المفقود `hayat`/`mawt`.
 */
data class Hal(val code: String, val estate: Estate, val solution: Solution)

/** طريقة إعطاء الورثة من الأحوال — كلٌّ منها قاعدة `qaida:faraid.taqdir.<الرمز>`. */
object TaqdirMethod {
    const val AKHDHAR_WAQF = "akhdhar_waqf"            // يُعطى كلٌّ الأقلَّ ويوقف الباقي
    const val ASWA_AL_HALAYN = "aswa_al_halayn"        // الخنثى على أسوأ حاليه والباقي للورثة (الحنفية)
    const val NISF = "nisf_al_nasibayn"                // لكلٍّ نصفُ مجموع ما له في الحالين
    const val WAQF_AL_QISMA = "waqf_al_qisma"          // تؤخَّر القسمة كلّها حتى الوضع (المالكية في الحمل)
    val ALL = listOf(AKHDHAR_WAQF, ASWA_AL_HALAYN, NISF, WAQF_AL_QISMA)
}

/**
 * حلّ مسألةٍ فيها مجهول الحال. السهام كلّها **من الجامعة**:
 * `Σ given×عدد + majhulGiven + baytAlMal + mawquf == jamia` (حارسٌ في الاختبارات).
 */
data class TaqdirSolution(
    val majhul: Majhul,
    val method: String? = null,
    val ahwal: List<Hal> = emptyList(),
    val jamia: Long = 0,
    /** سهمُ كل رأسٍ معلومِ الحال يُعطاه الآن. */
    val given: Map<Heir, Long> = emptyMap(),
    /** سهمُ رأسِ الخنثى يُعطاه الآن (والحمل والمفقود لا يُعطيان شيئاً قبل البيان: نصيبهما موقوف). */
    val majhulGiven: Long = 0,
    /** ما يُعطاه بيت المال الآن (مذهبٌ لا يرى الردّ)، وهو كالوارث: الأقلّ في الأحوال. */
    val baytAlMal: Long = 0,
    val mawquf: Long = 0,
    /** ورثةٌ لم يُعطَوا شيئاً لأن لا حدَّ لنقص نصيبهم (الحمل عند الشافعية: لا ضبط لعدده). */
    val laHadd: List<Heir> = emptyList(),
    val unsupported: Unsupported? = null,
    val madhhab: Madhhab? = null,
    /** مواضع الخلاف المحسومة: موضع التقدير نفسه، وما حسمه المذهب في الأحوال. */
    val khilaf: List<String> = emptyList(),
) {
    val solved get() = unsupported == null
    fun total(estate: Estate): Long =
        estate.entries.sumOf { (h, n) -> (given[h] ?: 0) * n } + majhulGiven + baytAlMal + mawquf
}

object Taqdir {

    private val PLACEHOLDERS = setOf(Heir.HAML, Heir.MAFQUD, Heir.KHUNTHA)

    private fun plus(estate: Estate, h: Heir, k: Int): Estate =
        if (k <= 0) estate else estate + (h to (estate[h] ?: 0) + k)

    /**
     * @param estate الورثة **معلومو الحال** وحدهم (ولا يُذكر فيها المجهول، ولا رموزه المجرّدة).
     * @param majhul المجهول وجهته.
     */
    fun solve(estate: Estate, majhul: Majhul, madhhab: Madhhab? = null): TaqdirSolution {
        val known = estate.filterValues { it > 0 }
        require(known.keys.none { it in PLACEHOLDERS }) { "المجهول يُذكر بجهته لا برمزه المجرّد في التركة" }
        return when (majhul) {
            is KhunthaMushkil -> khuntha(known, majhul, madhhab)
            is Haml -> haml(known, majhul, madhhab)
            is Mafqud -> mafqud(known, majhul, madhhab)
        }
    }

    // ── الخنثى المشكل ─────────────────────────────────────────────────────────────
    private fun khuntha(known: Estate, k: KhunthaMushkil, madhhab: Madhhab?): TaqdirSolution {
        val method = when (madhhab) {
            null -> TaqdirMethod.AKHDHAR_WAQF                  // الأقلّ المتيقَّن على الأقوال كلّها
            Madhhab.HANAFI -> TaqdirMethod.ASWA_AL_HALAYN
            Madhhab.SHAFII -> TaqdirMethod.AKHDHAR_WAQF
            Madhhab.MALIKI -> TaqdirMethod.NISF
            Madhhab.HANBALI -> when (k.yurjaIttidah) {
                true -> TaqdirMethod.AKHDHAR_WAQF
                false -> TaqdirMethod.NISF
                null -> return TaqdirSolution(k, unsupported = Unsupported.KHUNTHA, madhhab = madhhab)
            }
        }
        val code = when (method) {
            TaqdirMethod.ASWA_AL_HALAYN -> Khilaf.KHUNTHA_ASWA
            TaqdirMethod.NISF -> Khilaf.KHUNTHA_NISF
            else -> Khilaf.KHUNTHA_AKHDHAR
        }
        val ahwal = listOf(
            Hal("dhakar", plus(known, k.jiha.male, 1), Faraid.solve(plus(known, k.jiha.male, 1), madhhab)),
            Hal("untha", plus(known, k.jiha.female, 1), Faraid.solve(plus(known, k.jiha.female, 1), madhhab)),
        )
        ahwal.firstOrNull { !it.solution.solved }?.let { return TaqdirSolution(k, unsupported = it.solution.unsupported, madhhab = madhhab) }
        // سهم رأس الخنثى في كل حال: سهمُ رأسِ صنفه فيها
        val khunthaIn = { i: Int -> ahwal[i].solution.sharesPerHead[if (i == 0) k.jiha.male else k.jiha.female] ?: 0L }
        val khilaf = merge(ahwal, if (madhhab != null) code else null)

        when (method) {
            TaqdirMethod.ASWA_AL_HALAYN -> {
                // الحنفية: للخنثى أقلُّ النصيبين، والمسألة تُحلّ على الحال التي هي أسوأ له (لا إيقاف)
                val f = ahwal.indices.map { Fraction(khunthaIn(it), ahwal[it].solution.corrected) }
                val pick = when {
                    f[0] < f[1] -> 0
                    f[1] < f[0] -> 1
                    // تساوى نصيبه في الحالين: فإن اختلف غيرُه بينهما فأيّ الحالين «أسوأ» لا يُعرف — يُعلن
                    shareFractions(ahwal[0], known) == shareFractions(ahwal[1], known) -> 0
                    else -> return TaqdirSolution(k, unsupported = Unsupported.KHUNTHA, madhhab = madhhab)
                }
                val s = ahwal[pick].solution
                return TaqdirSolution(k, method, ahwal, s.corrected,
                    given = known.keys.associateWith { s.sharesPerHead[it] ?: 0L },
                    majhulGiven = khunthaIn(pick), baytAlMal = s.baytAlMal, mawquf = 0,
                    madhhab = madhhab, khilaf = khilaf)
            }
            TaqdirMethod.NISF -> {
                // لكلٍّ نصفُ ما له ذكراً ونصفُ ما له أنثى: جامعةُ الحالين مضروبةً في عددهما (اثنين)
                val l = lcm(ahwal)
                val m = ahwal.map { l / it.solution.corrected }
                val given = known.keys.associateWith { h -> ahwal.indices.sumOf { (ahwal[it].solution.sharesPerHead[h] ?: 0L) * m[it] } }
                return TaqdirSolution(k, method, ahwal, 2 * l, given,
                    majhulGiven = ahwal.indices.sumOf { khunthaIn(it) * m[it] },
                    baytAlMal = ahwal.indices.sumOf { ahwal[it].solution.baytAlMal * m[it] },
                    madhhab = madhhab, khilaf = khilaf)
            }
            else -> {
                val base = akhdhar(known, ahwal, madhhab, k, khilaf)
                val majhulGiven = ahwal.indices.minOf { khunthaIn(it) * (base.jamia / ahwal[it].solution.corrected) }
                return base.copy(majhulGiven = majhulGiven, mawquf = base.mawquf - majhulGiven)
            }
        }
    }

    // ── الحمل ────────────────────────────────────────────────────────────────────
    /** أحوال الحمل: (ذكور، إناث). وأوّلها أن ينفصل ميّتاً (أو لا يكون حملٌ) فلا يرث. */
    private val HANAFI_AHWAL = listOf(0 to 0, 1 to 0, 0 to 1)                          // واحدٌ (أبو يوسف، وعليه الفتوى)
    private val HANBALI_AHWAL = listOf(0 to 0, 1 to 0, 0 to 1, 2 to 0, 0 to 2, 1 to 1)  // ذكران أو أنثيان أيّهما أوفر

    private fun haml(known: Estate, h: Haml, madhhab: Madhhab?): TaqdirSolution {
        val (method, code, counts) = when (madhhab) {
            // لا مذهب: لا حدَّ أدنى تتّفق عليه الأقوال (المالكية لا يقسمون شيئاً) — يُعلن
            null -> return TaqdirSolution(h, unsupported = Unsupported.HAML)
            Madhhab.MALIKI -> return TaqdirSolution(h, TaqdirMethod.WAQF_AL_QISMA, jamia = 1, mawquf = 1,
                given = known.keys.associateWith { 0L }, madhhab = madhhab, khilaf = listOf(Khilaf.HAML_WAQF_AL_QISMA))
            Madhhab.HANAFI -> Triple(TaqdirMethod.AKHDHAR_WAQF, Khilaf.HAML_WAHID, HANAFI_AHWAL)
            Madhhab.HANBALI -> Triple(TaqdirMethod.AKHDHAR_WAQF, Khilaf.HAML_ITHNAN, HANBALI_AHWAL)
            Madhhab.SHAFII -> Triple(TaqdirMethod.AKHDHAR_WAQF, Khilaf.HAML_LA_HADD, HANBALI_AHWAL)
        }
        val ahwalOf = { cs: List<Pair<Int, Int>> ->
            cs.map { (m, f) ->
                val e = plusHaml(known, h.jiha, m, f)
                Hal("haml_${m}_$f", e, if (e.isEmpty()) Solution(unsupported = Unsupported.NO_HEIRS) else Faraid.solve(e, madhhab))
            }
        }
        val ahwal = ahwalOf(counts)
        // انفصالُه ميّتاً ولا وارث غيره: لا يُعطى أحدٌ شيئاً الآن، ولا يُحتاج إلى حال الموت
        val usable = ahwal.filter { !(it.estate.isEmpty()) }
        usable.firstOrNull { !it.solution.solved }?.let { return TaqdirSolution(h, unsupported = it.solution.unsupported, madhhab = madhhab) }
        val khilaf = merge(usable, code)
        var out = akhdhar(known, usable, madhhab, h, khilaf).copy(method = method)
        if (madhhab == Madhhab.SHAFII) {
            // الشافعية: لا ضبط لعدد الحمل. فمن نقص أقلُّه بزيادة العدد من ثلاثةٍ إلى أربعة فلا حدَّ لنقصه
            // (يُقسم نصيبه على رؤوسٍ لا تنتهي) — فلا يُعطى شيئاً. ومن ثبت أقلُّه فذاك أقلُّه أبداً.
            val three = ahwalOf(listOf(3 to 0, 0 to 3))
            val four = ahwalOf(listOf(4 to 0, 0 to 4))
            (three + four).firstOrNull { !it.solution.solved }?.let {
                return TaqdirSolution(h, unsupported = it.solution.unsupported, madhhab = madhhab)
            }
            fun min3(x: Heir) = (usable + three).minOf { frac(it, x) }
            fun min4(x: Heir) = (usable + three + four).minOf { frac(it, x) }
            val laHadd = known.keys.filter { (out.given[it] ?: 0) > 0 && min4(it) < min3(it) }
            if (laHadd.isNotEmpty()) {
                val freed = laHadd.sumOf { (out.given[it] ?: 0) * (known[it] ?: 0) }
                out = out.copy(given = out.given + laHadd.associateWith { 0L }, mawquf = out.mawquf + freed, laHadd = laHadd)
            }
        }
        return out
    }

    private fun plusHaml(known: Estate, j: Jiha, males: Int, females: Int): Estate =
        if (j.male == j.female) plus(known, j.male, males + females)
        else plus(plus(known, j.male, males), j.female, females)

    // ── المفقود ──────────────────────────────────────────────────────────────────
    private fun mafqud(known: Estate, m: Mafqud, madhhab: Madhhab?): TaqdirSolution {
        require(m.heir !in PLACEHOLDERS && m.heir != Heir.DHU_RAHM) { "المفقود يُذكر بصنفه من الورثة: ${m.heir}" }
        val alive = plus(known, m.heir, 1)
        val ahwal = buildList {
            add(Hal("hayat", alive, Faraid.solve(alive, madhhab)))
            // وإن لم يكن وارثٌ غيره: لا يُعطى أحدٌ شيئاً الآن، وحالُ موته لا تغيّر ذلك
            if (known.isNotEmpty()) add(Hal("mawt", known, Faraid.solve(known, madhhab)))
        }
        ahwal.firstOrNull { !it.solution.solved }?.let { return TaqdirSolution(m, unsupported = it.solution.unsupported, madhhab = madhhab) }
        // يُعامَل الورثة بالأضرّ ويوقف نصيب المفقود وما فضل — وهذا متّفقٌ عليه في الحساب، والخلاف
        // في مدّة الانتظار لا في القسمة المؤقّتة؛ فلا رمز خلافٍ للتقدير نفسه هنا.
        return akhdhar(known, ahwal, madhhab, m, merge(ahwal, null))
            .copy(method = TaqdirMethod.AKHDHAR_WAQF)
    }

    // ── مشتركات ──────────────────────────────────────────────────────────────────
    /** معاملة الورثة بالأضرّ: لكلٍّ أقلُّ ما له في الأحوال من الجامعة، والباقي موقوف. */
    private fun akhdhar(
        known: Estate, ahwal: List<Hal>, madhhab: Madhhab?, majhul: Majhul, khilaf: List<String>,
    ): TaqdirSolution {
        val j = lcm(ahwal)
        val given = known.keys.associateWith { h -> ahwal.minOf { (it.solution.sharesPerHead[h] ?: 0L) * (j / it.solution.corrected) } }
        val bayt = ahwal.minOf { it.solution.baytAlMal * (j / it.solution.corrected) }
        val mawquf = j - known.entries.sumOf { (h, n) -> given.getValue(h) * n } - bayt
        return TaqdirSolution(majhul, TaqdirMethod.AKHDHAR_WAQF, ahwal, j, given, 0, bayt, mawquf,
            madhhab = madhhab, khilaf = khilaf)
    }

    private fun lcm(ahwal: List<Hal>): Long = ahwal.fold(1L) { a, h -> Fraction.lcm(a, h.solution.corrected) }

    /** نصيب رأس الوارث في حالٍ كسراً من التركة. */
    private fun frac(h: Hal, x: Heir) = Fraction(h.solution.sharesPerHead[x] ?: 0L, h.solution.corrected)

    /** أنصبة الورثة المعلومين في حالٍ، ومعها نصيب بيت المال — للمقارنة بين حالين. */
    private fun shareFractions(h: Hal, known: Estate) =
        known.keys.associateWith { frac(h, it) } to Fraction(h.solution.baytAlMal, h.solution.corrected)

    private fun merge(ahwal: List<Hal>, code: String?): List<String> =
        (listOfNotNull(code) + ahwal.flatMap { it.solution.khilaf }).distinct()
}
