package app.fiqhlab

import android.app.Activity
import android.content.Context
import android.content.ContextWrapper
import android.content.res.Configuration
import android.content.res.Resources
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.layout.Box
import androidx.compose.material3.MaterialTheme
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.LayoutDirection
import app.fiqhlab.engine.Capabilities
import app.fiqhlab.engine.Plan
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.util.Locale

/** أسماء الأصول المكتشفة في الجذر، يعاد استعمالها دون تغيير معيار قبول الحزمة. */
internal val LocalBundledPackNames = staticCompositionLocalOf<List<String>?> { null }

open class MainActivity : ComponentActivity() {
    /** حد قراءة صغير لاختبار مسار النشاط مع قيد سرد الأصول في Robolectric. */
    protected open fun bundledPackNames(ctx: Context): List<String> = Packs.available(ctx)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val prefs = Prefs(this)
        val app = applicationContext
        // edge-to-edge إلزاميٌّ مع targetSdk 36 على Android 15+: الخلفيةُ تُرسم تحت الأشرطة،
        // والمحتوى يُزاح عنها بـ`safeDrawingPadding` في `FiqhApp` فلا يقع «رجوع» تحت شريط الحالة.
        enableEdgeToEdge()
        setContent {
            // تحميلُ الحزمة وتحقّقُ بصمتها وبناءُ الفهرس خارج الخيط الرئيسيّ: كان في onCreate قبل أوّل إطار،
            // وحزمةُ dev وحدها (98 ك.ب) تأخذ نحو 90 م.ث باردةً على JVM المكتب — أضعافَ إطارٍ واحد، وحزمةُ
            // الفرائض أكبر بكثير (تدقيق Play 2026-09-30، الملاحظة 45). وبلا شبكة كما كان (INV-07).
            var loaded by remember { mutableStateOf<Result<Loaded>?>(null) }
            var names by remember { mutableStateOf<List<String>?>(null) }
            LaunchedEffect(Unit) {
                val result = withContext(Dispatchers.Default) { runCatching {
                    val all = bundledPackNames(app)
                    all to Packs.loadBundled(app, all, prefs.pack)
                } }
                names = result.getOrNull()?.first
                loaded = result.map { it.second }
            }
            FiqhTheme {
                Surface(Modifier.fillMaxSize()) {
                    when (val r = loaded) {
                        // حالةُ تحميلٍ خفيفة: مؤشّرٌ وحده بلا نصّ
                        null -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
                        else -> r.fold(
                            onSuccess = { CompositionLocalProvider(LocalBundledPackNames provides names) { FiqhApp(it, prefs) } },
                            // ⛔ لا رسالة استثناءٍ خام للمستخدم (INV-11): النصّ مفتاحٌ بلغتيه
                            onFailure = {
                                Text(stringResource(R.string.pack_load_error),
                                    Modifier.safeDrawingPadding().padding(Spacing.xl))
                            },
                        )
                    }
                }
            }
        }
    }

    /**
     * مزامنةُ الاشتراك عند العودة إلى الواجهة — للمشترك أو لشراءٍ لم يُقَرّ به وحدهما ([Billing.needsSync]):
     * فيُقَرّ بالشراء قبل أن يستردّه Play بعد ثلاثة أيام، ويُسحب ما أُلغي أو استُردّ ولو لم تُفتح شاشة
     * الاشتراك (تدقيق Play 2026-09-30، الملاحظة 29). والمجانيُّ لا يمسّ خدمة Play (INV-07).
     */
    override fun onResume() {
        super.onResume()
        val prefs = Prefs(this)
        if (Billing.needsSync(prefs)) runCatching { Billing.get(this).refresh(prefs) }
    }
}

/** حالة الواجهة العامة: اللغة والعدسة والمذهب (تُحفظ فوراً). */
class UiState(val prefs: Prefs) {
    var lang by mutableStateOf(prefs.lang)
    var lens by mutableStateOf(prefs.lens)
    var madhhab by mutableStateOf(prefs.madhhab)
    var onboarded by mutableStateOf(prefs.onboarded)

    /** الخطة حالةٌ تُقرأ منها الشاشات: الشراء أو انتهاؤه يظهر فوراً (M7.1). */
    var plan by mutableStateOf(prefs.plan)

    /** العدسة المسموحة بالخطة الحالية: المجاني لا يفتح «متقدم» و«متخصص» ولو كانت محفوظة. */
    val allowedLens: String
        get() = if (Capabilities.lensAllowed(plan, lens)) lens else Capabilities.LENSES[1]

    /** هل هذه العدسة متاحة بخطة المستخدم؟ */
    fun canUse(lens: String) = Capabilities.lensAllowed(plan, lens)

    var learnerRevision by mutableStateOf(0L); private set

    /** بعد استرجاع نسخةٍ احتياطية: تُقرأ التفضيلات من جديد فتظهر على الشاشة. */
    fun reload() {
        learnerRevision++
        lang = prefs.lang
        lens = prefs.lens
        madhhab = prefs.madhhab
        plan = prefs.plan
    }
}

/**
 * سياق مترجم للغة التطبيق (L5)، مستقل عن لغة الجهاز.
 * ⛔ غلافٌ حول السياق الأصليّ يستبدل الموارد وحدها، لا `createConfigurationContext` مباشرةً:
 * ذاك يعيد `ContextImpl` ليس نشاطاً، فكان زرّ الشراء لا يعمل، و`startActivity` (التصدير، وإدارة
 * الاشتراك، ورابط الخصوصية) يُسقط التطبيق أو يفشل بصمت (تدقيق Play 2026-09-30).
 * والغلافُ يمرّر `startActivity` إلى النشاط نفسه، و[findActivity] يصل إليه لـ`launchBillingFlow`.
 */
fun Context.localized(lang: String): Context {
    val conf = Configuration(resources.configuration)
    conf.setLocale(Locale.forLanguageTag(lang))
    val res = createConfigurationContext(conf).resources
    return object : ContextWrapper(this) {
        override fun getResources(): Resources = res
    }
}

/** النشاطُ تحت أغلفة السياق (أو null خارج نشاطٍ، كما في لقطات Robolectric). */
fun Context.findActivity(): Activity? =
    generateSequence(this) { (it as? ContextWrapper)?.baseContext }.filterIsInstance<Activity>().firstOrNull()

sealed interface Screen {
    data object Tabs : Screen
    data class Bab(val id: String) : Screen
    /** التصفّحُ بالكتاب والباب (§٣-ز): عقدةٌ من شجرة المواضع تحت بابٍ؛ `path` فارغٌ للجذر، ثمّ الكتابُ ثمّ البابُ الفرعيّ. */
    data class Browse(val babId: String, val path: List<String> = emptyList()) : Screen
    /** جدولُ المقارنة بين المذاهب لبابٍ (M10 · D-177): صفوفٌ المسائل وأعمدةٌ المذاهب الخمسة. */
    data class Matrix(val babId: String) : Screen
    data class Masala(val id: String) : Screen
    data class Lab(val masalaId: String?, val targeted: Boolean = false, val seed: Int? = null) : Screen {
        // لكل زيارة جلسة عابرة مستقلة، حتى إن تطابقت وسائط زيارتين متداخلتين.
        internal val routeKey = Any()
    }
    data object Faraid : Screen
    /** معالجُ حساب المواريث (MW.7 · D-285): أربعُ خطواتٍ ووصفٌ حرّ ومصفوفةٌ رباعيّة — في بناء المطوّر وحده (D-041). */
    data object Mirath : Screen
    /** حاسبةُ الزكاة (§ك · D-199): في بناء المطوّر وحده بإنذار «تجريبي». */
    data object Zakat : Screen
    data object Pro : Screen
}

/** التبويبات الأربعة: وسمٌ وأيقونةٌ مرسومةٌ يدوياً في `res/drawable`. */
private val TABS = listOf(
    R.string.tab_reference to R.drawable.ic_nav_reference,
    R.string.tab_lab to R.drawable.ic_nav_lab,
    R.string.tab_level to R.drawable.ic_nav_level,
    R.string.tab_settings to R.drawable.ic_nav_settings,
)

@Composable
fun FiqhApp(data: Loaded, prefs: Prefs) {
    val ui = remember(prefs) { UiState(prefs) }
    // الخطةُ كما يحكم بها آخرُ استعلامٍ لـPlay (ومنه مزامنةُ onResume) تصل كلَّ الشاشات فوراً
    val synced by Billing.planChanges.collectAsState()
    LaunchedEffect(synced) { synced?.let { ui.plan = it } }
    val base = LocalContext.current
    val ctx = remember(ui.lang) { base.localized(ui.lang) }
    val dir = if (ui.lang == "ar") LayoutDirection.Rtl else LayoutDirection.Ltr // اتجاه الواجهة يتبع اللغة (M6.9)
    // ‏`stringResource` تقرأ من `LocalResources` منذ Compose 1.8 لا من `LocalContext`، فبلا هذا
    // السطر تبقى النصوص الثابتة بلغة الجهاز وتتبدّل الديناميكية وحدها (واجهةٌ مختلطة).
    CompositionLocalProvider(LocalContext provides ctx, LocalResources provides ctx.resources,
            LocalLayoutDirection provides dir) {
        // السلّمُ الطباعيُّ يتبع لغة الواجهة (النسخ للعربية، وخطُّ النظام للّاتينية)، والألوانُ نفسُها
        FiqhTheme(lang = ui.lang) {
            // الإزاحةُ عن أشرطة النظام (والقاطعةِ ولوحةِ المفاتيح) مرّةً واحدةً هنا لكلّ الشاشات
            Column(Modifier.safeDrawingPadding()) {
                if (ui.onboarded) AppBody(data, ui) else Onboarding(data, ui)
            }
        }
    }
}

@Composable
internal fun AppBody(data: Loaded, ui: UiState) {
    val reportDraft = rememberReportDraft(data, ui.prefs)
    // نستعيد وجهة البلاغ وحدها؛ لا درجات ولا فهارس ولا طلب تحضير محفوظ.
    var stack by remember { mutableStateOf(reportDraft.current()?.let {
        listOf<Screen>(Screen.Tabs, Screen.Masala(it.ref))
    } ?: listOf(Screen.Tabs)) }
    var tab by remember { mutableStateOf(0) }
    // يبقى بحث المرجع وموضعه عند فتح مسألة والرجوع؛ تبديل السياق يلغي الحالة القديمة كلها.
    // هوية Loaded مقصودة: قد يتبدل الرسم مع بقاء بيانات البيان نفسها.
    val referencePosition = remember(data, ui.lang, ui.prefs.pack, tab) { ReferencePosition() }
    val go: (Screen) -> Unit = { reportDraft.clear(); stack = stack + it }
    val back: () -> Unit = { if (stack.size > 1) { reportDraft.clear(); stack = stack.dropLast(1) } }
    BackHandler(stack.size > 1) { back() }
    if (data.manifest.dev) DevBanner()
    // تبقى حالة مسارات المختبر الحية دون عرض أثناء قراءة مرجعها؛ لا درجات محفوظة ولا إعادة
    // للتحضير. حذف المسار أو تبديل سياقه يتخلص من جلسته.
    stack.filterIsInstance<Screen.Lab>().forEach { route ->
        key(route.routeKey) {
            LabScreen(data, ui, route.masalaId, route.targeted,
                { next -> if (stack.last() === route) go(next) },
                { if (stack.last() === route) back() }, seed = route.seed,
                active = stack.last() === route, isCurrent = { stack.last() === route })
        }
    }
    when (val s = stack.last()) {
        is Screen.Bab -> BabScreen(data, ui, s.id, go, back)
        is Screen.Browse -> BrowseScreen(data, ui, s.babId, s.path, go, back)
        is Screen.Matrix -> BabMatrixScreen(data, ui, s.babId, go, back)
        is Screen.Masala -> MasalaScreen(data, ui, s.id,
            { next -> if (stack.last() === s) go(next) },
            { if (stack.last() === s) back() }, reportDraft = reportDraft, isCurrent = { stack.last() === s })
        is Screen.Lab -> Unit // يُعرض أعلاه بعمر يطابق بقاء هذا المسار في المكدس.
        Screen.Faraid -> FaraidScreen(ui, back = back)
        Screen.Mirath -> MirathScreen(data, ui, go = go, back = back)
        // ⛔ `dev` يأذن بعرض ما حسمه وجهٌ غيرُ مربوط (`allowUnbound`) — في حزمة التطوير وحدها (D-199)
        Screen.Zakat -> ZakatScreen(ui, dev = data.manifest.dev, back = back)
        Screen.Pro -> ProScreen(ui, back)
        // الهيكلُ الجذريّ (نمط «منبر» و«مصحفك»): شريطٌ علويٌّ بعنوان التبويب (والمرجعُ باسم التطبيق)،
        // وشريطٌ سفليٌّ بتبويباتٍ موسومةٍ دائماً، ولا سهمَ رجوعٍ في الجذر
        Screen.Tabs -> Scaffold(
            topBar = { AppBar(stringResource(if (tab == 0) R.string.app_name else TABS[tab].first)) },
            bottomBar = {
                // جدولٌ ذهبيٌّ رقيقٌ يفصل التبويبات عن الصفحة، كالشريط العلويّ (D-292)
                Column {
                Box(Modifier.fillMaxWidth().height(GiltRuleWidth).background(Brand.colors.gilt.copy(alpha = 0.55f)))
                NavigationBar(containerColor = MaterialTheme.colorScheme.surfaceContainerLow) {
                    TABS.forEachIndexed { i, (label, icon) ->
                        // الوسمُ ظاهرٌ بجوار الأيقونة، فلا وصفَ مكرّراً لقارئ الشاشة
                        NavigationBarItem(selected = tab == i, onClick = { tab = i }, alwaysShowLabel = true,
                            icon = { Icon(painterResource(icon), contentDescription = null) },
                            label = { Text(stringResource(label)) })
                    }
                }
                }
            },
        ) { pad ->
            Column(Modifier.padding(pad)) {
                when (tab) {
                    0 -> ReferenceTab(data, ui, position = referencePosition, go = go)
                    1 -> LabHome(data, ui, go)
                    2 -> LevelMap(data, ui, go)
                    else -> SettingsTab(data, ui, go = go)
                }
            }
        }
    }
}
