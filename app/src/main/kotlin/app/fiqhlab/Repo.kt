package app.fiqhlab

import android.content.Context
import app.fiqhlab.engine.Backup
import app.fiqhlab.engine.BrowseTree
import app.fiqhlab.engine.ErrorReports
import app.fiqhlab.engine.Evaluators
import app.fiqhlab.engine.Graph
import app.fiqhlab.engine.HadithIndex
import app.fiqhlab.engine.Json
import app.fiqhlab.engine.LearnerCodec
import app.fiqhlab.engine.LearnerState
import app.fiqhlab.engine.PackChoice
import app.fiqhlab.engine.PackLoader
import app.fiqhlab.engine.PackManifest
import app.fiqhlab.engine.Plan
import app.fiqhlab.engine.SearchIndex
import app.fiqhlab.engine.Texts
import app.fiqhlab.packs.faraid.FaraidPlugin
import app.fiqhlab.engine.str
import app.fiqhlab.engine.strs

/**
 * الحزمة المحمّلة ومرافقها. تُحمَّل مرة واحدة وتعمل بلا إنترنت (INV-07).
 * [hadithIndex]: الفهرسُ العكسيّ «من الحديث إلى مسائله» (MH.5 · D-284) من جداول الحزم المضمّنة.
 */
class Loaded(val manifest: PackManifest, val graph: Graph, val hadithIndex: HadithIndex = HadithIndex.EMPTY) {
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

    /** شجرةُ التصفّح بالكتاب والباب من مواضع المصادر، على الرسم المدمج كلِّه (§٣-ز)؛ تُبنى مرّةً عند التحميل. */
    val browse = BrowseTree.build(graph)

    /** المتغيّرُ ← أوّلُ مسألةٍ تملكه (بترتيب الرسم): فنتيجةُ البحث في اسم متغيّرٍ تفتح مسألتَها. */
    val masalaByVar: Map<String, String> = LinkedHashMap<String, String>().also { m ->
        for (masala in graph.of("Masala")) for (v in masala.strs("variables")) m.putIfAbsent(v, masala.str("id"))
    }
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

    /**
     * الحزمُ الحقيقيّة التي يفتحها الإصدارُ رسماً واحداً (D-177): كلُّ مضمّنٍ عدا التطوير والمعاينات، مرتّبةً.
     * ولقطاتُ المتجر تأخذها من هنا أيضاً، فلا تعرض حزمةً واحدةً وأبوابُ غيرها فارغة («لا مسائل»).
     */
    fun shipped(all: List<String>): List<String> =
        all.filter { it != PackChoice.DEV && !it.endsWith("_preview") }.sorted()

    fun loadBundled(ctx: Context): Loaded = loadBundled(ctx, available(ctx), Prefs(ctx).pack)

    /** نفس مسار التحقق والدمج، مع اختيار صريح لا يُحفظ قبل نجاح التحميل. */
    internal fun loadBundled(ctx: Context, all: List<String>, selected: String): Loaded {
        // ⛔ لا رجوعَ إلى `dev` بلا شرط: الإصدار لا يحملها (PackChoice في المحرك)
        val chosen = PackChoice.choose(selected, all) ?: "dev"
        // D-177: في الإصدار تُفتح **كلُّ** الحزم الحقيقيّة المضمّنة رسماً واحداً (الفرائض والطهارة والصلاة…)؛
        // وحزمةُ التطوير والمعاينات تُفتح وحدها كما كانت (مختارةً أو افتراضاً)
        val ids = if (chosen == PackChoice.DEV || chosen.endsWith("_preview")) listOf(chosen) else shipped(all)
        val bundledPacks = ids.map { id ->
            val manifest = ctx.assets.open("$id/manifest.json").use { it.readBytes().decodeToString() }
            val graph = ctx.assets.open("$id/graph.jsonl").use { it.readBytes() }
            manifest to graph
        }
        var hasUpdate = false
        val packs = ids.zip(bundledPacks).map { (id, bundledPack) ->
            // المحدَّثةُ من الشبكة تُقدَّم على المضمّنة لحزمتها إن كانت أحدث ومتحقَّقة (M6.1)، وفسادُها لا يُعطّل
            val bundled = PackManifest.parse(bundledPack.first)
            runCatching {
                val store = Updater.FileStore(ctx, id)
                val snapshot = store.snapshot() ?: return@runCatching null
                val dm = snapshot.manifest.decodeToString()
                val dg = snapshot.graph
                PackLoader.load(dm, dg).takeIf { it.first.id == id && it.first.version > bundled.version }?.let { dm to dg }
            }.getOrNull()?.also { hasUpdate = true } ?: bundledPack
        }
        // MH.5 (D-284): جدولُ «من الحديث إلى مسائله» المضمّنُ بجانب كلّ حزمة (مثلُ جسر الخلاف، أصلاً لا من الشبكة)؛
        // وحزمةٌ بلا جدولٍ لا شيء لها، ولا يُعرض من أعضائه إلا ما في الرسم المدمج
        val index = HadithIndex.parse(ids.mapNotNull { id ->
            runCatching { ctx.assets.open("$id/hadith_index.jsonl").use { it.readBytes().decodeToString() } }.getOrNull()
        })
        fun load(group: List<Pair<String, ByteArray>>): Loaded {
            val (manifest, graph) = PackLoader.loadAll(group)
            return Loaded(manifest, graph, index)
        }
        return try {
            load(packs)
        } catch (failure: Exception) {
            if (!hasUpdate) throw failure
            // التحقق الفردي لا يضمن نجاح الدمج ومرافق التطبيق. نرجع للمضمّن كله متحققاً؛
            // قد يغيب تحديث سليم آخر مؤقتاً، لكنه يبقى على القرص. لا نصلح الجيل الفاسد
            // ولا نكتب في المخزن أو التفضيلات، وفشل المضمّن نفسه يظل خطأً صريحاً.
            load(bundledPacks)
        }
    }
}

/** التفضيلات وحالة المتعلم محلياً (LearnerState محلي، ARCHITECTURE). */
class Prefs(ctx: Context) {
    private val p = ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE)

    /**
     * علَما الاشتراك (ومعهما رموزُ الإقرار المعلَّقة) في ملفٍّ مستقلّ يستثنيه النسخُ الاحتياطيّ في أندرويد
     * (`res/xml/backup_rules.xml` و`data_extraction_rules.xml`): قواعدُ النسخ تستثني ملفّاتٍ لا مفاتيح،
     * وكان النسخُ يُعيد Pro على جهازٍ جديد أو بعد الاسترداد بلا شراء (تدقيق Play 2026-09-30، الملاحظتان 6 و44).
     * والتقدّمُ والإعدادات والبلاغات تبقى في «fiqhlab» فتُنسخ.
     */
    private val e = ctx.getSharedPreferences(ENTITLEMENTS, Context.MODE_PRIVATE)

    /** يقرأ العلَم من الملفّ المستقلّ، فإن غاب نُقل مرّةً من الملفّ القديم (ترقيةٌ لا تُنزل مشتركاً قائماً). */
    private fun entitlement(key: String): Boolean {
        if (e.contains(key)) return e.getBoolean(key, false)
        val old = p.getBoolean(key, false)
        e.edit().putBoolean(key, old).apply()
        if (p.contains(key)) p.edit().remove(key).apply()
        return old
    }
    private fun setEntitlement(key: String, v: Boolean) {
        e.edit().putBoolean(key, v).apply()
        if (p.contains(key)) p.edit().remove(key).apply()
    }

    var onboarded: Boolean
        get() = p.getBoolean("onboarded", false)
        set(v) = p.edit().putBoolean("onboarded", v).apply()
    var lang: String
        // افتراضٌ ذكيّ: لغةُ الجهاز إن كانت مدعومة (LANGS)، وإلا العربيةُ الأصل (D-008)
        get() = p.getString("lang", null)
            ?: java.util.Locale.getDefault().language.takeIf { it in LANGS } ?: "ar"
        set(v) = p.edit().putString("lang", v).apply()
    var lens: String
        get() = p.getString("lens", "student")!!
        set(v) = p.edit().putString("lens", v).apply()
    var madhhab: String?
        get() = p.getString("madhhab", null)
        set(v) = p.edit().putString("madhhab", v).apply()
    /** الخطة محفوظة محلياً ويصحّحها Play عند كل استعلام (M7.1/M7.2). */
    var plan: Plan
        get() = if (entitlement("pro")) Plan.PRO else Plan.FREE
        set(v) = setEntitlement("pro", v == Plan.PRO)

    /** الحزمة المختارة (للتطوير فقط: معاينةُ محتوًى حقيقيّ قبل M5.3). الافتراض `dev`. */
    var pack: String
        get() = p.getString("pack", "dev")!!
        set(v) = p.edit().putString("pack", v).apply()

    /** مدى الحياة للمؤسسين: شراءٌ مرّةً واحدة لا يُسحب بغياب اشتراك. */
    var lifetime: Boolean
        get() = entitlement("lifetime")
        set(v) = setEntitlement("lifetime", v)

    /**
     * رموزُ مشترياتٍ فشل الإقرارُ بها (انقطاعٌ أو خطأٌ عابر): يُعاد الاستعلامُ عند عودة التطبيق إلى الواجهة
     * حتى تُقرّ — وإلا استردّ Play الثمنَ آلياً بعد ثلاثة أيام (تدقيق Play 2026-09-30، الملاحظة 29).
     */
    var pendingAck: Set<String>
        get() = e.getStringSet("pending_ack", emptySet())!!.toSet()
        set(v) = e.edit().putStringSet("pending_ack", v.toSet()).apply()

    fun doneToday(today: Long): Int = if (p.getLong("day", -1) == today) p.getInt("done", 0) else 0
    fun countExercise(today: Long) = synchronized(p) {
        p.edit().putLong("day", today).putInt("done", doneToday(today) + 1).apply()
    }

    /** Local in-process transaction across Prefs instances: recheck quota before writing either field. */
    internal fun recordLabGrade(day: Long, plan: Plan, exercise: app.fiqhlab.engine.Exercise,
        grade: app.fiqhlab.engine.Grade): Boolean = synchronized(p) {
        if (!app.fiqhlab.engine.Capabilities.exerciseAllowed(plan, exercise.kind, doneToday(day))) return@synchronized false
        val states = learner()
        states[exercise.skill] = app.fiqhlab.engine.LearnerModel.update(
            states[exercise.skill] ?: LearnerState(exercise.skill), grade, day)
        p.edit().putString("learner", encode(states)).putLong("day", day)
            .putInt("done", doneToday(day) + 1).apply()
        true
    }

    /** حالةٌ محفوظةٌ فاسدة تُقرأ فارغةً ولا تُسقط الإقلاع (المحرك: `LearnerCodec.decodeOrEmpty`). */
    fun learner(): MutableMap<String, LearnerState> = LearnerCodec.decodeOrEmpty(p.getString("learner", "{}"))
    /** مراقبة القراءة فقط؛ الإشعار الأول بعد التسجيل يغلق فجوة قراءة اللقطة. */
    internal fun observeLearner(onChange: (Map<String, LearnerState>) -> Unit): AutoCloseable {
        val listener = android.content.SharedPreferences.OnSharedPreferenceChangeListener { _, key ->
            if (key == "learner" || key == null) onChange(learner())
        }
        p.registerOnSharedPreferenceChangeListener(listener)
        onChange(learner())
        return AutoCloseable { p.unregisterOnSharedPreferenceChangeListener(listener) }
    }

    fun saveLearner(m: Map<String, LearnerState>) = p.edit().putString("learner", encode(m)).apply()

    fun reports(): List<String> = (Json.parse(p.getString("reports", "[]")!!) as List<*>).map { it.toString() }
    /** الملاحظة تُطهَّر في المحرك (M6.6): «Tab» فيها كان يشطر السطر فتُقرأ بقيّتُها مرجعاً. */
    fun addReport(ref: String, note: String) =
        p.edit().putString("reports", Json.write(reports() + ErrorReports.line(ref, note))).apply()

    /** النسخ الاحتياطي المحلي (M6.7): نصّ JSON واحد يُصدَّر ويُستورد — صيغتُه وتحقّقُه في المحرك (`Backup`). */
    fun backup(): String = Backup.write(Backup.Snapshot(learner(), lang, lens, madhhab))

    /**
     * الاسترجاع يتحقّق من **كل** القيم قبل حفظ أيٍّ منها (المحرك): نسخةٌ فيها عدسةٌ غير معروفة كانت
     * تُسقط التطبيق عند فتح أي مسألة (`LENSES[-1]`)، ولغةٌ غير مدعومة تترك الواجهة بلا نصوص.
     */
    fun restore(json: String): Boolean {
        val s = Backup.parse(json, LANGS.toSet(), MADHHABS.toSet()) ?: return false
        saveLearner(s.learner)
        lang = s.lang
        lens = s.lens
        madhhab = s.madhhab
        return true
    }

    companion object {
        /** اسمُ ملفّ الاستحقاق — يُستثنى باسمه في قواعد النسخ الاحتياطيّ. */
        const val ENTITLEMENTS = "fiqhlab_entitlements"

        // يبقيان هنا بأسمائهما لمن يستدعيهما، والصيغةُ نفسُها في المحرك
        fun encode(m: Map<String, LearnerState>): String = LearnerCodec.encode(m)
        fun decode(json: String): MutableMap<String, LearnerState> = LearnerCodec.decode(json)
    }
}
