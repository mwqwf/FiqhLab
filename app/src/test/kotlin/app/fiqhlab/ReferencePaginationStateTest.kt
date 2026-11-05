package app.fiqhlab

import org.junit.Assert.*
import org.junit.Test

class ReferencePaginationStateTest {
    @Test fun `البداية بثلاثين ثم دفعات حتى النتيجة الأخيرة`() {
        val state = ReferencePosition("query")
        assertEquals(30, state.visibleResultLimit)
        state.showMore(65)
        assertEquals(60, state.visibleResultLimit)
        state.showMore(65)
        assertEquals(65, state.visibleResultLimit)
        repeat(10) { state.showMore(65) }
        assertEquals(65, state.visibleResultLimit)
    }

    @Test fun `الحدود الثلاثون وما بعدها والطلبات التي لا تزيد شيئاً`() {
        for (total in listOf(-1, 0, 1, 29, 30)) {
            val state = ReferencePosition()
            state.showMore(total)
            assertEquals(30, state.visibleResultLimit)
        }
        val state = ReferencePosition()
        state.showMore(31)
        assertEquals(31, state.visibleResultLimit)
        state.showMore(0)
        assertEquals(31, state.visibleResultLimit)
    }

    @Test fun `كتابة الاستعلام نفسه تحفظ الدفعة وتغييره يصفرها`() {
        val state = ReferencePosition("قديم")
        state.showMore(100)
        state.query = "قديم"
        assertEquals(60, state.visibleResultLimit)
        state.query = "جديد"
        assertEquals("جديد", state.query)
        assertEquals(30, state.visibleResultLimit)
        state.showMore(100)
        state.query = ""
        assertEquals(30, state.visibleResultLimit)
    }

    @Test fun `كل سياق يحتفظ بدفعته وحده ولا قفزة إلى نهاية مجموعة كبيرة`() {
        val first = ReferencePosition("سؤال")
        val second = ReferencePosition("سؤال")
        first.showMore(Int.MAX_VALUE)
        assertEquals(60, first.visibleResultLimit)
        assertEquals(30, second.visibleResultLimit)
        first.showMore(Int.MAX_VALUE)
        assertEquals(90, first.visibleResultLimit)
    }
}
