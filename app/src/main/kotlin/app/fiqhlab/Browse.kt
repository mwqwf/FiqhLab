package app.fiqhlab

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import app.fiqhlab.engine.BrowseTree
import app.fiqhlab.engine.strOrNull

/*
 * التصفّحُ بالكتاب والباب (§٣-ز في خطّة «مصحفك في الفقه»): الحزمةُ (البابُ الجامع) ← الكتابُ ← البابُ ← المسائل،
 * والشجرةُ مشتقّةٌ في المحرّك من مواضع المصادر (`BrowseTree`) لا مكتوبةٌ هنا. ⛔ لا معرّفَ لاتينيّاً يُعرض (INV-11):
 * العناوينُ من نصوص الحزمة ومقاطعِ المسار مهذَّبةً (`displaySegment`)، والبقيّةُ من الموارد بلغتيها.
 */

/** عنوانُ عقدةٍ للعرض: الجذرُ اسمُ الباب (الحزمة)، وما تحته آخرُ مقطعٍ في المسار مهذَّباً. */
fun browseTitle(data: Loaded, lang: String, babId: String, path: List<String>): String =
    if (path.isEmpty()) data.texts.label(babId, lang) else segmentTitle(path.last())

/** مقطعُ المسار مهذَّباً، فإن أفناه التهذيبُ (زخرفةٌ وحدها) فالمقطعُ كما ورد — نصٌّ عربيٌّ لا رمز. */
fun segmentTitle(segment: String): String = displaySegment(segment).ifEmpty { segment.trim() }

/**
 * المسألةُ التي يُفتح بها مرجعُ نتيجة بحث: المسألةُ نفسُها، أو مسألةُ القول، أو المسألةُ التي تملك المتغيّرَ
 * (فالبحثُ في أسماء المتغيّرات يفتح مسألتَها لا صفّاً صامتاً). بنوع الكيان لا بشكل المعرّف.
 */
fun Loaded.masalaOf(ref: String): String? = when (graph.entityType(ref)) {
    "Masala" -> ref
    "Qawl" -> graph[ref]?.strOrNull("masala_id")
    "Variable" -> masalaByVar[ref]
    else -> null
}

/**
 * سياقُ نتيجة بحثٍ عابرٍ للحزم: اسمُ الباب (الحزمة) ثمّ الموضعُ الرئيس «كتاب > باب» من المصادر — فيعرف القارئُ
 * من أيّ حزمةٍ وكتابٍ جاءت النتيجة. و`null` لما ليس مسألةً ولا يُردّ إليها (مصطلحٌ مثلاً).
 */
fun resultContext(data: Loaded, lang: String, ref: String): String? {
    val masala = data.masalaOf(ref) ?: return null
    val bab = data.graph[masala]?.strOrNull("bab_id")?.let { data.texts.label(it, lang) }
    val place = data.browse.pathsOf(masala).firstOrNull()?.let { displayPath(it) }?.takeIf { it.isNotEmpty() }
    return listOfNotNull(bab, place?.let { bidi(it) }).takeIf { it.isNotEmpty() }?.joinToString(" · ")
}

/** عناوينُ مصادر العقدة بترتيب أوّل ظهور (نصُّ الكتاب كما سُجّل، معزولَ الاتجاه)، أو `null` بلا مصادر. */
fun sourcesOf(data: Loaded, node: BrowseTree.Node): String? =
    node.sourceIds.mapNotNull { data.graph[it]?.strOrNull("title") }.distinct()
        .takeIf { it.isNotEmpty() }?.joinToString(" · ") { bidi(it) }

/** عنوانُ قسمِ الأبناء بحسب العمق: الكتبُ، ثمّ الأبوابُ، ثمّ الفصول. */
private val LEVEL_TITLES = listOf(R.string.browse_kutub, R.string.browse_abwab)

/**
 * شاشةُ التصفّح لعقدةٍ: عند الجذر صفّا «كلّ المسائل» و«جدول المقارنة»، ثمّ الأبناءُ (كتبٌ أو أبواب) بعدد مسائلهم
 * ومصادرهم، ثمّ مسائلُ العقدة نفسها. وما لم يُربط بموضعٍ بعدُ يُسمّى كذلك في الجذر ولا يُخفى (INV-06).
 */
@Composable
fun BrowseScreen(data: Loaded, ui: UiState, babId: String, path: List<String>, go: (Screen) -> Unit, back: () -> Unit) {
    val t = data.texts
    val node = data.browse.node(babId, path)
    Page(browseTitle(data, ui.lang, babId, path), back) { pad ->
        Column(Modifier.padding(pad).padding(horizontal = Spacing.screen).verticalScroll(rememberScrollState())) {
            if (path.isNotEmpty()) {
                // سطرُ المسار: البابُ (الحزمة) > الكتابُ > البابُ الفرعيّ — بالترتيب المنطقيّ وكلُّ جزءٍ معزولُ الاتجاه
                Text((listOf(t.label(babId, ui.lang)) + path.map(::segmentTitle)).joinToString(" > ") { bidi(it) },
                    Modifier.padding(top = Spacing.s), style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            if (node == null) {
                EmptyState(stringResource(R.string.browse_empty))
            } else {
                if (path.isEmpty()) {
                    ListRow(stringResource(R.string.browse_all_masail),
                        digits(pluralResource(R.plurals.masail_count, node.count), ui.lang)) { go(Screen.Bab(babId)) }
                    ListRow(stringResource(R.string.matrix_open), stringResource(R.string.matrix_open_detail)) { go(Screen.Matrix(babId)) }
                }
                if (node.children.isNotEmpty()) {
                    Section(stringResource(LEVEL_TITLES.getOrElse(path.size) { R.string.browse_sections }))
                    node.children.forEach { child ->
                        val seg = child.segment ?: return@forEach   // الجذرُ وحده بلا مقطع، ولا يكون ابناً
                        ListRow(segmentTitle(seg), sourcesOf(data, child)?.let { stringResource(R.string.browse_sources, it) },
                            digits(pluralResource(R.plurals.masail_count, child.count), ui.lang)) { go(Screen.Browse(babId, path + seg)) }
                    }
                }
                if (node.masalaIds.isNotEmpty()) {
                    // مع أبناءٍ في الجذر: هذه مسائلُ لم تُربط بموضعٍ بعد، وتُسمّى كذلك؛ وإلا فمسائلُ العقدة
                    Section(stringResource(if (path.isEmpty() && node.children.isNotEmpty()) R.string.browse_unplaced else R.string.browse_masail))
                    node.masalaIds.forEach { id -> ListRow(t.label(id, ui.lang)) { go(Screen.Masala(id)) } }
                }
                if (node.children.isEmpty() && node.masalaIds.isEmpty()) EmptyState(stringResource(R.string.browse_empty))
                Text(stringResource(R.string.browse_hint), Modifier.padding(vertical = Spacing.m),
                    style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.outline)
            }
            Spacer(Modifier.height(Spacing.xl))
        }
    }
}
