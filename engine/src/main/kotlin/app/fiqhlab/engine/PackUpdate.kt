package app.fiqhlab.engine

/**
 * M6.1 تحديث الحزم: تنزيلٌ **تفاضليّ بالقطع**، وتحققٌ من كل قطعة ببصمتها قبل كتابتها، وعملٌ بلا
 * إنترنت إذا انقطع (تبقى النسخة المثبّتة كما هي).
 *
 * لماذا القطع: الرسم ملفٌ واحد كبير، وتحديثُ مسألةٍ واحدة لا يُكلَّف المستخدمَ تنزيلَه كلّه —
 * وشبكة المالك ضعيفة (قاعدته ٧). فالبيان يعدّد قطع الرسم ببصماتها، ولا يُنزَّل إلا ما اختلفت
 * بصمته، ثم يُركَّب الرسم من القطع بترتيبها.
 *
 * ⛔ ولا تُكتب قطعةٌ لا تطابق بصمتها، ولا يُركَّب رسمٌ لا يطابق بصمة البيان (INV: لا حزمة غير متحقَّقة).
 */

/** جالب البايتات من مصدر الحزم (HTTP في التطبيق). `null` = تعذّرت الشبكة، لا «ملف فارغ». */
fun interface PackFetcher {
    fun get(path: String): ByteArray?
}

/** مخزن الحزمة المثبّتة محلياً. */
interface PackStore {
    fun read(name: String): ByteArray?
    fun write(name: String, bytes: ByteArray)
    fun delete(name: String)

    /** زوج كامل من جيل مثبت واحد. المخزن الدائم يوفّر قراءته وتثبيته ذرّياً. */
    fun snapshot(): PackSnapshot? {
        val manifest = read(PackUpdater.MANIFEST) ?: return null
        val graph = read(PackUpdater.GRAPH) ?: return null
        return PackSnapshot(manifest.copyOf(), graph.copyOf())
    }

    /** يفصل فحص الإصدار الأخير والتثبيت عن أي كتابة منافسة. المخازن المشتركة تشترك في هذا القفل. */
    fun <T> withLock(action: () -> T): T = action()

    /**
     * تنفيذ افتراضي للمخازن البسيطة في الذاكرة. المخزن الدائم يستبدله بتبديل جيل ذرّي
     * يحتفظ بالجيل السابق حتى إن انقطع التثبيت.
     */
    fun commit(snapshot: PackSnapshot) {
        val previous = this.snapshot()
        try {
            write(PackUpdater.GRAPH, snapshot.graph)
            write(PackUpdater.MANIFEST, snapshot.manifest)
            check(snapshot.sameAs(this.snapshot())) { "Pack write was not persisted" }
        } catch (failure: Exception) {
            if (previous != null) {
                write(PackUpdater.GRAPH, previous.graph)
                write(PackUpdater.MANIFEST, previous.manifest)
            } else {
                delete(PackUpdater.GRAPH)
                delete(PackUpdater.MANIFEST)
            }
            throw failure
        }
    }
}

/** بايتات مستقلة: يحمّل المستدعي البيان والرسم من الجيل نفسه. */
data class PackSnapshot(val manifest: ByteArray, val graph: ByteArray) {
    fun sameAs(other: PackSnapshot?): Boolean = other != null &&
        manifest.contentEquals(other.manifest) && graph.contentEquals(other.graph)
}

/** قطعة من الرسم: اسم ملفها وبصمتها. */
data class PackChunk(val path: String, val sha256: String)

/** بيان قابل للتحديث: بيان الحزمة + قطعها بترتيبها. */
data class PackIndex(val manifest: PackManifest, val chunks: List<PackChunk>) {
    companion object {
        @Suppress("UNCHECKED_CAST")
        fun parse(json: String): PackIndex {
            val m = Json.parse(json) as Map<String, Any?>
            val chunks = (m["chunks"] as? List<Map<String, Any?>> ?: emptyList())
                .map { PackChunk(it["path"] as String, it["sha256"] as String) }
            return PackIndex(PackManifest.parse(json), chunks)
        }
    }
}

/** نتيجة محاولة التحديث: ما جرى، وكم قطعةً نُزّلت، وكم بايتاً — لتُعرض وتُقاس. */
data class UpdateResult(
    val outcome: Outcome,
    val fetchedChunks: Int = 0,
    val fetchedBytes: Int = 0,
    val reusedChunks: Int = 0,
    val version: Int? = null,
    val reason: String? = null,
    /**
     * رمزُ السبب للواجهة (INV-11): `reason` نصٌّ تشخيصيٌّ عربيّ للسجلّ والاختبار، والواجهةُ تعرض
     * مفتاحَ `update_reason_<رمز>` بلغة المستخدم — فلا يظهر نصٌّ عربيٌّ خامٌ في الواجهة الإنجليزية.
     */
    val reasonCode: String? = null,
) {
    enum class Outcome { UPDATED, UP_TO_DATE, OFFLINE, REJECTED }
}

object PackUpdater {

    const val MANIFEST = "manifest.json"
    const val GRAPH = "graph.jsonl"

    /** اسم القطعة في المخزن المحلي: ببصمتها، فالقطعة نفسها لا تُنزَّل مرتين ولو تغيّر ترتيبها. */
    fun chunkName(c: PackChunk) = "chunks/${c.sha256}"

    /**
     * يحدّث الحزمة من المصدر إلى المخزن. يربط `expectedPackId` البيان بالحزمة المطلوبة حتى في أول تثبيت.
     * لا يلمس المثبّت إلا بعد التحقق من البصمات وقابلية تحميل الرسم المركَّب بمحمّل الحزم نفسه.
     * هذا يمنع قبول رسم جديد غير مقروء، ولا يدّعي تدقيق محتواه أو إصلاح جيل معيب قُبل سابقاً.
     */
    fun update(store: PackStore, fetcher: PackFetcher, base: String = "", expectedPackId: String? = null): UpdateResult = try {
        updateChecked(store, fetcher, base, expectedPackId)
    } catch (_: Exception) {
        UpdateResult(UpdateResult.Outcome.REJECTED,
            reason = "تعذّر حفظ الحزمة؛ لم يُؤكّد التثبيت", reasonCode = "storage")
    }

    private fun updateChecked(store: PackStore, fetcher: PackFetcher, base: String, expectedPackId: String?): UpdateResult {
        val remoteBytes = fetcher.get(base + MANIFEST)
            ?: return UpdateResult(UpdateResult.Outcome.OFFLINE, reason = "تعذّر جلب البيان", reasonCode = "manifest_fetch")
        val remote = runCatching { PackIndex.parse(remoteBytes.decodeToString()) }.getOrNull()
            ?: return UpdateResult(UpdateResult.Outcome.REJECTED, reason = "بيانٌ غير مقروء", reasonCode = "manifest_unreadable")
        if (expectedPackId != null && remote.manifest.id != expectedPackId) {
            return UpdateResult(UpdateResult.Outcome.REJECTED,
                reason = "هويّة مختلفة: المطلوبة $expectedPackId والمعروضة ${remote.manifest.id}", reasonCode = "identity_expected")
        }
        val installed = store.snapshot()
        val local = installed?.manifest?.let { runCatching { PackIndex.parse(it.decodeToString()) }.getOrNull() }
        // حزمةٌ أخرى تحت العنوان نفسه لا تُستبدل صامتةً: بصماتُها تتطابق لأنها بصماتُ الدخيلة
        if (local != null && local.manifest.id != remote.manifest.id) {
            return UpdateResult(UpdateResult.Outcome.REJECTED,
                reason = "هويّة مختلفة: المثبّتة ${local.manifest.id} والمعروضة ${remote.manifest.id}", reasonCode = "identity")
        }
        // «أحدث» لا تعني «سليمة»: رسمٌ مثبَّتٌ فاسدٌ يبقى أبداً لولا إعادة التركيب من القطع المحليّة
        val installedOk = local != null &&
            installed?.graph?.let { Sha256.hex(it) == local.manifest.sha256 } == true
        if (local != null && installedOk && local.manifest.version >= remote.manifest.version) {
            return UpdateResult(UpdateResult.Outcome.UP_TO_DATE, version = local.manifest.version)
        }
        if (remote.manifest.engineMin > EngineInfo.SCHEMA_VERSION) {
            return UpdateResult(UpdateResult.Outcome.REJECTED, reason = "تحتاج محركاً أحدث (${remote.manifest.engineMin})", reasonCode = "engine_newer")
        }
        if (remote.chunks.isEmpty()) return UpdateResult(UpdateResult.Outcome.REJECTED, reason = "بيانٌ بلا قطع", reasonCode = "no_chunks")

        var fetched = 0
        var bytes = 0
        var reused = 0
        val parts = ArrayList<ByteArray>(remote.chunks.size)
        for (c in remote.chunks) {
            val have = store.read(chunkName(c))?.takeIf { Sha256.hex(it) == c.sha256 }
            if (have != null) {
                reused++
                parts += have
                continue
            }
            val got = fetcher.get(base + c.path)
                ?: return UpdateResult(UpdateResult.Outcome.OFFLINE, fetched, bytes, reused, reason = "انقطعت الشبكة عند ${c.path}", reasonCode = "network_cut")
            if (Sha256.hex(got) != c.sha256) {
                return UpdateResult(UpdateResult.Outcome.REJECTED, fetched, bytes, reused, reason = "بصمة قطعة لا تطابق: ${c.path}", reasonCode = "chunk_hash")
            }
            fetched++
            bytes += got.size
            parts += got
        }
        val graph = concat(parts)
        if (Sha256.hex(graph) != remote.manifest.sha256) {
            return UpdateResult(UpdateResult.Outcome.REJECTED, fetched, bytes, reused, reason = "الرسم المركَّب لا يطابق بصمة البيان", reasonCode = "graph_hash")
        }
        // القطعة قد تنقسم وسط سطر أو حرف؛ يُحلّل الرسم بعد جمع البايتات، مرة واحدة وقبل أي كتابة.
        // هذه خطوة التحميل نفسها في PackLoader، بما فيها بناء فهارس الرسم وجداول القرار.
        try {
            Graph.fromJsonl(graph.decodeToString())
        } catch (_: Exception) {
            return UpdateResult(UpdateResult.Outcome.REJECTED, fetched, bytes, reused,
                reason = "محتوى الحزمة غير قابل للتحميل", reasonCode = "graph_unreadable")
        }
        // لا يحتجز التنزيل قفل التثبيت. يُعاد فحص الإصدار بعد التنزيل، فقد يكون محدّث
        // آخر ثبّت إصداراً أحدث أثناء انتظار هذه المحاولة للشبكة.
        return store.withLock {
            val current = store.snapshot()
            val now = current?.manifest?.let { runCatching { PackIndex.parse(it.decodeToString()) }.getOrNull() }
            if (now != null && now.manifest.id != remote.manifest.id) {
                return@withLock UpdateResult(UpdateResult.Outcome.REJECTED, fetched, bytes, reused,
                    reason = "هويّة الحزمة تغيّرت أثناء التنزيل", reasonCode = "identity")
            }
            if (now != null && current?.graph?.let { Sha256.hex(it) == now.manifest.sha256 } == true &&
                now.manifest.version >= remote.manifest.version) {
                return@withLock UpdateResult(UpdateResult.Outcome.UP_TO_DATE, fetched, bytes, reused,
                    version = now.manifest.version)
            }
            for ((i, c) in remote.chunks.withIndex()) {
                val name = chunkName(c)
                store.write(name, parts[i])
                check(store.read(name)?.contentEquals(parts[i]) == true) { "Chunk write was not persisted" }
            }
            val next = PackSnapshot(remoteBytes, graph)
            store.commit(next)
            check(next.sameAs(store.snapshot())) { "Pack commit was not persisted" }
            // تنظيف القطع ليس التثبيت نفسه: فشله لا ينقض نجاح الجيل المثبّت، ولا يحذف
            // البيان والرسم السابقين المحفوظين للاسترداد.
            now?.chunks?.filter { old -> remote.chunks.none { it.sha256 == old.sha256 } }
                ?.forEach { runCatching { store.delete(chunkName(it)) } }
            UpdateResult(UpdateResult.Outcome.UPDATED, fetched, bytes, reused, remote.manifest.version)
        }
    }

    private fun concat(parts: List<ByteArray>): ByteArray {
        val out = ByteArray(parts.sumOf { it.size })
        var at = 0
        for (p in parts) {
            p.copyInto(out, at)
            at += p.size
        }
        return out
    }
}
