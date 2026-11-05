package app.fiqhlab

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.*
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

/** بيانات مصطنعة: لا تغيير للحزمة أو أهلية أسئلتها. */
internal object LabQuestionFixture {
    const val KEY = "question:lab.test"
    const val MASALA = "masala:safe"
    fun text(body: String, lang: String = "ar", level: String = "student", key: String = KEY): String =
        Json.write(mapOf("entity" to "Text", "id" to "$key.$lang.$level", "key" to key, "owner_ref" to MASALA,
            "lang" to lang, "level" to level, "body" to body))

    fun data(texts: List<String> = emptyList(), questionKey: String? = KEY): Loaded {
        val masala = Json.write(mapOf("entity" to "Masala", "id" to MASALA, "bab_id" to "bab:test",
            "variables" to listOf("var:a"), "title_key" to "title:lab.test", "question_key" to questionKey))
        val graph = """
            {"entity":"Bab","id":"bab:test"}
            {"entity":"Variable","id":"var:a","type":"bool","role":"shart","trust":"R2"}
            $masala
            {"entity":"Qawl","id":"q:yes","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"WAJIB","conditions":{"var":"var:a","op":"eq","value":true}}}
            {"entity":"Qawl","id":"q:no","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"JAIZ","conditions":{"var":"var:a","op":"eq","value":false}}}
            {"entity":"DecisionTable","masala_id":"masala:safe","source_scope":"hanafi","rows":[{"when":{"var":"var:a","op":"eq","value":true},"then":"WAJIB","qawl_id":"q:yes"},{"when":{"var":"var:a","op":"eq","value":false},"then":"JAIZ","qawl_id":"q:no"}],"default":"UNKNOWN"}
        """.trimIndent() + "\n" + (texts + text("عنوان منفصل عن السؤال", key = "title:lab.test")).joinToString("\n")
        return Loaded(PackManifest("synthetic:question", 1, 1, true, "test-only"), Graph.fromJsonl(graph))
    }
    fun exercise(data: Loaded): Exercise = LabPlanner(data.graph, data.ev)
        .session(emptyMap(), LabRequest(plan = Plan.PRO, lens = "student", masalaId = MASALA, today = today()), 17)
        .exercises.first { it.kind == Kind.HUKM_ON_MATN }
    fun state(ctx: Context) = UiState(Prefs(ctx)).also {
        it.lang = "ar"; it.lens = "student"; it.plan = Plan.FREE
    }
    fun clear(ctx: Context) {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE).edit().clear().commit()
    }
}

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class LabQuestionTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    @Before fun reset() = LabQuestionFixture.clear(ctx)

    @Test fun languageSwitchReturnsTheQuestionNotItsTitleOrKey() {
        val d = LabQuestionFixture.data(listOf(LabQuestionFixture.text("السؤال العربي"),
            LabQuestionFixture.text("English question", "en")))
        val ui = LabQuestionFixture.state(ctx); val ex = LabQuestionFixture.exercise(d)
        for ((lang, expected) in listOf("ar" to "السؤال العربي", "en" to "English question", "ar" to "السؤال العربي")) {
            ui.lang = lang
            assertEquals(expected, labQuestion(d, ui, ex))
        }
    }

    @Test fun usesTheAllowedLensRatherThanALockedSavedLens() {
        val d = LabQuestionFixture.data(listOf(LabQuestionFixture.text("سؤال الطالب"),
            LabQuestionFixture.text("سؤال المتخصص", level = "expert")))
        val ui = LabQuestionFixture.state(ctx); val ex = LabQuestionFixture.exercise(d)
        ui.lens = "expert"
        assertEquals("student", ui.allowedLens)
        assertEquals("سؤال الطالب", labQuestion(d, ui, ex))
        ui.plan = Plan.PRO
        assertEquals("سؤال المتخصص", labQuestion(d, ui, ex))
        ui.plan = Plan.FREE
        assertEquals("سؤال الطالب", labQuestion(d, ui, ex))
    }

    @Test fun usesTheExistingArabicFallbackWithoutInventingTranslation() {
        val original = "ما الحكم في هذه المسألة؟\nهذا تمام السؤال."
        val d = LabQuestionFixture.data(listOf(LabQuestionFixture.text(original)))
        val ui = LabQuestionFixture.state(ctx).also { it.lang = "en" }
        assertEquals(original, labQuestion(d, ui, LabQuestionFixture.exercise(d)))
    }

    @Test fun absentAndBlankQuestionsNeverLeakKeysOrSubstituteTheTitle() {
        val ui = LabQuestionFixture.state(ctx)
        for (d in listOf(LabQuestionFixture.data(questionKey = null), LabQuestionFixture.data(),
            LabQuestionFixture.data(listOf(LabQuestionFixture.text(" \n\t "))))) {
            val ex = LabQuestionFixture.exercise(d)
            assertNull(labQuestion(d, ui, ex))
            assertNull(labQuestion(d, ui, ex.copy(masalaId = null)))
            assertNull(labQuestion(d, ui, ex.copy(masalaId = "masala:absent")))
        }
    }
}
