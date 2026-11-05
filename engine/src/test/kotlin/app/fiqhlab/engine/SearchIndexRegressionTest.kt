package app.fiqhlab.engine

import org.junit.Assert.*
import org.junit.Test
import java.io.File
import kotlin.random.Random
import kotlin.system.measureNanoTime

/** مرجع خطي مستقل عن قوائم الفهرس الجديد؛ يحرس النتائج كاملةً وبترتيبها. */
class SearchIndexRegressionTest {
    private class LinearSearch(graph: Graph) {
        private class Doc(val ref: String, val lang: String, val words: Set<String>) {
            val extra = words.flatMapTo(HashSet()) { word ->
                listOf("وال", "فال", "بال", "كال", "لل", "ال", "و", "ف", "ب", "ل", "ك")
                    .filter { word.startsWith(it) && word.length - it.length >= 3 }
                    .map { word.substring(it.length) }
            } - words
        }
        private val docs = buildList {
            graph.of("Text").forEach { add(Doc(it.str("owner_ref"), it.str("lang"), Normalizer.tokens(it.str("body")).toSet())) }
            for (term in graph.of("Term").filterNot { it.str("id").startsWith("term:camp.") }) {
                add(Doc(term.str("id"), "*", (listOf(term.str("ar")) + term.strs("translit")).flatMap(Normalizer::tokens).toSet()))
                @Suppress("UNCHECKED_CAST")
                (term["gloss"] as? Map<String, String>)?.forEach { (lang, value) ->
                    add(Doc(term.str("id"), lang, Normalizer.tokens(value).toSet()))
                }
            }
        }
        fun search(query: String, lang: String?): List<String> {
            val words = Normalizer.tokens(query)
            if (words.isEmpty()) return emptyList()
            fun Set<String>.has(prefix: String) = any { it.startsWith(prefix) }
            return docs.asSequence().filter { lang == null || it.lang == lang || it.lang == "*" }
                .mapNotNull { doc ->
                    if (words.all { doc.words.has(it) || doc.extra.has(it) }) doc to words.all { doc.words.has(it) } else null
                }
                .sortedWith(compareBy({ !it.second }, { it.first.words.size }))
                .map { it.first.ref }.distinct().toList()
        }
    }

    private fun text(id: String, owner: String, body: String, lang: String = "ar"): Entity = mapOf(
        "entity" to "Text", "id" to id, "owner_ref" to owner, "lang" to lang, "body" to body,
    )
    private fun graph(vararg entities: Entity) = Graph.fromJsonl(entities.joinToString("\n", transform = Json::write))
    private val languages = listOf(null, "ar", "en", "fr", "zz", "*")
    private fun equivalent(g: Graph, queries: List<String>): Int {
        val before = LinearSearch(g)
        val after = SearchIndex(g)
        for (query in queries) for (lang in languages) {
            assertEquals("query=$query lang=$lang", before.search(query, lang), after.search(query, lang))
        }
        return queries.size * languages.size
    }

    @Test fun `الفراغ وحدود المعجم والبادئات المتداخلة وتكرار الكلمات`() {
        val g = graph(text("t:a", "a", "alpha alphabet beta"), text("t:b", "b", "alphabet"),
            text("t:c", "c", "beta gamma"), text("t:d", "d", "آخر نص"))
        equivalent(g, listOf("", "   ", "...", "a", "alpha", "alphabet", "alphabets", "z", "0", "آخر", "ن",
            "alpha alpha", "a alpha", "beta alpha", "alpha beta", "alpha missing", "alpha ALPHA"))
        assertTrue(SearchIndex(graph()).search("a").isEmpty())
    }

    @Test fun `استقرار التعادل وإزالة تكرار المالك بعد ترتيب الوثائق`() {
        val g = graph(text("t:1", "owner:z", "كتاب علم"), text("t:2", "owner:a", "كتاب نص"),
            text("t:3", "owner:z", "كتاب"), text("t:4", "owner:b", "والكتاب"),
            text("t:5", "owner:c", "الكتاب والكتاب كتاب"))
        assertEquals(listOf("owner:z", "owner:a", "owner:c", "owner:b"), SearchIndex(g).search("كتاب"))
        equivalent(g, listOf("ك", "كتاب", "علم", "الكتاب", "كتاب كتاب", "كتاب علم", "وال"))
    }

    @Test fun `تجتمع كلمات السؤال في وثيقة واحدة لا في نصوص المالك المختلفة`() {
        val g = graph(text("t:1", "same", "alpha", "en"), text("t:2", "same", "beta", "en"),
            text("t:3", "both", "alpha beta", "en"), text("t:4", "arabic", "alpha beta"))
        assertEquals(listOf("both"), SearchIndex(g).search("alpha beta", "en"))
        equivalent(g, listOf("alpha beta", "alpha", "beta", "al be"))
    }

    @Test fun `المصطلح العام والنقحرة والترجمة واستبعاد أسماء المعسكرات`() {
        val g = graph(text("t:a", "arabic", "صلاة الصبح"), text("t:e", "english", "morning prayer", "en"),
            mapOf("entity" to "Term", "id" to "term:prayer", "ar" to "الصلاة", "translit" to listOf("ṣalāt", "salah"),
                "gloss" to mapOf("en" to "prayer", "fr" to "prière")),
            mapOf("entity" to "Term", "id" to "term:camp.hidden", "ar" to "معسكر خفي", "gloss" to mapOf("en" to "hidden")))
        equivalent(g, listOf("صلاة", "الصَّلاة", "sal", "ṣalāt", "SALA", "pr", "prière", "hidden", "معسكر", "صلاة الصبح"))
        assertEquals(listOf("term:prayer"), SearchIndex(g).search("sal", "zz"))
        assertTrue(SearchIndex(g).search("hidden").isEmpty())
    }

    @Test fun `تفاضل مولد حتمي متعدد اللغات والمالكين والبادئات`() {
        val random = Random(20261105)
        val words = listOf("كتاب", "والكتاب", "الكتاب", "بالكتاب", "ولد", "الله", "ميراث", "السدس", "سدس", "alpha", "alphabet", "beta", "ṣalāt", "prière", "benefit", "١٢", "漢字")
        val rows = (0 until 240).map { n -> text("t:$n", "owner:${n % 67}",
            (0 until random.nextInt(0, 9)).joinToString(" ") { words.random(random) }, listOf("ar", "en", "fr").random(random)) }
        val queries = words.flatMap { word -> (1..word.length).map { word.take(it) } } + (0 until 200).map {
            List(random.nextInt(1, 4)) { words.random(random).let { word -> word.take(random.nextInt(1, word.length + 1)) } }.joinToString(" ")
        }
        equivalent(graph(*rows.toTypedArray()), queries)
    }

    @Test fun `البادئة الكثيفة ترجع للمسح المباشر مع السوابق وترتيب اللغة`() {
        val rows = (0 until 80).map { n -> text("dense:$n", "owner:${n % 23}",
            (0 until 30).joinToString(" ") { "alpha${n}word$it والكتاب${n}لفظ$it" },
            if (n % 2 == 0) "ar" else "en") }
        equivalent(graph(*rows.toTypedArray()), listOf("a", "alpha", "كتاب", "الكتاب", "والكتاب",
            "a كتاب", "alpha7", "كتاب7", "alpha missing", "a alpha", "a a"))
    }

    private fun packGraphs(): List<Pair<String, Graph>> {
        val packs = File("../packs").listFiles().orEmpty()
            .filter { it.isDirectory && File(it, "graph.jsonl").isFile }.sortedBy { it.name }
        assertTrue("يلزم حزمتان مختلفتان على الأقل", packs.size >= 2)
        return packs.map { it.name to Graph.fromJsonl(File(it, "graph.jsonl").readText()) }
    }

    @Suppress("UNCHECKED_CAST")
    private fun fixtureQueries(kind: String): List<String> =
        (Json.parse(File("../qa/fixtures/search/queries.json").readText()) as Map<String, List<String>>).getValue(kind)

    @Test fun `الحزم المشحونة والرسم المدموج يحافظان على النتائج كاملة`() {
        val graphs = packGraphs()
        var comparisons = 0
        for ((name, g) in graphs + ("merged" to Graph.merge(graphs.map { it.second }))) {
            val tokens = g.of("Text").flatMap { Normalizer.tokens(it.str("body")) }.distinct().sorted()
            val sampled = tokens.filterIndexed { index, _ -> index % maxOf(1, tokens.size / 80) == 0 }.take(80)
            val queries = fixtureQueries("comparison") +
                sampled.flatMap { listOf(it, it.take(maxOf(1, it.length / 2))) } + sampled.chunked(2).map { it.joinToString(" ") }
            comparisons += equivalent(g, queries)
            println("SEARCH_EQUIVALENCE pack=$name comparisons=${queries.size * languages.size}")
        }
        println("SEARCH_EQUIVALENCE total=$comparisons")
    }

    /** قياس تشخيصي اختياري على JVM؛ ليس معيار جهاز حقيقي ولا بوابة زمن هشة للاختبارات. */
    @Test fun `قياس محلي اختياري للبحث والبناء`() {
        if (System.getenv("FIQHLAB_SEARCH_BENCHMARK") != "1") return
        val g = Graph.merge(packGraphs().map { it.second })
        val oldBuild = ArrayList<Long>(); val newBuild = ArrayList<Long>()
        repeat(7) {
            oldBuild += measureNanoTime { LinearSearch(g) }
            newBuild += measureNanoTime { SearchIndex(g) }
        }
        val old = LinearSearch(g); val new = SearchIndex(g)
        val queries = fixtureQueries("benchmark")
        queries.forEach { assertEquals(it, old.search(it, null), new.search(it, null)) }
        var total = 0
        repeat(4) { for (q in queries) { total += old.search(q, null).size; total += new.search(q, null).size } }
        val oldTimes = ArrayList<Long>(); val newTimes = ArrayList<Long>()
        repeat(21) { round ->
            fun oldRound() = measureNanoTime { for (q in queries) total += old.search(q, null).size }
            fun newRound() = measureNanoTime { for (q in queries) total += new.search(q, null).size }
            if (round % 2 == 0) { oldTimes += oldRound(); newTimes += newRound() }
            else { newTimes += newRound(); oldTimes += oldRound() }
        }
        fun List<Long>.medianMs() = sorted()[size / 2] / 1_000_000.0
        println("SEARCH_BENCHMARK queries=${queries.size} oldMedianMs=${oldTimes.medianMs()} newMedianMs=${newTimes.medianMs()} oldBuildMedianMs=${oldBuild.medianMs()} newBuildMedianMs=${newBuild.medianMs()} checksum=$total")
    }
}
