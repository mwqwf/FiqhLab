package app.fiqhlab.packs.faraid

/**
 * كسر نسبيّ مختصر دائماً. المواريث لا تُقرَّب: كل الحساب بأعداد صحيحة (‏`Long`)، فلا فاصلة
 * عائمة في الباب كلّه — ونصف سهمٍ ضائع بالتقريب ظلمٌ في مال.
 */
data class Fraction(val num: Long, val den: Long = 1) : Comparable<Fraction> {
    init {
        require(den != 0L) { "مقام صفر" }
    }

    private val g = gcd(kotlin.math.abs(num), kotlin.math.abs(den)).coerceAtLeast(1)
    private val sign = if (den < 0) -1 else 1
    val n: Long = sign * num / g
    val d: Long = sign * den / g

    operator fun plus(o: Fraction) = Fraction(n * o.d + o.n * d, d * o.d)
    operator fun minus(o: Fraction) = Fraction(n * o.d - o.n * d, d * o.d)
    operator fun times(o: Fraction) = Fraction(n * o.n, d * o.d)
    operator fun times(k: Long) = Fraction(n * k, d)
    operator fun div(o: Fraction) = Fraction(n * o.d, d * o.n)

    val isZero get() = n == 0L
    val isPositive get() = n > 0

    override fun compareTo(other: Fraction): Int = (n * other.d).compareTo(other.n * d)
    override fun toString(): String = if (d == 1L) "$n" else "$n/$d"

    companion object {
        val ZERO = Fraction(0)
        val ONE = Fraction(1)

        fun gcd(a: Long, b: Long): Long = if (b == 0L) a else gcd(b, a % b)
        fun lcm(a: Long, b: Long): Long = if (a == 0L || b == 0L) 0 else a / gcd(a, b) * b
    }
}
