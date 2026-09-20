package app.fiqhlab

import android.content.Context
import app.fiqhlab.engine.Evaluators
import app.fiqhlab.engine.Graph
import app.fiqhlab.engine.Json
import app.fiqhlab.engine.LearnerState
import app.fiqhlab.engine.Capabilities
import app.fiqhlab.engine.Card
import app.fiqhlab.engine.PackLoader
import app.fiqhlab.engine.PackManifest
import app.fiqhlab.engine.Plan
import app.fiqhlab.engine.SearchIndex
import app.fiqhlab.engine.Texts
import app.fiqhlab.packs.faraid.FaraidPlugin
import app.fiqhlab.engine.str

/** الحزمة المحمّلة ومرافقها. تُحمَّل مرة واحدة وتعمل بلا إنترنت (INV-07). */
class Loaded(val manifest: PackManifest, val graph: Graph) {
    val texts = Texts(graph)
    val search = SearchIndex(graph)
    /**
     * مقيِّمات الحزم: باب الفرائض يُجيب بحلّاله (INV-05: المحرك لا يعرفه، والتسجيل هنا)، وغيره
     * بالمقيِّم العام. وهذا لا يخرق حدّ العرض (D-027): الحلّال يُسأل «أيرث؟» ولا يُعرض حسابه
     * خارج حزمة التطوير حتى M5.3.
     */
    val ev = Evaluators(mapOf("bab:faraid" to FaraidPlugin))
    val babs = graph.of("Bab")
    fun masailOf(bab: String) = graph.of("Masala").filter { it.str("bab_id") == bab }
}

/** تحميل الحزم المضمّنة من الأصول (M6.1). حتى M5 لا حزمة إلا dev، وحارس الإصدار (M7) يرفض شحنها. */
object Packs {
    /**
     * المضمّنة أولاً، فإن كان في مجلد الملفات حزمةٌ **أحدث ومتحقَّقة** فهي المقدَّمة (M6.1).
     * وفسادُ المحدَّثة لا يُعطّل التطبيق: يرجع إلى المضمّنة ويبقى يعمل بلا إنترنت (INV-07).
     */
    /** الحزم المضمّنة المتاحة (لكلٍّ بيانُها): تُعرض في الإعدادات داخل حزمة التطوير وحدها. */
    fun available(ctx: Context): List<String> =
        (ctx.assets.list("")?.toList() ?: emptyList()).filter { name ->
            runCatching { ctx.assets.open("$name/manifest.json").close(); true }.getOrDefault(false)
        }.sorted()

    fun loadBundled(ctx: Context): Loaded {
        val id = Prefs(ctx).pack.takeIf { it in available(ctx) } ?: "dev"
        val manifest = ctx.assets.open("$id/manifest.json").use { it.readBytes().decodeToString() }
        val graph = ctx.assets.open("$id/graph.jsonl").use { it.readBytes() }
        val (m, g) = PackLoader.load(manifest, graph)
        val downloaded = runCatching {
            val store = Updater.FileStore(ctx, id)
            val dm = store.read("manifest.json")?.decodeToString() ?: return@runCatching null
            val dg = store.read("graph.jsonl") ?: return@runCatching null
            PackLoader.load(dm, dg).takeIf { it.first.version > m.version }
        }.getOrNull()
        val (mm, gg) = downloaded ?: (m to g)
        return Loaded(mm, gg)
    }
}

/** التفضيلات وحالة المتعلم محلياً (LearnerState محلي، ARCHITECTURE). */
class Prefs(ctx: Context) {
    private val p = ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE)

    var onboarded: Boolean
        get() = p.getBoolean("onboarded", false)
        set(v) = p.edit().putBoolean("onboarded", v).apply()
    var lang: String
        get() = p.getString("lang", "ar")!!
        set(v) = p.edit().putString("lang", v).apply()
    var lens: String
        get() = p.getString("lens", "student")!!
        set(v) = p.edit().putString("lens", v).apply()
    var madhhab: String?
        get() = p.getString("madhhab", null)
        set(v) = p.edit().putString("madhhab", v).apply()
    /** الخطة محفوظة محلياً ويصحّحها Play عند كل استعلام (M7.1/M7.2). */
    var plan: Plan
        get() = if (p.getBoolean("pro", false)) Plan.PRO else Plan.FREE
        set(v) = p.edit().putBoolean("pro", v == Plan.PRO).apply()

    /** الحزمة المختارة (للتطوير فقط: معاينةُ محتوًى حقيقيّ قبل M5.3). الافتراض `dev`. */
    var pack: String
        get() = p.getString("pack", "dev")!!
        set(v) = p.edit().putString("pack", v).apply()

    /** مدى الحياة للمؤسسين: شراءٌ مرّةً واحدة لا يُسحب بغياب اشتراك. */
    var lifetime: Boolean
        get() = p.getBoolean("lifetime", false)
        set(v) = p.edit().putBoolean("lifetime", v).apply()

    fun doneToday(today: Long): Int = if (p.getLong("day", -1) == today) p.getInt("done", 0) else 0
    fun countExercise(today: Long) {
        p.edit().putLong("day", today).putInt("done", doneToday(today) + 1).apply()
    }

    fun learner(): MutableMap<String, LearnerState> = decode(p.getString("learner", "{}")!!)
    fun saveLearner(m: Map<String, LearnerState>) = p.edit().putString("learner", encode(m)).apply()

    fun reports(): List<String> = (Json.parse(p.getString("reports", "[]")!!) as List<*>).map { it.toString() }
    fun addReport(r: String) = p.edit().putString("reports", Json.write(reports() + r)).apply()

    /** النسخ الاحتياطي المحلي (M6.7): نصّ JSON واحد يُصدَّر ويُستورد. */
    fun backup(): String = Json.write(mapOf("v" to 1, "learner" to Json.parse(p.getString("learner", "{}")!!),
        "lang" to lang, "lens" to lens, "madhhab" to madhhab))

    @Suppress("UNCHECKED_CAST")
    /**
     * الاسترجاع يتحقّق من القيم قبل حفظها: نسخةٌ فيها عدسةٌ غير معروفة كانت تُسقط التطبيق
     * عند فتح أي مسألة (`LENSES[-1]`)، ولغةٌ غير مدعومة تترك الواجهة بلا نصوص.
     */
    fun restore(json: String): Boolean = runCatching {
        val m = Json.parse(json) as Map<String, Any?>
        require(m["v"] == 1L)
        val l = m["lang"] as String
        val ln = m["lens"] as String
        val md = m["madhhab"] as String?
        require(l in LANGS) { "لغة غير مدعومة" }
        require(ln in Capabilities.LENSES) { "عدسة غير معروفة" }
        require(md == null || md in MADHHABS) { "مذهب غير معروف" }
        saveLearner(decode(Json.write(m["learner"])))
        lang = l
        lens = ln
        madhhab = md
    }.isSuccess

    companion object {
        fun encode(m: Map<String, LearnerState>): String = Json.write(m.mapValues { (_, s) ->
            mapOf("m" to s.mastery, "a" to s.attempts, "e" to s.errors,
                "c" to listOf(s.card.stability, s.card.difficulty, s.card.due, s.card.lastReview, s.card.reps, s.card.lapses))
        })

        @Suppress("UNCHECKED_CAST")
        fun decode(json: String): MutableMap<String, LearnerState> =
            (Json.parse(json) as Map<String, Map<String, Any?>>).mapValuesTo(LinkedHashMap()) { (k, v) ->
                val c = v["c"] as List<Any?>
                LearnerState(
                    k, (v["m"] as Number).toDouble(),
                    Card((c[0] as Number).toDouble(), (c[1] as Number).toDouble(), (c[2] as Number).toLong(),
                        (c[3] as Number?)?.toLong(), (c[4] as Number).toInt(), (c[5] as Number).toInt()),
                    (v["e"] as Map<String, Number>).mapValues { it.value.toInt() },
                    (v["a"] as Number).toInt(),
                )
            }
    }
}
