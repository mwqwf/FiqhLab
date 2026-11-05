package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/** M6.1: التنزيل التفاضلي، والتحقق من كل قطعة، والعمل بلا إنترنت. */
class PackUpdateTest {

    private class MemStore(val files: MutableMap<String, ByteArray> = LinkedHashMap()) : PackStore {
        override fun read(name: String) = files[name]
        override fun write(name: String, bytes: ByteArray) { files[name] = bytes }
        override fun delete(name: String) { files.remove(name) }
    }

    private class Server(val files: MutableMap<String, ByteArray>, var online: Boolean = true) : PackFetcher {
        var hits = 0
        override fun get(path: String): ByteArray? {
            if (!online) return null
            hits++
            return files[path]
        }
    }

    private fun line(i: Int) = """{"entity":"Masala","id":"masala:m$i","bab_id":"bab:b","name_key":"text:m$i","variables":[]}""" + "\n"

    /** يبني حزمةً من قطعتين: كل قطعة عشرة أسطر. */
    private fun pack(version: Int, second: String): MutableMap<String, ByteArray> {
        val c1 = (0 until 10).joinToString("") { line(it) }.encodeToByteArray()
        val c2 = second.encodeToByteArray()
        val graph = c1 + c2
        val manifest = """{"id":"dev","version":$version,"engine_min":${EngineInfo.SCHEMA_VERSION},"dev":true,
            "sha256":"${Sha256.hex(graph)}","chunks":[
            {"path":"g.000","sha256":"${Sha256.hex(c1)}"},{"path":"g.001","sha256":"${Sha256.hex(c2)}"}]}"""
        return mutableMapOf(
            PackUpdater.MANIFEST to manifest.encodeToByteArray(),
            "g.000" to c1,
            "g.001" to c2,
        )
    }

    private val v1Second = (10 until 20).joinToString("") { line(it) }
    private val v2Second = (10 until 20).joinToString("") { line(it) } + line(99)

    @Test fun `أول تثبيت ينزّل كل القطع ويتحقق`() {
        val store = MemStore()
        val r = PackUpdater.update(store, Server(pack(1, v1Second)))
        assertEquals(UpdateResult.Outcome.UPDATED, r.outcome)
        assertEquals(2, r.fetchedChunks)
        val (m, g) = PackLoader.load(store.read(PackUpdater.MANIFEST)!!.decodeToString(), store.read(PackUpdater.GRAPH)!!)
        assertEquals(1, m.version)
        assertEquals(20, g.of("Masala").size)
    }

    @Test fun `التحديث ينزّل القطعة المتغيّرة وحدها`() {
        val store = MemStore()
        PackUpdater.update(store, Server(pack(1, v1Second)))
        val server = Server(pack(2, v2Second))
        val r = PackUpdater.update(store, server)
        assertEquals(UpdateResult.Outcome.UPDATED, r.outcome)
        assertEquals("نُزّلت قطعة واحدة فقط", 1, r.fetchedChunks)
        assertEquals("أُعيد استعمال القطعة الثابتة", 1, r.reusedChunks)
        assertEquals(21, PackLoader.load(store.read(PackUpdater.MANIFEST)!!.decodeToString(), store.read(PackUpdater.GRAPH)!!).second.of("Masala").size)
    }

    @Test fun `النسخة نفسها لا تُنزَّل مرتين`() {
        val store = MemStore()
        PackUpdater.update(store, Server(pack(1, v1Second)))
        val r = PackUpdater.update(store, Server(pack(1, v1Second)))
        assertEquals(UpdateResult.Outcome.UP_TO_DATE, r.outcome)
        assertEquals(0, r.fetchedChunks)
    }

    @Test fun `قطعة معطوبة تُرفض ولا تُكتب`() {
        val store = MemStore()
        val files = pack(1, v1Second)
        files["g.001"] = (v1Second + line(1000)).encodeToByteArray()       // بصمةٌ لا تطابق
        val r = PackUpdater.update(store, Server(files))
        assertEquals(UpdateResult.Outcome.REJECTED, r.outcome)
        assertTrue(r.reason!!.contains("بصمة"))
        assertEquals("chunk_hash", r.reasonCode)   // والواجهةُ تعرض مفتاحه لا نصَّه (INV-11)
        assertNull("لم يُكتب شيء", store.read(PackUpdater.GRAPH))
    }

    @Test fun `انقطاع الشبكة يُبقي المثبَّت كما هو`() {
        val store = MemStore()
        PackUpdater.update(store, Server(pack(1, v1Second)))
        val before = store.read(PackUpdater.GRAPH)!!.decodeToString()
        val server = Server(pack(2, v2Second))
        server.online = false
        val r = PackUpdater.update(store, server)
        assertEquals(UpdateResult.Outcome.OFFLINE, r.outcome)
        assertEquals(before, store.read(PackUpdater.GRAPH)!!.decodeToString())
    }

    @Test fun `انقطاعٌ في منتصف التنزيل لا يترك حزمةً نصفَ محدَّثة`() {
        val store = MemStore()
        PackUpdater.update(store, Server(pack(1, v1Second)))
        val files = pack(2, v2Second)
        files.remove("g.001")                                              // القطعة الجديدة لا تصل
        val r = PackUpdater.update(store, Server(files))
        assertEquals(UpdateResult.Outcome.OFFLINE, r.outcome)
        assertEquals(1, PackIndex.parse(store.read(PackUpdater.MANIFEST)!!.decodeToString()).manifest.version)
    }

    @Test fun `حزمة تحتاج محركاً أحدث تُرفض`() {
        val store = MemStore()
        val files = pack(1, v1Second)
        val m = files[PackUpdater.MANIFEST]!!.decodeToString()
            .replace("\"engine_min\":${EngineInfo.SCHEMA_VERSION}", "\"engine_min\":${EngineInfo.SCHEMA_VERSION + 5}")
        files[PackUpdater.MANIFEST] = m.encodeToByteArray()
        val r = PackUpdater.update(store, Server(files))
        assertEquals(UpdateResult.Outcome.REJECTED, r.outcome)
        assertTrue(r.reason!!.contains("محركاً أحدث"))
        assertEquals("engine_newer", r.reasonCode)
    }

    @Test fun `القطع القديمة لا تتراكم على الجهاز`() {
        val store = MemStore()
        PackUpdater.update(store, Server(pack(1, v1Second)))
        PackUpdater.update(store, Server(pack(2, v2Second)))
        val chunks = store.files.keys.filter { it.startsWith("chunks/") }
        assertEquals("قطعتان لا ثلاث", 2, chunks.size)
    }
    @Test fun `فشل كتابة صامت لا يعلن التحديث ويعيد الزوج السابق`() {
        for (failedName in listOf(PackUpdater.GRAPH, PackUpdater.MANIFEST)) {
            val files = LinkedHashMap<String, ByteArray>()
            var dropNext: String? = null
            val store = object : PackStore {
                override fun read(name: String) = files[name]
                override fun write(name: String, bytes: ByteArray) {
                    if (name == dropNext) { dropNext = null; return }
                    files[name] = bytes
                }
                override fun delete(name: String) { files.remove(name) }
            }
            PackUpdater.update(store, Server(pack(1, v1Second)))
            val before = store.snapshot()
            dropNext = failedName
            val result = PackUpdater.update(store, Server(pack(2, v2Second)))
            assertEquals(UpdateResult.Outcome.REJECTED, result.outcome)
            assertEquals("storage", result.reasonCode)
            assertTrue(before!!.sameAs(store.snapshot()))
        }
    }

    @Test fun `فشل تنظيف الكاش لا ينقض تثبيتاً ناجحاً`() {
        val files = LinkedHashMap<String, ByteArray>()
        val store = object : PackStore {
            override fun read(name: String) = files[name]
            override fun write(name: String, bytes: ByteArray) { files[name] = bytes }
            override fun delete(name: String) { error("cache cleanup failed") }
        }
        PackUpdater.update(store, Server(pack(1, v1Second)))
        val result = PackUpdater.update(store, Server(pack(2, v2Second)))
        assertEquals(UpdateResult.Outcome.UPDATED, result.outcome)
        assertEquals(2, PackManifest.parse(store.snapshot()!!.manifest.decodeToString()).version)
    }

    @Test fun `الانقطاع ثم إعادة المحاولة يحفظان القديم ويكملان الجديد`() {
        val store = MemStore()
        PackUpdater.update(store, Server(pack(1, v1Second)))
        val before = store.snapshot()
        val interrupted = pack(2, v2Second).apply { remove("g.001") }
        assertEquals(UpdateResult.Outcome.OFFLINE, PackUpdater.update(store, Server(interrupted)).outcome)
        assertTrue(before!!.sameAs(store.snapshot()))
        val resumed = PackUpdater.update(store, Server(pack(2, v2Second)))
        assertEquals(UpdateResult.Outcome.UPDATED, resumed.outcome)
        assertEquals(1, resumed.reusedChunks)
        assertEquals(1, resumed.fetchedChunks)
        assertEquals(2, PackManifest.parse(store.snapshot()!!.manifest.decodeToString()).version)
    }

}
