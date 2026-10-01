package app.fiqhlab

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import app.fiqhlab.engine.Answer
import app.fiqhlab.engine.Capabilities
import app.fiqhlab.engine.Exercise
import app.fiqhlab.engine.ExerciseGen
import app.fiqhlab.engine.Feature
import app.fiqhlab.engine.Grade
import app.fiqhlab.engine.Grader
import app.fiqhlab.engine.Kind
import app.fiqhlab.engine.LearnerModel
import app.fiqhlab.engine.LearnerState
import app.fiqhlab.engine.str

/**
 * اليوم بتوقيت جهاز المستخدم لا بتوقيت UTC: القسمة على 86400000 كانت تقلب الحصّة اليومية
 * وجدولةَ FSRS عند منتصف ليل غرينتش — أي الواحدة صباحاً في الجزائر.
 */
fun today(): Long = java.time.LocalDate.now().toEpochDay()

/**
 * المسائلُ التي يجوز التمرّن عليها من قائمةٍ: تُتخطّى الموسومةُ `unformulated:` (أُسقط منها قولٌ لم يُصَغ)،
 * لأنّ تمرينها يُصحَّح على أقوالها المدخلة وحدها فيكون جوابُه اتفاقاً لا يحمله النصّ (INV-12).
 */
fun practicableMasail(g: app.fiqhlab.engine.Graph, ids: List<String>): List<String> =
    ids.filterNot { isUnformulated(g[it]) }

/** أيُولَّد «الحكمُ على متن» لهذه المسألة؟ لا إن اتّحد فيها الحكمُ واختلف القيد (D-128). */
fun hukmExerciseAllowed(g: app.fiqhlab.engine.Graph, masalaId: String): Boolean =
    !sameHukmSplitCondition(g.qawlsOf(masalaId))

/**
 * جلسة تدريب (M6.3): تمارين من المحرك العام على مسألة أو على كل المسائل، أو موجّهة لأضعف المهارات
 * («تمرّن على خطئك»، Pro). أعلام القدرات من المحرك لا من الواجهة (M4.10).
 */
fun buildSession(data: Loaded, ui: UiState, masalaId: String?, targeted: Boolean, seed: Int): List<Exercise> {
    val gen = ExerciseGen(data.graph, data.ev, seed)
    val plan = ui.plan
    val weak = if (targeted) LearnerModel.weaknesses(ui.prefs.learner().values, 5).map { it.first.substringAfter('@') } else emptyList()
    val masail = when {
        masalaId != null -> listOf(masalaId)
        weak.isNotEmpty() -> weak.filter { it.startsWith("masala:") }.distinct()
        else -> data.graph.of("Masala").map { it.str("id") }.shuffled(kotlin.random.Random(seed))
    }.let { practicableMasail(data.graph, it) }
    val out = mutableListOf<Exercise>()
    for (m in masail) {
        val scope = ui.madhhab?.takeIf { s -> data.graph.table(m, s) != null } ?: data.graph.tables(m).firstOrNull()?.scope ?: continue
        val qawl = data.graph.qawlsOf(m).firstOrNull()?.str("id")
        // ⛔ حكمٌ واحدٌ بقيودٍ مختلفة (D-128): لا تمرينَ حكم — جوابُه واحدٌ أيّاً كانت «الواقعة»، وقد تكون
        //    «الواقعةُ» اختيارَ المذهب نفسَه (قاعدةُ القسمة)، فيُعلَّم المتعلّمُ اتفاقاً لا يحمله النصّ
        val hukmOk = hukmExerciseAllowed(data.graph, m)
        val candidates = listOfNotNull(
            gen.hukmOnMatn(m, scope).takeIf { hukmOk }, gen.facts(m, scope), gen.attribution(m),
            qawl?.let { gen.illa(it) }, gen.whatIf(m, scope),
            // ترتيب سلسلة الاستدلال إن كان للمسألة استدلال في الرسم (M6: قالب 6)
            data.graph.of("Istidlal").firstOrNull { i -> i.str("qawl_id") in data.graph.qawlsOf(m).map { it.str("id") } }
                ?.let { gen.istidlalOrder(it.str("id")) },
        ).filter { Capabilities.exerciseAllowed(plan, it.kind, 0) }
        out += candidates.take(if (masalaId != null) 5 else 1)
        if (out.size >= 5) break
    }
    return out.take(5)
}

@Composable
fun LabHome(data: Loaded, ui: UiState, go: (Screen) -> Unit) {
    val done = ui.prefs.doneToday(today())
    val plan = ui.plan
    Column(Modifier.padding(Spacing.l), verticalArrangement = androidx.compose.foundation.layout.Arrangement.spacedBy(Spacing.s)) {
        Title(stringResource(R.string.tab_lab))
        if (!Capabilities.allows(plan, Feature.UNLIMITED_EXERCISES)) {
            Text(stringResource(R.string.daily_quota, done, Capabilities.FREE_DAILY_EXERCISES))
        }
        Button({ go(Screen.Lab(null)) }, Modifier.fillMaxWidth()) { Text(stringResource(R.string.start_session)) }
        val targetedOk = Capabilities.allows(plan, Feature.TARGETED_PRACTICE)
        OutlinedButton({ go(Screen.Lab(null, targeted = true)) }, Modifier.fillMaxWidth(), enabled = targetedOk) {
            Text(if (targetedOk) stringResource(R.string.practice_mistakes) else stringResource(R.string.practice_mistakes) + " — " + stringResource(R.string.pro_only))
        }
        // مختبر المواريث: حزمة التطوير وحدها حتى M5.3 (D-027)
        if (data.manifest.dev) OutlinedButton({ go(Screen.Faraid) }, Modifier.fillMaxWidth()) { Text(stringResource(R.string.faraid_title)) }
    }
}

@Composable
fun LabScreen(
    data: Loaded, ui: UiState, masalaId: String?, targeted: Boolean,
    go: (Screen) -> Unit, back: () -> Unit,
    // ⚠️ **بذرةُ الجلسة ظاهرةٌ عمداً** (MC.6): كانت `System.nanoTime()` وحدَها، فكانت لقطةُ
    // المختبر **تتقلّب بين شوطٍ وشوط** فتُسقط الفحصَ بلا تغييرِ شيء — وحارسٌ يكذب مرّةً
    // يُهمَل دائماً. والقيمةُ الافتراضيّةُ هي سلوكُ التطبيق نفسُه بلا تغيير، والاختبارُ يثبّتها.
    seed: Int = (System.nanoTime() % 100_000).toInt(),
) {
    val session = remember(seed) { buildSession(data, ui, masalaId, targeted, seed) }
    var index by remember { mutableStateOf(0) }
    var grade by remember { mutableStateOf<Grade?>(null) }
    val picked = remember { mutableStateListOf<String>() }
    val grader = remember { Grader(data.graph, data.ev) }
    Column(Modifier.padding(Spacing.l).verticalScroll(rememberScrollState())) {
        TextButton(back) { Text(stringResource(R.string.back)) }
        val ex = session.getOrNull(index)
        val allowed = Capabilities.exerciseAllowed(ui.plan, ex?.kind ?: Kind.HUKM_ON_MATN, ui.prefs.doneToday(today()))
        when {
            ex == null -> {
                Text(stringResource(if (session.isEmpty()) R.string.no_exercises else R.string.session_done))
                return@Column
            }
            !allowed && grade == null -> {
                Text(stringResource(R.string.quota_reached))
                return@Column
            }
        }
        ex!!
        // التقدّمُ شريطٌ رفيع بدل «1/5»: يُرى بلمحةٍ ولا يُقرأ
        LinearProgressIndicator(progress = { (index + 1f) / session.size }, modifier = Modifier.fillMaxWidth().padding(bottom = Spacing.s))
        Text(codeText("kind", ex.kind.code), style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.outline)
        Text(prompt(data, ui, ex), style = MaterialTheme.typography.titleMedium, modifier = Modifier.padding(vertical = Spacing.s))
        if (ex.facts.isNotEmpty()) {
            ex.facts.forEach { (v, value) -> Text("• ${data.texts.label(v, ui.lang)}: ${valueText(value)}") }
        }
        Spacer(Modifier.height(Spacing.s))
        // الترتيب: النقرة تُلحق العنصر بموضعه التالي، وتظهر رتبته؛ وغيره اختيار
        val ordering = ex.correct is Answer.Order
        Chips(ex.options.map { it.ref }, { it in picked }, { ref ->
            val label = optionLabel(data, ui, ref, ex.masalaId)
            if (ordering && ref in picked) "${picked.indexOf(ref) + 1}. $label" else label
        }) { ref ->
            if (grade != null) return@Chips
            when {
                ordering -> if (ref in picked) picked.remove(ref) else picked.add(ref)
                ex.multi -> if (ref in picked) picked.remove(ref) else picked.add(ref)
                else -> { picked.clear(); picked.add(ref) }
            }
        }
        Spacer(Modifier.height(Spacing.m))
        val g = grade
        if (g == null) {
            Button({
                val given = if (ordering) Answer.Order(picked.toList()) else Answer.Choice(picked.toSet())
                val result = grader.grade(ex, given)
                grade = result
                val states = ui.prefs.learner()
                states[ex.skill] = LearnerModel.update(states[ex.skill] ?: LearnerState(ex.skill), result, today())
                ui.prefs.saveLearner(states)
                ui.prefs.countExercise(today())
            }, Modifier.fillMaxWidth(), enabled = picked.isNotEmpty()) { Text(stringResource(R.string.check)) }
        } else {
            Text(stringResource(if (g.correct) R.string.correct else R.string.incorrect), style = MaterialTheme.typography.titleMedium)
            if (!g.correct) {
                val right = when (val c = ex.correct) {
                    is Answer.Choice -> c.refs.map { optionLabel(data, ui, it, ex.masalaId) }.joinToString(" · ")
                    is Answer.Order -> c.refs.mapIndexed { i, r -> "${i + 1}. " + optionLabel(data, ui, r, ex.masalaId) }.joinToString(" · ")
                    // ⛔ لا رمزَ خطوةٍ خاماً (INV-11): نصُّها بمفتاحها إن وُجد، وإلا رقمُها
                    // (مسارٌ لا تبلغه الجلسةُ اليوم: `buildSession` لا يولّد STEPWISE)
                    is Answer.Steps -> c.steps.mapIndexed { i, st -> stepText(st.code, i + 1) }.joinToString(" · ")
                }
                Text(stringResource(R.string.right_answer, right))
                g.errors.forEach { Text("• " + codeText("err", it.removePrefix("err:"))) }
            }
            ex.masalaId?.let { m -> TextButton({ go(Screen.Masala(m)) }) { Text(stringResource(R.string.open_masala)) } } // M6.5
            Button({ index++; grade = null; picked.clear() }, Modifier.fillMaxWidth()) { Text(stringResource(R.string.next)) }
        }
    }
}

@Composable
private fun valueText(v: Any?): String = when (v) {
    true -> stringResource(R.string.yes)
    false -> stringResource(R.string.no)
    null -> "—"
    else -> v.toString()
}

@Composable
fun prompt(data: Loaded, ui: UiState, ex: Exercise): String {
    val t = data.texts
    val scope = ex.scope?.let { scopeName(data, ui, ex.masalaId, it) } ?: ""
    return when (ex.kind) {
        Kind.FACTS -> stringResource(R.string.q_facts, scope)
        Kind.SHART_MANI_SABAB -> stringResource(R.string.q_role, t.label(ex.focus["variable"] as String, ui.lang))
        Kind.HUKM_ON_MATN -> stringResource(R.string.q_hukm, scope)
        Kind.ILLA -> stringResource(R.string.q_illa, scope)
        Kind.WHAT_IF -> stringResource(R.string.q_what_if, t.label(ex.focus["variable"] as String, ui.lang), valueText(ex.focus["to"]), scope)
        Kind.ISTIDLAL_ORDER -> stringResource(R.string.q_order)
        Kind.SABAB_TYPE -> stringResource(R.string.q_sabab)
        Kind.ATTRIBUTION -> stringResource(R.string.q_attribution, t.hukm(ex.focus["hukm"] as String, ui.lang))
        Kind.QAIDA_APPLY -> stringResource(R.string.q_qaida, t.label(ex.focus["qaida"] as String, ui.lang))
        Kind.USUL_TAGGING -> stringResource(R.string.q_usul)
        Kind.STEPWISE -> stringResource(R.string.q_steps)
    } + (ex.masalaId?.let { "\n(" + bidi(t.label(it, ui.lang)) + ")" } ?: "")
}

@Composable
fun optionLabel(data: Loaded, ui: UiState, ref: String, masalaId: String? = null): String = when {
    ref.all { it.isUpperCase() || it == '_' } -> data.texts.hukm(ref, ui.lang)
    ref in MADHHABS -> data.texts.madhhab(ref, ui.lang)
    ref == OTHER_SCOPE -> scopeName(data, ui, masalaId, ref)
    ref in listOf("shart", "mani", "sabab") -> codeText("role", ref)
    ref in ExerciseGen.SABAB_TYPES -> codeText("sabab", ref)
    ref in ExerciseGen.USUL_TAGS -> codeText("usul", ref)
    // اسمُ القائل كما في مصدره معزولُ الاتجاه: لا تنقلب أقواسُه «(في أحد قوليه)» في الواجهة الأخرى
    ref.startsWith("qawl:") -> bidi(data.texts.label(ref, ui.lang))
    else -> data.texts.label(ref, ui.lang)
}

/** النطاقُ غيرُ المذهبيّ في الحزمة («other»: إجماعٌ أو صحابيٌّ أو قائلٌ مسمّى) — لا يُعرض رمزُه خاماً (INV-11). */
const val OTHER_SCOPE = "other"

/**
 * اسمُ نطاق السؤال: المذهبُ باسمه، وغيرُه بأسماء قائليه في المسألة كما سمّاهم الكتاب
 * («إجماع علماء المسلمين»، «ابن مسعود»)؛ ولا يبلغ المستخدمَ رمزٌ خام.
 */
@Composable
fun scopeName(data: Loaded, ui: UiState, masalaId: String?, scope: String): String {
    if (scope in MADHHABS) return data.texts.madhhab(scope, ui.lang)
    val holders = masalaId?.let { m -> data.graph.qawlsOf(m).filter { it.str("madhhab") == scope } }.orEmpty()
        .map { bidi(data.texts.label(it.str("id"), ui.lang)) }.distinct()
    return holders.takeIf { it.isNotEmpty() }?.joinToString(" · ") ?: stringResource(R.string.scope_other)
}

/** نصُّ خطوةٍ برمزها (`faraid:taqdir` ← `faraid_taqdir`) إن كان له مفتاح، وإلا «الخطوة n». */
@Composable
private fun stepText(code: String, n: Int): String {
    val ctx = androidx.compose.ui.platform.LocalContext.current
    val id = ctx.resources.getIdentifier(code.replace(':', '_'), "string", ctx.packageName)
    return if (id != 0) ctx.getString(id) else stringResource(R.string.step_n, n)
}
