package app.fiqhlab.packs.faraid

import java.math.BigDecimal
import java.math.BigInteger

/*
 * MW.6 · المحلِّلُ الحتميّ للوصف الحرّ بالإنجليزية (P-015 §هـ(٢) · D-144 · D-261 · قواعدُ D-262 من مدوّنة المخزن المستقلّة).
 *
 * نظيرُ `WasfParser` العربيّ بالعقد نفسه حرفاً: يُخرج `WasfDraft` (ما فُهم بنداً بنداً، وما لم يُفهم،
 * وأسئلةَ التوضيح برموز `WasfAskCode` نفسها)، قواعدُ ومعجمٌ بلا شبكةٍ ولا نموذجٍ ولا تخزين (INV-07).
 *
 * ⛔⛔ **لا يخمّن:** «brother» بلا full/paternal/maternal، و«grandmother» بلا جهة، و«uncle/aunt/cousin»
 * (في الإنجليزية لا يُعرف جانبُها)، و«children» بلا جنس، والجمعُ بلا عدد — أسئلةٌ لا ملء. وأقاربُ
 * المصاهرة والتبنّي والرِّبابة («son-in-law»، «stepson»، «adopted»، «ex-wife») ليسوا ورثةً بالقرابة
 * فيُسأل عنهم (`UNKNOWN_RELATIVE`) ولا يُملؤون.
 *
 * ⛔⛔ **ولا حسابَ من النصّ:** لا دالّةَ هنا تُرجع `Solution`، والطريقُ إلى `Estate` هو
 * `WasfConfirmed.confirm` نفسُه بعد تأكيد المستخدم.
 */
object WasfParserEn {

    fun parse(text: String): WasfDraft = Run(tokenize(normalize(text))).go()

    // ───────────────────────────── التطبيع والتقطيع ─────────────────────────────

    /** حروفٌ صغيرة، وفاصلةٌ عليا موحّدة، والأرقامُ العربية-الهندية لاتينية. */
    internal fun normalize(s: String): String {
        val sb = StringBuilder(s.length)
        for (ch in s) {
            when {
                ch == '’' || ch == '‘' || ch == '´' || ch == '`' -> sb.append('\'')
                ch == '–' || ch == '—' -> sb.append('-')
                ch in '٠'..'٩' -> sb.append('0' + (ch - '٠'))
                else -> sb.append(ch.lowercaseChar())
            }
        }
        return sb.toString()
    }

    internal enum class K { WORD, NUM, PUNCT, POSS, SYM, HYPHEN, SLASH }
    internal data class Tok(val text: String, val kind: K)

    private val TOKEN = Regex("""\d+(?:[.,]\d+)*|[a-z]+|'s\b|'|[$£€]|-|/|[^\s\da-z]""")

    internal fun tokenize(s: String): List<Tok> {
        val matches = TOKEN.findAll(s).toList()
        return matches.mapIndexedNotNull { index, it ->
            val t = it.value
            when {
                t[0].isDigit() -> Tok(t, K.NUM)
                t[0] in 'a'..'z' -> Tok(t, K.WORD)
                t == "'s" -> Tok(t, K.POSS)
                // نحفظ إضافة ancestor الجمع وحدها؛ لا نغيّر سلوك الأسماء القديمة.
                t == "'" -> if (index > 0 && matches[index - 1].value == "ancestors" &&
                    matches[index - 1].range.last + 1 == it.range.first &&
                    matches.getOrNull(index + 1)?.value?.firstOrNull()?.isLetterOrDigit() == true &&
                    matches[index + 1].value !in setOf("and", "or", "but")) Tok(t, K.POSS) else null
                t == "$" || t == "£" || t == "€" -> Tok(t, K.SYM)
                t == "-" -> Tok(t, K.HYPHEN)
                t == "/" -> Tok(t, K.SLASH)
                else -> Tok(t, K.PUNCT)
            }
        }
    }

    // ───────────────────────────── المعجم ─────────────────────────────

    internal enum class E(val male: Boolean?) {
        SON(true), DAUGHTER(false), CHILD(null), HUSBAND(true), WIFE(false), SPOUSE(null),
        FATHER(true), MOTHER(false), PARENTS(null), GRANDFATHER(true), GRANDMOTHER(false), GRANDPARENTS(null),
        BROTHER(true), SISTER(false), SIBLING(null), UNCLE(true), AUNT(false), COUSIN(null),
        NEPHEW(true), NIECE(false), GRANDSON(true), GRANDDAUGHTER(false), GRANDCHILD(null),
        /** قرابةُ مصاهرةٍ أو رِبابةٍ أو تبنٍّ في كلمةٍ واحدة («stepson»): ليست وارثةً بالنسب. */
        NON_KIN(null),
        /** أصل غير معيّن: لا تُخمن درجته أو جهته أو جنسه. */
        ANCESTOR(null),
    }

    /** `plural`: الصيغةُ جمع؛ `widow`: «widow/widower» تدلّ على جنس المتوفّى. */
    internal data class Noun(val e: E, val plural: Boolean, val widow: Boolean = false)

    private val NOUNS: Map<String, Noun> = buildMap {
        fun n(e: E, sg: List<String>, pl: List<String>) { sg.forEach { put(it, Noun(e, false)) }; pl.forEach { put(it, Noun(e, true)) } }
        n(E.SON, listOf("son", "boy"), listOf("sons", "boys"))
        n(E.DAUGHTER, listOf("daughter", "girl"), listOf("daughters", "girls"))
        n(E.CHILD, listOf("child", "kid"), listOf("children", "kids", "offspring", "childs"))
        n(E.HUSBAND, listOf("husband"), listOf("husbands"))
        n(E.WIFE, listOf("wife"), listOf("wives"))
        put("widow", Noun(E.WIFE, false, widow = true)); put("widows", Noun(E.WIFE, true, widow = true))
        put("widower", Noun(E.HUSBAND, false, widow = true))
        n(E.SPOUSE, listOf("spouse"), listOf("spouses"))
        n(E.FATHER, listOf("father", "dad", "daddy"), listOf("fathers"))
        n(E.MOTHER, listOf("mother", "mom", "mum", "mommy", "mummy"), listOf("mothers"))
        n(E.PARENTS, emptyList(), listOf("parents"))
        n(E.GRANDFATHER, listOf("grandfather", "grandpa", "granddad"), listOf("grandfathers"))
        n(E.GRANDMOTHER, listOf("grandmother", "grandma", "granny", "nan", "nana"), listOf("grandmothers"))
        n(E.GRANDPARENTS, listOf("grandparent"), listOf("grandparents"))
        n(E.ANCESTOR, listOf("ancestor"), listOf("ancestors"))
        n(E.BROTHER, listOf("brother"), listOf("brothers"))
        n(E.SISTER, listOf("sister"), listOf("sisters"))
        n(E.SIBLING, listOf("sibling"), listOf("siblings"))
        n(E.UNCLE, listOf("uncle"), listOf("uncles"))
        n(E.AUNT, listOf("aunt", "auntie", "aunty"), listOf("aunts", "aunties"))
        n(E.COUSIN, listOf("cousin"), listOf("cousins"))
        n(E.NEPHEW, listOf("nephew"), listOf("nephews"))
        n(E.NIECE, listOf("niece"), listOf("nieces"))
        n(E.GRANDSON, listOf("grandson"), listOf("grandsons"))
        n(E.GRANDDAUGHTER, listOf("granddaughter"), listOf("granddaughters"))
        n(E.GRANDCHILD, listOf("grandchild", "grandkid"), listOf("grandchildren", "grandkids"))
        n(E.NON_KIN, listOf("stepson", "stepdaughter", "stepchild", "stepmother", "stepfather", "stepbrother", "stepsister", "stepmom", "stepdad"),
            listOf("stepsons", "stepdaughters", "stepchildren", "stepbrothers", "stepsisters"))
    }

    /** `NOT_MAT`: «non-maternal» (D-262) — شقيقٌ أو لأب، فيُسأل بينهما. */
    internal enum class Adj { FULL, PAT, MAT, HALF, MALE, FEMALE, NON_KIN, LATE, GREAT, NOT_MAT }

    private val ADJ: Map<String, Adj> = mapOf(
        "full" to Adj.FULL, "germane" to Adj.FULL,
        "paternal" to Adj.PAT, "consanguine" to Adj.PAT, "agnate" to Adj.PAT,
        "maternal" to Adj.MAT, "uterine" to Adj.MAT,
        "half" to Adj.HALF,
        "male" to Adj.MALE, "female" to Adj.FEMALE,
        "step" to Adj.NON_KIN, "adopted" to Adj.NON_KIN, "adoptive" to Adj.NON_KIN, "foster" to Adj.NON_KIN, "ex" to Adj.NON_KIN,
        "former" to Adj.NON_KIN, "divorced" to Adj.NON_KIN, "god" to Adj.NON_KIN,
        "late" to Adj.LATE, "deceased" to Adj.LATE,
        "great" to Adj.GREAT,
    )
    /** صفاتٌ لا أثر لها في الإرث («eldest son»، «only daughter»). */
    private val NEUTRAL_ADJ = setOf(
        "elder", "older", "eldest", "oldest", "younger", "youngest", "little", "baby", "only", "surviving", "living", "minor", "adult",
        "married", "unmarried", "single", "biological", "own", "real", "dear", "beloved", "sole", "twin", "infant", "grown", "big",
        "first", "second", "third",
    )

    private val ONES = mapOf(
        "one" to 1, "two" to 2, "three" to 3, "four" to 4, "five" to 5, "six" to 6, "seven" to 7, "eight" to 8, "nine" to 9, "ten" to 10,
        "eleven" to 11, "twelve" to 12, "thirteen" to 13, "fourteen" to 14, "fifteen" to 15, "sixteen" to 16, "seventeen" to 17,
        "eighteen" to 18, "nineteen" to 19,
    )
    private val TENS = mapOf("twenty" to 20, "thirty" to 30, "forty" to 40, "fifty" to 50, "sixty" to 60, "seventy" to 70, "eighty" to 80, "ninety" to 90)
    private val MULT = mapOf(
        "hundred" to 100L, "thousand" to 1_000L, "thousands" to 1_000L, "k" to 1_000L, "grand" to 1_000L,
        "million" to 1_000_000L, "millions" to 1_000_000L, "m" to 1_000_000L, "mn" to 1_000_000L, "mil" to 1_000_000L,
        "billion" to 1_000_000_000L, "bn" to 1_000_000_000L,
    )
    private val CURRENCY = mapOf(
        "$" to WasfCurrency.DOLLAR, "usd" to WasfCurrency.DOLLAR, "dollar" to WasfCurrency.DOLLAR, "dollars" to WasfCurrency.DOLLAR,
        "sar" to WasfCurrency.RIYAL, "riyal" to WasfCurrency.RIYAL, "riyals" to WasfCurrency.RIYAL, "rial" to WasfCurrency.RIYAL, "rials" to WasfCurrency.RIYAL,
        "qar" to WasfCurrency.RIYAL, "omr" to WasfCurrency.RIYAL,
        "dinar" to WasfCurrency.DINAR, "dinars" to WasfCurrency.DINAR, "kwd" to WasfCurrency.DINAR, "jod" to WasfCurrency.DINAR, "bhd" to WasfCurrency.DINAR,
        "dirham" to WasfCurrency.DIRHAM, "dirhams" to WasfCurrency.DIRHAM, "aed" to WasfCurrency.DIRHAM, "mad" to WasfCurrency.DIRHAM,
        "£" to WasfCurrency.POUND, "pound" to WasfCurrency.POUND, "pounds" to WasfCurrency.POUND, "gbp" to WasfCurrency.POUND, "egp" to WasfCurrency.POUND,
        "€" to WasfCurrency.EURO, "euro" to WasfCurrency.EURO, "euros" to WasfCurrency.EURO, "eur" to WasfCurrency.EURO,
        "lira" to WasfCurrency.LIRA, "liras" to WasfCurrency.LIRA, "lire" to WasfCurrency.LIRA,
        "rupee" to WasfCurrency.RUPEE, "rupees" to WasfCurrency.RUPEE, "inr" to WasfCurrency.RUPEE, "pkr" to WasfCurrency.RUPEE,
    )
    private val FRACTIONS = mapOf(
        "half" to (1 to 2), "third" to (1 to 3), "quarter" to (1 to 4), "fourth" to (1 to 4), "fifth" to (1 to 5),
        "sixth" to (1 to 6), "eighth" to (1 to 8),
    )

    private enum class MoneyField { ESTATE, DEBT, BEQUEST, FUNERAL }

    private val KW_DEBT = setOf("debt", "debts", "owed", "owes", "owing", "loan", "loans", "liability", "liabilities", "mortgage", "creditor", "creditors", "borrowed")
    private val KW_BEQUEST = setOf("bequest", "bequests", "bequeathed", "bequeath", "bequeaths", "will", "willed", "legacy", "wasiyya", "wasiyyah", "wasiyah", "bequeathing")
    private val KW_FUNERAL = setOf("funeral", "burial", "shroud", "shrouding", "interment", "burying")
    private val KW_ESTATE_STRONG = setOf("left", "leaves", "leaving", "leave")
    private val KW_ESTATE = setOf("estate", "worth", "assets", "wealth", "savings", "inheritance", "property", "money", "cash", "total", "net", "tarika", "owned", "owns", "fortune")

    private val DEATH = setOf("died", "dies", "die", "dead", "passed", "deceased", "perished", "killed", "predeceased", "departed")
    private val DEATH_SUBJ: Map<String, WasfSex?> = mapOf(
        "man" to WasfSex.MALE, "woman" to WasfSex.FEMALE, "he" to WasfSex.MALE, "she" to WasfSex.FEMALE, "lady" to WasfSex.FEMALE,
        "gentleman" to WasfSex.MALE, "person" to null, "someone" to null, "muslim" to null, "guy" to WasfSex.MALE,
    )
    // ─── D-262: قواعدُ كشفتها مدوّنةُ المخزن المستقلّة (`store_en.jsonl`) ───
    /** ضميرُ الفاعل يدلّ على المتوفّى إذا تلاه فعلُ موتٍ أو ترك («he died» · «she left»)، لا «he acknowledges». */
    private val PRON_VERB = setOf("died", "dies", "die", "passed", "perished", "left", "leaves", "leaving", "had", "has", "have", "survived", "leave",
        "made", "makes", "bequeathed", "willed", "owned", "owns", "owed", "owes")
    /** موانعُ الإرث في صفة القريب («half-free son» · «a slave son» · «apostate brother»): خارجُ الأصناف المدعومة — يُسأل ولا يُملأ. */
    private val IMPEDED = setOf("slave", "enslaved", "mukatab", "apostate", "murderer", "killer", "disbelieving", "unfree")
    /** «his estate» · «her heirs»: المضافُ إليه هو المتوفّى. */
    private val DECEASED_OWN = setOf("estate", "property", "wealth", "assets", "heirs", "inheritors", "death", "tarika", "inheritance")
    /** «inherit from his wife»: المذكورُ بعدها هو المتوفّى لا وارث. */
    private val INHERIT = setOf("inherit", "inherits", "inherited", "inheriting")
    /** ما بعد «of» ولا يجعل القريبَ قريبَ غيرِ المتوفّى («three sons of whom» · «a son of his»). */
    private val OF_OK = setOf("whom", "which", "them", "those", "these", "us", "you", "mine", "his", "hers", "him", "her", "theirs", "ours",
        "deceased", "decedent", "its", "their", "my", "our", "it", "all", "both", "each", "full", "same", "blood")
    private val NEG = setOf("no", "without", "nor", "neither", "never", "none", "not")
    private val DET = setOf("a", "an", "the", "his", "her", "my", "our", "their", "its", "your", "both")
    private val CLAUSE_RESET = setOf("but", "leaving", "left", "survived", "leaves", "has", "had", "have", "with", "plus", "also")
    private val STOP = setOf(
        "and", "or", "a", "an", "the", "of", "to", "in", "is", "are", "was", "were", "be", "been", "by", "who", "whom", "whose", "which", "that",
        "he", "she", "his", "her", "him", "they", "them", "their", "it", "its", "my", "our", "we", "us", "you", "your", "this", "these", "those",
        "survived", "survives", "leaving", "left", "leaves", "has", "had", "have", "with", "plus", "also", "behind", "alive", "still", "living",
        "heirs", "heir", "family", "relatives", "following", "only", "just", "at", "on", "for", "from", "as", "after", "before", "away", "time",
        "recently", "ago", "year", "years", "last", "week", "month", "death", "when", "then", "there", "are", "following", "inheritors", "as",
        "follows", "include", "includes", "including", "besides", "apart", "except", "other", "than", "all", "each", "every", "amount", "sum",
        "approximately", "about", "around", "roughly", "some", "over", "under", "nearly", "almost", "exactly", "remaining", "rest", "if",
        "how", "what", "should", "be", "divided", "distributed", "share", "shares", "calculate", "please", "help", "question", "case",
        "so", "now", "father's", "mother's", "side", "same", "both", "named", "called", "mr", "mrs", "ms", "late", "ago", "will",
        "assets", "estate", "worth", "net", "total", "cash", "money", "property", "savings", "wealth", "inheritance", "fortune",
        "costs", "cost", "expenses", "expense", "fees", "paid", "pay", "charity", "mosque", "friend", "neighbour", "neighbor", "school",
        "build", "orphanage", "poor", "worth", "came", "comes", "to", "up", "out", "into", "upon", "while", "where", "whereas",
        "deceased", "decedent", "man", "woman", "person", "someone", "dear", "beloved", "muslim",
    )

    // ───────────────────────────── التحليل ─────────────────────────────

    /** عنصرُ سلسلة الإضافة (المضافُ إليه أوّلاً: «son's daughter» = [SON, DAUGHTER]). */
    private data class Elem(val noun: Noun, val adjs: Set<Adj>)

    /**
     * D-262: `possessor` «his mother's freedman» (المذكورُ مالكٌ لغير قريب) · `foreign` «the son of Li'an» (قريبُ غيرِ
     * المتوفّى) · `deceasedRef` «inherit from his wife» (هو المتوفّى) · `definite` بأداة التعريف (للإحالة على مذكورٍ قبله).
     */
    private class Mention(
        val chain: List<Elem>, val count: Int?, val pron: WasfSex?, val first: Boolean, val start: Int, val end: Int, val span: String,
        val legatee: Boolean, val possessor: Boolean = false, val foreign: Boolean = false, val deceasedRef: Boolean = false,
        val definite: Boolean = false,
    )

    private data class Pending(val heir: Heir?, val count: Int, val span: String, val pron: WasfSex?, val id: Int)

    private sealed interface R {
        data class Fill(val heirs: List<Heir>) : R
        data object Spouse : R
        data class Ask(val code: WasfAskCode, val options: List<Heir>) : R
    }

    private class Run(val t: List<Tok>) {
        val n = t.size
        val fills = mutableListOf<Pending>()
        val asks = mutableListOf<WasfAsk>()
        val unparsed = mutableListOf<String>()
        val strong = mutableSetOf<WasfSex>()
        var perspective: E? = null
        var neg = false
        var clauseStart = 0
        var seq = 0
        val mentions = mutableListOf<Mention>()
        val mentionIds = mutableListOf<Int>()
        val money = mutableMapOf<MoneyField, WasfMoney?>()
        val moneyConflict = mutableSetOf<MoneyField>()
        var bequestShare: Pair<Int, Int>? = null
        var lastMoneyEnd = -1
        /** ورد فعلُ موتٍ أو تركٍ قبلُ (ما قبله موضعُ المتوفّى: «the son of Li'an dies leaving…»). */
        var seenLeave = false
        /** «a mother (or grandmother)»: «or» بين قريبين بلا نفي — لا يُقطع بواحدٍ منهما (D-262). */
        var orPending = false
        var orFrom: Int? = null
        val weakProns = mutableListOf<WasfSex>()

        fun w(i: Int): String? = t.getOrNull(i)?.takeIf { it.kind == K.WORD }?.text
        fun ask(code: WasfAskCode, span: String, options: List<Heir> = emptyList(), count: Int? = null) { asks += WasfAsk(code, span, options, count) }
        fun spanOf(a: Int, b: Int) = (a until b).joinToString(" ") { t[it].text }.replace(" 's", "'s").replace(" - ", "-")

        fun go(): WasfDraft {
            var i = 0
            while (i < n) {
                val tok = t[i]
                when (tok.kind) {
                    K.PUNCT -> { neg = false; clauseStart = i + 1; if (tok.text !in setOf(",", "(", ")")) orPending = false; i++ }
                    K.HYPHEN, K.POSS, K.SLASH -> i++
                    K.NUM, K.SYM -> i = handleNumber(i)
                    K.WORD -> i = handleWord(i)
                }
            }
            return finish()
        }

        // ─── الأعداد ───

        /** عددٌ بالأرقام أو الكلمات: (القيمة، نهايته، هل فيه مضاعِف). */
        fun number(i: Int): Triple<BigDecimal, Int, Boolean>? {
            var j = i
            var total = BigDecimal.ZERO
            var cur = BigDecimal.ZERO
            var any = false
            var mult = false
            var afterMult = false
            while (j < n) {
                val tk = t[j]
                if (tk.kind == K.NUM) {
                    if (any) break
                    val v = digits(tk.text) ?: return null
                    cur = v; any = true; j++; continue
                }
                if (tk.kind == K.HYPHEN && any && w(j + 1) in ONES) { j++; continue }       // «twenty-five»
                val s = w(j) ?: break
                when {
                    s in ONES -> { if (any && cur.signum() != 0 && cur.remainder(BigDecimal.TEN).signum() != 0) break; cur += BigDecimal(ONES.getValue(s)); afterMult = false }
                    s in TENS -> { if (any && cur.remainder(BigDecimal(100)).signum() != 0) break; cur += BigDecimal(TENS.getValue(s)); afterMult = false }
                    s in MULT && any -> {
                        val m = BigDecimal(MULT.getValue(s))
                        if (s == "hundred") cur = (if (cur.signum() == 0) BigDecimal.ONE else cur) * m
                        else { total += (if (cur.signum() == 0) BigDecimal.ONE else cur) * m; cur = BigDecimal.ZERO; mult = true }
                        afterMult = true
                    }
                    // «one hundred and twenty»: «and» بين أجزاء العدد بعد مضاعِفٍ وحده («5,000 and two sons» عددان)
                    s == "and" && afterMult && w(j + 1)?.let { it in ONES || it in TENS } == true -> {}
                    s == "a" && !any && w(j + 1)?.let { it in MULT && it != "k" && it != "m" } == true -> { cur = BigDecimal.ONE; any = true }
                    else -> break
                }
                any = true; j++
            }
            return if (any) Triple(total + cur, j, mult) else null
        }

        fun digits(s: String): BigDecimal? = when {
            Regex("""\d{1,3}(\.\d{3})+""").matches(s) -> null                // «120.000»: لا يُخمَّن
            Regex("""\d{1,3}(,\d{3})+""").matches(s) -> BigDecimal(s.replace(",", ""))
            Regex("""\d+""").matches(s) -> BigDecimal(s)
            Regex("""\d+\.\d+""").matches(s) -> BigDecimal(s)
            else -> null
        }

        fun handleNumber(i: Int): Int {
            var j = i
            var currency: WasfCurrency? = null
            if (t[j].kind == K.SYM) { currency = CURRENCY[t[j].text]; j++ }
            val num = number(j) ?: run { if (currency == null) unparsed += t[i].text; return i + 1 }
            var end = num.second
            // «1/3»: كسرُ وصية
            if (currency == null && t.getOrNull(end)?.kind == K.SLASH && t.getOrNull(end + 1)?.kind == K.NUM) {
                val a = num.first.toInt(); val b = t[end + 1].text.toIntOrNull()
                if (b != null && bequestBefore(i) && a in 1..b) { setShare(a to b); return end + 2 }
            }
            // عدٌّ لوارث: «three sons» · «2 daughters»
            if (currency == null && !num.third) {
                val c = num.first.toIntExact()
                if (c != null && c in 1..60 && startsMention(end)) return mention(end, c, i)
            }
            w(end)?.let { cw -> CURRENCY[cw]?.let { if (currency == null) currency = it; end++ } }
            // D-262: «one of them» · «two paternal cousins and one of them»: عددٌ بالكلمات بلا عملةٍ ولا مضاعِف، أو قبل «of»، ليس مبلغاً
            if (currency == null && !num.third && (t[j].kind == K.WORD || w(end) == "of")) { (i until end).forEach { unparsed += t[it].text }; return end }
            val field = moneyFieldBefore(i) ?: fieldAfter(end)
            if (!num.third && currency == null && field == null) { (i until end).forEach { unparsed += t[it].text }; return end }
            val units = num.first.stripTrailingZeros().let { if (it.scale() <= 0) it.toBigIntegerExact() else null }
            if (units == null) { (i until end).forEach { unparsed += t[it].text }; return end }
            val f = field ?: MoneyField.ESTATE
            if (f in money) moneyConflict += f else money[f] = WasfMoney(units, currency)
            lastMoneyEnd = end
            return end
        }

        fun BigDecimal.toIntExact(): Int? = try { stripTrailingZeros().intValueExact() } catch (_: ArithmeticException) { null }

        fun setShare(fr: Pair<Int, Int>) { if (bequestShare != null && bequestShare != fr) moneyConflict += MoneyField.BEQUEST else bequestShare = fr }

        fun bequestBefore(i: Int): Boolean = (i - 1 downTo maxOf(0, i - 6)).any { w(it) in KW_BEQUEST }

        fun moneyFieldBefore(i: Int): MoneyField? {
            var general = false
            var k = i - 1
            while (k > maxOf(lastMoneyEnd - 1, i - 9, -1)) {
                if (t[k].kind == K.PUNCT && t[k].text != ",") break
                val s = w(k)
                when {
                    s == null -> {}
                    s in KW_DEBT -> return MoneyField.DEBT
                    s in KW_BEQUEST -> return MoneyField.BEQUEST
                    s in KW_FUNERAL -> return MoneyField.FUNERAL
                    s in KW_ESTATE_STRONG -> return MoneyField.ESTATE
                    s in KW_ESTATE -> general = true
                }
                k--
            }
            return if (general) MoneyField.ESTATE else null
        }

        /** الكلمةُ بعد المبلغ تُعيّن حقله إن لم يُعيَّن قبله: «5,000 in debts» · «3,000 for the funeral». */
        fun fieldAfter(j: Int): MoneyField? {
            for (k in j until minOf(n, j + 4)) {
                val s = w(k) ?: return null
                when (s) {
                    in KW_DEBT -> return MoneyField.DEBT
                    in KW_FUNERAL -> return MoneyField.FUNERAL
                    in KW_BEQUEST -> return MoneyField.BEQUEST
                }
                if (s !in setOf("in", "for", "the", "of", "his", "her", "as", "on")) return null
            }
            return null
        }

        // ─── الكلمات ───

        fun startsMention(j: Int): Boolean {
            var k = j
            while (k < n) {
                val s = w(k)
                if (t[k].kind == K.HYPHEN) { k++; continue }
                if (s == null) return false
                if (s in NOUNS) return true
                if (s in ADJ || s in NEUTRAL_ADJ) { k++; continue }
                if (s == "non" && t.getOrNull(k + 1)?.kind == K.HYPHEN) { k += 2; continue }
                return false
            }
            return false
        }

        fun handleWord(i: Int): Int {
            val s = t[i].text
            // «a third of his estate» · «one third» · «one-third» بعد كلمة وصية (لا «divided in half»)
            if ((s == "a" || s == "one") && bequestBefore(i)) {
                val k = if (t.getOrNull(i + 1)?.kind == K.HYPHEN) i + 2 else i + 1
                FRACTIONS[w(k)]?.let { fr -> setShare(fr); return k + 1 }
            }
            if (s in NEG) { neg = true; return i + 1 }
            if (s == "or" && !neg) { orPending = true; orFrom = mentionIds.lastOrNull(); return i + 1 }
            if (s == "and" || s == "but") { if (s == "but" || w(i + 1) !in NEG) neg = false; if (s == "but") clauseStart = i + 1; return i + 1 }
            if (s in CLAUSE_RESET) {
                // D-262: «the Li'an child leaving his mother»: القريبُ الوحيدُ المذكورُ قبل أوّل فعل تركٍ هو المتوفّى
                if (s in KW_ESTATE_STRONG && !seenLeave) subjectIsDeceased(i)
                if (s in KW_ESTATE_STRONG || s == "survived") seenLeave = true
                neg = false; clauseStart = i + 1; return i + 1
            }
            if (s in DEATH) return handleDeath(i)
            if (s == "pregnant" || s == "unborn" || s == "fetus" || s == "foetus" || s == "expecting") { ask(WasfAskCode.HAML, s, listOf(Heir.HAML)); return i + 1 }
            if (s == "missing") return attachToLast(i, WasfAskCode.MAFQUD, Heir.MAFQUD)
            if (s == "intersex" || s == "hermaphrodite" || s == "khuntha") return attachToLast(i, WasfAskCode.KHUNTHA, Heir.KHUNTHA)
            if ((s == "me" || s == "i" || s == "myself" || s == "us" || s == "we") && !neg) { ask(WasfAskCode.PERSPECTIVE, s); return i + 1 }
            if (s == "he" || s == "she") { if (w(i + 1) in PRON_VERB || w(i + 1) in setOf("is", "was") && w(i + 2) == "survived") DEATH_SUBJ[s]?.let { strong += it }; return i + 1 }
            if ((s == "his" || s == "her") && (i + 1..minOf(n - 1, i + 3)).firstOrNull { w(it) !in setOf("muslim", "own", "entire", "whole", "total", "net") }
                    ?.let { w(it) in DECEASED_OWN } == true) {
                strong += if (s == "his") WasfSex.MALE else WasfSex.FEMALE; return i + 1
            }
            if (s in DEATH_SUBJ && w(i + 1)?.let { it in DEATH || it == "who" } == true) { DEATH_SUBJ[s]?.let { strong += it }; return i + 1 }
            // «The deceased, a man, left…»: «man/woman» لا تكون وارثاً، فهي المتوفّى
            if (s == "man" || s == "woman") { DEATH_SUBJ[s]?.let { strong += it }; return i + 1 }
            if (s in ONES || s in TENS || s in setOf("a", "an", "both", "his", "her", "my", "our", "the") || s in ADJ || s in NEUTRAL_ADJ || s in NOUNS) {
                if (s in ONES || s in TENS) {
                    val num = number(i)
                    if (num != null && !num.third && !startsMention(num.second)) return handleNumber(i)
                }
                mentionAt(i)?.let { return it }
            }
            if (s in ONES || s in TENS || s in MULT) return handleNumber(i)
            if (s !in STOP && s !in KW_DEBT && s !in KW_BEQUEST && s !in KW_FUNERAL && s !in KW_ESTATE && s !in CURRENCY && s !in ADJ && s !in NEUTRAL_ADJ) unparsed += s
            return i + 1
        }

        fun attachToLast(i: Int, code: WasfAskCode, abstract: Heir): Int {
            val last = mentions.lastOrNull()
            if (last != null && (last.end == i || (last.end until i).all { w(it) in setOf("is", "was", "who", "and", "are", "were", "currently", "still") })) {
                val id = mentionIds.last()
                val taken = fills.filter { it.id == id }
                fills.removeAll { it.id == id }
                ask(code, last.span + " " + t[i].text, taken.mapNotNull { it.heir } + abstract, taken.firstOrNull()?.count)
            } else ask(code, t[i].text, listOf(abstract))
            return i + 1
        }

        /**
         * «my father died» · «the husband died» · «If the sick husband dies» · «the Li'an child leaving…»: القريبُ الوحيدُ
         * المذكورُ أوّلَ الجملة (وما قبله كلماتٌ لا قرابةَ فيها) فاعلاً لفعل الموت أو الترك هو المتوفّى.
         */
        fun subjectIsDeceased(i: Int): Boolean {
            val last = mentions.lastOrNull() ?: return false
            if (!(last.end == i || (last.end until i).all { w(it) in setOf("has", "had", "just", "recently", "sadly") })) return false
            if (!(last.start <= clauseStart + 1 || (clauseStart until last.start).all { t[it].kind == K.WORD && w(it) !in NOUNS && w(it) !in ONES && w(it) !in TENS })) return false
            if (last.pron != null || last.chain.size != 1 || mentions.size != 1) return false
            val id = mentionIds.last()
            fills.removeAll { it.id == id }
            asks.removeAll { it.span == last.span }
            if (last.first) perspective = last.chain[0].noun.e
            last.chain[0].noun.e.male?.let { strong += if (it) WasfSex.MALE else WasfSex.FEMALE }
            mentions.clear(); mentionIds.clear()
            return true
        }

        fun handleDeath(i: Int): Int {
            val s = t[i].text
            val last = mentions.lastOrNull()
            val first = !seenLeave
            seenLeave = true
            if (first && subjectIsDeceased(i)) return i + 1
            if (!first && last != null && last.end == i && last.start <= clauseStart + 1 && last.pron == null && last.chain.size == 1 && mentions.size == 1 && subjectIsDeceased(i)) return i + 1
            // «his mother died before him» · «a son who died»: قريبٌ مات
            if (last != null && (last.end until i).all { w(it) in setOf("who", "has", "had", "already", "also", "is", "was", "sadly", "since", "long") }) {
                val id = mentionIds.last()
                val taken = fills.filter { it.id == id }
                fills.removeAll { it.id == id }
                if (asks.removeAll { it.span == last.span } || taken.isNotEmpty()) ask(WasfAskCode.PREDECEASED, last.span, taken.mapNotNull { it.heir }, taken.firstOrNull()?.count)
                else ask(WasfAskCode.PREDECEASED, last.span)
                return i + 1
            }
            if (s == "passed" && w(i + 1) == "away") return i + 2
            return i + 1
        }

        /** ذكرُ قريب: محدِّد؟ عدد؟ صفات* اسم ('s صفات* اسم)* وصفٌ لاحق* (of محدِّد؟ ذكر)? */
        fun mentionAt(i: Int): Int? = parseMention(i, null, i)?.let { (m, end) -> register(m); end }

        fun mention(j: Int, count: Int, start: Int): Int {
            val r = parseMention(j, count, start) ?: run { unparsed += t[start].text; return j }
            register(r.first)
            return r.second
        }

        fun parseMention(i: Int, preCount: Int?, start: Int): Pair<Mention, Int>? {
            var j = i
            var count = preCount
            var pron: WasfSex? = null
            var first = false
            var legatee = false
            if (start > 0 && w(start - 1) in setOf("to", "for") && (bequestBefore(start) || w(start - 1) == "for")) legatee = true
            var definite = start > 0 && (w(start - 1) == "the" || start > 1 && w(start - 2) == "the" && w(start - 1) !in NOUNS && w(start - 1) !in ADJ)
            // D-262: «inherit from (the non-Muslim) father»: ما بعد «inherit from» هو المتوفّى
            val deceasedRef = run {
                var k = start - 1
                var steps = 0
                while (k >= 0 && steps < 4 && (t[k].kind == K.HYPHEN || t[k].kind == K.WORD && w(k) != "from" && w(k) !in NOUNS)) { k--; steps++ }
                w(k) == "from" && w(k - 1) in INHERIT
            }
            var possessor = false
            var foreign = false
            // لا يتسرّب عدد الأصل إلى المضاف؛ الإضافة الغامضة لا تملأ وارثاً أصلاً.
            fun ancestorAhead(at: Int): Boolean {
                var k = at
                while (k < n) {
                    val word = w(k)
                    if (word in NOUNS) return NOUNS[word]?.e == E.ANCESTOR
                    val numeric = number(k)
                    if (numeric != null) { k = numeric.second; continue }
                    if (t[k].kind == K.HYPHEN || word in DET ||
                        word in ADJ || word in NEUTRAL_ADJ) k++ else return false
                }
                return false
            }
            fun det(ancestorNested: Boolean = false) {
                if (ancestorNested) count = null
                while (true) {
                    if (ancestorNested) {
                        val numeric = number(j)
                        if (numeric != null) {
                            count = numeric.first.toIntExact()?.takeIf { it in 1..60 && !numeric.third }
                            j = numeric.second; continue
                        }
                    }
                    when (w(j)) {
                        "his" -> { pron = WasfSex.MALE; j++ }
                        "her" -> { pron = WasfSex.FEMALE; j++ }
                        "my", "our" -> { first = true; j++ }
                        "a", "an", "one" -> { if (count == null) count = 1; j++ }
                        "the" -> { definite = true; j++ }
                        "their", "its" -> j++
                        "both" -> { count = 2; j++ }
                        else -> {
                            val s = w(j)
                            if (s != null && (s in ONES || s in TENS) && count == null) {
                                val num = number(j) ?: return
                                val c = num.first.toIntExact() ?: return
                                if (c !in 1..60 || num.third) return
                                count = c; j = num.second
                            } else return
                        }
                    }
                }
            }
            fun noun(): Elem? {
                val adjs = mutableSetOf<Adj>()
                while (j < n) {
                    if (t[j].kind == K.HYPHEN) { j++; continue }
                    val s = w(j) ?: return null
                    when {
                        s == "non" && t.getOrNull(j + 1)?.kind == K.HYPHEN && w(j + 2) in setOf("maternal", "uterine") -> { adjs += Adj.NOT_MAT; j += 3 }
                        // D-262: «half-free» · «partially free» · «slave»: مانعٌ لا جهة
                        (s == "half" || s == "partially" || s == "partly") && (if (t.getOrNull(j + 1)?.kind == K.HYPHEN) w(j + 2) else w(j + 1)) in setOf("free", "freed") -> {
                            adjs += Adj.NON_KIN; j += if (t.getOrNull(j + 1)?.kind == K.HYPHEN) 3 else 2
                        }
                        s in IMPEDED -> { adjs += Adj.NON_KIN; j++ }
                        (s == "fully" || s == "free") && w(j + 1).let { it == "free" || it in NOUNS } -> j++
                        s in ADJ -> { adjs += ADJ.getValue(s); j++ }
                        s in NEUTRAL_ADJ -> j++
                        s == "blood" && w(j + 1) in NOUNS -> j++
                        s in NOUNS -> { j++; return Elem(NOUNS.getValue(s), adjs) }
                        else -> return null
                    }
                }
                return null
            }
            det()
            val head = noun() ?: return null
            val headEnd = j
            val chain = mutableListOf(head)
            // «son's daughter» · «my brother's two sons»
            while (t.getOrNull(j)?.kind == K.POSS) {
                val save = j
                j++
                det(chain.any { it.noun.e == E.ANCESTOR } || ancestorAhead(j))
                // D-262: «the daughter's share» · «his mother's freedman»: المذكورُ مالكٌ لغير قريب — لا يُملأ
                val e = noun() ?: run { if (t.getOrNull(save + 1)?.kind == K.WORD) { possessor = true; j = save + 1 } else j = save; null } ?: break
                chain += e
            }
            val post = mutableSetOf<Adj>()
            var nonKin = false
            fun postMods() {
                while (j < n) {
                    if (t[j].kind == K.HYPHEN && w(j + 1) == "in") { j++; continue }
                    // «in-law»
                    if (w(j) == "in" && t.getOrNull(j + 1)?.kind == K.HYPHEN && w(j + 2) == "law" || w(j) == "in" && w(j + 1) == "law") {
                        nonKin = true; j += if (w(j + 1) == "law") 2 else 3; continue
                    }
                    val p = w(j)
                    // وصف صريح ملاصق للأخ/الأخت وحدهما؛ لا نمس الوالدين خارج الكلمات الست.
                    // الحد يمنع امتداد المقارنة والإضافة، ولا يستهلك الترقيم أو رابط القائمة.
                    if (j == headEnd && chain.size == 1 && head.noun.e in setOf(E.BROTHER, E.SISTER) &&
                        p == "by" && w(j + 1) == "the" && w(j + 2) == "same" &&
                        w(j + 3) == "father" && w(j + 4) == "and" && w(j + 5) == "mother") {
                        val next = t.getOrNull(j + 6)
                        // بديل جهة متصل: نمتنع عن الفرع الجديد ونترك الصيغة للقواعد القديمة دون استهلاك.
                        val alternativeStart = if (next?.text == ",") j + 7 else j + 6
                        val sideAlternative = w(alternativeStart) == "or" &&
                            (w(alternativeStart + 1) in setOf("from", "on", "through", "by", "via") ||
                                w(alternativeStart + 1) == "of" && w(alternativeStart + 2) in setOf("the", "same", "both"))
                        if (!sideAlternative && (next == null || next.kind == K.PUNCT && next.text in setOf(".", ",", ";", ":", "!", "?", ")") ||
                            w(j + 6) in setOf("and", "but", "or"))) {
                            post += Adj.FULL; j += 6; continue
                        }
                    }
                    if (p in setOf("from", "on", "through", "by", "via") || (p == "of" && w(j + 1) in setOf("the", "same", "both"))) {
                        var k = j + 1
                        while (w(k) in setOf("the", "his", "her", "a", "same", "my", "their", "side", "of")) k++
                        val side = w(k)
                        val possSide = t.getOrNull(k + 1)?.kind == K.POSS
                        val tail = if (possSide && w(k + 2) == "side") k + 3 else k + 1
                        when {
                            side == "both" && w(k + 1) == "parents" -> { post += Adj.FULL; j = k + 2; continue }
                            side == "parents" && w(j + 1) in setOf("the", "same") -> { post += Adj.FULL; j = k + 1; continue }
                            (side == "father" || side == "dad") && w(k + 1) != "and" -> { post += Adj.PAT; j = tail; continue }
                            (side == "mother" || side == "mom" || side == "mum") && w(k + 1) != "and" -> { post += Adj.MAT; j = tail; continue }
                            side == "paternal" && w(k + 1) == "side" -> { post += Adj.PAT; j = k + 2; continue }
                            side == "maternal" && w(k + 1) == "side" -> { post += Adj.MAT; j = k + 2; continue }
                            // «a son from his first wife»: لا أثر
                            side in setOf("first", "second", "previous", "earlier", "other", "late", "former") && w(k + 1) in setOf("wife", "husband", "marriage") -> { j = k + 2; continue }
                            side in setOf("wife", "marriage", "husband") && p in setOf("from", "by") -> { j = k + 1; continue }
                        }
                    }
                    if (p == "only" || p == "alive" || p == "living") { j++; continue }
                    break
                }
            }
            postMods()
            // «son of his son» · «daughter of a full brother»
            if (w(j) == "of" && w(j + 1) !in setOf("the", "same", "both") || w(j) == "of" && w(j + 1) == "the" && startsMention(j + 2)) {
                val save = j
                j++
                val innerStart = j
                val innerPron = pron; val innerFirst = first
                pron = null; first = false
                val saveCount = count
                det(ancestorAhead(j))
                val e = noun()
                if (e != null) {
                    val inner = mutableListOf(e)
                    while (t.getOrNull(j)?.kind == K.POSS) {
                        val s2 = j; j++; det(inner.any { it.noun.e == E.ANCESTOR } || ancestorAhead(j))
                        val e2 = noun() ?: run { j = s2; null } ?: break
                        inner += e2
                    }
                    chain.addAll(0, inner)
                    count = saveCount
                    if (pron == null) pron = innerPron
                    first = first || innerFirst
                    postMods()
                } else {
                    // D-262: «the son of Li'an» · «the son of a woman» قبل أوّل فعل ترك: موضعُ المتوفّى لا وارث — يُستهلك المضافُ إليه
                    //   ولا يُملأ. وبعده يبقى كما كان («three maternal uncles of different relationships» سؤال)
                    val x = w(j)
                    if (!possessor && !seenLeave && x != null && x !in OF_OK && x !in ADJ && x !in NOUNS && x !in ONES && x !in TENS && x !in NEUTRAL_ADJ) {
                        foreign = true; j++; pron = innerPron; first = innerFirst; count = saveCount
                    } else { j = save; pron = innerPron; first = innerFirst; count = saveCount }
                }
                if (j == innerStart) j = save
            }
            val lastElem = chain.last()
            val chainOut = chain.dropLast(1) + Elem(lastElem.noun, lastElem.adjs + post)
            val outChain = if (nonKin) chainOut.map { Elem(it.noun, it.adjs + Adj.NON_KIN) } else chainOut
            return Mention(outChain, count, pron, first, start, j, spanOf(start, j), legatee, possessor, foreign, deceasedRef, definite) to j
        }

        fun register(m: Mention) {
            val id = ++seq
            // «his mother's agnates»: الضميرُ للمتوفّى دليلٌ ضعيفٌ على جنسه كضمائر الورثة
            if (m.possessor) { m.pron?.let { weakProns += it }; return }
            // D-262: «inherit from his wife» هو المتوفّى؛ و«the son of Li'an» قبل أوّل فعل تركٍ موضعُ المتوفّى — جنسُه دليل، ولا يُملأ
            if (m.deceasedRef || m.foreign) {
                if (m.deceasedRef || !seenLeave) m.chain.last().noun.e.male?.let { strong += if (it) WasfSex.MALE else WasfSex.FEMALE }
                return
            }
            if (neg || m.legatee) return
            mentions += m; mentionIds += id
            val disjunct = orPending
            orPending = false
            resolveMention(m, id)
            // D-262: «a mother (or grandmother)» · «a child, grandchild, or maternal brother»: لا يُقطع بواحد — سؤالٌ لا ملء
            if (disjunct) {
                for (k in listOfNotNull(orFrom, id)) {
                    val taken = fills.filter { it.id == k }
                    if (taken.isEmpty()) continue
                    fills.removeAll { it.id == k }
                    ask(WasfAskCode.UNKNOWN_RELATIVE, taken.first().span, taken.mapNotNull { it.heir })
                }
            }
        }

        fun resolveMention(m: Mention, id: Int) {
            val last = m.chain.last()
            val c: Int? = m.count ?: if (last.noun.plural) null else 1
            if (last.noun.widow) strong += if (last.noun.e == E.WIFE) WasfSex.MALE else WasfSex.FEMALE
            if (m.chain.any { Adj.LATE in it.adjs }) { ask(WasfAskCode.PREDECEASED, m.span, count = c); return }
            if (m.first) {
                val e = m.chain.singleOrNull()?.noun?.e
                when {
                    perspective == E.FATHER && e == E.MOTHER && m.chain.single().adjs.isEmpty() -> fills += Pending(Heir.WIFE, 1, m.span, null, id)
                    perspective == E.MOTHER && e == E.FATHER && m.chain.single().adjs.isEmpty() -> fills += Pending(Heir.HUSBAND, 1, m.span, null, id)
                    else -> ask(WasfAskCode.PERSPECTIVE, m.span, count = c)
                }
                return
            }
            when (val r = resolve(m.chain)) {
                is R.Fill -> {
                    if (r.heirs.size > 1) { r.heirs.forEach { fills += Pending(it, 1, m.span, m.pron, id) }; return }
                    val h = r.heirs.single()
                    // D-262: «a maternal half-brother … the maternal brother»: المعرَّفُ بلا عددٍ إحالةٌ على مذكورٍ قبله لا وارثٌ ثانٍ
                    if (m.definite && m.count == null && !last.noun.plural && fills.any { it.heir == h }) return
                    if (c == null) { ask(WasfAskCode.COUNT, m.span, listOf(h)); return }
                    fills += Pending(h, c, m.span, m.pron, id)
                }
                R.Spouse -> fills += Pending(null, c ?: 1, m.span, m.pron, id)
                is R.Ask -> ask(r.code, m.span, r.options, c)
            }
        }

        fun finish(): WasfDraft {
            val spouseEv = fills.mapNotNull { p ->
                when (p.heir) { Heir.WIFE -> WasfSex.MALE; Heir.HUSBAND -> WasfSex.FEMALE; else -> null }
            }.toSet() + (if (asks.any { it.code == WasfAskCode.COUNT && it.options == listOf(Heir.WIFE) }) setOf(WasfSex.MALE) else emptySet())
            val spousePron = fills.filter { (it.heir == Heir.WIFE || it.heir == Heir.HUSBAND) && it.pron != null }
                .map { if (it.heir == Heir.WIFE) WasfSex.MALE else WasfSex.FEMALE }.toSet()
            val prons = fills.filter { it.heir != null && it.heir != Heir.WIFE && it.heir != Heir.HUSBAND }.mapNotNull { it.pron } + weakProns
            var conflict = false
            val sex: WasfSex? = when {
                strong.size > 1 -> { conflict = true; null }
                strong.size == 1 && spousePron.any { it != strong.single() } -> { conflict = true; null }
                strong.size == 1 -> strong.single()
                spouseEv.size > 1 -> { conflict = true; null }
                spouseEv.size == 1 -> spouseEv.single()
                else -> {
                    val m = prons.count { it == WasfSex.MALE }; val f = prons.count { it == WasfSex.FEMALE }
                    when { m > f -> WasfSex.MALE; f > m -> WasfSex.FEMALE; m > 0 -> { conflict = true; null }; else -> null }
                }
            }
            if (conflict) ask(WasfAskCode.DECEASED_SEX, "")
            val items = mutableListOf<WasfItem>()
            for (p in fills) {
                if (p.heir == null || p.heir == Heir.WIFE || p.heir == Heir.HUSBAND) {
                    val want = when (p.heir) { Heir.WIFE -> WasfSex.MALE; Heir.HUSBAND -> WasfSex.FEMALE; else -> null }
                    val resolved = p.heir ?: when (sex) { WasfSex.MALE -> Heir.WIFE; WasfSex.FEMALE -> Heir.HUSBAND; null -> null }
                    if (resolved == null || (want != null && sex != want)) { ask(WasfAskCode.SPOUSE_KIND, p.span, listOf(Heir.HUSBAND, Heir.WIFE), p.count); continue }
                    items += WasfItem(resolved, p.count, p.span); continue
                }
                if (p.pron != null && (sex == null && conflict || sex != null && p.pron != sex)) { ask(WasfAskCode.PRONOUN_REFERENT, p.span, listOf(p.heir), p.count); continue }
                items += WasfItem(p.heir, p.count, p.span)
            }
            val agg = items.groupBy { it.heir }.mapValues { (_, v) -> v.sumOf { it.count } }
            val bad = mutableSetOf<Heir>()
            if (Heir.HUSBAND in agg && Heir.WIFE in agg) { bad += Heir.HUSBAND; bad += Heir.WIFE }
            listOf(Heir.HUSBAND, Heir.FATHER, Heir.MOTHER, Heir.GRANDFATHER, Heir.GRANDMOTHER_MAT, Heir.GRANDMOTHER_PAT, Heir.MAT_GRANDFATHER)
                .forEach { if ((agg[it] ?: 0) > 1) bad += it }
            if ((agg[Heir.WIFE] ?: 0) > 4) bad += Heir.WIFE
            bad.forEach { h -> ask(WasfAskCode.IMPOSSIBLE, items.filter { it.heir == h }.joinToString(", ") { it.span }, listOf(h), agg[h]) }
            moneyConflict.forEach { ask(WasfAskCode.AMOUNT_CONFLICT, it.name) }
            fun m(f: MoneyField) = if (f in moneyConflict) null else money[f]
            return WasfDraft(
                deceased = sex, items = items.filter { it.heir !in bad },
                estate = m(MoneyField.ESTATE), debt = m(MoneyField.DEBT), bequest = m(MoneyField.BEQUEST), funeral = m(MoneyField.FUNERAL),
                bequestShare = if (MoneyField.BEQUEST in moneyConflict) null else bequestShare,
                asks = asks.toList(), unparsed = unparsed.toList(),
            )
        }
    }

    // ───────────────────────────── حسمُ السلسلة ─────────────────────────────

    private fun fill(h: Heir) = R.Fill(listOf(h))
    private fun ask(c: WasfAskCode, vararg o: Heir) = R.Ask(c, o.toList())
    private val UNKNOWN = R.Ask(WasfAskCode.UNKNOWN_RELATIVE, emptyList())

    /** جهةُ الأخ/الأخت من صفاته: شقيق · لأب · لأم، و«half» وحدها لأبٍ أو لأمّ. */
    private enum class Side { FULL, PAT, MAT, HALF, NONE, CLASH, NOT_MAT }

    private fun side(a: Set<Adj>): Side {
        val s = buildSet {
            if (Adj.FULL in a) add(Side.FULL)
            if (Adj.PAT in a) add(Side.PAT)
            if (Adj.MAT in a) add(Side.MAT)
        }
        return when {
            Adj.NOT_MAT in a -> if (s.isEmpty() && Adj.HALF !in a) Side.NOT_MAT else Side.CLASH
            s.size > 1 -> Side.CLASH
            s.size == 1 -> if (Adj.HALF in a && Side.FULL in s) Side.CLASH else s.single()
            Adj.HALF in a -> Side.HALF
            else -> Side.NONE
        }
    }

    private fun resolve(chain: List<Elem>): R {
        if (chain.any { it.noun.e in setOf(E.NON_KIN, E.ANCESTOR) || Adj.NON_KIN in it.adjs || Adj.GREAT in it.adjs }) return UNKNOWN
        fun sexed(e: Elem): E = when {
            e.noun.e == E.CHILD && Adj.MALE in e.adjs -> E.SON
            e.noun.e == E.CHILD && Adj.FEMALE in e.adjs -> E.DAUGHTER
            e.noun.e == E.SIBLING && Adj.MALE in e.adjs -> E.BROTHER
            e.noun.e == E.SIBLING && Adj.FEMALE in e.adjs -> E.SISTER
            else -> e.noun.e
        }
        val es = chain.map(::sexed)
        val sides = chain.map { side(it.adjs) }
        // «full paternal uncle»: في العمّ والعمّة وابن العمّ «paternal/maternal» جانبٌ لا جهةُ أخوّة، فلا تعارضَ مع «full»
        if (sides.indices.any { sides[it] == Side.CLASH && es[it] !in setOf(E.UNCLE, E.AUNT, E.COUSIN) }) return UNKNOWN
        fun plain(k: Int) = sides[k] == Side.NONE
        return when (chain.size) {
            1 -> {
                val sd = sides[0]
                when (es[0]) {
                    E.SON -> if (plain(0)) fill(Heir.SON) else UNKNOWN
                    E.DAUGHTER -> if (plain(0)) fill(Heir.DAUGHTER) else UNKNOWN
                    E.CHILD -> if (plain(0)) ask(WasfAskCode.CHILD_SEX, Heir.SON, Heir.DAUGHTER) else UNKNOWN
                    E.HUSBAND -> if (plain(0)) fill(Heir.HUSBAND) else UNKNOWN
                    E.WIFE -> if (plain(0)) fill(Heir.WIFE) else UNKNOWN
                    E.SPOUSE -> if (plain(0)) R.Spouse else UNKNOWN
                    E.FATHER -> if (plain(0)) fill(Heir.FATHER) else UNKNOWN
                    E.MOTHER -> if (plain(0)) fill(Heir.MOTHER) else UNKNOWN
                    E.PARENTS -> if (plain(0)) R.Fill(listOf(Heir.FATHER, Heir.MOTHER)) else UNKNOWN
                    E.GRANDFATHER -> when (sd) { Side.PAT -> fill(Heir.GRANDFATHER); Side.MAT -> fill(Heir.MAT_GRANDFATHER); Side.NONE -> ask(WasfAskCode.GRANDFATHER_SIDE, Heir.GRANDFATHER, Heir.MAT_GRANDFATHER); else -> UNKNOWN }
                    E.GRANDMOTHER -> when (sd) { Side.PAT -> fill(Heir.GRANDMOTHER_PAT); Side.MAT -> fill(Heir.GRANDMOTHER_MAT); Side.NONE -> ask(WasfAskCode.GRANDMOTHER_SIDE, Heir.GRANDMOTHER_MAT, Heir.GRANDMOTHER_PAT); else -> UNKNOWN }
                    E.BROTHER -> sib(sd, Heir.FULL_BROTHER, Heir.PAT_BROTHER, WasfAskCode.BROTHER_KIND)
                    E.SISTER -> sib(sd, Heir.FULL_SISTER, Heir.PAT_SISTER, WasfAskCode.SISTER_KIND)
                    E.SIBLING -> if (sd == Side.MAT) fill(Heir.MAT_SIBLING) else UNKNOWN
                    // «uncle» بالإنجليزية عمٌّ أو خال
                    E.UNCLE -> when {
                        Adj.FULL in chain[0].adjs && Adj.MAT !in chain[0].adjs -> fill(Heir.FULL_UNCLE)
                        Adj.MAT in chain[0].adjs && Adj.FULL in chain[0].adjs -> fill(Heir.MAT_UNCLE)
                        Adj.MAT in chain[0].adjs -> ask(WasfAskCode.MAT_UNCLE_KIND, Heir.MAT_UNCLE, Heir.DHU_RAHM)
                        Adj.PAT in chain[0].adjs -> ask(WasfAskCode.UNCLE_KIND, Heir.FULL_UNCLE, Heir.PAT_UNCLE, Heir.DHU_RAHM)
                        sd == Side.HALF -> ask(WasfAskCode.UNCLE_KIND, Heir.PAT_UNCLE, Heir.DHU_RAHM)
                        else -> ask(WasfAskCode.UNCLE_KIND, Heir.FULL_UNCLE, Heir.PAT_UNCLE, Heir.MAT_UNCLE, Heir.DHU_RAHM)
                    }
                    E.AUNT -> when {
                        Adj.PAT in chain[0].adjs -> ask(WasfAskCode.AUNT_KIND, Heir.PAT_AUNT, Heir.DHU_RAHM)
                        Adj.MAT in chain[0].adjs -> ask(WasfAskCode.MAT_AUNT_KIND, Heir.MAT_AUNT, Heir.DHU_RAHM)
                        else -> ask(WasfAskCode.AUNT_KIND, Heir.PAT_AUNT, Heir.MAT_AUNT, Heir.DHU_RAHM)
                    }
                    E.COUSIN -> ask(WasfAskCode.COUSIN_KIND, Heir.FULL_COUSIN, Heir.PAT_COUSIN, Heir.DHU_RAHM)
                    E.NEPHEW -> ask(WasfAskCode.NEPHEW_KIND, Heir.FULL_NEPHEW, Heir.PAT_NEPHEW, Heir.DHU_RAHM)
                    E.NIECE -> ask(WasfAskCode.NIECE_KIND, Heir.BROTHER_DAUGHTER, Heir.SISTER_DAUGHTER, Heir.DHU_RAHM)
                    E.GRANDSON -> ask(WasfAskCode.GRANDCHILD_LINE, Heir.SON_SON, Heir.DAUGHTER_SON)
                    E.GRANDDAUGHTER -> ask(WasfAskCode.GRANDCHILD_LINE, Heir.SON_DAUGHTER, Heir.DAUGHTER_DAUGHTER)
                    E.GRANDCHILD, E.GRANDPARENTS, E.NON_KIN, E.ANCESTOR -> UNKNOWN
                }
            }
            2 -> {
                val (a, b) = es
                val sa = sides[0]
                val sb = sides[1]
                // الوصفُ على الثاني لا يصحّ إلا في إخوة الأب والأم («father's full brother»)
                if (!plain(1) && !((a == E.FATHER || a == E.MOTHER) && (b == E.BROTHER || b == E.SISTER))) return UNKNOWN
                when {
                    a == E.SON && b == E.SON && plain(0) -> fill(Heir.SON_SON)
                    a == E.SON && b == E.DAUGHTER && plain(0) -> fill(Heir.SON_DAUGHTER)
                    a == E.SON && b == E.CHILD && plain(0) -> ask(WasfAskCode.CHILD_SEX, Heir.SON_SON, Heir.SON_DAUGHTER)
                    a == E.DAUGHTER && b == E.SON && plain(0) -> fill(Heir.DAUGHTER_SON)
                    a == E.DAUGHTER && b == E.DAUGHTER && plain(0) -> fill(Heir.DAUGHTER_DAUGHTER)
                    a == E.MOTHER && b == E.MOTHER && plain(0) -> fill(Heir.GRANDMOTHER_MAT)
                    a == E.FATHER && b == E.MOTHER && plain(0) -> fill(Heir.GRANDMOTHER_PAT)
                    a == E.FATHER && b == E.FATHER && plain(0) -> fill(Heir.GRANDFATHER)
                    a == E.MOTHER && b == E.FATHER && plain(0) -> fill(Heir.MAT_GRANDFATHER)
                    a == E.BROTHER && b == E.SON -> when (sa) { Side.FULL -> fill(Heir.FULL_NEPHEW); Side.PAT -> fill(Heir.PAT_NEPHEW); Side.MAT -> fill(Heir.DHU_RAHM)
                        Side.HALF -> ask(WasfAskCode.NEPHEW_KIND, Heir.PAT_NEPHEW, Heir.DHU_RAHM); else -> ask(WasfAskCode.NEPHEW_KIND, Heir.FULL_NEPHEW, Heir.PAT_NEPHEW, Heir.DHU_RAHM) }
                    a == E.BROTHER && b == E.DAUGHTER -> when (sa) { Side.FULL -> fill(Heir.BROTHER_DAUGHTER); Side.PAT, Side.MAT, Side.HALF -> fill(Heir.DHU_RAHM)
                        else -> ask(WasfAskCode.NIECE_KIND, Heir.BROTHER_DAUGHTER, Heir.DHU_RAHM) }
                    a == E.SISTER && b == E.SON -> when (sa) { Side.FULL -> fill(Heir.SISTER_SON); Side.PAT, Side.MAT, Side.HALF -> fill(Heir.DHU_RAHM)
                        else -> ask(WasfAskCode.SISTER_CHILD_KIND, Heir.SISTER_SON, Heir.DHU_RAHM) }
                    a == E.SISTER && b == E.DAUGHTER -> when (sa) { Side.FULL -> fill(Heir.SISTER_DAUGHTER); Side.PAT, Side.MAT, Side.HALF -> fill(Heir.DHU_RAHM)
                        else -> ask(WasfAskCode.SISTER_CHILD_KIND, Heir.SISTER_DAUGHTER, Heir.DHU_RAHM) }
                    a == E.FATHER && b == E.BROTHER && plain(0) -> when (sb) { Side.FULL -> fill(Heir.FULL_UNCLE); Side.PAT -> fill(Heir.PAT_UNCLE); Side.MAT -> fill(Heir.DHU_RAHM)
                        Side.HALF -> ask(WasfAskCode.UNCLE_KIND, Heir.PAT_UNCLE, Heir.DHU_RAHM); else -> ask(WasfAskCode.UNCLE_KIND, Heir.FULL_UNCLE, Heir.PAT_UNCLE, Heir.DHU_RAHM) }
                    a == E.FATHER && b == E.SISTER && plain(0) -> if (sb == Side.FULL) fill(Heir.PAT_AUNT) else if (sb == Side.NONE) ask(WasfAskCode.AUNT_KIND, Heir.PAT_AUNT, Heir.DHU_RAHM) else fill(Heir.DHU_RAHM)
                    a == E.MOTHER && b == E.BROTHER && plain(0) -> if (sb == Side.FULL) fill(Heir.MAT_UNCLE) else if (sb == Side.NONE) ask(WasfAskCode.MAT_UNCLE_KIND, Heir.MAT_UNCLE, Heir.DHU_RAHM) else fill(Heir.DHU_RAHM)
                    a == E.MOTHER && b == E.SISTER && plain(0) -> if (sb == Side.FULL) fill(Heir.MAT_AUNT) else if (sb == Side.NONE) ask(WasfAskCode.MAT_AUNT_KIND, Heir.MAT_AUNT, Heir.DHU_RAHM) else fill(Heir.DHU_RAHM)
                    a == E.UNCLE && b == E.SON -> when {
                        Adj.FULL in chain[0].adjs && Adj.MAT !in chain[0].adjs -> fill(Heir.FULL_COUSIN)
                        Adj.MAT in chain[0].adjs -> fill(Heir.DHU_RAHM)
                        else -> ask(WasfAskCode.COUSIN_KIND, Heir.FULL_COUSIN, Heir.PAT_COUSIN, Heir.DHU_RAHM)
                    }
                    a == E.UNCLE && b == E.DAUGHTER -> fill(Heir.DHU_RAHM)
                    a == E.AUNT && (b == E.SON || b == E.DAUGHTER) -> fill(Heir.DHU_RAHM)
                    else -> UNKNOWN
                }
            }
            else -> if (es.all { it == E.SON } && sides.all { it == Side.NONE }) fill(Heir.SON_SON_LOWER) else UNKNOWN
        }
    }

    private fun sib(sd: Side, full: Heir, pat: Heir, code: WasfAskCode): R = when (sd) {
        Side.FULL -> fill(full); Side.PAT -> fill(pat); Side.MAT -> fill(Heir.MAT_SIBLING)
        Side.HALF -> ask(code, pat, Heir.MAT_SIBLING); Side.NONE -> ask(code, full, pat, Heir.MAT_SIBLING); Side.CLASH -> UNKNOWN
        Side.NOT_MAT -> ask(code, full, pat)
    }
}
