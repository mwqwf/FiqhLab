package app.fiqhlab.packs.faraid

import app.fiqhlab.packs.faraid.Heir.DAUGHTER
import app.fiqhlab.packs.faraid.Heir.FATHER
import app.fiqhlab.packs.faraid.Heir.FULL_BROTHER
import app.fiqhlab.packs.faraid.Heir.FULL_SISTER
import app.fiqhlab.packs.faraid.Heir.GRANDFATHER
import app.fiqhlab.packs.faraid.Heir.HUSBAND
import app.fiqhlab.packs.faraid.Heir.MOTHER
import app.fiqhlab.packs.faraid.Heir.SON
import app.fiqhlab.packs.faraid.Heir.WIFE
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.random.Random

/** M5.5 المهارات وأنماط الخطأ، وM5.6 شرح الخطوات. */
class SkillsExplainTest {

    private fun f(n: Long, d: Long = 1) = Fraction(n, d)

    @Test fun `الجواب الصحيح لا خطأ فيه`() {
        val e = mapOf(HUSBAND to 1, FULL_SISTER to 2)
        val right = FaraidDiagnosis.answerOf(Faraid.solve(e), e)
        assertEquals(emptyList<String>(), FaraidDiagnosis.diagnose(e, null, right))
    }

    @Test fun `توريث المحجوب`() {
        val e = mapOf(SON to 1, FULL_BROTHER to 1)
        val d = FaraidDiagnosis.diagnose(e, null, mapOf(SON to f(1, 2), FULL_BROTHER to f(1, 2)))
        assertTrue(d.toString(), FaraidErrors.GAVE_MAHJUB in d)
    }

    @Test fun `إهمال العول`() {
        val e = mapOf(HUSBAND to 1, FULL_SISTER to 2)          // النصف والثلثان ⇒ تعول إلى سبعة
        val d = FaraidDiagnosis.diagnose(e, null, mapOf(HUSBAND to f(1, 2), FULL_SISTER to f(2, 3)))
        assertTrue(d.toString(), FaraidErrors.AWL_IGNORED in d)
    }

    @Test fun `إغفال العمرية`() {
        val e = mapOf(WIFE to 1, MOTHER to 1, FATHER to 1)
        val d = FaraidDiagnosis.diagnose(e, null, mapOf(WIFE to f(1, 4), MOTHER to f(1, 3), FATHER to f(5, 12)))
        assertTrue(d.toString(), FaraidErrors.UMARIYYA_MISSED in d)
    }

    @Test fun `التسوية بين الابن والبنت`() {
        val e = mapOf(SON to 1, DAUGHTER to 1)
        val d = FaraidDiagnosis.diagnose(e, null, mapOf(SON to f(1, 2), DAUGHTER to f(1, 2)))
        assertTrue(d.toString(), FaraidErrors.GHAYR_EQUAL in d)
    }

    @Test fun `الردّ على مذهبٍ لا يرى الردّ يُسمّى بسببه`() {
        // مالك والشافعي: لا ردّ، فمن وزّع التركة كلّها خالف مذهبه لا حسابه
        val e = mapOf(MOTHER to 1, DAUGHTER to 1)
        val d = FaraidDiagnosis.diagnose(e, Madhhab.MALIKI, mapOf(MOTHER to f(1, 4), DAUGHTER to f(3, 4)))
        assertTrue(d.toString(), FaraidErrors.RADD_WHERE_NONE in d)
        // وبالحنابلة الجوابُ نفسه صحيح
        assertEquals(emptyList<String>(),
            FaraidDiagnosis.diagnose(e, Madhhab.HANBALI, mapOf(MOTHER to f(1, 4), DAUGHTER to f(3, 4))))
    }

    @Test fun `جواب الحنفية في الأكدرية لطالب مالكي خلط مذاهب`() {
        val e = mapOf(HUSBAND to 1, MOTHER to 1, GRANDFATHER to 1, FULL_SISTER to 1)
        val hanafi = FaraidDiagnosis.answerOf(Faraid.solve(e, Madhhab.HANAFI), e)
        val d = FaraidDiagnosis.diagnose(e, Madhhab.MALIKI, hanafi)
        assertTrue(d.toString(), FaraidErrors.MIXED_MADHHAB in d)
    }

    @Test fun `لكل مهارة مسألة تولد حتميا`() {
        for (skill in FaraidSkills.ALL - FaraidSkills.MUNASAKHA) {
            // مهارات مواضع الخلاف لا تُولَّد إلا بمذهبٍ يحسمها (الجد مع الإخوة، والمشرّكة، والردّ)
            // وذوو الأرحام كذلك: لا يُقسَم لهم إلا بمذهبٍ مسمّى (D-117)
            val m = if (skill in listOf(FaraidSkills.JADD_IKHWA, FaraidSkills.MUSHARRAKA, FaraidSkills.RADD,
                    FaraidSkills.ARHAM)) Madhhab.HANBALI else null
            val e = FaraidDrill.problem(skill, seed = 3, madhhab = m)
            assertNotNull("لا مسألة لمهارة $skill", e)
            assertTrue(skill in FaraidSkills.of(Faraid.solve(e!!, m)))
            assertEquals("غير حتمي: $skill", e, FaraidDrill.problem(skill, seed = 3, madhhab = m))
        }
    }

    @Test fun `كل رمز يخرجه الحلال له مفتاح شرح`() {
        val keys = FaraidExplain.allTextKeys()
        val rnd = Random(5)
        val heirs = Heir.entries
        repeat(3000) {
            val e = List(rnd.nextInt(1, 6)) { heirs[rnd.nextInt(heirs.size)] }.associateWith { 1 }.toMutableMap()
            if (HUSBAND in e && WIFE in e) e.remove(WIFE)
            for (m in listOf(null) + Madhhab.entries) {
                for (x in FaraidExplain.explain(e, m)) {
                    assertTrue("مفتاح بلا نصّ: ${x.textKey} في $e", x.textKey in keys)
                    x.args.filter { it.startsWith("faraid_") || it.startsWith("madhhab_") }
                        .flatMap { it.split(',') }.forEach { assertTrue("وسيط بلا نصّ: $it", it in keys) }
                }
            }
        }
    }

    @Test fun `كل مفتاح له نصه بالعربية والإنجليزية`() {
        val root = generateSequence(java.io.File("").absoluteFile) { it.parentFile }.first { java.io.File(it, "settings.gradle.kts").exists() }
        val keys = FaraidExplain.allTextKeys() + FaraidErrors::class.java.declaredFields
            .filter { it.type == String::class.java }.map { (it.get(null) as String).replace(':', '_') }
        for (folder in listOf("values", "values-en")) {
            val xml = java.io.File(root, "app/src/main/res/$folder/strings.xml").readText()
            val have = Regex("""name="([^"]+)"""").findAll(xml).map { it.groupValues[1] }.toSet()
            val missing = keys - have
            assertTrue("$folder ينقصه: $missing — شغّل scripts/gen_strings.py", missing.isEmpty())
        }
    }

    @Test fun `الإضافة لا تُعمي الباب عن جداوله`() {
        // مسألةٌ في باب الفرائض بمتغيّراتٍ ليست من لغة الحلّال: يحكم فيها المقيِّم العام بجدولها
        val g = app.fiqhlab.engine.Graph.fromJsonl(
            """{"entity":"Masala","id":"masala:akdariyya","bab_id":"bab:faraid","name_key":"text:a","variables":["var:x"]}""" + "\n" +
                """{"entity":"Variable","id":"var:x","name_key":"text:x","type":"bool"}""" + "\n" +
                """{"entity":"Qawl","id":"qawl:a.maliki","masala_id":"masala:akdariyya","madhhab":"maliki","ruling":{"hukm":"THABIT"}}""" + "\n" +
                """{"entity":"DecisionTable","masala_id":"masala:akdariyya","source_scope":"maliki","rows":[{"when":{"var":"var:x","op":"eq","value":true},"then":"THABIT","qawl_id":"qawl:a.maliki"}]}""" + "\n",
        )
        val v = FaraidPlugin.evaluate(g, "masala:akdariyya", "maliki", mapOf("var:x" to true))
        assertEquals("THABIT", v.hukm)
    }

    @Test fun `الشرح يسمي الخلاف بمذهبه`() {
        val x = FaraidExplain.explain(mapOf(HUSBAND to 1, MOTHER to 1, GRANDFATHER to 1, FULL_SISTER to 1), Madhhab.SHAFII)
        assertTrue(x.any { it.khilaf == Khilaf.AKDARIYYA })
        assertTrue(x.all { it.claimRef == null })            // ⛔ لا إحالة قبل M5.3
    }
}
