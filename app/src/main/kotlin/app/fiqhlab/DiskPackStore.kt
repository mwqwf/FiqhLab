package app.fiqhlab

import app.fiqhlab.engine.PackManifest
import app.fiqhlab.engine.PackSnapshot
import app.fiqhlab.engine.PackStore
import app.fiqhlab.engine.PackUpdater
import app.fiqhlab.engine.Sha256
import java.io.File
import java.io.FileOutputStream
import java.io.IOException

/**
 * يُحفظ البيان والرسم في أجيال مستقلة، ولا يُفعَّل جيل إلا بتبديل مؤشر صغير واحد.
 * ففشل التجهيز أو الاستبدال يُبقي الزوج السابق مقروءاً. والقفل مشترك بين جميع المخازن
 * والقارئين للمجلد الحقيقي نفسه، لا لكل كائن قفل منفصل.
 */
internal class DiskPackStore(
    private val dir: File,
    private val readBytes: (File) -> ByteArray = { it.readBytes() },
    private val replace: (File, File) -> Boolean = { source, target -> source.renameTo(target) },
) : PackStore {
    private val root = dir.canonicalFile
    private val lock = synchronized(locks) { locks.getOrPut(root.path) { Any() } }

    override fun <T> withLock(action: () -> T): T = synchronized(lock) { action() }

    override fun read(name: String): ByteArray? = withLock {
        when (name) {
            PackUpdater.MANIFEST -> snapshot()?.manifest
            PackUpdater.GRAPH -> snapshot()?.graph
            else -> readFile(File(root, name))
        }
    }

    override fun write(name: String, bytes: ByteArray) = withLock {
        check(name != PackUpdater.MANIFEST && name != PackUpdater.GRAPH) { "Use commit for a pack pair" }
        writeFile(File(root, name), bytes)
    }

    override fun delete(name: String) = withLock {
        check(name != PackUpdater.MANIFEST && name != PackUpdater.GRAPH) { "Cannot delete half a pack" }
        val file = File(root, name)
        checkPath(file)
        if (file.exists() && !file.delete()) throw IOException("Cannot delete $name")
    }

    override fun snapshot(): PackSnapshot? = withLock { selected()?.second }

    override fun commit(snapshot: PackSnapshot): Unit = withLock {
        check(valid(snapshot)) { "Cannot install an unverified pack" }
        val old = selected()
        val next = stage(snapshot)
        // تُنقل النسخة القديمة المسطّحة إلى جيل محفوظ قبل التفعيل الأول، وتبقى ملفاتها
        // الأصلية سليمة، فتُعاد المحاولة بأمان إن انقطع النقل.
        val previous = old?.let { it.first ?: stage(it.second) }
        if (previous != null && previous != next) {
            writeFile(File(root, PREVIOUS), previous.encodeToByteArray())
        }
        writeFile(File(root, ACTIVE), next.encodeToByteArray())
        check(snapshot.sameAs(readGeneration(next))) { "Installed generation is unreadable" }
        // لا تُجتاز مجلدات الأجيال للتنظيف هنا: فقد تحتوي رابطاً رمزياً يقود خارج المخزن.
        // تبقى الأجيال السابقة محفوظة إلى أن تتوفر سياسة تنظيف لا تتبع الروابط.
        Unit
    }

    private fun selected(): Pair<String?, PackSnapshot>? {
        for (name in listOf(ACTIVE, PREVIOUS)) {
            val id = runCatching { pointer(name) }.getOrNull() ?: continue
            // تعذّر قراءة جيل بعينه لا يحجب النسخة السابقة السليمة.
            runCatching { readGeneration(id) }.getOrNull()?.let { return id to it }
        }
        return runCatching {
            val manifest = readFile(File(root, PackUpdater.MANIFEST)) ?: return@runCatching null
            val graph = readFile(File(root, PackUpdater.GRAPH)) ?: return@runCatching null
            val legacy = PackSnapshot(manifest, graph)
            if (valid(legacy)) null to legacy else null
        }.getOrNull()
    }

    private fun pointer(name: String): String? = readFile(File(root, name))?.decodeToString()
        ?.takeIf { it.length == 64 && it.all { c -> c in '0'..'9' || c in 'a'..'f' } }

    private fun readGeneration(id: String): PackSnapshot? {
        val generation = File(root, "$GENERATIONS/$id")
        val manifest = readFile(File(generation, PackUpdater.MANIFEST)) ?: return null
        if (Sha256.hex(manifest) != id) return null
        val graph = readFile(File(generation, PackUpdater.GRAPH)) ?: return null
        return PackSnapshot(manifest, graph).takeIf { valid(it) }
    }

    private fun stage(snapshot: PackSnapshot): String {
        val id = Sha256.hex(snapshot.manifest)
        if (!snapshot.sameAs(runCatching { readGeneration(id) }.getOrNull())) {
            val generation = File(root, "$GENERATIONS/$id")
            writeFile(File(generation, PackUpdater.GRAPH), snapshot.graph)
            writeFile(File(generation, PackUpdater.MANIFEST), snapshot.manifest)
            check(snapshot.sameAs(readGeneration(id))) { "Staged generation is unreadable" }
        }
        return id
    }

    private fun valid(snapshot: PackSnapshot): Boolean = runCatching {
        Sha256.hex(snapshot.graph) == PackManifest.parse(snapshot.manifest.decodeToString()).sha256
    }.getOrDefault(false)

    private fun readFile(file: File): ByteArray? {
        checkPath(file)
        return if (file.isFile) readBytes(file) else null
    }

    /** لا يتبع المخزن رابطاً محلياً خارج جذره أو إلى جيل آخر داخله. */
    private fun checkPath(file: File) {
        val canonical = file.canonicalFile
        if (!canonical.path.startsWith(root.path + File.separator) || canonical != file.absoluteFile) {
            throw IOException("Pack path redirects outside its expected location")
        }
    }

    private fun writeFile(file: File, bytes: ByteArray) {
        checkPath(file)
        val parent = file.parentFile ?: throw IOException("No parent directory")
        if (!parent.isDirectory && !parent.mkdirs()) throw IOException("Cannot create pack directory")
        checkPath(file)
        val temp = File.createTempFile(".${file.name}.", ".part", parent)
        try {
            FileOutputStream(temp).use { out -> out.write(bytes); out.fd.sync() }
            // إعادة التسمية على نظام ملفات أندرويد نفسه تستبدل الهدف ذرّياً. لا يُحذف
            // الهدف أولاً: فشل الاستبدال يجب أن يُبقي بايتاته السابقة سليمة.
            checkPath(file)
            if (!replace(temp, file)) throw IOException("Cannot replace ${file.name}")
            if (readFile(file)?.contentEquals(bytes) != true) throw IOException("Unconfirmed write: ${file.name}")
        } finally {
            temp.delete()
        }
    }

    companion object {
        internal const val ACTIVE = "active-generation"
        internal const val PREVIOUS = "previous-generation"
        internal const val GENERATIONS = "generations"
        private val locks = mutableMapOf<String, Any>()
    }
}
