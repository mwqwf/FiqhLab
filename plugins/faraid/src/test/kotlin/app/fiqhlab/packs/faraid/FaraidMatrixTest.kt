package app.fiqhlab.packs.faraid

import app.fiqhlab.packs.faraid.Heir.DAUGHTER
import app.fiqhlab.packs.faraid.Heir.FATHER
import app.fiqhlab.packs.faraid.Heir.FULL_BROTHER
import app.fiqhlab.packs.faraid.Heir.GRANDFATHER
import app.fiqhlab.packs.faraid.Heir.HUSBAND
import app.fiqhlab.packs.faraid.Heir.MAT_SIBLING
import app.fiqhlab.packs.faraid.Heir.MOTHER
import app.fiqhlab.packs.faraid.Heir.WIFE
import app.fiqhlab.packs.faraid.Madhhab.HANAFI
import app.fiqhlab.packs.faraid.Madhhab.HANBALI
import app.fiqhlab.packs.faraid.Madhhab.MALIKI
import app.fiqhlab.packs.faraid.Madhhab.SHAFII
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.math.BigInteger
import kotlin.random.Random

/** MW.5: المصفوفة الرباعية — حكايةٌ لا ترجيح، وكلُّ عمودٍ هو `Faraid.solve` لمذهبه. */
class FaraidMatrixTest {

    private val map = KhilafMap.parse(File("../../claims/faraid/khilaf_map.jsonl").readText())

    private fun all(vararg h: Pair<Heir, Int>, tarika: Tarika? = null) = Faraid.solveAll(mapOf(*h), tarika, map)
    private fun FaraidMatrix.row(h: Heir) = rows.single { it.heir == h }

    @Test fun `العمريتان تتفق فيهما الأربعة ثلث الباقي للأم`() {
        val a = all(HUSBAND to 1, MOTHER to 1, FATHER to 1)
        assertFalse(a.differs)
        Madhhab.entries.forEach { m ->
            assertEquals(Fraction(1, 6), a.row(MOTHER).cells[m]!!.share)
            assertEquals(Fraction(1, 2), a.row(HUSBAND).cells[m]!!.share)
            assertEquals(Fraction(1, 3), a.row(FATHER).cells[m]!!.share)
        }
        val b = all(WIFE to 1, MOTHER to 1, FATHER to 1)
        assertFalse(b.differs)
        assertEquals(Fraction(1, 4), b.row(MOTHER).cells[HANAFI]!!.share)
        assertTrue(a.sources.isEmpty())
    }

    @Test fun `المشركة يختلف الشقيق ويرد الخلاف إلى رمزيه`() {
        val a = all(HUSBAND to 1, MOTHER to 1, MAT_SIBLING to 2, FULL_BROTHER to 1)
        val b = a.row(FULL_BROTHER)
        assertTrue(b.differs)
        assertEquals(Fraction(1, 9), b.cells[MALIKI]!!.share)
        assertEquals(Fraction(1, 9), b.cells[SHAFII]!!.share)
        assertEquals(Fraction.ZERO, b.cells[HANAFI]!!.share)
        assertEquals(Fraction.ZERO, b.cells[HANBALI]!!.share)
        assertTrue(Khilaf.TASHRIK in b.causes && Khilaf.NO_TASHRIK in b.causes)
        assertFalse(a.row(HUSBAND).differs)
        assertTrue(a.row(HUSBAND).causes.isEmpty())
        // التشريك عند مالكٍ مربوطٌ بقوله في الحمارية بعد تعاضد D-172 (≥R2)، وعند الشافعيّ رُبط بورقة الجسر الثانية (D-217)
        val t = a.sources[Khilaf.TASHRIK]!!
        assertEquals(setOf(MALIKI, SHAFII), t.keys)
        (t[MALIKI] as KhilafSource.Linked).refs.forEach {
            assertTrue(it.masalaId.startsWith("masala:faraid.b22.") && it.qawlId.endsWith(".maliki"))
        }
        (t[SHAFII] as KhilafSource.Linked).refs.forEach {
            assertTrue(it.masalaId.startsWith("masala:faraid.") && it.qawlId.startsWith("qawl:faraid."))
        }
        // ونفيُه عند الحنفية والحنابلة مربوطٌ بمسألةٍ وقول
        a.sources[Khilaf.NO_TASHRIK]!!.values.forEach { s ->
            s as KhilafSource.Linked
            assertTrue(s.refs.all { it.masalaId.startsWith("masala:") && it.qawlId.startsWith("qawl:") })
        }
    }

    @Test fun `الجد مع الإخوة الحنفية تحجب والجمهور يقاسم`() {
        val a = all(GRANDFATHER to 1, FULL_BROTHER to 1)
        val br = a.row(FULL_BROTHER)
        assertTrue(br.differs)
        assertTrue(br.cells[HANAFI]!!.blocked)
        assertEquals(Fraction(1, 2), br.cells[SHAFII]!!.share)
        assertTrue(Khilaf.JADD_HAJB_IKHWA in br.causes && Khilaf.JADD_MUQASAMA in br.causes)
        assertTrue(a.sources[Khilaf.JADD_HAJB_IKHWA]!![HANAFI] is KhilafSource.Linked)
        assertEquals(setOf(HANAFI), a.sources[Khilaf.JADD_HAJB_IKHWA]!!.keys)
    }

    @Test fun `الرد على أهل الفروض أو بيت المال مع المبلغ`() {
        val a = all(MOTHER to 1, DAUGHTER to 1, tarika = Tarika(BigInteger.valueOf(1200)))
        val d = a.row(DAUGHTER)
        assertTrue(d.differs && a.baytAlMalDiffers)
        assertEquals(Fraction(3, 4), d.cells[HANBALI]!!.share)
        assertEquals(Fraction(1, 2), d.cells[MALIKI]!!.share)
        assertEquals(BigFraction.of(BigInteger.valueOf(900)), d.cells[HANAFI]!!.amount)
        assertEquals(BigFraction.of(BigInteger.valueOf(600)), d.cells[SHAFII]!!.amount)
        assertEquals(Fraction(1, 3), a.baytAlMal[MALIKI])
        assertEquals(Fraction.ZERO, a.baytAlMal[HANAFI])
        assertTrue(Khilaf.RADD in d.causes && Khilaf.BAYT_AL_MAL in d.causes)
        assertTrue(a.sources[Khilaf.RADD]!![HANBALI] is KhilafSource.Linked)
        // الردُّ عند الحنفية رُبط بورقة الجسر الثانية (D-217)؛ وغيرُ المربوط يُعلَّم — يحرسه «رمز غائب عن الخريطة»
        assertTrue(a.sources[Khilaf.RADD]!![HANAFI] is KhilafSource.Linked)
    }

    @Test fun `رمز غائب عن الخريطة يعلم ولا يسقط`() {
        val a = Faraid.solveAll(mapOf(GRANDFATHER to 1, FULL_BROTHER to 1))
        a.sources.values.flatMap { it.values }.forEach {
            assertEquals(KhilafSource.Unlinked(KhilafSource.NOT_LINKED), it)
        }
    }

    @Test fun `خاصية كل عمود يطابق Faraid solve لمذهبه`() {
        val rnd = Random(5)
        val pool = Heir.entries.filter { !it.isRahm && it != Heir.HAML && it != Heir.KHUNTHA && it != Heir.MAFQUD }
        var checked = 0
        repeat(3000) {
            val e = pool.shuffled(rnd).take(rnd.nextInt(1, 5)).associateWith { rnd.nextInt(1, 3) }
            val ok = runCatching { Faraid.validate(e) }.isSuccess
            if (!ok) return@repeat
            val a = Faraid.solveAll(e, null, map)
            Madhhab.entries.forEach { m ->
                val s = Faraid.solve(e, m)
                assertEquals(s, a.columns[m]!!.solution)
                a.rows.forEach { r ->
                    val c = r.cells[m]!!
                    if (s.solved && s.corrected > 0) {
                        assertEquals(0, Fraction((s.sharesPerHead[r.heir] ?: 0) * r.count, s.corrected).compareTo(c.share!!))
                    } else assertEquals(null, c.share)
                }
                // كلُّ رمزٍ لم يتّفق عليه الأربعة له مصدرٌ أو سببٌ في كلّ مذهبٍ أخرجه
                a.sources.forEach { (code, by) -> by.keys.forEach { mm -> assertTrue(code in a.columns[mm]!!.solution.khilaf || a.columns[mm]!!.unsupported != null) } }
            }
            if (a.rows.any { it.differs }) assertTrue(a.rows.filter { it.differs }.all { it.causes.isNotEmpty() })
            checked++
        }
        assertTrue(checked > 500)
    }
}
