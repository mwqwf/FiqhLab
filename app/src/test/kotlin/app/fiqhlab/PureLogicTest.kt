package app.fiqhlab

import app.fiqhlab.packs.faraid.Explained
import app.fiqhlab.packs.faraid.FaraidExplain
import app.fiqhlab.packs.faraid.Haml
import app.fiqhlab.packs.faraid.Heir
import app.fiqhlab.packs.faraid.Jiha
import app.fiqhlab.packs.faraid.KhunthaMushkil
import app.fiqhlab.packs.faraid.Madhhab
import app.fiqhlab.packs.faraid.Mafqud
import app.fiqhlab.packs.faraid.Fraction
import app.fiqhlab.packs.faraid.Khilaf
import app.fiqhlab.engine.str
import app.fiqhlab.engine.strOrNull
import app.fiqhlab.engine.strs
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * حرّاس على دوالّ التطبيق الخالصة (بلا أندرويد): قراءةُ الكسر، وعزلُ الاتجاه، وتصفيةُ العدسة.
 * (وما يحتاج `Context` يبقى للتجربة على المحاكي.)
 */
class PureLogicTest {

    @Test fun `الكسر يُقرأ بالأرقام العربية واللاتينية`() {
        assertEquals(Fraction(1, 6), parseFraction("1/6"))
        assertEquals(Fraction(1, 6), parseFraction("١/٦"))
        assertEquals(Fraction(0), parseFraction(""))
        assertEquals(Fraction(0), parseFraction(" 0 "))
        assertEquals(Fraction(2, 3), parseFraction(" 2/3 "))
    }

    @Test fun `ما لا يُقرأ لا يُخمَّن`() {
        for (bad in listOf("نصف", "1/", "/2", "1//2", "أ/ب", "1/0")) {
            assertNull("خمّن قيمةً لـ«$bad»", parseFraction(bad))
        }
    }

    @Test fun `عزل الاتجاه يحيط النص ولا يغيّره`() {
        val s = bidi("الزوج")
        assertTrue(s.startsWith("⁨") && s.endsWith("⁩"))
        assertEquals("الزوج", s.trim('⁨', '⁩'))
    }

    @Test fun `مفتاح المهارة يُفكّ إلى نوعها ومسألتها`() {
        assertEquals("hukm_on_matn" to "masala:faraid.b114.x",
                     skillParts("skill:hukm_on_matn@masala:faraid.b114.x"))
        // ما ليس على الصورة يُردّ كاملاً: لا يُعرض نصفُ مفتاحٍ مبتوراً
        assertEquals("" to "شيء آخر", skillParts("شيء آخر"))
        assertEquals("" to "skill:بلا_مسألة", skillParts("skill:بلا_مسألة"))
    }

    @Test fun `موضع المقتطف بلا مجلد يعرض صفحته وحدها`() {
        assertEquals("61", locusRef(null, 61))
        assertEquals("61", locusRef(0, 61))          // مصدرٌ بلا مجلَّد: لا يُخترع له «0»
        assertEquals("7/61", locusRef(7, 61))
        assertEquals("7/61", locusRef("7", "61"))
        assertEquals("61", locusRef("", 61.0))       // ولا صفحةَ عشريّة في كتاب
        assertEquals("", locusRef(null, null))
    }

    @Test fun `مسار الموضع يعرض بلا أقواس مقلوبة أو مبتورة`() {
        // لقطة 02-masala (2026-10-23): «كتاب الفرائض > مسئلة ) ( والوارث ثلاثة…»
        assertEquals("كتاب الفرائض > مسئلة: والوارث ثلاثة ذوو فرض وعصبات وذوو رحم",
            displayPath(listOf("كتاب الفرائض", "مسئلة ) ( والوارث ثلاثة ذوو فرض وعصبات وذوو رحم")))
        assertEquals("مسئلة: قال: والجدة ترث وابنها حي", displaySegment("مسئلة ) قال ( والجدة ترث وابنها حي"))
        assertEquals("فصل: قال رحمه الله: وللبنت الواحدة النصف", displaySegment("فصل ) قال رحمه الله ( وللبنت الواحدة النصف"))
        assertEquals("الباب الثالث: في معرفة شروط هذه الطهارة", displaySegment("الباب الثالث ) . في معرفة شروط هذه الطهارة"))
        assertEquals("الفصل الاول: في القصر", displaySegment("الفصل الاول ) .. في القصر"))
        assertEquals("كتاب الوديعة", displaySegment("كتاب الوديعة )"))
        assertEquals("الفصل الاول", displaySegment("٭( الفصل الاول )٭"))
        // المتطابقُ يبقى، والسليمُ لا يتغيّر
        assertEquals("قوله تعالى (فاسعوا الى ذكر الله) وقالوا", displaySegment("قوله تعالى (فاسعوا الى ذكر الله) وقالوا"))
        assertEquals("باب في الحجب", displaySegment("باب في الحجب"))
        assertEquals("كتاب الفرائض > باب الجدات", displayPath(listOf("كتاب الفرائض", "باب الجدات")))
    }

    // ── تصفية الخطوات بالعدسة (INV-12: تُنقص التفصيل ولا تُخفي خلافاً) ──
    private val steps = listOf(
        Explained("faraid_step_khilaf", listOf("x"), khilaf = Khilaf.RADD),
        Explained("faraid_step_hajb", listOf("a", "b")),
        Explained("faraid_step_fard_zawj", listOf("a", "1/2")),
        Explained("faraid_step_asl", listOf("6")),
        Explained("faraid_step_tashih", listOf("6", "2", "12")),
        Explained("faraid_step_sahm", listOf("a", "3", "12")),
    )

    @Test fun `الميسَّر يرى الأنصبة والخلاف لا تفاصيل الحساب`() {
        val out = lensSteps("simple", steps)
        assertTrue(out.any { it.textKey == "faraid_step_sahm" })
        assertTrue("الخلاف لا يُخفى في أي عدسة", out.any { it.khilaf != null })
        assertTrue(out.none { it.textKey == "faraid_step_asl" })
    }

    @Test fun `الميسَّر يرى في التقدير ما يُعطى الآن وما يوقف`() {
        val t = FaraidExplain.explainTaqdir(mapOf(Heir.WIFE to 1, Heir.SON to 1), Haml(Jiha.WALAD), Madhhab.HANBALI)
        val out = lensSteps("simple", t)
        assertTrue(out.any { it.textKey == "faraid_step_taqdir_yuta" })
        assertTrue(out.any { it.textKey == "faraid_step_mawquf" })
        assertTrue("الخلاف لا يُخفى في أي عدسة", out.any { it.khilaf != null })
        // وما امتنع يُقال لماذا امتنع في الميسَّر أيضاً
        val why = FaraidExplain.explainTaqdir(mapOf(Heir.SON to 1), Haml(Jiha.WALAD))
        assertEquals(why, lensSteps("simple", why))
    }

    @Test fun `المجهول يُسمّى من التركة إن كان واحداً بعددٍ واحد`() {
        assertEquals(Haml(Jiha.SHAQIQ), majhulOf(mapOf(Heir.WIFE to 1, Heir.HAML to 1), Jiha.SHAQIQ, Heir.SON, null))
        assertEquals(KhunthaMushkil(Jiha.WALAD, true), majhulOf(mapOf(Heir.KHUNTHA to 1), Jiha.WALAD, Heir.SON, true))
        assertEquals(Mafqud(Heir.HUSBAND), majhulOf(mapOf(Heir.MAFQUD to 1, Heir.SON to 1), Jiha.WALAD, Heir.HUSBAND, null))
        assertNull("لا مجهول", majhulOf(mapOf(Heir.SON to 1), Jiha.WALAD, Heir.SON, null))
        assertNull("خنثيان", majhulOf(mapOf(Heir.KHUNTHA to 2), Jiha.WALAD, Heir.SON, null))
        assertNull("مجهولان", majhulOf(mapOf(Heir.KHUNTHA to 1, Heir.HAML to 1), Jiha.WALAD, Heir.SON, null))
    }

    @Test fun `المتخصص يرى كل خطوة`() {
        assertEquals(steps.size, lensSteps("expert", steps).size)
        assertEquals(steps.size, lensSteps("advanced", steps).size)
    }

    /**
     * INV-04 «لا إفتاء في الوقائع الشخصية» كان ثابتاً بلا حارس: يُحرَس بأن تبقى جملةُ «حكايةُ أقوالٍ
     * لا فتوى» معروضةً في مواضع القرار (البدء، وصفحة المسألة، وخريطة المستوى، وشاشة الاشتراك).
     */
    @Test fun `جملة لسنا جهة إفتاء لا تُحذف من مواضعها`() {
        val root = generateSequence(java.io.File("").absoluteFile) { it.parentFile }
            .first { java.io.File(it, "settings.gradle.kts").exists() }
        val src = java.io.File(root, "app/src/main/kotlin/app/fiqhlab")
        val uses = src.listFiles()!!.filter { it.name.endsWith(".kt") }
            .sumOf { f -> Regex("R\\.string\\.not_fatwa").findAll(f.readText()).count() }
        assertTrue("جملة «ليست فتوى» ظهرت $uses مرّة فقط (INV-04)", uses >= 4)
    }

    @Test fun `الطالب لا يرى التصحيح ويرى الأصل`() {
        val out = lensSteps("student", steps)
        assertTrue(out.none { it.textKey == "faraid_step_tashih" })
        assertTrue(out.any { it.textKey == "faraid_step_asl" })
    }

    // ── سببُ الخلاف والشروح (D-094 · D-120) على مثبّتةٍ مستخرجةٍ من مدوّنة الفرائض ──
    private val fixture by lazy {
        app.fiqhlab.engine.Graph.fromJsonl(
            javaClass.classLoader!!.getResource("fixtures/faraid_ui.jsonl")!!.readText())
    }

    private fun graph(vararg lines: String) = app.fiqhlab.engine.Graph.fromJsonl(lines.joinToString("\n"))

    @Test fun `سبب الخلاف المتحقق يُعرض بموضعه`() {
        val s = fixture.of("Sabab").single()
        val proof = verifiedSababClaims(fixture, s)
        assertEquals(1, proof.size)
        val locus = fixture[proof[0].strs("locus_ids").single()]!!
        assertTrue("المقتطف غائب", !locus.strOrNull("excerpt").isNullOrBlank())
        assertEquals("ابن رشد الحفيد", fixture[locus.str("source_id")]!!.str("author"))
    }

    @Test fun `المسألة ذات السبب ترى قائمة المسائل التي تشاركه`() {
        val loc = """{"entity": "Locus", "id": "loc:1", "source_id": "src:x", "page": 1, "excerpt": "نص"}"""
        val claim = """{"entity": "Claim", "id": "claim:1", "status": "active", "locus_ids": ["loc:1"], "verifier": {"agree": true}}"""
        fun sabab(id: String, m: String, type: String, claims: String = "[\"claim:1\"]") =
            """{"entity": "Sabab", "id": "$id", "masala_id": "$m", "type": "$type", "claims": $claims}"""
        val g = graph(loc, claim, sabab("sabab:a", "masala:a", "naskh"), sabab("sabab:c", "masala:c", "naskh"),
            sabab("sabab:b", "masala:b", "naskh"), sabab("sabab:d", "masala:d", "taarud_adilla"),
            sabab("sabab:e", "masala:e", "naskh", "[]"))
        val a = g.of("Sabab").first { it.str("id") == "sabab:a" }
        // مرتّبةٌ، بلا المسألة نفسها، ولا سببٍ آخر النوع، ولا سببٍ غير متحقَّق
        assertEquals(listOf("masala:b", "masala:c"), sababPeers(g, a))
        assertTrue(sababPeers(g, g.of("Sabab").first { it.str("id") == "sabab:d" }).isEmpty())
    }

    @Test fun `سبب الخلاف بلا دعوى متحققة لا يُعرض`() {
        val loc = """{"entity": "Locus", "id": "loc:1", "source_id": "src:x", "page": 1, "excerpt": "نص"}"""
        fun sabab(claim: String) = graph(loc, claim,
            """{"entity": "Sabab", "id": "sabab:x", "masala_id": "masala:x", "type": "naskh", "claims": ["claim:1"]}""")
        fun claim(status: String, agree: Boolean?, loci: String) =
            """{"entity": "Claim", "id": "claim:1", "status": "$status", "locus_ids": $loci""" +
                (agree?.let { """, "verifier": {"agree": $it}""" } ?: "") + "}"
        val ok = sabab(claim("active", true, "[\"loc:1\"]"))
        assertEquals(1, verifiedSababClaims(ok, ok.of("Sabab").single()).size)
        for (bad in listOf(claim("active", false, "[\"loc:1\"]"), claim("active", null, "[\"loc:1\"]"),
                           claim("retired", true, "[\"loc:1\"]"), claim("active", true, "[]"),
                           claim("active", true, "[\"loc:missing\"]"))) {
            val g = sabab(bad)
            assertTrue("عُرض سببٌ غير متحقَّق: $bad", verifiedSababClaims(g, g.of("Sabab").single()).isEmpty())
        }
        // وسببُ حزمة التطوير بلا دعوى أصلاً لا يُعرض
        val bare = graph("""{"entity": "Sabab", "id": "sabab:y", "masala_id": "masala:y", "type": "naskh", "claims": []}""")
        assertTrue(verifiedSababClaims(bare, bare.of("Sabab").single()).isEmpty())
    }

    @Test fun `الشرح بلغة العرض وحدها ولا يُعرض غير المتحقق`() {
        val m = fixture["masala:faraid.b106.tafdil_wa_taswiya_khal_wa_khala"]!!
        for (k in listOf("explain_simple_key", "explain_expert_key")) for (lang in listOf("ar", "en")) {
            val t = explanation(fixture, m.str(k), lang)
            assertEquals("$k/$lang", lang, t?.str("lang"))
        }
        assertNull("لا رجوع إلى العربية بلغةٍ لا شرح بها", explanation(fixture, m.str("explain_simple_key"), "fr"))
        assertNull(explanation(fixture, null, "ar"))
        val machine = graph("""{"entity": "Text", "id": "text:e.ar", "key": "text:e", "lang": "ar", "level": "simple", "body": "شرح", "provenance": "machine"}""")
        assertNull("شرحٌ آليٌّ لم يجتز التحكيم عُرض", explanation(machine, "text:e", "ar"))
    }

    // ── المسألة التي أُسقط منها قولٌ لم يُصَغ (`unformulated:`): لا يُوهَم الاتفاق (INV-12) ──
    private val unformulated = "masala:faraid.b298.iqrar_al_ibn_al_wahid_bi_akh"

    @Test fun `المسألة الموسومة تُعرف بوسمها وحده`() {
        assertTrue(isUnformulated(fixture[unformulated]))
        // وحكمٌ واحدٌ باقٍ فيها — وهو بعينه ما كان يُعرض «الأقوال المدخلة كلها»
        assertEquals(1, fixture.qawlsOf(unformulated).map { app.fiqhlab.engine.ExerciseGen.rulingOf(it) }.distinct().size)
        assertTrue(!isUnformulated(fixture["masala:faraid.b106.tafdil_wa_taswiya_khal_wa_khala"]))
        assertTrue(!isUnformulated(null))
        val merged = graph("""{"entity": "Masala", "id": "masala:m", "tags": ["merged_into:masala:n"]}""")
        assertTrue("وسمٌ آخر ليس إسقاطاً", !isUnformulated(merged["masala:m"]))
    }

    @Test fun `المختبر يتخطى المسألة الموسومة فلا تمرين جوابه اتفاق`() {
        val ids = fixture.of("Masala").map { it.str("id") }
        val ok = practicableMasail(fixture, ids)
        assertTrue(unformulated in ids)
        assertTrue("وُلّد تمرينٌ على مسألةٍ موسومة", unformulated !in ok)
        assertEquals(ids - unformulated, ok)
        assertTrue("«تمرّن على هذه المسألة» يُخلي الجلسة", practicableMasail(fixture, listOf(unformulated)).isEmpty())
    }

    // ── D-128: «الأقوال المدخلة كلها» لا تُقال إلا إذا اتّحد الحكمُ **والقيد** ──
    private val opinionVar = "masala:faraid.b106.tafdil_wa_taswiya_khal_wa_khala"

    private fun qawl(id: String, hukm: String, cond: String) =
        """{"entity": "Qawl", "id": "$id", "masala_id": "masala:m", "madhhab": "other", "ruling": {"hukm": "$hukm", "conditions": $cond}}"""

    @Test fun `حكم واحد بقيدين مختلفين ليس اتفاقا`() {
        // روايتا أحمد: التفاضلُ «جائز» والتسويةُ «جائز» — كانت تُعرض «الأقوال المدخلة كلها: جائز»
        val qs = fixture.qawlsOf(opinionVar)
        assertEquals(1, qs.map { app.fiqhlab.engine.ExerciseGen.rulingOf(it) }.distinct().size)
        assertTrue("عُرض اتفاقٌ والقيدُ مختلف", !agreesInHukmAndCondition(qs))
        assertTrue(sameHukmSplitCondition(qs))
        val same = graph(qawl("qawl:a", "THABIT", """{"const": true}"""), qawl("qawl:b", "THABIT", """{"const": true}"""))
        assertTrue(agreesInHukmAndCondition(same.qawlsOf("masala:m")))
        assertTrue(!sameHukmSplitCondition(same.qawlsOf("masala:m")))
        val two = graph(qawl("qawl:a", "THABIT", """{"const": true}"""), qawl("qawl:b", "MUNTAFI", """{"const": true}"""))
        assertTrue("حكمان ليسا اتفاقاً", !agreesInHukmAndCondition(two.qawlsOf("masala:m")))
        assertTrue("وحكمان خلافٌ ظاهرٌ لا يُمنع تمرينُه", !sameHukmSplitCondition(two.qawlsOf("masala:m")))
        assertTrue(!agreesInHukmAndCondition(emptyList()))
    }

    // ── P-012 · D-147: الرمزُ والقيمة معاً — «واجب: نصيب أربعة» و«واجب: نصيب ذكر» ليسا اتفاقاً ──
    private fun valued(id: String, value: String) =
        """{"entity": "Qawl", "id": "$id", "masala_id": "masala:m", "madhhab": "other", "ruling": {"hukm": "WAJIB", "conditions": {"const": true}, "value": {"var": "var:v", "value": "$value"}}}"""

    @Test fun `اتفاق كاذب بقيم مختلفة`() {
        val g = graph(valued("qawl:a", "four"), valued("qawl:b", "one"), valued("qawl:c", "four"))
        val qs = g.qawlsOf("masala:m")
        assertTrue("حكمٌ واحدٌ وقيدٌ واحدٌ وقيمتان: ليس اتفاقاً", !agreesInHukmAndCondition(qs))
        assertTrue("ولا «حكمٌ واحدٌ بقيودٍ مختلفة»: هو خلافٌ ظاهر", !sameHukmSplitCondition(qs))
        assertEquals(listOf(listOf("qawl:a", "qawl:c"), listOf("qawl:b")), khilafGroups(qs).map { grp -> grp.map { it.str("id") } })
        assertTrue("تمرينُ الحكم يُخرج «واجب» وحده والجوابُ القيمة", !hukmExerciseAllowed(g, "masala:m"))
        val same = graph(valued("qawl:a", "four"), valued("qawl:b", "four"))
        assertTrue("القيمةُ نفسُها اتفاق", agreesInHukmAndCondition(same.qawlsOf("masala:m")))
    }

    @Test fun `المختبر لا يولد تمرين حكم لمسألة اتحد حكمها واختلف قيدها`() {
        assertTrue("تمرينُ حكمٍ جوابُه واحدٌ أيّاً كانت الواقعة", !hukmExerciseAllowed(fixture, opinionVar))
        val gen = app.fiqhlab.engine.ExerciseGen(fixture, app.fiqhlab.engine.Evaluators(), 1)
        val scope = fixture.tables(opinionVar).first().scope
        assertTrue("المحرّكُ وحده كان سيولّده — فالمنعُ في الواجهة ليس لغواً", gen.hukmOnMatn(opinionVar, scope) != null)
        val two = graph(qawl("qawl:a", "THABIT", """{"const": true}"""), qawl("qawl:b", "MUNTAFI", """{"const": true}"""))
        assertTrue(hukmExerciseAllowed(two, "masala:m"))
    }
    // ── الخلاصة مجموعةً بالحكم (التبسيط): ترتيبُ أوّل ظهور لا ترتيبٌ قيميّ ──
    // (وحكمٌ واحدٌ بقيدين لا يبلغ هذا التجميع: يحرسه `sameHukmSplitCondition` وفرعُه في الخلاصة، أعلاه)
    @Test fun `الخلاف يجمع بالحكم بترتيب أول ظهور`() {
        val g = graph(
            qawl("qawl:h", "HARAM", """{"const": true}"""), qawl("qawl:z", "JAIZ", """{"const": true}"""),
            qawl("qawl:m", "HARAM", """{"const": true}"""), qawl("qawl:s", "JAIZ", """{"var": "x"}"""),
        )
        val groups = khilafGroups(g.qawlsOf("masala:m")).map { grp -> grp.map { it.str("id") } }
        // المجموعةُ الأولى حكمُ أوّل قولٍ ظهر، والأسماءُ بترتيب ظهورها — لا بالحكم ولا بالأبجدية
        assertEquals(listOf(listOf("qawl:h", "qawl:m"), listOf("qawl:z", "qawl:s")), groups)
        val rev = graph(qawl("qawl:z", "JAIZ", """{"const": true}"""), qawl("qawl:h", "HARAM", """{"const": true}"""))
        assertEquals(listOf(listOf("qawl:z"), listOf("qawl:h")), khilafGroups(rev.qawlsOf("masala:m")).map { g -> g.map { it.str("id") } })
        assertTrue(khilafGroups(emptyList()).isEmpty())
    }

    @Test fun `عطف الأسماء بحسب اللغة`() {
        val ar = listOf("%1\$s و%2\$s", "%1\$s و%2\$s")
        val en = listOf("%1\$s, %2\$s", "%1\$s and %2\$s")
        assertEquals("الحنفية والحنابلة والمالكية", joinNames(listOf("الحنفية", "الحنابلة", "المالكية"), ar[0], ar[1]))
        assertEquals("A, B and C", joinNames(listOf("A", "B", "C"), en[0], en[1]))
        assertEquals("A and B", joinNames(listOf("A", "B"), en[0], en[1]))
        assertEquals("الظاهرية", joinNames(listOf("الظاهرية"), ar[0], ar[1]))
        assertEquals("", joinNames(emptyList(), ar[0], ar[1]))
    }
}
