package app.fiqhlab.engine

/**
 * أعلام القدرات في المحرك لا في الواجهة (M4.10، MONETIZATION §١–٢).
 * المرجع الأساسي والبحث لا يُحجبان أبداً (INV-13).
 */
enum class Plan { FREE, PRO }

enum class Feature(val pro: Boolean) {
    REFERENCE(false),
    SEARCH(false),
    BASIC_EXERCISES(false),
    LEVEL_MAP_BASIC(false),
    SOLVER_SHORT_STEPS(false),
    UNLIMITED_EXERCISES(true),
    TARGETED_PRACTICE(true),
    COMPOUND_WHAT_IF(true),
    LEVEL_MAP_DETAILED(true),
    DEEP_LENSES(true),
    STEP_REFERENCES(true),
    EXPORT(true),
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
