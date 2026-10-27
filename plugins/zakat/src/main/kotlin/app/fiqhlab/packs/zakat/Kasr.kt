package app.fiqhlab.packs.zakat

import java.math.BigInteger

/**
 * كسرٌ نسبيٌّ على `BigInteger`، مختصرٌ دائماً ومقامُه موجب.
 *
 * الزكاةُ حسابُ أموال: الغراماتُ والأسعارُ يُدخلها المستخدم بكسورٍ عشريّة («12.75»)، وربعُ العشر
 * ونصفُ العشر والخُمس كسورٌ صحيحة — فالحسابُ كلُّه هنا **بلا فاصلةٍ عائمةٍ ولا تقريب**: ما يُعرض
 * تقريباً يُقرَّب في الواجهة وحدها، والمحرّكُ يُخرج القيمةَ التامّة.
 *
 * ⛔ نسخةٌ خاصّةٌ بالحزمة لا استيرادٌ من `plugins/faraid`: الحزمُ لا يعتمد بعضُها على بعض.
 */
class Kasr private constructor(val n: BigInteger, val d: BigInteger) : Comparable<Kasr> {

    operator fun plus(o: Kasr) = of(n * o.d + o.n * d, d * o.d)
    operator fun minus(o: Kasr) = of(n * o.d - o.n * d, d * o.d)
    operator fun times(o: Kasr) = of(n * o.n, d * o.d)
    operator fun times(k: Long) = of(n * BigInteger.valueOf(k), d)
    operator fun times(k: Int) = times(k.toLong())
    operator fun div(o: Kasr): Kasr {
        require(o.n.signum() != 0) { "قسمة على صفر" }
        return of(n * o.d, d * o.n)
    }
    operator fun div(k: Long) = div(of(k))
    operator fun div(k: Int) = div(of(k.toLong()))
    operator fun unaryMinus() = Kasr(n.negate(), d)

    val isZero get() = n.signum() == 0
    val isPositive get() = n.signum() > 0
    val isNegative get() = n.signum() < 0
    val isInteger get() = d == BigInteger.ONE

    /** الجزءُ الصحيح أرضيّاً (للأعداد غير السالبة: عددُ الوحدات الكاملة). */
    val floor: BigInteger get() = n.subtract(n.mod(d)).divide(d)

    fun min(o: Kasr) = if (this <= o) this else o
    fun max(o: Kasr) = if (this >= o) this else o

    override fun compareTo(other: Kasr): Int = (n * other.d).compareTo(other.n * d)
    override fun equals(other: Any?) = other is Kasr && n == other.n && d == other.d
    override fun hashCode() = 31 * n.hashCode() + d.hashCode()
    override fun toString(): String = if (isInteger) "$n" else "$n/$d"

    companion object {
        val ZERO = Kasr(BigInteger.ZERO, BigInteger.ONE)
        val ONE = Kasr(BigInteger.ONE, BigInteger.ONE)

        fun of(num: BigInteger, den: BigInteger = BigInteger.ONE): Kasr {
            require(den.signum() != 0) { "مقام صفر" }
            val s = if (den.signum() < 0) BigInteger.ONE.negate() else BigInteger.ONE
            val g = num.gcd(den).let { if (it.signum() == 0) BigInteger.ONE else it }
            return Kasr(num.multiply(s).divide(g), den.multiply(s).divide(g))
        }

        fun of(num: Long, den: Long = 1) = of(BigInteger.valueOf(num), BigInteger.valueOf(den))
        fun of(num: Int) = of(num.toLong())

        /**
         * يقرأ ما يُدخله المستخدم أو تكتبه المثبّتات: «12» · «12.75» · «-3.5» · «7/10».
         * ⛔ لا أُسَّ ولا فاصلةً عائمة: «1e3» يُرفض، فلا يدخل الحسابَ عددٌ غيرُ تامّ.
         */
        fun parse(s: String): Kasr {
            val t = s.trim()
            require(t.isNotEmpty()) { "عددٌ فارغ" }
            if ('/' in t) {
                val p = t.split('/')
                require(p.size == 2) { "كسرٌ لا يُقرأ: $s" }
                return of(BigInteger(p[0].trim()), BigInteger(p[1].trim()))
            }
            require(Regex("""-?\d+(\.\d+)?""").matches(t)) { "عددٌ لا يُقرأ: $s" }
            val neg = t.startsWith('-')
            val body = t.removePrefix("-")
            val whole = body.substringBefore('.')
            val frac = if ('.' in body) body.substringAfter('.') else ""
            val v = of(BigInteger(whole + frac), BigInteger.TEN.pow(frac.length))
            return if (neg) -v else v
        }
    }
}

/** مجموعُ كسورٍ بلا تقريب. */
fun Iterable<Kasr>.sumKasr(): Kasr = fold(Kasr.ZERO) { a, b -> a + b }
