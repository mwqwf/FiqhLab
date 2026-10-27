package app.fiqhlab.packs.zakat

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** الكسرُ التامّ: لا فاصلةَ عائمةً ولا تقريب. */
class KasrTest {
    @Test fun `القراءة`() {
        assertEquals(Kasr.of(51, 4), Kasr.parse("12.75"))
        assertEquals(Kasr.of(-7, 2), Kasr.parse("-3.5"))
        assertEquals(Kasr.of(7, 10), Kasr.parse("7/10"))
        assertEquals(Kasr.of(3, 5), Kasr.parse("0.60"))
        for (bad in listOf("1e3", "", "1.", ".5", "1/2/3", "abc")) assertTrue(bad, runCatching { Kasr.parse(bad) }.isFailure)
    }

    @Test fun `الحساب مختصر ومقامه موجب`() {
        val a = Kasr.of(2, -4)
        assertEquals("-1/2", a.toString())
        assertEquals(Kasr.ONE, Kasr.of(1, 3) + Kasr.of(2, 3))
        assertEquals(Kasr.of(1, 40), Kasr.ONE / 40)
        assertEquals(java.math.BigInteger.valueOf(5), Kasr.parse("5.99").floor)
        assertTrue(Kasr.parse("84.999") < Kasr.of(85))
    }

    @Test fun `لا طفحان`() {
        val big = Kasr.parse("123456789012345678901234567890.123")
        assertEquals(big * 3, big + big + big)
    }
}
