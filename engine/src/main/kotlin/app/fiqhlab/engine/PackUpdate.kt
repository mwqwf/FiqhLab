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
     * يحدّث الحزمة `id` من المصدر إلى المخزن. لا يلمس المثبّت إلا بعد اكتمال التحقق:
     * البصمات أولاً، ثم بصمة الرسم المركَّب، ثم يُكتب البيان — فانقطاعُ الشبكة في المنتصف لا يترك حزمةً نصفَ محدَّثة.
     */
    fun update(store: PackStore, fetcher: PackFetcher, base: String = ""): UpdateResult {
        val remoteBytes = fetcher.get(base + MANIFEST)
            ?: return UpdateResult(UpdateResult.Outcome.OFFLINE, reason = "تعذّر جلب البيان", reasonCode = "manifest_fetch")
        val remote = runCatching { PackIndex.parse(remoteBytes.decodeToString()) }.getOrNull()
            ?: return UpdateResult(UpdateResult.Outcome.REJECTED, reason = "بيانٌ غير مقروء", reasonCode = "manifest_unreadable")
        val local = store.read(MANIFEST)?.let { runCatching { PackIndex.parse(it.decodeToString()) }.getOrNull() }
        // حزمةٌ أخرى تحت العنوان نفسه لا تُستبدل صامتةً: بصماتُها تتطابق لأنها بصماتُ الدخيلة
        if (local != null && local.manifest.id != remote.manifest.id) {
            return UpdateResult(UpdateResult.Outcome.REJECTED,
                reason = "هويّة مختلفة: المثبّتة ${local.manifest.id} والمعروضة ${remote.manifest.id}", reasonCode = "identity")
        }
        // «أحدث» لا تعني «سليمة»: رسمٌ مثبَّتٌ فاسدٌ يبقى أبداً لولا إعادة التركيب من القطع المحليّة
        val installedOk = local != null &&
            store.read(GRAPH)?.let { Sha256.hex(it) == local.manifest.sha256 } == true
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
        // التثبيت: القطع أولاً، ثم الرسم، ثم البيان آخراً (فهو شاهد التمام)
        for ((i, c) in remote.chunks.withIndex()) store.write(chunkName(c), parts[i])
        store.write(GRAPH, graph)
        store.write(MANIFEST, remoteBytes)
        local?.chunks?.filter { old -> remote.chunks.none { it.sha256 == old.sha256 } }
            ?.forEach { store.delete(chunkName(it)) }       // لا تتراكم القطع القديمة على جهازه
        return UpdateResult(UpdateResult.Outcome.UPDATED, fetched, bytes, reused, remote.manifest.version)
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
