package app.fiqhlab.packs.zakat

import app.fiqhlab.packs.zakat.Naw.BINT_LABUN
import app.fiqhlab.packs.zakat.Naw.BINT_MAKHAD
import app.fiqhlab.packs.zakat.Naw.HIQQA
import app.fiqhlab.packs.zakat.Naw.JADHAA
import app.fiqhlab.packs.zakat.Naw.MUSINNA
import app.fiqhlab.packs.zakat.Naw.SHAT
import app.fiqhlab.packs.zakat.Naw.TABI

/**
 * المقاديرُ المنصوصةُ المتّفقُ عليها بين المذاهب الأربعة — جداولُ صريحةٌ مع أصل كلٍّ منها.
 *
 * ⛔ ما اختُلف فيه **ليس هنا**: هو في `Awjuh` (الأوجه برموزها) و`MadhahibGhayrMarbuta` (نسبتُها إلى
 * المذاهب، غيرُ مربوطة). والإحالاتُ أدناه إلى مواضع الحديث دلالةٌ للمراجِع لا دعوى مربوطة: الربطُ
 * بالمواضع المتحقَّقة (INV-01) يكون حين تُستخرج حزمةُ الزكاة.
 */
object Maqadir {

    // ── النقدان ─────────────────────────────────────────────────────────────────────────
    /** نصابُ الذهب عشرون مثقالاً (حديثُ عليٍّ: «ليس عليك شيءٌ حتى يكون لك عشرون ديناراً»، سنن أبي داود، كتاب الزكاة). */
    const val NISAB_DHAHAB_MITHQAL = 20

    /** نصابُ الفضّة مئتا درهم = خمسُ أواق («ليس فيما دون خمس أواقٍ صدقة»، الصحيحان، كتاب الزكاة). */
    const val NISAB_FIDDA_DIRHAM = 200

    /**
     * «وزنُ سبعة»: كلُّ عشرة دراهم سبعةُ مثاقيل — النسبةُ المستقرّة منذ الصدر الأوّل. ⛔ تُستعمل حين
     * يُختار لوزن الدرهم وجهُ `SABAAT_ASHAR_MITHQAL`، لا ثابتاً مدفوناً.
     */
    val DIRHAM_MIN_MITHQAL: Kasr = Kasr.of(7, 10)

    /** ربعُ العشر في النقدين وعروض التجارة («وفي الرِّقة ربعُ العشر»، كتابُ الصدقة عند البخاري). */
    val RUBU_AL_USHR: Kasr = Kasr.of(1, 40)

    // ── وحداتُ الوزن الدوليّة (تعريفاتٌ بالضبط، لا تقدير) ──────────────────────────────────
    /** الأونصةُ التروية = 31.1034768 غراماً بالضبط (التعريفُ الدوليّ لعام 1959). */
    val OUNCE_TROY_GRAM: Kasr = Kasr.parse("31.1034768")

    /** التولة = 180 حبّةً ترويّة × 0.06479891 غ = 11.6638038 غراماً بالضبط. */
    val TOLA_GRAM: Kasr = Kasr.parse("11.6638038")

    val KG_GRAM: Kasr = Kasr.of(1000)

    // ── الزروع والثمار ──────────────────────────────────────────────────────────────────
    /** «ليس فيما دون خمسة أوسقٍ صدقة» (الصحيحان)؛ والوسقُ ستّون صاعاً، فالنصابُ ثلاثُمئة صاع. */
    const val AWSUQ = 5
    const val WASQ_SAA = 60
    val NISAB_ZURU_SAA: Kasr = Kasr.of((AWSUQ * WASQ_SAA).toLong())

    /** «فيما سقت السماءُ والعيونُ أو كان عَثَريّاً العُشر، وما سُقي بالنضح نصفُ العشر» (البخاري، كتاب الزكاة). */
    val USHR: Kasr = Kasr.of(1, 10)
    val NISF_AL_USHR: Kasr = Kasr.of(1, 20)

    /** ما سُقي نصفَه بهذا ونصفَه بذاك: ثلاثةُ أرباع العشر (متّفقٌ عليه عند التساوي). */
    val THALATHAT_ARBA_AL_USHR: Kasr = Kasr.of(3, 40)

    // ── الركاز ─────────────────────────────────────────────────────────────────────────
    /** «وفي الركاز الخُمس» (الصحيحان). ولا حولَ فيه. */
    val KHUMS: Kasr = Kasr.of(1, 5)

    // ── زكاة الفطر ─────────────────────────────────────────────────────────────────────
    /** «صاعاً من تمرٍ أو صاعاً من شعير» (حديثُ ابن عمر في الصحيحين). ومقدارُها من البُرّ موضعُ خلاف. */
    val SAA_AL_FITR: Kasr = Kasr.ONE

    // ── الأنعام ─────────────────────────────────────────────────────────────────────────
    /** حدٌّ من جدول: من `min` إلى `max` (شاملاً) يجب `wajib`. */
    data class Hadd(val min: Int, val max: Int, val wajib: List<Wajib>)

    private fun w(vararg p: Pair<Naw, Int>) = p.map { Wajib(it.first, Kasr.of(it.second)) }

    /**
     * صدقةُ الإبل إلى عشرين ومئة — كتابُ الصدقة الذي كتبه أبو بكرٍ لأنسٍ لمّا وجّهه إلى البحرين
     * (صحيح البخاري، كتاب الزكاة، باب زكاة الغنم). ودون الخمس لا شيء. وما فوق العشرين ومئة موضعُ
     * خلاف (`zakat.ibil_fawq_120`).
     */
    val IBIL: List<Hadd> = listOf(
        Hadd(5, 9, w(SHAT to 1)),
        Hadd(10, 14, w(SHAT to 2)),
        Hadd(15, 19, w(SHAT to 3)),
        Hadd(20, 24, w(SHAT to 4)),
        Hadd(25, 35, w(BINT_MAKHAD to 1)),
        Hadd(36, 45, w(BINT_LABUN to 1)),
        Hadd(46, 60, w(HIQQA to 1)),
        Hadd(61, 75, w(JADHAA to 1)),
        Hadd(76, 90, w(BINT_LABUN to 2)),
        Hadd(91, 120, w(HIQQA to 2)),
    )
    const val NISAB_IBIL = 5

    /** «في كلّ أربعين بنتُ لبون، وفي كلّ خمسين حِقّة» — تتمّةُ الكتاب نفسِه فيما زاد على العشرين ومئة. */
    const val IBIL_ARBAIN = 40
    const val IBIL_KHAMSIN = 50

    /**
     * صدقةُ البقر — حديثُ معاذٍ لمّا بعثه النبيُّ ﷺ إلى اليمن: من كلّ ثلاثين تبيعٌ أو تبيعة، ومن كلّ
     * أربعين مسنّة (سنن أبي داود والترمذي والنسائي، كتاب الزكاة). ودون الثلاثين لا شيء، ومن الستّين
     * فصاعداً يُعدّ بالثلاثينات والأربعينات. وما بين الأربعين والستّين موضعُ خلاف (`zakat.awqas`).
     */
    val BAQAR: List<Hadd> = listOf(
        Hadd(30, 39, w(TABI to 1)),
        Hadd(40, 59, w(MUSINNA to 1)),
    )
    const val NISAB_BAQAR = 30
    const val BAQAR_THALATHIN = 30
    const val BAQAR_ARBAIN = 40

    /**
     * صدقةُ الغنم في سائمتها — كتابُ الصدقة نفسُه: من أربعين إلى عشرين ومئة شاة، فإلى مئتين شاتان،
     * فإلى ثلاثمئة ثلاث، «فإذا زادت على ثلاثمئة ففي كلّ مئةٍ شاة». وما بين الثلاثمئة والأربعمئة موضعُ
     * خلاف (`zakat.ghanam_301`)، فالجدولُ هنا إلى ثلاثمئة، ومن الأربعمئة في كلّ مئةٍ شاة.
     */
    val GHANAM: List<Hadd> = listOf(
        Hadd(40, 120, w(SHAT to 1)),
        Hadd(121, 200, w(SHAT to 2)),
        Hadd(201, 300, w(SHAT to 3)),
    )
    const val NISAB_GHANAM = 40
    const val GHANAM_MIA = 100

    fun lookup(table: List<Hadd>, n: Int): Hadd? = table.firstOrNull { n in it.min..it.max }
}
