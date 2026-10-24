package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** D-177: حزمٌ عدّة في رسمٍ واحد — اتّحادٌ حتميّ، والمشتركُ مرّة، والبيانُ الجامع يحمل أدنى تدقيق. */
class PackMergeTest {
    private fun pack(id: String, graph: String, audit: String = "none", version: Int = 1): Pair<String, ByteArray> {
        val bytes = graph.toByteArray()
        val manifest = """{"id": "$id", "version": $version, "engine_min": 1, "dev": true, "sha256": "${Sha256.hex(bytes)}", "audit": "$audit"}"""
        return manifest to bytes
    }

    private val common = """{"entity": "Term", "id": "term:madhhab.hanbali", "ar": "الحنابلة", "translit": [], "gloss": {}}"""

    @Test
    fun mergeUnionsEntitiesAndSharesCommonOnce() {
        val a = pack("a", listOf(common, """{"entity": "Bab", "id": "bab:a", "name_key": "text:bab.a"}""").joinToString("\n"), audit = "human", version = 3)
        val b = pack("b", listOf(common, """{"entity": "Bab", "id": "bab:b", "name_key": "text:bab.b"}""").joinToString("\n"), audit = "machine")
        val (m, g) = PackLoader.loadAll(listOf(a, b))
        assertEquals("a+b", m.id)
        assertEquals(3, m.version)
        assertEquals("machine", m.audit)            // الأدنى بين human وmachine
        assertEquals(1, g.of("Term").size)           // المشتركُ مرّة
        assertEquals(listOf("bab:a", "bab:b"), g.of("Bab").map { it.str("id") })
        assertEquals("Bab", g.entityType("bab:b"))
    }

    @Test
    fun singlePackIsUnchanged() {
        val manifest = File("../packs_dev/dev/manifest.json").readText()
        val bytes = File("../packs_dev/dev/graph.jsonl").readBytes()
        val (m, _) = PackLoader.loadAll(listOf(manifest to bytes))
        assertEquals("dev", m.id)
    }

    @Test
    fun mergeIsDeterministicAndTamperingStillRejected() {
        val a = pack("a", common)
        val b = pack("b", """{"entity": "Bab", "id": "bab:b", "name_key": "text:bab.b"}""")
        val s1 = PackLoader.loadAll(listOf(a, b)).first.sha256
        val s2 = PackLoader.loadAll(listOf(a, b)).first.sha256
        assertEquals(s1, s2)
        val bad = b.first to b.second.copyOf().also { it[5] = 'X'.code.toByte() }
        try { PackLoader.loadAll(listOf(a, bad)); error("قُبلت حزمةٌ معدَّلة في الدمج") } catch (e: PackException) { assertTrue(e.message!!.contains("بصمة")) }
    }
}
