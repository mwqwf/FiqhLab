package app.fiqhlab

import android.content.Context
import app.fiqhlab.engine.PackFetcher
import app.fiqhlab.engine.PackStore
import app.fiqhlab.engine.PackUpdater
import app.fiqhlab.engine.UpdateResult
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

/**
 * M6.1 على جانب التطبيق: مخزنٌ في مجلد الملفات الخاص، وجالبٌ بـ`HttpURLConnection` (بلا مكتبة).
 * والمنطق كلّه في المحرك (`PackUpdater`) فيُختبر بلا جهاز.
 *
 * **المستضيف (D-046): إصداراتُ مستودعٍ عامٍّ صغير للحزم وحدها** — مجانيٌّ بلا حدّ نقل، وبلا
 * مفتاحٍ ولا سرٍّ في التطبيق، وبلا خدمةٍ تُدار. والمستودعُ الأصليّ يبقى خاصّاً، ولا يُنشر إلا
 * ما اجتاز بوّابة التدقيق أصلاً (نصوصُ ملكٍ عامّ ومقتطفاتٌ مسموحُ شحنها، INV-09).
 * وتبديلُه إلى R2 لاحقاً سطرٌ واحد هنا.
 *
 * والتطبيق يعمل بلا إنترنت في الحالين (INV-07): الحزمة المضمّنة كافية، والتحديث زيادةٌ لا شرط.
 */
object Updater {
    /** جذر الحزم. ⚠️ الوسم `packs-latest` يُحرَّك مع كل نشرة (`scripts/publish_pack.sh`). */
    const val BASE_URL = "https://github.com/mwqwf/fiqhlab-packs/releases/download/packs-latest/"
    private const val TIMEOUT_MS = 20_000

    val configured get() = BASE_URL.isNotBlank()

    class FileStore(ctx: Context, packId: String) : PackStore {
        private val dir = File(ctx.filesDir, "packs/$packId")
        override fun read(name: String): ByteArray? = File(dir, name).takeIf { it.isFile }?.readBytes()
        override fun write(name: String, bytes: ByteArray) {
            val f = File(dir, name)
            f.parentFile?.mkdirs()
            val tmp = File(f.parentFile, f.name + ".part")   // كتابةٌ ذرّية: لا ملفٌ نصفُ مكتوب إن انقطع
            tmp.writeBytes(bytes)
            if (f.exists()) f.delete()
            tmp.renameTo(f)
        }
        override fun delete(name: String) { File(dir, name).delete() }
    }

    /** الجالب: `null` عند أي تعذّر (شبكةً أو رمز حالة) — فيُعامَل انقطاعاً لا فساداً. */
    val httpFetcher = PackFetcher { path ->
        runCatching {
            val conn = (URL(path).openConnection() as HttpURLConnection).apply {
                connectTimeout = TIMEOUT_MS
                readTimeout = TIMEOUT_MS
                requestMethod = "GET"
                // لا ترويسةَ Dalvik الافتراضية (فيها إصدارُ أندرويد وطرازُ الجهاز): اسمُ التطبيق وحده،
                // فتصدق السياسة «لا يحمل الطلب أيّ معلومةٍ عنك» (تدقيق Play 2026-09-30، الملاحظة 8)
                setRequestProperty("User-Agent", "FiqhLab")
            }
            try {
                if (conn.responseCode != 200) null else conn.inputStream.use { it.readBytes() }
            } finally {
                conn.disconnect()
            }
        }.getOrNull()
    }

    /** يُنادى من خيطٍ خلفيّ. */
    fun update(ctx: Context, packId: String = "dev"): UpdateResult =
        // ⛔ بلا سبب نصّيّ: كل نصٍّ للمستخدم مفتاحُ مورد (INV-11)، والواجهة تعرض `update_offline`
        if (!configured) UpdateResult(UpdateResult.Outcome.OFFLINE)
        // أصولُ الإصدار مسطّحة بلا مجلّدات، فاسمُ الحزمة بادئةٌ لا مساراً: `faraid-manifest.json`
        else PackUpdater.update(FileStore(ctx, packId), httpFetcher, "$BASE_URL$packId-")
}
