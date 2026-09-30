package app.fiqhlab.packs.faraid

import app.fiqhlab.engine.Verdict
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.random.Random

/**
 * حرّاس على **كل** مسألة لا على أمثلة محفوظة: تركاتٌ عشوائية حتمية بالبذرة، ويُشترط في كل
 * مسألة حُلّت ألّا يضيع سهمٌ ولا يُخترع، وألّا يأخذ محجوبٌ شيئاً، وألّا يُقرَّب حين لا يُدعم.
 */
class FaraidInvariantsTest {

    private fun estates(seed: Int, n: Int): Sequence<Estate> = sequence {
        val rnd = Random(seed)
        // ⛔ الحملُ والمفقودُ والخنثى **يمنعون القسمةَ ولا يدخلونها** (M5.1)، فتركةٌ فيها أحدُهم
        //    تخرج `Unsupported` دائماً فلا تُقاس بها خاصّيّةُ قسمة. وإخراجُهم من المولّد يُبقي
        //    الحارسَ على تغطيته؛ ⭐ **وقد كشف الحارسُ نفسُه أنه صار أقلَّ تغطيةً حين أُضيفوا**
        //    («لم تُقارن إلا 86 حالة») — وهو عينُ ما وُضع له شرطُ العدد الأدنى.
        val heirs = Heir.entries.filter { it !in listOf(Heir.HAML, Heir.MAFQUD, Heir.KHUNTHA) }
        repeat(n) {
            val k = rnd.nextInt(1, 5)
            val e = List(k) { heirs[rnd.nextInt(heirs.size)] }.associateWith { rnd.nextInt(1, 4) }
                .toMutableMap()
            if (Heir.HUSBAND in e && Heir.WIFE in e) e.remove(if (rnd.nextBoolean()) Heir.HUSBAND else Heir.WIFE)
            heirs.filter { it != Heir.WIFE }.forEach { h -> if (e[h] != null && h.single()) e[h] = 1 }
            yield(e)
        }
    }

    /** مَن لا يتعدّد في الواقع (‏كالأب والأم)، فلا تُولَّد له تركة محالة. */
    private fun Heir.single() = this in listOf(
        Heir.HUSBAND, Heir.FATHER, Heir.MOTHER, Heir.GRANDFATHER, Heir.GRANDMOTHER_MAT, Heir.GRANDMOTHER_PAT,
        Heir.MAT_GRANDFATHER,
    )

    @Test fun `لا سهم يضيع ولا يُخترع في ألف مسألة`() {
        var solved = 0
        for (e in estates(seed = 7, n = 1000)) {
            val s = Faraid.solve(e)
            if (!s.solved) continue
            solved++
            assertEquals("مجموع السهام ≠ المصحّ في $e", s.corrected, s.total())
            assertTrue("مصحّ غير موجب في $e", s.corrected > 0)
            assertTrue("سهم سالب في $e", s.sharesPerHead.values.all { it > 0 })
            // المصحّ مضاعفٌ للأصل أو لما عالت إليه، لا رقمٌ من فراغ
            val pot = if (s.awl > 0) s.awl else s.base
            assertEquals(0, s.corrected % pot)
        }
        assertTrue("عيّنة الحلّ صغيرة: $solved", solved > 500)
    }

    @Test fun `بكل مذهب لا سهم يضيع ولا محجوب يأخذ ولا خلاف بلا رمز`() {
        for (m in Madhhab.entries) for (e in estates(seed = 23, n = 1000)) {
            val bare = Faraid.solve(e)
            val s = Faraid.solve(e, m)
            if (!s.solved) continue
            assertEquals("$m: مجموع السهام ≠ المصحّ في $e", s.corrected, s.total())
            assertEquals(0, s.corrected % (if (s.awl > 0) s.awl else s.base))
            for (h in s.blocked) assertEquals("$m: محجوب أخذ: ${h.heir} في $e", 0L, s.sharesPerHead[h.heir] ?: 0)
            // ومَن لا يورّثه المذهبُ أصلاً (ذوو الأرحام عند مالك والشافعي، D-117) مسمّىً في `excluded`
            for (h in e.keys) assertTrue("$m: $h لا وارث ولا ساقط في $e",
                (s.sharesPerHead[h] ?: 0) > 0 || s.blocked.any { it.heir == h } || h in s.exhausted || h in s.excluded)
            // المذهب لا يغيّر مسألةً متّفقاً عليها، ولا يحسم خلافاً إلا مسمّى برمزه
            if (bare.solved) {
                assertEquals("$m غيّر مسألة إجماع: $e", bare.sharesPerHead, s.sharesPerHead)
                assertTrue(s.khilaf.isEmpty())
            } else if (bare.unsupported != Unsupported.RADD_ALA_ZAWJ && bare.unsupported != Unsupported.DHAWU_AL_ARHAM) {
                assertTrue("$m حسم خلافاً بلا رمز: $e", s.khilaf.isNotEmpty())
            }
        }
    }

    /**
     * خصائصُ الباب التي لا تتخلّف مهما كانت التركة — تكشف أخطاءً عامّة لا تكشفها الأمثلة المحفوظة:
     * لا وارثٌ يتجاوز سقفَ فرضه، ولا الزوجية تزيد على النصف، ولا الأم على الثلث إلا بردٍّ،
     * ولا يُعطى أحدٌ أكثر من التركة، ولا يزيد نصيبُ وارثٍ بزيادة مزاحمٍ له في جهته.
     */
    @Test fun `خصائص لا تتخلّف في ألفي مسألة`() {
        var checked = 0
        for (m in listOf(null, Madhhab.HANAFI, Madhhab.MALIKI, Madhhab.SHAFII, Madhhab.HANBALI)) {
            for (e in estates(seed = 31, n = 400)) {
                val s = Faraid.solve(e, m)
                if (!s.solved) continue
                checked++
                val c = s.corrected
                fun share(h: Heir) = Fraction((s.sharesPerHead[h] ?: 0) * (e[h] ?: 0), c)
                for (h in e.keys) {
                    assertTrue("$h أخذ أكثر من التركة في $e", share(h) <= Fraction.ONE)
                }
                // الزوجية: لا تتجاوز النصف للزوج ولا الربع للزوجات (ولا ردّ عليهما)
                assertTrue("الزوج فوق النصف في $e", share(Heir.HUSBAND) <= Fraction(1, 2))
                assertTrue("الزوجات فوق الربع في $e", share(Heir.WIFE) <= Fraction(1, 4))
                // الأم: الثلث سقفُها إلا في الردّ (حيث يزيد نصيبها بنسبة فرضها)
                if (!s.radd) assertTrue("الأم فوق الثلث بلا ردّ في $e", share(Heir.MOTHER) <= Fraction(1, 3))
                // الجدّات: السدس بينهنّ جميعاً، إلا في الردّ
                if (!s.radd) {
                    val jaddat = share(Heir.GRANDMOTHER_MAT) + share(Heir.GRANDMOTHER_PAT)
                    assertTrue("الجدّات فوق السدس في $e", jaddat <= Fraction(1, 6))
                }
                // ولد الأم: الثلث سقفهم، إلا في الردّ أو التشريك
                if (!s.radd && Khilaf.TASHRIK !in s.khilaf) {
                    assertTrue("ولد الأم فوق الثلث في $e", share(Heir.MAT_SIBLING) <= Fraction(1, 3))
                }
                // البنات: الثلثان سقفهنّ ما لم يُعصِّبهنّ ابن
                if ((e[Heir.SON] ?: 0) == 0 && !s.radd) {
                    assertTrue("البنات فوق الثلثين في $e", share(Heir.DAUGHTER) <= Fraction(2, 3))
                }
            }
        }
        assertTrue("حارسٌ فارغ: لم يُفحص إلا $checked مسألة", checked > 1000)
    }

    @Test fun `زيادة المزاحم لا تزيد نصيب الفرد`() {
        var compared = 0
        // إضافة ابنٍ ثانٍ لا ترفع نصيب الابن الواحد، وإضافة زوجةٍ لا ترفع نصيب الزوجة
        // ⭐ كشف شرطُ العدد الأدنى نفسُه أنّ إضافةَ تسعةِ أصنافٍ من ذوي الأرحام (D-117) خفّفت بِركةَ
        //    المولّد فلم تُقارن إلا 89 حالة — فكُبّرت العيّنةُ ولم يُخفَّض الشرط.
        for (e in estates(seed = 37, n = 500)) {
            for (h in listOf(Heir.SON, Heir.DAUGHTER, Heir.WIFE, Heir.FULL_BROTHER)) {
                val n = e[h] ?: 0
                if (n == 0 || (h == Heir.WIFE && n >= 4)) continue
                val a = Faraid.solve(e, Madhhab.HANBALI)
                val b = runCatching { Faraid.solve(e + (h to n + 1), Madhhab.HANBALI) }.getOrNull() ?: continue
                if (!a.solved || !b.solved) continue
                val before = Fraction(a.sharesPerHead[h] ?: 0, a.corrected)
                val after = Fraction(b.sharesPerHead[h] ?: 0, b.corrected)
                assertTrue("نصيب $h ارتفع بزيادة مزاحمٍ له في $e", after <= before)
                compared++
            }
        }
        assertTrue("حارسٌ فارغ: لم تُقارن إلا $compared حالة", compared > 100)
    }

    @Test fun `المحجوب لا يأخذ شيئا والوارث يأخذ`() {
        for (e in estates(seed = 11, n = 400)) {
            val s = Faraid.solve(e)
            if (!s.solved) continue
            for (h in s.blocked) assertEquals("محجوب أخذ سهماً: ${h.heir} في $e", 0L, s.sharesPerHead[h.heir] ?: 0)
            for (h in e.keys) {
                val blocked = s.blocked.any { it.heir == h } || h in s.exhausted
                val got = (s.sharesPerHead[h] ?: 0) > 0
                assertTrue("لا هو وارث ولا محجوب ولا ساقط بالاستغراق: $h في $e", blocked || got)
            }
        }
    }

    @Test fun `التركة المحالة تُرفض ولا تُحسب`() {
        for (bad in listOf(
            mapOf(Heir.HUSBAND to 1, Heir.WIFE to 1),
            mapOf(Heir.FATHER to 2, Heir.SON to 1),
            mapOf(Heir.WIFE to 5),
        )) {
            var threw = false
            try { Faraid.solve(bad) } catch (e: IllegalArgumentException) { threw = true }
            assertTrue("قبِل تركة محالة: $bad", threw)
        }
        assertEquals(Verdict.UNKNOWN,
            FaraidPlugin.evaluate(emptyGraph(), "masala:x", "hanbali",
                facts(Heir.HUSBAND to 1, Heir.WIFE to 1, subject = Heir.HUSBAND)).hukm)
    }

    @Test fun `السقوط بالاستغراق غير الحجب`() {
        // زوج وأم وأختان شقيقتان: عالت فلم تُبقِ لابن العمّ شيئاً — وليس محجوباً بأحد
        val s = Faraid.solve(mapOf(Heir.HUSBAND to 1, Heir.MOTHER to 1, Heir.FULL_SISTER to 2,
                                   Heir.PAT_COUSIN to 1))
        assertTrue(s.awl > 0)
        assertTrue(Heir.PAT_COUSIN in s.exhausted)
        assertTrue(s.blocked.none { it.heir == Heir.PAT_COUSIN })
        assertEquals(0L, s.sharesPerHead[Heir.PAT_COUSIN] ?: 0)
    }

    @Test fun `الزوجان لا يزيدان على فرضهما أبدا`() {
        for (e in estates(seed = 13, n = 400)) {
            val s = Faraid.solve(e)
            if (!s.solved) continue
            val part = s.parts.firstOrNull { p -> p.members.keys.any { it.isSpouse } } ?: continue
            val max = if (part.members.containsKey(Heir.HUSBAND)) Fraction(1, 2) else Fraction(1, 4)
            assertTrue("زاد نصيب الزوجية على فرضه في $e", part.share <= max)
        }
    }

    @Test fun `ما لا يُدعم لا يُحسب له شيء`() {
        for (e in estates(seed = 17, n = 400)) {
            val s = Faraid.solve(e)
            if (s.solved) continue
            assertTrue("أنصبة مع إعلان عدم الدعم في $e", s.parts.isEmpty() && s.sharesPerHead.isEmpty())
        }
    }

    // ── الربط بالمحرك ────────────────────────────────────────────────────────
    private fun facts(vararg h: Pair<Heir, Int>, subject: Heir) =
        h.associate { (k, v) -> "${FaraidPlugin.PREFIX}${k.name}" to (v as Any?) } +
            (FaraidPlugin.SUBJECT to subject.name)

    @Test fun `المقيّم يجيب أيرث أم لا`() {
        val f = facts(Heir.SON to 1, Heir.FULL_BROTHER to 1, subject = Heir.FULL_BROTHER)
        assertEquals("MUNTAFI", FaraidPlugin.evaluate(emptyGraph(), "masala:x", "hanbali", f).hukm)
        val g = facts(Heir.SON to 1, Heir.FULL_BROTHER to 1, subject = Heir.SON)
        assertEquals("THABIT", FaraidPlugin.evaluate(emptyGraph(), "masala:x", "hanbali", g).hukm)
    }

    @Test fun `الخلاف المعلن يُعطي UNKNOWN لا حكما مخترعا`() {
        val f = facts(Heir.GRANDFATHER to 1, Heir.FULL_BROTHER to 1, subject = Heir.FULL_BROTHER)
        assertEquals(Verdict.UNKNOWN, FaraidPlugin.evaluate(emptyGraph(), "masala:x", "hanbali", f).hukm)
        assertEquals(
            listOf("faraid:unsupported" to Unsupported.JADD_MA_AL_IKHWA.name),
            FaraidPlugin.steps(mapOf(Heir.GRANDFATHER to 1, Heir.FULL_BROTHER to 1)).map { it.code to it.value },
        )
    }

    @Test fun `الخطوات تحكي الحلّ برموز لا بنصوص`() {
        val steps = FaraidPlugin.steps(mapOf(Heir.WIFE to 1, Heir.SON to 3))
        val codes = steps.map { it.code }
        assertTrue(codes.contains("faraid:asl"))
        assertTrue(codes.contains("faraid:tashih"))
        assertEquals(24L, steps.first { it.code == "faraid:tashih" }.value)
        assertTrue("لا نص عربي في الخطوات (INV-11)",
            steps.none { (it.value as? String)?.any { ch -> ch in '؀'..'ۿ' } == true })
    }

    private fun emptyGraph() = app.fiqhlab.engine.Graph(emptyMap(), emptyMap())
}
