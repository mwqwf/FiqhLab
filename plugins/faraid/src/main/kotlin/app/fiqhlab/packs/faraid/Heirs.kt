package app.fiqhlab.packs.faraid

/**
 * الورثة المدعومون. رموز L0 لا نصوص (INV-11): كل عرضٍ للاسم مفتاح نصّ في الحزمة.
 * `male` للتعصيب (للذكر مثل حظّ الأنثيين)، و`order` رتبة العصبة بالنفس عند التزاحم.
 */
enum class Heir(val male: Boolean, val order: Int = -1) {
    HUSBAND(true),
    WIFE(false),
    SON(true, 1),
    DAUGHTER(false),
    SON_SON(true, 2),            // ابن الابن وإن نزل
    SON_DAUGHTER(false),         // بنت الابن
    FATHER(true, 3),
    MOTHER(false),
    GRANDFATHER(true, 4),        // أبو الأب
    GRANDMOTHER_MAT(false),      // أم الأم
    GRANDMOTHER_PAT(false),      // أم الأب
    FULL_BROTHER(true, 5),
    FULL_SISTER(false),
    PAT_BROTHER(true, 6),        // أخ لأب
    PAT_SISTER(false),
    MAT_SIBLING(false),          // ولد الأم: ذكره وأنثاه سواء
    FULL_NEPHEW(true, 7),        // ابن الأخ الشقيق
    PAT_NEPHEW(true, 8),
    FULL_UNCLE(true, 9),         // العمّ الشقيق
    PAT_UNCLE(true, 10),
    FULL_COUSIN(true, 11),       // ابن العمّ الشقيق
    PAT_COUSIN(true, 12);

    val isSpouse get() = this == HUSBAND || this == WIFE
}

/** التركة: الوارث ← عدده. العدد صفرٌ أو أقلّ كالغياب. */
typealias Estate = Map<Heir, Int>

/** سبب الحجب برمزه (لا بنصّه): `<المحجوب>:<الحاجب>`. */
data class Hajb(val heir: Heir, val by: Heir)

/**
 * نصيب مجموعة: الرمز، والأعضاء، وعدد الرؤوس، والنصيب كسراً.
 * `maleWeight` سهما الذكر حين تكون في المجموعة أنثى (للذكر مثل حظّ الأنثيين)، و1 إذا كانوا
 * ذكوراً كلّهم — فلا تتضاعف الرؤوس بلا معنى فيكبر المصحّ بغير فائدة.
 */
data class Part(
    val code: String,
    val members: Map<Heir, Int>,
    val heads: Long,
    val share: Fraction,
    val maleWeight: Long = 1,
)

/** ما لا يحسمه الحلّال يُعلن برمزه ولا يُقرَّب (شرط إكمال M5 في الخارطة). */
enum class Unsupported {
    JADD_MA_AL_IKHWA,      // الجد مع الإخوة: مقاسمة/ثلث الباقي/معادّة/أكدرية — خلاف يحتاج M5.2
    MUSHARRAKA,            // المشرّكة: تشريك عمر أو إسقاط الجمهور — خلاف يحتاج M5.2
    DHAWU_AL_ARHAM,        // لا وارث من المدعومين: ذوو الأرحام (تنزيل/قرابة)
    RADD_ALA_ZAWJ,         // لا عاصب ولا صاحب فرض غير الزوج: ردّ على الزوجين أو بيت المال — خلاف
    NO_HEIRS,              // لا ورثة أصلاً
}

/**
 * حلّ المسألة: الأنصبة، وأصلها، وعولها، وتصحيحها، وسهام كل رأس.
 * `unsupported` إذا امتنع الحلّ — ولا تُملأ حينئذٍ بقيّة الحقول بتقريب.
 */
data class Solution(
    val parts: List<Part> = emptyList(),
    val base: Long = 0,                       // أصل المسألة
    val awl: Long = 0,                        // ما عالت إليه (0 إن لم تعُل)
    val corrected: Long = 0,                  // التصحيح (مصحّ المسألة)
    val sharesPerHead: Map<Heir, Long> = emptyMap(),
    val blocked: List<Hajb> = emptyList(),
    /**
     * عصبةٌ لم تُبقِ لها الفروض شيئاً: **سقطت بالاستغراق لا بالحجب**، وبينهما فرقٌ يُعلَّم
     * (‏المحجوب محجوبٌ بشخص، وهذا أخذ ما أبقت الفروض فلم تُبقِ).
     */
    val exhausted: List<Heir> = emptyList(),
    val radd: Boolean = false,
    val unsupported: Unsupported? = null,
) {
    val solved get() = unsupported == null
    /** مجموع السهام بعد التصحيح = المصحّ (حارس داخلي). */
    fun total(): Long = parts.sumOf { p -> p.members.entries.sumOf { (h, n) -> (sharesPerHead[h] ?: 0) * n } }
}
