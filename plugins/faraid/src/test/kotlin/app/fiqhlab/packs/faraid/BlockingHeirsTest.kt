package app.fiqhlab.packs.faraid

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * الحملُ والمفقودُ والخنثى **برموزها المجرّدة** (بلا جهة): **تُعلَن ولا تُقسَم** (M5.1 · شرطُ إكمال M5).
 * وحسابُها بجهتها ومذهبها بالتقدير في `Taqdir` (`TaqdirTest`) — لا هنا: الرمزُ المجرّد لا يُعرف
 * حملُ مَن هو ولا في أيّ صنفٍ الخنثى، فلا يُقسَم عليه شيء.
 *
 * ⛔⛔ **والعطبُ الذي سُدّ هنا أخطرُ من نقصِ ميزة:** لم تكن هذه الثلاثةُ **تُمثَّل أصلاً**،
 * فمسألةُ امرأةٍ حاملٍ تُقسَم كأن لا حملَ فيها **فيخرج جوابٌ واثقٌ خاطئٌ في ميراث**.
 * والامتناعُ يُعلِم القارئَ أنه يحتاج عالماً، والجوابُ الخاطئُ يصرفه عنه وهو مطمئن.
 */
class BlockingHeirsTest {

    private val blocking = mapOf(
        Heir.HAML to Unsupported.HAML,
        Heir.MAFQUD to Unsupported.MAFQUD,
        Heir.KHUNTHA to Unsupported.KHUNTHA,
    )

    @Test
    fun `وجودُ أحدِهم يمنع القسمةَ ويُعلن سببَه`() {
        for ((heir, code) in blocking) {
            val s = Faraid.solve(mapOf(Heir.HUSBAND to 1, Heir.MOTHER to 1, heir to 1))
            assertFalse("$heir قُسمت المسألةُ معه", s.solved)
            assertEquals("سببُ الامتناع لا يُسمّي $heir", code, s.unsupported)
            assertTrue("نصيبٌ حُسب في مسألةٍ ممتنعة", s.sharesPerHead.isEmpty())
        }
    }

    @Test
    fun `ولا يُقسَم الباقي بينهم مؤقّتاً ولو كان المذهبُ مسمّى`() {
        // ⛔ قسمةٌ «مؤقّتة» في ميراثٍ تُقرأ حكماً — ومن أخذ بها ظلم أو ظُلم
        for ((heir, code) in blocking) {
            for (m in Madhhab.entries) {
                val s = Faraid.solve(mapOf(Heir.SON to 2, Heir.DAUGHTER to 1, heir to 1), m)
                assertEquals("$heir قُسمت عند $m", code, s.unsupported)
            }
        }
    }

    @Test
    fun `ويمنعون ولو كانوا وحدَهم أو مع عاصبٍ يستغرق`() {
        for ((heir, code) in blocking) {
            assertEquals(code, Faraid.solve(mapOf(heir to 1)).unsupported)
            assertEquals(code, Faraid.solve(mapOf(Heir.SON to 1, heir to 1), Madhhab.HANBALI).unsupported)
        }
    }

    @Test
    fun `ولكلٍّ منهم نصُّ عرضٍ يقول لماذا امتنعت القسمة`() {
        // الحارسُ العامّ يفحص وجودَ المفاتيح باللغتين؛ وهذا يفحص **أنّ لكلّ سببٍ مفتاحَه**
        // فلا يُعرض للقارئ «غير مدعوم» مجرّدةً بلا بيانِ العلّة (INV-11).
        val keys = blocking.values.map { "faraid_step_unsupported_" + it.name.lowercase() }
        assertEquals("سببان لمفتاحٍ واحد", keys.size, keys.toSet().size)
        val res = java.io.File("../../app/src/main/res/values/strings.xml")
            .takeIf { it.exists() }
            ?: java.io.File("app/src/main/res/values/strings.xml")
        val ar = res.readText()
        for (k in keys) assertTrue("لا نصَّ عرضٍ لـ$k — يُعرض «غير مدعوم» بلا علّة (INV-11)",
                                   ar.contains("\"$k\""))
    }
}
