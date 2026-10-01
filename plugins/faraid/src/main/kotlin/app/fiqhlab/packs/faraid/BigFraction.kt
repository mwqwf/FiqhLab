package app.fiqhlab.packs.faraid

import java.math.BigInteger

/**
 * كسرٌ نسبيٌّ على `BigInteger`، مختصرٌ دائماً ومقامُه موجب (MW.1 · P-015 A1).
 *
 * `Fraction` على `Long` يكفي السهامَ والمصحّات؛ أمّا ضربُ مصحٍّ في مبلغٍ بالوحدة الصغرى (مليارُ
 * هللةٍ في مصحٍّ من ستّ خانات) فيقترب من حدّ `Long` ويتجاوزه بلا إنذار. فطبقةُ المبلغ كلُّها
 * على هذا الكسر: **لا فاصلةَ عائمة ولا طفحان**، ومجموعُ الأنصبة يساوي الصافيَ مساواةً تامّة.
 *
 * ⛔ لا يُقرَّب شيءٌ هنا: ما لا ينقسم بالوحدة الصغرى يبقى كسراً صريحاً (`whole` و`rest`) ويُعرض
 * كذلك، ولا يُوزَّع «الباقي» على أحد.
 *
 * ‏(`java.math.BigInteger` خاصٌّ بـJVM؛ ونقلُ الإضافة إلى commonMain عند M14 يستبدله بمكتبة
 * أعدادٍ كبيرة متعدّدة المنصّات بالواجهة نفسها.)
 */
class BigFraction private constructor(val n: BigInteger, val d: BigInteger) : Comparable<BigFraction> {

    operator fun plus(o: BigFraction) = of(n * o.d + o.n * d, d * o.d)
    operator fun minus(o: BigFraction) = of(n * o.d - o.n * d, d * o.d)
    operator fun times(o: BigFraction) = of(n * o.n, d * o.d)
    operator fun times(k: BigInteger) = of(n * k, d)
    operator fun times(k: Long) = of(n * BigInteger.valueOf(k), d)
    operator fun div(o: BigFraction): BigFraction {
        require(o.n.signum() != 0) { "قسمة على صفر" }
        return of(n * o.d, d * o.n)
    }
    operator fun unaryMinus() = BigFraction(n.negate(), d)

    val isZero get() = n.signum() == 0
    val isPositive get() = n.signum() > 0
    val isNegative get() = n.signum() < 0
    val isInteger get() = d == BigInteger.ONE

    /** الجزءُ الصحيح (أرضيّاً): الوحداتُ الصغرى الكاملة في المبلغ. */
    val whole: BigInteger get() = n.subtract(n.mod(d)).divide(d)

    /** ما دون الوحدة الصغرى: كسرٌ في `[0, 1)` يُعرض صريحاً ولا يُقرَّب. */
    val rest: BigFraction get() = of(n.mod(d), d)

    override fun compareTo(other: BigFraction): Int = (n * other.d).compareTo(other.n * d)
    override fun equals(other: Any?) = other is BigFraction && n == other.n && d == other.d
    override fun hashCode() = 31 * n.hashCode() + d.hashCode()
    override fun toString(): String = if (isInteger) "$n" else "$n/$d"

    companion object {
        val ZERO = BigFraction(BigInteger.ZERO, BigInteger.ONE)
        val ONE = BigFraction(BigInteger.ONE, BigInteger.ONE)

        fun of(num: BigInteger, den: BigInteger = BigInteger.ONE): BigFraction {
            require(den.signum() != 0) { "مقام صفر" }
            val s = if (den.signum() < 0) BigInteger.ONE.negate() else BigInteger.ONE
            val g = num.gcd(den).let { if (it.signum() == 0) BigInteger.ONE else it }
            return BigFraction(num.multiply(s).divide(g), den.multiply(s).divide(g))
        }

        fun of(num: Long, den: Long = 1) = of(BigInteger.valueOf(num), BigInteger.valueOf(den))

        /** الكسرُ الصغيرُ نفسُه بلا تغيير قيمة: الجسرُ من السهام إلى المبالغ. */
        fun of(f: Fraction) = of(f.n, f.d)

        /** يقرأ ما يكتبه `toString`: «n» أو «n/d» (للمجموعات الذهبية). */
        fun parse(s: String): BigFraction {
            val p = s.trim().split('/')
            require(p.size in 1..2) { "كسرٌ لا يُقرأ: $s" }
            return of(BigInteger(p[0].trim()), if (p.size == 2) BigInteger(p[1].trim()) else BigInteger.ONE)
        }
    }
}

/** مجموعُ كسورٍ بلا تقريب. */
fun Iterable<BigFraction>.sumExact(): BigFraction = fold(BigFraction.ZERO) { a, b -> a + b }
