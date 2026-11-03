package app.fiqhlab

import app.fiqhlab.packs.faraid.Heir
import app.fiqhlab.packs.faraid.WasfAskCode
import app.fiqhlab.packs.faraid.WasfDraft
import app.fiqhlab.packs.faraid.WasfParser
import app.fiqhlab.packs.faraid.WasfSex
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNotSame
import org.junit.Assert.assertNull
import org.junit.Assert.assertSame
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** انتقالات جلسة الإنتاج الحقيقية؛ لا يشهد هذا الاختبار لتشغيل Compose أو Android. */
class WasfSessionTest {
    private val known = "توفي رجل عن زوجة وابن وترك 120 ألف ريال"
    private val ambiguous = "توفي رجل عن زوجة وأخ وأم وترك 120 ألف ريال"
    private val sexQuestion = "توفي عن زوجها وابن"

    private fun parsed(text: String = ambiguous) = WasfSession().edit(text).parse()
    private fun question(d: WasfDraft, code: WasfAskCode): Int =
        d.asks.indexOfFirst { it.code == code }.also { assertTrue("السؤال مطلوب في شاهد الاختبار", it >= 0) }
    private fun answered(): WasfSession {
        val s = parsed()
        val d = s.draft!!
        assertEquals(1, d.asks.size)
        return s.answer(d, question(d, WasfAskCode.BROTHER_KIND), mapOf(Heir.FULL_BROTHER to 1))
    }
    private fun assertEmptyDerived(s: WasfSession) {
        assertNull(s.draft)
        assertTrue(s.answers.isEmpty())
        assertNull(s.deceased)
        assertNull(s.error)
        assertTrue(s.notes.isEmpty())
        assertFalse(s.ready(null))
        assertNull(s.fill(null).fill)
    }

    @Test fun `الجلسة الجديدة بلا مشتقات`() {
        val s = WasfSession()
        assertEquals("", s.text)
        assertEmptyDerived(s)
    }

    @Test fun `التحليل يستعمل المسودة العربية القائمة ولا يملأ النموذج بنفسه`() {
        val s = parsed(known)
        assertEquals(WasfParser.parse(known), s.draft)
        assertEquals(WasfSex.MALE, s.deceased)
        assertTrue(s.answers.isEmpty())
        assertTrue(s.ready(s.draft))
        val result = s.fill(s.draft)
        assertEquals(mapOf(Heir.WIFE to 1, Heir.SON to 1), result.fill!!.counts)
        assertEquals("120000", result.fill.gross)
    }

    @Test fun `تعديل النص يبطل المسودة والأجوبة والجنس والخطأ فقط`() {
        val old = answered()
        val d = old.draft!!
        val bad = old.answer(d, 0, mapOf(Heir.SON to 1)).fill(d).session
        assertNotNull(bad.error)
        assertTrue(bad.answers.isNotEmpty())
        assertNotNull(bad.deceased)
        val edited = bad.edit("توفيت امرأة عن زوج وبنت")
        assertEquals("توفيت امرأة عن زوج وبنت", edited.text)
        assertEmptyDerived(edited)
        assertNull(edited.fill(d).fill)
        assertSame(edited, edited.fill(d).session)
        // الانتقال لا يعدّل القيمة القديمة نفسها.
        assertSame(d, bad.draft)
        assertNotNull(bad.error)
    }

    @Test fun `محو النص يبطل كل المشتقات ولا يملأ من القديم`() {
        val old = answered()
        val cleared = old.edit("")
        assertEquals("", cleared.text)
        assertEmptyDerived(cleared)
        assertNull(cleared.fill(old.draft).fill)
    }

    @Test fun `تعيين النص نفسه يبقي المسودة والأجوبة والخطأ`() {
        val old = answered()
        assertSame(old, old.edit(old.text))
        val failed = parsed().let { it.fill(it.draft).session }
        assertNotNull(failed.error)
        assertSame(failed, failed.edit(failed.text))
    }

    @Test fun `اختلاف مسافة وحدها إبطال حقيقي لا تطبيع صامت`() {
        val old = answered()
        val edited = old.edit(old.text + " ")
        assertEmptyDerived(edited)
        assertEquals(old.text + " ", edited.text)
    }

    @Test fun `التحليل بعد التعديل ينتج الوصف الجديد وحده`() {
        val old = answered()
        val s = old.edit("توفيت امرأة عن زوج وبنت").parse()
        assertTrue(s.answers.isEmpty())
        assertEquals(WasfSex.FEMALE, s.deceased)
        assertFalse(s.ready(old.draft))
        assertNull(s.fill(old.draft).fill)
        assertEquals(mapOf(Heir.HUSBAND to 1, Heir.DAUGHTER to 1), s.fill(s.draft).fill!!.counts)
        // غياب مبلغ جديد يظل غيابًا، فلا يفرض مسح المبلغ اليدوي.
        assertNull(s.fill(s.draft).fill!!.gross)
    }

    @Test fun `إعادة التحليل للنص نفسه لها هوية جديدة ولو تساوت المسودتان`() {
        val old = answered()
        val fresh = old.parse()
        assertEquals(old.draft, fresh.draft)
        assertNotSame(old.draft, fresh.draft)
        assertNotSame(old, fresh)
        assertFalse("المساواة المرجعية للجلسة تمنع إهمال النشر في سياسة Compose البنيوية", old == fresh)
        assertTrue(fresh.answers.isEmpty())
        assertFalse(fresh.ready(fresh.draft))
        assertFalse(fresh.ready(old.draft))
        assertSame(fresh, fresh.fill(old.draft).session)
        assertNull(fresh.fill(old.draft).fill)
    }

    @Test fun `جواب قديم بعد تحرير النص لا يعود إلى الجلسة`() {
        val old = parsed()
        val edited = old.edit("نص آخر")
        assertSame(edited, edited.answer(old.draft!!, 0, mapOf(Heir.FULL_BROTHER to 1)))
        assertEmptyDerived(edited)
    }

    @Test fun `جواب قديم بعد تحليل نص جديد لا يجيب سؤال التحليل الجديد`() {
        val old = parsed()
        val fresh = old.edit("توفي رجل عن أخ").parse()
        assertEquals(1, fresh.draft!!.asks.size)
        assertSame(fresh, fresh.answer(old.draft!!, 0, mapOf(Heir.PAT_BROTHER to 1)))
        assertTrue(fresh.answers.isEmpty())
    }

    @Test fun `جواب قديم بعد إعادة تحليل النص نفسه مرفوض`() {
        val old = parsed()
        val fresh = old.parse()
        assertEquals(old.draft, fresh.draft)
        assertSame(fresh, fresh.answer(old.draft!!, 0, mapOf(Heir.PAT_BROTHER to 1)))
        assertTrue(fresh.answers.isEmpty())
    }

    @Test fun `تغيير النص ثم إرجاعه لا يحيي المسودة القديمة`() {
        val old = answered()
        val back = old.edit("تغيير").edit(old.text)
        assertEmptyDerived(back)
        assertNull(back.fill(old.draft).fill)
        assertSame(back, back.answer(old.draft!!, 0, emptyMap()))
    }

    @Test fun `جواب الجنس وعلامة سؤاله ينتقلان معا`() {
        val s = parsed(sexQuestion)
        val d = s.draft!!
        val i = question(d, WasfAskCode.DECEASED_SEX)
        val answered = s.answerSex(d, i, WasfSex.FEMALE)
        assertEquals(WasfSex.FEMALE, answered.deceased)
        assertEquals(emptyMap<Heir, Int>(), answered.answers[i])
        assertFalse(i in s.answers)
    }

    @Test fun `جواب جنس قديم مرفوض بعد التحرير والتحليل المتكرر`() {
        val old = parsed(sexQuestion)
        val d = old.draft!!
        val i = question(d, WasfAskCode.DECEASED_SEX)
        val edited = old.edit("وصف جديد")
        assertSame(edited, edited.answerSex(d, i, WasfSex.FEMALE))
        assertNull(edited.deceased)
        val fresh = old.parse()
        assertEquals(d, fresh.draft)
        assertSame(fresh, fresh.answerSex(d, i, WasfSex.FEMALE))
        assertTrue(fresh.answers.isEmpty())
    }

    @Test fun `فهرس خارج الأسئلة ونوع جواب غير مناسب لا يغيران الجلسة`() {
        val s = parsed()
        val d = s.draft!!
        assertSame(s, s.answer(d, -1, emptyMap()))
        assertSame(s, s.answer(d, d.asks.size, emptyMap()))
        assertSame(s, s.answerSex(d, 0, WasfSex.FEMALE))
        val sex = parsed(sexQuestion)
        val sd = sex.draft!!
        assertSame(sex, sex.answer(sd, question(sd, WasfAskCode.DECEASED_SEX), emptyMap()))
        assertSame(sex, sex.answerSex(sd, -1, WasfSex.FEMALE))
        assertTrue(sex.answers.isEmpty())
    }

    @Test fun `خريطة الجواب تنسخ فلا يغيرها المتصل لاحقا`() {
        val s = parsed()
        val counts = mutableMapOf(Heir.FULL_BROTHER to 1)
        val answered = s.answer(s.draft!!, 0, counts)
        counts.clear()
        counts[Heir.SON] = 99
        assertEquals(mapOf(Heir.FULL_BROTHER to 1), answered.answers[0])
        assertEquals(1, answered.fill(answered.draft).fill!!.counts[Heir.FULL_BROTHER])
    }

    @Test fun `الملء قبل الإجابة يحتفظ بالمسودة ويستعمل خطأ التأكيد القائم`() {
        val s = parsed()
        val result = s.fill(s.draft)
        assertNull(result.fill)
        assertSame(s.draft, result.session.draft)
        assertEquals(Msg("faraid_mw_wasf_err_unanswered"), result.session.error)
        val answered = result.session.answer(s.draft!!, 0, mapOf(Heir.FULL_BROTHER to 1))
        val filled = answered.fill(s.draft)
        assertNotNull(filled.fill)
        assertNull(filled.session.error)
    }

    @Test fun `الجواب غير المقبول يبقى خاضعا لwasfFill الحقيقي`() {
        val s = parsed()
        val bad = s.answer(s.draft!!, 0, mapOf(Heir.SON to 1))
        val result = bad.fill(s.draft)
        assertNull(result.fill)
        assertEquals(Msg("faraid_mw_wasf_err_impossible"), result.session.error)
        assertSame(s.draft, result.session.draft)
    }

    @Test fun `نجاح الملء يستهلك المسودة ويرفض التكرار والجواب اللاحق`() {
        val s = answered()
        val result = s.fill(s.draft)
        assertNotNull(result.fill)
        val done = result.session
        assertEquals(s.text, done.text)
        assertNull(done.draft)
        assertTrue(done.answers.isEmpty())
        assertNull(done.deceased)
        assertEquals(listOf(Msg("faraid_mw_wasf_filled")), done.notes)
        assertSame(done, done.fill(s.draft).session)
        assertNull(done.fill(s.draft).fill)
        assertNull(done.fill(done.draft).fill)
        assertSame(done, done.answer(s.draft!!, 0, emptyMap()))
    }

    @Test fun `تعديل النص يمحو رسالة نجاح قديمة ونفس النص يحفظها`() {
        val s = parsed(known)
        val done = s.fill(s.draft).session
        assertTrue(done.notes.isNotEmpty())
        assertSame(done, done.edit(done.text))
        assertEmptyDerived(done.edit(done.text + " "))
    }

    @Test fun `تحليل جديد يمحو رسائل الخطأ والنجاح السابقة`() {
        val s = parsed()
        val failed = s.fill(s.draft).session
        assertNotNull(failed.error)
        assertNull(failed.parse().error)
        val ready = parsed(known)
        val done = ready.fill(ready.draft).session
        val next = done.parse()
        assertTrue(next.notes.isEmpty())
        assertNotNull(next.draft)
        assertTrue(next.ready(next.draft))
    }

    @Test fun `زر قديم لا يمحو خطأ حديثا من تحليل آخر`() {
        val old = parsed()
        val fresh = old.parse()
        val failed = fresh.fill(fresh.draft).session
        assertNotNull(failed.error)
        val late = failed.fill(old.draft)
        assertNull(late.fill)
        assertSame(failed, late.session)
        assertNotNull(late.session.error)
    }

    @Test fun `حارس المصدر يوصل الواجهة بالجلسة دون مسح النموذج عند التحرير`() {
        val root = generateSequence(File("").absoluteFile) { it.parentFile }
            .first { File(it, "settings.gradle.kts").exists() }
        val src = File(root, "app/src/main/kotlin/app/fiqhlab/MirathScreen.kt").readText()
        val setter = Regex("""set\(value\)\s*\{([^}]*)}""").find(src)!!.groupValues[1].trim()
        assertEquals("wasfSession = wasfSession.edit(value)", setter)
        assertTrue(src.contains("private var wasfSession by mutableStateOf(WasfSession())"))
        assertTrue(src.contains("state.fillFromWasf(d)"))
        assertTrue(src.contains("enabled = state.wasfReady(d)"))
        assertTrue(src.contains("state.answerWasfSex(d, i, it)"))
        assertFalse(Regex("""state\.answers\[.*?]\s*=""").containsMatchIn(src))
        assertFalse(Regex("""state\.deceased\s*=""").containsMatchIn(src))
        val fill = src.substringAfter("fun fillFromWasf(expected: WasfDraft?) {").substringBefore("\n    }")
        val guardAt = fill.indexOf("val fill = outcome.fill ?: return")
        val applyAt = fill.indexOf("counts.clear()")
        assertTrue("حارس الملء موجود قبل أي تطبيق على النموذج", guardAt >= 0 && applyAt >= 0 && guardAt < applyAt)
        assertFalse(fill.contains("result ="))
        assertTrue(fill.contains("fill.gross?.let { gross = it }"))
        assertTrue(fill.contains("fill.funeral?.let { funeral = it }"))
        assertTrue(fill.contains("fill.debts?.let { debts = it }"))
        val session = File(root, "app/src/main/kotlin/app/fiqhlab/WasfSession.kt").readText()
        assertFalse(session.contains("WasfParserEn"))
        assertFalse(session.contains("rememberSaveable"))
        assertFalse(session.contains("java.io"))
        assertFalse(session.contains("java.net"))
    }
}
