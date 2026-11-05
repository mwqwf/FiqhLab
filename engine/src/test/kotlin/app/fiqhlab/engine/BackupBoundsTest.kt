package app.fiqhlab.engine

import org.junit.Assert.*
import org.junit.Test

/** حدود الاسترجاع والمتابعة: النسخة الصالحة لا تفسد عند أول تمرين بعدها. */
class BackupBoundsTest {
    private fun stored(due: String, last: String = "null", count: String = "1") =
        """{"s":{"m":0.5,"a":$count,"e":{"err:a":$count},"c":[1.0,5.0,$due,$last,$count,$count]}}"""

    @Test fun `حدا Long الصحيحان يسترجعان بلا تقريب`() {
        val text = stored(Long.MAX_VALUE.toString(), Long.MIN_VALUE.toString())
        val states = LearnerCodec.decode(text)
        assertEquals(Long.MAX_VALUE, states.getValue("s").card.due)
        assertEquals(Long.MIN_VALUE, states.getValue("s").card.lastReview)
        assertEquals(states, LearnerCodec.decode(LearnerCodec.encode(states)))
    }

    @Test fun `أيام عشرية صحيحة داخل Long مقبولة وخارجه مرفوضة`() {
        assertEquals(3L, LearnerCodec.decode(stored("3.0")).getValue("s").card.due)
        assertEquals(Long.MIN_VALUE, LearnerCodec.decode(stored("-9.223372036854775808E18")).getValue("s").card.due)
        assertEquals(9223372036854775000L, LearnerCodec.decode(stored("9.223372036854775E18")).getValue("s").card.due)
        for (bad in listOf("9.223372036854776E18", "-9.223372036854776E18", "1E100", "-1E100", "1E400", "3.5")) {
            assertTrue(bad, LearnerCodec.decodeOrEmpty(stored(bad)).isEmpty())
            assertTrue(bad, LearnerCodec.decodeOrEmpty(stored("0", bad)).isEmpty())
            val backup = """{"v":1,"learner":${stored(bad)},"lang":"ar","lens":"student","madhhab":null}"""
            assertNull(bad, Backup.parse(backup, setOf("ar"), emptySet()))
        }
    }

    @Test fun `العدد العشري يحفظ كل أرقام Long ولا يخفي كسرا صغيرا`() {
        for (n in listOf(Long.MIN_VALUE, Long.MIN_VALUE + 1, Long.MAX_VALUE, Long.MAX_VALUE - 1, 9223372036854774783L)) {
            assertEquals(n, LearnerCodec.decode(stored("$n.0")).getValue("s").card.due)
        }
        for (bad in listOf("-9223372036854775809.0", "9223372036854775808.0", "3.0000000000000001", "2147483647.0000000001")) {
            assertTrue(bad, LearnerCodec.decodeOrEmpty(stored(bad)).isEmpty())
            assertTrue(bad, LearnerCodec.decodeOrEmpty(stored("0", count = bad)).isEmpty())
        }
        assertEquals(3L, LearnerCodec.decode(stored("30E-1")).getValue("s").card.due)
        assertEquals(0L, LearnerCodec.decode(stored("0E999999999999999999999999999")).getValue("s").card.due)
        assertTrue(LearnerCodec.decodeOrEmpty(stored("1E999999999999999999999999999")).isEmpty())
        assertTrue(Json.parse("3.0") is Double)
    }

    @Test fun `رفض عداد خارج Int لا يحفظ بقية النسخة جزئيا`() {
        for (bad in listOf("-1", "2147483648", "2147483648.0", "1E100", "1.5")) {
            assertTrue(bad, LearnerCodec.decodeOrEmpty(stored("1", count = bad)).isEmpty())
        }
        val valid = LearnerCodec.encode(mapOf("valid" to LearnerState("valid")))
        val mixed = valid.dropLast(1) + "," + stored("1E100").drop(1)
        assertTrue(LearnerCodec.decodeOrEmpty(mixed).isEmpty())
    }

    @Test fun `العدادات عند السقف لا تلتف إلى السالب بعد الاسترجاع`() {
        var st = LearnerCodec.decode(stored("0", "0", Int.MAX_VALUE.toString())).getValue("s")
        repeat(3) {
            st = LearnerModel.update(st, Grade(false, 0.0, listOf("err:a", "err:a")), 1)
            assertEquals(Int.MAX_VALUE, st.attempts)
            assertEquals(Int.MAX_VALUE, st.card.reps)
            assertEquals(Int.MAX_VALUE, st.card.lapses)
            assertEquals(Int.MAX_VALUE, st.errors["err:a"])
            assertEquals(mapOf("s" to st), LearnerCodec.decode(LearnerCodec.encode(mapOf("s" to st))))
        }
    }

    @Test fun `العدادات تزداد مرة إلى السقف ثم تثبت`() {
        val st = LearnerCodec.decode(stored("0", "0", (Int.MAX_VALUE - 1).toString())).getValue("s")
        val updated = LearnerModel.update(st, Grade(false, 0.0, listOf("err:a")), 1)
        assertEquals(Int.MAX_VALUE, updated.attempts)
        assertEquals(Int.MAX_VALUE, updated.card.reps)
        assertEquals(Int.MAX_VALUE, updated.card.lapses)
        assertEquals(Int.MAX_VALUE, updated.errors["err:a"])
    }

    @Test fun `استحقاق قرب سقف Long لا يعود إلى الماضي`() {
        for (today in listOf(Long.MAX_VALUE - 1, Long.MAX_VALUE)) for (rating in 1..4) {
            val card = Fsrs.review(Card(), rating, today)
            assertTrue(card.due >= today)
            assertEquals(Long.MAX_VALUE, card.due)
        }
        assertEquals(Long.MIN_VALUE + 1, Fsrs.review(Card(), 1, Long.MIN_VALUE).due)
    }

    @Test fun `فرق الأيام يحفظ يوما واحدا عند الحدين ولا يفيض بينهما`() {
        assertEquals(1.0, Fsrs.elapsedDays(Long.MAX_VALUE, Long.MAX_VALUE - 1), 0.0)
        assertEquals(1.0, Fsrs.elapsedDays(Long.MIN_VALUE + 1, Long.MIN_VALUE), 0.0)
        assertEquals(0.0, Fsrs.elapsedDays(Long.MIN_VALUE, Long.MAX_VALUE), 0.0)
        assertTrue(Fsrs.elapsedDays(Long.MAX_VALUE, Long.MIN_VALUE) > Long.MAX_VALUE.toDouble())
        val st = LearnerState("s", 1.0, Card(1.0, 5.0, 0, Long.MIN_VALUE, 2), attempts = 2)
        assertTrue(LearnerMap.current(st, Long.MAX_VALUE) < 0.001)
        assertTrue(Fsrs.review(st.card, 3, Long.MAX_VALUE).stability > st.card.stability)
    }

    @Test fun `ثبات صفري مع مراجعات يستأنف بحالة قابلة للنسخ لا NaN`() {
        for (today in listOf(0L, 1L, Long.MAX_VALUE)) for (rating in 1..4) {
            val original = LearnerState("s", 0.5, Card(0.0, 5.0, 0, 0, 3, 1), attempts = 3)
            val restored = LearnerCodec.decode(LearnerCodec.encode(mapOf("s" to original))).getValue("s")
            val card = Fsrs.review(restored.card, rating, today)
            assertTrue(card.stability.isFinite() && card.stability > 0.0)
            assertTrue(card.difficulty.isFinite())
            assertEquals(4, card.reps)
            assertEquals(if (rating == 1) 2 else 1, card.lapses)
            val states = mapOf("s" to restored.copy(card = card))
            assertEquals(states, LearnerCodec.decode(LearnerCodec.encode(states)))
        }
        assertEquals(1.0, Fsrs.retrievability(0.0, 0.0), 0.0)
        assertEquals(0.0, Fsrs.retrievability(1.0, 0.0), 0.0)
    }
}
