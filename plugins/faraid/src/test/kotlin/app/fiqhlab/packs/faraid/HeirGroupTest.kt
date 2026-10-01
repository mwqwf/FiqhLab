package app.fiqhlab.packs.faraid

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * أقسامُ الورثة في شاشة الحلّال (INV-10): كلُّ صنفٍ في قسمٍ واحدٍ لا أكثر ولا أقلّ،
 * والأقسامُ بالترتيب المعروض، وذوو الأرحام كلُّهم في قسمهم (المدعومون والعامّ `DHU_RAHM`).
 */
class HeirGroupTest {

    @Test fun `كل وارث في قسم واحد ولا يسقط أحد`() {
        val grouped = heirsByGroup().flatMap { it.second }
        assertEquals("وارثٌ مكرَّرٌ أو ساقطٌ من الأقسام", Heir.entries.toList(), grouped.sorted())
        assertEquals(grouped.size, grouped.toSet().size)
        assertTrue("قسمٌ فارغٌ يُعرض عنواناً بلا ورثة", heirsByGroup().all { it.second.isNotEmpty() })
    }

    @Test fun `ترتيب الأقسام وأعضاء كل قسم`() {
        val g = heirsByGroup().toMap()
        assertEquals(HeirGroup.entries.toList(), heirsByGroup().map { it.first })
        assertEquals(listOf(Heir.HUSBAND, Heir.WIFE), g[HeirGroup.SPOUSES])
        assertEquals(listOf(Heir.HAML, Heir.MAFQUD, Heir.KHUNTHA), g[HeirGroup.SPECIAL])
        assertEquals(5, g[HeirGroup.FURU]!!.size)
        assertEquals(6, g[HeirGroup.USUL]!!.size)
        assertEquals(11, g[HeirGroup.HAWASHI]!!.size)
        // ذوو الأرحام: الأصنافُ التسعة المدعومة والعامُّ الذي يُعلَن ولا يُقسَم
        assertEquals(DhawuAlArham.ALL.toSet() + Heir.DHU_RAHM, g[HeirGroup.ARHAM]!!.toSet())
    }
}
