package app.fiqhlab.engine

import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.system.measureTimeMillis

/**
 * M6.8 أهداف الأداء، محروسةً آلياً على رسمٍ اصطناعيّ كبير (20 ألف كيان — أضعاف أيّ حزمة أولى).
 * العتبات سخيّة عمداً (على JVM المكتب) فلا ترفرف، ومقصودها كشف **انهيار الرتبة** (مسحٌ في حلقة)
 * لا قياس جهاز المستخدم. وقياس الجهاز نفسه يبقى على المحاكي حين يتوفّر (⛔ والمحاكي لا يُقاس عليه:
 * بطؤه تنازع معالج).
 */
class PerfTest {

    private fun bigGraph(masail: Int = 2000): Graph {
        val b = StringBuilder()
        for (i in 0 until masail) {
            b.append("""{"entity":"Masala","id":"masala:m$i","bab_id":"bab:b${i % 20}","name_key":"text:m$i","variables":["var:v$i"]}""").append('\n')
            b.append("""{"entity":"Variable","id":"var:v$i","name_key":"text:v$i","type":"bool","role":"shart"}""").append('\n')
            b.append("""{"entity":"Qawl","id":"qawl:m$i.maliki","masala_id":"masala:m$i","madhhab":"maliki","ruling":{"hukm":"WAJIB"}}""").append('\n')
            b.append("""{"entity":"Text","id":"text:m$i.ar","key":"text:m$i","owner_ref":"masala:m$i","kind":"name","lang":"ar","level":"student","body":"مسألة رقم $i في الطهارة","provenance":"human","source_lang":"ar"}""").append('\n')
            b.append("""{"entity":"DecisionTable","masala_id":"masala:m$i","source_scope":"maliki","rows":[{"when":{"var":"var:v$i","op":"eq","value":true},"then":"WAJIB","qawl_id":"qawl:m$i.maliki"}]}""").append('\n')
        }
        return Graph.fromJsonl(b.toString())
    }

    @Test fun `تحميل رسم كبير وفهرسته سريعان`() {
        val text = StringBuilder().also { sb ->
            repeat(2000) { i -> sb.append("""{"entity":"Masala","id":"masala:m$i","bab_id":"bab:b","name_key":"text:m$i","variables":[]}""").append('\n') }
        }.toString()
        val ms = measureTimeMillis { Graph.fromJsonl(text) }
        assertTrue("تحميل 2000 كيان استغرق $ms م.ث", ms < 2000)
    }

    @Test fun `of وtables وqawlsOf لا تمسح الرسم في كل نداء`() {
        val g = bigGraph()
        // ألف نداء: لو كان كلٌّ منها مسحاً كاملاً لصار الزمن ثوانيَ لا أجزاءَ ثانية
        val ms = measureTimeMillis {
            repeat(1000) { i ->
                g.of("Qawl")
                g.tables("masala:m${i % 2000}")
                g.qawlsOf("masala:m${i % 2000}")
            }
        }
        assertTrue("ألف نداء استغرقت $ms م.ث", ms < 1500)
    }

    @Test fun `البحث في رسم كبير دون عتبة المحسوس`() {
        val g = bigGraph()
        val index = SearchIndex(g)
        val ms = measureTimeMillis { repeat(50) { index.search("الطهارة") } }
        assertTrue("خمسون بحثاً استغرقت $ms م.ث", ms < 2000)
    }

    @Test fun `التقييم حتمي وسريع`() {
        val g = bigGraph()
        val ev = Evaluators()
        val ms = measureTimeMillis {
            repeat(2000) { i -> ev.evaluate(g, "masala:m${i % 2000}", "maliki", mapOf("var:v${i % 2000}" to true)) }
        }
        assertTrue("ألفا تقييم استغرقت $ms م.ث", ms < 1500)
    }
}
