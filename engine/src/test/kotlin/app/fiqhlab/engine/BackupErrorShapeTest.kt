package app.fiqhlab.engine

import org.junit.Assert.*
import org.junit.Test

/** لا يُساوى فساد حقل الأخطاء بغيابه في الصيغ المقبولة سابقاً. */
class BackupErrorShapeTest {
    private val wrongShapes = listOf("\"bad\"", "[]", "[1]", "7", "0.5", "true", "false")
    private val expected = LearnerState("s", 0.5, Card(1.0, 5.0, 100, null, 1, 0), attempts = 2)
    private fun skill(errors: String?) =
        """{"m":0.5,"a":2,${errors?.let { "\"e\":$it," } ?: ""}"c":[1.0,5.0,100,null,1,0]}"""
    private fun learner(errors: String?) = """{"s":${skill(errors)}}"""
    private fun backup(learner: String) =
        """{"v":1,"learner":$learner,"lang":"en","lens":"advanced","madhhab":"maliki"}"""
    private fun parse(learner: String) = Backup.parse(backup(learner), setOf("ar", "en"), setOf("maliki"))

    @Test fun `غياب الأخطاء وnull والخريطة الفارغة تبقى متوافقة`() {
        for (errors in listOf(null, "null", "{}")) {
            val states = mapOf("s" to expected)
            assertEquals(states, LearnerCodec.decode(learner(errors)))
            assertEquals(states, LearnerCodec.decodeOrEmpty(learner(errors)))
            assertEquals(Backup.Snapshot(states, "en", "advanced", "maliki"), parse(learner(errors)))
        }
    }

    @Test fun `الخريطة الصحيحة تحفظ الأنماط والعدادات عند حدود Int`() {
        val errors = mapOf("err:zero" to 0, "err:a" to 9, "err:max" to Int.MAX_VALUE)
        val states = mapOf("s" to expected.copy(errors = errors))
        val json = learner("""{"err:zero":0,"err:a":9.0,"err:max":2147483647}""")
        assertEquals(states, LearnerCodec.decode(json))
        val snapshot = parse(json)!!
        assertEquals(states, snapshot.learner)
        assertEquals(snapshot, Backup.parse(Backup.write(snapshot), setOf("ar", "en"), setOf("maliki")))
    }

    @Test fun `فك الحالة يرفض كل نوع أخطاء غير خريطة أو null`() {
        for (errors in wrongShapes) {
            assertThrows(errors, IllegalArgumentException::class.java) { LearnerCodec.decode(learner(errors)) }
        }
    }

    @Test fun `النسخة ذات نوع أخطاء فاسد ترفض قبل الاسترجاع`() {
        for (errors in wrongShapes) assertNull(errors, parse(learner(errors)))
    }

    @Test fun `القراءة الآمنة لا تعيد مهارة ناقصة من حالة مختلطة`() {
        for (errors in wrongShapes) {
            for (mixed in mixedStates(errors)) {
                assertTrue(errors, LearnerCodec.decodeOrEmpty(mixed).isEmpty())
            }
        }
    }

    @Test fun `النسخة المختلطة ترفض كلها بغض النظر عن ترتيب المهارات`() {
        for (errors in wrongShapes) {
            for (mixed in mixedStates(errors)) {
                assertThrows(errors, IllegalArgumentException::class.java) { LearnerCodec.decode(mixed) }
                assertNull(errors, parse(mixed))
            }
        }
    }

    private fun mixedStates(errors: String): List<String> {
        val valid = """"valid":${skill("{\"err:kept\":3}")}"""
        val invalid = """"invalid":${skill(errors)}"""
        return listOf("{$valid,$invalid}", "{$invalid,$valid}")
    }

    @Test fun `تحقق مفاتيح الأخطاء وعداداتها لا يضعف`() {
        for (count in listOf("null", "\"3\"", "true", "[]", "{}", "-1", "0.5", "2147483648", "1E100")) {
            val json = learner("""{"err:a":$count}""")
            assertThrows(count, IllegalArgumentException::class.java) { LearnerCodec.decode(json) }
            assertNull(count, parse(json))
            assertTrue(count, LearnerCodec.decodeOrEmpty(json).isEmpty())
        }
        // مفاتيح JSON نصية دائماً؛ نفحص حدّ الاستدعاء الداخلي مباشرة.
        val state = mapOf("m" to 0.5, "a" to 2, "e" to mapOf(1 to 3), "c" to listOf(1.0, 5.0, 100, null, 1, 0))
        assertThrows(IllegalArgumentException::class.java) { LearnerCodec.fromJson(mapOf("s" to state)) }
    }

    @Test fun `نسخة v1 السابقة تحفظ عداداتها وسائر حالتها`() {
        val old = """{"v":1,"learner":{"skill:facts@masala:x":{"m":0.5,"a":2,"e":{"err:a":1},"c":[1.0,5.0,100,null,1,0]}},"lang":"ar","lens":"student","madhhab":null}"""
        val snapshot = Backup.parse(old, setOf("ar", "en"), emptySet())!!
        assertEquals(Backup.Snapshot(mapOf("skill:facts@masala:x" to
            expected.copy(skill = "skill:facts@masala:x", errors = mapOf("err:a" to 1))),
            "ar", "student", null), snapshot)
        assertEquals(snapshot, Backup.parse(Backup.write(snapshot), setOf("ar", "en"), emptySet()))
    }
}
