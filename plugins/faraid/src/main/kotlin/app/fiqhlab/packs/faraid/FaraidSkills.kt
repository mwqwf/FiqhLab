package app.fiqhlab.packs.faraid

import kotlin.random.Random

/**
 * M5.5 مهارات باب الفرائض وأنماط أخطائه. المعرّفات ثابتة للأبد (INV-08): لا يُعاد استعمالها
 * ولا تُغيَّر، والمحذوف يُعلَّم ولا يُمحى. ولا نصّ هنا: كل رمز يقابله مفتاح نصّ في الواجهة (INV-11).
 */
object FaraidSkills {
    const val HAJB = "skill:faraid.hajb"
    const val ZAWJIYYA = "skill:faraid.fard_zawjiyya"
    const val UMM = "skill:faraid.fard_umm"
    const val UMARIYYA = "skill:faraid.umariyya"
    const val JADDAT = "skill:faraid.jaddat"
    const val BANAT = "skill:faraid.banat"
    const val TAKMILA = "skill:faraid.takmila"
    const val AB_JADD = "skill:faraid.ab_jadd"
    const val AKHAWAT = "skill:faraid.akhawat"
    const val WALAD_UMM = "skill:faraid.walad_umm"
    const val TASEEB_NAFS = "skill:faraid.taseeb_nafs"
    const val TASEEB_GHAYR = "skill:faraid.taseeb_ghayr"
    const val TASEEB_MAA_GHAYR = "skill:faraid.taseeb_maa_ghayr"
    const val ISTIGHRAQ = "skill:faraid.istighraq"
    const val AWL = "skill:faraid.awl"
    const val RADD = "skill:faraid.radd"
    const val TASHIH = "skill:faraid.tashih"
    const val JADD_IKHWA = "skill:faraid.jadd_ikhwa"
    const val MUSHARRAKA = "skill:faraid.musharraka"
    const val MUNASAKHA = "skill:faraid.munasakha"
    const val ARHAM = "skill:faraid.dhawu_al_arham"                // D-117: التنزيل والقرابة، أو «لا يرثون»

    val ALL = listOf(HAJB, ZAWJIYYA, UMM, UMARIYYA, JADDAT, BANAT, TAKMILA, AB_JADD, AKHAWAT, WALAD_UMM,
        TASEEB_NAFS, TASEEB_GHAYR, TASEEB_MAA_GHAYR, ISTIGHRAQ, AWL, RADD, TASHIH, JADD_IKHWA, MUSHARRAKA, MUNASAKHA, ARHAM)

    // ── مهارات التقدير (M5.1): مسألتها تركةٌ **ومجهولٌ بجهته**، فلا يطرحها مولّد التركة الواحدة
    // ولا شاشة التمرين الحالية؛ ولذلك هي خارج `ALL` (التي يأخذ منها التطبيق مجمّع تمارينه)، ومولّدها
    // `FaraidDrill.taqdirProblem`. والمعرّفات ثابتة للأبد (INV-08).
    const val KHUNTHA = "skill:faraid.khuntha"
    const val HAML = "skill:faraid.haml"
    const val MAFQUD = "skill:faraid.mafqud"
    val TAQDIR = listOf(KHUNTHA, HAML, MAFQUD)

    /** مهارات مسألة التقدير: مهارةُ بابها، ومهاراتُ أحوالها كلّها (فكلُّ حالٍ مسألةٌ تامّة تُحلّ). */
    fun ofTaqdir(t: TaqdirSolution): Set<String> {
        if (!t.solved) return emptySet()
        val out = LinkedHashSet<String>()
        out += when (t.majhul) {
            is KhunthaMushkil -> KHUNTHA
            is Haml -> HAML
            is Mafqud -> MAFQUD
        }
        t.ahwal.forEach { out += of(it.solution) }
        return out
    }

    /** المهارات التي تمتحنها مسألةٌ محلولة (من رموز حلّها لا من نصّ). */
    fun of(s: Solution): Set<String> {
        if (!s.solved) return emptySet()
        val out = LinkedHashSet<String>()
        if (s.blocked.isNotEmpty()) out += HAJB
        if (s.exhausted.isNotEmpty()) out += ISTIGHRAQ
        for (p in s.parts) {
            val c = p.code
            when {
                c.startsWith("fard:zawj") -> out += ZAWJIYYA
                c.startsWith("fard:umm_thuluth_al_baqi") -> { out += UMARIYYA; out += UMM }
                c.startsWith("fard:umm") -> out += UMM
                c.startsWith("fard:jadda") -> out += JADDAT
                c.startsWith("fard:bint_ibn") -> out += if (p.share.compareTo(Fraction(1, 6)) == 0) TAKMILA else BANAT
                c.startsWith("fard:bint") -> out += BANAT
                c.startsWith("fard:ab") || c == "taseeb:ab_wa_fard" -> out += AB_JADD
                c.startsWith("fard:ukht_li_ab") -> out += if (p.share.compareTo(Fraction(1, 6)) == 0) TAKMILA else AKHAWAT
                c.startsWith("fard:ukht") -> out += AKHAWAT
                c.startsWith("fard:walad_umm+tashrik") -> { out += MUSHARRAKA; out += WALAD_UMM }
                c.startsWith("fard:walad_umm") -> out += WALAD_UMM
                c == "taseeb:bil_nafs" -> out += TASEEB_NAFS
                c == "taseeb:bil_ghayr" -> out += TASEEB_GHAYR
                c == "taseeb:maa_al_ghayr" -> out += TASEEB_MAA_GHAYR
                c.startsWith("jadd:") || c.contains("maa_al_jadd") || c == "akdariyya" -> out += JADD_IKHWA
                c.startsWith("rahm:") -> out += ARHAM
            }
        }
        if (s.excluded.isNotEmpty()) out += ARHAM
        if (Khilaf.JADD_HAJB_IKHWA in s.khilaf) out += JADD_IKHWA
        if (Khilaf.NO_TASHRIK in s.khilaf) out += MUSHARRAKA
        if (s.awl > 0) out += AWL
        if (s.radd || s.baytAlMal > 0) out += RADD       // مسألةُ الفاضل: ردّاً أو بيتَ مال
        if (s.corrected != (if (s.awl > 0) s.awl else s.base)) out += TASHIH
        return out
    }
}

/** أنماط خطأ الباب (`err:faraid:*`) — تُضاف إلى أنماط المحرك العامة وتُعدّ في نموذج المتعلم. */
object FaraidErrors {
    const val GAVE_MAHJUB = "err:faraid:gave_mahjub"                // ورّث محجوباً
    const val WRONG_HAJB = "err:faraid:wrong_hajb"                  // حجب وارثاً
    const val AWL_IGNORED = "err:faraid:awl_ignored"                // زادت الفروض فلم يُعِل
    const val RADD_MISSED = "err:faraid:radd_missed"                // بقي فضلٌ بلا عاصب فلم يردّه
    const val RADD_ALA_ZAWJ = "err:faraid:radd_ala_zawj"            // ردّ على أحد الزوجين
    const val RADD_WHERE_NONE = "err:faraid:radd_where_none"        // ردَّ على مذهبٍ لا يرى الردّ
    const val UMARIYYA_MISSED = "err:faraid:umariyya_missed"        // أعطى الأم ثلث الكل في العمريّتين
    const val UMM_NOT_REDUCED = "err:faraid:umm_not_reduced"        // لم يحجب الأم إلى السدس
    const val UMM_WRONGLY_REDUCED = "err:faraid:umm_wrongly_reduced"
    const val TAKMILA_MISSED = "err:faraid:takmila_missed"          // أسقط تكملة الثلثين
    const val GHAYR_EQUAL = "err:faraid:ghayr_equal_split"          // سوّى بين الذكر والأنثى في التعصيب بالغير
    const val MIXED_MADHHAB = "err:faraid:mixed_madhhab"            // جوابه صحيحٌ على مذهبٍ آخر
    const val SUM_NOT_ONE = "err:faraid:sum_not_one"                // لم تستوعب الأنصبة التركة
    const val WRONG_SHARE = "err:faraid:wrong_share"
    const val TAQDIR_HAL_WAHID = "err:faraid:taqdir_hal_wahid"      // بنى مسألة التقدير على حالٍ واحدة
}

/**
 * مُشخِّص جواب الطالب (M5.5): الجواب نصيبُ كل صنفٍ من التركة كسراً، والتشخيص رموزٌ لا نصوص.
 * يُقارَن بالحلّ الصحيح وبحلول المذاهب الأخرى، فيُسمّى الخطأ بسببه لا بـ«خطأ» مبهم.
 */
object FaraidDiagnosis {

    /** نصيب الصنف كلّه من التركة في الحلّ. */
    fun shareOf(s: Solution, estate: Estate, h: Heir): Fraction =
        Fraction((s.sharesPerHead[h] ?: 0) * (estate[h] ?: 0), s.corrected.coerceAtLeast(1))

    fun answerOf(s: Solution, estate: Estate): Map<Heir, Fraction> =
        estate.filterValues { it > 0 }.keys.associateWith { shareOf(s, estate, it) }

    private fun eq(a: Fraction?, b: Fraction?) = (a ?: Fraction.ZERO).compareTo(b ?: Fraction.ZERO) == 0

    fun diagnose(estate: Estate, madhhab: Madhhab?, given: Map<Heir, Fraction>): List<String> {
        val s = Faraid.solve(estate, madhhab)
        require(s.solved) { "لا يُشخَّص جوابٌ على مسألةٍ لم تُحلّ: ${s.unsupported}" }
        val right = answerOf(s, estate)
        val heirs = right.keys
        if (heirs.all { eq(given[it], right[it]) }) return emptyList()
        val out = LinkedHashSet<String>()
        val g = { h: Heir -> given[h] ?: Fraction.ZERO }
        val sum = heirs.fold(Fraction.ZERO) { a, h -> a + g(h) }

        for (h in heirs) {
            val blocked = s.blocked.any { it.heir == h }
            if (blocked && g(h).isPositive) out += FaraidErrors.GAVE_MAHJUB
            if (!blocked && h !in s.exhausted && right.getValue(h).isPositive && g(h).isZero) {
                out += if ((h == Heir.SON_DAUGHTER || h == Heir.PAT_SISTER) &&
                    s.parts.any { h in it.members && it.share.compareTo(Fraction(1, 6)) == 0 }
                ) FaraidErrors.TAKMILA_MISSED else FaraidErrors.WRONG_HAJB
            }
        }
        if (s.awl > 0 && sum > Fraction.ONE) out += FaraidErrors.AWL_IGNORED
        // مذهبٌ لا يرى الردّ (مالك والشافعي): مَن وزّع التركة كلّها لم يُخطئ حساباً بل خالف مذهبه
        if (s.baytAlMal > 0 && sum.compareTo(Fraction.ONE) == 0) out += FaraidErrors.RADD_WHERE_NONE
        if (s.radd) {
            val spouse = heirs.firstOrNull { it.isSpouse }
            if (spouse != null && g(spouse) > right.getValue(spouse)) out += FaraidErrors.RADD_ALA_ZAWJ
            else if (sum < Fraction.ONE) out += FaraidErrors.RADD_MISSED
        }
        if (Heir.MOTHER in heirs && !eq(g(Heir.MOTHER), right[Heir.MOTHER])) {
            val m = g(Heir.MOTHER)
            val umariyya = s.parts.any { it.code == "fard:umm_thuluth_al_baqi" }
            when {
                umariyya && eq(m, Fraction(1, 3)) -> out += FaraidErrors.UMARIYYA_MISSED
                eq(m, Fraction(1, 3)) && eq(right[Heir.MOTHER], Fraction(1, 6)) -> out += FaraidErrors.UMM_NOT_REDUCED
                eq(m, Fraction(1, 6)) && !s.radd && eq(right[Heir.MOTHER], Fraction(1, 3)) -> out += FaraidErrors.UMM_WRONGLY_REDUCED
            }
        }
        // التعصيب بالغير: سوّى الطالب بين رأس الذكر ورأس الأنثى
        for (p in s.parts.filter { it.code == "taseeb:bil_ghayr" && it.members.size == 2 }) {
            val (male, female) = p.members.keys.partition { it.male }.let { it.first.first() to it.second.first() }
            val perMale = g(male) / Fraction(p.members.getValue(male).toLong())
            val perFemale = g(female) / Fraction(p.members.getValue(female).toLong())
            if (g(male).isPositive && perMale.compareTo(perFemale) == 0) out += FaraidErrors.GHAYR_EQUAL
        }
        // جوابٌ صحيح على مذهبٍ آخر = خلطٌ بين المذاهب (نظير mixed_scopes العامّ)
        if (madhhab != null) for (m in Madhhab.entries.filter { it != madhhab }) {
            val o = Faraid.solve(estate, m)
            if (o.solved && answerOf(o, estate).let { a -> heirs.all { eq(given[it], a[it]) } }) {
                out += FaraidErrors.MIXED_MADHHAB
                break
            }
        }
        // المتوقَّع مجموعُ أنصبة الورثة، وقد يكون دون الواحد إذا كان الفاضل لبيت المال
        val rightSum = heirs.fold(Fraction.ZERO) { a, h -> a + right.getValue(h) }
        if (out.isEmpty()) out += if (sum.compareTo(rightSum) != 0) FaraidErrors.SUM_NOT_ONE else FaraidErrors.WRONG_SHARE
        return out.toList()
    }

    /**
     * جوابُ مسألة التقدير (M6): ما يُعطاه كلُّ صنفٍ **الآن** كسراً من التركة — والموقوفُ لا يُسأل عنه.
     * ونصيبُ الخنثى المشكل بمفتاح `Heir.KHUNTHA` (والحمل والمفقود لا يُعطيان شيئاً قبل البيان).
     */
    fun answerOfTaqdir(t: TaqdirSolution, estate: Estate): Map<Heir, Fraction> {
        val out = LinkedHashMap<Heir, Fraction>()
        estate.filterValues { it > 0 }.forEach { (h, n) -> out[h] = Fraction((t.given[h] ?: 0L) * n, t.jamia) }
        if (t.majhul is KhunthaMushkil) out[Heir.KHUNTHA] = Fraction(t.majhulGiven, t.jamia)
        return out
    }

    /**
     * مُشخِّص جواب مسألة التقدير: مَن أعطى صنفاً نصيبَه في **حالٍ واحدة** من الأحوال فقد بنى على تلك
     * الحال وحدها (`TAQDIR_HAL_WAHID`)، ومَن طابق جوابُه مذهباً آخر خلط المذاهب؛ وإلا فنصيبٌ غير صحيح.
     */
    fun diagnoseTaqdir(estate: Estate, majhul: Majhul, madhhab: Madhhab?, given: Map<Heir, Fraction>): List<String> {
        val t = Taqdir.solve(estate, majhul, madhhab)
        require(t.solved) { "لا يُشخَّص جوابٌ على مسألةٍ لم تُحلّ: ${t.unsupported}" }
        val right = answerOfTaqdir(t, estate)
        val wrong = right.keys.filter { !eq(given[it], right[it]) }
        if (wrong.isEmpty()) return emptyList()
        val out = LinkedHashSet<String>()
        // نصيبُ الصنف كلّه في حالٍ بعينها (والخنثى برأسه في صنف جهته من تلك الحال)
        fun inHal(hal: Hal, h: Heir): Fraction {
            val s = hal.solution
            if (h != Heir.KHUNTHA) return Fraction((s.sharesPerHead[h] ?: 0L) * (estate[h] ?: 0), s.corrected)
            val k = majhul as KhunthaMushkil
            return Fraction(s.sharesPerHead[if (hal.code == "dhakar") k.jiha.male else k.jiha.female] ?: 0L, s.corrected)
        }
        if (wrong.any { h -> t.ahwal.any { hal -> eq(given[h], inHal(hal, h)) } }) out += FaraidErrors.TAQDIR_HAL_WAHID
        if (madhhab != null) for (m in Madhhab.entries.filter { it != madhhab }) {
            val o = Taqdir.solve(estate, majhul, m)
            if (o.solved && answerOfTaqdir(o, estate).let { a -> right.keys.all { eq(given[it], a[it]) } }) {
                out += FaraidErrors.MIXED_MADHHAB
                break
            }
        }
        if (out.isEmpty()) out += FaraidErrors.WRONG_SHARE
        return out.toList()
    }
}

/**
 * مولّد مسائل التدريب (M5.5): مسألةٌ تمتحن مهارةً مسمّاة، حتميّةٌ بالبذرة، صغيرةٌ ما أمكن.
 * ولا يولَّد إلا ما يحلّه الحلّال — فما لا يُدعم لا يصير تمريناً.
 */
object FaraidDrill {
    /**
     * ⛔ **الورثةُ المانعون خارجَ مولّد التمارين:** الحملُ والمفقودُ والخنثى وذو الرحم تُعلَن
     * ولا تُقسَم (D-083)، فتركةٌ فيها أحدُهم لا يحلّها الحلّالُ فلا تصلح تمريناً. وإدخالُهم في
     * البِركة **أضعف المولّدَ صامتاً** حتى عجز عن توليد مسألةِ المشرّكة (كشفه اختبارٌ قائم).
     */
    private val BLOCKING = setOf(Heir.HAML, Heir.MAFQUD, Heir.KHUNTHA, Heir.DHU_RAHM, Heir.JADDA_BAIDA)
    private val WEIGHTED = Heir.entries.filter { it !in BLOCKING } +
        listOf(Heir.SON, Heir.DAUGHTER, Heir.MOTHER, Heir.FATHER, Heir.WIFE,
        Heir.HUSBAND, Heir.FULL_BROTHER, Heir.FULL_SISTER, Heir.GRANDFATHER, Heir.MAT_SIBLING)
    private val SINGLE = setOf(Heir.HUSBAND, Heir.FATHER, Heir.MOTHER, Heir.GRANDFATHER, Heir.GRANDMOTHER_MAT, Heir.GRANDMOTHER_PAT,
        Heir.MAT_GRANDFATHER)

    /**
     * مجمّع تمارين الشاشة (M6): مهاراتُ التركة الواحدة (`FaraidSkills.ALL`) ثم مهاراتُ التقدير
     * (`FaraidSkills.TAQDIR`) **مجمّعاً منفصلاً** يُضمّ إليها — فلا تدخل مولّدَ التركة الواحدة، ويُفرَّق
     * بينهما بـ`isTaqdir`. وما لا يُحلّ بلا مذهب يُستبعد حين لا مذهب (المناسخة تمرينُها مسألتان، فخارجه).
     */
    fun pool(madhhab: Madhhab?): List<String> =
        (FaraidSkills.ALL - FaraidSkills.MUNASAKHA).filter {
            madhhab != null || (it != FaraidSkills.JADD_IKHWA && it != FaraidSkills.MUSHARRAKA)
        } + FaraidSkills.TAQDIR.filter { madhhab != null || it != FaraidSkills.HAML }   // الحمل بلا مذهب يُعلن ولا يُقسم

    fun isTaqdir(skill: String) = skill in FaraidSkills.TAQDIR

    fun problem(skill: String, seed: Int, madhhab: Madhhab? = null, maxHeirs: Int = 5): Estate? {
        require(skill in FaraidSkills.ALL) { "مهارة غير معروفة: $skill" }
        if (skill == FaraidSkills.MUNASAKHA) return null     // تمرينها مسألتان، يولَّد في Munasakhat
        val rnd = Random(seed)
        repeat(20_000) {
            val k = rnd.nextInt(1, maxHeirs + 1)
            val e = mutableMapOf<Heir, Int>()
            repeat(k) {
                val h = WEIGHTED[rnd.nextInt(WEIGHTED.size)]
                e[h] = if (h in SINGLE) 1 else if (h == Heir.WIFE) rnd.nextInt(1, 3) else rnd.nextInt(1, 4)
            }
            if (Heir.HUSBAND in e && Heir.WIFE in e) e.remove(Heir.WIFE)
            val s = runCatching { Faraid.solve(e, madhhab) }.getOrNull() ?: return@repeat
            if (skill in FaraidSkills.of(s)) return e
        }
        return null
    }

    /**
     * مسألة تقديرٍ تمتحن مهارةً من `FaraidSkills.TAQDIR`: ورثةٌ معلومون ومجهولٌ بجهته، حتميّةٌ بالبذرة.
     * ولا يولَّد إلا ما يحلّه `Taqdir.solve` بالمذهب المسؤول عنه (فالحمل بلا مذهبٍ لا يصير تمريناً).
     */
    fun taqdirProblem(skill: String, seed: Int, madhhab: Madhhab? = null, maxHeirs: Int = 3): Pair<Estate, Majhul>? {
        require(skill in FaraidSkills.TAQDIR) { "مهارة تقدير غير معروفة: $skill" }
        val rnd = Random(seed)
        val jihat = Jiha.entries
        val mafqudPool = Heir.entries.filter { it !in BLOCKING }
        repeat(5_000) {
            val e = mutableMapOf<Heir, Int>()
            repeat(rnd.nextInt(1, maxHeirs + 1)) {
                val h = WEIGHTED[rnd.nextInt(WEIGHTED.size)]
                e[h] = if (h in SINGLE) 1 else if (h == Heir.WIFE) rnd.nextInt(1, 3) else rnd.nextInt(1, 3)
            }
            if (Heir.HUSBAND in e && Heir.WIFE in e) e.remove(Heir.WIFE)
            val m: Majhul = when (skill) {
                FaraidSkills.KHUNTHA -> KhunthaMushkil(jihat[rnd.nextInt(jihat.size)], yurjaIttidah = rnd.nextBoolean())
                FaraidSkills.HAML -> Haml(jihat[rnd.nextInt(jihat.size)])
                else -> Mafqud(mafqudPool[rnd.nextInt(mafqudPool.size)])
            }
            val t = runCatching { Taqdir.solve(e, m, madhhab) }.getOrNull() ?: return@repeat
            if (skill in FaraidSkills.ofTaqdir(t)) return e to m
        }
        return null
    }
}
