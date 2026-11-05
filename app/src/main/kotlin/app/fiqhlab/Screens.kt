package app.fiqhlab

import android.content.Intent
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.ui.Alignment
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.foundation.horizontalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.IntrinsicSize
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.ui.draw.clip
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Icon
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.dp
import androidx.compose.material3.FilterChip
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.key
import androidx.compose.runtime.DisposableEffect
import androidx.compose.ui.platform.testTag
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.stateDescription
import androidx.compose.ui.res.stringResource
import app.fiqhlab.engine.Capabilities
import app.fiqhlab.engine.ExerciseGen
import androidx.compose.runtime.rememberCoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import app.fiqhlab.engine.Entity
import app.fiqhlab.engine.ErrorReports
import app.fiqhlab.engine.Feature
import app.fiqhlab.engine.Graph
import app.fiqhlab.engine.Texts
import app.fiqhlab.engine.str
import app.fiqhlab.engine.strOrNull
import app.fiqhlab.engine.strs

val MADHHABS = listOf("hanafi", "maliki", "shafii", "hanbali", "zahiri")

/** لغات الواجهة المدعومة (L5) — يحرسها الاسترجاع فلا تُكتب لغةٌ بلا موارد. */
val LANGS = listOf("ar", "en")

/**
 * عزل اتجاه نصٍّ مضمَّن في جملةٍ بالاتجاه الآخر (M6.9): مقتطفٌ عربيّ داخل واجهةٍ إنجليزية —
 * أو حرفنةٌ لاتينية داخل جملةٍ عربية — يُحاط بـFSI/PDI فلا تنقلب علامات الترقيم ولا الأرقام.
 */
fun bidi(s: String): String = "\u2068" + s + "\u2069"

/**
 * \u0646\u0635\u064c\u0651 \u0639\u0631\u0628\u064a\u064c\u0651 \u0645\u0642\u062a\u0628\u0633\u064c \u00ab\u2026\u00bb \u0648\u0627\u0644\u0639\u0644\u0627\u0645\u062a\u0627\u0646 **\u062f\u0627\u062e\u0644** \u0627\u0644\u0639\u0632\u0644: \u0641\u064a\u0623\u062e\u0630\u0627\u0646 \u0627\u062a\u062c\u0627\u0647\u064e \u0627\u0644\u0646\u0635\u0651 \u0627\u0644\u0639\u0631\u0628\u064a\u0651 \u0641\u064a \u0643\u0644\u0651 \u0648\u0627\u062c\u0647\u0629.
 * \u0643\u0627\u0646\u062a\u0627 \u062e\u0627\u0631\u062c\u0647\u060c \u0641\u0627\u0646\u0642\u0644\u0628\u062a\u0627 \u0641\u064a \u0627\u0644\u0648\u0627\u062c\u0647\u0629 \u0627\u0644\u0625\u0646\u062c\u0644\u064a\u0632\u064a\u0629 (\u0627\u0644\u0641\u0627\u062a\u062d\u0629\u064f \u0639\u0646\u062f \u0622\u062e\u0631 \u0643\u0644\u0645\u0629\u060c \u0648\u0627\u0644\u062e\u0627\u062a\u0645\u0629\u064f \u0639\u0646\u062f \u0623\u0648\u0651\u0644\u0647\u0627).
 */
fun quoted(s: String): String = bidi("\u00ab$s\u00bb")

/**
 * \u0645\u0641\u062a\u0627\u062d\u064f \u0627\u0644\u0645\u0647\u0627\u0631\u0629 `skill:<\u0646\u0648\u0639>@<\u0645\u0633\u0623\u0644\u0629>` \u064a\u064f\u0641\u0643\u0651 \u0625\u0644\u0649 (\u0627\u0644\u0646\u0648\u0639\u060c \u0645\u0639\u0631\u0651\u0641 \u0627\u0644\u0645\u0633\u0623\u0644\u0629).
 * \u0648\u0645\u0627 \u0644\u0645 \u064a\u0643\u0646 \u0639\u0644\u0649 \u0647\u0630\u0647 \u0627\u0644\u0635\u0648\u0631\u0629 \u0631\u064f\u062f\u0651 \u0643\u0645\u0627 \u0647\u0648 \u0641\u064a \u0645\u0648\u0636\u0639 \u0627\u0644\u0645\u0633\u0623\u0644\u0629\u060c \u0641\u0644\u0627 \u064a\u064f\u0639\u0631\u0636 \u0646\u0635\u0641\u064f \u0645\u0641\u062a\u0627\u062d\u064d \u0645\u0628\u062a\u0648\u0631\u0627\u064b.
 */
fun skillParts(key: String): Pair<String, String> {
    val at = key.indexOf('@')
    if (!key.startsWith("skill:") || at < 0) return "" to key
    return key.substring("skill:".length, at) to key.substring(at + 1)
}

/**
 * \u0645\u0648\u0636\u0639\u064f \u0627\u0644\u0645\u0642\u062a\u0637\u0641: \u00ab\u0645\u062c\u0644\u064e\u0651\u062f/\u0635\u0641\u062d\u0629\u00bb\u060c \u0648\u0628\u0644\u0627 \u0645\u062c\u0644\u064e\u0651\u062f\u064d \u0641\u0627\u0644\u0635\u0641\u062d\u0629\u064f \u0648\u062d\u062f\u0647\u0627.
 * (\u200f\u0643\u0627\u0646 \u064a\u064f\u0639\u0631\u0636 \u00ab0/61\u00bb \u0644\u0645\u0635\u062f\u0631\u064d \u0628\u0644\u0627 \u0645\u062c\u0644\u064e\u0651\u062f \u2014 \u0631\u0642\u0645\u064c \u0644\u0627 \u0645\u0639\u0646\u0649 \u0644\u0647 \u064a\u0648\u0647\u0645 \u0627\u0644\u0642\u0627\u0631\u0626\u064e \u0628\u0645\u062c\u0644\u064e\u0651\u062f\u064d \u0623\u0648\u0644.)
 * \u0648\u0627\u0644\u0631\u0642\u0645\u064f \u0627\u0644\u0639\u0634\u0631\u064a\u064f\u0651 \u064a\u064f\u0642\u0635\u0651: \u0635\u0641\u062d\u0629\u064c \u00ab61.0\u00bb \u0644\u064a\u0633\u062a \u0635\u0641\u062d\u0629\u064b \u0641\u064a \u0643\u062a\u0627\u0628.
 */
/**
 * مسارُ الموضع للعرض وحده: «كتاب > باب». ⛔ لا يُمسّ `path` المحفوظ في الحزمة ولا معرّفاتُ المواضع.
 *
 * عناوينُ المتن في الطبعة تُطبع «(مسئلة) قال (والجدة ترث…)»، والعنوانُ المقروء يحمل أقواسَها مقلوبةً أو مبتورة:
 * «مسئلة ) ( والوارث ثلاثة…» (لقطة المسألة 02-masala، 2026-10-23). فالقوسُ اليتيم (إغلاقٌ بلا فتحٍ قبله، أو فتحٌ
 * بلا إغلاقٍ بعده) يصير فاصلاً «: » بين ما حوله، وتُنزع حولَه النقطُ والفواصل؛ والمتطابقُ يبقى، والعنوانُ المحاطُ
 * كلُّه بقوسين أو بزخرفة «٭» يُجرَّد منهما. فيصير «مسئلة: والوارث ثلاثة ذوو فرض وعصبات وذوو رحم».
 */
fun displayPath(path: List<String>): String = path.map(::displaySegment).filter { it.isNotEmpty() }.joinToString(" > ")

fun displaySegment(segment: String): String {
    var s = segment.trim('٭', '*', ' ')
    val open = ArrayDeque<Int>()
    val orphan = mutableSetOf<Int>()
    s.forEachIndexed { i, ch ->
        if (ch == '(') open.addLast(i)
        else if (ch == ')') { if (open.isEmpty()) orphan += i else open.removeLast() }
    }
    orphan += open
    if (orphan.isEmpty()) {
        while (s.length >= 2 && s.first() == '(' && closingOf(s) == s.length - 1) s = s.substring(1, s.length - 1).trim()
        return s.trim()
    }
    val pieces = mutableListOf(StringBuilder())
    s.forEachIndexed { i, ch -> if (i in orphan) pieces += StringBuilder() else pieces.last().append(ch) }
    return pieces.map { it.toString().trim(' ', '.', ':', '،', '؛') }.filter { it.isNotEmpty() }.joinToString(": ")
}

/** موضعُ القوس المغلق لأوّل قوسٍ في النصّ، أو -1. */
private fun closingOf(s: String): Int {
    var depth = 0
    s.forEachIndexed { i, ch ->
        if (ch == '(') depth++ else if (ch == ')') depth--
        if (depth == 0) return i
    }
    return -1
}

fun locusRef(vol: Any?, page: Any?): String {
    fun num(x: Any?): String? = when (x) {
        null -> null
        is Number -> if (x.toDouble() == x.toLong().toDouble()) x.toLong().toString() else x.toString()
        else -> x.toString().takeIf { it.isNotBlank() }
    }
    val v = num(vol)?.takeIf { it != "0" }
    val p = num(page)
    return listOfNotNull(v, p).joinToString("/")
}

/**
 * دعاوى سبب الخلاف **المتحقَّقة** وحدها — مرآةُ حارس الإصدار `unverified_sabab` في المصنع (D-094):
 * نشطةٌ، ووافق عليها محقّقٌ (`verifier.agree`)، ولها موضعٌ قائم. وسببٌ لا دعوى له بهذه الصفة
 * **لا يُعرض أصلاً** — ولو في حزمة التطوير، فنوعُ السبب بلا شاهدٍ دعوى بلا بيّنة.
 */
fun verifiedSababClaims(g: Graph, sabab: Entity): List<Entity> =
    sabab.strs("claims").mapNotNull { g[it] }.filter { c ->
        c.strOrNull("status") == "active" &&
            (c["verifier"] as? Map<*, *>)?.get("agree") == true &&
            c.strs("locus_ids").any { g[it] != null }
    }

/**
 * MH (D-175): أدلّةُ القول **المتحقَّقة** وحدها: كلُّ `Istidlal` للقول له دعوى `dalil` نشطةٌ وافق عليها
 * محقّقٌ ولها موضعٌ قائم — مرآةُ شرط السبب أعلاه؛ يعيد (الاستدلال، موضعَ الدعوى الأوّل) بترتيب المعرّف.
 */
fun citedAdilla(g: Graph, qawlId: String): List<Pair<Entity, Entity>> =
    g.of("Istidlal").filter { it.strOrNull("qawl_id") == qawlId }.sortedBy { it.str("id") }.mapNotNull { i ->
        val proof = i.strs("claims").mapNotNull { g[it] }.firstOrNull { c ->
            c.strOrNull("status") == "active" && (c["verifier"] as? Map<*, *>)?.get("agree") == true &&
                c.strs("locus_ids").any { g[it] != null }
        } ?: return@mapNotNull null
        proof.strs("locus_ids").firstNotNullOfOrNull { g[it] }?.let { i to it }
    }

/**
 * MT (D-135): اختياراتُ العلماء **المتحقَّقة** لمسألة: كلُّ `Ikhtiyar` لها دعوى `ikhtiyar` نشطةٌ وافق عليها
 * محقّقٌ ولها موضعٌ قائم؛ مرتّبةً بسنة وفاة العالِم ثم معرّفه (قاعدة العرض في `muasirun.json`: بلا انتقاءٍ ولا ترجيح).
 */
fun verifiedIkhtiyarat(g: Graph, masalaId: String): List<Pair<Entity, Entity>> =
    g.of("Ikhtiyar").filter { it.strOrNull("masala_id") == masalaId }.mapNotNull { ik ->
        val c = g[ik.strOrNull("claim_id") ?: return@mapNotNull null] ?: return@mapNotNull null
        val ok = c.strOrNull("status") == "active" && (c["verifier"] as? Map<*, *>)?.get("agree") == true &&
            c.strs("locus_ids").any { g[it] != null }
        if (ok) ik to c else null
    }.sortedWith(compareBy({ (g[it.first.str("alim_id")]?.get("death_ah") as? Number)?.toInt() ?: Int.MAX_VALUE },
                           { it.first.str("id") }))

/**
 * M5.9: «مسائل تشارك سببَ الخلاف» — مسائلُ أخرى لها سببٌ **من النوع نفسه**، وكلاهما متحقَّق
 * (‏`verifiedSababClaims`): فلا يُبنى تنقّلٌ على سببٍ لا يُعرض. مرتّبةٌ بالمعرّف لثبات العرض.
 */
fun sababPeers(g: Graph, sabab: Entity): List<String> {
    val type = sabab.strOrNull("type") ?: return emptyList()
    val self = sabab.strOrNull("masala_id")
    return g.of("Sabab").filter {
        it.strOrNull("type") == type && it.strOrNull("masala_id") != self && verifiedSababClaims(g, it).isNotEmpty()
    }.mapNotNull { it.strOrNull("masala_id") }.distinct().sorted()
}

/**
 * أأُسقط من المسألة قولٌ لم يُصَغ بحكمٍ واحد؟ (وسمُ `unformulated:` في `tags`، يكتبه `recast drop`)
 * ⛔ فما بقي فيها ليس حصراً للأقوال: لا يُقال «الأقوال المدخلة كلها» ولا يُولَّد تمرينٌ جوابه اتفاق (INV-12).
 */
fun isUnformulated(m: Entity?): Boolean = m?.strs("tags").orEmpty().any { it.startsWith("unformulated:") }

/** قيدُ القول كما في الرسم (خريطةُ JSON) — للمقارنة البنيويّة لا للعرض. */
@Suppress("UNCHECKED_CAST")
private fun rawCondition(q: Entity): Any? = (q["ruling"] as? Map<String, Any?>)?.get("conditions")

/**
 * أتتّفق الأقوالُ المدخلة **حكماً وقيداً**؟ وحدها تُقال «الأقوال المدخلة كلها: …» (D-128 · INV-12).
 * ⛔ حكمٌ واحدٌ بقيودٍ مختلفة ليس اتفاقاً: قد يكون الفرقُ في القيد هو الخلافَ نفسَه (قاعدةُ القسمة
 * تفاضلٌ عند قائلٍ وتسويةٌ عند آخر، كلاهما «جائز») — فيُعرض كلُّ قولٍ منسوباً بقيده.
 */
fun agreesInHukmAndCondition(qawls: List<Entity>): Boolean =
    // ⛔ بالمفتاح المركّب (الرمز والقيمة، P-012): «واجب: نصيب أربعة» و«واجب: نصيب ذكر» ليسا اتفاقاً
    qawls.isNotEmpty() && qawls.map { ExerciseGen.rulingKey(it) }.distinct().size == 1 &&
        qawls.map { rawCondition(it) }.distinct().size == 1

/** حكمٌ واحدٌ وقيودٌ مختلفة: لا تمرينَ «حكمٍ على واقعة» فيها — جوابُه واحدٌ أيّاً كانت «الواقعة» (D-128). */
fun sameHukmSplitCondition(qawls: List<Entity>): Boolean =
    qawls.size > 1 && qawls.map { ExerciseGen.rulingKey(it) }.distinct().size == 1 && !agreesInHukmAndCondition(qawls)

/**
 * مجموعاتُ سطرِ الخلاف في الخلاصة (أمر المالك: التبسيط): الأقوالُ مجموعةً بحسب الحكم، فيُقال
 * «حرام عند الحنفية والحنابلة · جائز عند الظاهرية» بدل سردها واحداً واحداً.
 * ⛔ لا ترتيبَ قيميّ (INV-12): المجموعاتُ وأسماؤها بترتيب أوّل ظهورٍ في المسألة، فلا يوحي السبقُ بالأرجح.
 * ⛔ لا تُستعمل إلا في فرع الخلاف (حكمان فأكثر) المصدَّر بـ«في المسألة خلاف»، فلا يُدّعى فيه اتفاق؛
 *    وشبكةُ D-128 في ترتيب فروع `when`: حكمٌ واحدٌ بقيودٍ مختلفة لا يبلغ هذا التجميع أصلاً، بل يُعرض
 *    كلُّ قولٍ منسوباً بقيده. والقيودُ هنا في ملاحظة «ولكلّ قول شروطه» وبطاقات الأقوال.
 */
fun khilafGroups(qawls: List<Entity>): List<List<Entity>> =
    qawls.groupBy { ExerciseGen.rulingKey(it) }.values.toList()   // الرمزُ والقيمة معاً (P-012)

/** عطفُ الأسماء بقالبَي اللغة: `more` لما قبل الأخير و`last` للأخير («أ وب وج» / «A, B and C»). */
fun joinNames(names: List<String>, more: String, last: String): String =
    names.drop(1).foldIndexed(names.firstOrNull().orEmpty()) { i, acc, n ->
        (if (i == names.size - 2) last else more).format(acc, n)
    }

/** ما يُعرض من الشروح: ما كتبه إنسانٌ، أو ما كتبته الآلة ثم اجتاز التحكيمَ الأعمى (D-120). */
private val SHOWN_EXPLAIN = setOf("human", "machine+verified")

/**
 * نصُّ الشرح بمفتاحه **بلغة العرض نفسها** (D-120 · INV-12). ⛔ لا رجوعَ إلى العربية ولا إلى مستوًى
 * آخر كما يفعل `Texts.text`: الشرحُ جملٌ مربوطةٌ بدعاواها في لغتها، وبديلُه بلغةٍ أخرى زيادةٌ لم
 * تُطابَق في هذه اللغة. ولا يُعرض شرحٌ آليٌّ لم يُتحقَّق منه ولو حملته حزمةُ التطوير.
 */
fun explanation(g: Graph, key: String?, lang: String): Entity? {
    if (key.isNullOrBlank()) return null
    return g.of("Text").firstOrNull {
        it.strOrNull("key") == key && it.strOrNull("lang") == lang &&
            it.strOrNull("provenance") in SHOWN_EXPLAIN && !it.strOrNull("body").isNullOrBlank()
    }
}

/** نص واجهة بمعرّف ديناميكي (رموز L0 ← موارد L5)، ويرجع إلى الرمز إن غاب. */
@Composable
fun codeText(prefix: String, code: String): String {
    val ctx = LocalContext.current
    val id = LocalResources.current.getIdentifier("${prefix}_$code", "string", ctx.packageName)
    return if (id != 0) stringResource(id) else code
}

@Composable
fun Title(text: String) = Text(text, style = MaterialTheme.typography.titleLarge)   // الثخانةُ من السلّم (FiqhType)

@Composable
fun Section(text: String) = RubricHeading(text)

@Composable
fun DevBanner() = Text(
    stringResource(R.string.dev_banner),
    Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.errorContainer).padding(Spacing.s),
    color = MaterialTheme.colorScheme.onErrorContainer, style = MaterialTheme.typography.labelMedium,
)

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun <T> Chips(options: List<T>, selected: (T) -> Boolean, label: @Composable (T) -> String, onPick: (T) -> Unit) {
    FlowRow(horizontalArrangement = Arrangement.spacedBy(Spacing.s)) {
        options.forEach { o -> FilterChip(selected = selected(o), onClick = { onPick(o) }, label = { Text(label(o)) }) }
    }
}

// ── البدء (M6.10): افتراضاتٌ ذكيّة وزرُّ «ابدأ» واحدٌ ظاهر؛ والاختياراتُ باقيةٌ في مكانها تحته ──
// اللغةُ من الجهاز (Prefs.lang)، والعدسةُ «طالب»، والمذهبُ «بلا تحديد» — فيكفي نقرةٌ واحدة للبدء،
// ومن شاء غيّرها هنا أو من الإعدادات. لا خطوةَ حُذفت: الخطواتُ نفسُها صارت اختياريّة.
@Composable
fun Onboarding(data: Loaded, ui: UiState) {
    Column(Modifier.padding(Spacing.screen).verticalScroll(rememberScrollState())) {
        // رأسُ الترحيب على نمط «حول» في التطبيقين: الشعارُ ثم الاسمُ كبيراً بلون الهويّة ثم السطرُ التعريفيّ
        Spacer(Modifier.height(Spacing.l))
        androidx.compose.foundation.Image(painterResource(R.drawable.lubab_logo), contentDescription = null,
            Modifier.size(72.dp).clip(Radius.l).background(Brand.colors.logo))  // أرضُ الشعار (D-292)
        Text(stringResource(R.string.app_name), Modifier.padding(top = Spacing.s), style = MaterialTheme.typography.headlineMedium,
            color = MaterialTheme.colorScheme.primary)
        Text(stringResource(R.string.tagline), style = MaterialTheme.typography.bodyLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
        GroupTitle(stringResource(R.string.pick_language))
        Chips(LANGS, { it == ui.lang }, { codeText("lang", it) }) { ui.lang = it; ui.prefs.lang = it }
        Spacer(Modifier.height(Spacing.l))
        Button({ ui.prefs.lang = ui.lang; ui.prefs.onboarded = true; ui.onboarded = true }, Modifier.fillMaxWidth()) {
            Text(stringResource(R.string.start))
        }
        Text(stringResource(R.string.not_fatwa), style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = Spacing.s))
        Text(stringResource(R.string.onboarding_later), style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.outline, modifier = Modifier.padding(top = Spacing.l))
        GroupTitle(stringResource(R.string.pick_lens))
        LensPicker(ui)
        GroupTitle(stringResource(R.string.pick_madhhab))
        MadhhabPicker(data, ui)
        Spacer(Modifier.height(Spacing.xl))
    }
}

@Composable
fun LensPicker(ui: UiState) {
    Capabilities.LENSES.forEach { lens ->
        // العدسة المدفوعة تُعرض بوسمها ولا تُختار: لا تُخفى (INV-12) ولا تُفتح مجاناً
        val allowed = ui.canUse(lens)
        val pick = { if (allowed) { ui.lens = lens; ui.prefs.lens = lens } }
        Row(Modifier.fillMaxWidth().clickable(enabled = allowed) { pick() }.padding(vertical = Spacing.xs)) {
            FilterChip(selected = ui.lens == lens, enabled = allowed, onClick = { pick() },
                label = { Text(codeText("lens", lens) + if (allowed) "" else " — " + stringResource(R.string.pro_only)) })
            Text(codeText("lens_desc", lens), Modifier.padding(start = Spacing.s, top = Spacing.s).weight(1f), style = MaterialTheme.typography.bodySmall)
        }
    }
}

@Composable
fun MadhhabPicker(data: Loaded, ui: UiState) {
    Chips(listOf<String?>(null) + MADHHABS, { it == ui.madhhab },
        { m -> if (m == null) stringResource(R.string.no_madhhab) else data.texts.madhhab(m, ui.lang) }) {
        ui.madhhab = it; ui.prefs.madhhab = it
    }
}

// ── المرجع: البحث والأبواب (M6.2) ──
/** سياق مرجع واحد في الذاكرة؛ لا يُحفظ على القرص ولا يجمع حالات صفحات التنقل. */
class ReferencePosition(query: String = "") {
    private var queryText by mutableStateOf(query)
    var query: String
        get() = queryText
        set(value) {
            if (value != queryText) {
                queryText = value
                visibleResultLimit = RESULT_PAGE_SIZE
            }
        }
    var visibleResultLimit by mutableStateOf(RESULT_PAGE_SIZE)
        private set

    /** الدفعة جزء من موضع المرجع؛ تبقى عند فتح نتيجة والرجوع، وتصفّر مع الاستعلام الجديد. */
    fun showMore(totalResults: Int) {
        if (totalResults > visibleResultLimit) {
            visibleResultLimit = minOf(totalResults.toLong(), visibleResultLimit.toLong() + RESULT_PAGE_SIZE).toInt()
        }
    }

    val scroll = ScrollState(0)

    companion object { const val RESULT_PAGE_SIZE = 30 }
}

/** `query`: استعلامٌ ابتدائيٌّ (للّقطات وحدها)؛ والمستخدمُ يكتب في الحقل نفسه. */
@Composable
fun ReferenceTab(
    data: Loaded, ui: UiState, query: String = "",
    position: ReferencePosition = remember(data, ui.lang, ui.prefs.pack) { ReferencePosition(query) },
    go: (Screen) -> Unit,
) {
    val q = position.query
    Column(Modifier.padding(Spacing.screen).verticalScroll(position.scroll)) {
        OutlinedTextField(q, { position.query = it }, Modifier.fillMaxWidth(), shape = Radius.s, singleLine = true,
            placeholder = { Text(stringResource(R.string.search_hint)) },
            leadingIcon = { Icon(painterResource(R.drawable.ic_search), contentDescription = null) })
        Spacer(Modifier.height(Spacing.l))
        if (q.isNotBlank()) {
            // لا نكرر المطابقة عند زيادة الدفعة أو إعادة رسم الصفوف؛ البحث متعدد اللغات كما كان.
            val hits = remember(data, q) { data.search.search(q) }
            if (hits.isEmpty()) EmptyState(stringResource(R.string.no_results))
            val shown = minOf(hits.size, position.visibleResultLimit)
            if (hits.size > ReferencePosition.RESULT_PAGE_SIZE) {
                Text(digits(stringResource(R.string.search_results_shown, shown, hits.size), ui.lang),
                    Modifier.testTag("reference-result-count").semantics { liveRegion = LiveRegionMode.Polite }.padding(bottom = Spacing.s),
                    style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            hits.take(shown).forEach { ref -> ResultRow(data, ui, ref, go) }
            if (shown < hits.size) {
                OutlinedButton(onClick = { position.showMore(hits.size) },
                    modifier = Modifier.fillMaxWidth().testTag("reference-more-results")) {
                    Text(stringResource(R.string.search_more_results))
                }
            }
        } else {
            // الأبوابُ بطاقاتٍ مربّعةً بعمودين (نمط «مصحفك»): اسمُ الباب وعددُ مسائله، والنقرُ يفتح التصفّحَ
            // بالكتاب والباب من مواضع المصادر (§٣-ز)، ومنه «كلّ المسائل» صفّاً واحداً كما كان
            SectionGrid(data.babs) { bab, mod ->
                val id = bab.str("id")
                val n = data.masailOf(id).size
                SectionCard(data.texts.label(id, ui.lang), digits(pluralResource(R.plurals.masail_count, n), ui.lang),
                    painterResource(R.drawable.ic_nav_reference), mod) { go(Screen.Browse(id)) }
            }
        }
        Spacer(Modifier.height(Spacing.xl))
    }
}

/** مسائلُ بابٍ واحد صفوفاً (نمط صفوف «منبر»): العنوانُ اسمُ الباب، والنقرُ يفتح المسألة. */
@Composable
fun BabScreen(data: Loaded, ui: UiState, babId: String, go: (Screen) -> Unit, back: () -> Unit) {
    Page(data.texts.label(babId, ui.lang), back) { pad ->
        Column(Modifier.padding(pad).padding(horizontal = Spacing.screen).verticalScroll(rememberScrollState())) {
            val masail = data.masailOf(babId)
            if (masail.isEmpty()) EmptyState(pluralResource(R.plurals.masail_count, 0))
            else ListRow(stringResource(R.string.matrix_open), stringResource(R.string.matrix_open_detail)) { go(Screen.Matrix(babId)) }
            masail.forEach { m -> ListRow(data.texts.label(m.str("id"), ui.lang)) { go(Screen.Masala(m.str("id"))) } }
            Spacer(Modifier.height(Spacing.xl))
        }
    }
}

/**
 * جدولُ المقارنة بين المذاهب (M10 · D-177): صفٌّ لكلّ مسألةٍ في الباب، وعمودٌ لكلّ مذهبٍ من الخمسة،
 * والخليّةُ حكمُ قول المذهب كما أُدخل (وروايتان تُفصلان بـ«/»)، و«—» حيث لم يُدخل للمذهب قولٌ — لا أنّ
 * المذهب بلا قول (INV-06)، وسطرُ التنبيه يقوله. حكايةٌ لا ترجيح (INV-04)، والمسألةُ تُفتح بنقرها.
 * ⛔ لا قولَ «other» هنا: الأعلامُ خارج المذاهب في صفحة المسألة بأسمائهم.
 */
@Composable
fun BabMatrixScreen(data: Loaded, ui: UiState, babId: String, go: (Screen) -> Unit, back: () -> Unit) {
    val t = data.texts
    val masail = data.masailOf(babId)
    val cols = MADHHABS.filter { md -> masail.any { m -> data.graph.qawlsOf(m.str("id")).any { it.str("madhhab") == md } } }
    val nameW = 168.dp
    val cellW = 104.dp
    Page(stringResource(R.string.matrix_title, t.label(babId, ui.lang)), back) { pad ->
        Column(Modifier.padding(pad).padding(horizontal = Spacing.screen).verticalScroll(rememberScrollState())) {
            Text(stringResource(R.string.matrix_note), Modifier.padding(vertical = Spacing.s),
                style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Column(Modifier.horizontalScroll(rememberScrollState())) {
                Row(Modifier.background(MaterialTheme.colorScheme.surfaceContainer, Radius.s).padding(vertical = Spacing.s)) {
                    Text(stringResource(R.string.matrix_masala), Modifier.width(nameW).padding(horizontal = Spacing.s),
                        style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary)
                    cols.forEach { md ->
                        Text(t.madhhab(md, ui.lang), Modifier.width(cellW).padding(horizontal = Spacing.xs),
                            style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary,
                            textAlign = TextAlign.Center)
                    }
                }
                masail.forEach { m ->
                    val qawls = data.graph.qawlsOf(m.str("id"))
                    Row(Modifier.clickable { go(Screen.Masala(m.str("id"))) }.padding(vertical = Spacing.s),
                        verticalAlignment = Alignment.CenterVertically) {
                        Text(t.label(m.str("id"), ui.lang), Modifier.width(nameW).padding(horizontal = Spacing.s),
                            style = MaterialTheme.typography.bodyMedium, maxLines = 3, overflow = TextOverflow.Ellipsis)
                        cols.forEach { md ->
                            val mine = qawls.filter { it.str("madhhab") == md }
                            val cell = if (mine.isEmpty()) stringResource(R.string.matrix_not_entered)
                                       else mine.joinToString(" / ") { t.ruling(it, ui.lang) }
                            Text(cell, Modifier.width(cellW).padding(horizontal = Spacing.xs),
                                style = MaterialTheme.typography.bodySmall, textAlign = TextAlign.Center,
                                color = if (mine.isEmpty()) MaterialTheme.colorScheme.outline else MaterialTheme.colorScheme.onSurface,
                                maxLines = 3, overflow = TextOverflow.Ellipsis)
                        }
                    }
                    HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
                }
            }
            Text(stringResource(R.string.not_fatwa), Modifier.padding(vertical = Spacing.m), style = MaterialTheme.typography.bodySmall)
            Spacer(Modifier.height(Spacing.xl))
        }
    }
}

/** صيغةُ جمعٍ من الموارد (`plurals`) بلغة الواجهة الحالية. */
@Composable
fun pluralResource(id: Int, n: Int): String = LocalResources.current.getQuantityString(id, n, n)

/**
 * صفُّ نتيجةٍ: المسألةُ أو القولُ أو المتغيّرُ يفتح مسألتَه، وتفصيلُه اسمُ الباب (الحزمة) والموضعُ الرئيس
 * «كتاب > باب» — فالبحثُ عابرٌ للحزم ويقول من أين جاءت كلُّ نتيجة (§٣-ز). والمصطلحُ بلفظه ونقحرته.
 */
@Composable
private fun ResultRow(data: Loaded, ui: UiState, ref: String, go: (Screen) -> Unit) {
    val target = data.masalaOf(ref)
    val detail = when {
        data.graph.entityType(ref) == "Term" -> data.graph[ref]?.let { t ->
            "${bidi(t.str("ar"))} · ${bidi(t.strs("translit").joinToString())}" }
        target != null -> resultContext(data, ui.lang, ref)
        else -> null
    }
    ListRow(data.texts.label(ref, ui.lang), detail, onClick = target?.let { { go(Screen.Masala(it)) } })
}

// ── صفحة المسألة بالعدسات، و«أرني أعمق»، والروابط إلى المختبر، وبلاغ الخطأ ──
@Composable
fun MasalaScreen(data: Loaded, ui: UiState, id: String, go: (Screen) -> Unit, back: () -> Unit,
    reportDraft: ReportDraftState = rememberReportDraft(data, ui.prefs),
    isCurrent: () -> Boolean = { true },
) {
    // الصفحة الجديدة لا ترث تمريرًا أو شروحًا أو إجراءات من مسألة أو رسم سابق.
    // تبقى مسودة البلاغ القابلة للاستعادة خارج هذا المفتاح بعمر مالكها نفسه.
    key(data, ui, id, reportDraft) {
    var active by remember(data, ui, id, reportDraft) { mutableStateOf(true) }
    DisposableEffect(data, ui, id, reportDraft) { onDispose { active = false } }
    fun currentPage() = active && isCurrent() && reportDraft.owns(data, ui.prefs)
    val leave: (Screen) -> Unit = { next ->
        if (currentPage()) { active = false; reportDraft.clear(); go(next) }
    }
    val leaveBack: () -> Unit = {
        if (currentPage()) { active = false; reportDraft.clear(); back() }
    }
    val m = data.graph.require(id)
    val t = data.texts
    var depth by remember(id, ui.plan) { mutableStateOf(Capabilities.LENSES.indexOf(ui.allowedLens).coerceAtLeast(0)) }
    var practiceGeneration by remember(data, ui, id) { mutableStateOf(0) }
    val draft = reportDraft.current()?.takeIf { it.ref == id }
    val lens = Capabilities.LENSES[depth]
    val qawls = data.graph.qawlsOf(id)
    val plan = ui.plan
    Page(t.label(id, ui.lang, lens), leaveBack) { pad ->
    Column(Modifier.padding(pad).padding(horizontal = Spacing.screen).verticalScroll(rememberScrollState())) {
        // اسمُ المسألة كاملاً في رأس المحتوى (الشريطُ يقصّه في سطر)، ثم السؤالُ بلون الهويّة
        Text(t.label(id, ui.lang, lens), Modifier.padding(top = Spacing.l).semantics { heading() },
            style = MaterialTheme.typography.headlineSmall)
        t.text(m.strOrNull("question_key"), ui.lang, lens)?.let {
            Text(it, Modifier.padding(top = Spacing.xs), style = MaterialTheme.typography.titleMedium,
                color = MaterialTheme.colorScheme.primary)
        }

        // الميسَّر: لا ترجيح ولا إخفاء للخلاف (INV-12)، وبعبارة «الأقوال المدخلة» لا «اتفقوا» ما لم تحمله دعوى
        Section(stringResource(R.string.summary))
        val hukms = qawls.map { ExerciseGen.rulingKey(it) }.distinct()   // الرمزُ والقيمة معاً (P-012)
        val words = Texts.Words(stringResource(R.string.w_and), stringResource(R.string.w_or), stringResource(R.string.w_not),
            stringResource(R.string.yes), stringResource(R.string.no))
        val shared = remember(id) { t.sharedConditions(qawls) }
        // الحكم لا يُعرض مجرّداً من قيده (INV-12)
        // القيدُ بأرقام لغة الواجهة («عدد البنات: ١» لا «1» وسط العربية)
        val cond: (app.fiqhlab.engine.Entity) -> String = { q -> digits(t.conditions(t.conditionOf(q), ui.lang, words, shared), ui.lang) }
        val withCond = stringResource(R.string.when_cond, "%s")
        val hukmAt = stringResource(R.string.hukm_at)
        val namesMore = stringResource(R.string.names_more)
        val namesLast = stringResource(R.string.names_last)
        ui.madhhab?.let { mine ->
            qawls.firstOrNull { it.str("madhhab") == mine }?.let {
                Text(stringResource(R.string.your_madhhab, t.madhhab(mine, ui.lang), t.ruling(it, ui.lang)) +
                    cond(it).takeIf { c -> c.isNotEmpty() }?.let { c -> " — " + withCond.format(c) }.orEmpty())
            }
        }
        // ⛔ مسألةٌ أُسقط منها قولٌ لم يُصَغ: لا «الأقوال المدخلة كلها» بل ملاحظةٌ صريحة في كلّ عدسة (INV-12)
        val unformulated = isUnformulated(m)
        // اسمُ القائل بلغة العرض معزولُ الاتجاه: لا تنقلب أقواسُه في الواجهة الأخرى. وما لا اسمَ له بها
        // يأخذ البديلَ العامّ واسمُه العربيُّ في سطرٍ مستقلٍّ مقتبس — لا حرفَ عربيّاً وسط جملةٍ إنجليزية (D-143)
        val cited = stringResource(R.string.scope_other)
        val name: (app.fiqhlab.engine.Entity) -> String = { q -> qawlName(data, ui.lang, q.str("id"), cited) }
        val attributed = qawls.joinToString(" · ") { "${bidi(lead(name(it)))}: ${t.ruling(it, ui.lang)}" }
        when {
            qawls.isEmpty() -> Text(t.hukm("UNKNOWN", ui.lang))
            // ⛔ «الأقوال المدخلة كلها» لا تُقال إلا إذا اتّحد الحكمُ **والقيد** (D-128)؛ وحكمٌ واحدٌ بقيودٍ
            //    مختلفة يُعرض منسوباً إلى قائله بقيده، فلا يوهم اتفاقاً
            agreesInHukmAndCondition(qawls) && !unformulated ->
                Text(stringResource(R.string.all_entered, t.ruling(qawls[0], ui.lang)))
            hukms.size == 1 && !unformulated -> Text(qawls.joinToString(" · ") { q ->
                "${bidi(lead(name(q)))}: ${t.ruling(q, ui.lang)}" +
                    cond(q).takeIf { it.isNotEmpty() }?.let { " — " + withCond.format(it) }.orEmpty()
            })
            // وما بقي يُعرض منسوباً إلى قائله لا مجمَلاً، فلا يُفهم منه اتفاق
            hukms.size == 1 -> Text(attributed)
            // الخلافُ مجموعاً بالحكم: «حرام عند أ وب · جائز عند ج» بترتيب أوّل ظهور (لا ترجيح)
            else -> Text(stringResource(R.string.khilaf) + " " + khilafGroups(qawls).joinToString(" · ") { grp ->
                hukmAt.format(t.ruling(grp[0], ui.lang),
                    joinNames(grp.map { bidi(name(it)) }.distinct(), namesMore, namesLast))
            })
        }
        // الأسماءُ التي لم تُترجم بلغة العرض كما في الكتاب، سطراً مستقلاً تحت الخلاصة حيث سُمّي القائلون
        if (qawls.isNotEmpty() && !(agreesInHukmAndCondition(qawls) && !unformulated)) {
            originalsLine(data, ui.lang, qawls.map { it.str("id") })?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
        }
        if (unformulated) Text(stringResource(R.string.khilaf_unformulated))
        if (qawls.any { cond(it).isNotEmpty() } && depth == 0) Text(stringResource(R.string.khilaf_note), style = MaterialTheme.typography.bodySmall)

        // D-120 · INV-12: الشرحُ الميسَّر طبقةُ الخلاصة فيبقى في كلّ عدسة («أرني أعمق» يزيد ولا يُبدّل)،
        // وشرحُ المتخصّص يُضاف في عدسته وحدها (أدناه). بلغة العرض وحدها، ولا ترجيحَ فيه ولا زيادة.
        val simple = remember(id, ui.lang) { explanation(data.graph, m.strOrNull("explain_simple_key"), ui.lang) }
        simple?.let { Explanation(stringResource(R.string.explain_simple), it) }

        if (depth >= 1) {
            Section(stringResource(R.string.opinions))
            qawls.forEach { q ->
                // بطاقةُ قولٍ: زاويةُ بطاقة، وسطحٌ خفيف، وشريطٌ جانبيٌّ بـ**مداد المذهب** (D-292): لونٌ ثابتٌ
                // لكلّ مذهب يتعرّفه القارئُ في كلّ مسألة، متكافئُ الثقل فلا ترجيحَ فيه (INV-12)
                Card(Modifier.fillMaxWidth().padding(vertical = Spacing.xs + Spacing.xxs), shape = Radius.m,
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerLow)) {
                  Row(Modifier.height(IntrinsicSize.Min)) {
                    Box(Modifier.width(Spacing.xs).fillMaxHeight().background(Brand.colors.ink(q.strOrNull("madhhab"))))
                    Column(Modifier.padding(Spacing.m).weight(1f)) {
                        // القائلُ وحكمُه — بلا تكرار نصّ السؤال المعروض في رأس الصفحة (قالبُ الحزمة
                        // `tpl:qawl` يُلحقه لسياقاتٍ أخرى كالموقع)؛ والاسمُ معزولُ الاتجاه
                        Text("${bidi(lead(name(q)))}: ${t.ruling(q, ui.lang)}",
                            style = MaterialTheme.typography.titleSmall)
                        // واسمُه العربيُّ كما في الكتاب إن لم يُترجم: سطرٌ مستقلٌّ مقتبس (D-143)
                        t.holderOriginal(q.str("id"), ui.lang)?.let { Text(quoted(it), style = MaterialTheme.typography.bodyMedium) }
                        cond(q).takeIf { it.isNotEmpty() }?.let { Text(withCond.format(it), style = MaterialTheme.typography.bodyMedium) }
                        Text(codeText("trust", q.str("trust").replace("+", "_plus")), style = MaterialTheme.typography.labelSmall)
                        t.text(q.strOrNull("rationale_key"), ui.lang, lens)?.let {
                            Text(stringResource(R.string.rationale, it), style = MaterialTheme.typography.bodySmall)
                        }
                        // MONETIZATION §١: «مقتطفٌ واحدٌ لكلّ قولٍ بموضعه، في كلّ العدسات حتى «طالب»» مجاناً —
                        // أوّلُ موضعٍ ذي مقتطفٍ من دعاوى القول (وإلا أوّلُ موضع)، وكلُّ المواضع في «متخصص» أدناه
                        // فلا يتكرّر هناك (تدقيق Play 2026-09-30، الملاحظتان 14 و54). وبلا دعوى لا يُرسم شيء (INV-06).
                        // MH (D-175): ما ساقه المؤلفُ للقول حديثاً أو أثراً — بلفظه ومتنِه كما نقله، بدعوى `dalil`
                        // متحقَّقةٍ بموضعٍ قائم؛ حكايةٌ عن الكتاب لا حكمٌ على الحديث (INV-03 · INV-06)
                        // MH.4 (D-278): الميسَّرُ لا يرى الحديثَ بلا حكمِ تخريج، والطالبُ فما فوق يراه بوسم «كما ساقه المؤلف»
                        if (depth >= 1) citedAdilla(data.graph, q.str("id")).forEach { (i, l) ->
                            val matn = t.text(i.strOrNull("wajh_key"), ui.lang, lens).orEmpty()
                            Text(stringResource(R.string.dalil_cited, bidi(matn)), Modifier.padding(top = Spacing.xs),
                                style = MaterialTheme.typography.bodyMedium)
                            Text(locusLine(data, ui.lang, l), style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant)
                            // MH.4 (D-279): السندُ كما في الكتاب (جملةُ المؤلف بتمامها) للمتخصّص وحده
                            if (depth >= 3) l.strOrNull("excerpt")?.let { Text(quoted(it), style = MaterialTheme.typography.bodySmall) }
                            // MH.4 (D-279): حكمُ كتاب التخريج المقبول بلفظه وجزئه وصفحته — حكايةٌ عن الكتاب لا ترجيح (INV-06)
                            (data.graph[i.str("dalil_id")]?.get("takhrij") as? List<*>).orEmpty().filterIsInstance<Map<*, *>>().forEach { k ->
                                val vol = locusRef(k["vol"], null)
                                val page = locusRef(null, k["page"])
                                val ref = if (vol.isEmpty()) stringResource(R.string.page_ref, page) else stringResource(R.string.vol_page_ref, vol, page)
                                val from = k["quoted_from"]?.toString()
                                Text(if (from == null) stringResource(R.string.dalil_takhrij, bidi(k["book"].toString()), digits(ref, ui.lang), quoted(k["verdict"].toString()))
                                    else stringResource(R.string.dalil_takhrij_quoted, bidi(k["book"].toString()), digits(ref, ui.lang), bidi(from), quoted(k["verdict"].toString())),
                                    style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            // MH.5 (D-284): «مسائل أخرى ساق فيها المؤلفون هذا الحديث» — سطرٌ واحدٌ تحت الدليل يُفتح بلمسة
                            // (INV-10)، ولا يُرسم إلا إن كان للمتن مسألةٌ أخرى في الرسم. والقائمةُ في Pro (💰 MH)، والمجانيّ
                            // يرى السطرَ نفسَه فيفتح صفحةَ الاشتراك: الميزةُ لا تُخفى ولا تُعرض زرّاً أصمّ (كتمرين الخطأ)
                            val did = i.str("dalil_id")
                            val others = remember(id, did) { data.hadithIndex.otherMasail(data.graph, did, id) }
                            if (others.isNotEmpty()) {
                                var openOthers by remember(id, did) { mutableStateOf(false) }
                                val indexOk = Capabilities.allows(plan, Feature.HADITH_INDEX)
                                Text(stringResource(R.string.dalil_other_masail, digits(others.size.toString(), ui.lang)) +
                                    (if (indexOk) "" else " — " + stringResource(R.string.pro_only)),
                                    Modifier.fillMaxWidth().clickable(role = Role.Button) {
                                        if (indexOk) openOthers = !openOthers else leave(Screen.Pro)
                                    }.padding(vertical = Spacing.m),
                                    style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.primary)
                                if (openOthers && indexOk) others.forEach { o ->
                                    Text(t.label(o, ui.lang),
                                        Modifier.fillMaxWidth().clickable(role = Role.Button) { leave(Screen.Masala(o)) }
                                            .padding(start = Spacing.m, top = Spacing.m, bottom = Spacing.m),
                                        style = MaterialTheme.typography.bodyMedium)
                                }
                            }
                        }
                        if (depth < 3) {
                            val loci = q.strs("claims").mapNotNull { data.graph[it] }
                                .flatMap { it.strs("locus_ids") }.mapNotNull { data.graph[it] }
                            (loci.firstOrNull { it.strOrNull("excerpt") != null } ?: loci.firstOrNull())?.let { l ->
                                Text(locusLine(data, ui.lang, l), Modifier.padding(top = Spacing.xs),
                                    style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                                // المقتطف العربيّ الأصليّ في كلّ لغة (INV-11)
                                l.strOrNull("excerpt")?.let { Text(quoted(it), style = MaterialTheme.typography.bodyMedium) }
                            }
                        }
                    }
                  }
                }
            }
            // MT (D-135 · D-177): اختياراتُ العلماء المسجَّلة لهذه المسألة — حكايةٌ منسوبةٌ بموضعها، مرتّبةً بسنة
            // الوفاة، لا تمسّ رتبة المذهب ولا ترجّح؛ ولا تُعرض إلا بدعوى `ikhtiyar` متحقَّقةٍ بموضعٍ قائم (INV-06)
            val picks = verifiedIkhtiyarat(data.graph, id)
            if (picks.isNotEmpty()) {
                Section(stringResource(R.string.ikhtiyarat))
                picks.forEach { (ik, proof) ->
                    val who = t.label(ik.str("alim_id"), ui.lang)
                    val targets = ik.strs("target_qawl_ids").mapNotNull { data.graph[it] }
                        .joinToString(" · ") { q -> "${bidi(lead(name(q)))}: ${t.ruling(q, ui.lang)}" }
                    Text(stringResource(R.string.ikhtiyar_of, bidi(who), targets), Modifier.padding(top = Spacing.xs),
                        style = MaterialTheme.typography.bodyMedium)
                    proof.strs("locus_ids").firstNotNullOfOrNull { data.graph[it] }?.let { l ->
                        Text(locusLine(data, ui.lang, l), style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                        l.strOrNull("excerpt")?.let { Text(quoted(it), style = MaterialTheme.typography.bodySmall) }
                    }
                }
                Text(stringResource(R.string.ikhtiyar_note), style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            data.graph.of("Sabab").filter { it.str("masala_id") == id }.forEach { s ->
                val proof = verifiedSababClaims(data.graph, s)
                if (proof.isEmpty()) return@forEach   // لا يُعرض سببٌ بلا دعوى متحقَّقة (D-094)
                Text(stringResource(R.string.sabab, codeText("sabab", s.str("type"))), Modifier.padding(top = Spacing.s))
                // مقتطفُ ابن رشد بنصّه الحرفيّ من موضعه (INV-01) — عربيّاً في كلّ لغة (INV-11)
                proof.flatMap { it.strs("locus_ids") }.distinct().mapNotNull { data.graph[it] }.forEach { l ->
                    l.strOrNull("excerpt")?.let { Text(quoted(it), style = MaterialTheme.typography.bodyMedium) }
                    val src = l.strOrNull("source_id")?.let { data.graph[it] }
                    if (src != null) {
                        Text(stringResource(R.string.sabab_source, bidi(src.strOrNull("title").orEmpty()),
                            bidi(src.strOrNull("author").orEmpty()), locusRef(l["vol"], l["page"])),
                            style = MaterialTheme.typography.bodySmall)
                    }
                }
                // M5.9 (شرط P1): مسألة ← سببُ خلافها ← مسائلُ تشاركه
                val peers = sababPeers(data.graph, s)
                if (peers.isNotEmpty()) {
                    Text(stringResource(R.string.sabab_peers), Modifier.padding(top = Spacing.xs),
                        style = MaterialTheme.typography.bodySmall)
                    peers.forEach { p ->
                        Text(t.label(p, ui.lang),
                            Modifier.fillMaxWidth().clickable(role = Role.Button) { leave(Screen.Masala(p)) }.padding(vertical = Spacing.m))
                    }
                }
            }
            // M5.9 · D-051: «مسائل مشابهة» محسوبةٌ عندنا لا محكيّةٌ عن كتاب — فيُقال وجهُ الشبه
            // صراحةً، ولا تُلبَس ثوبَ الدعوى. وبها يتمّ تنقّلُ P1: مسألة ← وجهُ شبهٍ ← نظيرتُها.
            val similar = data.graph.similarTo(id)
            if (similar.isNotEmpty()) {
                Section(stringResource(R.string.similar_masail))
                Text(stringResource(R.string.similar_computed), style = MaterialTheme.typography.bodySmall)
                similar.forEach { e ->
                    val to = e.str("to")
                    Text("${t.label(to, ui.lang)} — ${codeText("similar_why", e.str("why"))}",
                        // هدفُ لمسٍ ≥ 48dp (سطرٌ 24 + حشوتان 12) ودورُ زرٍّ لقارئ الشاشة (تدقيق Play 2026-09-30)
                        Modifier.fillMaxWidth().clickable(role = Role.Button) { leave(Screen.Masala(to)) }.padding(vertical = Spacing.m))
                }
            }
        }
        if (depth >= 2) {
            Section(stringResource(R.string.compare))
            qawls.forEach { q ->
                Row(Modifier.fillMaxWidth().padding(vertical = Spacing.xxs)) {
                    Text(bidi(lead(name(q))), Modifier.weight(1f))
                    Text(t.ruling(q, ui.lang), Modifier.weight(1f))
                    Text(codeText("rank", q.str("rank_in_madhhab")), Modifier.weight(1f))
                    // ⛔ لا رمزَ ثقةٍ خامٍ (R0/R3+) للقارئ (INV-11): اسمُه بلغته كما في بطاقة القول
                    Text(codeText("trust", q.str("trust").replace("+", "_plus")), Modifier.weight(1f))
                }
            }
        }
        if (depth >= 3) {
            val expert = remember(id, ui.lang) { explanation(data.graph, m.strOrNull("explain_expert_key"), ui.lang) }
            expert?.let { Explanation(stringResource(R.string.explain_expert), it) }
            Section(stringResource(R.string.loci))
            val withClaims = qawls.map { q -> q to q.strs("claims").mapNotNull { data.graph[it] } }
            if (withClaims.all { it.second.isEmpty() }) Text(t.hukm("UNKNOWN", ui.lang)) // INV-06: لا يُستنتج بالسكوت
            withClaims.forEach { (q, claims) ->
                claims.forEach { c ->
                    // ⛔ لا يُعرض `statement` الخام: فيه رمزُ الحكم لاتينياً («أحمد: MUNTAFI»)،
                    // والرمزُ لا يُعرض للقارئ (INV-11). يُبنى السطرُ من صاحب القول وحكمه المترجَم.
                    Text("${bidi(lead(name(q)))}: ${t.ruling(q, ui.lang)}")
                    c.strs("locus_ids").mapNotNull { data.graph[it] }.forEach { l ->
                        Text(locusLine(data, ui.lang, l), style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                        l.strOrNull("excerpt")?.let { Text(quoted(it)) } // المقتطف العربي الأصلي في كل لغة (INV-11)
                    }
                }
            }
        }

        Spacer(Modifier.height(Spacing.m))
        if (depth < 3) {
            val next = Capabilities.LENSES[depth + 1]
            val allowed = Capabilities.lensAllowed(plan, next)
            OutlinedButton({ if (allowed) depth++ }, Modifier.fillMaxWidth(), enabled = allowed) {
                Text(if (allowed) stringResource(R.string.show_deeper) else stringResource(R.string.pro_only))
            }
        }
        // المسألة الموسومة لا تتدرّب؛ والبقية تُحضّر عبر حارس المختبر قبل الانتقال.
        val generation = practiceGeneration
        if (!unformulated && draft == null) key(generation) {
            PracticeLink(data, ui, id, leave, isAvailable = {
                currentPage() && practiceGeneration == generation && reportDraft.current() == null
            })
        }
        TextButton({
            if (currentPage()) {
                practiceGeneration++ // يبطل النتيجة القديمة فور النقرة، قبل إطار التخلص من المحول.
                reportDraft.open(id)
            }
        }, Modifier.testTag("report_open")) { Text(stringResource(R.string.report_error)) }
        Text(stringResource(R.string.not_fatwa), style = MaterialTheme.typography.bodySmall)
        Spacer(Modifier.height(Spacing.xl))
    }
    }
    if (draft != null) ReportDialog(reportDraft, draft, ::currentPage)
    }
}

/**
 * سطرُ الموضع للقارئ: المصدرُ ثمّ المسارُ ثمّ «ج/ص» بأرقام لغة الواجهة — كان «المسار · 11» فيُقرأ رقمٌ عارٍ
 * لا يُعرف أصفحةٌ هو أم رقمُ باب (لقطة 02-masala). ⛔ `locusRef` تبقى كما هي للمقارنة والتصدير.
 */
@Composable
fun locusLine(data: Loaded, lang: String, l: Entity): String {
    val vol = locusRef(l["vol"], null)
    val page = locusRef(null, l["page"])
    val ref = when {
        page.isEmpty() -> ""
        vol.isEmpty() -> stringResource(R.string.page_ref, page)
        else -> stringResource(R.string.vol_page_ref, vol, page)
    }
    val title = l.strOrNull("source_id")?.let { data.graph[it] }?.strOrNull("title")
    return listOfNotNull(title?.let { bidi(it) }, bidi(displayPath(l.strs("path"))).takeIf { it.isNotEmpty() },
        digits(ref, lang).takeIf { it.isNotEmpty() }).joinToString(" · ")
}

@Composable
internal fun ReportDialog(state: ReportDraftState, draft: ReportDraftState.Draft, isCurrent: () -> Boolean) {
    val close = { state.dismiss(draft.token) }
    AlertDialog(onDismissRequest = close, title = { Text(stringResource(R.string.report_error)) },
        text = { OutlinedTextField(draft.note, { if (isCurrent()) state.edit(draft.token, it) },
            modifier = Modifier.testTag("report_note"), label = { Text(stringResource(R.string.report_hint)) }) },
        confirmButton = {
            Button({ if (isCurrent()) state.submit(draft.token) else state.dismiss(draft.token) }, Modifier.testTag("report_save")) { Text(stringResource(R.string.save)) }
        },
        dismissButton = { TextButton(close, Modifier.testTag("report_cancel")) { Text(stringResource(R.string.cancel)) } })
}

/**
 * شرحٌ بعنوانه، ومعه وسمُ أصله إن كتبته الآلة (D-050: الصدقُ في الوسم). ⛔ `sentence_claims`
 * لا يُعرض: معرّفاتٌ لاتينيةٌ للحارس لا للقارئ (INV-11).
 */
@Composable
private fun Explanation(title: String, text: Entity) {
    Section(title)
    Text(text.str("body"))
    if (text.strOrNull("provenance")?.startsWith("machine") == true) {
        Text(stringResource(R.string.explain_machine_note), style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.outline, modifier = Modifier.padding(top = Spacing.xs))
    }
}

// ── الإعدادات (M6.7): الأساسيُّ ظاهر، وما لا يحتاجه أكثرُ الناس مطويٌّ تحت «خيارات متقدّمة» ──
@Composable
fun SettingsTab(data: Loaded, ui: UiState, advancedOpen: Boolean = false, go: (Screen) -> Unit) {
    val ctx = LocalContext.current
    var advanced by remember { mutableStateOf(advancedOpen) }
    Column(Modifier.padding(Spacing.screen).verticalScroll(rememberScrollState())) {
        // مجموعاتٌ بعناوينَ بلون الهويّة وفاصلٍ بعد كلٍّ منها (نمط إعدادات «مصحفك»)
        GroupTitle(stringResource(R.string.pick_language))
        Chips(LANGS, { it == ui.lang }, { codeText("lang", it) }) { ui.lang = it; ui.prefs.lang = it }
        HorizontalDivider(Modifier.padding(top = Spacing.l), color = MaterialTheme.colorScheme.outlineVariant)
        GroupTitle(stringResource(R.string.pick_lens))
        LensPicker(ui)
        HorizontalDivider(Modifier.padding(top = Spacing.l), color = MaterialTheme.colorScheme.outlineVariant)
        GroupTitle(stringResource(R.string.pick_madhhab))
        MadhhabPicker(data, ui)
        HorizontalDivider(Modifier.padding(top = Spacing.l), color = MaterialTheme.colorScheme.outlineVariant)
        GroupTitle(stringResource(R.string.pro_title))
        ListRow(stringResource(R.string.plan_label, codeText("plan", ui.plan.name.lowercase())), stringResource(R.string.pro_open)) { go(Screen.Pro) }

        // الطيُّ يُخفي ولا يحذف: التحديثُ والنسخُ الاحتياطيُّ ومبدّلُ الحزم كلُّها هنا بنقرةٍ واحدة
        val advState = stringResource(if (advanced) R.string.state_expanded else R.string.state_collapsed)
        // قارئُ الشاشة يسمع «زرّ · مفتوحة/مطويّة» لا رمزَ السهم حرفياً
        Row(Modifier.fillMaxWidth().clickable(role = Role.Button) { advanced = !advanced }
            .semantics { stateDescription = advState }.padding(vertical = Spacing.m)) {
            Column(Modifier.weight(1f)) {
                Text(stringResource(R.string.advanced_options), style = MaterialTheme.typography.titleMedium)
                Text(stringResource(R.string.advanced_options_hint), style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.outline)
            }
            Text(if (advanced) "▴" else "▾", Modifier.clearAndSetSemantics {}, style = MaterialTheme.typography.titleMedium)
        }
        if (advanced) AdvancedSettings(data, ui)
        HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)

        // «حول» على نمط التطبيقين: الاسمُ عنواناً والشعارُ تحته، ثم الإصدارُ والحزمةُ والتدقيقُ صفوفاً
        GroupTitle(stringResource(R.string.about))
        androidx.compose.foundation.Image(painterResource(R.drawable.lubab_logo), contentDescription = null,
            Modifier.padding(bottom = Spacing.s).size(56.dp).clip(Radius.m).background(Brand.colors.logo))
        Text(stringResource(R.string.app_name), style = MaterialTheme.typography.headlineSmall)
        Text(stringResource(R.string.tagline), style = MaterialTheme.typography.bodyMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        // رقمُ إصدار التطبيق من الحزمة المثبَّتة نفسها، فلا يُنسى تحديثُه عند رفع versionName
        val ctx = LocalContext.current
        val appVersion = remember { runCatching { ctx.packageManager.getPackageInfo(ctx.packageName, 0).versionName }.getOrNull() ?: "—" }
        Spacer(Modifier.height(Spacing.s))
        Text(digits(stringResource(R.string.app_version_label, appVersion), ui.lang), style = MaterialTheme.typography.bodyMedium)
        Text(digits(stringResource(R.string.pack_label, data.manifest.id, data.manifest.version), ui.lang), style = MaterialTheme.typography.bodyMedium)
        // ⛔ الصدقُ في الوسم (D-050): من دقّق هذه الحزمة يُقال للمستخدم بلا تجميل
        Text(stringResource(R.string.audit_label, codeText("audit", data.manifest.audit)), style = MaterialTheme.typography.bodyMedium)
        // INV-14 · MD.0: إسنادُ نصّ القرآن شرطُ رخصة Tanzil (CC BY 3.0) — النسبةُ والرابط، ولا تعديل
        Text(stringResource(R.string.quran_attribution), Modifier.padding(top = Spacing.s), style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant)
        val reports = remember { ui.prefs.reports() }
        Text(digits(stringResource(R.string.reports_label, reports.size), ui.lang), style = MaterialTheme.typography.bodyMedium)
        // كان البلاغ يُحفظ ولا يخرج أبداً (تدقيق Play 2026-09-30، الملاحظات 7 و56 و78): يُرسله المستخدم
        // بنفسه من ورقة المشاركة بصيغةٍ يقرؤها المصنع، ولا يرسل التطبيقُ شيئاً من تلقاء نفسه
        if (reports.isNotEmpty()) OutlinedButton({
            val digest = ErrorReports.digest(reports, data.graph, data.manifest.id, data.manifest.version)
            val send = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, digest)
            ctx.startActivity(Intent.createChooser(send, null))
        }, Modifier.fillMaxWidth()) { Text(stringResource(R.string.send_reports)) }
        Text(stringResource(R.string.not_fatwa), style = MaterialTheme.typography.bodySmall, modifier = Modifier.padding(top = Spacing.s))
        Spacer(Modifier.height(Spacing.xl))
    }
}

/** رسالةُ نتيجة التحديث: الحالةُ ثم سببُها — كلاهما مفتاحٌ بلغة الواجهة، ولا نصَّ خاماً من المحرك (INV-11). */
fun updateMessage(ctx: android.content.Context, outcome: String, reasonCode: String?): String {
    fun res(name: String): String? =
        ctx.resources.getIdentifier(name, "string", ctx.packageName).takeIf { it != 0 }?.let { ctx.getString(it) }
    val head = res("update_$outcome") ?: res("update_rejected")!!
    val why = reasonCode?.let { res("update_reason_$it") }
    return if (why == null) head else "$head — $why"
}

/** حد حقن داخلي لاختبار تحديث الإعدادات بلا شبكة، مع بقاء مسار الإنتاج نفسه. */
internal val LocalPackUpdater = androidx.compose.runtime.staticCompositionLocalOf<
    (android.content.Context, String) -> app.fiqhlab.engine.UpdateResult
> { { ctx, id -> Updater.update(ctx, id) } }

@Composable
private fun AdvancedSettings(data: Loaded, ui: UiState) {
    val ctx = LocalContext.current
    val updatePack = LocalPackUpdater.current
    var restore by remember { mutableStateOf("") }
    var restored by remember { mutableStateOf<Boolean?>(null) }
    Section(stringResource(R.string.updates))
    val selectedPack = ui.prefs.pack
    val updates = remember(data, ui, ui.prefs, selectedPack) {
        PackUpdateSession(data.manifest.id.split("+")) { ui.prefs.pack == selectedPack }
    }
    DisposableEffect(updates) { onDispose { updates.close() } }
    val scope = rememberCoroutineScope()
    // فصل هوية الزر يمنع إعادة توجيه إجراء قديم إلى جلسة محتوى جديدة.
    key(updates) {
        Button({
            scope.launch {
                // الشبكة على خيطٍ خلفيّ، والحزمة الجديدة تظهر بعد إعادة التشغيل (M6.1)
                // الحزمة المحمّلة لا `dev` الافتراضية: وإلا سأل الإصدارُ عن حزمةٍ لا يحملها
                // التعليق بين الحزم يسمح بإلغاء البقية عند مغادرة الإعدادات؛ ما بدأ تثبيته لا يُعكس.
                updates.run { id -> withContext(Dispatchers.IO) { updatePack(ctx, id) } }
            }
        }, enabled = !updates.running) { Text(stringResource(R.string.check_updates)) }
    }
    updates.results.forEachIndexed { index, entry ->
        val ref = "bab:${entry.packId}"
        val name = data.texts.label(ref, ui.lang).takeIf { it.isNotBlank() && it != ref }
            ?: digits(stringResource(R.string.update_pack_number, index + 1), ui.lang)
        // تترجم النتيجة وقت العرض، حتى إذا تغيّرت اللغة أثناء التنزيل أو بعده.
        Text(stringResource(R.string.update_pack_result, name,
            updateMessage(ctx, entry.result.outcome.name.lowercase(), entry.result.reasonCode)))
    }
    Section(stringResource(R.string.backup))
    Button({
        val send = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, ui.prefs.backup())
        ctx.startActivity(Intent.createChooser(send, null))
    }) { Text(stringResource(R.string.export_backup)) }
    OutlinedTextField(restore, { restore = it }, Modifier.fillMaxWidth(), label = { Text(stringResource(R.string.paste_backup)) })
    OutlinedButton({
        restored = ui.prefs.restore(restore)
        if (restored == true) ui.reload()   // وإلا بقيت الشاشة على القديم فيظنّ أنه لم يعمل
    }) { Text(stringResource(R.string.restore_backup)) }
    restored?.let { Text(stringResource(if (it) R.string.restored_ok else R.string.restored_bad)) }
    // مبدّل الحزمة: في حزمة التطوير وحدها، لمعاينة محتوًى حقيقيّ قبل M5.3 (D-041)
    if (data.manifest.dev) {
        Section(stringResource(R.string.dev_pack_picker))
        val packs = remember { Packs.available(ctx) }
        Chips(packs, { it == ui.prefs.pack }, { it }) { ui.prefs.pack = it }
        Text(stringResource(R.string.dev_pack_note), style = MaterialTheme.typography.bodySmall)
    }
}
