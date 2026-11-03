package app.fiqhlab.packs.faraid

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import java.io.File
import java.lang.reflect.Modifier
import java.math.BigInteger

/**
 * MW.6 · المحلِّلُ الحتميّ للوصف الحرّ على مدوّنته `qa/fixtures/faraid_nlu/corpus.jsonl`.
 *
 * **الحقول المقيسة:** جنسُ المتوفّى، وكلُّ وارثٍ بعدده، والتركة، والدَّين، والوصية (مبلغاً
 * وكسراً)، ومؤنُ التجهيز، والعملة. **الدقّة** = ما مُلئ صحيحاً ÷ كلّ ما مُلئ (شرطُها 100٪: لا
 * ملءَ خاطئ قطّ)، و**الاسترجاع** = ما مُلئ صحيحاً ÷ حقولِ المتوقَّع (شرطُه ≥90٪ — P-015 §هـ(٢)).
 * وكلُّ سؤالٍ متوقَّع يجب أن يُسأل (لا يُملأ الغامضُ صامتاً).
 */
class WasfParserTest {

    private data class Gold(
        val id: String, val src: String, val text: String, val deceased: WasfSex?, val heirs: Map<Heir, Int>, val asks: List<WasfAskCode>,
        val money: Map<String, String?>,
    )

    private fun root(): File =
        generateSequence(File("").absoluteFile) { it.parentFile }.first { File(it, "settings.gradle.kts").exists() }

    /** قارئ JSONL صغير يكفي هذا الملف (لا اعتمادات في الحزمة). */
    private fun parse(line: String): Gold {
        fun raw(key: String): String? {
            val m = Regex("\"$key\"\\s*:\\s*(null|\"((?:[^\"\\\\]|\\\\.)*)\"|-?\\d+)").find(line) ?: return null
            return when {
                m.groupValues[1] == "null" -> null
                m.groupValues[1].startsWith("\"") -> m.groupValues[2]
                else -> m.groupValues[1]
            }
        }
        val heirsBody = Regex("\"heirs\"\\s*:\\s*\\{([^}]*)}").find(line)!!.groupValues[1]
        val heirs = Regex("\"([A-Z_]+)\"\\s*:\\s*(\\d+)").findAll(heirsBody).associate { Heir.valueOf(it.groupValues[1]) to it.groupValues[2].toInt() }
        val asksBody = Regex("\"asks\"\\s*:\\s*\\[([^]]*)]").find(line)!!.groupValues[1]
        val asks = Regex("\"([A-Z_]+)\"").findAll(asksBody).map { WasfAskCode.valueOf(it.groupValues[1]) }.toList()
        return Gold(
            id = raw("id")!!, src = raw("src")!!, text = raw("text")!!, deceased = raw("deceased")?.let { WasfSex.valueOf(it) }, heirs = heirs, asks = asks,
            money = listOf("estate", "debt", "bequest", "bequest_share", "funeral", "currency").associateWith { raw(it) },
        )
    }

    private fun corpus(name: String = "corpus.jsonl"): List<Gold> = File(root(), "qa/fixtures/faraid_nlu/$name")
        .readLines().filter { it.isNotBlank() }.map(::parse)

    /** الحقولُ المملوءة من المسودّة بصيغةٍ تُقارن بالمتوقَّع. */
    private fun filled(d: WasfDraft): Map<String, String> = buildMap {
        d.deceased?.let { put("deceased", it.name) }
        d.heirs.forEach { (h, n) -> put("heir:$h", n.toString()) }
        d.estate?.let { put("estate", it.units.toString()) }
        d.debt?.let { put("debt", it.units.toString()) }
        d.bequest?.let { put("bequest", it.units.toString()) }
        d.bequestShare?.let { put("bequest_share", "${it.first}/${it.second}") }
        d.funeral?.let { put("funeral", it.units.toString()) }
        listOfNotNull(d.estate, d.debt, d.bequest, d.funeral).firstNotNullOfOrNull { it.currency }?.let { put("currency", it.name) }
    }

    private fun expected(g: Gold): Map<String, String> = buildMap {
        g.deceased?.let { put("deceased", it.name) }
        g.heirs.forEach { (h, n) -> put("heir:$h", n.toString()) }
        g.money.forEach { (k, v) -> if (v != null) put(k, v) }
    }

    @Test fun `المدوّنة ≥200 صيغة بمعرّفاتٍ فريدة`() = listOf("corpus.jsonl", "books.jsonl", "corpus_en.jsonl").forEach(::checkSize)

    private fun checkSize(name: String) {
        val all = corpus(name)
        assertTrue("المدوّنة $name صغيرة: ${all.size}", all.size >= 200)
        assertEquals(all.size, all.map { it.id }.toSet().size)
        assertEquals(all.size, all.map { it.text }.toSet().size)
    }

    // ⛔ الجسمُ في دالّةٍ باسمٍ لاتينيّ: الدوالُّ المضمَّنة (`groupingBy`…) داخل دالّةٍ باسمٍ عربيّ تولّد أصنافاً
    //    بأسماءٍ عربيّة تسقط بـ`NoClassDefFoundError` حين لا يكون ترميزُ نظام الملفات UTF-8 (كما في `DifferentialExportTest`).
    @Test fun `دقّة الملء 100٪ واسترجاع ≥90٪ وكلّ سؤالٍ متوقَّع يُسأل`() = measureCorpus("corpus.jsonl", "wasf_metrics.txt")

    /**
     * المدوّنةُ المستقلّة: صيغُ الكتب بحروف طبعاتها ومواضعها (`books.jsonl` · `build_books.py`، ويحرس
     * مواضعَها `factory/tests/test_faraid_nlu_books.py`). كتبها مؤلّفو الفرائض لا كاتبُ المحلِّل،
     * فهي القياسُ غيرُ المتفائل؛ والشرطُ نفسُه: لا ملءَ خاطئ قطّ، واسترجاعٌ ≥90٪، وكلُّ سؤالٍ متوقَّع يُسأل.
     */
    @Test fun `مدوّنة الكتب المستقلّة بالشرط نفسه`() = measureCorpus("books.jsonl", "wasf_books_metrics.txt")

    /**
     * المحلِّلُ الإنجليزيّ (`WasfParserEn` · D-261) على مدوّنته `corpus_en.jsonl` (`build_corpus_en.py`) بالشرط نفسه.
     * ⚠️ المدوّنةُ من كاتب المحلِّل (لا مصدرَ إنجليزيّاً في المخزن)، فاسترجاعُها متفائل كالمدوّنة العربية الأولى.
     */
    @Test fun `المحلّل الإنجليزي على مدوّنته بالشرط نفسه`() = measureCorpus("corpus_en.jsonl", "wasf_en_metrics.txt", WasfParserEn::parse)

    /**
     * المدوّنةُ الإنجليزيّةُ المستقلّة (D-262): نصوصُ القضايا الإنجليزيّة في المستودع بحروفها ومواضعها
     * (`store_en.jsonl` · `build_store_en.py`، ويحرس مواضعَها `factory/tests/test_faraid_nlu_store_en.py`).
     * لم يكتبها كاتبُ المحلِّل؛ والشرطُ نفسُه. ⚠️ صغيرةٌ وسجلُّها فقهيٌّ مترجَمٌ آليّاً — لا تُغني عن كتابٍ بشريّ.
     */
    @Test fun `المحلّل الإنجليزي على نصوص المخزن المستقلّة بالشرط نفسه`() =
        measureCorpus("store_en.jsonl", "wasf_store_en_metrics.txt", WasfParserEn::parse)

    private fun measureCorpus(name: String, out: String, parser: (String) -> WasfDraft = WasfParser::parse) {
        var gold = 0; var made = 0; var right = 0
        var askGold = 0; var askHit = 0
        val bySrc = mutableMapOf<String, IntArray>()          // المصدر ⇐ [متوقَّع، صحيح]
        val wrong = mutableListOf<String>()
        val missedAsks = mutableListOf<String>()
        val missedFields = mutableListOf<String>()
        val rows = corpus(name)
        for (g in rows) {
            val d = parser(g.text)
            val e = expected(g); val f = filled(d)
            gold += e.size; made += f.size
            val acc = bySrc.getOrPut(g.src) { IntArray(2) }
            acc[0] += e.size; acc[1] += f.count { (k, v) -> e[k] == v }
            for ((k, v) in f) {
                if (e[k] == v) right++ else wrong += "${g.id} «${g.text}»: $k=$v والمتوقَّع ${e[k] ?: "لا شيء"}"
            }
            e.filter { (k, v) -> f[k] != v }.forEach { (k, v) -> missedFields += "${g.id}: $k=$v" }
            val produced = d.asks.map { it.code }.groupingBy { it }.eachCount()
            g.asks.groupingBy { it }.eachCount().forEach { (code, n) ->
                askGold += n
                val got = minOf(n, produced[code] ?: 0)
                askHit += got
                if (got < n) missedAsks += "${g.id} «${g.text}»: لم يُسأل $code (أُخرج ${d.asks.map { it.code }})"
            }
        }
        val precision = if (made == 0) 1.0 else right.toDouble() / made
        val recall = right.toDouble() / gold
        val report = "WASF_METRICS[$name] صيغ=${rows.size} حقول_متوقعة=$gold مملوءة=$made صحيحة=$right " +
            "دقة=${"%.2f".format(precision * 100)}٪ استرجاع=${"%.2f".format(recall * 100)}٪ أسئلة=$askHit/$askGold"
        val split = bySrc.entries.joinToString(" ") { (k, v) -> "استرجاع_$k=${v[1]}/${v[0]}" }
        println("$report $split")
        if (missedFields.isNotEmpty()) println("حقولٌ لم تُملأ (${missedFields.size}):\n" + missedFields.joinToString("\n"))
        File(root(), "plugins/faraid/build/$out").apply { parentFile.mkdirs() }
            .writeText("$report $split\n" + missedFields.joinToString("\n") + "\n")
        assertEquals("ملءٌ خاطئ — الدقّة شرطُها 100٪:\n" + wrong.joinToString("\n"), 0, wrong.size)
        assertEquals("أسئلةٌ متوقَّعة لم تُسأل:\n" + missedAsks.joinToString("\n"), 0, missedAsks.size)
        assertTrue("الاسترجاع ${"%.2f".format(recall * 100)}٪ دون 90٪", recall >= 0.90)
    }

    // ───────────────────── لا حسابَ بلا تأكيد ─────────────────────

    @Test fun `لا يُنشأ النموذج المؤكَّد إلا عبر confirm`() {
        // والمُنشئ الاصطناعيّ (`DefaultConstructorMarker`) جسرُ كوتلن إلى الرفيق، لا يُنادى من كوتلن
        WasfConfirmed::class.java.declaredConstructors.filterNot { it.isSynthetic }.forEach {
            assertTrue("مُنشئٌ غيرُ خاصّ: $it", Modifier.isPrivate(it.modifiers))
        }
    }

    @Test fun `لا دالّة في المحلِّل ولا المسودّة تُرجع حلّاً`() {
        val banned = setOf(Solution::class.java, TaqdirSolution::class.java)
        for (c in listOf(WasfParser::class.java, WasfParserEn::class.java, WasfDraft::class.java, WasfConfirmed::class.java, WasfConfirmed.Companion::class.java)) {
            c.declaredMethods.forEach { assertFalse("${c.simpleName}.${it.name} تُرجع حلّاً", it.returnType in banned) }
        }
        // ولا تكشف المسودّةُ خريطةَ ورثةٍ عامّة تصلح مدخلاً للحلّال
        // (‏`internal` يُشوَّه اسمُه بـ`$` في JVM ولا يُرى خارج الوحدة)
        WasfDraft::class.java.methods.filterNot { '$' in it.name }.forEach {
            assertFalse("WasfDraft.${it.name} تكشف خريطة", Map::class.java.isAssignableFrom(it.returnType))
        }
    }

    @Test fun `التأكيد يُرفض وفي المسودّة سؤالٌ بلا جواب`() {
        val d = WasfParser.parse("توفي عن زوجة وأخ")
        assertEquals(listOf(WasfAskCode.BROTHER_KIND), d.asks.map { it.code })
        try { WasfConfirmed.confirm(d, emptyMap()); fail("قُبل تأكيدٌ بلا جواب") } catch (_: IllegalArgumentException) {}
        try { WasfConfirmed.confirm(d, mapOf(0 to mapOf(Heir.SON to 1))); fail("قُبل خيارٌ ليس من الخيارات") } catch (_: IllegalArgumentException) {}
        val c = WasfConfirmed.confirm(d, mapOf(0 to mapOf(Heir.FULL_BROTHER to 1)))
        assertEquals(mapOf(Heir.WIFE to 1, Heir.FULL_BROTHER to 1), c.estate)
        // ثم يُحسب من المؤكَّد وحده
        assertTrue(Faraid.solve(c.estate).solved)
    }

    @Test fun `التأكيد يطلب جنس المتوفّى إن سُئل عنه ويرفض المحال`() {
        val d = WasfParser.parse("توفي عن زوجها وابن")
        assertTrue(d.asks.any { it.code == WasfAskCode.DECEASED_SEX })
        val answers = d.asks.indices.associateWith { emptyMap<Heir, Int>() }
        try { WasfConfirmed.confirm(d, answers, deceased = null); fail("قُبل بلا جنس") } catch (_: IllegalArgumentException) {}
        val spouse = d.asks.indexOfFirst { it.code == WasfAskCode.SPOUSE_KIND }
        val ok = WasfConfirmed.confirm(d, answers + (spouse to mapOf(Heir.HUSBAND to 1)), WasfSex.FEMALE)
        assertEquals(1, ok.estate[Heir.HUSBAND])
        val jadd = WasfParser.parse("توفي عن ابن وجد")
        assertEquals(listOf(WasfAskCode.GRANDFATHER_SIDE), jadd.asks.map { it.code })
        try { WasfConfirmed.confirm(jadd, mapOf(0 to mapOf(Heir.GRANDFATHER to 2))); fail("قُبل جدّان من جهة") }
        catch (_: IllegalArgumentException) {}
    }

    // ───────────────────── وحداتٌ صغيرة ─────────────────────

    @Test fun `التطبيع يحذف التشكيل ويوحّد الأرقام ولا يمسّ التاء المربوطة`() {
        assertEquals("توفي رجل عن زوجة و3", WasfParser.normalize("تُوُفِّيَ رَجُلٌ عَنْ زَوْجَةٍ و٣"))
        assertEquals("ابنة 25", WasfParser.normalize("ابنـــة ۲۵"))
    }

    @Test fun `المبالغ بالأرقام والكلمات بلا فاصلة عائمة`() {
        fun est(s: String) = WasfParser.parse("توفي عن ابن وترك $s").estate?.units
        assertEquals(BigInteger("120000"), est("120 ألف ريال"))
        assertEquals(BigInteger("120000"), est("مئة وعشرين ألف ريال"))
        assertEquals(BigInteger("1500000"), est("مليون ونصف دينار"))
        assertEquals(BigInteger("1500000"), est("1.5 مليون درهم"))
        assertEquals(BigInteger("2000"), est("ألفين جنيه"))
        assertEquals(BigInteger("350000"), est("ثلاثمائة وخمسين ألف ريال"))
        assertEquals(BigInteger("120000"), est("120,000 ريال"))
        assertNull("«120.000» ملتبس لا يُخمَّن", est("120.000"))
        assertNull("كسرٌ لا يصير وحداتٍ صحيحة", est("1.2345 ألف ريال"))
    }

    @Test fun `الغموض أسئلةٌ لا ملء`() {
        val d = WasfParser.parse("توفي عن أخ وجدة وولد وأبناء")
        assertTrue(d.items.isEmpty())
        assertEquals(
            setOf(WasfAskCode.BROTHER_KIND, WasfAskCode.GRANDMOTHER_SIDE, WasfAskCode.CHILD_SEX, WasfAskCode.COUNT),
            d.asks.map { it.code }.toSet(),
        )
        assertEquals(listOf(Heir.FULL_BROTHER, Heir.PAT_BROTHER, Heir.MAT_SIBLING), d.asks.first { it.code == WasfAskCode.BROTHER_KIND }.options)
    }

    @Test fun `صيغ الكتب — المتفرّقات والمحذوف والمثنّى المضاف والعنوان`() = bookForms()

    private fun bookForms() {
        fun heirs(s: String) = WasfParser.parse(s).heirs
        // «متفرّقات»: واحدةٌ من كلّ جهة، وما لا يقبل القسمة على ثلاث سؤال
        assertEquals(mapOf(Heir.HUSBAND to 1, Heir.FULL_SISTER to 2, Heir.PAT_SISTER to 2, Heir.MAT_SIBLING to 2), heirs("زوج وست أخوات متفرقات"))
        assertEquals(mapOf(Heir.MAT_SIBLING to 2, Heir.FULL_BROTHER to 1, Heir.PAT_BROTHER to 1), heirs("أخ من أم وثلاثة إخوة متفرّقين"))
        WasfParser.parse("أم وأربع أخوات متفرقات").let {
            assertEquals(mapOf(Heir.MOTHER to 1), it.heirs)
            assertEquals(listOf(WasfAskCode.UNKNOWN_RELATIVE), it.asks.map { a -> a.code })
        }
        // المعدودُ المحذوف بعد عددٍ معطوفٍ بوصف جارّ: «وثمانٍ لأب» أخواتٌ لأب
        assertEquals(mapOf(Heir.MOTHER to 1, Heir.MAT_SIBLING to 3, Heir.PAT_BROTHER to 4), heirs("أم وثلاثة اخوة لام وأربعة لاب"))
        // ولا محذوفَ يُقدَّر بلا ذكرِ إخوةٍ بوصفٍ قبله
        assertEquals(mapOf(Heir.MOTHER to 1), heirs("أم وأربعة لاب"))
        // «نسوة» زوجات، وجنسُ المتوفّى منهنّ ومن «زوجات» المسؤولِ عن عددهنّ
        WasfParser.parse("ثلاث نسوة وجدتان وأربع أخوات لام وثمان لاب").let {
            assertEquals(WasfSex.MALE, it.deceased)
            assertEquals(mapOf(Heir.WIFE to 3, Heir.MAT_SIBLING to 4, Heir.PAT_SISTER to 8), it.heirs)
        }
        assertEquals(WasfSex.MALE, WasfParser.parse("زوجات وام واخ لام").deceased)
        // «بنتا ابنٍ» مثنّى مضاف، و«بنتاً» المفردةُ المنصوبة واحدة
        assertEquals(mapOf(Heir.SON_DAUGHTER to 2, Heir.MOTHER to 1), heirs("بنتا ابن وأم"))
        assertEquals(mapOf(Heir.DAUGHTER to 1, Heir.MOTHER to 1), heirs("بنتا وأم"))
        // «جدّتان أمُّ الأمّ وأمُّ الأب»: العنوانُ لا يُعدّ ثانية
        WasfParser.parse("جدتان أم أم وأم أب").let {
            assertEquals(mapOf(Heir.GRANDMOTHER_MAT to 1, Heir.GRANDMOTHER_PAT to 1), it.heirs)
            assertTrue(it.asks.isEmpty())
        }
        // العددُ قبل الوصف: «أختٌ واحدةٌ لأبٍ وأمّ» لا تصير أمّاً وارثة، و«من أبوين» لا تصير أبوين
        WasfParser.parse("أخت واحدة لاب وأم").let { assertFalse(Heir.MOTHER in it.heirs) }
        assertEquals(mapOf(Heir.FULL_SISTER to 1), heirs("أخت واحدة من أبوين"))
    }

    @Test fun `الإنجليزية — لا تخمين ولا ملء لغير وارثٍ بالنسب`() = englishUnits()

    private fun englishUnits() {
        fun p(s: String) = WasfParserEn.parse(s)
        // الجانبُ المجهولُ سؤال، والموصوفُ ملء
        assertEquals(listOf(WasfAskCode.UNCLE_KIND), p("He left an uncle").asks.map { it.code })
        assertEquals(mapOf(Heir.FULL_UNCLE to 1), p("He left a full paternal uncle").heirs)
        assertEquals(mapOf(Heir.MAT_UNCLE to 1), p("He left a full maternal uncle").heirs)
        assertEquals(listOf(Heir.PAT_BROTHER, Heir.MAT_SIBLING), p("He left a half-brother").asks.single().options)
        // المصاهرةُ والرِّبابةُ والتبنّي والموصى له والمنفيّ: لا ملء
        for (s in listOf("He left a son-in-law", "He left a stepson", "He left an adopted daughter", "He left an ex-wife", "He left no sons")) {
            assertTrue(s, p(s).items.isEmpty())
        }
        assertTrue(p("He bequeathed 1,000 dollars to his nephew").items.isEmpty())
        // المبالغُ بلا فاصلةٍ عائمة، والملتبسُ لا يُخمَّن
        assertEquals(BigInteger("1500000"), p("He left 1.5 million riyals").estate?.units)
        assertEquals(BigInteger("120000"), p("He left one hundred and twenty thousand pounds").estate?.units)
        assertEquals(BigInteger("300000"), p("Estate worth 300k").estate?.units)
        assertNull(p("He left 120.000 dinars").estate)
        assertEquals(1 to 3, p("He bequeathed one-third of his estate").bequestShare)
        // ولا حسابَ إلا بالتأكيد
        val d = p("He left a wife and a brother")
        try { WasfConfirmed.confirm(d, emptyMap()); fail("قُبل تأكيدٌ بلا جواب") } catch (_: IllegalArgumentException) {}
        assertEquals(mapOf(Heir.WIFE to 1, Heir.FULL_BROTHER to 1), WasfConfirmed.confirm(d, mapOf(0 to mapOf(Heir.FULL_BROTHER to 1))).estate)
        val s = "My father died leaving my mother, two sons and me"
        assertEquals(WasfParserEn.parse(s), WasfParserEn.parse(s))
        englishStoreRules()
    }

    /** D-262: قواعدُ كشفتها مدوّنةُ المخزن المستقلّة — بصيغٍ غير صيغها. */
    private fun englishStoreRules() {
        fun p(s: String) = WasfParserEn.parse(s)
        // التخيير لا يُقطع فيه بواحد
        assertTrue(p("She left a husband and a sister or a brother").heirs.keys == setOf(Heir.HUSBAND))
        assertTrue(WasfAskCode.UNKNOWN_RELATIVE in p("He left a father or a grandfather").asks.map { it.code })
        // المضافُ إلى غير قريب ليس وارثاً، وضميرُه للمتوفّى
        assertEquals(mapOf(Heir.SON to 1), p("He left a son; the son's share is the residue").heirs)
        assertEquals(mapOf(Heir.WIFE to 1), p("He left a wife and his father's friend").heirs)
        // قريبُ غيرِ المتوفّى قبل فعل الترك هو المتوفّى · وما بعد «inherit from» هو المتوفّى
        p("The son of my neighbour died leaving a daughter").let { assertEquals(mapOf(Heir.DAUGHTER to 1), it.heirs); assertEquals(WasfSex.MALE, it.deceased) }
        p("Does the husband inherit from his wife?").let { assertEquals(mapOf(Heir.HUSBAND to 1), it.heirs); assertEquals(WasfSex.FEMALE, it.deceased) }
        // «If the sick father dies»: الفاعلُ الوحيدُ هو المتوفّى ولو سبقته صفةٌ لا يعرفها المعجم
        p("If the sick father dies leaving two daughters").let { assertEquals(mapOf(Heir.DAUGHTER to 2), it.heirs); assertEquals(WasfSex.MALE, it.deceased) }
        // ضميرُ فاعلٍ بلا فعل موتٍ أو ترك لا يدلّ على المتوفّى
        assertNull(p("The deceased left a son and a daughter, and she says she is owed money").deceased)
        // المعرَّفُ إحالةٌ لا وارثٌ ثانٍ
        assertEquals(mapOf(Heir.MAT_SIBLING to 1), p("He left a uterine brother; does the maternal brother take a sixth?").heirs)
        // العددُ بالكلمات قبل «of» ليس مبلغاً، و«non-maternal» سؤالٌ بين الشقيق والأب
        assertNull(p("He left two daughters and one of them is married").estate)
        assertEquals(listOf(Heir.FULL_SISTER, Heir.PAT_SISTER), p("He left a non-maternal sister").asks.single().options)
        // مانعُ الإرث في الصفة: سؤالٌ لا ملء
        assertTrue(p("He left a half-free son").items.isEmpty())
        assertTrue(p("He left a slave daughter").items.isEmpty())
    }

    @Test fun `الإنجليزية — عبارة اتحاد الأب والأم الصريحة وصف للأخوة فقط`() = englishSameParentsPhrase()

    private fun englishSameParentsPhrase() {
        for ((text, expected) in listOf(
            "He left a brother by the same father and mother" to mapOf(Heir.FULL_BROTHER to 1),
            "He left two sisters by the same father and mother." to mapOf(Heir.FULL_SISTER to 2),
        )) {
            val d = WasfParserEn.parse(text)
            assertEquals(text, expected, d.heirs)
            assertTrue(text, d.asks.isEmpty())
            assertTrue(text, d.items.single().span.endsWith("by the same father and mother"))
        }
        // اتحاد الوالدين لا يبيح تخمين عدد الجمع.
        val plural = WasfParserEn.parse("He left brothers by the same father and mother.")
        assertTrue(plural.heirs.isEmpty())
        assertEquals(WasfAskCode.COUNT, plural.asks.single().code)
        assertEquals(listOf(Heir.FULL_BROTHER), plural.asks.single().options)
        assertNull(plural.asks.single().count)
        // الصفات المتعارضة لا تتحول إلى أخوة شقيقة صامتة.
        for (kind in listOf("half-brother", "paternal brother", "maternal sister")) {
            val text = "He left a $kind by the same father and mother"
            val d = WasfParserEn.parse(text)
            assertTrue(text, d.heirs.isEmpty())
            assertEquals(text, listOf(WasfAskCode.UNKNOWN_RELATIVE), d.asks.map { it.code })
        }
    }

    @Test fun `الإنجليزية — صفة الأخوة لا تبتلع الوالدين الحقيقيين أو الروابط والنفي`() = englishSameParentsBoundaries()

    private fun englishSameParentsBoundaries() {
        val phrase = "a brother by the same father and mother"
        for ((text, expected) in listOf(
            "He left $phrase and a father and a mother." to mapOf(Heir.FULL_BROTHER to 1, Heir.FATHER to 1, Heir.MOTHER to 1),
            "He left a father and a mother and two sisters by the same father and mother." to mapOf(Heir.FATHER to 1, Heir.MOTHER to 1, Heir.FULL_SISTER to 2),
            "He left $phrase. He also left a father and a mother." to mapOf(Heir.FULL_BROTHER to 1, Heir.FATHER to 1, Heir.MOTHER to 1),
            "He left $phrase and no mother." to mapOf(Heir.FULL_BROTHER to 1),
            "He left $phrase but no father and a mother." to mapOf(Heir.FULL_BROTHER to 1, Heir.MOTHER to 1),
            "He left no brother by the same father and mother but a mother." to mapOf(Heir.MOTHER to 1),
            "He left no brother by the same father and mother. He left a father and a mother." to mapOf(Heir.FATHER to 1, Heir.MOTHER to 1),
        )) {
            val d = WasfParserEn.parse(text)
            assertEquals(text, expected, d.heirs)
            assertTrue(text, d.asks.isEmpty())
            d.items.filter { it.heir == Heir.FULL_BROTHER || it.heir == Heir.FULL_SISTER }.forEach {
                assertTrue(text, it.span.endsWith("by the same father and mother"))
            }
        }
        // «or» باقية للمحلل العام؛ لا يقطع بأخ أو أم عند التخيير.
        val choice = WasfParserEn.parse("He left $phrase or a mother.")
        assertTrue(choice.heirs.isEmpty())
        assertEquals(listOf(WasfAskCode.UNKNOWN_RELATIVE, WasfAskCode.UNKNOWN_RELATIVE), choice.asks.map { it.code })
        assertEquals(listOf(phrase, "a mother"), choice.asks.map { it.span })
        // الوصف يلحق الاسم الملاصق فقط، ولا يمتد إلى أخ سبق رابط «and».
        val separate = WasfParserEn.parse("He left a brother and a sister by the same father and mother.")
        assertEquals(mapOf(Heir.FULL_SISTER to 1), separate.heirs)
        assertEquals(WasfAskCode.BROTHER_KIND, separate.asks.single().code)
        assertEquals("a brother", separate.asks.single().span)
    }

    @Test fun `الإنجليزية — شبه عبارة اتحاد الوالدين يحتفظ بسلوكه السابق`() = englishSameParentsNearMisses()

    private fun englishSameParentsNearMisses() {
        // هذه حراس لحدود الإصلاح، وليست تصحيحًا لدلالة الصيغ غير المدعومة.
        val parents = mapOf(Heir.FATHER to 1, Heir.MOTHER to 1)
        for ((text, expected) in listOf(
            "He left a brother, a father and a mother." to parents,
            "He left a brother by the same father and a mother." to parents,
            "He left a brother by the same father and another mother." to parents,
            "He left a brother by same father and mother." to parents,
            "He left a brother only by the same father and mother." to parents,
            "He left a brother living by the same father and mother." to parents,
            "He left a brother alive by the same father and mother." to parents,
            "He left a brother from the same father and mother." to parents,
            "He left a brother by the same mother and father." to parents,
            "He left a brother by the same father, and mother." to mapOf(Heir.PAT_BROTHER to 1, Heir.MOTHER to 1),
            "He left a brother by the same father. Mother survived." to mapOf(Heir.PAT_BROTHER to 1, Heir.MOTHER to 1),
            "He left a brother not by the same father and mother." to mapOf(Heir.MOTHER to 1),
            "He left a brother by not the same father and mother." to mapOf(Heir.MOTHER to 1),
            "He left a brother by the same father and not mother." to mapOf(Heir.FATHER to 1),
            "He left a brother by the same father and mother as another man." to parents,
            "He left a brother by the same father and mother than another man." to parents,
            "He left a brother by the same father and mother of a son." to mapOf(Heir.FATHER to 1),
            "He left a brother by the same father and mother's son." to mapOf(Heir.FATHER to 1),
            "He left a son by the same father and mother." to (parents + (Heir.SON to 1)),
            "He left a father's brother by the same father and mother." to parents,
        )) {
            val d = WasfParserEn.parse(text)
            assertEquals(text, expected, d.heirs)
            assertFalse(text, Heir.FULL_BROTHER in d.heirs || Heir.FULL_SISTER in d.heirs)
        }
    }

    @Test fun `الإنجليزية — بديل الجهة يمتنع معه فرع اتحاد الوالدين`() = englishSameParentsSideAlternatives()

    private fun englishSameParentsSideAlternatives() {
        val sides = listOf(
            "by the same father only", "from the father only", "on the father only",
            "through the father only", "via the father only", "of the father only",
            "of same father only", "of both parents",
        )
        for ((noun, code) in listOf("brother" to WasfAskCode.BROTHER_KIND, "sister" to WasfAskCode.SISTER_KIND)) {
            for (separator in listOf(" ", ", ")) for (side in sides) {
                val text = "He left a $noun by the same father and mother${separator}or $side."
                val d = WasfParserEn.parse(text)
                assertTrue(text, code in d.asks.map { it.code })
                assertFalse(text, Heir.FULL_BROTHER in d.heirs || Heir.FULL_SISTER in d.heirs)
                // الامتناع يعيد السلوك القديم المقيس، بما فيه هذا الأب؛ ليس تصحيحًا لدلالة البدائل.
                assertEquals(text, mapOf(Heir.FATHER to 1), d.heirs)
                assertEquals(text, "a $noun", d.asks.first { it.code == code }.span)
            }
        }
    }

    @Test fun `الإنجليزية — حارس بديل الجهة لا يمتد للجمل أو قوائم الورثة`() = englishSameParentsAlternativeBoundaries()

    private fun englishSameParentsAlternativeBoundaries() {
        val phrase = "a sister by the same father and mother"
        for (tail in listOf("and a mother.", ", and a mother.", ". He left a mother.")) {
            val text = "He left $phrase $tail"
            val d = WasfParserEn.parse(text)
            assertEquals(text, mapOf(Heir.FULL_SISTER to 1, Heir.MOTHER to 1), d.heirs)
            assertTrue(text, d.asks.isEmpty())
        }
        for (tail in listOf("or a mother.", ", or a mother.", ", or of a mother.")) {
            val text = "He left $phrase $tail"
            val d = WasfParserEn.parse(text)
            assertTrue(text, d.heirs.isEmpty())
            assertEquals(text, listOf(WasfAskCode.UNKNOWN_RELATIVE, WasfAskCode.UNKNOWN_RELATIVE), d.asks.map { it.code })
            assertEquals(text, phrase, d.asks.first().span)
        }
        // لا يتخطى الحارس نقطة أو فاصلة منقوطة بحثًا عن بديل لاحق.
        val sentence = WasfParserEn.parse("He left $phrase. He left a brother by the father only.")
        assertEquals(mapOf(Heir.FULL_SISTER to 1, Heir.PAT_BROTHER to 1), sentence.heirs)
        assertTrue(sentence.asks.isEmpty())
        val later = WasfParserEn.parse("He left $phrase; a brother or by the father only.")
        assertEquals(mapOf(Heir.FULL_SISTER to 1), later.heirs)
        assertEquals(listOf(WasfAskCode.BROTHER_KIND, WasfAskCode.UNKNOWN_RELATIVE), later.asks.map { it.code })
    }

    @Test fun `الحتمية والكلمات غير المفهومة تُعاد`() {
        val s = "توفي عن زوجة وكلب وابن"
        assertEquals(WasfParser.parse(s), WasfParser.parse(s))
        assertTrue(WasfParser.parse(s).unparsed.contains("وكلب"))
    }
}
