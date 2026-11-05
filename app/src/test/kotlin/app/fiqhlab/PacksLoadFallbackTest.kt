package app.fiqhlab

import android.content.Context
import android.content.ContextWrapper
import android.content.res.AssetManager
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.*
import java.io.File
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.util.ReflectionHelpers
import org.robolectric.util.ReflectionHelpers.ClassParameter

/** يختبر التحميل الكامل بالأصول الحقيقية ومخزن التطبيق؛ الجالب محلي ولا شبكة أو صور. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class PacksLoadFallbackTest {
    @get:Rule val temp = TemporaryFolder()
    private val base: Context get() = ApplicationProvider.getApplicationContext()
    private val realIds = listOf("faraid", "hajj")
    private val malformedTextKey = """{"entity":"Text","id":"text:fallback","owner_ref":"masala:fallback","lang":"ar","body":"شاهد اختبار"}"""
    private val malformedTextBody = """{"entity":"Text","id":"text:fallback","owner_ref":"masala:fallback","key":"title","lang":"ar"}"""
    private val malformedTerm = """{"entity":"Term","id":"term:fallback"}"""

    private fun context(assets: AssetManager = base.assets): Context {
        val files = temp.newFolder()
        return object : ContextWrapper(base) {
            override fun getFilesDir() = files
            override fun getAssets() = assets
        }
    }

    private fun bundled(ctx: Context, id: String) = PackSnapshot(
        ctx.assets.open("$id/manifest.json").use { it.readBytes() },
        ctx.assets.open("$id/graph.jsonl").use { it.readBytes() },
    )

    private fun pack(id: String, version: Int, graph: ByteArray, engineMin: Int = 1,
        hash: String = Sha256.hex(graph)): PackSnapshot = PackSnapshot(Json.write(mapOf(
        "id" to id, "version" to version, "engine_min" to engineMin, "dev" to false,
        "audit" to "none", "sha256" to hash,
        "chunks" to listOf(mapOf("path" to "graph", "sha256" to Sha256.hex(graph))),
    )).encodeToByteArray(), graph)

    private fun manifest(pack: PackSnapshot) = PackManifest.parse(pack.manifest.decodeToString())
    private fun pair(pack: PackSnapshot) = pack.manifest.decodeToString() to pack.graph
    private fun updated(ctx: Context, id: String, addition: String) = bundled(ctx, id).let {
        pack(id, manifest(it).version + 1, (it.graph.decodeToString().trimEnd() + "\n" + addition + "\n").encodeToByteArray())
    }

    private fun install(ctx: Context, id: String, pack: PackSnapshot) {
        val prefix = "${Updater.BASE_URL}$id-"
        val fetched = mutableListOf<String>()
        val result = Updater.update(ctx, id, PackFetcher { path ->
            fetched += path
            when (path) {
                prefix + PackUpdater.MANIFEST -> pack.manifest
                prefix + "graph" -> pack.graph
                else -> error("طلب غير متوقع: $path")
            }
        })
        assertEquals(UpdateResult.Outcome.UPDATED, result.outcome)
        assertEquals(listOf(prefix + PackUpdater.MANIFEST, prefix + "graph"), fetched)
        assertTrue(pack.sameAs(Updater.FileStore(ctx, id).snapshot()))
    }

    private fun seedPreferences(ctx: Context) {
        assertTrue(ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear()
            .putString("pack", "dev").putString("lang", "ar").putString("lens", "student")
            .putString("madhhab", "hanafi").putBoolean("onboarded", true)
            .putString("learner", "{\"محفوظ\":\"كما هو\"}").putString("reports", "[\"بلاغ محفوظ\"]")
            .putLong("day", 20397L).putInt("done", 3).putBoolean("pro", true).commit())
        assertTrue(ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear()
            .putBoolean("lifetime", true).putStringSet("pending_ack", setOf("اختبار")).commit())
    }

    private fun preferences(ctx: Context) = listOf("fiqhlab", Prefs.ENTITLEMENTS).associateWith {
        ctx.getSharedPreferences(it, Context.MODE_PRIVATE).all.toMap()
    }

    private fun files(root: File): Map<String, String> = if (!root.exists()) emptyMap() else root.walkTopDown()
        .associate { it.relativeTo(root).path to if (it.isDirectory) "مجلد" else
            "${it.lastModified()}:${it.length()}:${Sha256.hex(it.readBytes())}" }

    private fun <T> withoutWrites(ctx: Context, block: () -> T): T {
        seedPreferences(ctx)
        val beforeFiles = files(ctx.filesDir)
        val beforePreferences = preferences(ctx)
        val preferenceDir = File(base.applicationInfo.dataDir, "shared_prefs")
        val beforePreferenceFiles = files(preferenceDir)
        try { return block() } finally {
            assertEquals("تغير مخزن التحديثات", beforeFiles, files(ctx.filesDir))
            assertEquals("تغيرت التفضيلات أو حالة المتعلم", beforePreferences, preferences(ctx))
            assertEquals("تغيرت ملفات التفضيلات", beforePreferenceFiles, files(preferenceDir))
        }
    }

    private fun assertMatches(packs: List<PackSnapshot>, actual: Loaded) {
        val (expectedManifest, expectedGraph) = PackLoader.loadAll(packs.map(::pair))
        // مقارنة البيان كله تشمل الهوية والإصدار والمحرك والبصمة والتدقيق وغياب dev.
        assertEquals(expectedManifest, actual.manifest)
        assertFalse(actual.manifest.dev)
        val types = packs.flatMap { snapshot -> snapshot.graph.decodeToString().lineSequence()
            .filter { it.isNotBlank() }.map { (Json.parse(it) as Map<*, *>)["entity"] as String }.toList() }.toSet()
        for (type in types) assertEquals(type, expectedGraph.of(type), actual.graph.of(type))
        val expected = Loaded(expectedManifest, expectedGraph)
        assertEquals(expected.browse.babIds, actual.browse.babIds)
        assertEquals(expected.masalaByVar, actual.masalaByVar)
        assertEquals(expected.search.search("حج", "ar"), actual.search.search("حج", "ar"))
    }

    private fun malformedFallsBack(addition: String) {
        // الحزمة المفردة والدمج، والعيب في أول ترتيب الدمج وآخره.
        for (badId in realIds) for (ids in listOf(listOf(badId), realIds)) {
            val ctx = context()
            val originals = ids.map { bundled(ctx, it) }
            val bad = updated(ctx, badId, addition)
            PackLoader.load(bad.manifest.decodeToString(), bad.graph)
            assertNotNull(runCatching { val (m, g) = PackLoader.load(bad.manifest.decodeToString(), bad.graph); Loaded(m, g) }.exceptionOrNull())
            install(ctx, badId, bad)
            // تحديث سليم آخر يبقى على القرص وإن أُسقط من المجموعة المعروضة مؤقتاً.
            for (id in ids.filter { it != badId }) install(ctx, id, updated(ctx, id,
                """{"entity":"Term","id":"term:healthy_$id","ar":"شاهدسليم"}"""))
            withoutWrites(ctx) {
                val actual = Packs.loadBundled(ctx, ids, "dev")
                assertMatches(originals, actual)
                assertNull(actual.graph["term:healthy_${ids.last()}"])
                assertTrue(bad.sameAs(Updater.FileStore(ctx, badId).snapshot()))
                assertMatches(originals, Packs.loadBundled(ctx, ids, "dev"))
            }
        }
    }

    @Test fun `نص بلا مفتاح يرجع إلى المضمن بعد قبول محمل الرسم`() = malformedFallsBack(malformedTextKey)
    @Test fun `نص بلا متن يرجع إلى المضمن بعد قبول محمل الرسم`() = malformedFallsBack(malformedTextBody)
    @Test fun `مصطلح بلا عربية يرجع إلى المضمن بعد قبول محمل الرسم`() = malformedFallsBack(malformedTerm)

    @Test fun `التحديثات السليمة تبقى مقدمة منفردة ومندمجة دون تغيير التخزين`() {
        val ctx = context()
        val updates = realIds.map { id -> updated(ctx, id,
            """{"entity":"Term","id":"term:healthy_$id","ar":"شاهدسليم"}""").also { install(ctx, id, it) } }
        withoutWrites(ctx) {
            realIds.zip(updates).forEach { (id, update) -> assertMatches(listOf(update), Packs.loadBundled(ctx, listOf(id), id)) }
            assertMatches(updates, Packs.loadBundled(ctx, realIds.reversed(), "dev"))
            for (id in realIds) assertNotNull(Packs.loadBundled(ctx, realIds, "dev").graph["term:healthy_$id"])
        }
    }

    @Test fun `مرجع متقاطع يفشل بعد دمج تحديثين قابلين للتحميل منفردين فيرجع الكل`() {
        val ctx = context()
        val a = updated(ctx, "faraid", """{"entity":"Locus","id":"locus:cross_fallback","path":[1]}""")
        val b = updated(ctx, "hajj", """{"entity":"Masala","id":"masala:cross_fallback","bab_id":"bab:hajj","locus_ids":["locus:cross_fallback"]}""")
        val updates = listOf(a, b)
        // ليس هذا تصديقاً للمخطط؛ يثبت أن تحميل كل تحديث منفرداً لا يكفي.
        for ((id, update) in realIds.zip(updates)) {
            val (m, g) = PackLoader.load(update.manifest.decodeToString(), update.graph)
            Loaded(m, g)
            install(ctx, id, update)
        }
        val (m, g) = PackLoader.loadAll(updates.map(::pair))
        assertTrue(runCatching { Loaded(m, g) }.exceptionOrNull() is ClassCastException)
        withoutWrites(ctx) {
            realIds.zip(updates).forEach { (id, update) -> assertMatches(listOf(update), Packs.loadBundled(ctx, listOf(id), id)) }
            assertMatches(realIds.map { bundled(ctx, it) }, Packs.loadBundled(ctx, realIds, "dev"))
        }
    }

    @Test fun `هوية التحديث وإصداره وتوافق محركه تبقى حواجز قبل التفضيل`() {
        for (kind in listOf("identity", "same_version", "older_version", "engine")) {
            val ctx = context()
            val original = bundled(ctx, "faraid")
            val m = manifest(original)
            val candidate = pack(if (kind == "identity") "hajj" else m.id,
                when (kind) { "same_version" -> m.version; "older_version" -> m.version - 1; else -> m.version + 1 },
                original.graph, if (kind == "engine") EngineInfo.SCHEMA_VERSION + 1 else m.engineMin)
            // يحاكي جيلاً قديماً مثبتاً قبل الحارس الجديد دون توسيع حارس التحديث.
            Updater.FileStore(ctx, "faraid").commit(candidate)
            withoutWrites(ctx) { assertMatches(listOf(original), Packs.loadBundled(ctx, listOf("faraid"), "dev")) }
        }
    }

    @Test fun `بصمة تحديث لا تطابق الرسم لا تتجاوز المضمن ولا تغير الزوج المخزن`() {
        val ctx = context()
        val original = bundled(ctx, "faraid")
        val candidate = pack("faraid", manifest(original).version + 1, original.graph, hash = "0".repeat(64))
        val dir = File(ctx.filesDir, "packs/faraid").apply { mkdirs() }
        File(dir, PackUpdater.MANIFEST).writeBytes(candidate.manifest)
        File(dir, PackUpdater.GRAPH).writeBytes(candidate.graph)
        withoutWrites(ctx) { assertMatches(listOf(original), Packs.loadBundled(ctx, listOf("faraid"), "dev")) }
    }

    /** أصول اختبار معزولة؛ لا تعديل للأصول المشحونة أو إعدادات بناء المشروع. */
    private fun fixtureAssets(pack: PackSnapshot): AssetManager {
        val zip = temp.newFile("assets-${temp.root.list()!!.size}.apk")
        ZipOutputStream(zip.outputStream()).use { out ->
            for ((name, bytes) in listOf(PackUpdater.MANIFEST to pack.manifest, PackUpdater.GRAPH to pack.graph)) {
                out.putNextEntry(ZipEntry("assets/faraid/$name")); out.write(bytes); out.closeEntry()
            }
        }
        val assets = AssetManager::class.java.getDeclaredConstructor().newInstance()
        val cookie = ReflectionHelpers.callInstanceMethod<Int>(assets, "addAssetPath", ClassParameter.from(String::class.java, zip.path))
        assertTrue(cookie != 0)
        assertArrayEquals(pack.graph, assets.open("faraid/graph.jsonl").use { it.readBytes() })
        return assets
    }

    @Test fun `فشل المضمن نفسه يبقى صريحا مع التحديث الفاسد أو بدونه`() {
        for (kind in listOf("hash", "engine", "graph", "loaded")) for (hasUpdate in listOf(false, true)) {
            val graph = (if (kind == "loaded") malformedTerm else if (kind == "graph") "not-json" else
                """{"entity":"Term","id":"term:bundled","ar":"اختبار"}""").encodeToByteArray()
            val original = pack("faraid", 1, graph,
                engineMin = if (kind == "engine") EngineInfo.SCHEMA_VERSION + 1 else 1,
                hash = if (kind == "hash") "0".repeat(64) else Sha256.hex(graph))
            val ctx = context(fixtureAssets(original))
            if (hasUpdate) install(ctx, "faraid", pack("faraid", 2, malformedTextKey.encodeToByteArray()))
            withoutWrites(ctx) {
                val failure = runCatching { Packs.loadBundled(ctx, listOf("faraid"), "dev") }.exceptionOrNull()
                assertNotNull("أُخفي فساد المضمن: $kind / $hasUpdate", failure)
                val expected = runCatching { val (m, g) = PackLoader.load(original.manifest.decodeToString(), original.graph); Loaded(m, g) }.exceptionOrNull()!!
                assertEquals(expected.javaClass, failure!!.javaClass)
                assertEquals(expected.message, failure.message)
            }
        }
    }
}
