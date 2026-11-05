package app.fiqhlab.engine

import org.junit.Assert.*
import org.junit.Test

/** ترتيب المراجعة بالإتقان الحالي، على مسائل مصطنعة مكتملة بالرتبة الافتراضية R2. */
class DuePriorityTest {
    private val today = 100L
    private val a = "masala:due.a"
    private val b = "masala:due.b"
    private val ev = Evaluators()

    private fun graph(trustA: String = "R2"): Graph {
        val rows = listOf(a, b).mapIndexed { i, m ->
            val trust = if (m == a) trustA else "R2"
            """
                {"entity":"Variable","id":"var:$i","type":"bool","role":"shart","trust":"$trust"}
                {"entity":"Masala","id":"$m","bab_id":"bab:due","variables":["var:$i"]}
                {"entity":"Qawl","id":"q:$i.yes","masala_id":"$m","madhhab":"hanafi","trust":"$trust","ruling":{"hukm":"WAJIB","conditions":{"var":"var:$i","op":"eq","value":true}}}
                {"entity":"Qawl","id":"q:$i.no","masala_id":"$m","madhhab":"hanafi","trust":"$trust","ruling":{"hukm":"JAIZ","conditions":{"var":"var:$i","op":"eq","value":false}}}
                {"entity":"DecisionTable","masala_id":"$m","source_scope":"hanafi","rows":[{"when":{"var":"var:$i","op":"eq","value":true},"then":"WAJIB","qawl_id":"q:$i.yes"},{"when":{"var":"var:$i","op":"eq","value":false},"then":"JAIZ","qawl_id":"q:$i.no"}],"default":"UNKNOWN"}
            """.trimIndent()
        }
        return Graph.fromJsonl("""{"entity":"Bab","id":"bab:due"}""" + "\n" + rows.joinToString("\n"))
    }

    private fun practiced(m: String, count: Int, day: Long): LearnerState {
        var st = LearnerState(SkillId.of(Kind.HUKM_ON_MATN, m))
        repeat(count) { st = LearnerModel.update(st, Grade(true, 1.0, emptyList()), day) }
        return st
    }

    /** أعلى إتقان مخزن هو الأضعف الآن؛ ترتيب الإدخال متعمد حتى لا يخفي العطب. */
    private fun histories(): Map<String, LearnerState> = listOf(practiced(b, 2, 95), practiced(a, 6, 0))
        .associateBy { it.skill }

    private fun oneLeft() = LabRequest(plan = Plan.FREE, lens = "simple", today = today, doneToday = 9, size = 5)

    @Test fun `المستحق يقدم الأضعف الآن لا الأقل إتقانا وقت آخر إجابة`() {
        val states = histories()
        val older = states.getValue(SkillId.of(Kind.HUKM_ON_MATN, a))
        val recent = states.getValue(SkillId.of(Kind.HUKM_ON_MATN, b))
        assertEquals(0.882351, older.mastery, 1e-12)
        assertEquals(0.51, recent.mastery, 1e-12)
        assertEquals(4L, older.card.due)
        assertEquals(99L, recent.card.due)
        assertEquals(0.3262394180400816, LearnerMap.current(older, today), 1e-12)
        assertEquals(0.4446149923483151, LearnerMap.current(recent, today), 1e-12)
        for (input in listOf(states.values.toList(), states.values.reversed())) {
            assertEquals(listOf(older, recent), LearnerModel.due(input, today))
        }
    }

    @Test fun `مسار الخريطة وحده المحدود يطابقان الإتقان المعروض الآن`() {
        val g = graph()
        val catalog = LabPlanner(g, ev).catalog(lens = "simple")
        for (m in listOf(a, b)) assertEquals(setOf(SkillId.of(Kind.HUKM_ON_MATN, m)), catalog[m])
        val states = histories()
        val expected = listOf(a, b).map { PathStep(SkillId.of(Kind.HUKM_ON_MATN, it), it, Origin.DUE) }
        val map = LearnerMap.build(g, states, today, catalog)
        val views = map.babs.single().masail.associateBy { it.id }
        assertTrue(views.getValue(a).mastery < views.getValue(b).mastery)
        assertTrue(views.values.all { it.status == MapStatus.DUE })
        assertEquals(expected, map.path)
        assertEquals(expected.take(1), LearnerMap.build(g, states, today, catalog, pathLimit = 1).path)
    }

    @Test fun `آخر سؤال مجاني يراجع الأضعف الآن بين مسألتين مؤهلتين`() {
        val g = graph()
        val planner = LabPlanner(g, ev)
        val verifier = ExerciseVerifier(g, ev)
        val catalog = planner.catalog(lens = "simple")
        assertTrue(listOf(a, b).all { catalog[it] == setOf(SkillId.of(Kind.HUKM_ON_MATN, it)) })
        repeat(10) { seed ->
            val item = planner.session(histories(), oneLeft(), seed).items.single()
            assertTrue(verifier.verify(item.exercise).toString(), verifier.verify(item.exercise).ok)
            assertEquals(Origin.DUE, item.origin)
            assertEquals(a, item.exercise.masalaId)
            assertEquals(SkillId.of(Kind.HUKM_ON_MATN, a), item.exercise.skill)
        }
    }

    @Test fun `نفاد الحصة لا يجيز سؤالا مستحقا ولا طلب التركيز`() {
        val planner = LabPlanner(graph(), ev)
        val req = oneLeft().copy(doneToday = 10)
        assertTrue(planner.session(histories(), req, 0).items.isEmpty())
        assertTrue(planner.session(histories(), req.copy(masalaId = a), 0).items.isEmpty())
    }

    @Test fun `التركيز والتدريب على الخطأ يحتفظان بأولويتهما على المستحق`() {
        val g = graph()
        val planner = LabPlanner(g, ev)
        val skillB = SkillId.of(Kind.HUKM_ON_MATN, b)
        val states = histories().mapValues { (skill, st) ->
            if (skill == skillB) st.copy(errors = mapOf(Grader.WRONG_HUKM to 3)) else st
        }
        val focus = planner.session(states, oneLeft().copy(masalaId = b), 0).items.single()
        assertEquals(Origin.FOCUS, focus.origin)
        assertEquals(b, focus.exercise.masalaId)
        val weak = planner.session(states, oneLeft().copy(plan = Plan.PRO, targeted = true, size = 1), 0).items.single()
        assertEquals(Origin.WEAK, weak.origin)
        assertEquals(b, weak.exercise.masalaId)
        assertTrue(listOf(focus, weak).all { ExerciseVerifier(g, ev).verify(it.exercise).ok })
    }

    @Test fun `الأولوية الجديدة لا تفتح R1 ولا تضيع السؤال المؤهل`() {
        val g = graph(trustA = "R1")
        val planner = LabPlanner(g, ev)
        val states = histories()
        val catalog = planner.catalog(lens = "simple")
        assertTrue(catalog.getValue(a).isEmpty())
        assertEquals(setOf(SkillId.of(Kind.HUKM_ON_MATN, b)), catalog[b])
        val rejected = ExerciseGen(g, ev, 0).hukmOnMatn(a, "hanafi")!!
        assertTrue(ExerciseVerifier.LOW_TRUST in ExerciseVerifier(g, ev).verify(rejected).reasons)
        repeat(10) { seed ->
            val session = planner.session(states, oneLeft(), seed)
            val item = session.items.single()
            assertEquals(Origin.DUE, item.origin)
            assertEquals(b, item.exercise.masalaId)
            assertTrue(ExerciseVerifier(g, ev).verify(item.exercise).ok)
            assertTrue(ExerciseVerifier.LOW_TRUST in session.rejected)
        }
        assertEquals(listOf(b), LearnerMap.build(g, states, today, catalog).path.map { it.masalaId })
    }

    @Test fun `تعادل الإتقان يقدم تاريخ الاستحقاق ثم يحفظ ترتيب الإدخال`() {
        val first = LearnerState("first", 0.6, Card(stability = 4.0, due = 10, lastReview = 0), attempts = 2)
        val second = first.copy(skill = "second")
        val earlier = first.copy(skill = "earlier", card = first.card.copy(due = 9))
        val future = first.copy(skill = "future", mastery = 0.0, card = first.card.copy(due = 11))
        assertEquals(listOf(earlier, second, first), LearnerModel.due(listOf(second, future, first, earlier), 10))
        assertEquals(listOf(earlier, first, second), LearnerModel.due(listOf(first, earlier, second, future), 10))
        assertTrue(LearnerModel.due(emptyList(), 10).isEmpty())
    }

    @Test fun `تعادل الإتقان الحالي بعد القص يحسم بالتاريخ لا بالقيمة المخزنة`() {
        val earlier = LearnerState("earlier", 2.0, Card(due = 9), attempts = 1)
        val later = LearnerState("later", 1.0, Card(due = 10), attempts = 1)
        assertEquals(1.0, LearnerMap.current(earlier, 10), 0.0)
        assertEquals(listOf(earlier, later), LearnerModel.due(listOf(later, earlier), 10))
    }

    @Test fun `غياب آخر مراجعة أو وقوعها في المستقبل لا يضيف اضمحلالا`() {
        val base = LearnerState("base", 0.75, Card(stability = 1.0, due = 100), attempts = 2)
        for (last in listOf(null, today, today + 1, Long.MAX_VALUE)) {
            assertEquals(0.75, LearnerMap.current(base.copy(card = base.card.copy(lastReview = last)), today), 0.0)
        }
        val unknown = base.copy(skill = "unknown")
        val future = base.copy(skill = "future", card = base.card.copy(lastReview = today + 1))
        assertEquals(listOf(future, unknown), LearnerModel.due(listOf(future, unknown), today))
    }

    @Test fun `القيم غير الصالحة تتبع عقد الإتقان الحالي دون تعديل المدخل`() {
        val base = LearnerState("base", 0.75, Card(stability = 1.0, due = 0, lastReview = 0), attempts = 2)
        for (s in listOf(0.0, -1.0, Double.NaN, Double.POSITIVE_INFINITY, Double.NEGATIVE_INFINITY)) {
            assertEquals(0.75, LearnerMap.current(base.copy(card = base.card.copy(stability = s)), today), 0.0)
        }
        for (m in listOf(Double.NaN, Double.POSITIVE_INFINITY, Double.NEGATIVE_INFINITY, -1.0)) {
            assertEquals(0.0, LearnerMap.current(base.copy(mastery = m), today), 0.0)
        }
        for (attempts in listOf(0, -1, Int.MIN_VALUE)) {
            assertEquals(0.0, LearnerMap.current(base.copy(attempts = attempts), today), 0.0)
        }
        assertEquals(1.0, LearnerMap.current(base.copy(mastery = 2.0), 0), 0.0)
        val invalid = base.copy(skill = "invalid", mastery = Double.NaN)
        val unattempted = base.copy(skill = "unattempted", attempts = 0)
        assertEquals(listOf(invalid, unattempted, base), LearnerModel.due(listOf(base, invalid, unattempted), today))
    }

    @Test fun `حدود Long تحفظ اضمحلال اليوم الواحد وترتيب الاستحقاق بلا فيض`() {
        for (last in listOf(Long.MIN_VALUE, Long.MAX_VALUE - 1)) {
            val st = LearnerState("edge", 0.8, Card(stability = 1.0, due = last, lastReview = last), attempts = 2)
            assertEquals(0.72, LearnerMap.current(st, last + 1), 1e-12)
            val fresh = st.copy(skill = "fresh", mastery = 0.75, card = st.card.copy(lastReview = last + 1))
            assertEquals(listOf(st, fresh), LearnerModel.due(listOf(fresh, st), last + 1))
        }
        val ancient = LearnerState("ancient", 0.95,
            Card(stability = 1.0, due = Long.MIN_VALUE, lastReview = Long.MIN_VALUE), attempts = 2)
        val recent = ancient.copy(skill = "recent", mastery = 0.8,
            card = ancient.card.copy(due = Long.MAX_VALUE, lastReview = Long.MAX_VALUE - 1))
        val decayed = LearnerMap.current(ancient, Long.MAX_VALUE)
        assertTrue(decayed.isFinite() && decayed > 0.0 && decayed < 1e-8)
        assertEquals(listOf(ancient, recent), LearnerModel.due(listOf(recent, ancient), Long.MAX_VALUE))
        assertEquals(listOf(ancient), LearnerModel.due(listOf(recent, ancient), Long.MIN_VALUE))
        assertEquals(0.8, LearnerMap.current(recent, Long.MIN_VALUE), 0.0)
    }

    @Test fun `القراءة والترتيب والخريطة والجلسة لا تغير الحالات أو البطاقات أو النسخة`() {
        val states = histories().mapValues { (_, st) -> st.copy(errors = linkedMapOf(Grader.WRONG_HUKM to 2)) }
        val snapshots = states.mapValues { (_, st) -> st.copy(card = st.card.copy(), errors = st.errors.toMap()) }
        val saved = LearnerCodec.encode(states)
        val g = graph()
        val planner = LabPlanner(g, ev)
        repeat(3) { seed ->
            states.values.forEach { LearnerMap.current(it, today) }
            LearnerModel.due(states.values, today).forEach { st ->
                assertSame(states[st.skill], st)
                assertSame(states[st.skill]!!.card, st.card)
            }
            LearnerMap.build(g, states, today, planner.catalog(lens = "simple"))
            planner.session(states, oneLeft(), seed)
            assertEquals(snapshots, states)
            assertEquals(saved, LearnerCodec.encode(states))
            assertEquals(states, LearnerCodec.decode(saved))
        }
    }

    @Test fun `المحاولة الصفرية تبقى مستبعدة من مسار المستحق والجلسة`() {
        val g = graph()
        val planner = LabPlanner(g, ev)
        val states = histories().mapValues { (_, st) -> if (st.skill.endsWith("@$a")) st.copy(attempts = 0) else st }
        val map = LearnerMap.build(g, states, today, planner.catalog(lens = "simple"))
        assertEquals(listOf(b), map.path.filter { it.origin == Origin.DUE }.map { it.masalaId })
        val item = planner.session(states, oneLeft(), 0).items.single()
        assertEquals(Origin.DUE, item.origin)
        assertEquals(b, item.exercise.masalaId)
    }
}
