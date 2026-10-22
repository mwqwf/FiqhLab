package app.fiqhlab.packs.faraid

import app.fiqhlab.packs.faraid.Heir.BROTHER_DAUGHTER
import app.fiqhlab.packs.faraid.Heir.DAUGHTER
import app.fiqhlab.packs.faraid.Heir.DAUGHTER_DAUGHTER
import app.fiqhlab.packs.faraid.Heir.DAUGHTER_SON
import app.fiqhlab.packs.faraid.Heir.DHU_RAHM
import app.fiqhlab.packs.faraid.Heir.GRANDMOTHER_MAT
import app.fiqhlab.packs.faraid.Heir.HUSBAND
import app.fiqhlab.packs.faraid.Heir.MAT_AUNT
import app.fiqhlab.packs.faraid.Heir.MAT_GRANDFATHER
import app.fiqhlab.packs.faraid.Heir.MAT_UNCLE
import app.fiqhlab.packs.faraid.Heir.PAT_AUNT
import app.fiqhlab.packs.faraid.Heir.SISTER_DAUGHTER
import app.fiqhlab.packs.faraid.Heir.SISTER_SON
import app.fiqhlab.packs.faraid.Heir.SON
import app.fiqhlab.packs.faraid.Heir.WIFE
import app.fiqhlab.packs.faraid.Madhhab.HANAFI
import app.fiqhlab.packs.faraid.Madhhab.HANBALI
import app.fiqhlab.packs.faraid.Madhhab.MALIKI
import app.fiqhlab.packs.faraid.Madhhab.SHAFII
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test

/**
 * ذوو الأرحام (M5.1 · D-117). كلُّ حالةٍ مشتقّةٌ يدوياً خطوةً خطوة في تعليقها، ومرجعُها:
 *  • «المغني» = المغني لابن قدامة مع الشرح الكبير، ج7، بصفحات المخزن `factory/store/al-mughni.jsonl`.
 *  • «البداية» = بداية المجتهد لابن رشد، كتاب الفرائض ص284.
 *  • «السراجية» = متن السراجية في الفرائض (الحنفية) — ⛔ ليس في المخزن، فلم يُتحقَّق آلياً.
 * ⛔ وما لم يُتحقَّق حكمُه في مذهبه أُعلن `Unsupported` ولم يُوضع هنا بجواب.
 */
class DhawuAlArhamTest {

    private fun s(e: Estate, m: Madhhab?, w: Map<Heir, Int> = emptyMap()) = Faraid.solve(e, m, w)

    /** يتحقّق من المصحّ وسهم كلّ رأسٍ ومن أنّ المجموع = المصحّ. */
    private fun check(e: Estate, m: Madhhab, corrected: Long, shares: Map<Heir, Int>, bayt: Long = 0, w: Map<Heir, Int> = emptyMap()) {
        val x = s(e, m, w)
        assertTrue("$m لم تُحلّ $e: ${x.unsupported}", x.solved)
        assertEquals("$m المصحّ في $e", corrected, x.corrected)
        for ((h, v) in shares) assertEquals("$m سهم $h في $e", v.toLong(), x.sharesPerHead[h] ?: 0L)
        assertEquals("$m سهام بيت المال في $e", bayt, x.baytAlMal)
        assertEquals("$m المجموع ≠ المصحّ في $e", x.corrected, x.total())
        // كلُّ حاضرٍ: آخذٌ أو محجوبٌ أو غيرُ وارثٍ في المذهب — لا يضيع أحدٌ صامتاً
        for (h in e.keys) assertTrue("$m: $h بلا حكم في $e",
            (x.sharesPerHead[h] ?: 0) > 0 || x.blocked.any { it.heir == h } || h in x.excluded)
    }

    private fun out(e: Estate, m: Madhhab?, w: Map<Heir, Int> = emptyMap()) =
        assertEquals("$m: كان ينبغي أن تُعلن $e $w", Unsupported.DHAWU_AL_ARHAM, s(e, m, w).unsupported)

    // ── بلا مذهب: تُعلن ولا تُقرَّب ─────────────────────────────────────────────
    @Test fun `بلا مذهب تُعلن ولا يُقال لا وارث`() {
        out(mapOf(MAT_UNCLE to 1), null)
        // ومع أحد الزوجين: ليست «ردّاً على الزوج» (فالخال وارثٌ عند من يورّثه)
        out(mapOf(WIFE to 1, MAT_UNCLE to 1), null)
        // وذو الرحم العامّ يُعلن ولو سُمّي المذهب
        for (m in Madhhab.entries) out(mapOf(DHU_RAHM to 1), m)
    }

    // ── لا يرثون مع صاحب فرضٍ غير الزوجين ولا مع عاصب (المغني 7/92: «الردّ يقدَّم على ميراث
    //    ذوي الأرحام … ولا شيء لذوي الأرحام»، ومنه «أبو أم وجدة: المال للجدّة») ─────────────
    @Test fun `يحجبهم صاحب الفرض والعاصب في كل مذهب`() {
        // ابنٌ وابنُ بنت: الابنُ عاصبٌ يحوز المال — بلا خلافٍ ولا مذهب
        val a = s(mapOf(SON to 1, DAUGHTER_SON to 2), null)
        assertTrue(a.solved)
        assertEquals(1L, a.corrected)
        assertTrue(a.blocked.contains(Hajb(DAUGHTER_SON, SON)))
        // بنتٌ وبنتُ بنت: بلا مذهبٍ خلافُ الردّ يُعلن، وبالحنابلة النصفُ والباقي ردّاً على البنت
        assertEquals(Unsupported.RADD, s(mapOf(DAUGHTER to 1, DAUGHTER_DAUGHTER to 1), null).unsupported)
        check(mapOf(DAUGHTER to 1, DAUGHTER_DAUGHTER to 1), HANBALI, 1, mapOf(DAUGHTER to 1, DAUGHTER_DAUGHTER to 0))
        assertTrue(s(mapOf(DAUGHTER to 1, DAUGHTER_DAUGHTER to 1), HANBALI).blocked.contains(Hajb(DAUGHTER_DAUGHTER, DAUGHTER)))
        // وبالمالكية: للبنت النصف، والنصفُ لبيت المال — ولا شيء لبنت البنت
        check(mapOf(DAUGHTER to 1, DAUGHTER_DAUGHTER to 1), MALIKI, 2, mapOf(DAUGHTER to 1), bayt = 1)
        // أبو أمٍّ وجدّة (أم الأم): للجدّة السدس والباقي ردٌّ عليها ⇒ المال كلُّه لها (المغني 7/92)
        check(mapOf(MAT_GRANDFATHER to 1, GRANDMOTHER_MAT to 1), HANBALI, 1, mapOf(GRANDMOTHER_MAT to 1, MAT_GRANDFATHER to 0))
        check(mapOf(MAT_GRANDFATHER to 1, GRANDMOTHER_MAT to 1), HANAFI, 1, mapOf(GRANDMOTHER_MAT to 1, MAT_GRANDFATHER to 0))
    }

    // ── المالكية والشافعية: لا يرثون، والمال لبيت المال (البداية ص284؛ المغني 7/83) ─────
    @Test fun `مالك والشافعي لا يورثانهم`() {
        for (m in listOf(MALIKI, SHAFII)) {
            // خالٌ وحده: المال كلُّه لبيت المال (١ من ١)
            check(mapOf(MAT_UNCLE to 1), m, 1, mapOf(MAT_UNCLE to 0), bayt = 1)
            assertEquals(listOf(MAT_UNCLE), s(mapOf(MAT_UNCLE to 1), m).excluded)
            assertEquals(listOf(Khilaf.ARHAM_LA_YARITHUN), s(mapOf(MAT_UNCLE to 1), m).khilaf)
            // زوجةٌ وبنتُ بنت: للزوجة الربع (١ من ٤)، والباقي ٣ لبيت المال
            check(mapOf(WIFE to 1, DAUGHTER_DAUGHTER to 1), m, 4, mapOf(WIFE to 1, DAUGHTER_DAUGHTER to 0), bayt = 3)
            // زوجٌ وبنتُ بنتٍ وبنتُ أخت: للزوج النصف (١ من ٢) والنصفُ لبيت المال
            check(mapOf(HUSBAND to 1, DAUGHTER_DAUGHTER to 1, SISTER_DAUGHTER to 1), m, 2, mapOf(HUSBAND to 1), bayt = 1)
        }
    }

    /**
     * «زوجٌ وبنتُ بنتٍ وبنتُ أخت: للزوج النصف والباقي بين بنت البنت ومن معها نصفين» (المغني 7/93، نصّاً).
     * الحنابلة: الزوج ½ كاملاً بلا حجب ⇒ يبقى ½، يُقسم كأنه المال كلُّه: بنتٌ (½) وأختٌ عصبةٌ مع
     * البنت (½) ⇒ لكلٍّ ¼ ⇒ من ٤: زوج ٢، بنت البنت ١، بنت الأخت ١.
     * الحنفية: بنتُ البنت من الصنف الأول تحجب بنتَ الأخت (الثالث) ⇒ الزوج ½ وبنت البنت ½ ⇒ من ٢.
     */
    @Test fun `زوج وبنت بنت وبنت أخت`() {
        val e = mapOf(HUSBAND to 1, DAUGHTER_DAUGHTER to 1, SISTER_DAUGHTER to 1)
        check(e, HANBALI, 4, mapOf(HUSBAND to 2, DAUGHTER_DAUGHTER to 1, SISTER_DAUGHTER to 1))
        check(e, HANAFI, 2, mapOf(HUSBAND to 1, DAUGHTER_DAUGHTER to 1, SISTER_DAUGHTER to 0))
        assertTrue(s(e, HANAFI).blocked.contains(Hajb(SISTER_DAUGHTER, DAUGHTER_DAUGHTER)))
        assertEquals(listOf(Khilaf.ARHAM_TANZIL), s(e, HANBALI).khilaf)
        assertEquals(listOf(Khilaf.ARHAM_QARABA), s(e, HANAFI).khilaf)
    }

    /**
     * بنتُ بنتٍ وابنُ أختٍ شقيقة.
     * الحنابلة: بنتٌ (½) وأختٌ عصبةٌ معها (الباقي ½) ⇒ من ٢: ١ و١.
     * الحنفية: «قول أهل القرابة هو للأولى وحدها لأنها من ولد الميت» (المغني 7/90–91 في نظيرتها)
     * ⇒ المال لبنت البنت (١ من ١) ويُحجب ابنُ الأخت.
     */
    @Test fun `بنت بنت وابن أخت`() {
        val e = mapOf(DAUGHTER_DAUGHTER to 1, SISTER_SON to 1)
        check(e, HANBALI, 2, mapOf(DAUGHTER_DAUGHTER to 1, SISTER_SON to 1))
        check(e, HANAFI, 1, mapOf(DAUGHTER_DAUGHTER to 1, SISTER_SON to 0))
    }

    /**
     * عمّةٌ وخال.
     * الحنابلة: العمّة بمنزلة الأب والخال بمنزلة الأم (المغني 7/86: «الصحيح … تنزيل العمّة أباً
     * والخالة أمّاً»، والخال كالخالة) ⇒ أبٌ وأمٌّ: للأم الثلث وللأب الباقي ⇒ من ٣: عمّة ٢، خال ١.
     * الحنفية: الصنف الرابع اختلفت جهتاه ⇒ الثلثان لقرابة الأب والثلث لقرابة الأم (السراجية) ⇒ من ٣.
     */
    @Test fun `عمة وخال`() {
        val e = mapOf(PAT_AUNT to 1, MAT_UNCLE to 1)
        check(e, HANBALI, 3, mapOf(PAT_AUNT to 2, MAT_UNCLE to 1))
        check(e, HANAFI, 3, mapOf(PAT_AUNT to 2, MAT_UNCLE to 1))
    }

    /**
     * زوجٌ وخالٌ وعمّة: الزوج ½ كاملاً، والباقي ½ بين العمّة والخال أثلاثاً (كما في «عمة وخال»)
     * ⇒ عمّة ⅓ وخال ⅙ ⇒ من ٦: زوج ٣، عمّة ٢، خال ١ — في المذهبين.
     */
    @Test fun `زوج وخال وعمة`() {
        val e = mapOf(HUSBAND to 1, MAT_UNCLE to 1, PAT_AUNT to 1)
        for (m in listOf(HANAFI, HANBALI)) check(e, m, 6, mapOf(HUSBAND to 3, PAT_AUNT to 2, MAT_UNCLE to 1))
    }

    /**
     * زوجةٌ وبنتُ بنت: للزوجة الربع كاملاً بلا حجب (بنتُ البنت ليست فرعاً وارثاً)، والباقي ¾
     * لبنت البنت ⇒ من ٤: ١ و٣ — في المذهبين (المغني 7/93: «يرثون مع أحد الزوجين ما فضل عن
     * ميراثه من غير حجبٍ له ولا معاولة … وهو قول … محمد بن الحسن»).
     */
    @Test fun `زوجة وبنت بنت`() {
        val e = mapOf(WIFE to 1, DAUGHTER_DAUGHTER to 1)
        for (m in listOf(HANAFI, HANBALI)) check(e, m, 4, mapOf(WIFE to 1, DAUGHTER_DAUGHTER to 3))
    }

    /**
     * بنتُ أخٍ شقيقٍ وعمّة.
     * الحنابلة: «فإن كان مكان الخالة عمّةٌ حجبت بنتَ الأخ … لأن العمّة كالأب فتُسقط من هو بمنزلة
     * الأخ» (المغني 7/88) ⇒ المال للعمّة (١ من ١).
     * الحنفية: بنتُ الأخ من فروع الأبوين (الثالث) مقدَّمةٌ على فروع الجدّين (الرابع) (المغني 7/87:
     * «ولد أبويه … ثم ولد أبوي أبويه») ⇒ المال لبنت الأخ.
     */
    @Test fun `بنت أخ وعمة`() {
        val e = mapOf(BROTHER_DAUGHTER to 1, PAT_AUNT to 1)
        check(e, HANBALI, 1, mapOf(PAT_AUNT to 1, BROTHER_DAUGHTER to 0))
        assertTrue(s(e, HANBALI).blocked.contains(Hajb(BROTHER_DAUGHTER, PAT_AUNT)))
        check(e, HANAFI, 1, mapOf(BROTHER_DAUGHTER to 1, PAT_AUNT to 0))
    }

    /**
     * ابنُ بنتٍ وبنتُ بنت: «ابن بنتٍ معه أخته: المال بينهما نصفين عند من سوّى، وعند أهل القرابة …
     * على ثلاثة» (المغني 7/96) ⇒ الحنابلة من ٢ (١ و١)، والحنفية من ٣ (٢ و١). ولو كانا من بنتين
     * لقُسم بين الأمّين نصفين ثم لولد كلٍّ ما لها (7/97) — فالجوابُ واحدٌ في الوجهين.
     */
    @Test fun `ابن بنت وبنت بنت`() {
        val e = mapOf(DAUGHTER_SON to 1, DAUGHTER_DAUGHTER to 1)
        check(e, HANBALI, 2, mapOf(DAUGHTER_SON to 1, DAUGHTER_DAUGHTER to 1))
        check(e, HANAFI, 3, mapOf(DAUGHTER_SON to 2, DAUGHTER_DAUGHTER to 1))
    }

    /**
     * بنتُ بنتٍ وخال (الحنابلة): بنتٌ (½) وأمٌّ (⅙ مع الفرع) ⇒ ⅔ فيُردّ الباقي بنسبة ٣:١ ⇒
     * بنت البنت ¾ والخال ¼ ⇒ من ٤ (نظير «زوج وبنت بنت وخالة…: لبنت البنت ثلاثة وللخالة سهم»،
     * المغني 7/94). الحنفية: بنتُ البنت من الصنف الأول تحوز المال.
     */
    @Test fun `بنت بنت وخال`() {
        val e = mapOf(DAUGHTER_DAUGHTER to 1, MAT_UNCLE to 1)
        check(e, HANBALI, 4, mapOf(DAUGHTER_DAUGHTER to 3, MAT_UNCLE to 1))
        check(e, HANAFI, 1, mapOf(DAUGHTER_DAUGHTER to 1, MAT_UNCLE to 0))
    }

    /**
     * أبو الأم وابنُ أختٍ شقيقة (الحنابلة): أمٌّ (⅓، إذ لا يحجبها أخٌ واحد) وأختٌ (½) ⇒ ⅚ فيُردّ
     * بنسبة ٢:٣ ⇒ من ٥: أبو الأم ٢، ابن الأخت ٣.
     * الحنفية: ⛔ موضعُ أبي الأم من الصنف الثالث لم يُتحقَّق في المخزن ⇒ يُعلن.
     */
    @Test fun `أبو الأم وابن أخت`() {
        val e = mapOf(MAT_GRANDFATHER to 1, SISTER_SON to 1)
        check(e, HANBALI, 5, mapOf(MAT_GRANDFATHER to 2, SISTER_SON to 3))
        out(e, HANAFI)
        // ومنفرداً يحوز المال في المذهبين
        for (m in listOf(HANAFI, HANBALI)) check(mapOf(MAT_GRANDFATHER to 1), m, 1, mapOf(MAT_GRANDFATHER to 1))
    }

    /**
     * أبو الأم مع الخال (الحنابلة): كلاهما يُدلي بالأم، فنصيبها بينهما «على حسب مواريثهم منه، فإن
     * أسقط بعضُهم بعضاً … فأسقط الأخوال، لأن الأب يُسقط الإخوة والأخوات» (المغني 7/88) ⇒ المال لأبي
     * الأم (١ من ١) ويُحجب الخال به.
     */
    @Test fun `أبو الأم يحجب الخال عند الحنابلة`() {
        val e = mapOf(MAT_GRANDFATHER to 1, MAT_UNCLE to 2)
        check(e, HANBALI, 1, mapOf(MAT_GRANDFATHER to 1, MAT_UNCLE to 0))
        assertTrue(s(e, HANBALI).blocked.contains(Hajb(MAT_UNCLE, MAT_GRANDFATHER)))
    }

    /**
     * خالٌ وخالةٌ شقيقان.
     * الحنفية: جهةٌ واحدةٌ وقوّةٌ واحدة ⇒ للذكر مثل حظّ الأنثيين (التفضيل «قول أهل العراق»، المغني
     * 7/95) ⇒ من ٣: ٢ و١.
     * الحنابلة: ⛔ روايتان (التسوية عن الأثرم وحنبل، و«للخال الثلثان» عن المروذي)، ونصُّ الخرقي — متنُ
     * المغني نفسه — استثناهما من التسوية (7/95) ⇒ يُعلن. وخالتان وحدهما بلا خلافٍ بالسويّة.
     */
    @Test fun `خال وخالة`() {
        val e = mapOf(MAT_UNCLE to 1, MAT_AUNT to 1)
        check(e, HANAFI, 3, mapOf(MAT_UNCLE to 2, MAT_AUNT to 1))
        out(e, HANBALI)
        check(mapOf(MAT_AUNT to 2), HANBALI, 2, mapOf(MAT_AUNT to 1))
        // وعمّةٌ مع خالٍ وخالةٍ عند الحنفية: ⅔ للعمّة و⅓ بين الخال والخالة ٢:١ ⇒ من ٩: ٦ و٢ و١
        check(mapOf(PAT_AUNT to 1, MAT_UNCLE to 1, MAT_AUNT to 1), HANAFI, 9,
            mapOf(PAT_AUNT to 6, MAT_UNCLE to 2, MAT_AUNT to 1))
    }

    /**
     * بنتُ أخٍ شقيقٍ وابنُ أختٍ شقيقة.
     * الحنابلة: أخٌ وأختٌ شقيقان عصبةٌ بالغير ٢:١ ⇒ من ٣: بنت الأخ ٢، ابن الأخت ١ («فما حصل لكلّ
     * وارثٍ جُعل لمن يمتّ به»، المغني 7/86).
     * الحنفية: ⛔ أبو يوسف بالأبدان (لابن الأخت الثلثان) ومحمدٌ بالأصول (لبنت الأخ الثلثان) ⇒ يُعلن.
     */
    @Test fun `بنت أخ وابن أخت`() {
        val e = mapOf(BROTHER_DAUGHTER to 1, SISTER_SON to 1)
        check(e, HANBALI, 3, mapOf(BROTHER_DAUGHTER to 2, SISTER_SON to 1))
        out(e, HANAFI)
        // وأولادُ الأخت وحدهم أصولُهم إناثٌ كلُّها فيتّفق القولان: للذكر مثل حظّ الأنثيين ⇒ من ٣
        check(mapOf(SISTER_SON to 1, SISTER_DAUGHTER to 1), HANAFI, 3, mapOf(SISTER_SON to 2, SISTER_DAUGHTER to 1))
    }

    /**
     * ⛔ **عددُ الوسائط لا تحمله التركة** (الحنابلة): «قسمتَ المال بين أمهاتهنّ على عددهنّ» (المغني 7/97)
     * — فبنتا بنتٍ مع خالٍ: من بنتٍ واحدة (½ و⅙ ⇒ ٣:١) أم من بنتين (⅔ و⅙ ⇒ ٤:١)؟ يختلف الجواب
     * فيُعلن. وثلاثةُ أولادِ بنتٍ منفردين كذلك (١+٢ غيرُ ٣). أمّا اثنان منفردان فالجوابُ واحد.
     */
    @Test fun `تعدد الوسائط المجهول يعلن عند الحنابلة`() {
        out(mapOf(DAUGHTER_DAUGHTER to 2, MAT_UNCLE to 1), HANBALI)
        out(mapOf(DAUGHTER_SON to 1, DAUGHTER_DAUGHTER to 2), HANBALI)
        check(mapOf(DAUGHTER_DAUGHTER to 2), HANBALI, 2, mapOf(DAUGHTER_DAUGHTER to 1))
        // والحنفية لا يتأثّرون به: الأصولُ بناتٌ كلُّهن ⇒ بالأبدان ٢:١ ⇒ من ٤: ابن ٢، بنتان ١ و١
        check(mapOf(DAUGHTER_SON to 1, DAUGHTER_DAUGHTER to 2), HANAFI, 4, mapOf(DAUGHTER_SON to 2, DAUGHTER_DAUGHTER to 1))
    }

    /**
     * **عددُ المُدلى بهم مسمّى** (`wasait`): «ثلاث بنات أخ وثلاث بني أخت … وإن كانا من أب أو من أبوين
     * فلبنات الأخ الثلثان ولبني الأخت الثلث وتصح من تسعة عند المنزّلين» (المغني ص101).
     * أخٌ وأختٌ شقيقان ⇒ ٢:١ ⇒ ثلثان بين ثلاث بنات الأخ (٢ لكلٍّ من ٩) وثلثٌ بين ثلاثة بني الأخت (١ لكلّ).
     * ومن ثلاثة إخوةٍ وثلاث أخواتٍ (لكلٍّ ولدٌ) فالجوابُ نفسُه: ستّةٌ وثلاثة. ومن أخٍ واحدٍ وثلاث
     * أخوات: ٢:٣ ⇒ من ١٥: لكلّ بنت أخٍ ٢ ولكلّ ابن أختٍ ٣.
     * ⛔ وثلاثةٌ من أختين لا يُعرف مَن لأيّتهما ⇒ يُعلن. والحنفيةُ (أبو يوسف ومحمد) يُعلَنون كما كانوا،
     * ومالكٌ والشافعيّ لا يورّثون. ومُدلىً بهم أكثرُ من الفروع، أو واسطةٌ غيرُ متعدّدة، محالٌ يُرفض.
     */
    @Test fun `عدد المدلى بهم المسمى يقسم بالتنزيل`() = wasaitNamed()

    private fun wasaitNamed() {
        val e = mapOf(BROTHER_DAUGHTER to 3, SISTER_SON to 3)
        out(e, HANBALI)                                             // بلا المُدلى بهم: كما كان
        val one = mapOf(Heir.FULL_BROTHER to 1, Heir.FULL_SISTER to 1)
        check(e, HANBALI, 9, mapOf(BROTHER_DAUGHTER to 2, SISTER_SON to 1), w = one)
        check(e, HANBALI, 9, mapOf(BROTHER_DAUGHTER to 2, SISTER_SON to 1), w = mapOf(Heir.FULL_BROTHER to 3, Heir.FULL_SISTER to 3))
        check(e, HANBALI, 15, mapOf(BROTHER_DAUGHTER to 2, SISTER_SON to 3), w = mapOf(Heir.FULL_BROTHER to 1, Heir.FULL_SISTER to 3))
        // ومع الزوج: له النصف كاملاً والباقي بينهم كما لو انفردوا ⇒ من ١٨: ٩ و(٢ لكلّ بنت أخ) و(١ لكلّ ابن أخت)
        check(e + (HUSBAND to 1), HANBALI, 18, mapOf(HUSBAND to 9, BROTHER_DAUGHTER to 2, SISTER_SON to 1), w = one)
        out(e, HANBALI, mapOf(Heir.FULL_BROTHER to 1, Heir.FULL_SISTER to 2))   // ثلاثةٌ من أختين
        out(e, HANAFI, one)
        out(e, null, one)
        check(e, MALIKI, 1, mapOf(), bayt = 1, w = one)
        // ثلاثُ بنات بنتٍ من بنتٍ واحدة مع خال: بنتٌ ½ وأمٌّ ⅙ ⇒ ٣:١ ⇒ من ٤: ١ لكلّ بنت بنت و١ للخال
        check(mapOf(DAUGHTER_DAUGHTER to 3, MAT_UNCLE to 1), HANBALI, 4, mapOf(DAUGHTER_DAUGHTER to 1, MAT_UNCLE to 1),
            w = mapOf(DAUGHTER to 1))
        for (bad in listOf(mapOf(Heir.FULL_BROTHER to 4), mapOf(Heir.FULL_BROTHER to 0), mapOf(Heir.MOTHER to 1), mapOf(DAUGHTER to 1))) {
            try { s(e, HANBALI, bad); fail("قُبل مُدلىً بهم محال: $bad") } catch (_: IllegalArgumentException) {}
        }
    }

    @Test fun `الشرح يسمي الخلاف ويقول علة الحجب`() {
        val x = FaraidExplain.explain(mapOf(DAUGHTER to 1, DAUGHTER_DAUGHTER to 1), HANBALI)
        assertTrue(x.any { it.textKey == "faraid_step_hajb_rahm" })
        val y = FaraidExplain.explain(mapOf(MAT_UNCLE to 1), SHAFII)
        assertTrue(y.any { it.textKey == "faraid_step_rahm_la_yarith" && it.khilaf == Khilaf.ARHAM_LA_YARITHUN })
        val z = FaraidExplain.explain(mapOf(PAT_AUNT to 1, MAT_UNCLE to 1), HANAFI)
        assertTrue(z.any { it.textKey == "faraid_step_rahm_qaraba_jihat_al_ab" })
        assertTrue(FaraidSkills.ARHAM in FaraidSkills.of(s(mapOf(PAT_AUNT to 1), HANBALI)))
    }
}
