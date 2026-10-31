package app.fiqhlab.engine

/**
 * أعلام القدرات في المحرك لا في الواجهة (M4.10، MONETIZATION §١–٢).
 * المرجع الأساسي والبحث لا يُحجبان أبداً (INV-13).
 */
enum class Plan { FREE, PRO }

/**
 * [shipped]: هل الميزةُ في الإصدار فعلاً؟ شاشةُ الاشتراك لا تعرض إلا ما شُحن (تدقيق Play 2026-09-30):
 * كانت تبيع «إحالة كل خطوة» (تنتظر M5.3) و«ماذا لو؟ المركّبة» (التمرين يغيّر واقعةً واحدة)
 * و«التصدير» (غير مبنيّ مدفوعاً، والنسخ الاحتياطيّ مجانيّ للجميع)، وتعِد مجاناً بالحلّال المخفيّ في الإصدار.
 */
enum class Feature(val pro: Boolean, val shipped: Boolean = true) {
    REFERENCE(false),
    SEARCH(false),
    BASIC_EXERCISES(false),
    LEVEL_MAP_BASIC(false),
    SOLVER_SHORT_STEPS(false, shipped = false),   // الحلّال في حزمة التطوير وحدها حتى M5.3 (Lab.kt)
    UNLIMITED_EXERCISES(true),
    TARGETED_PRACTICE(true),
    COMPOUND_WHAT_IF(true, shipped = false),      // WhatIf يغيّر واقعةً واحدة لا مركّبة
    LEVEL_MAP_DETAILED(true),
    DEEP_LENSES(true),
    STEP_REFERENCES(true, shipped = false),       // تنتظر M5.3
    EXPORT(true, shipped = false),                // التصدير المدفوع (MONETIZATION §2.8) لم يُبنَ
    // MH.5 (D-284): الفهرسُ العكسيّ «من الحديث إلى مسائله» — البوابةُ مربوطةٌ في صفحة المسألة، ولا يُباع في صفحة
    // الاشتراك حتى تحمل حزمةٌ مشحونةٌ متناً واحداً في مسألتين (الجدولُ اليوم بلا صفّ: لا متنَ مقبولاً تكرّر)
    HADITH_INDEX(true, shipped = false),
    // MW.7: المصفوفةُ الرباعيّة بمواضعها في حاسبة المواريث (D-144 (٦)) — النموذجُ والوصفُ والنتيجةُ على المذهب المختار
    // مجّانيّة، وهذه في Pro. ولا تُباع حتى تخرج الحاسبةُ من حزمة التطوير (D-041 · D-144 (٣))
    FARAID_MATRIX(true, shipped = false),
}

object Capabilities {
    const val FREE_DAILY_EXERCISES = 10
    val LENSES = listOf("simple", "student", "advanced", "expert")
    private val ADVANCED_KINDS = setOf(Kind.WHAT_IF, Kind.ISTIDLAL_ORDER, Kind.SABAB_TYPE, Kind.QAIDA_APPLY, Kind.USUL_TAGGING)

    fun allows(plan: Plan, f: Feature) = plan == Plan.PRO || !f.pro

    /** العدسات حتى «طالب» مجانية؛ «متقدم» و«متخصص» في Pro. */
    fun lensAllowed(plan: Plan, lens: String) = plan == Plan.PRO || LENSES.indexOf(lens) in 0..1

    /** هل يُسمح بتمرين آخر اليوم؟ المجاني: 10 تمارين بسيطة الأنواع. */
    fun exerciseAllowed(plan: Plan, kind: Kind, doneToday: Int): Boolean =
        plan == Plan.PRO || (doneToday < FREE_DAILY_EXERCISES && kind !in ADVANCED_KINDS)
}
