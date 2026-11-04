package app.fiqhlab

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Surface
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.LayoutDirection
import app.fiqhlab.packs.faraid.Heir
import app.fiqhlab.packs.faraid.Madhhab
import com.github.takahirom.roborazzi.captureRoboImage
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.File

/**
 * لقطاتُ الشاشة على JVM بلا محاكٍ ولا جهاز (MC.6 · يرفع C-06أ).
 *
 * **لماذا على JVM؟** لأن المحاكيَ يحتاج جهازاً أو مشغّلاً بـKVM، وكلاهما خارجَ الجلسة السحابية.
 * وRobolectric يشغّل إطارَ أندرويد في الآلة الافتراضية للجافا، وRoborazzi يلتقط الشجرةَ المرسومة
 * — فتُبنى اللقطاتُ في `testDebugUnitTest` مع بقيّة الاختبارات.
 *
 * ⛔ **والمقصودُ من اللقطة هنا حارسٌ لا زينة:** تُقارَن بالمرجعية في `qa/screenshots/`، فإن اختلفت
 * سقط الفحص. وتحديثُ المرجعية **بعلمٍ لا صامتاً**: `FIQHLAB_RECORD=1 ./gradlew :app:testDebugUnitTest`.
 *
 * ⚠️ **ومزلقُ الخطوط** (نصّت عليه مواصفةُ MC.6): رسمُ العربية يختلف باختلاف الخطّ المتاح، فتتقلّب
 * اللقطاتُ بين بيئتين. ولذلك تُثبَّت هيئةُ الجهاز والكثافةُ واللغةُ في `@Config` لكلّ لقطة، ولا
 * يُترك شيءٌ منها إلى الافتراض.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [34], qualifiers = "w411dp-h891dp-xhdpi")
class ScreenshotTest {

    private val root = File(System.getProperty("user.dir")!!).parentFile!!

    private fun file(name: String): String =
        File(root, "qa/screenshots/$name.png").also { it.parentFile?.mkdirs() }.path

    /**
     * محتوى الشاشة بلغةٍ واتّجاه — كما يركّبه `FiqhApp` تماماً، فاللقطةُ تشهد على ما يراه المستخدم
     * لا على تركيبٍ خاصٍّ بالاختبار.
     */
    @Composable
    private fun Screen(lang: String, dark: Boolean = false, body: @Composable (Loaded, UiState) -> Unit) {
        val base = LocalContext.current
        val ctx = base.localized(lang)
        val data = Packs.loadBundled(ctx)
        val ui = UiState(Prefs(ctx)).also { it.lang = lang }
        val dir = if (lang == "ar") LayoutDirection.Rtl else LayoutDirection.Ltr
        CompositionLocalProvider(
            LocalContext provides ctx,
            LocalResources provides ctx.resources,
            LocalLayoutDirection provides dir,
        ) {
            // سمةُ التطبيق نفسُها (FiqhTheme) لا سمةُ Material الافتراضيّة: اللقطةُ تشهد على الهويّة
            FiqhTheme(dark = dark, lang = lang) {
                Surface(Modifier.fillMaxSize()) { Box(Modifier.fillMaxSize()) { body(data, ui) } }
            }
        }
    }

    // ⛔ لا تُستعمل `createComposeRule` هنا: `setContent` لا تُنادى إلا **مرّةً واحدة** في
    // الاختبار الواحد (‏«has already set content»)، ولقطاتُنا عدّةٌ في الاختبار الواحد
    // (لغتان، وأربعُ عدسات). و`captureRoboImage { }` ترسم المُركَّبَ وتلتقطه بلا قاعدةٍ ولا نشاط.
    private fun capture(name: String, lang: String, body: @Composable (Loaded, UiState) -> Unit) {
        captureRoboImage(file("${name}_$lang")) { Screen(lang, body = body) }
    }

    // ── الشاشاتُ الستّ × اللغتين (عربيّ RTL · إنجليزيّ LTR) ──

    @Test fun onboarding() = both("onboarding") { d, u -> Onboarding(d, u) }

    @Test fun reference() = both("reference") { d, u -> ReferenceTab(d, u) {} }

    // ⛔ ببذرةٍ ثابتة: جلسةُ المختبر تُبنى بعشوائيّةٍ، ولقطةٌ متقلّبةٌ حارسٌ كاذب
    @Test fun lab() = both("lab") { d, u -> LabReadyScreen(d, u, buildSession(d, u, null, false, 7), {}, {}) }

    /** عارض الفراغ الإنتاجي مع خيار المحتوى الحقيقي، دون اختراع تمرين للّقطة. */
    @Test fun labRecoveryAvailable() = both("lab_recovery_available") { _, _ ->
        val ctx = LocalContext.current
        val ids = listOf("dev", "faraid", "hajj", "salah", "sawm", "zakat")
        val recovery = remember { LabContentRecovery(ids, { id -> Packs.loadBundled(ctx, ids, id) }, {}) }
        Page(stringResource(R.string.tab_lab), {}) { pad ->
            Column(Modifier.padding(pad).padding(Spacing.screen)) {
                LabEmptyMessage(true, LabEmptyReason.NO_VERIFIED_EXERCISES, recovery)
            }
        }
    }

    @Test fun levelMap() = both("level_map") { d, u ->
        val ready = remember(d, u.allowedLens) { prepareLevelMap(LabContent("shot", d.graph, d.ev),
            LevelMapInput(u.plan, u.allowedLens, today(), u.prefs.learner())) }
        LevelMapReadyContent(d, u, ready.view, ready.lens)
    }

    @Test fun settings() = both("settings") { d, u -> SettingsTab(d, u) {} }

    @Test fun masala() = both("masala") { d, u ->
        MasalaScreen(d, u, d.masailOf(d.babs.first().let { b -> b["id"] as String }).first()["id"] as String, {}, {})
    }

    /** العدساتُ الأربعُ في صفحة المسألة (شرطُ M6.10: «أرني أعمق» يفتح طبقةً لا يبدّل صفحة). */
    @Test fun masalaLenses() {
        for (lens in listOf("simple", "student", "advanced", "expert")) {
            captureRoboImage(file("masala_lens_$lens")) {
                Screen("ar") { d, u ->
                    u.lens = lens
                    u.plan = app.fiqhlab.engine.Plan.PRO   // العدساتُ العميقةُ خلف Pro
                    val id = d.masailOf(d.babs.first()["id"] as String).first()["id"] as String
                    MasalaScreen(d, u, id, {}, {})
                }
            }
        }
    }

    /**
     * هيكلُ التطبيق كما يركّبه `FiqhApp` نفسُه (السمةُ والإزاحةُ وشريطُ التنقّل بأيقوناته المرسومة) —
     * بعد البدء. ⚠️ Robolectric لا يحاكي أشرطة النظام (insets صفر)، فاللقطةُ تشهد على الأيقونات
     * والسمة لا على الإزاحة؛ والإزاحةُ مضمونةٌ بـ`safeDrawingPadding` في جذر `FiqhApp`.
     */
    @Test fun appShell() {
        for (lang in listOf("ar", "en")) captureRoboImage(file("app_shell_$lang")) {
            val ctx = LocalContext.current
            val prefs = remember { Prefs(ctx).also { it.onboarded = true; it.lang = lang } }
            FiqhApp(Packs.loadBundled(ctx.localized(lang)), prefs)
        }
    }

    /** الوضعُ الداكن: لوحةٌ مصمَّمةٌ لا مقلوبةٌ آلياً — البدءُ والمسألةُ بعدسة الطالب والإعداداتُ مفتوحةً. */
    @Test fun dark() {
        captureRoboImage(file("onboarding_dark_ar")) { Screen("ar", dark = true) { d, u -> Onboarding(d, u) } }
        captureRoboImage(file("masala_dark_ar")) {
            Screen("ar", dark = true) { d, u ->
                MasalaScreen(d, u, d.masailOf(d.babs.first()["id"] as String).first()["id"] as String, {}, {})
            }
        }
        captureRoboImage(file("settings_dark_en")) {
            Screen("en", dark = true) { d, u -> SettingsTab(d, u, advancedOpen = true) {} }
        }
    }

    private fun both(name: String, body: @Composable (Loaded, UiState) -> Unit) {
        capture(name, "ar", body)
        capture(name, "en", body)
    }

    // ── شاشةُ الحلّال أقساماً، وسببُ الخلاف بمقتطفه، وشرحا العدستين ──
    // ⛔ بطولٍ أكبر من الشاشة: المقصودُ في هذه اللقطات تحت أوّل شاشة (أقسامُ الورثة الستّة،
    //    وسببُ الخلاف بعد بطاقات الأقوال، وشرحُ المتخصّص قبل المواضع)، ولقطةٌ مقصوصةٌ حارسٌ أعمى.

    /**
     * مسائلُ حقيقيةٌ من مدوّنة الفرائض **مجمّدةً في مثبّتة** (`fixtures/faraid_ui.jsonl`): حزمةُ التطوير
     * المضمّنة لا تحمل سبباً متحقَّقاً ولا شرحاً، والمدوّنةُ الحيّة تتغيّر فتتقلّب اللقطة معها.
     * فالمثبّتةُ لا تتغيّر إلا بقصد، والنصوصُ فيها بحروفها كما في `claims/faraid/`.
     */
    private val fixture: Loaded by lazy {
        val manifest = """{"id": "faraid_ui", "version": 1, "engine_min": 1, "dev": true, "sha256": "fixture"}"""
        val graph = javaClass.classLoader!!.getResource("fixtures/faraid_ui.jsonl")!!.readText()
        Loaded(app.fiqhlab.engine.PackManifest.parse(manifest), app.fiqhlab.engine.Graph.fromJsonl(graph))
    }

    private fun fixtureMasala(name: String, masala: String, lens: String, lang: String) {
        captureRoboImage(file("${name}_$lang")) {
            Screen(lang) { _, u ->
                u.lens = lens
                u.plan = app.fiqhlab.engine.Plan.PRO
                MasalaScreen(fixture, u, masala, {}, {})
            }
        }
    }

    /** INV-10: الورثة ستّةُ أقسام، وذوو الأرحام مطويّون افتراضاً. */
    @Config(qualifiers = "w411dp-h2000dp-xhdpi")
    @Test fun faraidHeirs() = both("faraid_heirs") { _, u -> FaraidScreen(u) {} }

    /** وقسمُ ذوي الأرحام يُنشَر بنفسه إن كان فيه وارثٌ مُدخَل: الطيُّ لا يُخفي ما في التركة. */
    @Config(qualifiers = "w411dp-h1400dp-xhdpi")
    @Test fun faraidHeirsArhamEntered() = capture("faraid_heirs_arham_entered", "ar") { _, _ ->
        val counts = remember { mutableStateMapOf(Heir.MAT_UNCLE to 1) }
        Column(Modifier.padding(Spacing.l)) { HeirSections(counts) }
    }

    // ── حاسبةُ المواريث الاحترافيّة (§ي · D-194): المدخلاتُ ثمّ التقرير ──
    // ⛔ بطولٍ يسع الصفحةَ كلَّها: الحاسبةُ مدخلاتٌ طويلةٌ وتقريرٌ بأقسام، واللقطةُ المقصوصةُ حارسٌ أعمى.

    /** الحاسبةُ بحالٍ مبنيّة (ورثةٌ وتركةٌ ومذهب)، على وجه المدخلات أو التقرير. */
    private fun calc(name: String, lang: String, madhhab: Madhhab? = null, report: Boolean,
                     heirs: Map<Heir, Int>, fill: FaraidCalcState.() -> Unit = {}) {
        captureRoboImage(file("${name}_$lang")) {
            Screen(lang) { _, u ->
                u.lens = "student"
                val state = remember {
                    FaraidCalcState(madhhab).apply { counts.putAll(heirs); fill(); showReport = report }
                }
                FaraidScreen(u, state) {}
            }
        }
    }

    /** المدخلاتُ فارغة: المذهبُ، والورثةُ أقساماً، والتركةُ بحقولها (ومنها الدينُ المتعلّقُ بالعين)، والمناسخةُ مطويّةً، والحالاتُ الخاصّة. */
    @Config(qualifiers = "w411dp-h2900dp-xhdpi")
    @Test fun faraidCalcEmpty() = calc("faraid_calc_empty", "ar", report = false, heirs = emptyMap())

    /** المدخلاتُ مملوءة: ورثةٌ وتركةٌ وتجهيزٌ ودينٌ ووصيّتان، وتنبيهُ الثلث والوصيّة لوارث حيّاً تحت الوصايا. */
    @Config(qualifiers = "w411dp-h3900dp-xhdpi")
    @Test fun faraidCalcFilled() {
        for (lang in listOf("ar", "en")) calc("faraid_calc_filled", lang, Madhhab.HANBALI, report = false, heirs = AMOUNT_HEIRS) {
            gross = "120000"; funeral = "3000"; debts = "9000"
            wasaya += WasiyyaInput("40000"); wasaya += WasiyyaInput("5000", Heir.SON)
        }
    }

    /** المدخلاتُ بأخطائها: زوجٌ وزوجةٌ معاً، ومبلغٌ لا يُقرأ، وسالب، وثلاثُ منازل — كلٌّ مشروحٌ تحت حقله بالعربية. */
    @Config(qualifiers = "w411dp-h3300dp-xhdpi")
    @Test fun faraidCalcErrors() = calc("faraid_calc_errors", "ar", report = false,
        heirs = mapOf(Heir.HUSBAND to 1, Heir.WIFE to 1, Heir.SON to 1)) {
        gross = "مئة ألف"; funeral = "-500"; debts = "12.345"; wasaya += WasiyyaInput("")
    }

    /** تقريرٌ بلا مبلغ: مسألةٌ عائلةٌ (زوجٌ وأختان شقيقتان وأمّ) — الأنصبةُ كسراً ونسبةً، والأصلُ والعول. */
    @Config(qualifiers = "w411dp-h1300dp-xhdpi")
    @Test fun faraidReportPlain() = calc("faraid_report_plain", "ar", report = true,
        heirs = mapOf(Heir.HUSBAND to 1, Heir.FULL_SISTER to 2, Heir.MOTHER to 1))

    /** تقريرٌ بمبلغٍ ودينٍ ووصيّة: قسمةُ المال بترتيبها، والموقوفُ على الإجازة، والمحجوب. */
    @Config(qualifiers = "w411dp-h1900dp-xhdpi")
    @Test fun faraidReportAmount() {
        for (lang in listOf("ar", "en")) calc("faraid_report_amount", lang, Madhhab.HANBALI, report = true, heirs = AMOUNT_HEIRS) {
            gross = "120000"; funeral = "3000"; debts = "9000"
            wasaya += WasiyyaInput("40000"); wasaya += WasiyyaInput("5000", Heir.SON)
        }
    }

    /** تقريرٌ فيه خلافٌ بين المذاهب (الجدّ مع الإخوة) بلا مذهب: الامتناعُ معلَن، والمقارنةُ جدولاً بالمبالغ. */
    @Config(qualifiers = "w411dp-h1200dp-xhdpi")
    @Test fun faraidReportKhilaf() = calc("faraid_report_khilaf", "ar", report = true,
        heirs = mapOf(Heir.WIFE to 1, Heir.GRANDFATHER to 1, Heir.FULL_BROTHER to 2)) { gross = "80000" }

    /** حالةُ حمل (الحنابلة): ما يُعطاه كلٌّ الآن، والموقوفُ للحمل، والأحوالُ والجامعة. */
    @Config(qualifiers = "w411dp-h1500dp-xhdpi")
    @Test fun faraidReportHaml() = calc("faraid_report_haml", "ar", Madhhab.HANBALI, report = true,
        heirs = mapOf(Heir.WIFE to 1, Heir.FATHER to 1, Heir.MOTHER to 1, Heir.HAML to 1))

    // ── المناسخةُ والدينُ المتعلّقُ بعين التركة (§ي (٢)) ──

    /** المأمونيّة (المغني ص90): ماتت إحدى البنتين قبل القسمة عن جدّها (الأب) وجدّتها (الأم) وأختها (البنت الباقية). */
    private fun FaraidCalcState.mamuniyya() {
        munasakhaOn = true
        mayyit = Heir.DAUGHTER
        secondCounts.putAll(mapOf(Heir.GRANDFATHER to 1, Heir.GRANDMOTHER_PAT to 1, Heir.FULL_SISTER to 1))
        same.putAll(mapOf(Heir.GRANDFATHER to Heir.FATHER, Heir.GRANDMOTHER_PAT to Heir.MOTHER, Heir.FULL_SISTER to Heir.DAUGHTER))
    }

    /** المدخلاتُ بمناسخة: مَن مات قبل القسمة، وورثتُه أقساماً، و«هو نفسُه وارثٌ في الأولى؟» لكلّ صنف؛ ودينٌ برهن. */
    @Config(qualifiers = "w411dp-h4750dp-xhdpi")
    @Test fun faraidCalcMunasakha() {
        for (lang in listOf("ar", "en")) calc("faraid_calc_munasakha", lang, Madhhab.HANBALI, report = false, heirs = MAMUNIYYA) {
            gross = "5400"; secured = "600"
            mamuniyya()
        }
    }

    /**
     * تقريرُ المناسخة: صفوفُ الجامعة أشخاصاً — ومَن هو نفسُه في المسألتين بسهامه من كلٍّ — والمسألتان والجامعة، والقسمةُ
     * بسهامها، والخطواتُ كما في كتب الفرائض، ومقارنةُ المذاهب (الحنفيّةُ يحجبون الأختَ بالجدّ).
     */
    @Config(qualifiers = "w411dp-h3050dp-xhdpi")
    @Test fun faraidReportMunasakha() {
        for (lang in listOf("ar", "en")) calc("faraid_report_munasakha", lang, Madhhab.HANBALI, report = true, heirs = MAMUNIYYA) {
            gross = "5400"
            mamuniyya()
        }
    }

    /** تقريرٌ بدينٍ متعلّقٍ بعين التركة: ترتيبُ الحقوق وموضعُ الخلاف فيه، وقد كفت التركةُ الاثنين فلا أثرَ للترتيب. */
    @Config(qualifiers = "w411dp-h1600dp-xhdpi")
    @Test fun faraidReportDaynBilAyn() {
        for (lang in listOf("ar", "en")) calc("faraid_report_dayn_bil_ayn", lang, Madhhab.HANBALI, report = true,
            heirs = mapOf(Heir.WIFE to 1, Heir.SON to 1, Heir.DAUGHTER to 1)) {
            gross = "100000"; funeral = "5000"; debts = "10000"; secured = "30000"
        }
    }

    // ── حاسبةُ الزكاة الاحترافيّة (§ك · D-199): المدخلاتُ ثمّ التقرير — في بناء المطوّر بإنذار «تجريبي» ──

    /** الحاسبةُ بحالٍ مبنيّة (أقسامٌ ومدخلات)، على وجه المدخلات أو التقرير؛ و`dev` كبناء المطوّر. */
    private fun zakat(name: String, lang: String, report: Boolean, form: ZakatForm, shown: Set<ZakatKind>) {
        captureRoboImage(file("${name}_$lang")) {
            Screen(lang) { _, u ->
                val state = remember { ZakatCalcState(form, shown).apply { showReport = report } }
                ZakatScreen(u, dev = true, initial = state) {}
            }
        }
    }

    /** المدخلاتُ فارغة: عملةُ التقرير (منتقيها مفتوحاً بالأشيع)، والمذهب، والحول، و«أضف ما تملك»، وقسمُ النقد. */
    @Config(qualifiers = "w411dp-h1350dp-xhdpi")
    @Test fun zakatCalcEmpty() = zakat("zakat_calc_empty", "ar", false, ZakatForm(naqd = listOf(MablaghIn())), setOf(ZakatKind.NAQD))

    /** المدخلاتُ مملوءة: نقدٌ بثلاث عملات وأسعارُ صرفها، وذهبٌ بالأونصة عيار 21 وحليٌّ بالألف، وسعرُ الفضّة، وغنمٌ وفطرة، والأوجهُ المؤثّرة. */
    @Config(qualifiers = "w411dp-h5000dp-xhdpi")
    @Test fun zakatCalcFilled() {
        for (lang in listOf("ar", "en")) zakat("zakat_calc_filled", lang, false, ZAKAT_FILLED, ZAKAT_SHOWN)
    }

    /** التقرير: المجموعُ مقرَّباً مرّةً، ثمّ كلُّ صنفٍ بحاله وحوله ووعائه وخالصه وواجبه وأوجهه، ثمّ مقارنةُ المذاهب. */
    @Config(qualifiers = "w411dp-h2700dp-xhdpi")
    @Test fun zakatReport() {
        for (lang in listOf("ar", "en")) zakat("zakat_report", lang, true, ZAKAT_FILLED, ZAKAT_SHOWN)
    }

    /** الناقصُ يُعلن بعينه: سعرُ صرف اليورو لم يُدخل، فلا يُخمَّن ولا يُجمع. */
    @Config(qualifiers = "w411dp-h900dp-xhdpi")
    @Test fun zakatReportNaqis() = zakat("zakat_report_naqis", "ar", true,
        ZakatForm(umla = "USD", naqd = listOf(MablaghIn("2500", "EUR"), MablaghIn("4000"))), setOf(ZakatKind.NAQD))

    /** بلا مذهب: المحرّكُ يطلب الوجهَ الموقوف بعينه (ذهبٌ عيار 18)، فيُبرز في «ما يتوقّف عليه الحساب». */
    @Config(qualifiers = "w411dp-h1850dp-xhdpi")
    @Test fun zakatCalcKhilaf() = zakat("zakat_calc_khilaf", "ar", false,
        ZakatForm(umla = "EGP", naqd = listOf(MablaghIn("90000")), dhahab = listOf(QitaIn("100", naqawa = "18")), asarDhahab = MablaghIn("4200")),
        setOf(ZakatKind.NAQD, ZakatKind.DHAHAB))

    /** سببُ الخلاف بمقتطف ابن رشد الحرفيّ ومصدره (عدسة الطالب). */
    @Config(qualifiers = "w411dp-h2000dp-xhdpi")
    @Test fun masalaSabab() {
        for (lang in listOf("ar", "en")) fixtureMasala("masala_sabab", SABAB_MASALA, "student", lang)
    }

    /** M10 · D-177: جدولُ المقارنة بين المذاهب للباب — المسائلُ صفوفاً والمذاهبُ أعمدة، و«—» للمذهب الذي لم يُدخل له قول. */
    @Config(qualifiers = "w411dp-h1400dp-xhdpi")
    @Test fun babMatrix() {
        for (lang in listOf("ar", "en")) captureRoboImage(file("bab_matrix_$lang")) {
            Screen(lang) { _, u -> BabMatrixScreen(fixture, u, "bab:faraid", {}, {}) }
        }
    }

    /** MH (D-175): «الدليلُ كما ساقه المؤلف» تحت القول بمتنِه وموضعه (عدسة الطالب). */
    @Config(qualifiers = "w411dp-h2000dp-xhdpi")
    @Test fun masalaDalil() {
        for (lang in listOf("ar", "en")) fixtureMasala("masala_dalil", SABAB_MASALA, "student", lang)
    }

    /** الشرحُ الميسَّر في الميسَّرة، وشرحُ المتخصّص يُضاف في عدسته — كلٌّ بلغة العرض. */
    @Config(qualifiers = "w411dp-h2600dp-xhdpi")
    @Test fun masalaExplain() {
        for (lang in listOf("ar", "en")) {
            fixtureMasala("masala_explain_simple", EXPLAIN_MASALA, "simple", lang)
            fixtureMasala("masala_explain_expert", EXPLAIN_MASALA, "expert", lang)
        }
    }

    /**
     * مسألةٌ أُسقط منها قولٌ لم يُصَغ (`unformulated:`): الباقي منسوباً إلى قائله، وملاحظةُ «ليس ما هنا
     * حصراً» بدل «الأقوال المدخلة كلها» (INV-12).
     */
    @Test fun masalaUnformulated() {
        for (lang in listOf("ar", "en")) fixtureMasala("masala_unformulated", UNFORMULATED_MASALA, "simple", lang)
    }

    /**
     * §٣-ز: التصفّحُ بالكتاب والباب من مواضع المصادر على المثبّتة — جذرُ الباب (كلّ المسائل · الجدول · الكتب)،
     * ثمّ الكتابُ بأبوابه ومصادرها وعدد مسائلها، ثمّ مسائلُ بابٍ فرعيّ مع سطر المسار.
     */
    @Config(qualifiers = "w411dp-h1400dp-xhdpi")
    @Test fun browse() {
        for (lang in listOf("ar", "en")) {
            captureRoboImage(file("browse_bab_$lang")) { Screen(lang) { _, u -> BrowseScreen(fixture, u, BAB, emptyList(), {}, {}) } }
            captureRoboImage(file("browse_kitab_$lang")) { Screen(lang) { _, u -> BrowseScreen(fixture, u, BAB, listOf(KITAB), {}, {}) } }
            captureRoboImage(file("browse_masail_$lang")) {
                Screen(lang) { _, u -> BrowseScreen(fixture, u, BAB, listOf(KITAB, "باب في الحجب"), {}, {}) }
            }
        }
    }

    /** البحثُ العابرُ للحزم: كلُّ نتيجةٍ تحمل اسمَ بابها (حزمتها) وموضعَها الرئيس «كتاب > باب». */
    @Test fun searchResults() {
        for (lang in listOf("ar", "en")) captureRoboImage(file("search_results_$lang")) {
            Screen(lang) { _, u -> ReferenceTab(fixture, u, query = "القاتل") {} }
        }
    }

    // ── MW.7 (D-285): معالجُ حساب المواريث — الوصفُ، والورثة، والموانع، والتأكيد، والنتيجةُ مجّاناً وفي Pro ──
    // ⛔ الجسرُ ومسألتُه مجمّدان في مثبّتتين (`faraid_khilaf_mw7.jsonl` · `faraid_mw7_graph.jsonl`): إعادةُ الربط في
    //    المدوّنة لا تقلّب اللقطة، فلا تتغيّر إلا بقصد.

    private val mwMap: app.fiqhlab.packs.faraid.KhilafMap by lazy {
        app.fiqhlab.packs.faraid.KhilafMap.parse(javaClass.classLoader!!.getResource("fixtures/faraid_khilaf_mw7.jsonl")!!.readText())
    }

    private val mwData: Loaded by lazy {
        val manifest = """{"id": "faraid_mw7", "version": 1, "engine_min": 1, "dev": true, "sha256": "fixture"}"""
        val graph = javaClass.classLoader!!.getResource("fixtures/faraid_mw7_graph.jsonl")!!.readText()
        Loaded(app.fiqhlab.engine.PackManifest.parse(manifest), app.fiqhlab.engine.Graph.fromJsonl(graph))
    }

    /** المعالجُ بحالٍ مبنيّة؛ و`calc` يحسب بعد التأكيد كما يفعل زرُّ «احسب»، و`pro` يفتح المصفوفة. */
    private fun mirath(name: String, lang: String, pro: Boolean = false, calc: Boolean = false, fill: MirathState.() -> Unit) {
        captureRoboImage(file("${name}_$lang")) {
            Screen(lang) { _, u ->
                u.lens = "student"
                u.plan = if (pro) app.fiqhlab.engine.Plan.PRO else app.fiqhlab.engine.Plan.FREE
                val state = remember {
                    MirathState().apply { fill(); if (calc) result = mirathResult(input(), mwMap) }
                }
                MirathScreen(mwData, u, state, mwMap, {}, {})
            }
        }
    }

    /** القاتلُ خطأً (D-285): زوجةٌ وابنٌ قتل أباه خطأً وأخٌ شقيق، وتركةٌ أربعون ألفاً — على مذهب الحنابلة. */
    private fun MirathState.qatilKhata() {
        counts.putAll(mapOf(Heir.WIFE to 1, Heir.SON to 1, Heir.FULL_BROTHER to 1))
        gross = "40000"; funeral = "1000"
        mawaniAsked = true
        mawani += ManiInput(Heir.SON, app.fiqhlab.packs.faraid.Sabab.QATL_KHATA)
        madhhab = Madhhab.HANBALI
    }

    /** الوصفُ الحرّ مفهوماً بنداً بنداً، وسؤالُ «أخ» بلا وصف قبل الملء (لا يُخمَّن ولا يُحسب). */
    @Config(qualifiers = "w411dp-h1500dp-xhdpi")
    @Test fun mirathWasf() {
        for (lang in listOf("ar", "en")) mirath("mirath_wasf", lang) {
            wasfOpen = true
            wasfText = "توفي رجل عن زوجة وأخ وأم وترك 120 ألف ريال"
            parseWasf()
        }
    }

    /** الورثةُ أقساماً، والحالاتُ الخاصّة مطويّة، ولمن الوصيّة. */
    @Config(qualifiers = "w411dp-h2900dp-xhdpi")
    @Test fun mirathWaratha() {
        for (lang in listOf("ar", "en")) mirath("mirath_waratha", lang) {
            counts.putAll(mapOf(Heir.WIFE to 1, Heir.SON to 2, Heir.DAUGHTER to 1))
            gross = "90000"; wasaya += WasiyyaInput("10000")
            step = MirathStep.WARATHA
        }
    }

    /** الموانع: «نعم» ثم سببُ كلّ ممنوع، والعددُ حين يكون الصنفُ أكثرَ من واحد. */
    @Config(qualifiers = "w411dp-h1500dp-xhdpi")
    @Test fun mirathMawani() {
        for (lang in listOf("ar", "en")) mirath("mirath_mawani", lang) {
            qatilKhata()
            counts[Heir.SON] = 2
            step = MirathStep.MAWANI
        }
    }

    /** التأكيد: ملخّصُ الخطوات الثلاث والمذهب، ولا حسابَ قبل «احسب». */
    @Config(qualifiers = "w411dp-h1300dp-xhdpi")
    @Test fun mirathTaakid() {
        for (lang in listOf("ar", "en")) mirath("mirath_taakid", lang) { qatilKhata(); step = MirathStep.TAAKID }
    }

    /** النتيجةُ مجّاناً: سطرُ INV-04 في رأسها، والممنوعُ بسببه، والأنصبةُ والمبالغ، و«تختلف المذاهب» بباب الاشتراك. */
    @Config(qualifiers = "w411dp-h2200dp-xhdpi")
    @Test fun mirathResultFree() {
        for (lang in listOf("ar", "en")) mirath("mirath_result_free", lang, calc = true) { qatilKhata() }
    }

    /** النتيجةُ في Pro: المصفوفةُ الرباعيّة بالكسور والمبالغ، والخليّةُ المختلفة برموزها، ومفتاحُها إلى المسألة والقول. */
    @Config(qualifiers = "w411dp-h2900dp-xhdpi")
    @Test fun mirathResultPro() {
        for (lang in listOf("ar", "en")) mirath("mirath_result_pro", lang, pro = true, calc = true) { qatilKhata() }
    }

    private companion object {
        const val BAB = "bab:faraid"
        const val KITAB = "كتاب الفرائض"
        const val UNFORMULATED_MASALA = "masala:faraid.b298.iqrar_al_ibn_al_wahid_bi_akh"
        const val SABAB_MASALA = "masala:faraid.b301.mirath_al_qatil"
        const val EXPLAIN_MASALA = "masala:faraid.b106.tafdil_wa_taswiya_khal_wa_khala"
        val AMOUNT_HEIRS = mapOf(Heir.WIFE to 1, Heir.SON to 1, Heir.DAUGHTER to 2, Heir.FULL_BROTHER to 1)
        val MAMUNIYYA = mapOf(Heir.FATHER to 1, Heir.MOTHER to 1, Heir.DAUGHTER to 2)
        val ZAKAT_SHOWN = setOf(ZakatKind.NAQD, ZakatKind.DHAHAB, ZakatKind.FIDDA, ZakatKind.ANAM, ZakatKind.FITR)
        /** مالُ الحنابلة: ووزنا المثقال (4.25 غ) والدرهم (2.975 غ) اختيارٌ صريح، إذ لا قيمةَ لمذهبٍ فيهما. */
        val ZAKAT_FILLED = ZakatForm(umla = "SAR", madhhab = app.fiqhlab.packs.zakat.Madhhab.HANBALI,
            naqd = listOf(MablaghIn("20000"), MablaghIn("1000", "USD"), MablaghIn("500", "EUR")),
            sarf = mapOf("USD" to "3.75", "EUR" to "4.1"),
            dhahab = listOf(QitaIn("4", app.fiqhlab.packs.zakat.WahdaWazn.OUNCE_TROY, "21"), QitaIn("30", naqawa = "750", bilAlf = true, huliy = true)),
            asarDhahab = MablaghIn("300"), asarFidda = MablaghIn("3.2"), ghanam = AnamIn("45"), nufus = "5",
            awjuh = mapOf("zakat.mithqal_grams" to "G4_25", "zakat.dirham_grams" to "G2_975"))
    }
}
