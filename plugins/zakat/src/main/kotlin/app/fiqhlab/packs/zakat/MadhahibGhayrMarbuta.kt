package app.fiqhlab.packs.zakat

import app.fiqhlab.packs.zakat.Madhhab.HANAFI
import app.fiqhlab.packs.zakat.Madhhab.HANBALI
import app.fiqhlab.packs.zakat.Madhhab.MALIKI
import app.fiqhlab.packs.zakat.Madhhab.SHAFII

/**
 * ⛔⛔ **غيرُ مربوطٍ بدعوى — يُراجع عند استخراج حزمة الزكاة.** ⛔⛔
 *
 * نسبةُ قيم الأوجه (`Awjuh`) إلى المذاهب الأربعة. كُتبت **من حفظٍ عامٍّ لا من موضعٍ متحقَّق**،
 * فهي فرضيّةُ عملٍ للاختبار والتطوير لا حكايةُ مذهب (INV-01 · INV-03):
 * - كلُّ خانةٍ `bound = false` و`claimRef = null`، والمحرّكُ **يرفض** عرضَ ناتجٍ حسمته إلا بـ`allowUnbound`.
 * - `value = null` حيث لا قيمةَ واضحةً للمذهب في الصورة الحسابيّة (رواياتٌ متكافئة، أو مسألةٌ معاصرةٌ
 *   كالنقد الورقيّ لم ينصّ عليها المتقدّمون، أو تخييرُ الساعي): فيبقى الحكمُ موقوفاً ولا يُخترع.
 * - عند الاستخراج: تُستبدل كلُّ خانةٍ بقيمةٍ من دعوى R2+ (‏`claimRef`) أو تُترك `null` — ولا تُنقل
 *   خانةٌ من هنا إلى `bound = true` بلا دعواها. والملاحظاتُ في التعليقات مواضعُ مراجعةٍ لا نقول.
 *
 * ولا ترجيحَ هنا ولا في أيّ ملفٍّ من الحزمة: الترتيبُ ترتيبُ المذاهب لا تفضيل.
 */
data class Nisba(val value: String?, val bound: Boolean = false, val claimRef: String? = null)

object MadhahibGhayrMarbuta {

    private fun row(h: String?, m: String?, s: String?, b: String?) =
        mapOf(HANAFI to Nisba(h), MALIKI to Nisba(m), SHAFII to Nisba(s), HANBALI to Nisba(b))

    /** المفتاح ← المذهب ← القيمة. ترتيبُ الأعمدة: حنفيّ · مالكيّ · شافعيّ · حنبليّ. */
    val TABLE: Map<String, Map<Madhhab, Nisba>> = mapOf(
        // حليُّ الاستعمال — يُراجع: في الحنبليّة والشافعيّة روايةٌ/قولٌ آخر.
        Awjuh.HULIY.key to row("TAJIB", "LA_TAJIB", "LA_TAJIB", "LA_TAJIB"),
        // الضمّ — يُراجع: الصاحبان من الحنفيّة بالأجزاء؛ وفي الحنبليّة روايتان.
        Awjuh.DAMM.key to row("DAMM_BIL_QIMA", "DAMM_BIL_AJZA", "LA_DAMM", "DAMM_BIL_AJZA"),
        // نصابُ النقد: النقدُ الورقيُّ مسألةٌ معاصرة؛ والمنقولُ في تقويم العروض لا يُنقل إليها بلا نصّ.
        // الحنفيّةُ والحنابلة: تقويمُ العروض بالأنفع للفقير — يُراجع؛ المالكيّةُ والشافعيّة: لا قيمة.
        Awjuh.NISAB_NAQD.key to row("ANFA", null, null, "ANFA"),
        // الأخماس: قولُ أبي حنيفة، والصاحبان بالحساب — يُراجع المعتمَد في المذهب.
        Awjuh.WAQAS_NAQD.key to row("AKHMAS", "HISAB", "HISAB", "HISAB"),
        // الدينُ يمنع: الشافعيُّ في الجديد لا يمنع — يُراجع؛ والمالكيّةُ في العين وحدها.
        Awjuh.DAYN_YAMNA.key to row("YAMNA_FI_AL_ATHMAN", "YAMNA_FI_AL_ATHMAN", "LA_YAMNA", "YAMNA_FI_AL_ATHMAN"),
        // الدينُ المرجوّ: عند القبض عند غير الشافعيّة — يُراجع (المالكيّة لعامٍ واحد، والحنابلة لما مضى).
        Awjuh.DAYN_MARJU.key to row("INDA_AL_QABD", "INDA_AL_QABD", "YUZAKKA_AL_AN", "INDA_AL_QABD"),
        // الدينُ غيرُ المرجوّ: الحنفيّة «مالُ ضِمار» — يُراجع؛ وغيرُهم عند القبض على خلافٍ في المدّة.
        Awjuh.DAYN_GHAYR_MARJU.key to row("LA_ZAKAT", "INDA_AL_QABD", "INDA_AL_QABD", "INDA_AL_QABD"),
        // أوقاصُ البقر: الحسابُ روايةٌ عن أبي حنيفة وفي المذهب غيرُها — يُراجع.
        Awjuh.AWQAS.key to row("HISAB", "AFW", "AFW", "AFW"),
        // الإبلُ فوق العشرين ومئة: المالكيّةُ يُذكر عندهم تخييرُ الساعي بين الحقّتين وثلاث بنات لبون
        // فيما بين إحدى وعشرين ومئة وتسعٍ وعشرين ومئة — لا قيمةَ واحدة، فيبقى موقوفاً.
        Awjuh.IBIL_FAWQ_120.key to row("ISTINAF", null, "ARBAIN_KHAMSIN", "ARBAIN_KHAMSIN"),
        // الغنم بين الثلاثمئة والأربعمئة: الأربعُ بالإحدى والثلاثمئة روايةٌ عند الحنابلة لا المعتمد — يُراجع.
        Awjuh.GHANAM_301.key to row("ARBAA_BI_400", "ARBAA_BI_400", "ARBAA_BI_400", "ARBAA_BI_400"),
        // المعلوفة: المالكيّةُ يوجبونها (والعواملَ) — يُراجع.
        Awjuh.ANAM_MALUFA.key to row("LA_ZAKAT", "TAJIB", "LA_ZAKAT", "LA_ZAKAT"),
        // نصابُ الزروع: أبو حنيفة لا نصاب، والصاحبان بالأوسق — يُراجع المعتمَد.
        Awjuh.NISAB_ZURU.key to row("LA_NISAB", "KHAMSAT_AWSUQ", "KHAMSAT_AWSUQ", "KHAMSAT_AWSUQ"),
        // الأجناس — يُراجع (وفي الحنفيّة استثناءُ الحطب والحشيش والقصب).
        Awjuh.AJNAS_ZURU.key to row("KULL_KHARIJ", "QUT_MUDDAKHAR", "QUT_MUDDAKHAR", "MAKIL_MUDDAKHAR"),
        // السقيُ المتفاضل — يُراجع (وللشافعيّة قولان).
        Awjuh.SAQY_MUKHTALAT.key to row("AGHLAB", "AGHLAB", "HISAB", "AGHLAB"),
        // نصابُ الركاز: الشافعيُّ في الجديد يعتبره (ويخصّه بالنقدين) — يُراجع؛ وعند المالكيّة نقلٌ آخر.
        Awjuh.RIKAZ_NISAB.key to row("LA_NISAB", "LA_NISAB", "NISAB", "LA_NISAB"),
        // الفطرةُ من البُرّ.
        Awjuh.FITR_BURR.key to row("NISF_SAA", "SAA", "SAA", "SAA"),
        // المغشوش: المالكيّةُ في الرائج منه نقلٌ يُعدّه كالخالص — لا قيمةَ هنا.
        Awjuh.MAGHSHUSH.key to row("GHALIB", null, "KHALIS", "KHALIS"),
        // وزنُ المثقال والدرهم بالغرام: تقديرٌ معاصرٌ لا قولُ مذهب — لا قيمةَ لأيّ مذهب، فيُختار صراحةً.
        Awjuh.MITHQAL_GRAMS.key to row(null, null, null, null),
        Awjuh.DIRHAM_GRAMS.key to row(null, null, null, null),
        // العملاتُ المشفّرةُ والأسهم: نوازلُ معاصرة لا نصَّ للمتقدّمين فيها — لا قيمةَ لأيّ مذهب.
        Awjuh.CRYPTO.key to row(null, null, null, null),
        Awjuh.ASHUM.key to row(null, null, null, null),
    )

    fun of(key: String, m: Madhhab): Nisba? = TABLE[key]?.get(m)
}
