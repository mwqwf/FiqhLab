package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Test

class EngineInfoTest {
    @Test
    fun schemaStartsAtZeroUntilM1() {
        assertEquals(0, EngineInfo.SCHEMA_VERSION)
    }
}
