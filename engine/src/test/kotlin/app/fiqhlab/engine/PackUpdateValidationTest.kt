package app.fiqhlab.engine

import org.junit.Assert.*
import org.junit.Test

/** قابلية تحميل الرسم قبل أي أثر في التخزين، ولو كانت كل البصمات مطابقة. */
class PackUpdateValidationTest {
    private class TrackingStore : PackStore {
        val files = linkedMapOf<String, ByteArray>()
        val mutations = mutableListOf<String>()
        var locks = 0
        override fun read(name: String) = files[name]
        override fun write(name: String, bytes: ByteArray) {
            mutations += "write:$name"
            files[name] = bytes.copyOf()
        }
        override fun delete(name: String) {
            mutations += "delete:$name"
            files.remove(name)
        }
        override fun commit(snapshot: PackSnapshot) {
            mutations += "commit"
            super<PackStore>.commit(snapshot)
        }
        override fun <T> withLock(action: () -> T): T {
            locks++
            return action()
        }
        fun resetTrace() { mutations.clear(); locks = 0 }
    }

    private class Server(val files: Map<String, ByteArray>) : PackFetcher {
        val requests = mutableListOf<String>()
        override fun get(path: String): ByteArray? {
            requests += path
            return files[path]
        }
    }

    private fun line(id: String) = """{"entity":"Masala","id":"masala:$id"}""" + "\n"

    private fun pack(version: Int, parts: List<ByteArray>, id: String = "dev"): Map<String, ByteArray> {
        val graph = parts.fold(byteArrayOf()) { all, part -> all + part }
        val chunks = parts.mapIndexed { i, bytes -> mapOf("path" to "g.$i", "sha256" to Sha256.hex(bytes)) }
        val manifest = Json.write(mapOf("id" to id, "version" to version, "engine_min" to 1,
            "dev" to true, "sha256" to Sha256.hex(graph), "chunks" to chunks)).encodeToByteArray()
        return mapOf(PackUpdater.MANIFEST to manifest) + parts.mapIndexed { i, bytes -> "g.$i" to bytes }
    }

    private fun unreadable(text: String, installed: Boolean) {
        assertTrue("يجب أن تكشف الحالة فشل المحمّل نفسه", runCatching { Graph.fromJsonl(text) }.isFailure)
        val store = TrackingStore()
        if (installed) {
            assertEquals(UpdateResult.Outcome.UPDATED,
                PackUpdater.update(store, Server(pack(1, listOf(line("old").encodeToByteArray())))).outcome)
        }
        val before = store.files.mapValues { it.value.copyOf() }
        val snapshot = store.snapshot()
        store.resetTrace()
        val bytes = text.encodeToByteArray()
        val result = PackUpdater.update(store, Server(pack(2, listOf(bytes))))
        assertEquals(UpdateResult.Outcome.REJECTED, result.outcome)
        assertEquals("graph_unreadable", result.reasonCode)
        assertEquals(1, result.fetchedChunks)
        assertEquals(bytes.size, result.fetchedBytes)
        assertEquals(0, result.reusedChunks)
        assertEquals("لا كتابة أو حذف أو تثبيت قبل الرفض", emptyList<String>(), store.mutations)
        assertEquals("التحقق قبل قفل التثبيت", 0, store.locks)
        assertEquals(before.keys, store.files.keys)
        before.forEach { (name, value) -> assertArrayEquals(name, value, store.files[name]) }
        if (snapshot == null) assertNull(store.snapshot()) else {
            assertTrue(snapshot.sameAs(store.snapshot()))
            assertEquals(1, PackLoader.load(snapshot.manifest.decodeToString(), snapshot.graph).first.version)
        }
    }

    @Test fun `JSONL تالف لا يدخل المخزن الفارغ`() = unreadable("not-json\n", false)
    @Test fun `JSONL تالف لا يستبدل الجيل الصالح`() = unreadable("not-json\n", true)
    @Test fun `سطر بلا نوع كيان يرفض في المخزن الفارغ`() = unreadable("""{"id":"masala:bad"}""", false)
    @Test fun `سطر بلا نوع كيان لا يستبدل الجيل الصالح`() = unreadable("""{"id":"masala:bad"}""", true)
    @Test fun `جدول غير قابل للتحليل يرفض في المخزن الفارغ`() = unreadable(brokenTable, false)
    @Test fun `جدول غير قابل للتحليل لا يستبدل الجيل الصالح`() = unreadable(brokenTable, true)

    private val brokenTable = """{"entity":"DecisionTable","masala_id":"masala:bad","source_scope":"scope","rows":[{"when":true,"then":"WAJIB"}]}"""

    private fun wrongExpectedIdentity(installed: Boolean) {
        val store = TrackingStore()
        if (installed) {
            assertEquals(UpdateResult.Outcome.UPDATED, PackUpdater.update(store,
                Server(pack(1, listOf(line("old").encodeToByteArray()), "wanted")), expectedPackId = "wanted").outcome)
        }
        val before = store.files.mapValues { it.value.copyOf() }
        store.resetTrace()
        val server = Server(pack(2, listOf(line("foreign").encodeToByteArray()), "other"))
        val result = PackUpdater.update(store, server, expectedPackId = "wanted")
        assertEquals(UpdateResult.Outcome.REJECTED, result.outcome)
        assertEquals("identity_expected", result.reasonCode)
        assertEquals(listOf(PackUpdater.MANIFEST), server.requests)
        assertEquals(0, result.fetchedChunks)
        assertEquals(0, result.fetchedBytes)
        assertEquals(0, result.reusedChunks)
        assertEquals(emptyList<String>(), store.mutations)
        assertEquals(0, store.locks)
        assertEquals(before.keys, store.files.keys)
        before.forEach { (name, bytes) -> assertArrayEquals(name, bytes, store.files[name]) }
    }

    @Test fun `هوية أول تثبيت تربط البيان بالحزمة المطلوبة قبل جلب القطع`() = wrongExpectedIdentity(false)
    @Test fun `الهوية المطلوبة تحمي الحزمة المثبتة قبل جلب القطع`() = wrongExpectedIdentity(true)

    @Test fun `اختلاف المثبت يظل مرفوضا ولو طابقت المعروضة الهوية المطلوبة`() {
        val store = TrackingStore()
        PackUpdater.update(store, Server(pack(1, listOf(line("old").encodeToByteArray()), "old")))
        val before = store.snapshot()!!
        store.resetTrace()
        val server = Server(pack(2, listOf(line("new").encodeToByteArray()), "wanted"))
        val result = PackUpdater.update(store, server, expectedPackId = "wanted")
        assertEquals(UpdateResult.Outcome.REJECTED, result.outcome)
        assertEquals("identity", result.reasonCode)
        assertEquals(listOf(PackUpdater.MANIFEST), server.requests)
        assertTrue(before.sameAs(store.snapshot()))
        assertTrue(store.mutations.isEmpty())
    }

    @Test fun `حزمتان مختلفتان تنجحان بالهوية المطلوبة في مخزنين مستقلين`() {
        for (id in listOf("first", "second")) {
            val store = TrackingStore()
            val bytes = line(id).encodeToByteArray()
            val result = PackUpdater.update(store, Server(pack(1, listOf(bytes), id)), expectedPackId = id)
            assertEquals(UpdateResult.Outcome.UPDATED, result.outcome)
            val snapshot = store.snapshot()!!
            val (manifest, graph) = PackLoader.load(snapshot.manifest.decodeToString(), snapshot.graph)
            assertEquals(id, manifest.id)
            assertNotNull(graph["masala:$id"])
        }
    }

    @Test fun `تجمع القطع قبل التحليل ولو انقسم سطر وحرف عربي بينها`() {
        val text = """{"entity":"Text","id":"text:سلام","body":"نص عربي"}""" + "\n" + line("next")
        val bytes = text.encodeToByteArray()
        val split = bytes.indexOfFirst { (it.toInt() and 0xff) >= 0xc0 } + 1
        assertTrue(split > 7)
        val parts = listOf(bytes.copyOfRange(0, 7), bytes.copyOfRange(7, split), bytes.copyOfRange(split, bytes.size))
        val store = TrackingStore()
        val result = PackUpdater.update(store, Server(pack(1, parts)), expectedPackId = "dev")
        assertEquals(UpdateResult.Outcome.UPDATED, result.outcome)
        assertEquals(3, result.fetchedChunks)
        assertEquals(bytes.size, result.fetchedBytes)
        val snapshot = store.snapshot()!!
        assertArrayEquals(bytes, snapshot.graph)
        val graph = PackLoader.load(snapshot.manifest.decodeToString(), snapshot.graph).second
        assertEquals("نص عربي", graph.require("text:سلام").str("body"))
        assertNotNull(graph["masala:next"])
    }

    @Test fun `الرسم غير المقروء يرفض أيضا عند إعادة استعمال كل قطعه`() {
        val store = TrackingStore()
        PackUpdater.update(store, Server(pack(1, listOf(line("old").encodeToByteArray()))))
        val before = store.snapshot()!!
        val bytes = "not-json\n".encodeToByteArray()
        val files = pack(2, listOf(bytes))
        val chunk = PackIndex.parse(files.getValue(PackUpdater.MANIFEST).decodeToString()).chunks.single()
        store.files[PackUpdater.chunkName(chunk)] = bytes.copyOf()
        val cached = store.files.mapValues { it.value.copyOf() }
        store.resetTrace()
        val server = Server(files)
        val result = PackUpdater.update(store, server)
        assertEquals(UpdateResult.Outcome.REJECTED, result.outcome)
        assertEquals("graph_unreadable", result.reasonCode)
        assertEquals(listOf(PackUpdater.MANIFEST), server.requests)
        assertEquals(0, result.fetchedChunks)
        assertEquals(0, result.fetchedBytes)
        assertEquals(1, result.reusedChunks)
        assertTrue(before.sameAs(store.snapshot()))
        assertEquals(cached.keys, store.files.keys)
        cached.forEach { (name, value) -> assertArrayEquals(name, value, store.files[name]) }
        assertTrue(store.mutations.isEmpty())
        assertEquals(0, store.locks)
    }

    @Test fun `رفض بصمة الرسم يسبق محاولة تحليله`() {
        val files = pack(2, listOf("not-json\n".encodeToByteArray())).toMutableMap()
        val manifest = Json.parse(files.getValue(PackUpdater.MANIFEST).decodeToString()) as Map<*, *>
        files[PackUpdater.MANIFEST] = Json.write(manifest + ("sha256" to Sha256.hex(byteArrayOf()))).encodeToByteArray()
        val store = TrackingStore()
        val result = PackUpdater.update(store, Server(files))
        assertEquals(UpdateResult.Outcome.REJECTED, result.outcome)
        assertEquals("graph_hash", result.reasonCode)
        assertTrue(store.mutations.isEmpty())
        assertEquals(0, store.locks)
    }

    @Test fun `حارس الهوية داخل القفل يمنع استبدال حزمة ثبتت أثناء التنزيل`() {
        val store = TrackingStore()
        PackUpdater.update(store, Server(pack(1, listOf(line("old").encodeToByteArray()), "wanted")))
        val foreign = pack(1, listOf(line("foreign").encodeToByteArray()), "other")
        val concurrent = PackSnapshot(foreign.getValue(PackUpdater.MANIFEST), foreign.getValue("g.0"))
        val remote = pack(2, listOf(line("new").encodeToByteArray()), "wanted")
        store.resetTrace()
        val result = PackUpdater.update(store, PackFetcher { path ->
            if (path == "g.0") {
                // نحاكي اكتمال تثبيت منافس بعد الفحص الأول وقبل دخول قفل المحاولة الحالية.
                store.files[PackUpdater.MANIFEST] = concurrent.manifest
                store.files[PackUpdater.GRAPH] = concurrent.graph
            }
            remote[path]
        }, expectedPackId = "wanted")
        assertEquals(UpdateResult.Outcome.REJECTED, result.outcome)
        assertEquals("identity", result.reasonCode)
        assertEquals(1, store.locks)
        assertTrue(store.mutations.isEmpty())
        assertTrue(concurrent.sameAs(store.snapshot()))
    }
}
