package app.fiqhlab

import app.fiqhlab.engine.PackFetcher
import app.fiqhlab.engine.PackManifest
import app.fiqhlab.engine.PackSnapshot
import app.fiqhlab.engine.PackUpdater
import app.fiqhlab.engine.Sha256
import app.fiqhlab.engine.UpdateResult
import java.io.File
import java.io.IOException
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class DiskPackStoreTest {
    @get:Rule val temp = TemporaryFolder()

    private fun pack(version: Int): PackSnapshot {
        val graph = "{\"entity\":\"Masala\",\"id\":\"masala:$version\"}\n".encodeToByteArray()
        val hash = Sha256.hex(graph)
        return PackSnapshot("""{"id":"dev","version":$version,"engine_min":1,"dev":true,"sha256":"$hash","chunks":[{"path":"graph","sha256":"$hash"}]}""".encodeToByteArray(), graph)
    }

    private fun fetcher(pack: PackSnapshot) = PackFetcher {
        when (it) { PackUpdater.MANIFEST -> pack.manifest; "graph" -> pack.graph; else -> null }
    }

    private fun version(store: DiskPackStore) = PackManifest.parse(store.snapshot()!!.manifest.decodeToString()).version

    @Test fun `graph manifest previous pointer and active pointer replacement failures preserve old pair`() {
        for (failedName in listOf(PackUpdater.GRAPH, PackUpdater.MANIFEST, DiskPackStore.PREVIOUS, DiskPackStore.ACTIVE)) {
            val dir = temp.newFolder()
            val initial = DiskPackStore(dir)
            assertEquals(UpdateResult.Outcome.UPDATED, PackUpdater.update(initial, fetcher(pack(1))).outcome)
            val failing = DiskPackStore(dir) { source, target ->
                if (target.name == failedName) false else source.renameTo(target)
            }
            val result = PackUpdater.update(failing, fetcher(pack(2)))
            assertEquals(failedName, UpdateResult.Outcome.REJECTED, result.outcome)
            assertEquals("storage", result.reasonCode)
            assertTrue(failedName, pack(1).sameAs(DiskPackStore(dir).snapshot()))
            assertEquals(UpdateResult.Outcome.UPDATED, PackUpdater.update(DiskPackStore(dir), fetcher(pack(2))).outcome)
        }
    }

    @Test fun `real filesystem replacement failure does not delete installed bytes`() {
        val dir = temp.newFolder()
        val store = DiskPackStore(dir)
        store.commit(pack(1))
        val nextDir = File(dir, "${DiskPackStore.GENERATIONS}/${Sha256.hex(pack(2).manifest)}")
        File(nextDir, PackUpdater.GRAPH).mkdirs() // مجلد مكان الملف: renameTo يفشل فعلياً.
        val result = PackUpdater.update(store, fetcher(pack(2)))
        assertEquals(UpdateResult.Outcome.REJECTED, result.outcome)
        assertTrue(pack(1).sameAs(DiskPackStore(dir).snapshot()))
        assertFalse(dir.walkTopDown().any { it.isFile && it.name.endsWith(".part") })
    }

    @Test fun `successful rename result without persisted bytes is never UPDATED`() {
        val dir = temp.newFolder()
        DiskPackStore(dir).commit(pack(1))
        val lying = DiskPackStore(dir) { source, target ->
            if (target.name == DiskPackStore.ACTIVE) true else source.renameTo(target)
        }
        assertEquals(UpdateResult.Outcome.REJECTED, PackUpdater.update(lying, fetcher(pack(2))).outcome)
        assertTrue(pack(1).sameAs(DiskPackStore(dir).snapshot()))
    }

    @Test fun `first install failure exposes neither half and retry succeeds`() {
        val dir = temp.newFolder()
        val store = DiskPackStore(dir) { source, target ->
            if (target.name == PackUpdater.MANIFEST) false else source.renameTo(target)
        }
        assertEquals(UpdateResult.Outcome.REJECTED, PackUpdater.update(store, fetcher(pack(1))).outcome)
        assertNull(DiskPackStore(dir).snapshot())
        assertEquals(UpdateResult.Outcome.UPDATED, PackUpdater.update(DiskPackStore(dir), fetcher(pack(1))).outcome)
    }

    @Test fun `interrupted commit and corrupt current generation recover previous complete pair`() {
        val dir = temp.newFolder()
        DiskPackStore(dir).commit(pack(1))
        val interrupted = DiskPackStore(dir) { source, target ->
            if (target.name == DiskPackStore.ACTIVE) throw IOException("Simulated interruption")
            source.renameTo(target)
        }
        assertEquals(UpdateResult.Outcome.REJECTED, PackUpdater.update(interrupted, fetcher(pack(2))).outcome)
        assertEquals(1, version(DiskPackStore(dir)))
        DiskPackStore(dir).commit(pack(2))
        val active = File(dir, DiskPackStore.ACTIVE).readText()
        File(dir, "${DiskPackStore.GENERATIONS}/$active/${PackUpdater.GRAPH}").writeText("broken")
        assertTrue(pack(1).sameAs(DiskPackStore(dir).snapshot()))
        assertEquals(UpdateResult.Outcome.UPDATED, PackUpdater.update(DiskPackStore(dir), fetcher(pack(2))).outcome)
        File(dir, DiskPackStore.ACTIVE).writeText("../invalid")
        assertTrue(pack(1).sameAs(DiskPackStore(dir).snapshot()))
    }

    @Test fun `unreadable active graph and pointer recover readable previous generation`() {
        for (failedName in listOf(PackUpdater.GRAPH, DiskPackStore.ACTIVE)) {
            val dir = temp.newFolder()
            DiskPackStore(dir).commit(pack(1))
            DiskPackStore(dir).commit(pack(2))
            val active = File(dir, DiskPackStore.ACTIVE).readText()
            val failed = if (failedName == DiskPackStore.ACTIVE) File(dir, failedName)
                else File(dir, "${DiskPackStore.GENERATIONS}/$active/$failedName")
            val unreadable = DiskPackStore(dir, readBytes = { file ->
                if (file == failed) throw IOException("Simulated unreadable file")
                file.readBytes()
            })
            assertTrue(failedName, pack(1).sameAs(unreadable.snapshot()))
        }
    }

    @Test fun `generation symlink cannot delete files outside pack storage`() {
        val dir = temp.newFolder()
        val outside = temp.newFolder()
        val sentinel = File(outside, "keep.txt").apply { writeText("user data") }
        val store = DiskPackStore(dir)
        store.commit(pack(1))
        val link = File(dir, "${DiskPackStore.GENERATIONS}/stale-link")
        java.nio.file.Files.createSymbolicLink(link.toPath(), outside.toPath())
        store.commit(pack(2))
        assertTrue("External data was deleted", sentinel.isFile)
        assertEquals("user data", sentinel.readText())
        assertTrue(pack(2).sameAs(store.snapshot()))
    }

    @Test fun `generation and graph symlinks cannot redirect writes outside storage`() {
        for (linked in listOf("generation", "graph")) {
            val dir = temp.newFolder()
            val outside = temp.newFolder()
            val sentinel = File(outside, PackUpdater.GRAPH).apply { writeText("keep graph") }
            val store = DiskPackStore(dir)
            store.commit(pack(1))
            val generation = File(dir, "${DiskPackStore.GENERATIONS}/${Sha256.hex(pack(2).manifest)}")
            if (linked == "generation") {
                java.nio.file.Files.createSymbolicLink(generation.toPath(), outside.toPath())
            } else {
                generation.mkdirs()
                java.nio.file.Files.createSymbolicLink(File(generation, PackUpdater.GRAPH).toPath(), sentinel.toPath())
            }
            assertEquals(UpdateResult.Outcome.REJECTED, PackUpdater.update(store, fetcher(pack(2))).outcome)
            assertEquals("keep graph", sentinel.readText())
            assertTrue(pack(1).sameAs(store.snapshot()))
        }
    }

    @Test fun `generation root symlink is rejected without writing external files`() {
        val dir = temp.newFolder()
        val outside = temp.newFolder()
        val sentinel = File(outside, "keep.txt").apply { writeText("keep") }
        java.nio.file.Files.createSymbolicLink(File(dir, DiskPackStore.GENERATIONS).toPath(), outside.toPath())
        val store = DiskPackStore(dir)
        assertEquals(UpdateResult.Outcome.REJECTED, PackUpdater.update(store, fetcher(pack(1))).outcome)
        assertNull(store.snapshot())
        assertEquals(listOf(sentinel.name), outside.listFiles()!!.map { it.name })
    }

    @Test fun `generation symlink cannot redirect writes into active generation`() {
        val dir = temp.newFolder()
        val store = DiskPackStore(dir)
        store.commit(pack(1))
        val active = File(dir, "${DiskPackStore.GENERATIONS}/${Sha256.hex(pack(1).manifest)}")
        val next = File(dir, "${DiskPackStore.GENERATIONS}/${Sha256.hex(pack(2).manifest)}")
        java.nio.file.Files.createSymbolicLink(next.toPath(), active.toPath())
        assertEquals(UpdateResult.Outcome.REJECTED, PackUpdater.update(store, fetcher(pack(2))).outcome)
        assertTrue(pack(1).sameAs(store.snapshot()))
    }

    @Test fun `linked active graph is rejected even when external bytes have the right hash`() {
        val dir = temp.newFolder()
        val outside = temp.newFolder()
        val store = DiskPackStore(dir)
        store.commit(pack(1))
        store.commit(pack(2))
        val graph = File(dir, "${DiskPackStore.GENERATIONS}/${Sha256.hex(pack(2).manifest)}/${PackUpdater.GRAPH}")
        val external = File(outside, PackUpdater.GRAPH).apply { writeBytes(pack(2).graph) }
        assertTrue(graph.delete())
        java.nio.file.Files.createSymbolicLink(graph.toPath(), external.toPath())
        assertTrue(pack(1).sameAs(store.snapshot()))
        assertTrue(external.readBytes().contentEquals(pack(2).graph))
    }

    @Test fun `legacy flat pair migrates without losing fallback`() {
        val dir = temp.newFolder()
        File(dir, PackUpdater.MANIFEST).writeBytes(pack(1).manifest)
        File(dir, PackUpdater.GRAPH).writeBytes(pack(1).graph)
        assertTrue(pack(1).sameAs(DiskPackStore(dir).snapshot()))
        DiskPackStore(dir).commit(pack(2))
        File(dir, DiskPackStore.ACTIVE).delete()
        assertTrue(pack(1).sameAs(DiskPackStore(dir).snapshot()))
    }

    @Test fun `snapshot stays detached and complete after subsequent commits`() {
        val dir = temp.newFolder()
        val store = DiskPackStore(dir)
        store.commit(pack(1))
        val before = store.snapshot()!!
        store.commit(pack(2))
        store.commit(pack(3))
        assertTrue(pack(1).sameAs(before))
        assertTrue(pack(3).sameAs(store.snapshot()))
        assertEquals(3, File(dir, DiskPackStore.GENERATIONS).listFiles()!!.size)
        before.graph[0] = 0
        assertTrue(pack(3).sameAs(store.snapshot()))
    }

    @Test fun `slow older download cannot overwrite a newer concurrent installation`() {
        val dir = temp.newFolder()
        DiskPackStore(dir).commit(pack(1))
        val downloading = CountDownLatch(1)
        val resume = CountDownLatch(1)
        val pool = Executors.newSingleThreadExecutor()
        try {
            val slow = pool.submit<UpdateResult> {
                PackUpdater.update(DiskPackStore(dir), PackFetcher { path ->
                    if (path == "graph") {
                        downloading.countDown()
                        check(resume.await(5, TimeUnit.SECONDS))
                    }
                    fetcher(pack(2)).get(path)
                })
            }
            assertTrue(downloading.await(5, TimeUnit.SECONDS))
            assertEquals(UpdateResult.Outcome.UPDATED, PackUpdater.update(DiskPackStore(dir), fetcher(pack(3))).outcome)
            resume.countDown()
            assertEquals(UpdateResult.Outcome.UP_TO_DATE, slow.get(5, TimeUnit.SECONDS).outcome)
            assertTrue(pack(3).sameAs(DiskPackStore(dir).snapshot()))
        } finally {
            resume.countDown()
            pool.shutdownNow()
        }
    }

    @Test fun `reader in another instance cannot see an unfinished activation`() {
        val dir = temp.newFolder()
        DiskPackStore(dir).commit(pack(1))
        val switching = CountDownLatch(1)
        val resume = CountDownLatch(1)
        val pool = Executors.newFixedThreadPool(2)
        try {
            val writer = pool.submit {
                DiskPackStore(dir) { source, target ->
                    if (target.name == DiskPackStore.ACTIVE) {
                        switching.countDown()
                        check(resume.await(5, TimeUnit.SECONDS))
                    }
                    source.renameTo(target)
                }.commit(pack(2))
            }
            assertTrue(switching.await(5, TimeUnit.SECONDS))
            val reader = pool.submit<PackSnapshot?> { DiskPackStore(dir).snapshot() }
            resume.countDown()
            writer.get(5, TimeUnit.SECONDS)
            assertTrue(pack(2).sameAs(reader.get(5, TimeUnit.SECONDS)))
        } finally {
            resume.countDown()
            pool.shutdownNow()
        }
    }
}
