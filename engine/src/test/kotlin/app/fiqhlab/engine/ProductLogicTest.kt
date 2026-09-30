package app.fiqhlab.engine

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/**
 * منطقُ المنتج الخالص (2026-09-29): اختيارُ التمارين بالعدسة (M4.9)، وقرارُ الاستحقاق من Play
 * (M7.2)، والنسخُ الاحتياطي (M6.7)، وبلاغُ خطأ النسبة (M6.6) — كلُّها تُختبر هنا بلا جهاز.
 */
class ProductLogicTest {

    // ── M4.9 المستوى بالعدسة ──

    @Test fun `كل قالب موسوم بمستوى معروف`() {
        Kind.entries.forEach { assertTrue("${it.code}: ${it.level}", it.level in Levels.ORDER) }
    }

    @Test fun `العدسة سقف لا حصر — والأعمق يرى ما يراه الأيسر وزيادة`() {
        val seen = Levels.ORDER.map { Levels.kindsFor(it).toSet() }
        for (i in 1 until seen.size) assertTrue("${Levels.ORDER[i]} ⊇ ${Levels.ORDER[i - 1]}", seen[i].containsAll(seen[i - 1]))
        assertEquals(listOf(Kind.HUKM_ON_MATN), Levels.kindsFor("simple"))   // صحٌّ أو خطأ في واقعة
        assertEquals(Kind.entries.toSet(), seen.last())                     // «متخصص» لا يُحرم شيئاً
    }

    @Test fun `العدسة المجهولة تُعامل طالباً لا تفتح الأعمق ولا تغلق كل شيء`() {
        assertEquals(Levels.kindsFor("student"), Levels.kindsFor("غير-معروفة"))
    }

    /** حارسُ انجراف: حدُّ المجاني (M4.10) وحدُّ المستوى (M4.9) يتطابقان — «متقدم» هو ما في Pro. */
    @Test fun `ما يسمح به المجاني هو بالضبط ما دون المتقدم`() {
        Kind.entries.forEach { k ->
            assertEquals(k.code, Levels.fits(k, "student"), Capabilities.exerciseAllowed(Plan.FREE, k, 0))
        }
    }

    @Test fun `التصفية تحفظ ترتيب الجلسة`() {
        val g = Graph.fromJsonl(File("../qa/fixtures/witness_sahw/corpus.jsonl").readText())
        val gen = ExerciseGen(g, Evaluators(), seed = 7)
        val m = "masala:sahw.left_wajib"
        val all = listOfNotNull(gen.hukmOnMatn(m, "shafii"), gen.facts(m, "hanbali"), gen.whatIf(m, "maliki"), gen.attribution(m))
        assertEquals(all.filter { it.kind != Kind.WHAT_IF }, Levels.filter(all, "student"))
        assertEquals(all, Levels.filter(all, "expert"))
        assertEquals(all.filter { it.kind == Kind.HUKM_ON_MATN }, Levels.filter(all, "simple"))
    }

    // ── M7.2 الاستحقاق ──

    private val sub = "fiqhlab_pro"
    private val life = "fiqhlab_founders_lifetime"
    private fun p(product: String, purchased: Boolean = true, ack: Boolean = true, token: String = product) =
        PurchaseFact(listOf(product), purchased, ack, token)

    @Test fun `شراء اشتراك جديد يمنح Pro ويُقرّ به`() {
        val d = Entitlements.resolve(listOf(p(sub, ack = false, token = "t1")), sub, life, false, fromQuery = false)
        assertEquals(Plan.PRO, d.plan)
        assertEquals(listOf("t1"), d.acknowledge)
    }

    @Test fun `الشراء المعلق لا يمنح شيئا ولا يقر به`() {
        val d = Entitlements.resolve(listOf(p(sub, purchased = false, ack = false)), sub, life, false, fromQuery = false)
        assertNull(d.plan)
        assertTrue(d.acknowledge.isEmpty())
    }

    @Test fun `استعلام اشتراكات فاشل لا يسحب Pro من مشترك`() {
        // كان هذا العطب: الخطأ العابر يُعدّ «أجاب» فيُقرأ الغيابُ انتهاءً
        val d = Entitlements.resolve(emptyList(), sub, life, false, fromQuery = true, subsAnswered = false, inappAnswered = true)
        assertNull("لا شاهد على الانتهاء ⇒ لا تغيير", d.plan)
    }

    @Test fun `استعلام ناجح بلا اشتراك يعيد المجاني`() {
        val d = Entitlements.resolve(emptyList(), sub, life, false, fromQuery = true, subsAnswered = true, inappAnswered = true)
        assertEquals(Plan.FREE, d.plan)
        assertFalse(d.lifetime)
    }

    @Test fun `مدى الحياة المسترد يُسحب باستعلام ناجح`() {
        val d = Entitlements.resolve(emptyList(), sub, life, storedLifetime = true, fromQuery = true, subsAnswered = true, inappAnswered = true)
        assertFalse("كان العلَم لا يُنزل أبداً", d.lifetime)
        assertEquals(Plan.FREE, d.plan)
    }

    @Test fun `مدى الحياة يبقى إن فشل استعلامه`() {
        val d = Entitlements.resolve(emptyList(), sub, life, storedLifetime = true, fromQuery = true, subsAnswered = true, inappAnswered = false)
        assertTrue(d.lifetime)
        assertEquals(Plan.PRO, d.plan)
    }

    @Test fun `مدى الحياة الحاضر يمنح Pro بلا اشتراك`() {
        val d = Entitlements.resolve(listOf(p(life)), sub, life, false, fromQuery = true, subsAnswered = true, inappAnswered = true)
        assertTrue(d.lifetime)
        assertEquals(Plan.PRO, d.plan)
    }

    @Test fun `منتج غريب لا يمنح شيئا ولا يقر به`() {
        val d = Entitlements.resolve(listOf(p("other_app_product", ack = false)), sub, life, false, fromQuery = true, subsAnswered = true, inappAnswered = true)
        assertEquals(Plan.FREE, d.plan)
        assertTrue(d.acknowledge.isEmpty())
    }

    @Test fun `إشعار جزئي لا يسحب شيئا`() {
        val d = Entitlements.resolve(emptyList(), sub, life, storedLifetime = true, fromQuery = false)
        assertNull(d.plan)
        assertTrue(d.lifetime)
    }

    // ── M6.7 النسخ الاحتياطي ──

    private val langs = setOf("ar", "en")
    private val madhhabs = setOf("hanafi", "maliki", "shafii", "hanbali", "zahiri")
    private val state = mapOf(
        "skill:facts@masala:x" to LearnerState("skill:facts@masala:x", 0.62, Card(3.1, 5.2, 20000, 19990, 3, 1), mapOf("err:missed_fact" to 2), 5),
        "skill:illa@masala:y" to LearnerState("skill:illa@masala:y", 0.0, Card(), emptyMap(), 0),
    )

    @Test fun `النسخة تُسترجع كما صُدّرت`() {
        val s = Backup.Snapshot(state, "en", "advanced", "maliki")
        assertEquals(s, Backup.parse(Backup.write(s), langs, madhhabs))
        assertEquals(state, LearnerCodec.decode(LearnerCodec.encode(state)))
    }

    /** صيغةُ `v: 1` كما كتبها `Prefs.backup()` قبل نقلها إلى المحرك — تُقرأ بلا تغيير. */
    @Test fun `نسخة الإصدار السابق تُقرأ`() {
        val old = """{"v":1,"learner":{"skill:facts@masala:x":{"m":0.5,"a":2,"e":{"err:a":1},"c":[1.0,5.0,100,null,1,0]}},"lang":"ar","lens":"student","madhhab":null}"""
        val s = Backup.parse(old, langs, madhhabs)!!
        assertEquals("ar", s.lang)
        assertNull(s.madhhab)
        assertEquals(100L, s.learner.getValue("skill:facts@masala:x").card.due)
    }

    @Test fun `نسخة فيها قيمة لا يعرفها التطبيق تُرفض كلها`() {
        val good = Backup.write(Backup.Snapshot(state, "ar", "student", null))
        listOf(
            good.replace("\"student\"", "\"guru\""),       // عدسة مجهولة كانت تُسقط التطبيق
            good.replace("\"ar\"", "\"xx\""),
            good.replace("\"v\":1", "\"v\":2"),
            good.replace("0.62", "\"كثير\""),
            good.replace("[3.1,", "[-3.1,"),
            good.replace(",3,1]", ",3,-1]"),
            "", "null", "[]", "{", "نصٌّ ليس JSON",
        ).forEach { assertNull("قُبلت: $it", Backup.parse(it, langs, madhhabs)) }
    }

    @Test fun `حالة محفوظة فاسدة تُقرأ فارغة ولا تُسقط الإقلاع`() {
        assertTrue(LearnerCodec.decodeOrEmpty("{\"x\":1}").isEmpty())
        assertTrue(LearnerCodec.decodeOrEmpty(null).isEmpty())
        assertEquals(state, LearnerCodec.decodeOrEmpty(LearnerCodec.encode(state)))
    }

    /** مِئةُ نسخةٍ مبتورةٍ عشوائياً: لا واحدةَ ترمي استثناءً (الاسترجاع يقول «تعذّر» ولا ينهار). */
    @Test fun `النسخ المبتورة لا ترمي`() {
        val good = Backup.write(Backup.Snapshot(state, "ar", "student", "shafii"))
        val rnd = kotlin.random.Random(3)
        repeat(100) {
            val cut = good.substring(0, rnd.nextInt(good.length))
            assertNull(Backup.parse(cut, langs, madhhabs))
        }
    }

    // ── M6.1/M7 اختيار الحزمة المضمّنة ──

    @Test fun `الإصدار بلا حزمة تطوير يفتح حزمته لا dev`() {
        // كان الرجوع إلى `dev` بلا شرط، والإصدار ممنوعٌ من حملها ⇒ «pack error» لكل مستخدم
        assertEquals("faraid", PackChoice.choose("dev", listOf("faraid")))
        assertEquals("faraid", PackChoice.choose(null, listOf("faraid")))
    }

    @Test fun `بناء التطوير يبقى على سلوكه`() {
        assertEquals("dev", PackChoice.choose("dev", listOf("dev", "faraid_preview")))
        assertEquals("faraid_preview", PackChoice.choose("faraid_preview", listOf("dev", "faraid_preview")))
        assertEquals("dev", PackChoice.choose("حذفت", listOf("faraid_preview", "dev")))
        assertEquals("a", PackChoice.choose("x", listOf("b", "a")))                 // ترتيبٌ ثابت لا ترتيبُ الأصول
        assertNull(PackChoice.choose("dev", emptyList()))
    }

    // ── M6.6 بلاغ خطأ النسبة ──

    @Test fun `الملاحظة تطهر فلا تشطر السطر`() {
        val line = ErrorReports.line("qawl:a.maliki", "النسبة\tخطأ\nوالصفحة   12")
        assertEquals(1, line.count { it == '\t' })
        assertEquals(ErrorReport("qawl:a.maliki", "النسبة خطأ والصفحة 12"), ErrorReports.parse(line))
        assertEquals(ErrorReports.MAX_NOTE, ErrorReports.clean("ب".repeat(5000)).length)
    }

    @Test fun `السطر القديم بلا تطهير يُقرأ`() {
        assertEquals(ErrorReport("masala:x", "أ ب"), ErrorReports.parse("masala:x\tأ\tب"))
        assertEquals(ErrorReport("masala:x", ""), ErrorReports.parse("masala:x"))
        assertNull(ErrorReports.parse("\tبلا مرجع"))
    }

    @Test fun `الحزمة المجمعة تحمل دعاوى البلاغ ومواضعها`() {
        val g = Graph.fromJsonl(
            """
            {"entity":"Masala","id":"masala:x","bab_id":"bab:b","name_key":"text:x","variables":[]}
            {"entity":"Qawl","id":"qawl:x.maliki","masala_id":"masala:x","madhhab":"maliki","ruling":{"hukm":"WAJIB"},"claims":["claim:x1"]}
            {"entity":"Claim","id":"claim:x1","kind":"attribution","locus_ids":["locus:l1"],"statement":"s","status":"active","trust":"R1"}
            {"entity":"Locus","id":"locus:l1","source_id":"src:a","path":["كتاب"],"page":12,"excerpt":"نص"}
            """.trimIndent(),
        )
        val out = Json.parse(
            ErrorReports.digest(
                listOf(ErrorReports.line("masala:x", "الصفحة خطأ"), ErrorReports.line("locus:l1", ""), "masala:gone\tقديم"),
                g, "faraid", 3,
            ),
        ) as Map<*, *>
        assertEquals("fiqhlab-report", out["format"])
        assertEquals(3L, out["pack_version"])
        val rs = out["reports"] as List<*>
        val first = rs[0] as Map<*, *>
        assertEquals(listOf("claim:x1"), first["claims"])
        assertEquals(listOf("locus:l1"), first["loci"])
        assertEquals(listOf("locus:l1"), (rs[1] as Map<*, *>)["loci"])
        assertEquals(emptyList<String>(), (rs[2] as Map<*, *>)["claims"])   // معرّفٌ غائب لا يُسقط البلاغ
        assertFalse("لا شيء عن المستخدم في البلاغ", out.keys.any { it in setOf("lang", "device", "learner") })
    }
}
