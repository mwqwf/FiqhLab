package app.fiqhlab

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.ReadOnlyComposable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/*
 * نظامُ التصميم الواحد لـ«لباب العلم» (INV-10 · D-292): كلُّ لونٍ وخطٍّ ومسافةٍ وشكلٍ في التطبيق يُستمدّ من هنا،
 * ولا تُكتب قيمةٌ من هذه في شاشة. الهويّةُ هويّةُ **المخطوط المحقَّق** مستمدّةً من الشعار المعتمد نفسِه:
 * - **الآسيّ** (أخضرُ الشعار الغامق `#103532`): الشريطُ العلويّ والأساسيّ في الفاتح.
 * - **التذهيب** (ذهبُ القلم في الشعار): الأساسيُّ في الداكن، وجداولُ الإطار والفواصل في الوضعين.
 * - **الحُمرة** (مدادُ التحمير في المخطوطات: «مسألة»، «فصل»، «قال»): عناوينُ الأقسام وحدها.
 * - **الكاغد**: ورقٌ مائلٌ إلى خضرة الشعار لا عاجيٌّ مستعار؛ والداكنُ حبرٌ آسيٌّ لا أزرقُ ليليّ.
 * - **مدادُ المذاهب**: لونٌ ثابتٌ لكلّ مذهبٍ في شريط قوله، يتعرّفه القارئُ في كلّ مسألة. ألوانٌ متكافئةُ الثقل
 *   عمداً فلا يوحي أحدُها بترجيح (INV-12).
 * كلُّ زوجِ (نصّ/خلفية) أدناه يجتاز تباين WCAG AA (≥ 4.5)، والأرقامُ بجواره مقيسة. ⛔ لا نصَّ للمستخدم هنا (INV-11).
 */

// ── سلالمُ الهويّة ──
private val Myrtle900 = Color(0xFF061412)   // أعمقُ سطوح الداكن
private val Myrtle800 = Color(0xFF0A1A18)   // خلفيةُ الداكن
private val Myrtle700 = Color(0xFF0E2421)
private val Myrtle600 = Color(0xFF12302C)
private val Myrtle500 = Color(0xFF173A35)
private val LogoMyrtle = Color(0xFF103532)  // خلفيةُ الشعار المعتمد = الشريطُ العلويّ
private val Myrtle400 = Color(0xFF17463F)   // الأساسيُّ في الفاتح (على الكاغد 9.6)
private val Gilt = Color(0xFFE3B04B)        // ذهبُ القلم: الأساسيُّ في الداكن (9.0) ونصُّ الشريط الداكن
private val GiltRule = Color(0xFFB98A2E)    // ذهبُ الجداول والفواصل في الفاتح (زخرفٌ لا نصّ)
private val GiltInk = Color(0xFF7E5A14)     // ذهبٌ يُقرأ على الكاغد (5.6)
private val Rubric = Color(0xFFA3242E)      // الحُمرة على الكاغد (6.7)
private val RubricOnDark = Color(0xFFEE8F86) // الحُمرة على الحبر (7.6)
private val Paper = Color(0xFFF2F4EE)       // الكاغد: خلفيةُ الفاتح
private val PaperLeaf = Color(0xFFFBFCF8)   // ورقةٌ مرفوعة (بطاقة) على الكاغد

/** اللوحة الفاتحة — أدوار Material3: آسيٌّ على كاغد، والذهبُ ثانويّ. */
private val Light = lightColorScheme(
    primary = Myrtle400,                      // 9.6
    onPrimary = Color(0xFFFFFFFF),
    primaryContainer = Color(0xFFD3E5DF),
    onPrimaryContainer = Color(0xFF0B2B26),
    secondary = GiltInk,                      // 5.6
    onSecondary = Color(0xFFFFFFFF),
    secondaryContainer = Color(0xFFF1E3BF),   // مؤشّرُ التبويب المختار: ذهبٌ خفيف
    onSecondaryContainer = Color(0xFF3A2804),
    tertiary = Rubric,                        // 6.7 — الحُمرة دورٌ ثالث لا يُستعمل إلا للعناوين
    onTertiary = Color(0xFFFFFFFF),
    tertiaryContainer = Color(0xFFF8DCD8),
    onTertiaryContainer = Color(0xFF410A0E),
    background = Paper,
    onBackground = Color(0xFF1B201D),         // 14.9
    surface = Paper,
    onSurface = Color(0xFF1B201D),
    surfaceVariant = Color(0xFFE3E8E0),
    onSurfaceVariant = Color(0xFF454C47),     // 8.0
    surfaceContainerLowest = Color(0xFFFFFFFF),
    surfaceContainerLow = PaperLeaf,
    surfaceContainer = Color(0xFFEAEEE6),
    surfaceContainerHigh = Color(0xFFE3E8DF),
    surfaceContainerHighest = Color(0xFFDCE2D8),
    outline = Color(0xFF5E665F),              // نصٌّ ثانويّ 5.4
    outlineVariant = Color(0xFFD2D9CF),
    error = Color(0xFFB3261E),
    onError = Color(0xFFFFFFFF),
    errorContainer = Color(0xFFF9DEDC),
    onErrorContainer = Color(0xFF410E0B),
)

/** اللوحة الداكنة — مصمَّمةٌ لا مقلوبة: ذهبٌ على حبرٍ آسيّ. */
private val Dark = darkColorScheme(
    primary = Gilt,                           // 9.0
    onPrimary = Color(0xFF2E2000),
    primaryContainer = Color(0xFF4A3A10),
    onPrimaryContainer = Color(0xFFFBE6B4),
    secondary = Color(0xFF7FC1B3),            // آسيٌّ فاتح 8.7
    onSecondary = Color(0xFF00382F),
    secondaryContainer = Color(0xFF1E4640),   // مؤشّرُ التبويب المختار
    onSecondaryContainer = Color(0xFFC6EDE3),
    tertiary = RubricOnDark,                  // 7.6
    onTertiary = Color(0xFF4A0B10),
    tertiaryContainer = Color(0xFF5C1A1F),
    onTertiaryContainer = Color(0xFFFFDAD5),
    background = Myrtle800,
    onBackground = Color(0xFFE6E8E1),         // 14.5
    surface = Myrtle800,
    onSurface = Color(0xFFE6E8E1),
    surfaceVariant = Myrtle600,
    onSurfaceVariant = Color(0xFFAEB5AE),     // 8.5
    surfaceContainerLowest = Myrtle900,
    surfaceContainerLow = Myrtle700,
    surfaceContainer = Myrtle600,
    surfaceContainerHigh = Myrtle500,
    surfaceContainerHighest = Color(0xFF1E4640),
    outline = Color(0xFF8A938C),              // 5.7
    outlineVariant = Color(0xFF24413C),
    error = Color(0xFFFFB4AB),
    onError = Color(0xFF690005),
    errorContainer = Color(0xFF93000A),
    onErrorContainer = Color(0xFFFFDAD6),
)

/**
 * ألوانُ الهويّة التي لا دورَ لها في Material3: الشريطُ وجدولُ التذهيب والحُمرةُ ومدادُ المذاهب.
 * تُقرأ بـ`Brand.colors` داخل `FiqhTheme`.
 */
@Immutable
data class BrandColors(
    /** خلفيةُ الشريط العلويّ ونصُّه. */
    val bar: Color, val onBar: Color,
    /** جدولُ التذهيب: خطُّ الإطار والفواصل (زخرفٌ لا يحمل نصّاً). */
    val gilt: Color,
    /** الحُمرة: عناوينُ الأقسام كتحمير المخطوط. */
    val rubric: Color,
    /** مدادُ المذاهب الخمسة بترتيب `MADHHABS`، ولغيرها `other`. */
    val madhhab: Map<String, Color>, val other: Color,
    /** أرضُ الشعار: صورتُه شفّافةٌ وحلقتُها بيضاء، فتضيع على الكاغد بلا أرضها. */
    val logo: Color = LogoMyrtle,
) {
    fun ink(madhhab: String?): Color = this.madhhab[madhhab] ?: other
}

private val LightBrand = BrandColors(
    bar = LogoMyrtle, onBar = Paper,          // 12.0
    gilt = GiltRule, rubric = Rubric,
    madhhab = mapOf(
        "hanafi" to Color(0xFF2F4A8A),        // نيليّ 7.7
        "maliki" to Color(0xFF3D6B2E),        // زيتونيّ 5.7
        "shafii" to Color(0xFF0F6670),        // فيروزيّ 6.0
        "hanbali" to Color(0xFF7A3E8C),       // أرجوانيّ 6.5
        "zahiri" to Color(0xFF8A5A12),        // مُغْرَة 5.3
    ),
    other = Color(0xFF5E665F),
)

private val DarkBrand = BrandColors(
    bar = Myrtle600, onBar = Gilt,            // 7.1
    gilt = Color(0xFF9C7A33), rubric = RubricOnDark,
    madhhab = mapOf(
        "hanafi" to Color(0xFF8FA8E8),
        "maliki" to Color(0xFF9CC98A),
        "shafii" to Color(0xFF6FC7CF),
        "hanbali" to Color(0xFFCFA0DE),
        "zahiri" to Color(0xFFE2B36B),
    ),
    other = Color(0xFF8A938C),
)

private val LocalBrand = staticCompositionLocalOf { LightBrand }

/** مدخلُ ألوان الهويّة: `Brand.colors.rubric` وأخواتها. */
object Brand {
    val colors: BrandColors
        @Composable @ReadOnlyComposable get() = LocalBrand.current
}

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
 * السلّمُ الطباعيّ العربيّ بخطّ أميري (العناوين عريضة، والمتن 18/16).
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

/** المسافاتُ الموحَّدة: بدلُ القيم المبعثرة في الشاشات. */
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

/**
 * الزوايا: خمسُ درجاتٍ مشدودة كحوافّ الورق والإطار (D-292) — رقاقة 6 · حقل 8 · بطاقة 10 · لوحٌ بارز 12 ·
 * ورقةٌ سفلية 24. الاستدارةُ الكبيرة في كلّ شيءٍ تُذيب الهويّة في قالب Material العامّ.
 */
object Radius {
    val xs = RoundedCornerShape(6.dp)
    val s = RoundedCornerShape(8.dp)
    val m = RoundedCornerShape(10.dp)
    val l = RoundedCornerShape(12.dp)
    val xl = RoundedCornerShape(24.dp)
}

/** سُمكُ جدول التذهيب (خطِّ الإطار والفاصل). */
val GiltRuleWidth = 1.dp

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
    CompositionLocalProvider(LocalBrand provides if (dark) DarkBrand else LightBrand) {
        MaterialTheme(
            colorScheme = if (dark) Dark else Light,
            typography = if (lang == "ar") FiqhType else LatinType,
            shapes = FiqhShapes,
            content = content,
        )
    }
