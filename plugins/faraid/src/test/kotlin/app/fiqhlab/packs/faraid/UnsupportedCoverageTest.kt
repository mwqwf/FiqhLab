package app.fiqhlab.packs.faraid

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * **تعميمُ قاعدة «تُعلَن ولا تُقرَّب» على كلّ أسباب الامتناع** (شرطُ إكمال M5).
 *
 * لا يكفي أن يكون في `Unsupported` رمزٌ: يجب أن يكون **بالغاً** (تركةٌ حقيقيّةٌ تُخرجه)
 * و**مُعلَناً** (نصُّ عرضٍ باللغتين يقول علّتَه). ورمزٌ لا تبلغه تركةٌ إمّا حالةٌ تُقسَم صامتةً
 * وإمّا شيفرةٌ ميّتة — وكلاهما عطب.
 *
 * ⭐ وهذا الحارسُ عمّم درسَ D-083: الحملُ والمفقودُ والخنثى لم تكن تُمثَّل أصلاً فكانت تُقسَم
 * صامتةً، ولم يكن في المشروع ما يكشف ذلك. فصار.
 */
class UnsupportedCoverageTest {

    /** تركةٌ تُخرج كلَّ رمزٍ — وهي البيانُ العمليُّ على أنّ الرمز بالغٌ لا حبرٌ على ورق. */
    private val reaching: Map<Unsupported, Estate> = mapOf(
        Unsupported.NO_HEIRS to emptyMap(),
        Unsupported.HAML to mapOf(Heir.HUSBAND to 1, Heir.HAML to 1),
        Unsupported.MAFQUD to mapOf(Heir.HUSBAND to 1, Heir.MAFQUD to 1),
        Unsupported.KHUNTHA to mapOf(Heir.HUSBAND to 1, Heir.KHUNTHA to 1),
        Unsupported.JADD_MA_AL_IKHWA to mapOf(Heir.GRANDFATHER to 1, Heir.FULL_BROTHER to 1),
        Unsupported.MUSHARRAKA to mapOf(
            Heir.HUSBAND to 1, Heir.MOTHER to 1, Heir.MAT_SIBLING to 2, Heir.FULL_BROTHER to 1),
        Unsupported.DHAWU_AL_ARHAM to mapOf(Heir.DHU_RAHM to 1),
        Unsupported.RADD to mapOf(Heir.DAUGHTER to 1),
        Unsupported.RADD_ALA_ZAWJ to mapOf(Heir.HUSBAND to 1),
        Unsupported.JADDA_MAA_IBNIHA to mapOf(Heir.FATHER to 1, Heir.GRANDMOTHER_PAT to 1),
    )

    @Test
    fun `كلُّ سببِ امتناعٍ تبلغه تركةٌ حقيقيّة`() {
        assertEquals("سببُ امتناعٍ بلا تركةٍ تبلغه — إمّا حالةٌ تُقسَم صامتةً وإمّا شيفرةٌ ميّتة",
            Unsupported.entries.toSet(), reaching.keys)
        for ((code, estate) in reaching) {
            val s = runCatching { Faraid.solve(estate) }.getOrNull()
            assertTrue("$code: التركةُ المفترضةُ قُسمت ولم تُعلن", s != null && !s.solved)
            assertEquals("$code: أُعلن سببٌ آخر", code, s!!.unsupported)
        }
    }

    @Test
    fun `ولكلّ سببٍ نصُّ عرضٍ باللغتين يقول علّته`() {
        // ⛔ لا «غير مدعوم» مجرّدةً: من لم يُخبَر بالعلّة لم يُعلَم أنه يحتاج عالماً (INV-11)
        val root = generateSequence(File("").absoluteFile) { it.parentFile }
            .first { File(it, "settings.gradle.kts").exists() }
        val ar = File(root, "app/src/main/res/values/strings.xml").readText()
        val en = File(root, "app/src/main/res/values-en/strings.xml").readText()
        for (code in Unsupported.entries) {
            val key = "faraid_step_unsupported_" + code.name.lowercase()
            assertTrue("لا نصَّ عربياً لـ$key", ar.contains("\"$key\""))
            assertTrue("لا نصَّ إنجليزياً لـ$key", en.contains("\"$key\""))
        }
    }
}
