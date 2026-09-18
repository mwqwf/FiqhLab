package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Test

class EngineInfoTest {
    @Test
    fun schemaIsV1() {
        assertEquals(1, EngineInfo.SCHEMA_VERSION)
    }
}
