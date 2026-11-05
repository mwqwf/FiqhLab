package app.fiqhlab.engine

import kotlin.math.exp
import kotlin.math.pow

/** بطاقة FSRS-4.5 (الثبات S بالأيام، والصعوبة D من 1 إلى 10). الزمن أيام صحيحة يمرّرها المستدعي. */
data class Card(
    val stability: Double = 0.0,
    val difficulty: Double = 0.0,
    val due: Long = 0,
    val lastReview: Long? = null,
    val reps: Int = 0,
    val lapses: Int = 0,
)

/** حالة المتعلم لمهارة واحدة (محلية، M4.7). */
data class LearnerState(
    val skill: String,
    val mastery: Double = 0.0,
    val card: Card = Card(),
    val errors: Map<String, Int> = emptyMap(),
    val attempts: Int = 0,
)

object Fsrs {
    private val w = doubleArrayOf(
        0.4872, 1.4003, 3.7145, 13.8206, 5.1618, 1.2298, 0.8975, 0.031, 1.6474,
        0.1367, 1.0461, 2.1072, 0.0793, 0.3246, 1.587, 0.2272, 2.8755,
    )
    private const val DECAY = -0.5
    private const val FACTOR = 19.0 / 81.0

    /**
     * 1 إعادة · 2 صعب · 3 جيد · 4 سهل.
     * ⛔ و«سهل» لا يُنتَج: ليس في التصحيح المهيكل شاهدٌ عليه (لا زمنَ ولا ثقةَ معلنة)، فلا يُخترع.
     */
    fun rating(g: Grade): Int = when {
        g.correct -> 3
        g.score >= 0.5 -> 2
        else -> 1
    }

    fun retrievability(elapsedDays: Double, s: Double): Double = when {
        elapsedDays <= 0.0 -> 1.0
        s <= 0.0 -> 0.0
        else -> (1 + FACTOR * elapsedDays / s).pow(DECAY)
    }

    /** فرق الأيام بلا فيض Long، مع حفظ دقة اليوم الواحد قرب حدّيه. */
    internal fun elapsedDays(today: Long, last: Long): Double = when {
        today <= last -> 0.0
        last < 0 && today > Long.MAX_VALUE + last -> today.toDouble() - last.toDouble()
        else -> (today - last).toDouble()
    }

    /** صعوبة البداية في FSRS-4.5 أُسّية لا خطّية (وكانت صيغة 4.0 مع أوزان 4.5 فتنتفخ الصعوبة). */
    private fun d0(r: Int) = (w[4] - exp(w[5] * (r - 1)) + 1).coerceIn(1.0, 10.0)

    fun review(c: Card, r: Int, today: Long): Card {
        val (s, d) = if (c.reps == 0 || c.stability <= 0.0) {
            w[r - 1] to d0(r)
        } else {
            val elapsed = elapsedDays(today, c.lastReview ?: today)
            val ret = retrievability(elapsed, c.stability)
            // تخميدةٌ خطّية ثم ارتدادٌ إلى الوسط مستهدِفاً D0(4)، كما في 4.5
            val damped = c.difficulty - w[6] * (r - 3) * (10 - c.difficulty) / 9
            val nd = (w[7] * d0(4) + (1 - w[7]) * damped).coerceIn(1.0, 10.0)
            val ns = if (r == 1) {
                w[11] * nd.pow(-w[12]) * ((c.stability + 1).pow(w[13]) - 1) * exp(w[14] * (1 - ret))
            } else {
                val hard = if (r == 2) w[15] else 1.0
                val easy = if (r == 4) w[16] else 1.0
                c.stability * (exp(w[8]) * (11 - nd) * c.stability.pow(-w[9]) * (exp(w[10] * (1 - ret)) - 1) * hard * easy + 1)
            }
            ns to nd
        }
        // الاحتفاظ المستهدف 0.9 يجعل الفاصل = الثبات
        val interval = if (r == 1) 1L else maxOf(1L, kotlin.math.round(s).toLong())
        val due = if (today > Long.MAX_VALUE - interval) Long.MAX_VALUE else today + interval
        return Card(s, d, due, today, c.reps.incrementCount(),
            if (r == 1 && c.reps > 0) c.lapses.incrementCount() else c.lapses)
    }
}

/** نموذج المتعلم: إتقان متدرّج + جدولة FSRS + عدّاد أنماط الخطأ. */
object LearnerModel {
    private const val RATE = 0.3

    fun update(st: LearnerState, grade: Grade, today: Long): LearnerState {
        val outcome = if (grade.correct) 1.0 else grade.score
        val errs = st.errors.toMutableMap()
        grade.errors.forEach { errs[it] = (errs[it] ?: 0).incrementCount() }
        return st.copy(
            mastery = st.mastery + RATE * (outcome - st.mastery),
            card = Fsrs.review(st.card, Fsrs.rating(grade), today),
            errors = errs,
            attempts = st.attempts.incrementCount(),
        )
    }

    /** الإتقان الآن: المكتسب بعد اضمحلال FSRS، بلا تغيير الحالة المحفوظة. */
    internal fun current(st: LearnerState, today: Long): Double {
        if (st.attempts <= 0 || !st.mastery.isFinite()) return 0.0
        val mastery = st.mastery.coerceIn(0.0, 1.0)
        val last = st.card.lastReview ?: return mastery
        if (st.card.stability <= 0.0 || !st.card.stability.isFinite()) return mastery
        val elapsed = Fsrs.elapsedDays(today, last)
        return mastery * Fsrs.retrievability(elapsed, st.card.stability)
    }

    /** المهارات المستحقة اليوم، الأضعف بإتقانها الحالي أولاً، ثم الأسبق استحقاقاً. */
    fun due(states: Collection<LearnerState>, today: Long): List<LearnerState> =
        states.filter { it.card.due <= today }.sortedWith(compareBy({ current(it, today) }, { it.card.due }))

    /** «تمرّن على خطئك»: أنماط الخطأ الأكثر تكراراً ومهاراتها (قلب Pro). */
    fun weaknesses(states: Collection<LearnerState>, top: Int = 3): List<Pair<String, String>> =
        states.flatMap { s -> s.errors.map { (e, n) -> Triple(s.skill, e, n) } }
            .sortedByDescending { it.third }.take(top).map { it.first to it.second }
}

/** العدّاد الممتلئ يبقى ممتلئاً؛ التفافه إلى السالب يفسد النسخة الاحتياطية التالية. */
private fun Int.incrementCount(): Int = if (this == Int.MAX_VALUE) this else this + 1
