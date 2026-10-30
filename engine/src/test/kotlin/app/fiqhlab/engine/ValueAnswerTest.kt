package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * قيمةُ الجواب (P-012 · D-147) بالمقيِّم العام وحده على **الحزمة الشاهدة** (سجود السهو، INV-05): المحرّكُ لا يعرف
 * باباً بعينه، فما يصحّ لمسألة «قدر الموقوف للحمل» في الفرائض يصحّ لمسألة قيمةٍ في الصلاة.
 * مسألةٌ مصطنعة («كم سجدةً للسهو؟»): قولان بالرمز نفسه WAJIB وقيمتين مختلفتين، ومتغيّرُ الجواب `jawab`.
 */
class ValueAnswerTest {
    private val m = "masala:sahw.how_many"
    private val jawab = "var:sahw_count"
    private val extra = listOf(
        """{"entity": "Variable", "id": "$jawab", "name_key": "text:var.sahw_count", "type": "enum", "values": ["one", "two"], "role": "jawab"}""",
        """{"entity": "Text", "id": "text:var.sahw_count.ar", "key": "text:var.sahw_count", "owner_ref": "$jawab", "kind": "name", "lang": "ar", "level": "student", "body": "عدد السجدات", "provenance": "human", "source_lang": "ar"}""",
        """{"entity": "Text", "id": "text:var.sahw_count.value.one.ar", "key": "text:var.sahw_count.value.one", "owner_ref": "$jawab", "kind": "name", "lang": "ar", "level": "student", "body": "سجدة واحدة", "provenance": "human", "source_lang": "ar"}""",
        """{"entity": "Text", "id": "text:var.sahw_count.value.two.ar", "key": "text:var.sahw_count.value.two", "owner_ref": "$jawab", "kind": "name", "lang": "ar", "level": "student", "body": "سجدتان", "provenance": "human", "source_lang": "ar"}""",
        """{"entity": "Masala", "id": "$m", "bab_id": "bab:ibadat.prayer.sahw", "title_key": "text:sahw.how_many.title", "status": "draft", "variables": ["var:in_prayer", "$jawab"]}""",
        qawl("hanafi", "two"), qawl("shafii", "one"), qawl("hanbali", "two"),
        table("hanafi"), table("shafii"), table("hanbali"),
    )

    private fun qawl(madhhab: String, value: String) =
        """{"entity": "Qawl", "id": "qawl:sahw.how_many.$madhhab", "masala_id": "$m", "madhhab": "$madhhab", "rank_in_madhhab": "unknown", "ruling": {"hukm": "WAJIB", "conditions": {"var": "var:in_prayer", "op": "eq", "value": true}, "value": {"var": "$jawab", "value": "$value"}}, "trust": "R0", "claims": []}"""

    private fun table(madhhab: String) =
        """{"entity": "DecisionTable", "masala_id": "$m", "source_scope": "$madhhab", "rows": [{"when": {"var": "var:in_prayer", "op": "eq", "value": true}, "then": "WAJIB", "qawl_id": "qawl:sahw.how_many.$madhhab"}], "default": "UNKNOWN"}"""

    private val g = Graph.fromJsonl(File("../qa/fixtures/witness_sahw/corpus.jsonl").readText() + "\n" + extra.joinToString("\n"))
    private val ev = Evaluators()

    @Test
    fun `اتفاق كاذب بقيم مختلفة ليس اتفاقا`() {
        val qs = g.qawlsOf(m)
        assertEquals("الرمزُ وحده واحد", 1, qs.map { ExerciseGen.rulingOf(it) }.distinct().size)
        assertEquals("والمفتاحُ المركّب يفرّقهما", 2, qs.map { ExerciseGen.rulingKey(it) }.distinct().size)
        assertNotEquals(ExerciseGen.rulingKey(g.require("qawl:sahw.how_many.hanafi")),
            ExerciseGen.rulingKey(g.require("qawl:sahw.how_many.shafii")))
        assertEquals(ExerciseGen.rulingKey(g.require("qawl:sahw.how_many.hanafi")),
            ExerciseGen.rulingKey(g.require("qawl:sahw.how_many.hanbali")))
        // وقولٌ بلا قيمة مفتاحُه رمزُه كما كان: لا يتغيّر شيءٌ في المسائل الأخرى
        assertEquals("WAJIB", ExerciseGen.rulingKey(g.require("qawl:sahw.left_wajib.hanafi")))
    }

    @Test
    fun `النسبة تسأل عن الرمز والقيمة معا`() {
        // بالرمز وحده: لا خلاف فلا تمرين (كان يُسقط السؤالَ وفي المسألة خلافٌ حقيقيّ)
        for (seed in 0 until 10) {
            val ex = ExerciseGen(g, ev, seed).attribution(m)
            assertNotNull(ex)
            val value = ex!!.focus["value"] as String
            assertEquals(jawab, ex.focus["value_var"])
            assertEquals("WAJIB", ex.focus["hukm"])
            val want = if (value == "two") setOf("hanafi", "hanbali") else setOf("shafii")
            assertEquals(Answer.Choice(want), ex.correct)
            assertTrue(Grader(g, ev).grade(ex, ex.correct).correct)
            assertFalse("من قال «سجدتان» ليس من قال «سجدة»", Grader(g, ev).grade(ex, Answer.Choice(setOf("hanafi", "shafii", "hanbali"))).correct)
        }
    }

    @Test
    fun `متغير الجواب ليس واقعة`() {
        assertEquals(listOf("var:in_prayer"), ExerciseGen.factVariables(g, m))
        assertTrue(WhatIf.changes(g, ev, m, "hanafi", mapOf("var:in_prayer" to true)).none { it.variable == jawab })
        for (seed in 0 until 10) {
            val gen = ExerciseGen(g, ev, seed)
            gen.scenario(m, "hanafi")?.let { assertFalse("فُرض الجوابُ واقعة", jawab in it.keys) }
            gen.facts(m, "hanafi")?.let { assertFalse(jawab in it.facts.keys) }
            gen.facts("masala:sahw.left_wajib", "hanafi")?.let { assertFalse("ولا يُقحم في مسألةٍ أخرى", jawab in it.facts.keys) }
        }
        assertNull("لا «شرط أم مانع أم سبب» لمتغيّر الجواب", ExerciseGen(g, ev, 1).shartManiSabab(jawab))
        // والفهرسُ المبنيُّ مرّةً (D-236) هو المسحُ القديم نفسُه بترتيبه، فلا يتغيّر تمرينٌ بالبذرة نفسِها
        val scan = g.of("Variable").filter { it.strOrNull("role") != ExerciseGen.JAWAB }.map { it.str("id") }
        assertEquals(scan, g.factVariableIds)
        assertFalse(jawab in g.factVariableIds)
    }

    @Test
    fun `العرض يحمل القيمة`() {
        val t = Texts(g)
        val h = t.hukm("WAJIB", "ar")
        assertEquals("$h: سجدتان", t.ruling(g.require("qawl:sahw.how_many.hanafi"), "ar"))
        assertEquals("$h: سجدة واحدة", t.ruling(g.require("qawl:sahw.how_many.shafii"), "ar"))
        assertEquals(h, t.ruling(g.require("qawl:sahw.left_wajib.hanafi"), "ar"))
        assertTrue(t.renderQawl("qawl:sahw.how_many.shafii", "ar").contains("سجدة واحدة"))
    }
}
