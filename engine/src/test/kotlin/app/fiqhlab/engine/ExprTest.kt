package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Test

class ExprTest {
    private val e = Expr.parse(
        """{"all":[{"var":"var:a","op":"eq","value":true},{"not":{"var":"var:n","op":"gt","value":2}}]}""",
    )

    @Test fun trueWhenAllKnown() = assertEquals(Tri.TRUE, e.eval(mapOf("var:a" to true, "var:n" to 1L)))

    @Test fun falseShortCircuitsUnknown() = assertEquals(Tri.FALSE, e.eval(mapOf("var:a" to false)))

    @Test fun missingFactIsUnknownNotFalse() = assertEquals(Tri.UNKNOWN, e.eval(mapOf("var:a" to true)))

    @Test fun anyTrueBeatsUnknown() {
        val any = Expr.parse("""{"any":[{"var":"var:x","op":"eq","value":1},{"const":true}]}""")
        assertEquals(Tri.TRUE, any.eval(emptyMap()))
    }

    @Test fun inAndHas() {
        assertEquals(Tri.TRUE, Expr.parse("""{"var":"var:k","op":"in","value":["a","b"]}""").eval(mapOf("var:k" to "b")))
        assertEquals(Tri.TRUE, Expr.parse("""{"var":"var:s","op":"has","value":"x"}""").eval(mapOf("var:s" to listOf("x"))))
    }

    @Test fun intAndDoubleCompareEqual() =
        assertEquals(Tri.TRUE, Expr.parse("""{"var":"var:n","op":"eq","value":2}""").eval(mapOf("var:n" to 2.0)))

    @Test fun varsCollected() = assertEquals(setOf("var:a", "var:n"), e.vars())

    @Test(expected = IllegalArgumentException::class)
    fun rejectsUnknownOp() {
        Expr.parse("""{"var":"var:x","op":"like","value":1}""")
    }

    @Test fun jsonUnicodeAndNesting() =
        assertEquals(mapOf("k" to listOf("ص", -1.5, null)), Json.parse("""{"k":["ص",-1.5,null]}"""))
}
