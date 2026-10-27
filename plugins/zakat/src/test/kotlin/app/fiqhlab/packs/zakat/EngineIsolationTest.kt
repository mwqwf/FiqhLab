package app.fiqhlab.packs.zakat

import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * ⛔ INV-05: **المحرّكُ لا يعرف باباً بعينه.** حارسٌ يمنع أن يحمل `engine/` أيَّ سطرٍ خاصٍّ بالزكاة — لا
 * مفرداتِها اللاتينيّة في الشيفرة، ولا ألفاظَها العربيّة في التعليقات، ولا اعتماداً على هذه الحزمة.
 * منطقُ الباب يعيش هنا في `plugins/zakat`، والمحرّكُ يراه عبر `Evaluator`/`StepSolver` وحدهما.
 */
class EngineIsolationTest {

    /**
     * مفرداتٌ لاتينيّةٌ خاصّةٌ بالباب، بحدود المعرّفات: الصغيرةُ لا يسبقها حرف (`nisab` لا `maniSabab`)،
     * والمبدوءةُ بكبيرٍ تُصاد داخل المعرّف (`isZakat` · `ZakatPlugin`)، والكبيرةُ كلُّها لا يسبقها كبير.
     */
    private val words = listOf("zakat", "zakah", "nisab", "awsuq", "rikaz", "huliy", "baqar", "ghanam", "sadaqat",
        "bint_labun", "bint_makhad", "bintLabun", "bintMakhad", "hiqqa", "jadhaa", "musinna")
    private val latin = Regex(words.joinToString("|") { w ->
        "(?<![A-Za-z])$w|${w.replaceFirstChar { it.uppercase() }}|(?<![A-Z])${w.uppercase()}"
    })

    /** ألفاظٌ عربيّةٌ لا تحتمل غيرَ الباب (لا «حلي» فيصيد «محلي»، ولا «تبيع» فيصيد البيع). */
    private val arabic = Regex("""زكا[ةه]|الزكا[ةه]|النصاب|نصاب|أوسق|الركاز|ركاز|السائمة|سائمة|بنت مخاض|بنت لبون|حِقّة|جذعة|التبيع|مسنّة|مسنة|الفطرة|زكاة الفطر""")

    @Test fun `المحرك العام بلا سطر خاص بالزكاة`() = scan()

    private fun scan() {
        val engine = File(T.root(), "engine")
        val files = engine.walkTopDown()
            .filter { it.isFile && (it.extension == "kt" || it.extension == "kts") && "${File.separator}build${File.separator}" !in it.path }
            .toList()
        assertTrue("لا ملفّاتَ في المحرّك؟", files.size >= 10)
        val hits = mutableListOf<String>()
        for (f in files) f.readLines().forEachIndexed { i, line ->
            if (latin.containsMatchIn(line) || arabic.containsMatchIn(line) || ":plugins:zakat" in line || "packs.zakat" in line) {
                hits += "${f.relativeTo(engine)}:${i + 1}: ${line.trim()}"
            }
        }
        assertTrue("INV-05: المحرّكُ يحمل سطراً خاصّاً بالزكاة:\n" + hits.joinToString("\n"), hits.isEmpty())
    }

    @Test fun `الحارس يصيد ما وضع ليصيده`() {
        for (s in listOf("val nisab = 85", "object ZakatHelper", "fun isZakat()", "packs.zakat", "// نصاب الذهب", "زكاة الفطر", "BINT_LABUN", "NISAB_X")) {
            assertTrue(s, latin.containsMatchIn(s) || arabic.containsMatchIn(s))
        }
        for (s in listOf("مخزن الحزمة المثبّتة محلياً", "compatibility", "shartManiSabab", "لا تبيع إلا ما في الإصدار")) {
            assertTrue(s, !latin.containsMatchIn(s) && !arabic.containsMatchIn(s))
        }
    }
}
