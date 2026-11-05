package app.fiqhlab.engine

/**
 * M6.7 النسخ الاحتياطي المحلي — **الترميزُ والتحقّق في المحرك** فيُختبران بلا جهاز.
 * كان كلاهما في `Prefs` داخل `:app` فلا يُختبر إلا حيث يُبنى التطبيق؛ والصيغةُ نفسُها بلا تغيير
 * (‏`v: 1`) فنسخةٌ صُدّرت من إصدارٍ سابق تُسترجع كما هي.
 *
 * ⛔ لا تحمل النسخةُ الخطةَ ولا مدى الحياة: الاستحقاقُ يثبت من Play وحده (M7.2)، ونسخةٌ نصّية
 * يلصقها المستخدم لا تكون شاهداً على شراء — وإلا صارت Pro تُنسخ من جهازٍ إلى جهاز.
 */
object LearnerCodec {

    fun encode(m: Map<String, LearnerState>): String = Json.write(toJson(m))

    /** يرمي `IllegalArgumentException` عند أيّ خلل، فلا يُحفظ نصفُ حالة. */
    fun decode(json: String): MutableMap<String, LearnerState> = fromJson(Json.parseExactNumbers(json))

    /** للقراءة عند الإقلاع: حالةٌ محفوظةٌ فاسدة لا تُسقط التطبيق، بل تُقرأ فارغة. */
    fun decodeOrEmpty(json: String?): MutableMap<String, LearnerState> =
        json?.let { runCatching { decode(it) }.getOrNull() } ?: LinkedHashMap()

    internal fun toJson(m: Map<String, LearnerState>): Map<String, Any?> = m.mapValues { (_, s) ->
        mapOf(
            "m" to s.mastery, "a" to s.attempts, "e" to s.errors,
            "c" to listOf(s.card.stability, s.card.difficulty, s.card.due, s.card.lastReview, s.card.reps, s.card.lapses),
        )
    }

    internal fun fromJson(v: Any?): MutableMap<String, LearnerState> {
        val root = v as? Map<*, *> ?: bad("الحالة ليست كائناً")
        val out = LinkedHashMap<String, LearnerState>()
        for ((k, raw) in root) {
            val skill = k as? String ?: bad("مفتاح مهارة غير نصّي")
            val s = raw as? Map<*, *> ?: bad("مهارة $skill ليست كائناً")
            val c = s["c"] as? List<*> ?: bad("بطاقة $skill مفقودة")
            if (c.size != 6) bad("بطاقة $skill ناقصة")
            val errorMap = when (val rawErrors = s["e"]) {
                null -> emptyMap<String, Any?>()
                is Map<*, *> -> rawErrors
                else -> bad("أنماط أخطاء $skill ليست كائناً")
            }
            val errors = errorMap.entries.associate { (ek, ev) ->
                (ek as? String ?: bad("نمط خطأ غير نصّي")) to count(ev, "عدد الخطأ")
            }
            out[skill] = LearnerState(
                skill,
                mastery = real(s["m"], "الإتقان").coerceIn(0.0, 1.0),
                card = Card(
                    stability = real(c[0], "الثبات").also { if (it < 0) bad("ثباتٌ سالب") },
                    difficulty = real(c[1], "الصعوبة"),
                    due = whole(c[2], "الاستحقاق"),
                    lastReview = c[3]?.let { whole(it, "آخر مراجعة") },
                    reps = count(c[4], "المراجعات"),
                    lapses = count(c[5], "الإخفاقات"),
                ),
                errors = errors,
                attempts = count(s["a"], "المحاولات"),
            )
        }
        return out
    }

    private fun real(v: Any?, what: String): Double =
        (v as? Number)?.toDouble()?.takeIf { it.isFinite() } ?: bad("$what ليس عدداً صالحاً")

    private fun whole(v: Any?, what: String): Long = when (v) {
        is Long -> v
        is Int -> v.toLong()
        is Json.ExactDecimal -> v.longExactOrNull() ?: bad("$what ليس عدداً صحيحاً ضمن Long")
        // ‏`3.0` مقبولةٌ عدداً صحيحاً، و`3.5` لا: لا يُقرَّب يومُ استحقاقٍ بصمت
        // الحد الأعلى مستبعد: تحويل Long.MAX_VALUE إلى Double يقرّبه إلى 2^63 خارج Long.
        is Double -> v.takeIf {
            it.isFinite() && it == kotlin.math.floor(it) && it >= Long.MIN_VALUE.toDouble() && it < Long.MAX_VALUE.toDouble()
        }?.toLong() ?: bad("$what ليس عدداً صحيحاً ضمن Long")
        else -> bad("$what ليس عدداً صحيحاً")
    }

    private fun count(v: Any?, what: String): Int =
        whole(v, what).also { if (it < 0 || it > Int.MAX_VALUE) bad("$what خارج الحدّ") }.toInt()

    private fun bad(why: String): Nothing = throw IllegalArgumentException(why)
}

object Backup {
    const val VERSION = 1L

    data class Snapshot(
        val learner: Map<String, LearnerState>,
        val lang: String,
        val lens: String,
        val madhhab: String?,
    )

    fun write(s: Snapshot): String = Json.write(
        mapOf("v" to VERSION, "learner" to LearnerCodec.toJson(s.learner), "lang" to s.lang, "lens" to s.lens, "madhhab" to s.madhhab),
    )

    /**
     * يقرأ نسخةً ويتحقّق من **كل** قيمها قبل أن يُرجعها، أو يُرجع `null`.
     * نسخةٌ بعدسةٍ مجهولة كانت تُسقط التطبيق عند فتح أي مسألة (‏`LENSES[-1]`)، ولغةٌ غير مدعومة
     * تترك الواجهة بلا نصوص — فلا يُقبل من النسخة إلا ما يعرفه التطبيق.
     */
    fun parse(json: String, langs: Set<String>, madhhabs: Set<String>): Snapshot? = runCatching {
        val m = Json.parseExactNumbers(json.trim()) as? Map<*, *> ?: return null
        if (m["v"] != VERSION) return null
        val lang = m["lang"] as? String ?: return null
        val lens = m["lens"] as? String ?: return null
        val md = m["madhhab"]
        if (md != null && md !is String) return null
        if (lang !in langs || lens !in Capabilities.LENSES || (md != null && md !in madhhabs)) return null
        Snapshot(LearnerCodec.fromJson(m["learner"]), lang, lens, md as String?)
    }.getOrNull()
}
