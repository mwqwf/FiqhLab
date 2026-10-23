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
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/*
 * نظامُ التصميم الواحد لـFiqhLab (INV-10 · D-173): كلُّ لونٍ وخطٍّ ومسافةٍ وشكلٍ في التطبيق يُستمدّ من هنا،
 * ولا تُكتب قيمةٌ من هذه في شاشة. الهويّةُ هويّةُ عائلة تطبيقات المالك («مصحفك» و«منبر»): **حبرٌ ليليّ
 * وذهبٌ وفيروزيّ** وخطُّ أميري — فيعرف مستخدمُ أحدها الآخرَ من نظرة. كلُّ زوجِ (نصّ/خلفية) أدناه يجتاز
 * تباين WCAG AA (≥ 4.5). ⛔ لا نصَّ للمستخدم في هذا الملفّ (INV-11).
 */

// ── سلالمُ الهويّة الثلاثة (القيمُ نفسُها في «مصحفك» و«منبر») ──
private val Ink900 = Color(0xFF01050B)
private val Ink800 = Color(0xFF020E1D)   // خلفيةُ الوضع الداكن
private val Ink700 = Color(0xFF031623)
private val Ink600 = Color(0xFF05232C)
private val Ink500 = Color(0xFF072A33)
private val Gold400 = Color(0xFFF4BB44)  // الأساسيُّ في الداكن
private val Gold900 = Color(0xFF885618)  // الثانويُّ (الذهبيّ) في الفاتح
private val Gem500 = Color(0xFF025864)   // الأساسيُّ (الفيروزيّ) في الفاتح
private val Ivory = Color(0xFFF8F6F1)    // خلفيةُ الفاتح: عاجيٌّ كورق المصحف
private val PositiveOnDark = Color(0xFF67AF96)
private val BlueBrand = Color(0xFF14405E)

/** اللوحة الفاتحة — أدوار Material3. */
private val Light = lightColorScheme(
    primary = Gem500,                         // على العاجيّ 8.6
    onPrimary = Color(0xFFFFFFFF),
    primaryContainer = Color(0xFFD2E9EB),
    onPrimaryContainer = Color(0xFF02333A),   // 10.9
    secondary = Gold900,                      // 5.6 — للّمسات والعناوين الثانوية
    onSecondary = Color(0xFFFFFFFF),
    secondaryContainer = Color(0xFFF6E6C2),
    onSecondaryContainer = Color(0xFF3A2404),
    tertiary = BlueBrand,
    onTertiary = Color(0xFFFFFFFF),
    tertiaryContainer = Color(0xFFDCE7F2),
    onTertiaryContainer = Color(0xFF0B2436),
    background = Ivory,
    onBackground = Color(0xFF1A1A17),         // 15.6
    surface = Ivory,
    onSurface = Color(0xFF1A1A17),
    surfaceVariant = Color(0xFFEDE9E0),
    onSurfaceVariant = Color(0xFF45443F),     // 8.9
    surfaceContainerLowest = Color(0xFFFFFFFF),
    surfaceContainerLow = Color(0xFFF3F0EA),
    surfaceContainer = Color(0xFFEEEAE2),
    surfaceContainerHigh = Color(0xFFE8E3D9),
    surfaceContainerHighest = Color(0xFFE2DDD2),
    outline = Color(0xFF6E6B63),              // نصٌّ ثانويّ 5.0
    outlineVariant = Color(0xFFD4CFC4),
    error = Color(0xFFB3261E),                // 6.1
    onError = Color(0xFFFFFFFF),
    errorContainer = Color(0xFFF9DEDC),
    onErrorContainer = Color(0xFF410E0B),
)

/** اللوحة الداكنة — الأدوارُ نفسُها بقيمٍ مصمَّمةٍ لا مقلوبةٍ آلياً: ذهبٌ على حبر. */
private val Dark = darkColorScheme(
    primary = Gold400,                        // على الحبر 11.2
    onPrimary = Color(0xFF3A2A00),            // 7.6
    primaryContainer = Color(0xFF4A3A10),
    onPrimaryContainer = Color(0xFFFDE7B0),   // 8.9
    secondary = PositiveOnDark,               // 7.2
    onSecondary = Color(0xFF00382A),
    secondaryContainer = Color(0xFF0F3A33),
    onSecondaryContainer = Color(0xFFBFE9D9),
    tertiary = Color(0xFF90B8F8),
    onTertiary = Color(0xFF0B2436),
    tertiaryContainer = Color(0xFF1E3A52),
    onTertiaryContainer = Color(0xFFD6E4F7),
    background = Ink800,
    onBackground = Color(0xFFE8E4DA),         // 15.9
    surface = Ink800,
    onSurface = Color(0xFFE8E4DA),
    surfaceVariant = Ink600,
    onSurfaceVariant = Color(0xFFB5B1A7),     // 8.8
    surfaceContainerLowest = Ink900,
    surfaceContainerLow = Ink700,
    surfaceContainer = Ink600,
    surfaceContainerHigh = Ink500,
    surfaceContainerHighest = Color(0xFF0E3640),
    outline = Color(0xFF9A968C),              // 6.0
    outlineVariant = Color(0xFF1E3A42),
    error = Color(0xFFFFB4AB),                // 10.5
    onError = Color(0xFF690005),
    errorContainer = Color(0xFF93000A),
    onErrorContainer = Color(0xFFFFDAD6),
)

/**
 * الخطُّ العربيّ المضمَّن: **أميري** (رخصة OFL، نصُّها في `assets/licenses/Amiri-OFL.txt`) — خطُّ «مصحفك»
 * و«منبر» نفسُه — بوزنين، مقلَّصاً إلى العربية والأرقام والترقيم وميزاتِ التشكيل القياسية (نحو 232 ك.ب
 * للوزن بدل 440). ما ليس فيه — كاللاتينية — يأخذه النظامُ من خطّه تلقائياً (الخفّة).
 */
val Amiri = FontFamily(
    Font(R.font.amiri, FontWeight.Normal),
    Font(R.font.amiri_bold, FontWeight.Bold),
)

/**
 * السلّمُ الطباعيّ العربيّ: سلّمُ «مصحفك» نفسُه بخطّ أميري (العناوين عريضة، والمتن 18/16).
 * ⛔ بلا `lineHeight` ثابت: أميري عالي الحركات، والارتفاعُ الثابتُ يقصّ الشدّةَ والضمّة.
 */
val FiqhType: Typography = Typography().let { t ->
    fun TextStyle.amiri(size: Int, bold: Boolean = false) = copy(
        fontFamily = Amiri, fontSize = size.sp, lineHeight = TextUnit.Unspecified,
        fontWeight = if (bold) FontWeight.Bold else FontWeight.Normal,
    )
    Typography(
        displayLarge = t.displayLarge.amiri(48, bold = true), displayMedium = t.displayMedium.amiri(40, bold = true),
        displaySmall = t.displaySmall.amiri(36, bold = true),
        headlineLarge = t.headlineLarge.amiri(32, bold = true), headlineMedium = t.headlineMedium.amiri(28, bold = true),
        headlineSmall = t.headlineSmall.amiri(24, bold = true),
        titleLarge = t.titleLarge.amiri(22, bold = true), titleMedium = t.titleMedium.amiri(18, bold = true),
        titleSmall = t.titleSmall.amiri(15, bold = true),
        bodyLarge = t.bodyLarge.amiri(18), bodyMedium = t.bodyMedium.amiri(16), bodySmall = t.bodySmall.amiri(13),
        labelLarge = t.labelLarge.amiri(15, bold = true), labelMedium = t.labelMedium.amiri(13), labelSmall = t.labelSmall.amiri(11),
    )
}

/**
 * سلّمُ الواجهة اللاتينية: السلّمُ نفسُه بخطّ النظام وبالثخانة نفسِها للعناوين. ⚠️ لا يُفرض أميري على
 * الإنجليزية: علاماتُ ترقيمه وأرقامُه وسط حروف Roboto تبدو غريبة (لقطة masala_en 2026-09-30).
 * والمقتطفُ العربيُّ فيها يأخذه النظامُ من خطّه.
 */
val LatinType: Typography = Typography().let { t ->
    fun TextStyle.bold() = copy(fontWeight = FontWeight.Bold)
    t.copy(headlineSmall = t.headlineSmall.bold(), titleLarge = t.titleLarge.bold(),
        titleMedium = t.titleMedium.bold(), titleSmall = t.titleSmall.bold())
}

/** المسافاتُ الموحَّدة (سلّمُ «مصحفك»): بدلُ القيم المبعثرة في الشاشات. */
object Spacing {
    /** بين سطرين متلاصقين في جدول (صفّ المقارنة، حقل إدخال). */
    val xxs = 2.dp
    val xs = 4.dp
    val s = 8.dp
    val m = 12.dp
    val l = 16.dp
    val xl = 24.dp
    val xxl = 32.dp

    /** الحافةُ الجانبية لمحتوى أيّ شاشة. */
    val screen = l

    /** أقلُّ مساحةِ لمسٍ لأيّ عنصرٍ يُنقر (معيار الوصول). */
    val touch = 48.dp
}

/** الزوايا: خمسُ درجات — رقاقة 8 · حقل 12 · بطاقة 16 · لوحٌ بارز 20 · ورقةٌ سفلية 28. */
object Radius {
    val xs = RoundedCornerShape(8.dp)
    val s = RoundedCornerShape(12.dp)
    val m = RoundedCornerShape(16.dp)
    val l = RoundedCornerShape(20.dp)
    val xl = RoundedCornerShape(28.dp)
}

/** الدرجاتُ نفسُها في `MaterialTheme.shapes` فتأخذها مكوّنات Material تلقائياً. */
val FiqhShapes = Shapes(
    extraSmall = Radius.xs,
    small = Radius.s,
    medium = Radius.m,
    large = Radius.l,
    extraLarge = Radius.xl,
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
