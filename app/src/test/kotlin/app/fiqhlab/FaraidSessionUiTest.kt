package app.fiqhlab

import android.content.Context
import androidx.activity.OnBackPressedDispatcher
import androidx.activity.compose.LocalOnBackPressedDispatcherOwner
import androidx.compose.material3.Text
import androidx.compose.material3.Surface
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalResources
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.*
import app.fiqhlab.packs.faraid.*
import app.fiqhlab.packs.faraid.FaraidSkills
import org.junit.Assert.*
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/** يعبر الشاشة وزر التدريب الحقيقي؛ لا يستدعي أجسام التصحيح بالانعكاس. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "ar-rSA-w411dp-h891dp-xhdpi")
@GraphicsMode(GraphicsMode.Mode.NATIVE)
class FaraidSessionUiTest {
    @get:Rule val compose = createComposeRule()
    private val ctx: Context get() = ApplicationProvider.getApplicationContext<Context>().localized("ar")
    private lateinit var prefs: Prefs
    private lateinit var ui: UiState
    private lateinit var back: OnBackPressedDispatcher
    private var visible by mutableStateOf(true)
    private var extra by mutableStateOf(false)
    private var backCalls = 0

    @Before fun reset() {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
        prefs = Prefs(ctx).apply { lang = "ar"; madhhab = "hanafi" }
        // اختيار مهارة متعددة المهارات عبر تاريخ المتعلم العادي، دون حقن بذرة في الإنتاج.
        prefs.saveLearner(mapOf(FaraidSkills.UMARIYYA to LearnerState(FaraidSkills.UMARIYYA,
            errors = mapOf("err:faraid:wrong_share" to 100))))
        ui = UiState(prefs)
    }

    private fun show(app: Boolean = false, dev: Boolean = true) {
        val c = ctx
        compose.setContent {
            back = LocalOnBackPressedDispatcherOwner.current!!.onBackPressedDispatcher
            CompositionLocalProvider(LocalContext provides c, LocalResources provides c.resources) {
                FiqhTheme(dark = false, lang = "ar") { Surface {
                    if (extra) Text("إعادة تركيب الأب")
                    if (app) AppBody(remember { Loaded(PackManifest("test:faraid", 1, 1, dev, ""), Graph.fromJsonl("")) }, ui)
                    else if (visible) FaraidScreen(ui, back = { backCalls++; visible = false })
                } }
            }
        }
        if (app) {
            compose.onNodeWithText(ctx.getString(R.string.tab_lab)).performClick()
            if (!dev) return
            compose.onNodeWithText(ctx.getString(R.string.faraid_title)).performScrollTo().performClick()
        }
        enterDrill()
    }

    private fun enterDrill() {
        compose.onNodeWithText(ctx.getString(R.string.faraid_drill)).performScrollTo().performClick()
        compose.onNodeWithText(ctx.getString(R.string.faraid_drill_q)).assertExists()
    }

    private fun zeroAnswer() {
        val fields = compose.onAllNodes(hasSetTextAction())
        val count = fields.fetchSemanticsNodes().size
        assertTrue("لم تُعرض حقول جواب التدريب", count > 0)
        repeat(count) { fields[it].performScrollTo().performTextInput("0") }
    }

    private fun action(text: Int): () -> Boolean = compose.onNodeWithText(ctx.getString(text))
        .fetchSemanticsNode().config[SemanticsActions.OnClick].action!!

    @Test fun repeatedCheckBeforeRecompositionRecordsEverySkillOnlyOnce() {
        show(); zeroAnswer()
        val check = action(R.string.check)
        compose.runOnIdle {
            check()
            val once = prefs.learner()
            assertEquals(1, prefs.doneToday(today()))
            assertTrue("يجب أن يختبر السؤال عدة مهارات", once.values.count { it.attempts == 1 } >= 2)
            check()
            println("العداد بعد الفعل المكرر: ${prefs.doneToday(today())}؛ بعد الأول: $once؛ بعد الثاني: ${prefs.learner()}")
            assertEquals("التصحيح المكرر احتسب السؤال مرتين", 1, prefs.doneToday(today()))
            assertEquals("التصحيح المكرر غيّر المهارات المحفوظة", once, prefs.learner())
        }
        compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertExists()
    }

    @Test fun nextAndOldCheckCannotSkipOrRecordASecondQuestion() {
        show(); zeroAnswer()
        val oldCheck = action(R.string.check)
        compose.runOnIdle { oldCheck() }
        val next = action(R.string.faraid_new_problem)
        val once = prefs.learner()
        compose.runOnIdle { next(); next(); oldCheck() }
        compose.onNodeWithText(ctx.getString(R.string.check)).assertExists()
        compose.runOnIdle { assertEquals(1, prefs.doneToday(today())); assertEquals(once, prefs.learner()) }
        zeroAnswer()
        val newCheck = action(R.string.check)
        compose.runOnIdle { oldCheck(); newCheck() }
        val twice = prefs.learner()
        compose.runOnIdle { next(); oldCheck(); newCheck() }
        compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertExists()
        compose.runOnIdle { assertEquals(2, prefs.doneToday(today())); assertEquals(twice, prefs.learner()) }
    }

    @Test fun calculatorClosesCapturedCheckBeforeRecompositionAndAfterReopen() {
        show(); zeroAnswer()
        val check = action(R.string.check)
        val calculator = action(R.string.faraid_calc)
        val before = prefs.learner()
        compose.runOnIdle { calculator(); check(); assertEquals(0, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
        enterDrill()
        compose.runOnIdle { check(); assertEquals(0, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
        compose.onNodeWithText(ctx.getString(R.string.check)).assertExists()
    }

    @Test fun calculatorClosesCapturedNextAndKeepsTheFreshQuestionUnanswered() {
        show(); zeroAnswer()
        val check = action(R.string.check)
        compose.runOnIdle { check() }
        val next = action(R.string.faraid_new_problem)
        val calculator = action(R.string.faraid_calc)
        val once = prefs.learner()
        compose.runOnIdle { calculator(); next(); check() }
        enterDrill()
        compose.runOnIdle { next(); check(); assertEquals(1, prefs.doneToday(today())); assertEquals(once, prefs.learner()) }
        compose.onNodeWithText(ctx.getString(R.string.check)).assertExists()
    }

    @Test fun toolbarBackClosesCheckImmediatelyAndOnlyLeavesOnce() {
        show(); zeroAnswer()
        val check = action(R.string.check)
        val leave = compose.onNodeWithContentDescription(ctx.getString(R.string.back))
            .fetchSemanticsNode().config[SemanticsActions.OnClick].action!!
        val before = prefs.learner()
        compose.runOnIdle { leave(); leave(); check(); assertEquals(1, backCalls); assertEquals(0, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
        compose.runOnIdle { visible = true }
        enterDrill()
        compose.runOnIdle { check(); assertEquals(0, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
    }

    @Test fun systemBackClosesCheckBeforeDisposal() {
        show(); zeroAnswer()
        val check = action(R.string.check)
        val before = prefs.learner()
        compose.runOnIdle { back.onBackPressed(); check(); assertEquals(1, backCalls); assertEquals(0, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
        compose.onNodeWithText(ctx.getString(R.string.faraid_drill_q)).assertDoesNotExist()
    }

    @Test fun disposalWithoutBackRejectsCapturedCallbacksAfterReopen() {
        show(); zeroAnswer()
        val check = action(R.string.check)
        val before = prefs.learner()
        compose.runOnIdle { visible = false }
        compose.runOnIdle { check(); assertEquals(0, prefs.doneToday(today())); visible = true }
        enterDrill()
        compose.runOnIdle { check(); assertEquals(0, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
    }

    @Test fun madhhabChangeRejectsCheckBeforeFrameAndClearsOldAnswers() {
        show(); zeroAnswer()
        val check = action(R.string.check)
        val before = prefs.learner()
        compose.runOnIdle { ui.madhhab = "maliki"; check(); assertEquals(0, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
        compose.onNodeWithText(ctx.getString(R.string.check)).assertExists()
        compose.onAllNodes(hasSetTextAction()).fetchSemanticsNodes().forEach {
            assertEquals("", it.config[SemanticsProperties.EditableText].text)
        }
        compose.runOnIdle { check(); assertEquals(0, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
    }

    @Test fun madhhabChangeRejectsNextAndDoesNotCarryCorrectionIntoNewContext() {
        show(); zeroAnswer()
        val check = action(R.string.check)
        compose.runOnIdle { check() }
        val next = action(R.string.faraid_new_problem)
        val once = prefs.learner()
        compose.runOnIdle { ui.madhhab = "maliki"; next(); check(); assertEquals(1, prefs.doneToday(today())); assertEquals(once, prefs.learner()) }
        compose.onNodeWithText(ctx.getString(R.string.check)).assertExists()
        compose.onNodeWithText(ctx.getString(R.string.faraid_new_problem)).assertDoesNotExist()
        zeroAnswer()
        val fresh = action(R.string.check)
        compose.runOnIdle { fresh(); next(); check() }
        compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertExists()
        compose.runOnIdle { assertEquals(2, prefs.doneToday(today())) }
    }

    @Test fun restoredLearnerRejectsOldCheckBeforeFrameAndUsesTheRestoredHistory() {
        show(); zeroAnswer()
        val check = action(R.string.check)
        val backup = prefs.backup()
        compose.runOnIdle {
            assertTrue(prefs.restore(backup)); ui.reload()
            val restored = prefs.learner()
            check()
            assertEquals(0, prefs.doneToday(today())); assertEquals(restored, prefs.learner())
        }
        zeroAnswer()
        val fresh = action(R.string.check)
        compose.runOnIdle { check(); fresh() }
        compose.runOnIdle { assertEquals(1, prefs.doneToday(today())); assertTrue(prefs.learner().values.all { it.attempts == 1 }) }
    }

    @Test fun restoredLearnerRejectsOldNextAndClearsThePreviousCorrection() {
        show(); zeroAnswer()
        val backup = prefs.backup()
        val check = action(R.string.check)
        compose.runOnIdle { check() }
        val next = action(R.string.faraid_new_problem)
        compose.runOnIdle {
            assertTrue(prefs.restore(backup)); ui.reload()
            val restored = prefs.learner()
            next(); check()
            assertEquals(1, prefs.doneToday(today())); assertEquals(restored, prefs.learner())
        }
        compose.onNodeWithText(ctx.getString(R.string.check)).assertExists()
        compose.onNodeWithText(ctx.getString(R.string.faraid_new_problem)).assertDoesNotExist()
    }

    @Test fun ordinaryRecompositionPreservesAnswersAndCorrection() {
        show(); zeroAnswer()
        val check = action(R.string.check)
        compose.runOnIdle { extra = true }
        compose.onAllNodes(hasSetTextAction()).fetchSemanticsNodes().forEach {
            assertEquals("0", it.config[SemanticsProperties.EditableText].text)
        }
        compose.runOnIdle { check() }
        val once = prefs.learner()
        compose.runOnIdle { extra = false; check() }
        compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertExists()
        compose.runOnIdle { assertEquals(1, prefs.doneToday(today())); assertEquals(once, prefs.learner()) }
    }

    @Test fun devDrillKeepsItsExistingQuotaAndEmptyZeroContracts() {
        repeat(10) { prefs.countExercise(today()) }
        show()
        assertEquals(Fraction.ZERO, parseFraction(""))
        val check = action(R.string.check)
        compose.runOnIdle { check(); check(); assertEquals(11, prefs.doneToday(today())) }
        compose.onNodeWithText(ctx.getString(R.string.incorrect)).assertExists()
    }


    @Test fun correctAnswerRecordsExactlyTheQuestionsSkillsOnce() {
        show()
        // نقرأ الورثة المعروضين أنفسهم، لا بذرة خاصة ولا استدعاءً انعكاسياً.
        val estate = mutableMapOf<Heir, Int>()
        val tr = keyResolver(ctx)
        for (heir in Heir.entries) {
            val prefix = "• ${bidi(tr("faraid_heir_${heir.name.lowercase()}", emptyList()))} × "
            val nodes = compose.onAllNodesWithText(prefix, substring = true).fetchSemanticsNodes()
            if (nodes.isNotEmpty()) estate[heir] = nodes.single().config[SemanticsProperties.Text].single().text.removePrefix(prefix).toInt()
        }
        assertTrue(estate.isNotEmpty())
        val solution = Faraid.solve(estate, madhhabOf(ui))
        val skills = FaraidSkills.of(solution)
        assertTrue("يجب أن يشمل السؤال عدة مهارات", skills.size >= 2)
        val before = prefs.learner()
        for ((heir, fraction) in FaraidDiagnosis.answerOf(solution, estate)) {
            val label = tr("faraid_heir_${heir.name.lowercase()}", emptyList())
            compose.onNode(hasSetTextAction() and hasText(label)).performScrollTo().performTextInput(fraction.toString())
        }
        val check = action(R.string.check)
        compose.runOnIdle { check(); check() }
        compose.onNodeWithText(ctx.getString(R.string.correct)).assertExists()
        compose.runOnIdle {
            val grade = Grade(true, 1.0, emptyList())
            val expected = before.toMutableMap()
            for (skill in skills) expected[skill] = LearnerModel.update(before[skill] ?: LearnerState(skill), grade, today())
            assertEquals(expected, prefs.learner())
            assertEquals(1, prefs.doneToday(today()))
        }
    }

    @Test fun actualAppBackRejectsTheDrillCallbackBeforeTheRouteIsDisposed() {
        show(app = true); zeroAnswer()
        val check = action(R.string.check)
        val before = prefs.learner()
        compose.runOnIdle { back.onBackPressed(); check(); assertEquals(0, prefs.doneToday(today())); assertEquals(before, prefs.learner()) }
        compose.onNodeWithText(ctx.getString(R.string.start_session)).assertExists()
        compose.onNodeWithText(ctx.getString(R.string.faraid_drill_q)).assertDoesNotExist()
    }

    @Test fun shippedPackStillDoesNotOfferTheFaraidCalculatorOrDrill() {
        show(app = true, dev = false)
        compose.onNodeWithText(ctx.getString(R.string.start_session)).assertExists()
        compose.onNodeWithText(ctx.getString(R.string.faraid_title)).assertDoesNotExist()
        compose.onNodeWithText(ctx.getString(R.string.faraid_drill)).assertDoesNotExist()
    }

}
