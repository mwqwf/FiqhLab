package app.fiqhlab

import android.content.Context
import androidx.compose.foundation.background
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.layout.positionInParent
import kotlin.math.roundToInt
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.test.*
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.LayoutDirection
import app.fiqhlab.engine.PackLoader
import app.fiqhlab.engine.Answer
import app.fiqhlab.engine.Exercise
import app.fiqhlab.engine.Grader
import com.github.takahirom.roborazzi.captureRoboImage
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.awt.image.BufferedImage
import java.io.File
import javax.imageio.ImageIO

/**
 * لقطاتُ المتجر الستّ **من مسار JVM نفسِه** (M7.4 · MC.6) — فتُعاد صناعتُها بلا محاكٍ ولا جهاز.
 *
 * **لماذا يهمّ؟** لقطاتُ المتجر كانت تُصنع على المحاكي، فكانت كلُّ إعادةٍ لها تحتاج جهازاً.
 * ومن هنا تُبنى في أي بيئة، وبأبعادٍ **مقيسةٍ في الاختبار نفسِه**: `360dp × 640dp` عند `xxhdpi`
 * تساوي **1080×1920 بكسل** بالضبط.
 *
 * ⛔ **وحارسُ لوحة منبر مكتوبٌ هنا حرفاً:** Play يرفض لقطةً نسبتُها أطولُ من 2:1
 * (‏1920/1080 = 1.78 ✓). والاختبارُ يقيس النسبةَ ويسقط إن تجاوزت، فلا يُكتشف الرفضُ عند الرفع.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [34], qualifiers = "w360dp-h640dp-xxhdpi")
class StoreShotsTest {

    // العينة المرجعية موجودة في الحزمة الحية؛ البذرة وحدها لا تثبتها إذا تغير عدد المسائل.
    private val labCaseId = "masala:zakat.b229zakat.zakat_jewelry"

    private fun fixedLabSession(data: Loaded, ui: UiState): List<Exercise> {
        assertEquals("عينة اللقطة غابت من الحزمة", "Masala", data.graph.entityType(labCaseId))
        assertEquals("عينة اللقطة غير نشطة", "active", data.graph.require(labCaseId)["status"])
        assertTrue("عينة اللقطة بلا جدول حنفي", data.graph.table(labCaseId, "hanafi") != null)
        return buildSession(data, ui, labCaseId, targeted = false, seed = 7).also { session ->
            assertTrue("عينة اللقطة لا تنتج تمرينًا حقيقيًا", session.isNotEmpty())
            assertTrue("جلسة العينة تسربت إلى مسألة أخرى", session.all { it.masalaId == labCaseId })
            assertEquals("نطاق العينة تغير", "hanafi", session.first().scope)
        }
    }

    @Test
    fun thePinnedLabShotUsesALiveExerciseFromTheShippedPack() {
        val ctx = RuntimeEnvironment.getApplication()
        val data = shippedData(ctx)
        val ui = UiState(Prefs(ctx)).also { it.plan = app.fiqhlab.engine.Plan.FREE; it.madhhab = "hanafi" }
        val session = fixedLabSession(data, ui)
        val first = session.first()
        assertTrue(app.fiqhlab.engine.ExerciseVerifier(data.graph, data.ev).verify(first).ok)
        assertTrue("جواب العينة الصحيح لا يصححه المصحح", Grader(data.graph, data.ev).grade(first, first.correct).correct)
        println("عينة المختبر: عدد التمارين=${session.size} · المسألة=${first.masalaId} · النطاق=${first.scope} · النوع=${first.kind} · الوقائع=${first.facts} · الخيارات=${first.options} · الجواب=${first.correct}")
    }

    @Test
    fun theGeneralSessionRemainsDeterministicAndSolvable() {
        val ctx = RuntimeEnvironment.getApplication()
        val data = shippedData(ctx)
        val ui = UiState(Prefs(ctx)).also { it.plan = app.fiqhlab.engine.Plan.FREE; it.madhhab = null }
        val session = buildSession(data, ui, null, targeted = false, seed = 7)
        assertEquals("البيانات والبذرة نفسهما يجب أن تنتجا الجلسة نفسها", session,
            buildSession(data, ui, null, targeted = false, seed = 7))
        assertTrue("الجلسة العامة فارغة أو تجاوزت حدها", session.isNotEmpty() && session.size <= 5)
        val grader = Grader(data.graph, data.ev)
        for (ex in session) {
            assertTrue("تمرين بلا مسألة مشحونة", ex.masalaId != null && data.graph[ex.masalaId!!] != null)
            assertTrue("تمرين بلا مهارة", ex.skill.isNotBlank())
            assertTrue("الجواب الصحيح لا يقبله المصحح", grader.grade(ex, ex.correct).correct)
            val refs = ex.options.map { it.ref }.toSet()
            when (val answer = ex.correct) {
                is Answer.Choice -> assertTrue("الجواب ليس من الخيارات", answer.refs.isNotEmpty() && refs.containsAll(answer.refs))
                is Answer.Order -> assertTrue("ترتيب فارغ", answer.refs.isNotEmpty())
                is Answer.Steps -> assertTrue("خطوات فارغة", answer.steps.isNotEmpty())
            }
        }
    }

    @Test
    fun theOldR1StoreFixtureRemainsRejected() {
        val ctx = RuntimeEnvironment.getApplication()
        val data = shippedData(ctx)
        val id = "masala:sawm.b211siyam.jima_nasi_qada_kaffara"
        assertTrue(data.graph.qawlsOf(id).all { it["trust"] == "R1" })
        val ui = UiState(Prefs(ctx)).also { it.plan = app.fiqhlab.engine.Plan.PRO }
        assertTrue(buildSession(data, ui, id, targeted = false, seed = 7).isEmpty())
    }

    private val root = File(System.getProperty("user.dir")!!).parentFile!!
    // العربيةُ للغة المتجر الافتراضية، والإنجليزيةُ لصفحة en-US — من الحزمة المشحونة نفسِها
    private fun dir(lang: String) =
        File(root, if (lang == "ar") "store_assets/screenshots" else "store_assets/screenshots_$lang").also { it.mkdirs() }

    /** أسماءُ الحزم المشحونة من `packs/` على القرص (ما يضمّه `build.gradle.kts` أصولاً)، بقاعدة الإصدار نفسِها. */
    private fun shippedIds(): List<String> =
        Packs.shipped(File(root, "packs").listFiles().orEmpty()
            .filter { File(it, "manifest.json").isFile }.map { it.name })

    /**
     * لقطاتُ المتجر من الحزم الحقيقية المشحونة **كلِّها** رسماً واحداً كما يفتحها الإصدار (D-177)، لا من حزمة
     * التطوير (تدقيق Play: لا يُعرض ما لن يُشحن). كانت تحمّل الفرائض وحدها، ورسمُ كلِّ حزمةٍ يحمل الأبوابَ الخمسة،
     * فظهرت أربعُ بطاقاتٍ «لا مسائل» في لقطة المرجع (شوط app-build 17). والسردُ من القرص لأنّ سردَ جذر الأصول
     * في Robolectric يعيد فارغاً؛ والقراءةُ من الأصول نفسِها.
     */
    private fun shippedData(ctx: Context): Loaded {
        val ids = shippedIds()
        check(ids.isNotEmpty()) { "لقطاتُ المتجر تُلتقط من حزمةٍ حقيقية — ابنِ packs/ أوّلاً" }
        val (m, g) = PackLoader.loadAll(ids.map { id ->
            ctx.assets.open("$id/manifest.json").use { it.readBytes().decodeToString() } to
                ctx.assets.open("$id/graph.jsonl").use { it.readBytes() }
        })
        check(!m.dev) { "لقطاتُ المتجر تُلتقط من حزمةٍ حقيقية لا من حزمة التطوير" }
        return Loaded(m, g)
    }

    /**
     * ⛔ حارسُ الرجوع: كلُّ بابٍ تعرضه شاشةُ المرجع في اللقطة (وعند المستخدم) له مسائل — لا بطاقةَ «لا مسائل».
     * يسقط إن عادت اللقطةُ إلى حزمةٍ واحدة، أو شُحن رسمٌ يسمّي باباً لا حزمةَ له.
     */
    @Test
    fun everyBookOnTheReferenceShotHasMasail() {
        val data = shippedData(RuntimeEnvironment.getApplication())
        assertTrue("الحزمُ المشحونة: ${shippedIds()}", shippedIds().size > 1)
        assertTrue("لا أبوابَ في الحزم المشحونة", data.babs.isNotEmpty())
        val empty = data.babs.map { it["id"] as String }.filter { data.masailOf(it).isEmpty() }
        assertTrue("أبوابٌ بلا مسائل تظهر «لا مسائل» في المرجع: $empty", empty.isEmpty())
    }

    @Composable
    private fun Screen(lang: String, pro: Boolean, madhhab: String?, body: @Composable (Loaded, UiState) -> Unit) {
        val ctx = LocalContext.current.localized(lang)
        val data = shippedData(ctx)
        // ⛔ تدقيق Play (الملاحظتان 66 و17): اللقطاتُ بالخطة المجانية كما يراها مَن نزّل التطبيق،
        // ولا تُلتقط بالاشتراك إلا لقطةُ ميزةٍ مدفوعة، وعليها وسمٌ ظاهرٌ داخل الصورة (`pro_only`).
        val plan = if (pro) app.fiqhlab.engine.Plan.PRO else app.fiqhlab.engine.Plan.FREE
        val ui = UiState(Prefs(ctx)).also {
            it.lang = lang; it.plan = plan
            if (madhhab != null) it.madhhab = madhhab
        }
        CompositionLocalProvider(
            LocalContext provides ctx,
            LocalResources provides ctx.resources,
            LocalLayoutDirection provides if (lang == "ar") LayoutDirection.Rtl else LayoutDirection.Ltr,
        ) {
            FiqhTheme {
                Surface(Modifier.fillMaxSize()) {
                    Column(Modifier.fillMaxSize()) {
                        Box(Modifier.fillMaxWidth().weight(1f)) { body(data, ui) }
                        if (pro) Text(
                            "★ " + stringResource(R.string.pro_only),
                            Modifier.fillMaxWidth().background(MaterialTheme.colorScheme.primary).padding(vertical = 14.dp),
                            color = MaterialTheme.colorScheme.onPrimary,
                            style = MaterialTheme.typography.titleMedium,
                            textAlign = TextAlign.Center,
                        )
                    }
                }
            }
        }
    }

    private fun shot(
        lang: String, n: Int, name: String, pro: Boolean = false, madhhab: String? = null,
        body: @Composable (Loaded, UiState) -> Unit,
    ): File {
        val f = File(dir(lang), "%02d-%s.png".format(n, name))
        captureRoboImage(f.path) { Screen(lang, pro, madhhab, body) }
        return f.also(::opaque)
    }

    /**
     * ⛔ Play يرفض لقطةً بقناة شفافية، وRoborazzi يكتب ARGB (نوعُ لون PNG ‏6). فتُعاد كتابتُها RGB
     * (نوع 2) بلا فقد: الشاشةُ معتمةٌ كلُّها. ولا تُمسّ إن كانت RGB أصلاً، فلا يتغيّر ملفٌّ مودَعٌ في التحقّق.
     */
    private fun opaque(f: File) {
        if (!f.exists() || f.readBytes()[25].toInt() == 2) return
        val src = ImageIO.read(f)
        val rgb = BufferedImage(src.width, src.height, BufferedImage.TYPE_INT_RGB)
        rgb.createGraphics().apply { drawImage(src, 0, 0, null); dispose() }
        check(ImageIO.write(rgb, "png", f)) { "تعذّرت كتابةُ ${f.name} بلا شفافية" }
    }

    /**
     * «مستواي» لمتعلّمٍ بلا سجلٍّ صفحةٌ فارغة، ولا تُري المتجرَ شيئاً. فيُصنع السجلُّ **بالمسار الحقيقيّ**:
     * تمارينُ من جلسات المختبر على الحزمة المشحونة، يصحّحها `Grader` ويحدّثها `LearnerModel` كما في
     * التطبيق — صوابٌ في ثلثيها وخطأٌ في ثلثها — لا أرقامٌ مكتوبةٌ باليد.
     */
    private val mapCaseIds = listOf(
        "masala:faraid.b10.fard_banat_alibn_ma_albint",
        "masala:faraid.b10.tasib_ibn_alibn_ma_bint_wahida",
        "masala:zakat.b231zakat.zakat_horses",
        labCaseId,
        "masala:zakat.b235zakat.zakat_surplus_silver",
    )

    private fun mapExercises(d: Loaded, u: UiState): List<Exercise> = mapCaseIds.flatMap { id ->
        assertEquals("عينة الخريطة غابت أو تعطلت: $id", "active", d.graph.require(id)["status"])
        buildSession(d, u, id, false, seed = 7).also {
            assertTrue("عينة الخريطة بلا تمرين: $id", it.isNotEmpty())
            assertTrue(it.all { ex -> ex.masalaId == id })
            assertTrue(it.all { ex -> app.fiqhlab.engine.ExerciseVerifier(d.graph, d.ev).verify(ex).ok })
        }
    }

    @Test
    fun theMapFixtureUsesLiveCasesAndShowsSuccessAndMistakes() {
        val ctx = RuntimeEnvironment.getApplication()
        val d = shippedData(ctx)
        val u = UiState(Prefs(ctx)).also { it.plan = app.fiqhlab.engine.Plan.PRO; it.madhhab = null }
        val exercises = mapExercises(d, u)
        assertEquals(mapCaseIds.toSet(), exercises.map { it.masalaId }.toSet())
        val grader = Grader(d.graph, d.ev)
        assertTrue(exercises.all { grader.grade(it, it.correct).correct })
        practised(d, u)
        val states = u.prefs.learner().values
        assertTrue("الخريطة لا تعرض نجاحًا", states.any { it.mastery > 0.0 })
        assertTrue("الخريطة لا تعرض أخطاء", states.any { it.errors.isNotEmpty() })
        for (id in mapCaseIds) assertTrue("مسألة لا تظهر في الخريطة", states.any { it.skill.endsWith("@$id") })
        assertTrue(states.all { it.mastery in 0.0..1.0 })
        val expected = mapOf("bab:faraid" to 0.3, "bab:zakat" to 0.2)
        for ((bab, mastery) in expected) {
            val ids = d.masailOf(bab).map { it["id"] as String }.toSet()
            val mine = states.filter { st -> ids.any { st.skill.endsWith("@$it") } }
            assertTrue("باب بلا مهارات في العينة: $bab", mine.isNotEmpty())
            assertEquals("سجل العينة لا يطابق الإجابات: $bab", mastery, mine.map { it.mastery }.average(), 0.000001)
        }
        val view = prepareLevelMap(LabContent("map-fixture", d.graph, d.ev),
            LevelMapInput(u.plan, u.allowedLens, today(), u.prefs.learner())).view
        for ((bab, oldAverage) in expected) {
            val measured = view.babs.single { it.id == bab }
            assertTrue("المهارات غير المجربة غابت من مقام الباب: $bab", measured.mastery > 0.0 && measured.mastery < oldAverage)
        }
        println("حالات خريطة العينة: " + states.joinToString { "${it.skill}:${it.mastery}:${it.errors}" })
    }

    private fun practised(d: Loaded, u: UiState) {
        val grader = app.fiqhlab.engine.Grader(d.graph, d.ev)
        val states = u.prefs.learner()
        mapExercises(d, u).forEachIndexed { i, ex ->
            val right = ex.correct
            val given = when {
                i % 3 != 2 -> right
                // خيارٌ خاطئٌ إن وُجد؛ وتمرينٌ خياراتُه كلُّها صحيحةٌ يُجاب صواباً ولا يُسقط الاختبار
                right is app.fiqhlab.engine.Answer.Choice ->
                    ex.options.map { it.ref }.firstOrNull { it !in right.refs }
                        ?.let { app.fiqhlab.engine.Answer.Choice(setOf(it)) } ?: right
                else -> right
            }
            val g = grader.grade(ex, given)
            states[ex.skill] = app.fiqhlab.engine.LearnerModel.update(
                states[ex.skill] ?: app.fiqhlab.engine.LearnerState(ex.skill), g, today())
        }
        u.prefs.saveLearner(states)
    }

    private fun size(f: File): Pair<Int, Int> {
        val b = f.readBytes()
        fun int(at: Int) = ((b[at].toInt() and 0xff) shl 24) or ((b[at + 1].toInt() and 0xff) shl 16) or
            ((b[at + 2].toInt() and 0xff) shl 8) or (b[at + 3].toInt() and 0xff)
        return int(16) to int(20)   // عرضُ PNG وارتفاعُه من ترويسة IHDR
    }

    @Test
    fun sixStoreShotsAtTheSizePlayAccepts() = sixShots("ar")

    /** صفحةُ en-US كانت تعرض اللقطاتِ العربية؛ ولقطاتُ qa الإنجليزية من حزمة dev لا تُعرض في المتجر. */
    @Test
    fun sixEnglishStoreShotsFromTheShippedPack() = sixShots("en")

    /** ينتظر الاختبار القياس ثم التمرير ثم الرسم؛ لا يراهن على توقيت callback أثناء الالتقاط. */
    @OptIn(ExperimentalTestApi::class)
    private fun levelMapShot(lang: String): File {
        val f = File(dir(lang), "04-level-map.png")
        runComposeUiTest {
            lateinit var scroll: ScrollState
            var headingY: Int? = null
            setContent {
                Screen(lang, pro = true, madhhab = null) { d, u ->
                    val ready = remember(d, u.allowedLens) {
                        practised(d, u)
                        prepareLevelMap(LabContent("store-shot", d.graph, d.ev),
                            LevelMapInput(u.plan, u.allowedLens, today(), u.prefs.learner()))
                    }
                    scroll = rememberScrollState()
                    LevelMapReadyContent(d, u, ready.view, ready.lens, scroll,
                        Modifier.testTag("store_map_details").onGloballyPositioned { position ->
                            headingY = position.positionInParent().y.roundToInt()
                        })
                }
            }
            waitUntil(timeoutMillis = 20_000) { headingY != null && scroll.maxValue in 1 until Int.MAX_VALUE }
            runOnIdle {
                val target = headingY!!.coerceIn(0, scroll.maxValue)
                assertTrue("عنوان التفاصيل لم يحتج تمريرًا", target > 0)
                scroll.dispatchRawDelta((target - scroll.value).toFloat())
                assertEquals("لم يبلغ التمرير عنوان التفاصيل", target, scroll.value)
            }
            waitForIdle()
            onNodeWithTag("store_map_details").assertIsDisplayed()
            onRoot().captureRoboImage(f.path)
        }
        return f.also(::opaque)
    }

    private fun sixShots(lang: String) {
        val files = listOf(
            shot(lang, 1, "reference") { d, u -> ReferenceTab(d, u) {} },
            shot(lang, 2, "masala") { d, u ->
                val id = "masala:faraid.b10.fard_albint_alalwahida"
                assertEquals("عينة تفاصيل المسألة غير نشطة", "active", d.graph.require(id)["status"])
                MasalaScreen(d, u, id, {}, {})
            },
            shot(lang, 3, "lab", madhhab = "hanafi") { d, u ->
                LabReadyScreen(d, u, fixedLabSession(d, u), {}, {})
            },
            levelMapShot(lang),
            shot(lang, 5, "settings") { d, u -> SettingsTab(d, u) {} },
            shot(lang, 6, "onboarding") { d, u -> Onboarding(d, u) },
        )
        for (f in files) {
            assertTrue("لم تُكتب ${f.name} — Roborazzi معطَّلٌ بلا record/verify", f.exists())
            val (w, h) = size(f)
            assertEquals("عرضُ ${f.name}", 1080, w)
            assertEquals("ارتفاعُ ${f.name}", 1920, h)
            assertEquals("${f.name} بلا قناة شفافية (نوعُ لون PNG ‏2 = RGB)", 2, f.readBytes()[25].toInt())
            val ratio = maxOf(w, h).toDouble() / minOf(w, h)
            assertTrue("نسبةُ ${f.name} = $ratio وPlay يرفض ما جاوز 2:1", ratio <= 2.0)
        }
    }
}
