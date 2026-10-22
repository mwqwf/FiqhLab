package app.fiqhlab.packs.faraid

import app.fiqhlab.packs.faraid.Heir.DAUGHTER
import app.fiqhlab.packs.faraid.Heir.DHU_RAHM
import app.fiqhlab.packs.faraid.Heir.FATHER
import app.fiqhlab.packs.faraid.Heir.FULL_BROTHER
import app.fiqhlab.packs.faraid.Heir.FULL_COUSIN
import app.fiqhlab.packs.faraid.Heir.HAML
import app.fiqhlab.packs.faraid.Heir.KHUNTHA
import app.fiqhlab.packs.faraid.Heir.MAFQUD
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
import app.fiqhlab.packs.faraid.Heir.SON_SON_LOWER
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
        SON, SON_SON, SON_SON_LOWER, FATHER, GRANDFATHER, FULL_BROTHER, PAT_BROTHER,
        FULL_NEPHEW, PAT_NEPHEW, FULL_UNCLE, PAT_UNCLE, FULL_COUSIN, PAT_COUSIN,
    )
    /** أنثى تُعصَّب بأخيها في نفس الدرجة (العصبة بالغير). */
    private val BY_OTHER = mapOf(
        SON to DAUGHTER, SON_SON to SON_DAUGHTER, FULL_BROTHER to FULL_SISTER, PAT_BROTHER to PAT_SISTER,
    )

    /** الواحد الذي لا يتعدّد: لا أبوان اثنان، ولا جدّان من جهة. */
    private val SINGLE = listOf(HUSBAND, FATHER, MOTHER, GRANDFATHER, GRANDMOTHER_MAT, GRANDMOTHER_PAT, Heir.MAT_GRANDFATHER)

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

    /**
     * `madhhab == null`: كل موضع خلافٍ يُعلن `Unsupported`. وبمذهبٍ مسمّى يُحسم بقوله، ويُسجَّل
     * رمز الموضع في `Solution.khilaf` ليُحال في الشرح إلى دعواه (M5.2).
     */
    fun solve(estate: Estate, madhhab: Madhhab? = null, wasait: Map<Heir, Int> = emptyMap()): Solution {
        validate(estate)
        val c = estate.filterValues { it > 0 }
        if (c.isEmpty()) return Solution(unsupported = Unsupported.NO_HEIRS)

        // ⛔⛔ **قبل كلّ حساب:** الحملُ والمفقودُ والخنثى **برموزها المجرّدة** تمنع القسمةَ ولا تدخلها:
        // نصيبُ غيرهم لا يُعرف حتى تُعرف جهتُهم. وحسابُها بالتقدير (الأحوال ثم الأضرّ أو النصف
        // والإيقاف) في `Taqdir.solve` بجهةٍ مسمّاة — ولا يُقسَم هنا شيءٌ «مؤقّتاً» بلا تلك الطريقة.
        when {
            (c[HAML] ?: 0) > 0 -> return Solution(unsupported = Unsupported.HAML)
            (c[MAFQUD] ?: 0) > 0 -> return Solution(unsupported = Unsupported.MAFQUD)
            (c[KHUNTHA] ?: 0) > 0 -> return Solution(unsupported = Unsupported.KHUNTHA)
            (c[DHU_RAHM] ?: 0) > 0 -> return Solution(unsupported = Unsupported.DHAWU_AL_ARHAM)
            (c[Heir.JADDA_BAIDA] ?: 0) > 0 -> return Solution(unsupported = Unsupported.JADDA_BAIDA)   // MW.2
        }
        // ⛔ ذوو الأرحام (D-117): لا يرثون مع صاحب فرضٍ غير الزوجين ولا مع عاصب — فالردُّ على أهل
        // الفروض مقدَّمٌ عليهم عند من يردّ، وعند من لا يردّ الفاضلُ لبيت المال. فإن كان في التركة
        // وارثٌ غيرُ الزوجين حُلّت المسألةُ بدونهم وحُجبوا به؛ وإلا قُسم لهم بمذهبٍ مسمّى أو أُعلنت.
        val arham = c.keys.filter { it.isRahm }
        if (arham.isNotEmpty()) {
            val regular = c.filterKeys { !it.isRahm }
            // `wasait`: عددُ المُدلى بهم لفروع ذوي الأرحام (انظر `DhawuAlArham.solve`)؛ لا معنى له مع وارثٍ غيرهم
            if (regular.keys.all { it.isSpouse }) return DhawuAlArham.solve(c, madhhab, wasait)
            val s = solve(regular, madhhab)
            if (!s.solved) return s
            // الحاجبُ يُسمّى بوارثٍ آخذٍ فعلاً غيرِ الزوجين (لا يُقال «حجبه» مَن لم يأخذ)
            val by = s.parts.flatMap { it.members.keys }.firstOrNull { !it.isSpouse && (s.sharesPerHead[it] ?: 0) > 0 }
                ?: regular.keys.first { !it.isSpouse }
            return s.copy(blocked = s.blocked + arham.map { Hajb(it, by) })
        }
        val n = { h: Heir -> c[h] ?: 0 }

        val maleDesc = n(SON) > 0 || n(SON_SON) > 0 || n(SON_SON_LOWER) > 0
        val femaleDesc = n(DAUGHTER) > 0 || n(SON_DAUGHTER) > 0
        val desc = maleDesc || femaleDesc                       // فرع وارث
        val siblingsAll = n(FULL_BROTHER) + n(FULL_SISTER) + n(PAT_BROTHER) + n(PAT_SISTER) + n(MAT_SIBLING)

        // ⛔ مواضع الخلاف: تُعلن قبل أي حساب ما لم يُسمَّ مذهب
        val khilaf = mutableListOf<String>()
        val anyBrotherhood = n(FULL_BROTHER) + n(FULL_SISTER) + n(PAT_BROTHER) + n(PAT_SISTER) > 0
        // والابن وابنه يحجبان الإخوة بالإجماع، فلا خلاف في الجد معهم حينئذ
        val jaddIkhwa = n(GRANDFATHER) > 0 && n(FATHER) == 0 && anyBrotherhood && !maleDesc
        if (jaddIkhwa) when (madhhab) {
            null -> return Solution(unsupported = Unsupported.JADD_MA_AL_IKHWA)
            Madhhab.HANAFI -> khilaf += Khilaf.JADD_HAJB_IKHWA
            else -> khilaf += Khilaf.JADD_MUQASAMA
        }
        val zaydi = jaddIkhwa && madhhab != Madhhab.HANAFI
        // المالكية وشبهها: زوجٌ وأمٌّ (أو جدّة) وجدٌّ وولدا أمٍّ فأكثر وإخوةٌ ذكورٌ لأبٍ أو أشقّاء.
        // خالف فيها مالكٌ زيداً: لولا الجدُّ لأخذ ولدُ الأم الثلث ولم يبقَ للإخوة شيء، فالجدُّ
        // حجبهم فأخذ ما كان لهم (مختصر خليل وشرحه للخرشي، «الملقّبات»).
        // ⛔ ولا فرعَ وارث: الفرعُ يحجب ولدَ الأم بنفسه فلا يبقى للجدّ ما «يأخذه عنهم»، وكانت تُطبَّق مع
        // البنت فينزل الجدُّ عن السدس (زوجٌ وبنتٌ وأمٌّ وجدٌّ وولدا أمٍّ وأخٌ: 1/12 والصواب 2/13 بالعول) —
        // والجدُّ لا ينقص عن السدس بحال. كشفته المقارنةُ التفاضلية MW.4 (2026-10-01).
        val malikiyya = zaydi && madhhab == Madhhab.MALIKI && !desc && n(HUSBAND) > 0 &&
            (n(MOTHER) > 0 || n(GRANDMOTHER_MAT) + n(GRANDMOTHER_PAT) > 0) && n(MAT_SIBLING) >= 2 &&
            n(FULL_SISTER) + n(PAT_SISTER) == 0 && n(FULL_BROTHER) + n(PAT_BROTHER) > 0
        val mushtarika = n(HUSBAND) > 0 && (n(MOTHER) > 0 || n(GRANDMOTHER_MAT) + n(GRANDMOTHER_PAT) > 0) &&
            n(MAT_SIBLING) >= 2 && n(FULL_BROTHER) > 0 && n(FATHER) == 0 && n(GRANDFATHER) == 0 && !desc
        if (mushtarika) when (madhhab) {
            null -> return Solution(unsupported = Unsupported.MUSHARRAKA)
            Madhhab.MALIKI, Madhhab.SHAFII -> khilaf += Khilaf.TASHRIK
            else -> khilaf += Khilaf.NO_TASHRIK
        }
        val tashrik = mushtarika && Khilaf.TASHRIK in khilaf
        // أم الأب مع ابنها (الأب)، ولا أمّ تحجبها
        val jaddaMaaIbniha = n(GRANDMOTHER_PAT) > 0 && n(FATHER) > 0 && n(MOTHER) == 0
        if (jaddaMaaIbniha) when (madhhab) {
            null -> return Solution(unsupported = Unsupported.JADDA_MAA_IBNIHA)
            Madhhab.HANBALI -> khilaf += Khilaf.JADDA_TARITH_MAA_IBNIHA
            else -> khilaf += Khilaf.JADDA_MAHJUBA_BI_IBNIHA
        }

        val blocked = mutableListOf<Hajb>()
        fun block(h: Heir, by: Heir) {
            if (n(h) > 0 && blocked.none { it.heir == h }) blocked += Hajb(h, by)
        }
        val lowerAsaba = listOf(FULL_NEPHEW, PAT_NEPHEW, FULL_UNCLE, PAT_UNCLE, FULL_COUSIN, PAT_COUSIN)
        val siblings = listOf(FULL_BROTHER, FULL_SISTER, PAT_BROTHER, PAT_SISTER, MAT_SIBLING)

        if (n(SON) > 0) listOf(SON_SON, SON_DAUGHTER, SON_SON_LOWER).forEach { block(it, SON) }
        if (n(SON_SON) > 0) block(SON_SON_LOWER, SON_SON)
        // الحاجب يُسمّى بمن هو في التركة فعلاً: «حجبه ابنُ الابن» ولا ابنَ ابنٍ فيها كذبٌ في الشرح
        if (desc) block(MAT_SIBLING, listOf(SON, DAUGHTER, SON_SON, SON_DAUGHTER, SON_SON_LOWER).first { n(it) > 0 })
        if (maleDesc) (siblings + lowerAsaba).forEach { block(it, listOf(SON, SON_SON, SON_SON_LOWER).first { n(it) > 0 }) }
        val fatherBlocks = if (Khilaf.JADDA_TARITH_MAA_IBNIHA in khilaf) emptyList() else listOf(GRANDMOTHER_PAT)
        if (n(FATHER) > 0) (siblings + lowerAsaba + GRANDFATHER + fatherBlocks).forEach { block(it, FATHER) }
        if (n(MOTHER) > 0) listOf(GRANDMOTHER_MAT, GRANDMOTHER_PAT).forEach { block(it, MOTHER) }
        // والجد عند الحنفية كالأب: يحجب الإخوة كلّهم
        val jaddBlocks = if (Khilaf.JADD_HAJB_IKHWA in khilaf) siblings else emptyList()
        if (n(GRANDFATHER) > 0 && n(FATHER) == 0) (lowerAsaba + MAT_SIBLING + jaddBlocks).forEach { block(it, GRANDFATHER) }
        // مع الجد على مذهب زيد: الإخوة لأب يُعَدّون على الجد ثم يُنظر في أخذهم (المعادّة) — فلا حجب هنا
        if (n(FULL_BROTHER) > 0) (listOf(PAT_BROTHER, PAT_SISTER).filter { !zaydi } + lowerAsaba).forEach { block(it, FULL_BROTHER) }
        // والأنزلُ يعصّبها هنا (القريب المبارك) فلا تُحجب
        if (n(DAUGHTER) >= 2 && n(SON_SON) == 0 && n(SON_SON_LOWER) == 0) block(SON_DAUGHTER, DAUGHTER)
        // الأخت الشقيقة العصبة مع الغير كالأخ الشقيق: تحجب مَن دونها
        val fullSisterAsaba = !zaydi && n(FULL_SISTER) > 0 && n(FULL_BROTHER) == 0 && n(FATHER) == 0 && !maleDesc && femaleDesc
        if (fullSisterAsaba) (listOf(PAT_BROTHER, PAT_SISTER) + lowerAsaba).forEach { block(it, FULL_SISTER) }
        if (!zaydi && n(FULL_SISTER) >= 2 && n(PAT_BROTHER) == 0 && n(FULL_BROTHER) == 0 && !fullSisterAsaba) {
            block(PAT_SISTER, FULL_SISTER)
        }
        // والأخت لأب كذلك: إن صارت عصبةً مع الغير حجبت مَن دونها (ابنَ الأخ والعمّ وابنه)
        val patSisterAsaba = !zaydi && n(PAT_SISTER) > 0 && n(PAT_BROTHER) == 0 && n(FULL_SISTER) == 0 &&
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
        fun add(code: String, share: Fraction, vararg who: Heir, equal: Boolean = false) {
            val members = who.associateWith { n(it) }.filterValues { it > 0 }
            if (members.isEmpty() || share.isZero) return
            // equal: ذكرهم كأنثاهم (ولد الأم، ومَن شُرِّك معهم)
            val maleWeight = if (!equal && members.keys.any { !it.male }) 2L else 1L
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
        // ويعصّبها الأنزلُ منها حين لا فرضَ لها (استغرقت البناتُ الثلثين) — وإلا أخذت فرضها
        val sonDaughtersAsaba = ok(SON_SON) || (ok(SON_SON_LOWER) && n(DAUGHTER) >= 2)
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
        if (patriarch != null && desc && !zaydi) add("fard:ab", Fraction(1, 6), patriarch)

        // الأخوات: شقيقات ثم لأب، ومع الفرع الأنثى عصبةٌ مع الغير لا فرض — ومع الجد على مذهب زيد يُقاسِمن
        val fullSistersFard = !zaydi && ok(FULL_SISTER) && !ok(FULL_BROTHER) && !fullSisterAsaba
        if (fullSistersFard) {
            add("fard:ukht_shaqiqa", if (n(FULL_SISTER) == 1) Fraction(1, 2) else Fraction(2, 3), FULL_SISTER)
        }
        val patSisterAsabaMaaGhayr = patSisterAsaba && ok(PAT_SISTER)
        if (!zaydi && ok(PAT_SISTER) && !ok(PAT_BROTHER) && !patSisterAsabaMaaGhayr) {
            val share = when {
                n(FULL_SISTER) == 0 -> if (n(PAT_SISTER) == 1) Fraction(1, 2) else Fraction(2, 3)
                fullSistersFard && n(FULL_SISTER) == 1 -> Fraction(1, 6)   // تكملة الثلثين
                else -> Fraction.ZERO
            }
            add("fard:ukht_li_ab", share, PAT_SISTER)
        }

        // ولد الأم: ذكره كأنثاه
        if (tashrik) {
            // المشرّكة (مالك والشافعي): الأشقاء يُشرَّكون مع ولد الأم في الثلث، ذكرهم كأنثاهم
            add("fard:walad_umm+tashrik", Fraction(1, 3), MAT_SIBLING, FULL_BROTHER, FULL_SISTER, equal = true)
        } else if (ok(MAT_SIBLING)) {
            add("fard:walad_umm", if (n(MAT_SIBLING) == 1) Fraction(1, 6) else Fraction(1, 3), MAT_SIBLING, equal = true)
        }

        // ── الجد مع الإخوة على مذهب زيد (مالك والشافعي وأحمد) ──────────────────────────
        val exhausted = mutableListOf<Heir>()
        if (zaydi) jaddMaaIkhwa(n, ok = { ok(it) }, parts = parts, add = { code, share, who -> add(code, share, *who) },
            khilaf = khilaf, blocked = blocked, exhausted = exhausted, desc = desc, malikiyya = malikiyya)

        val fards = parts.fold(Fraction.ZERO) { a, p -> a + p.share }
        // أصل المسألة يُؤخذ من مقامات **الفروض** قبل ضمّ الباقي تعصيباً: مسألةٌ فيها سدسٌ
        // أصلها ستة وإن صار نصيب الأب بعد الباقي نصفاً.
        val fardDens = parts.map { it.share.d }
        // وأصلُ المسألة **المعروض** من الفروض وما يقوم مقامها (ثلث الباقي والسدس والأكدرية)،
        // لا من المقاسمة ولا من تعصيب الإخوة مع الجد: زوجةٌ وجدٌّ وأخٌ أصلُها أربعةٌ وتصحّ من
        // ثمانية، وكان يُعرض أصلُها ثمانيةً فتغيب خطوةُ التصحيح (مراجعة 2026-09-29).
        val aslDens = parts.filter { !it.code.startsWith("taseeb") && it.code != "jadd:muqasama" }.map { it.share.d }

        // ── التعصيب ──────────────────────────────────────────────────────────────
        val head = ASABA_CHAIN.firstOrNull { ok(it) }
        val asabaMembers: List<Heir> = when {
            zaydi || tashrik -> emptyList()                  // حُسما أعلاه
            head == SON_SON_LOWER -> listOfNotNull(head, SON_DAUGHTER.takeIf { ok(it) && sonDaughtersAsaba })
            head != null -> listOfNotNull(head, BY_OTHER[head]?.takeIf { ok(it) })
            fullSisterAsaba -> listOf(FULL_SISTER)
            patSisterAsabaMaaGhayr -> listOf(PAT_SISTER)
            else -> emptyList()
        }
        val residue = Fraction.ONE - fards
        var radd = false
        if (asabaMembers.isNotEmpty() && !residue.isPositive) exhausted += asabaMembers
        if (zaydi || tashrik) {
            // لا ردّ ولا تعصيب بعدهما: الباقي قُسم كلّه أو عالت
        } else if (asabaMembers.isNotEmpty() && residue.isPositive) {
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
            // لا عاصب: أيُردّ الفاضل على أهل الفروض (الحنفية والحنابلة) أم هو لبيت المال (مشهور
            // مالك والشافعي)؟ خلافٌ لا يُحسم صامتاً — وبلا مذهبٍ يُعلن ولا يُقرَّب.
            val raddIdx = parts.indices.filter { i -> parts[i].members.keys.none { it.isSpouse } }
            // ولا وارث إلا أحد الزوجين: عند مالك والشافعي لا إشكال — الفاضل لبيت المال؛
            // وأما الردّ على الزوجين فخلافٌ يُعلن ولا يُقرَّب.
            if (raddIdx.isEmpty()) {
                if (madhhab == Madhhab.MALIKI || madhhab == Madhhab.SHAFII) khilaf += Khilaf.BAYT_AL_MAL
                else return Solution(unsupported = Unsupported.RADD_ALA_ZAWJ)
            } else when (madhhab) {
                null -> return Solution(unsupported = Unsupported.RADD)
                Madhhab.HANAFI, Madhhab.HANBALI -> {
                    khilaf += Khilaf.RADD
                    radd = true
                    val sum = raddIdx.fold(Fraction.ZERO) { a, i -> a + parts[i].share }
                    for (i in raddIdx) {
                        val p = parts[i]
                        parts[i] = p.copy(code = p.code + "+radd", share = (p.share / sum) * (Fraction.ONE - spouse))
                    }
                }
                else -> khilaf += Khilaf.BAYT_AL_MAL       // يبقى الفاضل خارج الأنصبة، ويُحسب سهامه أدناه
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
        // ⛔ ضربٌ مضبوط: طفحانُ `Long` يرمي ولا يُخرج مصحّاً خاطئاً صامتاً (P-015 §أ٧)
        val corrected = Math.multiplyExact(pot, factor)
        val perHead = mutableMapOf<Heir, Long>()
        for ((i, p) in parts.withIndex()) {
            val unit = Math.multiplyExact(raw[i], factor) / p.heads
            for (h in p.members.keys) perHead[h] = unit * if (h.male) p.maleWeight else 1
        }
        // الفاضل لبيت المال (لا ردّ): سهامه من المصحّ، وليست لوارث
        val baytAlMal = if (Khilaf.BAYT_AL_MAL in khilaf) (residue * corrected).n else 0L
        // والسقوط بالاستغراق لا يُحكم به إلا على مَن لم يأخذ شيئاً: الأبُ عاصبٌ **وله فرضه**،
        // فلا يُقال «سقط» وهو آخذٌ سدسه (وإلا كذب الشرح والتشخيص والتمرين معاً).
        exhausted.retainAll { (perHead[it] ?: 0L) == 0L }
        // الأصلُ المعروض: من مقامات الفروض؛ فإن كانوا عصبةً كلُّهم فعددُ رؤوسهم بسهامها.
        // ويبقى `base` الداخليّ أساسَ الحساب، وهو مضاعفٌ للمعروض فلا يتغيّر مصحٌّ ولا سهم.
        val asl = when {
            radd || awl > 0 -> base
            aslDens.isNotEmpty() -> aslDens.fold(1L) { a, d -> Fraction.lcm(a, d) }
            else -> corrected / perHead.values.filter { it > 0 }.fold(0L) { a, v -> Fraction.gcd(a, v) }.coerceAtLeast(1)
        }
        return Solution(parts, asl, awl, corrected, perHead, blocked, exhausted, radd, baytAlMal,
            madhhab = madhhab, khilaf = khilaf)
    }

    /**
     * الجد مع الإخوة على مذهب زيد: للجد الأحظّ من المقاسمة (يُعَدّ كأخ) وثلث المال — فإن كان معهم
     * صاحب فرض فالأحظّ من المقاسمة وثلث الباقي وسدس المال. والأشقاء يعدّون الإخوة لأب على الجد
     * (المعادّة) ثم يستردّون: الشقيق يأخذ الباقي كلّه، والشقيقة إلى تمام فرضها وما فضل للإخوة لأب.
     * والأكدرية وحدها يُفرض فيها للأخت ثم يُقسم نصيبها ونصيب الجد للذكر مثل حظّ الأنثيين.
     */
    private fun jaddMaaIkhwa(
        n: (Heir) -> Int, ok: (Heir) -> Boolean, parts: MutableList<Part>,
        add: (String, Fraction, Array<Heir>) -> Unit, khilaf: MutableList<String>,
        blocked: MutableList<Hajb>, exhausted: MutableList<Heir>, desc: Boolean, malikiyya: Boolean = false,
    ) {
        val fb = n(FULL_BROTHER); val fs = n(FULL_SISTER); val pb = n(PAT_BROTHER); val ps = n(PAT_SISTER)
        val others = parts.fold(Fraction.ZERO) { a, p -> a + p.share }
        val akdariyya = ok(HUSBAND) && ok(MOTHER) && !desc && fb + pb == 0 && fs + ps == 1 &&
            parts.size == 2 && parts.all { p -> p.members.keys.all { it == HUSBAND || it == MOTHER } }
        if (akdariyya) {
            khilaf += Khilaf.AKDARIYYA
            val sister = if (fs == 1) FULL_SISTER else PAT_SISTER
            add("akdariyya", Fraction(1, 6) + Fraction(1, 2), arrayOf(GRANDFATHER, sister))
            return
        }
        val rest = Fraction.ONE - others
        if (malikiyya) {
            khilaf += Khilaf.MALIKIYYA
            add("jadd:malikiyya", rest, arrayOf(GRANDFATHER))
            exhausted += listOf(FULL_BROTHER, PAT_BROTHER).filter { n(it) > 0 }
            return
        }
        val heads = 2L + 2L * (fb + pb) + fs + ps
        val muqasama = if (rest.isPositive) rest * Fraction(2, heads) else Fraction.ZERO
        val options = if (others.isZero) {
            listOf("jadd:muqasama" to muqasama, "jadd:thuluth_al_mal" to Fraction(1, 3))
        } else {
            listOf("jadd:muqasama" to muqasama, "jadd:thuluth_al_baqi" to rest * Fraction(1, 3),
                "jadd:sudus" to Fraction(1, 6))
        }
        // عند التساوي تُقدَّم المقاسمة (أوّل القائمة): والنتيجة واحدة
        val (code, jadd) = options.fold(options.first()) { best, o -> if (o.second > best.second) o else best }
        add(code, jadd, arrayOf(GRANDFATHER))
        val s = rest - jadd
        val sibs = listOf(FULL_BROTHER, FULL_SISTER, PAT_BROTHER, PAT_SISTER).filter { n(it) > 0 }
        if (!s.isPositive) {
            exhausted += sibs
            return
        }
        val pat = listOf(PAT_BROTHER, PAT_SISTER).filter { n(it) > 0 }
        if (pat.isNotEmpty() && fb + fs > 0) khilaf += Khilaf.MUADDA
        when {
            fb > 0 -> {
                add("taseeb:ikhwa_maa_al_jadd", s, arrayOf(FULL_BROTHER, FULL_SISTER))
                pat.forEach { blocked += Hajb(it, FULL_BROTHER) }
            }
            fs > 0 -> {
                val entitled = if (fs == 1) Fraction(1, 2) else Fraction(2, 3)
                val take = if (pat.isEmpty() || s < entitled) s else entitled
                add("taseeb:akhawat_maa_al_jadd", take, arrayOf(FULL_SISTER))
                val left = s - take
                if (left.isPositive) add("taseeb:ikhwa_li_ab_baqi", left, pat.toTypedArray()) else exhausted += pat
            }
            else -> add("taseeb:ikhwa_li_ab_maa_al_jadd", s, arrayOf(PAT_BROTHER, PAT_SISTER))
        }
    }
}
