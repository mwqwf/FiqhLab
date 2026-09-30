package app.fiqhlab

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp

/*
 * نظامُ التصميم الواحد لـFiqhLab (INV-10): كلُّ لونٍ وخطٍّ ومسافةٍ وشكلٍ في التطبيق يُستمدّ من هنا،
 * ولا تُكتب قيمةٌ من هذه في شاشة. الهويّةُ مأخوذةٌ من الأيقونة: أخضرُ داكنٌ هادئ، وذهبيٌّ للّمسات.
 * كلُّ زوجِ (نصّ/خلفية) أدناه يجتاز تباين WCAG AA (≥ 4.5)، والنسبةُ المحسوبةُ مكتوبةٌ بجواره.
 * ⛔ لا نصَّ للمستخدم في هذا الملفّ (INV-11).
 */

/** اللوحة الفاتحة — أدوار Material3. */
private val Light = lightColorScheme(
    primary = Color(0xFF1E5B4F),              // على الأبيض 7.9
    onPrimary = Color(0xFFFFFFFF),
    primaryContainer = Color(0xFFD5E8E1),
    onPrimaryContainer = Color(0xFF0F2E28),   // 11.4
    secondary = Color(0xFF8A6A1F),            // ذهبيٌّ للّمسات؛ على السطح 4.7 — لا للنصّ الصغير
    onSecondary = Color(0xFFFFFFFF),
    secondaryContainer = Color(0xFFF3E6C4),
    onSecondaryContainer = Color(0xFF2E2200),
    background = Color(0xFFFAF7F0),
    onBackground = Color(0xFF1C1B18),         // 16.1
    surface = Color(0xFFFAF7F0),
    onSurface = Color(0xFF1C1B18),            // 16.1
    surfaceVariant = Color(0xFFF1ECE0),
    onSurfaceVariant = Color(0xFF4A4741),     // 8.7
    surfaceContainerLowest = Color(0xFFFFFFFF),
    surfaceContainerLow = Color(0xFFF6F2E9),
    surfaceContainer = Color(0xFFF1ECE0),
    surfaceContainerHigh = Color(0xFFEBE6DA),
    surfaceContainerHighest = Color(0xFFE5E0D4),
    outline = Color(0xFF6B665C),              // نصٌّ ثانويّ 5.3
    outlineVariant = Color(0xFFD6D0C3),
    error = Color(0xFFB3261E),                // 6.1
    onError = Color(0xFFFFFFFF),
    errorContainer = Color(0xFFF9DEDC),
    onErrorContainer = Color(0xFF410E0B),
)

/** اللوحة الداكنة — الأدوارُ نفسُها بقيمٍ مصمَّمةٍ لا مقلوبةٍ آلياً. */
private val Dark = darkColorScheme(
    primary = Color(0xFF8FD1BE),              // على الخلفية 10.5
    onPrimary = Color(0xFF00382E),            // 7.5
    primaryContainer = Color(0xFF1E4A40),
    onPrimaryContainer = Color(0xFFCFE9DF),   // 7.8
    secondary = Color(0xFFD9B45A),            // 9.3
    onSecondary = Color(0xFF2E2200),
    secondaryContainer = Color(0xFF4A3A10),
    onSecondaryContainer = Color(0xFFF3E6C4),
    background = Color(0xFF0F1614),
    onBackground = Color(0xFFE6E2D9),         // 14.2
    surface = Color(0xFF0F1614),
    onSurface = Color(0xFFE6E2D9),            // 14.2
    surfaceVariant = Color(0xFF1A2220),
    onSurfaceVariant = Color(0xFFB8B2A6),     // 8.7
    surfaceContainerLowest = Color(0xFF0A100E),
    surfaceContainerLow = Color(0xFF141C1A),
    surfaceContainer = Color(0xFF1A2220),
    surfaceContainerHigh = Color(0xFF222B28),
    surfaceContainerHighest = Color(0xFF2B3431),
    outline = Color(0xFF9A958B),              // 6.2
    outlineVariant = Color(0xFF3A423F),
    error = Color(0xFFFFB4AB),                // 10.8
    onError = Color(0xFF690005),
    errorContainer = Color(0xFF93000A),
    onErrorContainer = Color(0xFFFFDAD6),
)

/**
 * الخطُّ العربيّ المضمَّن: Noto Naskh Arabic (رخصة OFL، نصُّها في `assets/licenses/`)، بوزنين فقط،
 * مقلَّصاً إلى العربية والأرقام والترقيم (نحو 143 ك.ب للوزنين). ما ليس فيه — كاللاتينية — يأخذه
 * النظامُ من خطّه تلقائياً، فلا يُشحن خطٌّ لاتينيٌّ ثانٍ (الخفّة).
 */
val Naskh = FontFamily(
    Font(R.font.noto_naskh_arabic_regular, FontWeight.Normal),
    Font(R.font.noto_naskh_arabic_bold, FontWeight.Bold),
)

/** السلّمُ الطباعيّ: سلّمُ Material نفسُه بالخطّ العربيّ، ولا حجمَ يُكتب في شاشة. */
val FiqhType: Typography = Typography().let { t ->
    fun TextStyle.naskh() = copy(fontFamily = Naskh)
    Typography(
        displayLarge = t.displayLarge.naskh(), displayMedium = t.displayMedium.naskh(), displaySmall = t.displaySmall.naskh(),
        headlineLarge = t.headlineLarge.naskh(), headlineMedium = t.headlineMedium.naskh(), headlineSmall = t.headlineSmall.naskh(),
        titleLarge = t.titleLarge.naskh().copy(fontWeight = FontWeight.Bold),
        titleMedium = t.titleMedium.naskh().copy(fontWeight = FontWeight.Bold),
        titleSmall = t.titleSmall.naskh().copy(fontWeight = FontWeight.Bold),
        bodyLarge = t.bodyLarge.naskh(), bodyMedium = t.bodyMedium.naskh(), bodySmall = t.bodySmall.naskh(),
        labelLarge = t.labelLarge.naskh(), labelMedium = t.labelMedium.naskh(), labelSmall = t.labelSmall.naskh(),
    )
}

/**
 * سلّمُ الواجهة اللاتينية: السلّمُ نفسُه بخطّ النظام وبالثخانة نفسِها للعناوين. ⚠️ لا يُفرض النسخ
 * على الإنجليزية: فيه علاماتُ ترقيمٍ وأرقام، فكانت «Hanafis: prohibited» تُرسم بنقطتَي النسخ
 * وأرقامِه وسط حروف Roboto (لقطة masala_en 2026-09-30). والمقتطفُ العربيُّ فيها يأخذه النظامُ من خطّه.
 */
val LatinType: Typography = Typography().let { t ->
    fun TextStyle.bold() = copy(fontWeight = FontWeight.Bold)
    t.copy(titleLarge = t.titleLarge.bold(), titleMedium = t.titleMedium.bold(), titleSmall = t.titleSmall.bold())
}

/** المسافاتُ الموحَّدة: بدلُ القيم المبعثرة (4/6/8/10/12/16/20/24.dp) في الشاشات. */
object Spacing {
    /** بين سطرين متلاصقين في جدول (صفّ المقارنة، حقل إدخال). */
    val xxs = 2.dp
    val xs = 4.dp
    val s = 8.dp
    val m = 12.dp
    val l = 16.dp
    val xl = 24.dp
}

/** الأشكال: زوايا مستديرةٌ هادئة، من الشريحة إلى البطاقة. */
val FiqhShapes = Shapes(
    extraSmall = RoundedCornerShape(4.dp),
    small = RoundedCornerShape(8.dp),
    medium = RoundedCornerShape(12.dp),
    large = RoundedCornerShape(16.dp),
    extraLarge = RoundedCornerShape(24.dp),
)

/** السمةُ الوحيدة للتطبيق ولقطاته: الفاتحُ والداكنُ يتبعان النظام، والسلّمُ الطباعيُّ يتبع لغة الواجهة. */
@Composable
fun FiqhTheme(dark: Boolean = isSystemInDarkTheme(), lang: String = "ar", content: @Composable () -> Unit) =
    MaterialTheme(
        colorScheme = if (dark) Dark else Light,
        typography = if (lang == "ar") FiqhType else LatinType,
        shapes = FiqhShapes,
        content = content,
    )
