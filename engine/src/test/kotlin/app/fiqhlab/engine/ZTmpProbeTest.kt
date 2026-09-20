package app.fiqhlab.engine

import org.junit.Test
import org.junit.Assert.assertEquals

class ZTmpProbeTest {
    @Test fun unknownRowWithNullFactIsSwallowed() {
        val t = DecisionTable("m", "s", listOf(
            Row(Expr.parse("""{"var":"var:x","op":"eq","value":true}"""), "WAJIB", "q1"),
            Row(Expr.parse("""{"const":true}"""), "JAIZ", "q2"),
        ))
        println("PROBE=" + TableEvaluator.evaluate(t, mapOf("var:x" to null)))
        assertEquals(Verdict.UNKNOWN, TableEvaluator.evaluate(t, mapOf("var:x" to null)).hukm)
    }
}
