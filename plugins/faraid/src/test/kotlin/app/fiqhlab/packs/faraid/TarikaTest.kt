package app.fiqhlab.packs.faraid

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.math.BigInteger
import kotlin.random.Random

/**
 * MW.1 التركةُ بالمبلغ (P-015 §ب A1 · A2 · A3 · A6):
 *
 * - **ذهبيّة** `qa/fixtures/faraid_golden/tarika.jsonl`: مسائلُ محسوبةٌ يدوياً بمبالغها، وشرحُ
 *   كلِّ حسابٍ في حقل `note` من الملف نفسه. ⛔ `locus` فارغٌ فيها كما في الذهبية القائمة حتى تُربط
 *   بمواضعها (MW.3): مثبّتاتُ اختبارٍ لا حقائقُ مشحونة.
 * - **خصائص** على آلاف التركات المولَّدة بالبذرة × المذاهب × مبالغ وحقوق عشوائية:
 *   A2 المجموعُ = الإجماليّ بلا باقٍ · A3 ترتيبُ الحقوق وحدُّ الثلث والاستغراق · A6 الثبات والتناسب.
 */
class TarikaTest {

    // ── قارئُ JSON صغير: لا اعتمادات في الحزمة (كما في المحرك) ─────────────────────────────
    private class Json(private val s: String) {
        private var i = 0
        fun parse(): Any? = value().also { ws(); require(i == s.length) { "ذيلٌ زائد عند $i" } }
        private fun ws() { while (i < s.length && s[i].isWhitespace()) i++ }
        private fun value(): Any? {
            ws()
            return when (val c = s[i]) {
                '{' -> obj()
                '[' -> arr()
                '"' -> str()
                't' -> { i += 4; true }
                'f' -> { i += 5; false }
                'n' -> { i += 4; null }
                else -> if (c == '-' || c.isDigit()) num() else error("محرفٌ غير متوقَّع '$c' عند $i")
            }
        }
        private fun obj(): Map<String, Any?> {
            val m = LinkedHashMap<String, Any?>(); i++; ws()
            if (s[i] == '}') { i++; return m }
            while (true) {
                ws(); val k = str(); ws(); require(s[i] == ':'); i++
                m[k] = value(); ws()
                if (s[i] == ',') { i++; continue }
                require(s[i] == '}'); i++; return m
            }
        }
        private fun arr(): List<Any?> {
            val l = mutableListOf<Any?>(); i++; ws()
            if (s[i] == ']') { i++; return l }
            while (true) {
                l += value(); ws()
                if (s[i] == ',') { i++; continue }
                require(s[i] == ']'); i++; return l
            }
        }
        private fun str(): String {
            require(s[i] == '"'); i++
            val b = StringBuilder()
            while (s[i] != '"') {
                if (s[i] == '\\') { i++; b.append(if (s[i] == 'n') '\n' else s[i]) } else b.append(s[i])
                i++
            }
            i++; return b.toString()
        }
        private fun num(): Long {
            val st = i; if (s[i] == '-') i++
            while (i < s.length && s[i].isDigit()) i++
            return s.substring(st, i).toLong()
        }
    }

    private fun root(): File =
        generateSequence(File("").absoluteFile) { it.parentFile }.first { File(it, "settings.gradle.kts").exists() }

    @Suppress("UNCHECKED_CAST")
    private fun Any?.obj() = this as Map<String, Any?>
    private fun big(x: Any?) = BigInteger(x as String)
    private fun frac(x: Any?) = BigFraction.parse(x as String)
    private fun heirMap(x: Any?): Map<Heir, BigFraction> = x.obj().entries.associate { Heir.valueOf(it.key) to frac(it.value) }

    @Test fun `الذهبية بالمبلغ كلها تمرّ`() {
        val lines = File(root(), "qa/fixtures/faraid_golden/tarika.jsonl").readLines().filter { it.isNotBlank() }
        assertTrue("الذهبية بالمبلغ أقلّ من عشرين: ${lines.size}", lines.size >= 20)
        val failures = mutableListOf<String>()
        val ids = mutableSetOf<String>()
        for (line in lines) {
            val c = Json(line).parse().obj()
            val id = "${c["id"]} ${c["name"]}"
            assertTrue("معرّفٌ مكرّر: $id", ids.add(c["id"] as String))
            assertTrue("حالةٌ بلا شرح: $id", (c["note"] as String).isNotBlank())
            val estate = c["heirs"].obj().entries.associate { Heir.valueOf(it.key) to (it.value as Long).toInt() }
            val tarika = Tarika(
                gross = big(c["gross"]), minorPerMajor = c["minor_per_major"] as Long,
                funeral = big(c["funeral"]), debts = big(c["debts"]), securedDebts = big(c["secured_debts"]),
                wasaya = (c["wasaya"] as List<*>).map { w ->
                    Wasiyya(big(w.obj()["amount"]), (w.obj()["to"] as String?)?.let { Heir.valueOf(it) })
                },
            )
            val r = TarikaSolver.solve(estate, tarika, (c["madhhab"] as String?)?.let { Madhhab.valueOf(it) })
            val e = c["expect"].obj()
            fun check(what: String, want: Any?, got: Any?) { if (want != got) failures += "$id: $what = $got ≠ $want" }

            val wantUnsupported = e["unsupported"] as String?
            check("الامتناع", wantUnsupported, r.unsupported?.name)
            if (wantUnsupported != null) {
                check("حُلّت وهي ممتنعة", false, r.solved)
                check("أنصبةٌ مع الامتناع", emptyMap<Heir, BigFraction>(), r.perHead)
                continue
            }
            if (!r.solved) { failures += "$id: لم تُحلّ (${r.solution?.unsupported})"; continue }
            check("الاستغراق", e["istighraq"] ?: false, r.istighraq)
            e["funeral_paid"]?.let { check("التجهيز", big(it), r.funeralPaid) }
            e["funeral_unpaid"]?.let { check("ما لم يكفه من التجهيز", big(it), r.funeralUnpaid) }
            e["debts_paid"]?.let { check("الدين", big(it), r.debtsPaid) }
            e["debts_unpaid"]?.let { check("ما بقي من الدين", big(it), r.debtsUnpaid) }
            e["thuluth"]?.let { check("الثلث", frac(it), r.thuluth) }
            e["wasaya_executed"]?.let { l -> check("المنفَّذ", (l as List<*>).map(::frac), r.wasayaExecuted) }
            e["wasaya_mawquf"]?.let { l -> check("الموقوف", (l as List<*>).map(::frac), r.wasayaMawquf) }
            e["heritable"]?.let { check("الموروث", frac(it), r.heritable) }
            e["per_head"]?.let { check("نصيب الرأس", heirMap(it), r.perHead) }
            check("بيت المال", e["bayt_al_mal"]?.let(::frac) ?: BigFraction.ZERO, r.baytAlMal)
            e["refused_per_head"]?.let { check("إن رُدّ الموقوف", heirMap(it), r.refusedPerHead) }
            e["undivided_minor"]?.let { check("ما لا ينقسم", frac(it), r.undividedMinor()) }
            e["codes"]?.let { check("الرموز", it, r.codes) }
            // وفي كلّ حالةٍ ذهبية حارسُ A2 نفسُه
            check("المجموع (A2)", BigFraction.of(tarika.gross), r.accounted())
        }
        assertTrue(failures.joinToString("\n"), failures.isEmpty())
    }

    // ── المولّد: تركاتٌ عشوائيةٌ حتميّة بالبذرة (كما في `FaraidInvariantsTest`) ─────────────────
    private val SINGLE = setOf(
        Heir.HUSBAND, Heir.FATHER, Heir.MOTHER, Heir.GRANDFATHER, Heir.GRANDMOTHER_MAT, Heir.GRANDMOTHER_PAT,
        Heir.MAT_GRANDFATHER,
    )
    private val HEIRS = Heir.entries.filter { it !in listOf(Heir.HAML, Heir.MAFQUD, Heir.KHUNTHA) }

    private fun estate(rnd: Random): Estate {
        val e = List(rnd.nextInt(1, 5)) { HEIRS[rnd.nextInt(HEIRS.size)] }.associateWith { rnd.nextInt(1, 4) }.toMutableMap()
        if (Heir.HUSBAND in e && Heir.WIFE in e) e.remove(if (rnd.nextBoolean()) Heir.HUSBAND else Heir.WIFE)
        e.keys.filter { it in SINGLE }.forEach { e[it] = 1 }
        return e
    }

    /** مبلغٌ عشوائيّ يمتدّ من الصفر إلى ما فوق حدّ `Long` (لتُختبر طبقة `BigInteger` حقاً). */
    private fun amount(rnd: Random): BigInteger = when (rnd.nextInt(4)) {
        0 -> BigInteger.valueOf(rnd.nextLong(0, 1000))
        1 -> BigInteger.valueOf(rnd.nextLong(0, 10_000_000))
        2 -> BigInteger.valueOf(rnd.nextLong(0, Long.MAX_VALUE))
        else -> BigInteger.valueOf(rnd.nextLong(0, Long.MAX_VALUE)) * BigInteger.valueOf(rnd.nextLong(1, 1_000_000_000))
    }

    private fun tarika(rnd: Random, e: Estate): Tarika {
        val gross = amount(rnd)
        val part = { if (rnd.nextInt(3) == 0) BigInteger.ZERO else gross / BigInteger.valueOf(rnd.nextLong(1, 20)) }
        val wasaya = List(rnd.nextInt(0, 4)) {
            val to = if (rnd.nextBoolean()) null else (e.keys + HEIRS).random(rnd)
            Wasiyya(gross / BigInteger.valueOf(rnd.nextLong(1, 8)), to)
        }
        return Tarika(gross, funeral = part(), debts = part(), wasaya = wasaya,
            securedDebts = if (rnd.nextInt(5) == 0) part() else BigInteger.ZERO)
    }

    private val MADHAHIB = listOf(null) + Madhhab.entries

    /** A2: كلُّ ما خرج من التركة = الإجماليُّ مساواةً تامّة، والموروثُ = مجموعُ الأنصبة وبيت المال. */
    @Test fun `A2 المجموع يساوي التركة بلا باق في عشرة آلاف تركة بكل مذهب`() {
        val rnd = Random(1441)
        var solved = 0
        var withFraction = 0
        var beyondLong = 0
        repeat(2_500) {
            val e = estate(rnd)
            val t = tarika(rnd, e)
            for (m in MADHAHIB.drop(1)) {
                val r = TarikaSolver.solve(e, t, m)
                if (!r.solved) continue
                solved++
                assertEquals("A2: مجموع ما خرج ≠ التركة في $e $t $m", BigFraction.of(t.gross), r.accounted())
                assertEquals("الموروث ≠ الأنصبة + بيت المال في $e $t $m",
                    r.heritable, r.byHeir.values.sumExact() + r.baytAlMal)
                // ولا مبلغَ سالب، ولا كسرَ يتجاوز الوحدة الصغرى في «ما لا ينقسم» لكلّ رأس
                (r.perHead.values + r.wasayaExecuted + r.wasayaMawquf + r.baytAlMal).forEach {
                    assertFalse("مبلغٌ سالب في $e $t $m", it.isNegative)
                }
                assertTrue(r.undividedMinor() < BigFraction.of(r.heads.values.sum().toLong() + 1))
                // والموقوف إن رُدّ يرجع إرثاً بالسهام نفسها، كاملاً لا ينقص
                assertEquals(r.mawquf, r.refusedPerHead.entries.map { (h, v) -> v * (r.heads[h] ?: 0).toLong() }.sumExact() + r.refusedBaytAlMal)
                if (r.perHead.values.any { !it.isInteger }) withFraction++
                if (t.gross.bitLength() >= 63) beyondLong++
            }
        }
        assertTrue("عيّنة الحلّ صغيرة: $solved", solved >= 5_000)
        assertTrue("لم تُختبر قسمةٌ لا تنقسم: $withFraction", withFraction > 100)
        assertTrue("لم تُختبر مبالغُ فوق حدّ Long: $beyondLong", beyondLong > 100)
    }

    /** A3: التجهيز ← الدين ← الوصية في حدود ثلث الباقي ← الإرث؛ والاستغراقُ «لا إرث». */
    @Test fun `A3 ترتيب الحقوق وحد الثلث والاستغراق`() {
        val rnd = Random(733)
        var istighraq = 0
        var zaida = 0
        repeat(2_500) {
            val e = estate(rnd)
            val t = tarika(rnd, e)
            for (m in MADHAHIB) {
                val r = TarikaSolver.solve(e, t, m)
                if (r.unsupported != null) {
                    // الامتناعُ لا يُخرج رقماً: لا أنصبةَ ولا وصايا
                    assertTrue(r.perHead.isEmpty() && r.wasayaExecuted.isEmpty())
                    continue
                }
                // ١. التجهيز أوّلاً من رأس المال كاملاً — إلا أن يزاحمه المتعلّقُ بالعين وفي المذهب تقديمُه (D-227)
                val clash = t.securedDebts.signum() > 0 && t.funeral.signum() > 0 && t.funeral + t.securedDebts > t.gross
                val ayn = if (clash && TarikaCode.daynBiAynOrder(m) == TarikaCode.DAYN_AL_AYN_QABLA_AL_TAJHIZ)
                    t.securedDebts.min(t.gross) else BigInteger.ZERO
                assertEquals(t.funeral.min(t.gross - ayn), r.funeralPaid)
                // ٢. ثم الدين ممّا بعد التجهيز
                val debts = t.debts + t.securedDebts
                assertEquals(debts.min(t.gross - r.funeralPaid), r.debtsPaid)
                assertEquals(t.gross - r.funeralPaid - r.debtsPaid, r.baqi)
                if (r.baqi.signum() == 0) {
                    // ⛔ لم يبقَ شيء: لا وصيّةَ ولا إرث، ولا أصفارٌ صامتةٌ لكلّ وارث
                    istighraq++
                    assertTrue(r.istighraq && r.solved)
                    assertTrue("أنصبةٌ مع الاستغراق: $e $t", r.perHead.isEmpty() && r.byHeir.isEmpty())
                    assertTrue(r.wasayaExecuted.all { it.isZero })
                    if (debts.signum() > 0) assertTrue(TarikaCode.ISTIGHRAQ in r.codes)
                    continue
                }
                assertFalse(r.istighraq)
                if (!r.solved) continue
                // ٣. المنفَّذُ من الوصايا لا يتجاوز ثلثَ الباقي، ولا وصيّةَ لوارثٍ تنفذ
                assertEquals(BigFraction.of(r.baqi, BigInteger.valueOf(3)), r.thuluth)
                assertTrue("تجاوز الثلث: $e $t $m", r.wasayaExecuted.sumExact() <= r.thuluth)
                val s = r.solution!!
                t.wasaya.forEachIndexed { i, w ->
                    val heir = w.to != null && (s.sharesPerHead[w.to] ?: 0L) > 0L
                    if (heir) {
                        assertTrue("وصيّةٌ لوارثٍ نفذت: $e $w $m", r.wasayaExecuted[i].isZero)
                        if (w.amount.signum() > 0) assertTrue(TarikaCode.WASIYYA_LI_WARITH in r.codes)
                    }
                    // المنفَّذ + الموقوف لا يتجاوزان الوصيّة
                    assertTrue(r.wasayaExecuted[i] + r.wasayaMawquf[i] <= BigFraction.of(w.amount))
                }
                // وما دون الثلث ينفذ كلُّه لغير الوارث، وما زاد يُعلن موقوفاً لا يُفترض
                val ajnabi = t.wasaya.filter { w -> !(w.to != null && (s.sharesPerHead[w.to] ?: 0L) > 0L) }
                    .fold(BigInteger.ZERO) { a, w -> a + w.amount }
                if (BigFraction.of(ajnabi) <= r.thuluth) {
                    assertEquals(BigFraction.of(ajnabi), r.wasayaExecuted.sumExact())
                } else {
                    zaida++
                    assertEquals(r.thuluth, r.wasayaExecuted.sumExact())
                    assertTrue(TarikaCode.WASIYYA_ZAIDA in r.codes)
                    assertTrue(r.mawquf.isPositive)
                }
                // ٤. ثم الإرث بسهام الحلّال نفسه: نصيبُ كلّ رأسٍ إلى الموروث كسهمه إلى المصحّ
                for ((h, v) in r.perHead) assertEquals(
                    r.heritable * BigFraction.of(s.sharesPerHead[h]!!, s.corrected), v,
                )
                // والترتيبُ في الرموز: التجهيز ثم الدين ثم الوصية ثم الإرث
                val order = listOf(TarikaCode.TAJHIZ, TarikaCode.DAYN, TarikaCode.WASIYYA, TarikaCode.IRTH)
                    .map { r.codes.indexOf(it) }.filter { it >= 0 }
                assertEquals(order.sorted(), order)
            }
        }
        assertTrue("الاستغراقُ لم يُختبر: $istighraq", istighraq > 100)
        assertTrue("الوصيّةُ الزائدة لم تُختبر: $zaida", zaida > 100)
    }

    /** A6: المدخلُ نفسُه ⇒ الناتجُ نفسُه، ومضاعفةُ المبالغ كلّها تضاعف كلَّ نصيب. */
    @Test fun `A6 الثبات والتناسب`() {
        val rnd = Random(2026)
        var checked = 0
        repeat(1_500) {
            val e = estate(rnd)
            val t = tarika(rnd, e)
            val k = BigInteger.valueOf(rnd.nextLong(2, 1_000_000))
            for (m in MADHAHIB) {
                val r = TarikaSolver.solve(e, t, m)
                assertEquals("غير حتميّ: $e $t $m", r, TarikaSolver.solve(e, t, m))
                val rk = TarikaSolver.solve(e, t.scaled(k), m)
                assertEquals(r.solved, rk.solved)
                assertEquals(r.unsupported, rk.unsupported)
                assertEquals(r.istighraq, rk.istighraq)
                if (!r.solved) continue
                checked++
                assertEquals(r.perHead.mapValues { it.value * k }, rk.perHead)
                assertEquals(r.baytAlMal * k, rk.baytAlMal)
                assertEquals(r.wasayaExecuted.map { it * k }, rk.wasayaExecuted)
                assertEquals(r.wasayaMawquf.map { it * k }, rk.wasayaMawquf)
                assertEquals(r.heritable * k, rk.heritable)
                assertEquals(r.codes, rk.codes)
            }
        }
        assertTrue("عيّنة الثبات صغيرة: $checked", checked > 3_000)
    }

    /** طبقةُ المبلغ لا تغيّر الحلّال: بلا حقوقٍ، نصيبُ كلّ رأسٍ = التركة × سهمه ÷ المصحّ. */
    @Test fun `بلا حقوق تطابق الحلّال القائم`() {
        val rnd = Random(99)
        repeat(1_000) {
            val e = estate(rnd)
            for (m in MADHAHIB) {
                val s = Faraid.solve(e, m)
                val r = TarikaSolver.solve(e, Tarika(BigInteger.valueOf(s.corrected.coerceAtLeast(1)) * BigInteger.TEN), m)
                assertEquals(s.solved, r.solved)
                assertEquals(s, r.solution)
                if (!s.solved) continue
                for ((h, v) in s.sharesPerHead.filterValues { it > 0 }) {
                    assertEquals(BigFraction.of(v * 10), r.perHead[h])
                }
                assertEquals(BigFraction.of(s.baytAlMal * 10), r.baytAlMal)
            }
        }
    }

    @Test fun `كل رمز امتناع تبلغه تركة حقيقية`() {
        // الدينُ المتعلّقُ بالعين يُعلن بلا مذهبٍ وعند الحنفيّة (لا نصَّ لهم في المخزن، D-227)
        val reaching = mapOf(
            TarikaUnsupported.DAYN_BI_AYN to Triple(mapOf(Heir.SON to 1), Tarika(BigInteger.valueOf(100),
                funeral = BigInteger.valueOf(50), securedDebts = BigInteger.valueOf(60)), Madhhab.HANAFI),
            TarikaUnsupported.WASIYYA_MAA_BAYT_AL_MAL to Triple(mapOf(Heir.DAUGHTER to 1), Tarika(BigInteger.valueOf(300),
                wasaya = listOf(Wasiyya(BigInteger.valueOf(200)))), Madhhab.SHAFII),
        )
        assertEquals(TarikaUnsupported.entries.toSet(), reaching.keys)
        for ((u, et) in reaching) {
            val r = TarikaSolver.solve(et.first, et.second, et.third)
            assertEquals(u, r.unsupported)
            assertFalse(r.solved)
            assertTrue(r.perHead.isEmpty())
        }
    }

    @Test fun `الدين المتعلق بالعين يزاحم التجهيز يرتب بالمذهب المسمى (D-227)`() {
        val son = mapOf(Heir.SON to 1)
        val t = Tarika(BigInteger.valueOf(1000), funeral = BigInteger.valueOf(300), debts = BigInteger.valueOf(100),
            securedDebts = BigInteger.valueOf(800))
        // بلا مذهبٍ وعند الحنفيّة: يُعلن ولا يُرجَّح
        for (m in listOf(null, Madhhab.HANAFI)) {
            assertEquals(TarikaUnsupported.DAYN_BI_AYN, TarikaSolver.solve(son, t, m).unsupported)
        }
        // المالكيّة والشافعيّة: المرهونُ 800 أوّلاً، ثم التجهيزُ ممّا بقي (200 من 300، والباقي 100 لا يُحمَّل على التركة)،
        // والمرسلُ 100 لا يبقى له شيء
        for (m in listOf(Madhhab.MALIKI, Madhhab.SHAFII)) {
            val r = TarikaSolver.solve(son, t, m)
            assertNull(r.unsupported)
            assertTrue(r.solved && r.istighraq)
            assertEquals(BigInteger.valueOf(200), r.funeralPaid)
            assertEquals(BigInteger.valueOf(100), r.funeralUnpaid)
            assertEquals(BigInteger.valueOf(800), r.debtsPaid)
            assertEquals(BigInteger.valueOf(100), r.debtsUnpaid)
            assertEquals(BigFraction.of(1000), r.accounted())
            assertEquals(listOf(TarikaCode.DAYN_AL_AYN_QABLA_AL_TAJHIZ, TarikaCode.DAYN, TarikaCode.TAJHIZ,
                TarikaCode.TAJHIZ_LA_YAKFI, TarikaCode.ISTIGHRAQ), r.codes)
        }
        // الحنابلة: التجهيزُ 300 أوّلاً، ثم الدينُ ممّا بقي 700 من 900
        val h = TarikaSolver.solve(son, t, Madhhab.HANBALI)
        assertTrue(h.solved && h.istighraq)
        assertEquals(BigInteger.valueOf(300), h.funeralPaid)
        assertEquals(BigInteger.ZERO, h.funeralUnpaid)
        assertEquals(BigInteger.valueOf(700), h.debtsPaid)
        assertEquals(BigInteger.valueOf(200), h.debtsUnpaid)
        assertEquals(listOf(TarikaCode.AL_TAJHIZ_QABLA_DAYN_AL_AYN, TarikaCode.TAJHIZ, TarikaCode.DAYN, TarikaCode.ISTIGHRAQ), h.codes)
        // والتركةُ إن كفتهما فلا أثرَ للترتيب ولا رمزَ خلافٍ في أيّ مذهب
        val ok = t.copy(gross = BigInteger.valueOf(2000))
        for (m in MADHAHIB) {
            val r = TarikaSolver.solve(son, ok, m)
            assertTrue(r.codes.none { it.startsWith("khilaf:") })
            assertEquals(BigInteger.valueOf(300), r.funeralPaid)
            assertEquals(BigInteger.valueOf(900), r.debtsPaid)
        }
        // ولا تزاحمَ بلا تجهيز: متعلّقٌ بالعين وحده يزيد على التركة استغراقٌ في كلّ مذهبٍ وبلا مذهب، لا امتناع (D-236)
        for (m in MADHAHIB) {
            val r = TarikaSolver.solve(son, Tarika(BigInteger.valueOf(1000), securedDebts = BigInteger.valueOf(1200)), m)
            assertNull(r.unsupported)
            assertTrue(r.solved && r.istighraq)
            assertEquals(BigInteger.valueOf(1000), r.debtsPaid)
            assertEquals(BigInteger.valueOf(200), r.debtsUnpaid)
            assertEquals(listOf(TarikaCode.DAYN, TarikaCode.ISTIGHRAQ), r.codes)
        }
        // وفي التزاحم لا يبقى للورثة شيءٌ في أيّ ترتيب: الترتيبُ يحسم بين الغريم والتجهيز لا الإرث
        for (m in Madhhab.entries.filter { TarikaCode.daynBiAynOrder(it) != null }) {
            val r = TarikaSolver.solve(son, t.copy(debts = BigInteger.ZERO), m)
            assertTrue(r.istighraq && r.perHead.isEmpty())
        }
    }

    @Test fun `امتناع الحلّال يمر بلا رقم وبلا مذهب يعلن موضع الخلاف`() {
        // الجدّ مع الأخ بلا مذهب: الحلّال يُعلن، وطبقةُ المبلغ لا تُخرج رقماً
        val r = TarikaSolver.solve(mapOf(Heir.GRANDFATHER to 1, Heir.FULL_BROTHER to 1), Tarika(BigInteger.valueOf(1000)))
        assertFalse(r.solved)
        assertNull(r.unsupported)
        assertEquals(Unsupported.JADD_MA_AL_IKHWA, r.solution?.unsupported)
        assertTrue(r.perHead.isEmpty())
        // ولكنّ الاستغراق لا يحتاج حلَّ المسألة: لا إرثَ أيّاً كان الورثة
        val g = TarikaSolver.solve(mapOf(Heir.GRANDFATHER to 1, Heir.FULL_BROTHER to 1),
            Tarika(BigInteger.valueOf(1000), debts = BigInteger.valueOf(1000)))
        assertTrue(g.solved && g.istighraq)
    }

    @Test fun `التركة المحالة ترفض والمدخلات السالبة ترفض`() {
        val bad = listOf(
            { TarikaSolver.solve(mapOf(Heir.HUSBAND to 1, Heir.WIFE to 1), Tarika(BigInteger.TEN)) },
            { Tarika(BigInteger.valueOf(-1)) },
            { Tarika(BigInteger.TEN, debts = BigInteger.valueOf(-1)) },
            { Tarika(BigInteger.TEN, minorPerMajor = 0) },
            { Wasiyya(BigInteger.valueOf(-5)) },
        )
        for (b in bad) assertTrue(runCatching { b() }.exceptionOrNull() is IllegalArgumentException)
    }

    @Test fun `الكسر الكبير يطابق الكسر الصغير ويعرض ما دون الوحدة صريحا`() {
        val rnd = Random(5)
        repeat(5_000) {
            val a = Fraction(rnd.nextLong(-1000, 1000), rnd.nextLong(1, 1000))
            val b = Fraction(rnd.nextLong(-1000, 1000), rnd.nextLong(1, 1000))
            assertEquals(BigFraction.of(a + b), BigFraction.of(a) + BigFraction.of(b))
            assertEquals(BigFraction.of(a - b), BigFraction.of(a) - BigFraction.of(b))
            assertEquals(BigFraction.of(a * b), BigFraction.of(a) * BigFraction.of(b))
            if (!b.isZero) assertEquals(BigFraction.of(a / b), BigFraction.of(a) / BigFraction.of(b))
            assertEquals(a.compareTo(b).coerceIn(-1, 1), BigFraction.of(a).compareTo(BigFraction.of(b)).coerceIn(-1, 1))
            val x = BigFraction.of(a)
            assertEquals(x, BigFraction.of(x.whole) + x.rest)
            assertTrue(!x.rest.isNegative && x.rest < BigFraction.ONE)
            assertEquals(x, BigFraction.parse(x.toString()))
        }
        assertEquals("33", BigFraction.of(100, 3).whole.toString())
        assertEquals(BigFraction.of(1, 3), BigFraction.of(100, 3).rest)
        assertEquals(BigFraction.of(-4, 1), BigFraction.of(-10, 3).whole.let { BigFraction.of(it) })
    }

    @Test fun `طفحان Long في الكسر الصغير يرمي ولا يقرب صامتا`() {
        val big = Fraction(Long.MAX_VALUE / 2, 1)
        assertTrue(runCatching { big * Fraction(3) }.exceptionOrNull() is ArithmeticException)
        assertTrue(runCatching { big + big + big }.exceptionOrNull() is ArithmeticException)
    }
}
