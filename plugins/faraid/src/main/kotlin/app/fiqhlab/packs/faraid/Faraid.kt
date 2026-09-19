package app.fiqhlab.packs.faraid

import app.fiqhlab.packs.faraid.Heir.DAUGHTER
import app.fiqhlab.packs.faraid.Heir.FATHER
import app.fiqhlab.packs.faraid.Heir.FULL_BROTHER
import app.fiqhlab.packs.faraid.Heir.FULL_COUSIN
import app.fiqhlab.packs.faraid.Heir.FULL_NEPHEW
import app.fiqhlab.packs.faraid.Heir.FULL_SISTER
import app.fiqhlab.packs.faraid.Heir.FULL_UNCLE
import app.fiqhlab.packs.faraid.Heir.GRANDFATHER
import app.fiqhlab.packs.faraid.Heir.GRANDMOTHER_MAT
import app.fiqhlab.packs.faraid.Heir.GRANDMOTHER_PAT
import app.fiqhlab.packs.faraid.Heir.HUSBAND
import app.fiqhlab.packs.faraid.Heir.MAT_SIBLING
import app.fiqhlab.packs.faraid.Heir.MOTHER
import app.fiqhlab.packs.faraid.Heir.PAT_BROTHER
import app.fiqhlab.packs.faraid.Heir.PAT_COUSIN
import app.fiqhlab.packs.faraid.Heir.PAT_NEPHEW
import app.fiqhlab.packs.faraid.Heir.PAT_SISTER
import app.fiqhlab.packs.faraid.Heir.PAT_UNCLE
import app.fiqhlab.packs.faraid.Heir.SON
import app.fiqhlab.packs.faraid.Heir.SON_DAUGHTER
import app.fiqhlab.packs.faraid.Heir.SON_SON
import app.fiqhlab.packs.faraid.Heir.WIFE

/**
 * حلّال المواريث (M5.1): الحجب، ثم الفروض، ثم التعصيب، ثم العول أو الردّ، ثم التصحيح.
 *
 * ⛔ **وما لا يُدعم يُعلن برمزه ولا يُقرَّب** (شرط إكمال M5): الجد مع الإخوة، والمشرّكة، وذوو
 * الأرحام، والردّ على الزوجين — كلّها مواضع خلاف تنتظر تبديل المذهب (M5.2) ودعاوى R2 (M5.3).
 * ولا يُبنى على هذا الحلّال عرضٌ للمستخدم قبل ذلك.
 *
 * والحساب كلّه بكسورٍ صحيحة (`Fraction`) بلا فاصلة عائمة.
 */
object Faraid {

    private val ASABA_CHAIN = listOf(
        SON, SON_SON, FATHER, GRANDFATHER, FULL_BROTHER, PAT_BROTHER,
        FULL_NEPHEW, PAT_NEPHEW, FULL_UNCLE, PAT_UNCLE, FULL_COUSIN, PAT_COUSIN,
    )
    /** أنثى تُعصَّب بأخيها في نفس الدرجة (العصبة بالغير). */
    private val BY_OTHER = mapOf(
        SON to DAUGHTER, SON_SON to SON_DAUGHTER, FULL_BROTHER to FULL_SISTER, PAT_BROTHER to PAT_SISTER,
    )

    /** الواحد الذي لا يتعدّد: لا أبوان اثنان، ولا جدّان من جهة. */
    private val SINGLE = listOf(HUSBAND, FATHER, MOTHER, GRANDFATHER, GRANDMOTHER_MAT, GRANDMOTHER_PAT)

    /**
     * تركةٌ محالة (لا مختلفٌ فيها): زوجٌ وزوجةٌ معاً، أو تعدّدُ مَن لا يتعدّد، أو أكثر من أربع
     * زوجات. تُرفض بخطأ برمجيّ لا بـ`Unsupported` — فليست مسألةً فقهية أصلاً.
     */
    fun validate(estate: Estate) {
        val c = estate.filterValues { it > 0 }
        require(!(c.containsKey(HUSBAND) && c.containsKey(WIFE))) { "زوج وزوجة في تركة واحدة" }
        SINGLE.forEach { require((c[it] ?: 0) <= 1) { "تعدّد مَن لا يتعدّد: $it" } }
        require((c[WIFE] ?: 0) <= 4) { "أكثر من أربع زوجات" }
    }

    fun solve(estate: Estate): Solution {
        validate(estate)
        val c = estate.filterValues { it > 0 }
        if (c.isEmpty()) return Solution(unsupported = Unsupported.NO_HEIRS)
        val n = { h: Heir -> c[h] ?: 0 }

        val maleDesc = n(SON) > 0 || n(SON_SON) > 0
        val femaleDesc = n(DAUGHTER) > 0 || n(SON_DAUGHTER) > 0
        val desc = maleDesc || femaleDesc                       // فرع وارث
        val siblingsAll = n(FULL_BROTHER) + n(FULL_SISTER) + n(PAT_BROTHER) + n(PAT_SISTER) + n(MAT_SIBLING)

        // ⛔ مواضع الخلاف: تُعلن قبل أي حساب
        val anyBrotherhood = n(FULL_BROTHER) + n(FULL_SISTER) + n(PAT_BROTHER) + n(PAT_SISTER) > 0
        if (n(GRANDFATHER) > 0 && n(FATHER) == 0 && anyBrotherhood) {
            return Solution(unsupported = Unsupported.JADD_MA_AL_IKHWA)
        }
        val mushtarika = n(HUSBAND) > 0 && (n(MOTHER) > 0 || n(GRANDMOTHER_MAT) + n(GRANDMOTHER_PAT) > 0) &&
            n(MAT_SIBLING) >= 2 && n(FULL_BROTHER) > 0 && n(FATHER) == 0 && !desc
        if (mushtarika) return Solution(unsupported = Unsupported.MUSHARRAKA)

        val blocked = mutableListOf<Hajb>()
        fun block(h: Heir, by: Heir) {
            if (n(h) > 0 && blocked.none { it.heir == h }) blocked += Hajb(h, by)
        }
        val lowerAsaba = listOf(FULL_NEPHEW, PAT_NEPHEW, FULL_UNCLE, PAT_UNCLE, FULL_COUSIN, PAT_COUSIN)
        val siblings = listOf(FULL_BROTHER, FULL_SISTER, PAT_BROTHER, PAT_SISTER, MAT_SIBLING)

        if (n(SON) > 0) listOf(SON_SON, SON_DAUGHTER).forEach { block(it, SON) }
        if (desc) block(MAT_SIBLING, if (n(SON) > 0) SON else if (n(DAUGHTER) > 0) DAUGHTER else SON_SON)
        if (maleDesc) (siblings + lowerAsaba).forEach { block(it, if (n(SON) > 0) SON else SON_SON) }
        if (n(FATHER) > 0) (siblings + lowerAsaba + GRANDFATHER + GRANDMOTHER_PAT).forEach { block(it, FATHER) }
        if (n(MOTHER) > 0) listOf(GRANDMOTHER_MAT, GRANDMOTHER_PAT).forEach { block(it, MOTHER) }
        if (n(GRANDFATHER) > 0 && n(FATHER) == 0) (lowerAsaba + MAT_SIBLING).forEach { block(it, GRANDFATHER) }
        if (n(FULL_BROTHER) > 0) (listOf(PAT_BROTHER, PAT_SISTER) + lowerAsaba).forEach { block(it, FULL_BROTHER) }
        if (n(DAUGHTER) >= 2 && n(SON_SON) == 0) block(SON_DAUGHTER, DAUGHTER)
        // الأخت الشقيقة العصبة مع الغير كالأخ الشقيق: تحجب مَن دونها
        val fullSisterAsaba = n(FULL_SISTER) > 0 && n(FULL_BROTHER) == 0 && n(FATHER) == 0 && !maleDesc && femaleDesc
        if (fullSisterAsaba) (listOf(PAT_BROTHER, PAT_SISTER) + lowerAsaba).forEach { block(it, FULL_SISTER) }
        if (n(FULL_SISTER) >= 2 && n(PAT_BROTHER) == 0 && n(FULL_BROTHER) == 0 && !fullSisterAsaba) {
            block(PAT_SISTER, FULL_SISTER)
        }
        // والأخت لأب كذلك: إن صارت عصبةً مع الغير حجبت مَن دونها (ابنَ الأخ والعمّ وابنه)
        val patSisterAsaba = n(PAT_SISTER) > 0 && n(PAT_BROTHER) == 0 && n(FULL_SISTER) == 0 &&
            n(FULL_BROTHER) == 0 && n(FATHER) == 0 && !maleDesc && femaleDesc
        if (patSisterAsaba) lowerAsaba.forEach { block(it, PAT_SISTER) }
        if (n(PAT_BROTHER) > 0 && blocked.none { it.heir == PAT_BROTHER }) lowerAsaba.forEach { block(it, PAT_BROTHER) }
        // العصبة بالنفس: الأقرب يحجب مَن دونه — ولا يدخل هنا الأب والجد فلهما فرضٌ لا يسقط
        val live = { h: Heir -> n(h) > 0 && blocked.none { it.heir == h } }
        val nearest = ASABA_CHAIN.firstOrNull { live(it) }
        if (nearest != null) lowerAsaba.filter { live(it) && it != nearest }.forEach { block(it, nearest) }
        val ok = { h: Heir -> n(h) > 0 && blocked.none { it.heir == h } }
        val patriarch = if (ok(FATHER)) FATHER else if (ok(GRANDFATHER)) GRANDFATHER else null

        // ── الفروض ───────────────────────────────────────────────────────────────
        val parts = mutableListOf<Part>()
        fun add(code: String, share: Fraction, vararg who: Heir) {
            val members = who.associateWith { n(it) }.filterValues { it > 0 }
            if (members.isEmpty() || share.isZero) return
            val maleWeight = if (members.keys.any { !it.male }) 2L else 1L
            val heads = members.entries.sumOf { (h, k) -> (if (h.male) maleWeight else 1L) * k }
            parts += Part(code, members, heads, share, maleWeight)
        }

        val spouse = when {
            ok(HUSBAND) -> Fraction(1, if (desc) 4 else 2)
            ok(WIFE) -> Fraction(1, if (desc) 8 else 4)
            else -> Fraction.ZERO
        }
        if (ok(HUSBAND)) add("fard:zawj", spouse, HUSBAND) else if (ok(WIFE)) add("fard:zawja", spouse, WIFE)

        // العمريّتان: زوج أو زوجة مع أبوين ولا فرع ولا جمع من الإخوة ⇒ للأم ثلث الباقي
        val umariyya = (ok(HUSBAND) || ok(WIFE)) && ok(MOTHER) && ok(FATHER) && !desc && siblingsAll < 2
        if (ok(MOTHER)) {
            val motherShare = when {
                umariyya -> (Fraction.ONE - spouse) * Fraction(1, 3)
                desc || siblingsAll >= 2 -> Fraction(1, 6)   // الإخوة يحجبونها نقصاناً ولو حجبهم الأب
                else -> Fraction(1, 3)
            }
            add(if (umariyya) "fard:umm_thuluth_al_baqi" else "fard:umm", motherShare, MOTHER)
        } else {
            val grans = listOf(GRANDMOTHER_MAT, GRANDMOTHER_PAT).filter { ok(it) }
            if (grans.isNotEmpty()) add("fard:jadda", Fraction(1, 6), *grans.toTypedArray())
        }

        // البنات وبنات الابن
        val daughtersAsaba = ok(SON)
        if (ok(DAUGHTER) && !daughtersAsaba) {
            add("fard:bint", if (n(DAUGHTER) == 1) Fraction(1, 2) else Fraction(2, 3), DAUGHTER)
        }
        val sonDaughtersAsaba = ok(SON_SON)
        if (ok(SON_DAUGHTER) && !sonDaughtersAsaba) {
            val share = when {
                n(DAUGHTER) == 0 -> if (n(SON_DAUGHTER) == 1) Fraction(1, 2) else Fraction(2, 3)
                n(DAUGHTER) == 1 -> Fraction(1, 6)          // تكملة الثلثين
                else -> Fraction.ZERO
            }
            add("fard:bint_ibn", share, SON_DAUGHTER)
        }

        // الأب (أو الجد مقامه): مع الفرع الوارث سدسٌ، وإن كان الفرع أنثى فله السدس والباقي،
        // وبلا فرعٍ عصبةٌ محض.
        if (patriarch != null && desc) add("fard:ab", Fraction(1, 6), patriarch)

        // الأخوات: شقيقات ثم لأب، ومع الفرع الأنثى عصبةٌ مع الغير لا فرض
        val fullSistersFard = ok(FULL_SISTER) && !ok(FULL_BROTHER) && !fullSisterAsaba
        if (fullSistersFard) {
            add("fard:ukht_shaqiqa", if (n(FULL_SISTER) == 1) Fraction(1, 2) else Fraction(2, 3), FULL_SISTER)
        }
        val patSisterAsabaMaaGhayr = patSisterAsaba && ok(PAT_SISTER)
        if (ok(PAT_SISTER) && !ok(PAT_BROTHER) && !patSisterAsabaMaaGhayr) {
            val share = when {
                n(FULL_SISTER) == 0 -> if (n(PAT_SISTER) == 1) Fraction(1, 2) else Fraction(2, 3)
                fullSistersFard && n(FULL_SISTER) == 1 -> Fraction(1, 6)   // تكملة الثلثين
                else -> Fraction.ZERO
            }
            add("fard:ukht_li_ab", share, PAT_SISTER)
        }

        // ولد الأم: ذكره كأنثاه
        if (ok(MAT_SIBLING)) {
            add("fard:walad_umm", if (n(MAT_SIBLING) == 1) Fraction(1, 6) else Fraction(1, 3), MAT_SIBLING)
        }

        val fards = parts.fold(Fraction.ZERO) { a, p -> a + p.share }
        // أصل المسألة يُؤخذ من مقامات **الفروض** قبل ضمّ الباقي تعصيباً: مسألةٌ فيها سدسٌ
        // أصلها ستة وإن صار نصيب الأب بعد الباقي نصفاً.
        val fardDens = parts.map { it.share.d }

        // ── التعصيب ──────────────────────────────────────────────────────────────
        val head = ASABA_CHAIN.firstOrNull { ok(it) }
        val asabaMembers: List<Heir> = when {
            head != null -> listOfNotNull(head, BY_OTHER[head]?.takeIf { ok(it) })
            fullSisterAsaba -> listOf(FULL_SISTER)
            patSisterAsabaMaaGhayr -> listOf(PAT_SISTER)
            else -> emptyList()
        }
        val residue = Fraction.ONE - fards
        var radd = false
        val exhausted = if (asabaMembers.isNotEmpty() && !residue.isPositive) asabaMembers else emptyList()
        if (asabaMembers.isNotEmpty() && residue.isPositive) {
            val code = when {
                head == FATHER || head == GRANDFATHER -> "taseeb:ab_wa_fard"
                asabaMembers.size > 1 -> "taseeb:bil_ghayr"
                head == null -> "taseeb:maa_al_ghayr"
                else -> "taseeb:bil_nafs"
            }
            // الأب والجد: السدس فرضاً مع الفرع الأنثى، والباقي تعصيباً — يُضمّان في نصيب واحد
            val existing = parts.indexOfFirst { it.code == "fard:ab" && head == patriarch }
            if (existing >= 0) {
                parts[existing] = parts[existing].copy(code = code, share = parts[existing].share + residue)
            } else {
                add(code, residue, *asabaMembers.toTypedArray())
            }
        } else if (residue.isPositive) {
            // لا عاصب: ردٌّ على أصحاب الفروض غير الزوجين
            val raddIdx = parts.indices.filter { i -> parts[i].members.keys.none { it.isSpouse } }
            if (raddIdx.isEmpty()) return Solution(unsupported = Unsupported.RADD_ALA_ZAWJ)
            radd = true
            val sum = raddIdx.fold(Fraction.ZERO) { a, i -> a + parts[i].share }
            for (i in raddIdx) {
                val p = parts[i]
                parts[i] = p.copy(code = p.code + "+radd", share = (p.share / sum) * (Fraction.ONE - spouse))
            }
        }
        if (parts.isEmpty()) return Solution(unsupported = Unsupported.DHAWU_AL_ARHAM)

        // ── الأصل والعول والتصحيح ────────────────────────────────────────────────
        // وفي الردّ يُجعل الأصل من سهام أصحاب الفروض أنفسهم بعد الردّ، لا من مقاماتٍ سقطت
        val dens = parts.map { it.share.d } + if (radd) emptyList() else fardDens
        val base = dens.fold(1L) { a, d -> Fraction.lcm(a, d) }
        val raw = parts.map { (it.share * base).n }          // سهام كل نصيبٍ من الأصل
        val sum = parts.fold(Fraction.ZERO) { a, p -> a + p.share }
        // عالت: يُقسَم على مجموع السهام لا على الأصل (والأصل يبقى مذكوراً)
        val awl = if (sum > Fraction.ONE) raw.sum() else 0L
        val pot = if (awl > 0) awl else base
        // التصحيح: انكسارُ سهام نصيبٍ على رؤوسه يُضرب بأقل عددٍ يُذهبه (تبايناً أو توافقاً)
        var factor = 1L
        for ((i, p) in parts.withIndex()) {
            factor = Fraction.lcm(factor, p.heads / Fraction.gcd(raw[i], p.heads).coerceAtLeast(1))
        }
        val corrected = pot * factor
        val perHead = mutableMapOf<Heir, Long>()
        for ((i, p) in parts.withIndex()) {
            val unit = raw[i] * factor / p.heads
            for (h in p.members.keys) perHead[h] = unit * if (h.male) p.maleWeight else 1
        }
        return Solution(parts, base, awl, corrected, perHead, blocked, exhausted, radd)
    }
}
