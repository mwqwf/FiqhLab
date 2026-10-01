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
 *
 * ⭐⭐ ثم **صارت الثلاثةُ تُحسب بالتقدير** (`Taqdir` · M5.1): بجهتها ومذهبها تُحلّ بالأحوال والجامعة
 * والإيقاف؛ وتبقى رموزها في `Unsupported` لما لا يُحسم فقط — فيحرس هذا الملفُّ الوجهين معاً.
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
        Unsupported.JADDA_BAIDA to mapOf(Heir.SON to 1, Heir.JADDA_BAIDA to 2),
    )

    /** ما لا يبلغه `Faraid.solve` بتركةٍ وحدها بل بمدخلٍ أوسع (موانع · غرقى · مناسخات) — MW.2. */
    private val reachingBeyond: Map<Unsupported, () -> Unsupported?> = mapOf(
        Unsupported.QATL_KHATA to {
            Mawani.solve(mapOf(Heir.SON to 2), listOf(Mani(Heir.SON, Sabab.QATL_KHATA))).unsupported
        },
        Unsupported.MUBAAD to {
            Mawani.solve(mapOf(Heir.SON to 1, Heir.WIFE to 1), listOf(Mani(Heir.SON, Sabab.MUBAAD)), Madhhab.HANBALI).unsupported
        },
        Unsupported.GHARQA_WA_HADMA to {
            Mawani.solve(mapOf(Heir.SON to 1, Heir.WIFE to 1), listOf(Mani(Heir.SON, Sabab.MAWT_MAAN))).unsupported
        },
        Unsupported.MUNASAKHAT_MUTAADDIDA to {
            MunasakhatMutaaddida.solve(mapOf(Heir.SON to 2, Heir.WIFE to 1),
                listOf(Heir.SON to mapOf(Heir.SON to 1), Heir.WIFE to mapOf(Heir.FATHER to 1))).unsupported
        },
    )

    @Test
    fun `كلُّ سببِ امتناعٍ تبلغه تركةٌ حقيقيّة`() {
        assertEquals("سببُ امتناعٍ بلا تركةٍ تبلغه — إمّا حالةٌ تُقسَم صامتةً وإمّا شيفرةٌ ميّتة",
            Unsupported.entries.toSet(), reaching.keys + reachingBeyond.keys)
        for ((code, reach) in reachingBeyond) assertEquals("$code: المدخلُ المفترض لم يُعلنه", code, reach())
        for ((code, estate) in reaching) {
            val s = runCatching { Faraid.solve(estate) }.getOrNull()
            assertTrue("$code: التركةُ المفترضةُ قُسمت ولم تُعلن", s != null && !s.solved)
            assertEquals("$code: أُعلن سببٌ آخر", code, s!!.unsupported)
        }
    }

    @Test
    fun `الخنثى والحمل والمفقود صارت تُحسب بجهتها ومذهبها`() {
        val resolved: Map<Unsupported, Triple<Estate, Majhul, Madhhab?>> = mapOf(
            Unsupported.KHUNTHA to Triple(mapOf(Heir.SON to 1), KhunthaMushkil(Jiha.WALAD), Madhhab.SHAFII),
            Unsupported.HAML to Triple(mapOf(Heir.WIFE to 1, Heir.SON to 1), Haml(Jiha.WALAD), Madhhab.HANBALI),
            Unsupported.MAFQUD to Triple(mapOf(Heir.HUSBAND to 1, Heir.FULL_SISTER to 1), Mafqud(Heir.FULL_BROTHER), null),
        )
        for ((code, c) in resolved) {
            assertEquals(code, c.second.code)
            val t = Taqdir.solve(c.first, c.second, c.third)
            assertTrue("$code: لم يُحسب بجهته (${t.unsupported})", t.solved)
            assertEquals("$code: السهام لا تستوفي الجامعة", t.jamia, t.total(c.first))
        }
    }

    @Test
    fun `وما بقي منها يُعلن برمزه ولا يُقرَّب`() {
        // الرمزُ المجرّد بلا جهة (سبق في الحارس الأول)، والحملُ بلا مذهب، والخنثى عند الحنابلة بلا بيان رجاء اتضاحه
        assertEquals(Unsupported.HAML, Taqdir.solve(mapOf(Heir.SON to 1), Haml(Jiha.WALAD)).unsupported)
        assertEquals(Unsupported.KHUNTHA,
            Taqdir.solve(mapOf(Heir.SON to 1), KhunthaMushkil(Jiha.WALAD), Madhhab.HANBALI).unsupported)
        // وخلافٌ في إحدى الأحوال بلا مذهب يُبطل المسألة كلّها برمزه (الأقلّ لا يُعرف قبل الأحوال جميعاً)
        assertEquals(Unsupported.RADD, Taqdir.solve(mapOf(Heir.DAUGHTER to 1), Mafqud(Heir.SON)).unsupported)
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
