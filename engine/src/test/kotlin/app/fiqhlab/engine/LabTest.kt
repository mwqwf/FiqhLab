package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * المختبر المدقَّق وخريطة المتعلم (M6.3/M6.4) على حزمتين مختلفتي الطبيعة (INV-05):
 * الشاهدة (سجود السهو) وعيّنة M1 (مواريث ومعاملات)، ثم شاهد بحافة مشابهة مصطنعة للمسار.
 *
 * ⛔ المثبّتات كلّها R0 (لا دعاوى مشحونة)، فتُشغَّل الاختبارات بـ`minTrust = 0` صراحةً — وأوّل
 * اختبارٍ يثبت أن الرتبة الافتراضية (R2) ترفضها كلّها: عتبةُ التدريب لا تنزل بصمت.
 */
class LabTest {
    // نسخ اختبارية في الذاكرة فقط: مسودات المثبّتات لا تصبح محتوى تدريب مشحوناً.
    private fun fixtureText(name: String, consistentRows: Boolean = true): String {
        val entities = File("../qa/fixtures/$name/corpus.jsonl").readLines()
        .filter { it.isNotBlank() }.map { line ->
            @Suppress("UNCHECKED_CAST")
            val entity = Json.parse(line) as Entity
            if (entity["entity"] == "Masala") entity + ("status" to "active") else entity
        }.toMutableList()
        if (!consistentRows) return entities.joinToString("\n", transform = Json::write)
        val qawls = entities.filter { it["entity"] == "Qawl" }.associateBy { it.str("id") }
        val synthetic = mutableListOf<Entity>()
        val adjusted = entities.map { entity ->
            if (entity["entity"] != "DecisionTable") return@map entity
            @Suppress("UNCHECKED_CAST")
            val rows = entity["rows"] as List<Entity>
            entity + ("rows" to rows.mapIndexed { index, row ->
                val q = qawls.getValue(row.str("qawl_id"))
                val ruling = q["ruling"] as Map<*, *>
                if (ruling["hukm"] == row["then"] && ruling["conditions"] == row["when"]) row else {
                    // المثبّت القديم يربط حكم النفي بقول الإثبات نفسه. شاهد اصطناعي مستقل
                    // لاختبار التخطيط وحده؛ الأصل يبقى كما هو ويختبر رفضه أدناه.
                    val id = q.str("id") + ":synthetic-row-$index"
                    synthetic += q + mapOf("id" to id, "ruling" to mapOf("hukm" to row["then"], "conditions" to row["when"]))
                    row + ("qawl_id" to id)
                }
            })
        }
        return (adjusted + synthetic).joinToString("\n", transform = Json::write)
    }
    private fun graph(name: String) = Graph.fromJsonl(fixtureText(name))
    private val witness = graph("witness_sahw")
    private val m1 = graph("m1_generality")
    private val dev = Graph.fromJsonl(fixtureText("witness_sahw") + "\n" +
        """{"entity":"Edge","from":"masala:sahw.left_wajib","to":"masala:sahw.long_gap","type":"similar_to","origin":"computed","why":"shared_condition"}""")
    private val ev = Evaluators()
    private val fixtureTrust = 0

    @Test fun `المثبت القديم لا يمنح حكم النفي شاهد الإثبات`() {
        val g = Graph.fromJsonl(fixtureText("witness_sahw", consistentRows = false))
        val m = "masala:sahw.left_wajib"
        val facts = mapOf("var:in_prayer" to true, "var:forgot" to true, "var:left_wajib" to false)
        val ex = Exercise(Kind.HUKM_ON_MATN, "simple", m, "hanafi", facts, emptyMap(),
            listOf(Option("MUNTAFI"), Option("WAJIB")), Answer.Choice(setOf("MUNTAFI")),
            skill = SkillId.of(Kind.HUKM_ON_MATN, m))
        assertEquals("MUNTAFI", ev.evaluate(g, m, "hanafi", facts).hukm)
        assertTrue(ExerciseVerifier.VERDICT_MISMATCH in ExerciseVerifier(g, ev, fixtureTrust).verify(ex).reasons)
    }

    /** كل تمرينٍ يولّده المولّد لكل الأنواع على الحزمة، ببذورٍ عدّة. */
    private fun generated(g: Graph, seeds: IntRange = 0..20): List<Exercise> {
        val planner = LabPlanner(g, ev)
        val all = Kind.entries.filter { it != Kind.STEPWISE }
        val verifier = ExerciseVerifier(g, ev, fixtureTrust)
        return seeds.flatMap { seed ->
            val gen = ExerciseGen(g, ev, seed)
            g.of("Masala").flatMap { m -> all.mapNotNull { k -> planner.verified(gen, verifier, k, m.str("id"), null) } }
        }
    }

    @Test fun `الرتبة الافتراضية R2 ترفض كل تمرين على مثبّتات R0`() {
        val gen = ExerciseGen(witness, ev, 1)
        val ex = gen.hukmOnMatn("masala:sahw.left_wajib", "shafii")!!
        val v = ExerciseVerifier(witness, ev).verify(ex)
        assertFalse(v.ok)
        assertEquals(listOf(ExerciseVerifier.LOW_TRUST), v.reasons)
        assertTrue(ExerciseVerifier(witness, ev, fixtureTrust).verify(ex).ok)
    }

    @Test fun `رتبة الكيان من حقله أو من أدنى دعاواه والصمت R0`() {
        val g = Graph.fromJsonl(
            """
            {"entity":"Claim","id":"c:a","trust":"R3"}
            {"entity":"Claim","id":"c:b","trust":"R2"}
            {"entity":"Sabab","id":"s:1","claims":["c:a","c:b"]}
            {"entity":"Sabab","id":"s:2","claims":[]}
            {"entity":"Sabab","id":"s:3","claims":["c:a","c:missing"]}
            """.trimIndent(),
        )
        assertEquals(2, Trust.of(g, g["s:1"]))
        assertEquals(0, Trust.of(g, g["s:2"]))
        assertEquals(0, Trust.of(g, g["s:3"]))
        assertEquals(3, Trust.of(g, g["c:a"]))
        assertEquals(0, Trust.of(g, null))
    }

    @Test fun `كل الأنواع العشرة تولّد تمريناً مدقّقاً على الحزمتين`() {
        val w = generated(witness).map { it.kind }.toSet()
        assertEquals(Kind.entries.toSet() - Kind.STEPWISE, w)
        val m = generated(m1).map { it.kind }.toSet()
        assertTrue("عيّنة M1: $m", m.containsAll(setOf(Kind.HUKM_ON_MATN, Kind.FACTS, Kind.ATTRIBUTION, Kind.WHAT_IF)))
    }

    /**
     * ⛔ **لا مزوَّر يمرّ:** كل تمرينٍ مدقَّق يُفسَد مفتاحه بكل مشتِّت، وبحذف المفتاح من الخيارات،
     * وبتكرار خيار — فيُرفض كلُّ مزوَّر. النسبة المطلوبة 100٪ لا أقل.
     */
    @Test fun `كل مفتاح مزوّر يرفضه المدقّق`() {
        for (g in listOf(witness, m1)) {
            val verifier = ExerciseVerifier(g, ev, fixtureTrust)
            var forged = 0
            val passed = mutableListOf<String>()
            for (ex in generated(g, 0..5)) {
                assertTrue(verifier.verify(ex).ok)
                val forgeries = buildList {
                    when (val c = ex.correct) {
                        is Answer.Choice -> {
                            for (o in ex.options.map { it.ref }.filter { it !in c.refs }) {
                                add(ex.copy(correct = Answer.Choice(if (ex.multi) c.refs + o else setOf(o))))
                            }
                            if (ex.multi && c.refs.size > 1) add(ex.copy(correct = Answer.Choice(c.refs - c.refs.first())))
                            add(ex.copy(options = ex.options.filter { it.ref !in c.refs }))
                        }
                        is Answer.Order -> add(ex.copy(correct = Answer.Order(c.refs.reversed())))
                        is Answer.Steps -> {}
                    }
                    add(ex.copy(options = ex.options + ex.options.first()))
                }
                for (f in forgeries) {
                    forged++
                    if (verifier.verify(f).ok) passed += "${f.kind} ${f.masalaId} ${f.correct}"
                }
            }
            assertTrue("لم يُزوَّر شيء", forged > 20)
            assertEquals("مزوّرات مرّت:\n" + passed.joinToString("\n"), 0, passed.size)
        }
    }

    @Test fun `ماذا لو بمفتاح الحكم القديم يرفض`() {
        val gen = ExerciseGen(m1, ev, 3)
        val m = "masala:usury.beyond"
        val ex = gen.whatIf(m, m1.tables(m).first().scope)!!
        val before = ev.evaluate(m1, m, ex.scope!!, ex.facts).hukm
        val forged = ex.copy(correct = Answer.Choice(setOf(before)))
        assertTrue(ExerciseVerifier.KEY_MISMATCH in ExerciseVerifier(m1, ev, fixtureTrust).verify(forged).reasons)
    }

    @Test fun `واقعة مخفية تجعل سؤال الحكم مرفوضاً`() {
        val gen = ExerciseGen(witness, ev, 2)
        val ex = gen.hukmOnMatn("masala:sahw.left_wajib", "shafii")!!
        val hidden = ex.copy(facts = ex.facts - ex.facts.keys.first())
        assertFalse(ExerciseVerifier(witness, ev, fixtureTrust).verify(hidden).ok)
    }

    @Test fun `مذهب بقولين مختلفين ينسب إلى معرف القول ولا يدمج في خيار المذهب`() {
        val g = Graph.fromJsonl(
            """
            {"entity":"Bab","id":"bab:x"}
            {"entity":"Variable","id":"var:a","type":"bool"}
            {"entity":"Masala","id":"masala:x","bab_id":"bab:x","variables":["var:a"]}
            {"entity":"Qawl","id":"q:1","masala_id":"masala:x","madhhab":"hanafi","ruling":{"hukm":"WAJIB"},"trust":"R2"}
            {"entity":"Qawl","id":"q:2","masala_id":"masala:x","madhhab":"hanafi","ruling":{"hukm":"JAIZ"},"trust":"R2"}
            {"entity":"Qawl","id":"q:3","masala_id":"masala:x","madhhab":"shafii","ruling":{"hukm":"JAIZ"},"trust":"R2"}
            """.trimIndent(),
        )
        val ex = ExerciseGen(g, ev, 0).attribution("masala:x")!!
        assertTrue(ExerciseVerifier(g, ev).verify(ex).ok)
        assertTrue(ex.options.map { it.ref }.containsAll(listOf("q:1", "q:2")))
        val collapsed = ex.copy(options = listOf(Option("hanafi"), Option("shafii")))
        assertFalse(ExerciseVerifier(g, ev).verify(collapsed).ok)
    }

    // ── الخطّاط ──

    private fun req(vararg pairs: Pair<String, Any?>): LabRequest {
        var r = LabRequest(plan = Plan.PRO, lens = "expert", minTrust = fixtureTrust, today = 100)
        for ((k, v) in pairs) r = when (k) {
            "plan" -> r.copy(plan = v as Plan)
            "lens" -> r.copy(lens = v as String)
            "done" -> r.copy(doneToday = v as Int)
            "targeted" -> r.copy(targeted = v as Boolean)
            "masala" -> r.copy(masalaId = v as String)
            "size" -> r.copy(size = v as Int)
            else -> error(k)
        }
        return r
    }

    @Test fun `الجلسة حتمية بالبذرة وكل عناصرها مدقّقة`() {
        val p = LabPlanner(witness, ev)
        val a = p.session(emptyMap(), req(), 42)
        assertEquals(a, p.session(emptyMap(), req(), 42))
        assertEquals(5, a.items.size)
        val v = ExerciseVerifier(witness, ev, fixtureTrust)
        a.exercises.forEach { assertTrue(v.verify(it).ok) }
        assertEquals(a.items.size, a.exercises.map { it.skill }.toSet().size)
        assertTrue(a.items.all { it.origin == Origin.NEW })
    }

    @Test fun `حصة المجاني تقصّ الجلسة وتحجب الأنواع المتقدمة`() {
        val p = LabPlanner(witness, ev)
        val free = p.session(emptyMap(), req("plan" to Plan.FREE, "done" to 8), 1)
        assertEquals(2, free.items.size)
        assertTrue(free.exercises.all { Capabilities.exerciseAllowed(Plan.FREE, it.kind, 0) })
        assertEquals(0, p.session(emptyMap(), req("plan" to Plan.FREE, "done" to 10), 1).items.size)
    }

    @Test fun `العدسة الميسرة لا تعرض إلا أنواعها`() {
        val s = LabPlanner(witness, ev).session(emptyMap(), req("lens" to "simple"), 5)
        assertTrue(s.items.isNotEmpty())
        assertTrue(s.exercises.all { it.kind.level == "simple" })
    }

    @Test fun `تمرن على خطئك يبدأ بالمهارة الأضعف في Pro ويتجاهل في المجاني`() {
        val skill = SkillId.of(Kind.HUKM_ON_MATN, "masala:sahw.long_gap")
        val states = mapOf(skill to LearnerState(skill, mastery = 0.1, card = Card(due = 999), errors = mapOf(Grader.WRONG_HUKM to 4), attempts = 4))
        val p = LabPlanner(witness, ev)
        val pro = p.session(states, req("targeted" to true), 3)
        assertEquals(LabItem(pro.items.first().exercise, Origin.WEAK), pro.items.first())
        assertEquals(skill, pro.items.first().exercise.skill)
        val free = p.session(states, req("targeted" to true, "plan" to Plan.FREE), 3)
        assertTrue(free.items.none { it.origin == Origin.WEAK })
    }

    @Test fun `المستحق اليوم بجدولة FSRS يسبق الجديد`() {
        val skill = SkillId.of(Kind.FACTS, "masala:sahw.left_wajib")
        val states = mapOf(skill to LearnerState(skill, mastery = 0.6, card = Card(stability = 3.0, difficulty = 5.0, due = 90, lastReview = 87, reps = 2), attempts = 2))
        val s = LabPlanner(witness, ev).session(states, req(), 9)
        assertEquals(Origin.DUE, s.items.first().origin)
        assertEquals(skill, s.items.first().exercise.skill)
    }

    @Test fun `جلسة مسألة بعينها لا تخرج عنها`() {
        val m = "masala:sahw.left_wajib"
        val s = LabPlanner(witness, ev).session(emptyMap(), req("masala" to m, "size" to 20), 4)
        assertTrue(s.items.size >= 3)
        assertTrue(s.items.all { it.origin == Origin.FOCUS })
        assertTrue(s.exercises.all { it.masalaId == m || it.masalaId == null })
    }

    @Test fun `معرف المهارة يفك ويركب بلا فقد`() {
        for (k in Kind.entries) {
            assertEquals(k to "masala:a.b", SkillId.parse(SkillId.of(k, "masala:a.b")))
            assertEquals(k to null, SkillId.parse(SkillId.of(k, null)))
        }
        assertEquals(null, SkillId.parse("skill:faraid.awl"))
    }

    // ── الخريطة ──

    private fun catalog(g: Graph) = LabPlanner(g, ev).catalog(fixtureTrust)

    @Test fun `خريطة بلا محاولات كلها جديدة`() {
        val map = LearnerMap.build(witness, emptyMap(), 100, catalog(witness))
        assertEquals(0.0, map.overall, 0.0)
        assertTrue(map.babs.flatMap { it.masail }.all { it.status == MapStatus.NEW })
        assertEquals("simple", map.suggestedLens)
        assertTrue(map.path.isNotEmpty())
        assertTrue(map.path.all { it.origin == Origin.NEW })
    }

    @Test fun `إصابة واحدة لا تجعل المسألة متقنة والإتقان يتضاءل بالنسيان`() {
        val cat = catalog(witness)
        val m = cat.entries.first { it.value.size >= 3 }.key
        val skill = cat.getValue(m).first()
        val st = LearnerModel.update(LearnerState(skill), Grade(true, 1.0, emptyList()), 100)
        val map = LearnerMap.build(witness, mapOf(skill to st), 100, cat)
        val view = map.babs.flatMap { it.masail }.first { it.id == m }
        assertEquals(MapStatus.LEARNING, view.status)
        assertEquals(1, view.seen)
        assertEquals(st.mastery / cat.getValue(m).size, view.mastery, 1e-9)
        assertTrue(LearnerMap.current(st, 400) < LearnerMap.current(st, 101))
        assertEquals(Origin.CONTINUE, map.path.first().origin)
        assertEquals(m, map.path.first().masalaId)
    }

    @Test fun `الإتقان يحتاج مراجعتين والمستحق يظهر في المسار أولاً`() {
        val skill = catalog(witness).values.first { it.isNotEmpty() }.first()
        var st = LearnerState(skill)
        val ok = Grade(true, 1.0, emptyList())
        st = LearnerModel.update(st, ok, 0)
        repeat(6) { st = LearnerModel.update(st, ok, st.card.due) }
        assertEquals(MapStatus.MASTERED, LearnerMap.status(st, st.card.lastReview!!))
        assertEquals(MapStatus.DUE, LearnerMap.status(st, st.card.due))
        val map = LearnerMap.build(witness, mapOf(skill to st), st.card.due, catalog(witness))
        assertEquals(PathStep(skill, SkillId.parse(skill)!!.second, Origin.DUE), map.path.first())
    }

    @Test fun `مهارة لمسألة غائبة يتيمة لا تنسب ومهارات الحزمة تدخل بابها`() {
        val ghost = SkillId.of(Kind.HUKM_ON_MATN, "masala:not.here")
        val pack = "skill:pack.x"
        val babId = witness.of("Bab").first().str("id")
        val states = mapOf(ghost to LearnerState(ghost, mastery = 1.0, attempts = 3),
            pack to LearnerState(pack, mastery = 0.9, attempts = 2))
        val map = LearnerMap.build(witness, states, 0, catalog(witness), packSkills = mapOf(babId to listOf(pack)))
        assertEquals(1, map.orphans)
        val bab = map.babs.first { it.id == babId }
        assertEquals(listOf(pack), bab.packSkills.map { it.skill })
        assertTrue(bab.masail.none { m -> m.skills.any { it.skill == ghost } })
    }

    @Test fun `العدسة المقترحة ترتقي بعد إتقان ثلاث مهارات ميسرة`() {
        val simple = catalog(witness).values.flatten().filter { SkillId.parse(it)!!.first.level == "simple" }.take(3)
        assertEquals(3, simple.size)
        val states = simple.associateWith { LearnerState(it, mastery = 0.9, card = Card(stability = 30.0, due = 50, lastReview = 10, reps = 3), attempts = 3) }
        assertEquals("student", LearnerMap.build(witness, states, 10, catalog(witness)).suggestedLens)
    }

    @Test fun `المسار يقدّم المسائل المشابهة لما بدأه`() {
        val cat = catalog(dev)
        val edge = dev.of("Edge").first { it.str("type") == "similar_to" && it.strOrNull("why") != null &&
            cat[it.str("from")].orEmpty().isNotEmpty() && cat[it.str("to")].orEmpty().isNotEmpty() }
        val skill = cat.getValue(edge.str("from")).first()
        val st = LearnerModel.update(LearnerState(skill), Grade(false, 0.0, emptyList()), 5)
        val map = LearnerMap.build(dev, mapOf(skill to st), 5, cat, pathLimit = 100)
        val firstNew = map.path.first { it.origin == Origin.NEW }.masalaId!!
        val bridged = dev.similarTo(edge.str("from")).map { it.str("to") }
        assertTrue("$firstNew ∉ $bridged", firstNew in bridged)
    }

    @Test fun `الخطاط والخريطة يعملان على الشاهد الموسع كله`() {
        val p = LabPlanner(dev, ev)
        val s = p.session(emptyMap(), req("size" to 40), 11)
        assertNotNull(s)
        assertTrue("حزمة التطوير أنتجت ${s.items.size}", s.items.size > dev.of("Masala").size)
        assertTrue("أنواع: ${s.exercises.map { it.kind }.toSet()}", s.exercises.map { it.kind }.toSet().size >= 3)
        // وبرتبة التدريب الافتراضية لا يُعرض من حزمة R0 شيءٌ، ويُعدّ سببُ الرفض ولا يُخفى
        val strict = p.session(emptyMap(), LabRequest(plan = Plan.PRO, lens = "expert", size = 40), 11)
        assertEquals(0, strict.items.size)
        assertTrue(strict.rejected.keys.toString(), ExerciseVerifier.LOW_TRUST in strict.rejected)
        val v = ExerciseVerifier(dev, ev, fixtureTrust)
        assertTrue(s.exercises.all { v.verify(it).ok })
    }
}

