package app.fiqhlab

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import app.fiqhlab.engine.Grade
import app.fiqhlab.engine.LearnerModel
import app.fiqhlab.engine.LearnerState
import app.fiqhlab.packs.faraid.Estate
import app.fiqhlab.packs.faraid.Explained
import app.fiqhlab.packs.faraid.FaraidDiagnosis
import app.fiqhlab.packs.faraid.FaraidDrill
import app.fiqhlab.packs.faraid.FaraidExplain
import app.fiqhlab.packs.faraid.FaraidSkills
import app.fiqhlab.packs.faraid.Faraid
import app.fiqhlab.packs.faraid.Fraction
import app.fiqhlab.packs.faraid.Heir
import app.fiqhlab.packs.faraid.HeirGroup
import app.fiqhlab.packs.faraid.heirsByGroup
import app.fiqhlab.packs.faraid.Haml
import app.fiqhlab.packs.faraid.Jiha
import app.fiqhlab.packs.faraid.KhunthaMushkil
import app.fiqhlab.packs.faraid.Madhhab
import app.fiqhlab.packs.faraid.Mafqud
import app.fiqhlab.packs.faraid.Majhul
import app.fiqhlab.packs.faraid.Taqdir

/**
 * مختبر المواريث (M6 فوق M5.2/M5.5/M5.6): حاسبةٌ تشرح خطواتها، وتمرينٌ يشخّص الخطأ بسببه.
 * والحمل والمفقود والخنثى (M5.1 بالتقدير) يُحسبون بمنتقٍ للجهة يظهر حين يُدخَل أحدهم، ويُمرَّن عليهم.
 * ⛔ يظهر في حزمة التطوير وحدها حتى M5.3 (D-027): لا عرض لحسابٍ بلا دعاوى R2 بمواضعها.
 * والمذهب من اختيار المستخدم؛ وبلا مذهب تُعلن مواضع الخلاف ولا تُحسم.
 */
fun madhhabOf(ui: UiState): Madhhab? = ui.madhhab?.let { m -> Madhhab.entries.firstOrNull { it.name.equals(m, true) } }

/** نص مفتاحٍ ديناميكي بوسائطه، والوسيط الذي هو مفتاح (أو مفاتيح بفاصلة) يُترجم أولاً. */
@Composable
fun keyText(key: String, args: List<String> = emptyList()): String {
    val ctx = LocalContext.current
    fun one(k: String): String {
        val id = ctx.resources.getIdentifier(k, "string", ctx.packageName)
        return if (id != 0) ctx.getString(id) else k
    }
    val resolved = args.map { a ->
        if (a.startsWith("faraid_") || a.startsWith("madhhab_")) a.split(',').joinToString("، ") { one(it) } else a
    }
    val id = ctx.resources.getIdentifier(key, "string", ctx.packageName)
    return if (id != 0) ctx.getString(id, *resolved.toTypedArray()) else key
}

private fun heirKey(h: Heir) = "faraid_heir_${h.name.lowercase()}"

/** «1/6» أو «0» ← كسر؛ وما لا يُقرأ ⇒ null (لا يُخمَّن). */
fun parseFraction(s: String): Fraction? {
    val t = s.trim().replace('٫', '/').map { c -> if (c in '٠'..'٩') '0' + (c - '٠') else c }.joinToString("")
    if (t.isEmpty()) return Fraction.ZERO
    val parts = t.split('/')
    return runCatching {
        if (parts.size == 1) Fraction(parts[0].toLong()) else Fraction(parts[0].toLong(), parts[1].toLong())
    }.getOrNull()
}

@Composable
fun FaraidScreen(ui: UiState, back: () -> Unit) {
    var drill by remember { mutableStateOf(false) }
    Column(Modifier.padding(Spacing.l).verticalScroll(rememberScrollState())) {
        TextButton(back) { Text(stringResource(R.string.back)) }
        Title(stringResource(R.string.faraid_title))
        Text(stringResource(R.string.faraid_dev_only), style = MaterialTheme.typography.labelMedium,
            color = MaterialTheme.colorScheme.error)
        Row(horizontalArrangement = Arrangement.spacedBy(Spacing.s)) {
            if (drill) OutlinedButton({ drill = false }) { Text(stringResource(R.string.faraid_calc)) }
            else Button({}) { Text(stringResource(R.string.faraid_calc)) }
            if (drill) Button({}) { Text(stringResource(R.string.faraid_drill)) }
            else OutlinedButton({ drill = true }) { Text(stringResource(R.string.faraid_drill)) }
        }
        Text(stringResource(R.string.faraid_madhhab_line, madhhabOf(ui)?.let { keyText("madhhab_${it.name.lowercase()}") }
            ?: stringResource(R.string.no_madhhab)), style = MaterialTheme.typography.labelMedium)
        Spacer(Modifier.height(Spacing.s))
        if (drill) FaraidDrillPane(ui) else FaraidCalcPane(ui)
    }
}

@Composable
private fun HeirCounter(h: Heir, count: Int, onChange: (Int) -> Unit) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(keyText(heirKey(h)), Modifier.weight(1f))
        TextButton({ onChange((count - 1).coerceAtLeast(0)) }) { Text("−") }
        Text("$count", Modifier.width(Spacing.xl))
        TextButton({ onChange(count + 1) }) { Text("+") }
    }
}

/**
 * العدسة تُنقص التفصيل ولا تُخفي خلافاً (INV-12): الميسَّر يرى الأنصبة وموضع الخلاف، والطالب يرى
 * الحجب والفروض والأصل، والمتقدّم والمتخصص يريان كل خطوة، والمتخصص معها رمز قاعدتها.
 */
fun lensSteps(lens: String, steps: List<Explained>): List<Explained> = when (lens) {
    "simple" -> steps.filter { it.textKey in SIMPLE_KEYS || it.khilaf != null || it.textKey.startsWith("faraid_step_unsupported") }
    "student" -> steps.filter { !it.textKey.startsWith("faraid_step_taseeb_ikhwa") && it.textKey != "faraid_step_tashih" }
    else -> steps
}

/** ما يراه الميسَّر: الأنصبة، وفي التقدير ما يُعطاه كلٌّ الآن وما يوقف، ولماذا امتنع الحساب إن امتنع. */
private val SIMPLE_KEYS = setOf("faraid_step_sahm", "faraid_step_taqdir_yuta", "faraid_step_mawquf",
    "faraid_step_taqdir_haml_bila_madhhab", "faraid_step_taqdir_khuntha_raja", "faraid_step_taqdir_khuntha_tasawi")

/** رموز المجهول في أقسام الورثة: كلٌّ منها يُحسب بالتقدير (`Taqdir.solve`) بعد أن تُسمّى جهته. */
val MAJHUL_HEIRS = listOf(Heir.HAML, Heir.MAFQUD, Heir.KHUNTHA)

/** مَن يُختار مفقوداً: أشهرُ ما في كتب الفرائض، قائمةً قصيرة لا ستّةً وثلاثين صنفاً (INV-10). */
val MAFQUD_CHOICES = listOf(Heir.SON, Heir.DAUGHTER, Heir.SON_SON, Heir.HUSBAND, Heir.WIFE, Heir.FATHER,
    Heir.FULL_BROTHER, Heir.FULL_SISTER, Heir.PAT_BROTHER, Heir.MAT_SIBLING)

/**
 * المجهول المسمّى من التركة: رمزٌ واحدٌ من رموز المجهول بعددٍ واحد، بجهته المختارة؛ وإلا `null`
 * (فيُعلن الحلّالُ امتناعه بسببه كما كان).
 */
fun majhulOf(estate: Estate, jiha: Jiha, mafqud: Heir, raja: Boolean?): Majhul? {
    val m = estate.filterKeys { it in MAJHUL_HEIRS }.filterValues { it > 0 }
    if (m.size != 1 || m.values.single() != 1) return null
    return when (m.keys.single()) {
        Heir.KHUNTHA -> KhunthaMushkil(jiha, raja)
        Heir.HAML -> Haml(jiha)
        else -> Mafqud(mafqud)
    }
}

@Composable
private fun Steps(steps: List<Explained>, lens: String) {
    Text(stringResource(R.string.faraid_steps), style = MaterialTheme.typography.titleMedium, modifier = Modifier.padding(top = Spacing.m))
    lensSteps(lens, steps).forEachIndexed { i, x ->
        Text("${i + 1}. " + keyText(x.textKey, x.args), Modifier.padding(vertical = Spacing.xxs))
        // المتخصص يرى القاعدة برمزها؛ وإحالتها إلى موضعها تنتظر M5.3 (D-027)
        if (lens == "expert" && x.rule != null) {
            Text("   ${x.rule}", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.outline)
        }
    }
}

@Composable
private fun FaraidCalcPane(ui: UiState) {
    val counts = remember { mutableStateMapOf<Heir, Int>() }
    val estate: Estate = counts.filterValues { it > 0 }
    // منتقي الجهة (M6 فوق M5.1): لا يظهر إلا حين يُدخَل حملٌ أو مفقودٌ أو خنثى
    var jiha by remember { mutableStateOf(Jiha.WALAD) }
    var mafqud by remember { mutableStateOf(Heir.SON) }
    var raja by remember { mutableStateOf<Boolean?>(null) }
    val majhul = majhulOf(estate, jiha, mafqud, raja)
    val madhhab = madhhabOf(ui)
    // التركة المحالة تُرفض بسببها ولا تُحسب. والنتيجة والخطأ قيمةٌ واحدة يرجعها الحساب:
    // لا تُكتب حالةٌ داخل `remember` (فتتأخّر الرسالة إطاراً).
    val result = remember(estate.toMap(), ui.madhhab, majhul) {
        runCatching {
            Faraid.validate(estate)
            if (majhul != null) FaraidExplain.explainTaqdir(estate - MAJHUL_HEIRS.toSet(), majhul, madhhab)
            else FaraidExplain.explain(estate, madhhab)
        }
    }
    val steps = result.getOrDefault(emptyList())
    val error = result.exceptionOrNull()?.message
    // النتيجة أولاً ثم الورثة: لا يُبحث عنها تحت اثنين وعشرين صفّاً (INV-10)
    if (estate.isNotEmpty()) {
        estate.forEach { (h, n) -> Text("• ${bidi(keyText(heirKey(h)))} × $n") }
        when {
            majhul is Mafqud -> {
                Text(stringResource(R.string.faraid_taqdir_mafqud_who), style = MaterialTheme.typography.labelLarge)
                Chips(MAFQUD_CHOICES, { it == mafqud }, { keyText(heirKey(it)) }) { mafqud = it }
            }
            majhul != null -> {
                Text(stringResource(R.string.faraid_taqdir_jiha), style = MaterialTheme.typography.labelLarge)
                Chips(Jiha.entries, { it == jiha }, { keyText(FaraidExplain.jihaKey(it)) }) { jiha = it }
                // رجاءُ الاتضاح لا يغيّر الحساب إلا عند الحنابلة: فلا يُسأل عنه غيرُهم
                if (majhul is KhunthaMushkil && madhhab == Madhhab.HANBALI) {
                    Text(stringResource(R.string.faraid_taqdir_raja), style = MaterialTheme.typography.labelLarge)
                    Chips(listOf(true, false), { it == raja },
                        { stringResource(if (it) R.string.faraid_taqdir_raja_yes else R.string.faraid_taqdir_raja_no) }) { raja = it }
                }
            }
            estate.keys.any { it in MAJHUL_HEIRS } ->
                Text(stringResource(R.string.faraid_taqdir_one_only), style = MaterialTheme.typography.labelMedium)
        }
        if (error != null) Text(stringResource(R.string.faraid_invalid_estate, error), color = MaterialTheme.colorScheme.error)
        else Steps(steps, ui.lens)
        TextButton({ counts.clear() }) { Text(stringResource(R.string.faraid_clear)) }
    }
    Text(stringResource(R.string.faraid_pick_heirs), style = MaterialTheme.typography.titleMedium,
        modifier = Modifier.padding(top = Spacing.m))
    HeirSections(counts)
}

/**
 * الورثة أقساماً لا قائمةً واحدةً من ستّةٍ وثلاثين صنفاً (INV-10): الزوجان · الفروع · الأصول ·
 * الحواشي · ذوو الأرحام · الحالات الخاصّة. وذوو الأرحام **مطويّون افتراضاً** لأنهم لا يرثون إلا
 * حين لا صاحبَ فرضٍ ولا عصبة — ويُنشَرون بأنفسهم إن كان فيهم وارثٌ مُدخَل، فلا يُخفى ما في التركة.
 */
@Composable
fun HeirSections(counts: MutableMap<Heir, Int>, arhamOpen: Boolean = false) {
    var open by remember { mutableStateOf(arhamOpen) }
    heirsByGroup().forEach { (group, heirs) ->
        val foldable = group == HeirGroup.ARHAM
        val entered = heirs.any { (counts[it] ?: 0) > 0 }
        val shown = !foldable || open || entered
        Row(Modifier.fillMaxWidth().padding(top = Spacing.m), verticalAlignment = Alignment.CenterVertically) {
            Text(keyText("faraid_group_${group.name.lowercase()}"), Modifier.weight(1f),
                style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)
            // لا يُطوى قسمٌ فيه وارثٌ مُدخَل: الطيُّ يُخفي ما في التركة
            if (foldable && !entered) TextButton({ open = !open }) {
                Text(stringResource(if (open) R.string.faraid_group_hide else R.string.faraid_group_show) + " (${heirs.size})")
            }
        }
        HorizontalDivider()
        if (shown) heirs.forEach { h -> HeirCounter(h, counts[h] ?: 0) { counts[h] = it } }
    }
}

@Composable
private fun FaraidDrillPane(ui: UiState) {
    val madhhab = madhhabOf(ui)
    var seed by remember { mutableStateOf((System.nanoTime() % 100_000).toInt()) }
    // أضعف مهارات الباب أولاً («تمرّن على خطئك»)، وإلا مهارةٌ بحسب البذرة. والمجمّع مهاراتُ التركة
    // الواحدة ومعها مهاراتُ التقدير مجمّعاً منفصلاً (`FaraidDrill.pool`)
    val pool = FaraidDrill.pool(madhhab)
    val skill = remember(seed, madhhab) {
        val states = ui.prefs.learner()
        val weak = LearnerModel.weaknesses(states.values.filter { it.skill in pool }, 3).map { it.first }
        weak.firstOrNull { it in pool } ?: pool[Math.floorMod(seed, pool.size)]
    }
    // مسألة تقدير: ورثةٌ معلومون ومجهولٌ بجهته؛ وإلا تركةٌ واحدة بلا مجهول
    val taqdir = remember(seed, madhhab) { if (FaraidDrill.isTaqdir(skill)) FaraidDrill.taqdirProblem(skill, seed, madhhab) else null }
    val estate = remember(seed, madhhab) { if (FaraidDrill.isTaqdir(skill)) taqdir?.first else FaraidDrill.problem(skill, seed, madhhab) }
    val given = remember(seed) { mutableStateMapOf<Heir, String>() }
    var result by remember(seed) { mutableStateOf<List<String>?>(null) }
    if (estate == null) {
        Text(stringResource(R.string.no_exercises))
        return
    }
    val majhul = taqdir?.second
    Text(stringResource(R.string.faraid_drill_q), style = MaterialTheme.typography.titleMedium)
    estate.forEach { (h, n) -> Text("• ${bidi(keyText(heirKey(h)))} × $n") }
    // الخنثى برأسه يُسأل عن نصيبه؛ والحمل والمفقود لا يُعطيان شيئاً قبل البيان فلا يُسأل عنهما
    val asked = estate.keys.toList() + listOfNotNull(Heir.KHUNTHA.takeIf { majhul is KhunthaMushkil })
    if (majhul != null) {
        val (who, what) = when (majhul) {
            is KhunthaMushkil -> heirKey(Heir.KHUNTHA) to FaraidExplain.jihaKey(majhul.jiha)
            is Haml -> heirKey(Heir.HAML) to FaraidExplain.jihaKey(majhul.jiha)
            is Mafqud -> heirKey(Heir.MAFQUD) to heirKey(majhul.heir)
        }
        Text("• " + keyText("faraid_drill_majhul", listOf(who, what)))
        val raja = (majhul as? KhunthaMushkil)?.yurjaIttidah
        if (madhhab == Madhhab.HANBALI && raja != null) {
            Text("  " + stringResource(if (raja) R.string.faraid_taqdir_raja_yes else R.string.faraid_taqdir_raja_no))
        }
        Text(stringResource(R.string.faraid_drill_q_taqdir), style = MaterialTheme.typography.titleSmall)
    }
    Text(stringResource(if (majhul != null) R.string.faraid_answer_hint_taqdir else R.string.faraid_answer_hint),
        style = MaterialTheme.typography.labelMedium)
    asked.forEach { h ->
        OutlinedTextField(given[h] ?: "", { given[h] = it }, Modifier.fillMaxWidth().padding(vertical = Spacing.xxs),
            label = { Text(keyText(heirKey(h))) }, singleLine = true, enabled = result == null)
    }
    val parsed = asked.associateWith { parseFraction(given[it] ?: "") }
    val r = result
    if (r == null) {
        Button({
            val answer = parsed.mapValues { it.value!! }
            val errors: List<String>
            val skills: Set<String>
            if (majhul != null) {
                errors = FaraidDiagnosis.diagnoseTaqdir(estate, majhul, madhhab, answer)
                skills = FaraidSkills.ofTaqdir(Taqdir.solve(estate, majhul, madhhab))
            } else {
                errors = FaraidDiagnosis.diagnose(estate, madhhab, answer)
                skills = FaraidSkills.of(Faraid.solve(estate, madhhab))
            }
            result = errors
            val grade = Grade(errors.isEmpty(), if (errors.isEmpty()) 1.0 else 0.0, errors)
            val states = ui.prefs.learner()
            for (s in skills) states[s] = LearnerModel.update(states[s] ?: LearnerState(s), grade, today())
            ui.prefs.saveLearner(states)
            ui.prefs.countExercise(today())
        }, Modifier.fillMaxWidth(), enabled = parsed.values.all { it != null }) { Text(stringResource(R.string.check)) }
    } else {
        Text(stringResource(if (r.isEmpty()) R.string.correct else R.string.incorrect), style = MaterialTheme.typography.titleMedium)
        r.forEach { Text("• " + keyText(it.replace(':', '_'))) }
        if (r.isNotEmpty()) Steps(if (majhul != null) FaraidExplain.explainTaqdir(estate, majhul, madhhab)
            else FaraidExplain.explain(estate, madhhab), ui.lens)
        Button({ seed++ }, Modifier.fillMaxWidth()) { Text(stringResource(R.string.faraid_new_problem)) }
    }
}
