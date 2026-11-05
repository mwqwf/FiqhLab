package app.fiqhlab

import android.content.Context
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.unit.LayoutDirection
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.Graph
import app.fiqhlab.engine.Json
import app.fiqhlab.engine.PackManifest
import app.fiqhlab.engine.UpdateResult
import app.fiqhlab.engine.UpdateResult.Outcome
import com.github.takahirom.roborazzi.RoborazziOptions
import com.github.takahirom.roborazzi.RoborazziTaskType
import com.github.takahirom.roborazzi.captureRoboImage
import java.io.File
import java.util.Collections
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger
import org.junit.Assert.*
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** حراسة عمر الإعدادات ونتائجها، بلا شبكة أو مخزن حزم حقيقي. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "en-rUS-w411dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@OptIn(com.github.takahirom.roborazzi.ExperimentalRoborazziApi::class)
class SettingsUpdateLifecycleUiTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private lateinit var ui: UiState
    private lateinit var currentData: MutableState<Loaded>
    private var mounted by mutableStateOf(true)
    private val updated = UpdateResult(Outcome.UPDATED, version = 2)
    private val rejected = UpdateResult(Outcome.REJECTED, reasonCode = "graph_unreadable")
    private val current = UpdateResult(Outcome.UP_TO_DATE)

    @Before fun reset() {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
        ui = UiState(Prefs(ctx).apply { onboarded = true; lang = "en" })
        mounted = true
    }

    private fun data(ids: List<String> = listOf("first", "second"), graph: String = "") =
        Loaded(PackManifest(ids.joinToString("+"), 1, 1, false, "fixture"), Graph.fromJsonl(graph))

    private fun show(data: Loaded = data(), updater: (Context, String) -> UpdateResult) {
        currentData = mutableStateOf(data)
        compose.setContent {
            val localized = remember(ui.lang) { ctx.localized(ui.lang) }
            CompositionLocalProvider(LocalContext provides localized, LocalResources provides localized.resources,
                LocalLayoutDirection provides if (ui.lang == "ar") LayoutDirection.Rtl else LayoutDirection.Ltr,
                LocalPackUpdater provides updater) {
                FiqhTheme(dark = false, lang = ui.lang) {
                    Surface {
                        if (mounted) SettingsTab(currentData.value, ui, advancedOpen = true, go = {})
                        else Text("Settings removed")
                    }
                }
            }
        }
        button().performScrollTo()
    }

    private fun resource(id: Int) = ctx.localized(ui.lang).getString(id)
    private fun button() = compose.onNodeWithText(resource(R.string.check_updates))
    private fun advanced() = compose.onNodeWithText(resource(R.string.advanced_options))
    private fun click() = button().fetchSemanticsNode().config[SemanticsActions.OnClick].action!!
    private fun message(result: UpdateResult) = updateMessage(ctx.localized(ui.lang), result.outcome.name.lowercase(), result.reasonCode)
    private fun present(text: String) = compose.onAllNodesWithText(text, substring = true).fetchSemanticsNodes().isNotEmpty()
    private fun ready(result: UpdateResult) = compose.waitUntil(10_000) {
        present(message(result)) && !button().fetchSemanticsNode().config.contains(SemanticsProperties.Disabled)
    }

    private inner class Gate {
        val requests = Collections.synchronizedList(mutableListOf<String>())
        val entered = CountDownLatch(1)
        val release = CountDownLatch(1)
        val returned = CountDownLatch(1)
        val later = CountDownLatch(1)
        val calls = AtomicInteger()
        fun update(unused: Context, id: String): UpdateResult {
            requests += id
            if (calls.incrementAndGet() == 1) {
                entered.countDown()
                try { check(release.await(10, TimeUnit.SECONDS)) }
                finally { returned.countDown() }
                return rejected
            }
            later.countDown()
            return current
        }
        fun finishAndAssertNoLaterPackage() {
            release.countDown()
            assertTrue(returned.await(10, TimeUnit.SECONDS))
            compose.waitForIdle()
            assertFalse("A dismissed batch must not start its next pack", later.await(350, TimeUnit.MILLISECONDS))
            assertEquals(listOf("first"), requests.toList())
        }
    }

    @Test fun collapsingAdvancedStopsLaterPacksAndOldClickCannotRestartAfterReopen() {
        val gate = Gate()
        show(updater = gate::update)
        val oldClick = click()
        try {
            button().performClick()
            assertTrue(gate.entered.await(10, TimeUnit.SECONDS))
            advanced().performScrollTo().performClick()
            button().assertDoesNotExist()
            gate.finishAndAssertNoLaterPackage()
            advanced().performClick()
            button().performScrollTo().assertIsEnabled()
            compose.runOnIdle { oldClick() }
            compose.waitForIdle()
            assertEquals(1, gate.calls.get())
            assertFalse("The abandoned result must not reappear", present(message(rejected)))
            button().performClick()
            ready(current)
            assertEquals(listOf("first", "first", "second"), gate.requests.toList())
        } finally { gate.release.countDown() }
    }

    @Test fun removingSettingsStopsLaterPacksAndRemountDoesNotResurrectOldCallback() {
        val gate = Gate()
        show(updater = gate::update)
        val oldClick = click()
        try {
            button().performClick()
            assertTrue(gate.entered.await(10, TimeUnit.SECONDS))
            compose.runOnIdle { mounted = false }
            compose.onNodeWithText("Settings removed").assertIsDisplayed()
            gate.finishAndAssertNoLaterPackage()
            compose.runOnIdle { mounted = true }
            button().performScrollTo().assertIsEnabled()
            compose.runOnIdle { oldClick() }
            compose.waitForIdle()
            assertEquals(1, gate.calls.get())
            assertFalse(present(message(rejected)))
            button().performClick()
            ready(current)
            assertEquals(listOf("first", "first", "second"), gate.requests.toList())
        } finally { gate.release.countDown() }
    }

    @Test fun replacingLoadedIdentityDiscardsLateResultAndOldClickWithoutAffectingNewBatch() {
        val gate = Gate()
        show(updater = gate::update)
        val oldClick = click()
        try {
            button().performClick()
            assertTrue(gate.entered.await(10, TimeUnit.SECONDS))
            // البيان والرسم متماثلان؛ الهوية الجديدة وحدها تبدّل سياق المحتوى.
            compose.runOnIdle { currentData.value = data() }
            button().assertIsEnabled()
            gate.finishAndAssertNoLaterPackage()
            compose.runOnIdle { oldClick() }
            compose.waitForIdle()
            assertEquals(1, gate.calls.get())
            assertFalse(present(message(rejected)))
            button().performClick()
            ready(current)
            assertEquals(listOf("first", "first", "second"), gate.requests.toList())
            assertFalse(present(message(rejected)))
        } finally { gate.release.countDown() }
    }

    private fun localizedMixedResults(lang: String) {
        ui.lang = lang
        ui.prefs.lang = lang
        val knownName = if (lang == "ar") "باب الاختبار" else "Test chapter"
        val unknown = "untranslated_internal_pack_token"
        val graph = listOf(
            mapOf("entity" to "Bab", "id" to "bab:known", "name_key" to "title:known"),
            mapOf("entity" to "Text", "id" to "text:known.ar", "key" to "title:known", "owner_ref" to "bab:known", "lang" to "ar", "level" to "student", "body" to "باب الاختبار"),
            mapOf("entity" to "Text", "id" to "text:known.en", "key" to "title:known", "owner_ref" to "bab:known", "lang" to "en", "level" to "student", "body" to "Test chapter"),
        ).joinToString("\n") { Json.write(it) }
        show(data(listOf("known", unknown), graph)) { _, id -> if (id == "known") updated else rejected }
        button().performClick()
        ready(rejected)
        val localized = ctx.localized(lang)
        val fallback = digits(localized.getString(R.string.update_pack_number, 2), lang)
        val first = localized.getString(R.string.update_pack_result, knownName, message(updated))
        val second = localized.getString(R.string.update_pack_result, fallback, message(rejected))
        button().performScrollTo()
        compose.onNodeWithText(second).performScrollTo().assertIsDisplayed()
        compose.onNodeWithText(first).assertIsDisplayed()
        button().assertIsDisplayed().assertIsEnabled()
        // صفحة «حول» تعرض بيان الحزمة؛ هذا الحارس يخص صفوف نتائج التحديث وحدها.
        for (result in listOf(updated, rejected)) {
            val row = compose.onNodeWithText(message(result), substring = true).fetchSemanticsNode()
            assertFalse(row.config[SemanticsProperties.Text].joinToString { it.text }.contains(unknown))
        }
        assertEquals(0, ui.prefs.doneToday(today()))
        assertTrue(ui.prefs.learner().isEmpty())
        // مخرجات QA مؤقتة تحت build، لا مرجع ذهبي ولا تغيير لـqa/screenshots.
        val folder = File(System.getProperty("user.dir")!!, "build/reports/update-batch").apply { mkdirs() }
        val png = File(folder, "settings-mixed-$lang.png")
        // مسار Robolectric المدعوم، لا PixelCopy الذي ينتظر إعادة رسم نافذة جهاز.
        compose.onRoot().captureRoboImage(png.path, roborazziOptions = RoborazziOptions(taskType = RoborazziTaskType.Record))
        assertTrue(png.length() > 0)
    }

    @Test fun englishMixedRowsUseTranslatedChapterAndNumberedFallback() = localizedMixedResults("en")
    @Test fun arabicMixedRowsUseRtlAndArabicNumberedFallback() = localizedMixedResults("ar")
}
