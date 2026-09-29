package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.system.measureTimeMillis

/**
 * M6.8 أهدافُ الأداء — **المسارُ الحقيقيّ كاملاً** لا دوالُّه متفرّقة (2026-09-29).
 * `PerfTest` يقيس الفهرسة والبحث والتقييم على رسمٍ في الذاكرة؛ وهذا يقيس ما يدفعه المستخدم فعلاً:
 * فتحُ حزمةٍ من بايتاتها **مع تحقّق بصمتها** (SHA-256 مكتوبٌ بكوتلن نقيّة، فهو المشتبهُ الأوّل)،
 * وتحديثُها التفاضليّ بقطعٍ كثيرة، وبناءُ جلسة تدريب، وقراءةُ حالة متعلّمٍ كبيرة ونسخُها.
 *
 * الحزمة المولّدة **12,000 مسألة = 96 ألف كيان (18.2 م.ب)** — أضعافُ حزمة الفرائض المتوقّعة (258 مسألة
 * اليوم). والعتباتُ سخيّةٌ على JVM المكتب عمداً فلا ترفرف؛ مقصودُها كشفُ **انهيار الرتبة**
 * (تربيعيٌّ في حلقة) لا قياسُ هاتف. وقياسُ الجهاز الحقيقيّ يبقى لـTest Lab أو تقرير Play قبل الإطلاق.
 */
class PerfBudgetTest {

    private fun jsonl(masail: Int): String {
        val b = StringBuilder(masail * 1200)
        for (i in 0 until masail) {
            b.append("""{"entity":"Masala","id":"masala:m$i","bab_id":"bab:b${i % 40}","name_key":"text:m$i","variables":["var:v$i","var:w$i"]}""").append('\n')
            b.append("""{"entity":"Variable","id":"var:v$i","name_key":"text:v$i","type":"bool","role":"shart"}""").append('\n')
            b.append("""{"entity":"Variable","id":"var:w$i","name_key":"text:w$i","type":"bool","role":"mani"}""").append('\n')
            for (md in listOf("hanafi", "maliki")) {
                b.append("""{"entity":"Qawl","id":"qawl:m$i.$md","masala_id":"masala:m$i","madhhab":"$md","ruling":{"hukm":"WAJIB"},"claims":["claim:m$i.$md"]}""").append('\n')
                b.append("""{"entity":"DecisionTable","masala_id":"masala:m$i","source_scope":"$md","rows":[{"when":{"all":[{"var":"var:v$i","op":"eq","value":true},{"var":"var:w$i","op":"eq","value":false}]},"then":"WAJIB","qawl_id":"qawl:m$i.$md"},{"when":{"var":"var:v$i","op":"eq","value":false},"then":"MUBAH","qawl_id":"qawl:m$i.$md"}]}""").append('\n')
            }
            b.append("""{"entity":"Text","id":"text:m$i.ar","key":"text:m$i","owner_ref":"masala:m$i","kind":"name","lang":"ar","level":"student","body":"مسألة رقم $i في باب الطهارة والصلاة","provenance":"human","source_lang":"ar"}""").append('\n')
        }
        return b.toString()
    }

    private val masail = 12_000
    private val bytes = jsonl(masail).encodeToByteArray()
    private fun manifest(sha: String, version: Int = 1, chunks: List<PackChunk> = emptyList()) = Json.write(
        mapOf("id" to "big", "version" to version, "engine_min" to 1, "dev" to false, "sha256" to sha, "audit" to "none",
            "chunks" to chunks.map { mapOf("path" to it.path, "sha256" to it.sha256) }),
    )

    @Test fun `فتح حزمة كبيرة مع تحقق بصمتها دون الحد`() {
        val sha = Sha256.hex(bytes)
        var g: Graph? = null
        val ms = measureTimeMillis { g = PackLoader.load(manifest(sha), bytes).second }
        assertEquals(masail, g!!.of("Masala").size)
        assertTrue("فتح ${bytes.size / 1024} ك.ب (${masail} مسألة) استغرق $ms م.ث", ms < 8000)
        // وبصمةُ الحزمة وحدها — لو كانت تربيعيّةً لظهرت هنا قبل غيرها
        val shaMs = measureTimeMillis { Sha256.hex(bytes) }
        assertTrue("بصمة ${bytes.size / 1024} ك.ب استغرقت $shaMs م.ث", shaMs < 3000)
    }

    @Test fun `تحديث تفاضلي بمئتي قطعة لا ينزل إلا المتغير`() {
        val parts = bytes.toList().chunked(bytes.size / 200 + 1).map { it.toByteArray() }
        val chunks = parts.mapIndexed { i, p -> PackChunk("chunks/g.%03d".format(i), Sha256.hex(p)) }
        val remote = mapOf("manifest.json" to manifest(Sha256.hex(bytes), 2, chunks).encodeToByteArray()) +
            chunks.mapIndexed { i, c -> c.path to parts[i] }
        val store = object : PackStore {
            val m = HashMap<String, ByteArray>()
            override fun read(name: String) = m[name]
            override fun write(name: String, bytes: ByteArray) { m[name] = bytes }
            override fun delete(name: String) { m.remove(name) }
        }
        // القطع كلّها ما عدا واحدة موجودةٌ محلياً: التحديث يُنزّل قطعةً واحدة
        chunks.drop(1).forEachIndexed { i, c -> store.write(PackUpdater.chunkName(c), parts[i + 1]) }
        var r: UpdateResult? = null
        val ms = measureTimeMillis { r = PackUpdater.update(store, { remote[it] }) }
        assertEquals(UpdateResult.Outcome.UPDATED, r!!.outcome)
        assertEquals(1, r!!.fetchedChunks)
        assertTrue("تحديث ${chunks.size} قطعة استغرق $ms م.ث", ms < 8000)
    }

    @Test fun `بناء جلسة تدريب على حزمة كبيرة دون عتبة المحسوس`() {
        val g = Graph.fromJsonl(bytes.decodeToString())
        val ev = Evaluators()
        val ms = measureTimeMillis {
            repeat(20) { s ->
                val gen = ExerciseGen(g, ev, seed = s)
                val m = "masala:m${(s * 577) % masail}"
                val session = listOfNotNull(gen.hukmOnMatn(m, "maliki"), gen.facts(m, "hanafi"), gen.whatIf(m, "maliki"), gen.attribution(m))
                assertTrue(Levels.filter(session, "student").isNotEmpty())
            }
        }
        assertTrue("عشرون جلسة استغرقت $ms م.ث", ms < 3000)
    }

    @Test fun `حالة متعلم بخمسة آلاف مهارة تقرأ وتنسخ سريعا`() {
        val state = (0 until 5000).associate { i ->
            "skill:facts@masala:m$i" to LearnerState("skill:facts@masala:m$i", (i % 100) / 100.0,
                Card(1.0 + i % 7, 5.0, 20000L + i, 19990L, i % 9, i % 3), mapOf("err:missed_fact" to i % 4), i % 20)
        }
        val ms = measureTimeMillis {
            val text = Backup.write(Backup.Snapshot(state, "ar", "student", null))
            assertEquals(state, Backup.parse(text, setOf("ar"), emptySet())!!.learner)
        }
        assertTrue("نسخ 5000 مهارة واسترجاعها استغرقا $ms م.ث", ms < 3000)
    }
}
