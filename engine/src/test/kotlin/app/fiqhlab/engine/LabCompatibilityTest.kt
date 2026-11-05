package app.fiqhlab.engine

import org.junit.Assert.*
import org.junit.Test

/** نقائض نقل #4 إلى عقد P-012 الحالي؛ كل البيانات مصطنعة ولا تغيّر المدوّنة. */
class LabCompatibilityTest {
    private val m = "masala:test.value"
    private val ev = Evaluators()
    private fun safetyGraphText(complete: Boolean = true): String = """
        {"entity":"Bab","id":"bab:safe"}
        {"entity":"Variable","id":"var:a","type":"bool","role":"shart","trust":"R2"}
        {"entity":"Variable","id":"var:noise","type":"bool","role":"shart"}
        {"entity":"Masala","id":"masala:safe","bab_id":"bab:safe","variables":["var:a"]}
        {"entity":"Qawl","id":"q:safe","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"WAJIB","conditions":{"var":"var:a","op":"eq","value":true}}}
        {"entity":"Qawl","id":"q:other","masala_id":"masala:safe","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"JAIZ","conditions":{"var":"var:a","op":"eq","value":false}}}
        {"entity":"DecisionTable","masala_id":"masala:safe","source_scope":"hanafi","rows":[{"when":{"var":"var:a","op":"eq","value":true},"then":"WAJIB","qawl_id":"q:safe"}${if (complete) ",{\"when\":{\"var\":\"var:a\",\"op\":\"eq\",\"value\":false},\"then\":\"JAIZ\",\"qawl_id\":\"q:other\"}" else ""}],"default":"UNKNOWN"}
    """.trimIndent()
    private fun graphText(tags: String = "[]", status: String = "active") = """
        {"entity":"Bab","id":"bab:test"}
        {"entity":"Variable","id":"var:present","type":"bool","role":"shart","trust":"R2"}
        {"entity":"Variable","id":"var:answer","type":"enum","role":"jawab","values":["one","two"]}
        {"entity":"Masala","id":"$m","bab_id":"bab:test","variables":["var:present","var:answer"],"tags":$tags}
        {"entity":"Qawl","id":"q:1","masala_id":"$m","madhhab":"hanafi","trust":"R2","status":"$status","ruling":{"hukm":"WAJIB","conditions":{"var":"var:present","op":"eq","value":true},"value":{"var":"var:answer","value":"one"}}}
        {"entity":"Qawl","id":"q:2","masala_id":"$m","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"WAJIB","conditions":{"var":"var:present","op":"eq","value":true},"value":{"var":"var:answer","value":"two"}}}
        {"entity":"Qawl","id":"q:3","masala_id":"$m","madhhab":"shafii","trust":"R2","ruling":{"hukm":"WAJIB","conditions":{"var":"var:present","op":"eq","value":true},"value":{"var":"var:answer","value":"one"}}}
        {"entity":"DecisionTable","masala_id":"$m","source_scope":"hanafi","rows":[{"when":{"var":"var:present","op":"eq","value":true},"then":"WAJIB","qawl_id":"q:1"}],"default":"UNKNOWN"}
        {"entity":"Variable","id":"var:foreign","type":"bool","role":"shart"}
    """.trimIndent()
    private fun graph(tags: String = "[]", status: String = "active") = Graph.fromJsonl(graphText(tags, status))

    @Test fun `R3+ رتبة تدريب والرمز المجهول مرفوض`() {
        assertEquals(3, Trust.rank("R3+"))
        assertEquals(0, Trust.rank("R99"))
        assertEquals(0, Trust.rank("3"))
    }

    @Test fun `نسبة الحكم بالقيمة ومعرف القول لا بالمذهب وحده`() {
        val g = graph()
        repeat(10) { seed ->
            val ex = ExerciseGen(g, ev, seed).attribution(m)!!
            assertTrue(ExerciseVerifier(g, ev).verify(ex).toString(), ExerciseVerifier(g, ev).verify(ex).ok)
            val forged = ex.copy(focus = ex.focus + ("value" to if (ex.focus["value"] == "one") "two" else "one"))
            assertFalse(ExerciseVerifier(g, ev).verify(forged).ok)
        }
    }

    @Test fun `جواب القيمة لا يصير واقعة مخفية في تمرين الوقائع`() {
        // المقصود اختبار استبعاد الجواب لا قبول فجوة: كلا بديلَي الواقعة لهما حكم معلوم.
        val complete = graphText().replace(
            "\"qawl_id\":\"q:1\"}],\"default\":\"UNKNOWN\"",
            "\"qawl_id\":\"q:1\"},{\"when\":{\"var\":\"var:present\",\"op\":\"eq\",\"value\":false},\"then\":\"JAIZ\",\"qawl_id\":\"q:absent\"}],\"default\":\"UNKNOWN\""
        ) + "\n" + """{"entity":"Qawl","id":"q:absent","masala_id":"$m","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"JAIZ","conditions":{"var":"var:present","op":"eq","value":false}}}"""
        val g = Graph.fromJsonl(complete)
        val ex = ExerciseGen(g, ev, 0).facts(m, "hanafi")!!
        assertFalse("var:answer" in ex.facts)
        assertTrue(ExerciseVerifier(g, ev).verify(ex).toString(), ExerciseVerifier(g, ev).verify(ex).ok)
    }

    @Test fun `سؤال القيمة لا يولد سؤال حكم مبتورا`() {
        val g = graph()
        val planner = LabPlanner(g, ev)
        assertNull(planner.verified(ExerciseGen(g, ev, 0), ExerciseVerifier(g, ev), Kind.HUKM_ON_MATN, m, "hanafi"))
    }

    @Test fun `المسألة غير المصاغة لا تدخل أي تدريب`() {
        val g = graph("[\"unformulated:held\"]")
        assertTrue(LabPlanner(g, ev).session(emptyMap(), LabRequest(plan = Plan.PRO, lens = "expert", masalaId = m), 1).items.isEmpty())
    }

    @Test fun `رتبة متقاعدة أو مختلف فيها لا تمنح إذن التدريب`() {
        val g = graph()
        assertEquals(0, Trust.of(g, mapOf("trust" to "R3", "status" to "retired")))
        assertEquals(0, Trust.of(g, mapOf("trust" to "R3", "status" to "disputed")))
    }

    @Test fun `خطوات مفبركة لا يعتمدها مصحح يقارن المفتاح بنفسه`() {
        val ex = Exercise(Kind.STEPWISE, "student", m, null, emptyMap(), emptyMap(), emptyList(),
            Answer.Steps(listOf(Step("fabricated", 42))), skill = SkillId.of(Kind.STEPWISE, m))
        assertFalse(ExerciseVerifier(graph(), ev).verify(ex).ok)
    }

    @Test fun `إنشاء حالة بلا محاولات ليس دليلا لرفع العدسة`() {
        val rows = (1..3).joinToString("\n") { i -> """{"entity":"Masala","id":"masala:$i","bab_id":"bab:test","variables":[]}""" }
        val g = Graph.fromJsonl("""{"entity":"Bab","id":"bab:test"}""" + "\n" + rows)
        val cat = (1..3).associate { i -> "masala:$i" to setOf(SkillId.of(Kind.HUKM_ON_MATN, "masala:$i")) }
        val states = cat.values.flatten().associateWith { LearnerState(it, mastery = 1.0, attempts = 0) }
        assertEquals("simple", LearnerMap.build(g, states, 0, cat).suggestedLens)
        assertEquals(0.0, LearnerMap.build(g, states, 0, cat).overall, 0.0)
    }

    @Test fun `متغير الجواب لا يعرض حتى مشتتا في الوقائع`() {
        val g = graph()
        val ex = ExerciseGen(g, ev, 0).facts(m, "hanafi")!!
        val forged = ex.copy(facts = ex.facts + ("var:answer" to "one"), options = ex.options + Option("var:answer"))
        assertTrue(ExerciseVerifier.ANSWER_AS_FACT in ExerciseVerifier(g, ev).verify(forged).reasons)
    }

    @Test fun `المدقق يمنع جواب الحكم المبتور حتى خارج الخطاط`() {
        val g = graph()
        val ex = ExerciseGen(g, ev, 0).hukmOnMatn(m, "hanafi")!!
        assertTrue(ExerciseVerifier.INCOMPLETE_RULING in ExerciseVerifier(g, ev).verify(ex).reasons)
    }

    @Test fun `اتحاد الرمز مع اختلاف القيد لا يجيز تمرين الحكم`() {
        val text = graphText().replace(",\"value\":{\"var\":\"var:answer\",\"value\":\"one\"}", "")
            .replace(",\"value\":{\"var\":\"var:answer\",\"value\":\"two\"}", "")
            .replace("\"value\":true", "\"value\":false", ignoreCase = false)
        // نعيد قيد القول الأول وحده إلى true، فيتحد الرمز وتختلف القيود.
        val g = Graph.fromJsonl(text.replaceFirst("\"value\":false", "\"value\":true"))
        assertTrue(g.qawlsOf(m).all { ExerciseGen.valueOf(it) == null })
        assertFalse(TrainingEligibility.hukm(g, m))
        assertNull(LabPlanner(g, ev).verified(ExerciseGen(g, ev, 0), ExerciseVerifier(g, ev), Kind.HUKM_ON_MATN, m, "hanafi"))
    }

    @Test fun `المسودة والمتقاعد لا يمران ولا يرفعان الإتقان`() {
        for (status in listOf("draft", "retired")) {
            val g = Graph.fromJsonl(graphText().replace("\"tags\":[]", "\"tags\":[],\"status\":\"$status\""))
            val skill = SkillId.of(Kind.ATTRIBUTION, m)
            val states = mapOf(skill to LearnerState(skill, mastery = 1.0, attempts = 5))
            assertTrue(LabPlanner(g, ev).session(states, LabRequest(plan = Plan.PRO, lens = "expert", masalaId = m), 0).items.isEmpty())
            val map = LearnerMap.build(g, states, 0, mapOf(m to setOf(skill)))
            assertEquals(0.0, map.overall, 0.0)
            assertTrue(map.path.isEmpty())
        }
    }

    @Test fun `الرتبة العليا لا تحيي دعوى متقاعدة أو مفقودة`() {
        val g = Graph.fromJsonl("""{"entity":"Claim","id":"c:old","trust":"R3+","status":"retired"}""")
        assertEquals(0, Trust.of(g, mapOf("trust" to "R3+", "claims" to listOf("c:old"))))
        assertEquals(0, Trust.of(g, mapOf("trust" to "R3+", "claims" to listOf("c:missing"))))
    }

    @Test fun `المصدر المتقاعد لا يمر حتى في عتبة المثبتات`() {
        val g = graph(status = "retired")
        val ex = ExerciseGen(g, ev, 0).attribution(m)!!
        assertTrue(ExerciseVerifier.LOW_TRUST in ExerciseVerifier(g, ev, minTrust = 0).verify(ex).reasons)
    }

    @Test fun `إسناد تمرين إلى مهارة أو عدسة زائفة مرفوض`() {
        val g = graph()
        val ex = ExerciseGen(g, ev, 0).attribution(m)!!
        val verifier = ExerciseVerifier(g, ev)
        assertFalse(verifier.verify(ex.copy(skill = SkillId.of(Kind.HUKM_ON_MATN, m))).ok)
        assertFalse(verifier.verify(ex.copy(level = "simple")).ok)
        assertFalse(verifier.verify(ex.copy(correct = Answer.Order(ex.options.map { it.ref }))).ok)
    }

    @Test fun `حالة محفوظة لمهارة غير متاحة لا تطلب التدريب ولا ترفع العدسة`() {
        val g = graph()
        val skill = SkillId.of(Kind.HUKM_ON_MATN, m)
        val states = mapOf(skill to LearnerState(skill, mastery = 1.0, attempts = 5, card = Card(due = 0)))
        val map = LearnerMap.build(g, states, 0, mapOf(m to emptySet()))
        assertTrue(map.path.isEmpty())
        assertEquals(1, map.orphans)
        assertEquals(0.0, map.overall, 0.0)
        assertTrue(map.levels.all { it.skills == 0 })
    }

    @Test fun `لا استحقاق بلا محاولة والقيم غير المنتهية لا ترفع الإتقان`() {
        val g = graph()
        val skill = SkillId.of(Kind.ATTRIBUTION, m)
        val states = mapOf(skill to LearnerState(skill, mastery = 1.0, attempts = 0, card = Card(due = 0)))
        val map = LearnerMap.build(g, states, 0, mapOf(m to setOf(skill)))
        assertTrue(map.path.none { it.origin == Origin.DUE })
        assertEquals(0.0, LearnerMap.current(LearnerState(skill, Double.NaN, attempts = 5), 0), 0.0)
        assertEquals(0.0, LearnerMap.current(LearnerState(skill, Double.POSITIVE_INFINITY, attempts = 5), 0), 0.0)
    }

    @Test fun `معرف مفقود وطلب سلبي لا يكسران الخطاط`() {
        val g = graph()
        val planner = LabPlanner(g, ev)
        assertTrue(planner.session(emptyMap(), LabRequest(masalaId = "masala:missing"), 0).items.isEmpty())
        assertTrue(planner.session(emptyMap(), LabRequest(size = -1), 0).items.isEmpty())
        assertTrue(LearnerMap.build(g, emptyMap(), 0, emptyMap(), pathLimit = -1).path.isEmpty())
    }

    @Test fun `تمرين دور عالمي لا يلتف على حجب مسألته الوحيدة`() {
        for (held in listOf(false, true)) {
            val g = graph(if (held) "[\"unformulated:held\"]" else "[]")
            val ex = ExerciseGen(g, ev, 0).shartManiSabab("var:present")!!
            assertNull(ex.masalaId)
            assertEquals(!held, ExerciseVerifier(g, ev).verify(ex).ok)
        }
    }

    @Test fun `وسم النص العالمي يحتاج مسألة متصلة مسموحة`() {
        val linked = """
            {"entity":"Dalil","id":"dalil:test"}
            {"entity":"Istidlal","id":"istidlal:test","qawl_id":"q:1","dalil_id":"dalil:test","wajh_key":"wajh:test"}
            {"entity":"Claim","id":"claim:asl","kind":"asl_link","subject_ref":"dalil:test","statement":"amm","trust":"R2","status":"active"}
        """.trimIndent()
        for (held in listOf(false, true)) {
            val g = Graph.fromJsonl(graphText(if (held) "[\"unformulated:held\"]" else "[]") + "\n" + linked)
            val ex = ExerciseGen(g, ev, 0).usulTagging("claim:asl")!!
            assertNull(ex.masalaId)
            assertEquals(!held, ExerciseVerifier(g, ev).verify(ex).ok)
        }
    }

    @Test fun `إتقان دور عام لا يثبت إتقان مسألتين لم تجربا`() {
        val g = Graph.fromJsonl("""
            {"entity":"Bab","id":"bab:test"}
            {"entity":"Variable","id":"var:a","type":"bool","role":"shart","trust":"R2"}
            {"entity":"Variable","id":"var:b","type":"bool","role":"mani","trust":"R2"}
            {"entity":"Masala","id":"masala:a","bab_id":"bab:test","variables":["var:a"]}
            {"entity":"Masala","id":"masala:b","bab_id":"bab:test","variables":["var:b"]}
        """.trimIndent())
        val skill = SkillId.of(Kind.SHART_MANI_SABAB, null)
        val states = mapOf(skill to LearnerState(skill, mastery = 1.0, attempts = 7, card = Card(due = 100, reps = 7)))
        val planner = LabPlanner(g, ev)
        assertTrue(planner.catalog().values.all { it.isEmpty() })
        // حتى لو أخطأ المستدعي وأدرج المهارة العامة في المقام لا يحدث إتقان زائف.
        val catalog = mapOf("masala:a" to setOf(skill), "masala:b" to setOf(skill))
        val map = LearnerMap.build(g, states, 0, catalog)
        assertEquals(0.0, map.overall, 0.0)
        assertTrue(map.babs.flatMap { it.masail }.all { it.status == MapStatus.NEW && it.seen == 0 })
        assertTrue(planner.session(emptyMap(), LabRequest(plan = Plan.PRO, masalaId = "masala:a"), 0).items.isNotEmpty())
    }

    @Test fun `نقل علّة القول إلى مذهب آخر مرفوض`() {
        val g = Graph.fromJsonl(graphText()
            .replace("\"id\":\"q:1\"", "\"id\":\"q:1\",\"rationale_key\":\"illa:one\"")
            .replace("\"id\":\"q:2\"", "\"id\":\"q:2\",\"rationale_key\":\"illa:two\""))
        val ex = ExerciseGen(g, ev, 0).illa("q:1")!!
        assertTrue(ExerciseVerifier(g, ev).verify(ex).ok)
        assertFalse(ExerciseVerifier(g, ev).verify(ex.copy(scope = "maliki")).ok)
    }

    @Test fun `دعوى متقاعدة تحت مصدر عال لا تمر في عتبة المثبتات`() {
        val g = Graph.fromJsonl(graphText().replace("\"id\":\"q:1\"", "\"id\":\"q:1\",\"claims\":[\"claim:retired\"]") +
            "\n" + """{"entity":"Claim","id":"claim:retired","trust":"R3+","status":"retired"}""")
        val ex = ExerciseGen(g, ev, 0).attribution(m)!!
        assertFalse(ExerciseVerifier(g, ev, minTrust = 0).verify(ex).ok)
    }

    @Test fun `لا يختلق التمرين العام مهارة مسألة بتغيير المعرفين`() {
        val g = graph()
        val ex = ExerciseGen(g, ev, 0).shartManiSabab("var:present")!!
        val forged = ex.copy(masalaId = m, skill = SkillId.of(ex.kind, m))
        assertFalse(ExerciseVerifier(g, ev).verify(forged).ok)
    }

    @Test fun `فشل عينة R1 لا يخفي واقعة R2 صالحة ولا يغير مقام الإتقان`() {
        for (reversed in listOf(false, true)) {
            val a = if (reversed) "R1" else "R2"
            val b = if (reversed) "R2" else "R1"
            val g = Graph.fromJsonl("""
                {"entity":"Bab","id":"bab:test"}
                {"entity":"Variable","id":"var:a","type":"bool","role":"shart"}
                {"entity":"Masala","id":"masala:a","bab_id":"bab:test","variables":["var:a"]}
                {"entity":"Qawl","id":"q:a","masala_id":"masala:a","madhhab":"hanafi","trust":"$a","ruling":{"hukm":"WAJIB","conditions":{"var":"var:a","op":"eq","value":true}}}
                {"entity":"Qawl","id":"q:b","masala_id":"masala:a","madhhab":"hanafi","trust":"$b","ruling":{"hukm":"JAIZ","conditions":{"var":"var:a","op":"eq","value":false}}}
                {"entity":"DecisionTable","masala_id":"masala:a","source_scope":"hanafi","rows":[{"when":{"var":"var:a","op":"eq","value":true},"then":"WAJIB","qawl_id":"q:a"},{"when":{"var":"var:a","op":"eq","value":false},"then":"JAIZ","qawl_id":"q:b"}],"default":"UNKNOWN"}
            """.trimIndent())
            val planner = LabPlanner(g, ev)
            val skill = SkillId.of(Kind.HUKM_ON_MATN, "masala:a")
            assertEquals(setOf(skill), planner.catalog(lens = "simple")["masala:a"])
            repeat(20) { seed ->
                val ex = planner.verified(ExerciseGen(g, ev, seed), ExerciseVerifier(g, ev), Kind.HUKM_ON_MATN, "masala:a", "hanafi")
                assertNotNull("البذرة $seed، عكس الرتب $reversed", ex)
                assertTrue(ExerciseVerifier(g, ev).verify(ex!!).ok)
                assertEquals(if (reversed) "JAIZ" else "WAJIB", (ex.correct as Answer.Choice).refs.single())
            }
        }
    }

    @Test fun `مشتت علة ملتبس لا يخفي بدائل سليمة من الفهرس`() {
        val rows = (1..6).joinToString("\n") { i ->
            val masala = if (i <= 2) "masala:a" else "masala:b"
            """{"entity":"Qawl","id":"q:$i","masala_id":"$masala","madhhab":"hanafi","trust":"R2","rationale_key":"illa:$i","ruling":{"hukm":"WAJIB"}}"""
        }
        val g = Graph.fromJsonl("""
            {"entity":"Bab","id":"bab:test"}
            {"entity":"Masala","id":"masala:a","bab_id":"bab:test","variables":[]}
            {"entity":"Masala","id":"masala:b","bab_id":"bab:test","variables":[]}
        """.trimIndent() + "\n" + rows)
        val planner = LabPlanner(g, ev)
        assertEquals(setOf(SkillId.of(Kind.ILLA, "masala:a")), planner.catalog()["masala:a"])
        repeat(20) { seed ->
            val ex = planner.verified(ExerciseGen(g, ev, seed), ExerciseVerifier(g, ev), Kind.ILLA, "masala:a", null)
            assertNotNull(ex)
            assertTrue(ExerciseVerifier(g, ev).verify(ex!!).ok)
        }
    }

    @Test fun `ربط قول متقاعد لا يجيز تمرين الوسم العالمي`() {
        val extra = """
            {"entity":"Dalil","id":"dalil:test"}
            {"entity":"Istidlal","id":"istidlal:test","qawl_id":"q:1","dalil_id":"dalil:test","wajh_key":"wajh:test"}
            {"entity":"Claim","id":"claim:asl","kind":"asl_link","subject_ref":"dalil:test","statement":"amm","trust":"R2","status":"active"}
        """.trimIndent()
        val g = Graph.fromJsonl(graphText(status = "retired") + "\n" + extra)
        val ex = ExerciseGen(g, ev, 0).usulTagging("claim:asl")!!
        assertTrue(ExerciseVerifier.INELIGIBLE_MASALA in ExerciseVerifier(g, ev).verify(ex).reasons)
    }

    @Test fun `نقيض السلامة الانتقال إلى مجهول ليس دليلا على الواقعة الحاسمة`() {
        val g = Graph.fromJsonl(safetyGraphText(complete = false))
        val ex = ExerciseGen(g, ev, 0).facts("masala:safe", "hanafi")!!
        assertFalse(ev.evaluate(g, "masala:safe", "hanafi", mapOf("var:a" to false)).known)
        assertFalse(ExerciseVerifier(g, ev).verify(ex).ok)
        assertNull(LabPlanner(g, ev).verified(ExerciseGen(g, ev, 0), ExerciseVerifier(g, ev), Kind.FACTS, "masala:safe", "hanafi"))
        val covered = Graph.fromJsonl(safetyGraphText())
        val valid = ExerciseGen(covered, ev, 0).facts("masala:safe", "hanafi")!!
        assertTrue(ExerciseVerifier(covered, ev).verify(valid).ok)
    }

    @Test fun `نقيض السلامة غياب الدليل أو نوعه الخاطئ يمنع الوسم وترتيب الاستدلال`() {
        val links = """
            {"entity":"Istidlal","id":"istidlal:safe","qawl_id":"q:safe","dalil_id":"dalil:safe","wajh_key":"text:wajh","trust":"R2"}
            {"entity":"Claim","id":"claim:safe","kind":"asl_link","subject_ref":"dalil:safe","statement":"amm","trust":"R2","status":"active"}
        """.trimIndent()
        val good = """{"entity":"Dalil","id":"dalil:safe","kind":"hadith","ref":"synthetic"}"""
        val bad = listOf("", """{"entity":"Variable","id":"dalil:safe","type":"bool"}""",
            """{"entity":"Dalil","id":"dalil:safe","kind":"hadith","ref":"synthetic","status":"retired"}""")
        for (dalil in listOf(good) + bad) {
            val g = Graph.fromJsonl(safetyGraphText() + "\n" + links + "\n" + dalil)
            val gen = ExerciseGen(g, ev, 0)
            val verifier = ExerciseVerifier(g, ev)
            assertEquals("وسم النص: $dalil", dalil == good, verifier.verify(gen.usulTagging("claim:safe")!!).ok)
            assertEquals("ترتيب الاستدلال: $dalil", dalil == good, verifier.verify(gen.istidlalOrder("istidlal:safe")).ok)
        }
    }

    @Test fun `نقيض السلامة نوع الواقعة ومجالها يتحققان قبل الحكم الافتراضي`() {
        val cases = listOf(
            Triple("\"type\":\"bool\"", false, listOf<Any?>("not-a-bool", 1, null)),
            Triple("\"type\":\"enum\",\"values\":[\"on\",\"off\"]", "on", listOf<Any?>("other", 1, null)),
            Triple("\"type\":\"int\"", 1L, listOf<Any?>(0.5, Double.NaN, Double.POSITIVE_INFINITY, "1", null)),
        )
        for ((type, valid, invalid) in cases) {
            val g = Graph.fromJsonl(safetyGraphText().replaceFirst("\"type\":\"bool\"", type)
                .replace("{\"var\":\"var:a\",\"op\":\"eq\",\"value\":false}", "{\"const\":true}"))
            val ex = Exercise(Kind.HUKM_ON_MATN, "simple", "masala:safe", "hanafi", mapOf("var:a" to valid), emptyMap(),
                listOf(Option("WAJIB"), Option("JAIZ")), Answer.Choice(setOf("JAIZ")), skill = SkillId.of(Kind.HUKM_ON_MATN, "masala:safe"))
            assertTrue(ExerciseVerifier(g, ev).verify(ex).ok)
            for (value in invalid) assertFalse("$type، القيمة $value", ExerciseVerifier(g, ev).verify(ex.copy(facts = mapOf("var:a" to value))).ok)
            assertFalse(ExerciseVerifier(g, ev).verify(ex.copy(facts = ex.facts + ("var:missing" to true))).ok)
        }
    }

    @Test fun `نقيض السلامة المهارة المستحقة لا تمنع ملء الجلسة ببقية مهارات المسألة`() {
        val g = Graph.fromJsonl(safetyGraphText())
        val planner = LabPlanner(g, ev)
        val req = LabRequest(plan = Plan.PRO, lens = "expert", size = 5, today = 0)
        val fresh = planner.session(emptyMap(), req, 1)
        assertTrue(fresh.items.size >= 3)
        val skill = SkillId.of(Kind.HUKM_ON_MATN, "masala:safe")
        val states = mapOf(skill to LearnerState(skill, mastery = 0.3, attempts = 2, card = Card(due = 0)))
        val due = planner.session(states, req, 1)
        assertEquals(Origin.DUE, due.items.first().origin)
        assertEquals(skill, due.exercises.first().skill)
        assertEquals(fresh.exercises.map { it.skill }.toSet(), due.exercises.map { it.skill }.toSet())
        assertEquals(due.items.size, due.exercises.map { it.skill }.toSet().size)
    }
    @Test fun `الوقائع المؤثرة ترفض مجالا عدديا أو غير ممثل كاملا`() {
        for (type in listOf("int", "ratio", "set")) {
            val condition = if (type == "set") "\"op\":\"has\",\"value\":\"on\"" else "\"op\":\"lt\",\"value\":2"
            val text = """
                {"entity":"Bab","id":"bab:t"}
                {"entity":"Variable","id":"var:a","type":"bool"}
                {"entity":"Variable","id":"var:r","type":"$type","values":["on","off"]}
                {"entity":"Masala","id":"masala:t","bab_id":"bab:t","variables":["var:a","var:r"]}
                {"entity":"Qawl","id":"q:a","masala_id":"masala:t","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"WAJIB","conditions":{"all":[{"var":"var:a","op":"eq","value":true},{"var":"var:r",$condition}]}}}
                {"entity":"Qawl","id":"q:b","masala_id":"masala:t","madhhab":"hanafi","trust":"R2","ruling":{"hukm":"JAIZ","conditions":{"not":{"all":[{"var":"var:a","op":"eq","value":true},{"var":"var:r",$condition}]}}}}
                {"entity":"DecisionTable","masala_id":"masala:t","source_scope":"hanafi","rows":[{"when":{"all":[{"var":"var:a","op":"eq","value":true},{"var":"var:r",$condition}]},"then":"WAJIB","qawl_id":"q:a"},{"when":{"const":true},"then":"JAIZ","qawl_id":"q:b"}],"default":"UNKNOWN"}
            """.trimIndent()
            val g = Graph.fromJsonl(text)
            val value: Any = if (type == "set") listOf("on") else 0L
            val alternative: Any = if (type == "set") listOf("off") else 2L
            val facts = mapOf("var:a" to true, "var:r" to value)
            assertEquals("WAJIB", ev.evaluate(g, "masala:t", "hanafi", facts).hukm)
            assertEquals("JAIZ", ev.evaluate(g, "masala:t", "hanafi", facts + ("var:r" to alternative)).hukm)
            val forged = Exercise(Kind.FACTS, Kind.FACTS.level, "masala:t", "hanafi", facts, emptyMap(),
                listOf(Option("var:a"), Option("var:r")), Answer.Choice(setOf("var:a")), multi = true,
                skill = SkillId.of(Kind.FACTS, "masala:t"))
            assertTrue(type, ExerciseVerifier.UNSUPPORTED_FACT_DOMAIN in ExerciseVerifier(g, ev).verify(forged).reasons)
            assertNull(LabPlanner(g, ev).verified(ExerciseGen(g, ev, 0), ExerciseVerifier(g, ev), Kind.FACTS, "masala:t", "hanafi"))
            // الحكم على واقعة محددة لا يحتاج ادعاء استقصاء جميع قيم المتغير.
            val hukm = forged.copy(kind = Kind.HUKM_ON_MATN, level = Kind.HUKM_ON_MATN.level,
                options = listOf(Option("WAJIB"), Option("JAIZ")), correct = Answer.Choice(setOf("WAJIB")),
                multi = false, skill = SkillId.of(Kind.HUKM_ON_MATN, "masala:t"))
            assertTrue(ExerciseVerifier(g, ev).verify(hukm).toString(), ExerciseVerifier(g, ev).verify(hukm).ok)
        }
    }

}
