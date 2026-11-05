package app.fiqhlab

import org.junit.Assert.*
import org.junit.Test

/** حارس الجلسة وحده: الاختبار الموازي للشاشة يثبت ربطه بالفعل الحقيقي والتخزين. */
class FaraidAnswerSessionTest {
    @Test fun repeatedSubmitRunsTheEntireRecordingBlockOnlyOnce() {
        val session = FaraidAnswerSession(7) { true }
        var records = 0
        assertTrue(session.submit(7) { records++; listOf("خطأ") })
        assertFalse(session.submit(7) { records++; emptyList() })
        assertEquals(1, records); assertEquals(listOf("خطأ"), session.result)
    }

    @Test fun nextCannotSkipUnansweredOrAdvanceTwiceOrActOnANewerCorrection() {
        val session = FaraidAnswerSession(7) { true }
        assertFalse(session.next(7)); assertEquals(7, session.seed)
        assertTrue(session.submit(7) { emptyList() })
        assertTrue(session.next(7)); assertFalse(session.next(7)); assertFalse(session.next(8))
        assertEquals(8, session.seed); assertNull(session.result)
        assertFalse(session.submit(7) { fail("قُبل التصحيح القديم"); emptyList() })
        assertTrue(session.submit(8) { listOf("خطأ") })
        assertFalse(session.next(7)); assertEquals(8, session.seed); assertEquals(listOf("خطأ"), session.result)
        assertTrue(session.next(8)); assertEquals(9, session.seed)
    }

    @Test fun closedAndInvalidContextRejectBothActionsWithoutExecutingWrites() {
        var current = true
        val session = FaraidAnswerSession(1) { current }
        current = false
        assertFalse(session.submit(1) { fail("استُدعي تسجيل سياق منتهٍ"); emptyList() })
        assertFalse(session.next(1))
        current = true
        assertTrue(session.submit(1) { emptyList() })
        current = false
        assertFalse(session.next(1)); assertEquals(1, session.seed)
        session.close(); session.close(); current = true
        assertFalse(session.next(1)); assertFalse(session.submit(1) { emptyList() })
    }

    @Test fun reentrantActionsCannotRunInsideTheRecordingBlock() {
        val session = FaraidAnswerSession(4) { true }
        assertTrue(session.submit(4) {
            assertFalse(session.submit(4) { fail("تكرر التسجيل أثناء الحفظ"); emptyList() })
            assertFalse(session.next(4))
            emptyList()
        })
        assertEquals(4, session.seed); assertEquals(emptyList<String>(), session.result)
    }
}
