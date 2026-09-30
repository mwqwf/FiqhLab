package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.security.MessageDigest

class PackTest {
    @Test
    fun sha256MatchesJdk() {
        for (s in listOf("", "abc", "ص".repeat(100), "x".repeat(1000))) {
            val want = MessageDigest.getInstance("SHA-256").digest(s.toByteArray()).joinToString("") { "%02x".format(it) }
            assertEquals(want, Sha256.hex(s.toByteArray()))
        }
    }

    @Test
    fun devPackLoadsAndTamperingIsRejected() {
        val manifest = File("../packs_dev/dev/manifest.json").readText()
        val bytes = File("../packs_dev/dev/graph.jsonl").readBytes()
        val (m, g) = PackLoader.load(manifest, bytes)
        assertTrue(m.dev)
        assertEquals(16, g.of("Masala").size)
        val tampered = bytes.copyOf().also { it[10] = 'X'.code.toByte() }
        try {
            PackLoader.load(manifest, tampered)
            error("قُبلت حزمة معدَّلة")
        } catch (e: PackException) {
            assertTrue(e.message!!.contains("بصمة"))
        }
    }
}
