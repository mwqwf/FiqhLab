package app.fiqhlab.engine

import org.junit.Assert.*
import org.junit.Test

/** النسخة الملتبسة لا تختار آخر قيمة بصمت، ولو تساوى المفتاحان بعد فك الهروب. */
class BackupDuplicateKeysTest {
    private val skill = """{"m":0.5,"a":2,"e":{"err:a":3},"c":[1,5,100,null,1,0]}"""
    private val learner = """{"s":$skill}"""
    private fun backup(state: String = learner) =
        """{"v":1,"learner":$state,"lang":"ar","lens":"student","madhhab":null}"""
    private fun parse(text: String) = Backup.parse(text, setOf("ar", "en"), setOf("maliki"))
    private fun assertRejectedState(state: String) {
        assertThrows(state, IllegalArgumentException::class.java) { LearnerCodec.decode(state) }
        assertTrue(state, LearnerCodec.decodeOrEmpty(state).isEmpty())
        assertNull(state, parse(backup(state)))
    }

    @Test fun `تكرار حقول النسخة يرفض حتى مع تساوي القيم أو كون الأولى null`() {
        for (extra in listOf("\"v\":1", "\"learner\":{}", "\"lang\":\"en\"",
            "\"lens\":\"student\"", "\"madhhab\":\"maliki\"")) {
            val text = backup().dropLast(1) + ",$extra}"
            assertNull(text, parse(text))
        }
    }

    @Test fun `تكرار مهارة لا يستبدل الأولى ولا يقبل النسخة جزئيا`() {
        for (second in listOf(skill, skill.replace("0.5", "0.9"))) {
            assertRejectedState("""{"s":$skill,"s":$second}""")
        }
    }

    @Test fun `تكرار حقل مهارة يرفض بكل ترتيب حتى لو أخفى نوعا فاسدا`() {
        for (extra in listOf("\"m\":0.9", "\"a\":0", "\"e\":{}", "\"c\":[1,5,100,null,1,0]")) {
            assertRejectedState("""{"s":${skill.dropLast(1)},$extra}}""")
        }
        for (values in listOf("\"bad\",\"e\":{}", "{},\"e\":\"bad\"", "null,\"e\":{}")) {
            assertRejectedState("""{"s":${skill.replace("{\"err:a\":3}", values)}}""")
        }
    }

    @Test fun `تكرار نمط الخطأ لا يخفي عدادا أو يمحوه`() {
        for (values in listOf("3,\"err:a\":0", "3,\"err:a\":3", "-1,\"err:a\":0")) {
            assertRejectedState("""{"s":${skill.replace("\"err:a\":3", "\"err:a\":$values")}}""")
        }
    }

    @Test fun `المفاتيح المتكافئة بعد هروب Unicode مكررة في كل مستوى`() {
        assertNull(parse(backup().dropLast(1) + """, "\u006cearner":{}}"""))
        assertRejectedState("""{"s":$skill,"\u0073":$skill}""")
        assertRejectedState("""{"s":${skill.dropLast(1)},"\u0061":0}}""")
        assertRejectedState("""{"s":${skill.replace("\"err:a\":3", "\"err:a\":3,\"err:\\u0061\":0")}}""")
    }

    @Test fun `التكرار داخل كائن مهمل يرفض بدلا من قبول JSON ملتبس`() {
        assertNull(parse(backup().dropLast(1) + """, "extra":[{"x":null,"x":null}]}"""))
    }

    @Test fun `تكرار الاسم في كائنات مختلفة والمفتاح المهروب الفريد يبقيان صالحين`() {
        val state = """{"s":$skill,"other":$skill}"""
        assertEquals(setOf("s", "other"), LearnerCodec.decode(state).keys)
        val text = backup(state).replace("\"learner\"", "\"\\u006cearner\"")
        val snapshot = parse(text)!!
        assertEquals(2, snapshot.learner.size)
        assertEquals(snapshot, parse(Backup.write(snapshot)))
        assertTrue(parse(backup("{}"))!!.learner.isEmpty())
    }

    @Test fun `قارئ JSON العام يحتفظ بسلوكه السابق خارج مسار النسخ`() {
        val text = """{"x":null,"x":2}"""
        assertEquals(mapOf("x" to 2L), Json.parse(text))
        assertThrows(IllegalArgumentException::class.java) { Json.parseExactNumbers(text) }
    }
}
