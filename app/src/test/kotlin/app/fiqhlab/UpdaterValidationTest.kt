package app.fiqhlab

import android.content.Context
import android.content.ContextWrapper
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.Graph
import app.fiqhlab.engine.Json
import app.fiqhlab.engine.PackFetcher
import app.fiqhlab.engine.PackManifest
import app.fiqhlab.engine.PackSnapshot
import app.fiqhlab.engine.PackUpdater
import app.fiqhlab.engine.Sha256
import app.fiqhlab.engine.UpdateResult
import java.io.File
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

/** يمر الاختبار بمسار التطبيق ومخزنه الحقيقي، مع جالب محلي يمنع أي اتصال بالشبكة. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class UpdaterValidationTest {
    @get:Rule val temp = TemporaryFolder()
    private val ctx: Context by lazy {
        val files = temp.newFolder("files")
        object : ContextWrapper(ApplicationProvider.getApplicationContext<Context>()) {
            override fun getFilesDir(): File = files
        }
    }

    private class Server(id: String, pack: PackSnapshot) : PackFetcher {
        val manifestPath = "${Updater.BASE_URL}$id-${PackUpdater.MANIFEST}"
        private val graphPath = "${Updater.BASE_URL}$id-graph"
        private val files = mapOf(manifestPath to pack.manifest, graphPath to pack.graph)
        val requests = mutableListOf<String>()
        override fun get(path: String): ByteArray? {
            requests += path
            return files[path]
        }
    }

    private fun pack(id: String, version: Int, graph: ByteArray): PackSnapshot {
        val hash = Sha256.hex(graph)
        val manifest = Json.write(mapOf("id" to id, "version" to version, "engine_min" to 1,
            "dev" to false, "sha256" to hash,
            "chunks" to listOf(mapOf("path" to "graph", "sha256" to hash))))
        return PackSnapshot(manifest.encodeToByteArray(), graph)
    }

    private fun simple(id: String, version: Int) =
        pack(id, version, """{"entity":"Masala","id":"masala:$id.$version"}""".encodeToByteArray())

    private fun diskBytes() = ctx.filesDir.walkTopDown().filter { it.isFile }
        .associate { it.relativeTo(ctx.filesDir).path to it.readBytes() }

    private fun assertUnchanged(before: Map<String, ByteArray>) {
        val after = diskBytes()
        assertEquals(before.keys, after.keys)
        before.forEach { (path, bytes) -> assertArrayEquals(path, bytes, after[path]) }
    }

    @Test fun `مسار التطبيق يرفض هوية خاطئة في أول تثبيت قبل طلب القطع`() {
        for (requested in listOf("faraid", "hajj")) {
            val server = Server(requested, simple("other", 1))
            val result = Updater.update(ctx, requested, server)
            assertEquals(UpdateResult.Outcome.REJECTED, result.outcome)
            assertEquals("identity_expected", result.reasonCode)
            assertEquals(listOf(server.manifestPath), server.requests)
            assertEquals(0, result.fetchedChunks)
            assertEquals(0, result.fetchedBytes)
            assertNull(Updater.FileStore(ctx, requested).snapshot())
            assertFalse(File(ctx.filesDir, "packs/$requested").exists())
        }
        assertTrue(diskBytes().isEmpty())
    }

    @Test fun `مسار التطبيق يحفظ الحزمة المثبتة عند اختلاف الهوية المطلوبة`() {
        val original = simple("faraid", 1)
        assertEquals(UpdateResult.Outcome.UPDATED, Updater.update(ctx, "faraid", Server("faraid", original)).outcome)
        val before = diskBytes()
        val server = Server("faraid", simple("hajj", 2))
        val result = Updater.update(ctx, "faraid", server)
        assertEquals(UpdateResult.Outcome.REJECTED, result.outcome)
        assertEquals("identity_expected", result.reasonCode)
        assertEquals(listOf(server.manifestPath), server.requests)
        assertTrue(original.sameAs(Updater.FileStore(ctx, "faraid").snapshot()))
        assertUnchanged(before)
    }

    @Test fun `رسم غير مقروء لا يترك ملفات في أول تثبيت عبر التطبيق`() {
        val server = Server("faraid", pack("faraid", 1, "not-json\n".encodeToByteArray()))
        val result = Updater.update(ctx, "faraid", server)
        assertEquals(UpdateResult.Outcome.REJECTED, result.outcome)
        assertEquals("graph_unreadable", result.reasonCode)
        assertEquals(2, server.requests.size)
        assertFalse(File(ctx.filesDir, "packs/faraid").exists())
        assertTrue(diskBytes().isEmpty())
    }

    @Test fun `رفض الرسم الجديد يبقي آخر تحديث صالح مقدما على المضمن وفي الدمج`() {
        val ids = listOf("faraid", "hajj")
        val installed = ids.associateWith { id ->
            val bundled = ctx.assets.open("$id/${PackUpdater.MANIFEST}").use {
                PackManifest.parse(it.readBytes().decodeToString())
            }
            val bytes = ctx.assets.open("$id/${PackUpdater.GRAPH}").use { it.readBytes() }
            val next = pack(id, bundled.version + 1, bytes)
            assertEquals(UpdateResult.Outcome.UPDATED, Updater.update(ctx, id, Server(id, next)).outcome)
            assertEquals(bundled.version + 1, Packs.loadBundled(ctx, listOf(id), id).manifest.version)
            next
        }
        val before = diskBytes()
        for ((id, previous) in installed) {
            val previousVersion = PackManifest.parse(previous.manifest.decodeToString()).version
            val result = Updater.update(ctx, id, Server(id, pack(id, previousVersion + 1, "not-json\n".encodeToByteArray())))
            assertEquals(UpdateResult.Outcome.REJECTED, result.outcome)
            assertEquals("graph_unreadable", result.reasonCode)
            assertTrue(previous.sameAs(Updater.FileStore(ctx, id).snapshot()))
            assertEquals(previousVersion, Packs.loadBundled(ctx, listOf(id), id).manifest.version)
        }
        assertUnchanged(before)
        val merged = Packs.loadBundled(ctx, ids, ids.first())
        assertEquals(ids.joinToString("+"), merged.manifest.id)
        assertEquals(installed.values.maxOf { PackManifest.parse(it.manifest.decodeToString()).version }, merged.manifest.version)
        val expected = Graph.merge(installed.values.map { Graph.fromJsonl(it.graph.decodeToString()) })
        assertEquals(expected.of("Masala").map { it["id"] }, merged.graph.of("Masala").map { it["id"] })
    }

    @Test fun `أسباب الرفض الجديدة تعرض موارد اللغة العربية والإنجليزية`() {
        for (language in listOf("ar", "en")) {
            val localized = ctx.localized(language)
            for ((code, key) in listOf("identity_expected" to R.string.update_reason_identity_expected,
                "graph_unreadable" to R.string.update_reason_graph_unreadable)) {
                val reason = localized.getString(key)
                assertTrue(reason.isNotBlank())
                assertEquals(localized.getString(R.string.update_rejected) + " — " + reason,
                    updateMessage(localized, "rejected", code))
                assertEquals(language == "ar", reason.any { it in '\u0600'..'\u06ff' })
            }
        }
    }
}
