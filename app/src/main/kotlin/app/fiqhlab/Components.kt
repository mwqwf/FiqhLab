package app.fiqhlab

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CenterAlignedTopAppBar
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.painter.Painter
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp

/*
 * المكوّناتُ المشتركة (D-173): الهيكلُ والبطاقاتُ والصفوفُ على نمط «مصحفك» و«منبر»، فلا تُبنى في كلّ شاشةٍ
 * على حدة. ⛔ لا نصَّ للمستخدم هنا إلا من الموارد (INV-11)، ولا لونَ ولا مسافةَ إلا من `Theme.kt`.
 */

/**
 * الشريطُ العلويّ الموحّد: عنوانٌ في الوسط، وسهمُ رجوعٍ في الشاشات غير الجذرية (ينعكس مع الاتجاه).
 * لونُه لونُ الهويّة كما في «منبر»: الأساسيُّ بنصٍّ أبيض في الفاتح، وسطحٌ داكنٌ بنصٍّ ذهبيّ في الداكن.
 */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AppBar(title: String, back: (() -> Unit)? = null, actions: @Composable () -> Unit = {}) {
    val dark = MaterialTheme.colorScheme.surface.let { it.red + it.green + it.blue < 1.5f }
    val container = if (dark) MaterialTheme.colorScheme.surfaceContainer else MaterialTheme.colorScheme.primary
    val content = if (dark) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onPrimary
    CenterAlignedTopAppBar(
        title = { Text(title, style = MaterialTheme.typography.titleLarge, maxLines = 1, overflow = TextOverflow.Ellipsis) },
        navigationIcon = {
            if (back != null) IconButton(back) {
                Icon(painterResource(R.drawable.ic_arrow_back), contentDescription = stringResource(R.string.back))
            }
        },
        actions = { actions() },
        colors = TopAppBarDefaults.centerAlignedTopAppBarColors(
            containerColor = container, titleContentColor = content,
            navigationIconContentColor = content, actionIconContentColor = content,
        ),
    )
}

/** صفحةٌ كاملة: شريطٌ علويٌّ بعنوانها وسهمِ رجوع، ومحتوًى مزاحٌ عنه. تستعملها الشاشاتُ غيرُ الجذرية. */
@Composable
fun Page(title: String, back: (() -> Unit)?, content: @Composable (PaddingValues) -> Unit) {
    Scaffold(topBar = { AppBar(title, back) }) { pad -> content(pad) }
}

/** عنوانُ مجموعةٍ في الإعدادات وغيرها (نمط «مصحفك»): صغيرٌ بلون الهويّة ودلالةُ عنوانٍ لقارئ الشاشة. */
@Composable
fun GroupTitle(text: String) = Text(
    text, Modifier.padding(top = Spacing.l, bottom = Spacing.xs).semantics { heading() },
    style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary,
)

/**
 * بطاقةُ قسمٍ مربّعة (نمط «مصحفك» `SectionCard` و«منبر» `SectionCard`): أيقونةٌ بلون الهويّة، وعنوانٌ في
 * الوسط، وسطرُ حالٍ أو عدد. خلفيتُها تدرّجٌ هادئ من حاوية الثانويّ إلى السطح، وزاويتُها «لوحٌ بارز».
 * تُعرض اثنتان في الصفّ (`SectionGrid`).
 */
@Composable
fun SectionCard(title: String, status: String?, icon: Painter?, modifier: Modifier = Modifier, onClick: () -> Unit) {
    val c = MaterialTheme.colorScheme
    Card(
        onClick = onClick, modifier = modifier.heightIn(min = 132.dp), shape = Radius.l,
        colors = CardDefaults.cardColors(containerColor = c.surfaceContainerLow),
    ) {
        Column(
            Modifier.fillMaxWidth().heightIn(min = 132.dp)
                .background(Brush.horizontalGradient(listOf(c.secondaryContainer.copy(alpha = 0.55f), c.surfaceContainerHigh)))
                .padding(Spacing.m + Spacing.xxs),
            horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center,
        ) {
            if (icon != null) {
                Icon(icon, contentDescription = null, Modifier.size(32.dp), tint = c.primary)
                Spacer(Modifier.height(Spacing.s))
            }
            Text(title, style = MaterialTheme.typography.titleMedium, textAlign = TextAlign.Center, maxLines = 3)  // «Fasting and Spiritual Retreat» تحتاج ثلاثة أسطر؛ بسطرين قُطعت «Retreat» بلا علامة
            if (status != null) Text(status, Modifier.padding(top = Spacing.xs), style = MaterialTheme.typography.labelMedium,
                color = c.primary, textAlign = TextAlign.Center)
        }
    }
}

/** شبكةُ بطاقاتٍ بعمودين — كما في «مصحفك»: صفوفُ `Row` بوزنٍ متساوٍ، والفرديّةُ يُكمل صفَّها فراغ. */
@Composable
fun <T> SectionGrid(items: List<T>, card: @Composable (T, Modifier) -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(Spacing.m)) {
        items.chunked(2).forEach { pair ->
            Row(horizontalArrangement = Arrangement.spacedBy(Spacing.m)) {
                pair.forEach { card(it, Modifier.weight(1f)) }
                if (pair.size == 1) Spacer(Modifier.weight(1f))
            }
        }
    }
}

/**
 * صفُّ قائمةٍ يُنقر (نمط «منبر» `SettingsTile` و«مصحفك» `MoreRow`): عنوانٌ وتفصيلٌ اختياريّ، وبارتفاع
 * لمسٍ لا يقلّ عن 48dp، ودورُ زرٍّ لقارئ الشاشة، وفاصلٌ تحته.
 */
@Composable
fun ListRow(title: String, detail: String? = null, trailing: String? = null, onClick: (() -> Unit)? = null) {
    Row(
        Modifier.fillMaxWidth().heightIn(min = Spacing.touch)
            .let { m -> if (onClick != null) m.clickable(role = Role.Button, onClick = onClick) else m }
            .padding(vertical = Spacing.m),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(Modifier.weight(1f)) {
            Text(title, style = MaterialTheme.typography.bodyLarge)
            if (detail != null) Text(detail, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        if (trailing != null) {
            Spacer(Modifier.width(Spacing.s))
            Text(trailing, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.primary)
        }
    }
    HorizontalDivider(color = MaterialTheme.colorScheme.outlineVariant)
}

/** حالةٌ فارغة (نمط التطبيقين): عنوانٌ وتفصيلٌ في وسط الشاشة. */
@Composable
fun EmptyState(title: String, detail: String? = null) {
    Column(Modifier.fillMaxWidth().padding(Spacing.xxl), horizontalAlignment = Alignment.CenterHorizontally) {
        Text(title, style = MaterialTheme.typography.titleLarge, textAlign = TextAlign.Center)
        if (detail != null) Text(detail, Modifier.padding(top = Spacing.s), style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant, textAlign = TextAlign.Center)
    }
}

/** شريطُ تنبيهٍ هادئ (كأشرطة «منبر»): خلفيةٌ خفيفة من لون الحاوية، وزاويةُ حقل. */
@Composable
fun NoticeBar(text: String, error: Boolean = false) {
    val c = MaterialTheme.colorScheme
    Box(
        Modifier.fillMaxWidth()
            .background(if (error) c.errorContainer else c.secondaryContainer.copy(alpha = 0.5f), Radius.s)
            .padding(horizontal = Spacing.m, vertical = Spacing.s),
    ) {
        Text(text, style = MaterialTheme.typography.bodySmall, color = if (error) c.onErrorContainer else c.onSurface)
    }
}

/**
 * الأرقامُ بلغة الواجهة: في العربية أرقامٌ عربيّةٌ مشرقيّة وعلامةُ النسبة «٪»، وفي غيرها كما هي.
 * ⛔ لا تُطبَّق على معرّفٍ أو رمزٍ تقنيّ، بل على ما يقرؤه المستخدم (الصفحة، النسبة، العدد).
 */
fun digits(s: String, lang: String): String =
    if (lang != "ar") s else buildString(s.length) {
        for (ch in s) append(
            when (ch) {
                in '0'..'9' -> '٠' + (ch - '0')
                '%' -> '٪'
                else -> ch
            }
        )
    }
