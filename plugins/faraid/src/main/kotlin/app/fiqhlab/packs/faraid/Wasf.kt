package app.fiqhlab.packs.faraid

import java.math.BigDecimal
import java.math.BigInteger

/*
 * MW.6 · المحلِّلُ الحتميّ للوصف الحرّ (P-015 §هـ(٢) · D-144).
 *
 * يحوّل وصفاً عربياً حرّاً («توفي رجل عن زوجة وثلاثة أبناء وأم، وترك 120 ألف ريال») إلى
 * **مسودّة نموذج** (`WasfDraft`): ما فُهم بنداً بنداً، وما لم يُفهم من كلمات، وأسئلةُ توضيحٍ
 * محدّدة عند كلّ غموض. قواعدُ ومعجمٌ فقط: بلا شبكة ولا نموذج ولا تخزينٍ للنصّ (INV-07).
 *
 * ⛔⛔ **لا يخمّن:** «أخ» بلا وصف، و«جدّة» بلا جهة، و«ولد» بلا جنس، و«أبناء» بلا عدد —
 * كلّها أسئلة لا ملء. ودقّةُ ما يُملأ 100٪ شرطُ شحنه، والاسترجاعُ ≥90٪ (P-015).
 *
 * ⛔⛔ **ولا حسابَ من النصّ:** لا دالّةَ هنا تُرجع `Solution`. المسودّةُ لا تكشف خريطةَ ورثةٍ
 * عامّة؛ والطريقُ الوحيد إلى `Estate` هو `WasfConfirmed.confirm` بعد إجابة كلّ سؤال — أي بعد
 * تأكيد المستخدم النموذج في الواجهة (MW.7). ومُنشئ `WasfConfirmed` خاصّ (يحرسه اختبار).
 *
 * والأسئلةُ رموزٌ L0 لا نصوص (INV-11): نصُّها مفتاحٌ في الواجهة بلغتين.
 */

/** جنسُ المتوفّى. */
enum class WasfSex { MALE, FEMALE }

/** العملةُ كما ذُكرت (بلا بلد: «ريال» وحده لا يُعيّن بلده). */
enum class WasfCurrency { RIYAL, DINAR, DIRHAM, POUND, DOLLAR, LIRA, EURO, RUPEE }

/** رموزُ أسئلة التوضيح. كلٌّ سؤالٌ واحدٌ محدّد، وخياراتُه في `WasfAsk.options`. */
enum class WasfAskCode {
    /** جنسُ المتوفّى متعارضُ الدلائل (فعلٌ مذكّر وزوجٌ مثلاً). */
    DECEASED_SEX,
    /** «زوج» مع متوفّى ذكر، أو زوجٌ يخالف جنسَ المتوفّى. */
    SPOUSE_KIND,
    /** «أخ» بلا وصف: شقيق أم لأب أم لأم؟ */
    BROTHER_KIND,
    /** «أخت» بلا وصف. */
    SISTER_KIND,
    /** «جدّ» بلا جهة: أبو الأب أم أبو الأم؟ */
    GRANDFATHER_SIDE,
    /** «جدّة» بلا جهة: أمّ الأم أم أمّ الأب؟ */
    GRANDMOTHER_SIDE,
    /** «ابن أخ» بلا وصف الأخ (ولأمٍّ ذو رحم). */
    NEPHEW_KIND,
    /** «بنت أخ» بلا وصف. */
    NIECE_KIND,
    /** «ابن أخت/بنت أخت» بلا وصف. */
    SISTER_CHILD_KIND,
    /** «عمّ» بلا وصف (ولأمٍّ ذو رحم). */
    UNCLE_KIND,
    /** «ابن عمّ» بلا وصف. */
    COUSIN_KIND,
    /** «عمّة» بلا وصف (ذات رحم). */
    AUNT_KIND,
    /** «خال» بلا وصف. */
    MAT_UNCLE_KIND,
    /** «خالة» بلا وصف. */
    MAT_AUNT_KIND,
    /** «ولد/أولاد» بلا جنس. */
    CHILD_SEX,
    /** «حفيد/حفيدة»: من ابنٍ أم من بنت؟ */
    GRANDCHILD_LINE,
    /** جمعٌ بلا عدد («أبناء»). */
    COUNT,
    /** حملٌ مذكور: جهتُه تُسأل ثم يُحسب بالتقدير. */
    HAML,
    /** مفقودٌ مذكور. */
    MAFQUD,
    /** خنثى مذكور. */
    KHUNTHA,
    /** قريبٌ ذُكر معه موت («وأمّه متوفّاة»): أمات قبله أم بعده؟ */
    PREDECEASED,
    /** قريبٌ بضمير المتكلّم («أمّي») لا تُعرف صلتُه بالمتوفّى بلا سؤال. */
    PERSPECTIVE,
    /** ضميرٌ يعود على غير المتوفّى ظاهراً («توفي عن زوجة وأمّها»). */
    PRONOUN_REFERENT,
    /** قرابةٌ لم تُفهم أو ليست في الأصناف المدعومة («ابن ابن الأخ»، «ابن زوجته»). */
    UNKNOWN_RELATIVE,
    /** مبلغان لحقلٍ واحد. */
    AMOUNT_CONFLICT,
    /** ما لا يجتمع (زوجٌ وزوجة، أبوان اثنان، أكثر من أربع زوجات). */
    IMPOSSIBLE,
}

/** بندٌ مفهوم: وارثٌ بعدده، و`span` الكلماتُ التي فُهم منها (لتُظهرها الواجهة بنداً بنداً). */
data class WasfItem(val heir: Heir, val count: Int, val span: String)

/** سؤالُ توضيح. `options` ما يُختار منه (فارغةٌ = يُدخله المستخدم في النموذج)، و`count` إن عُرف. */
data class WasfAsk(val code: WasfAskCode, val span: String, val options: List<Heir> = emptyList(), val count: Int? = null)

/** مبلغٌ بوحداته كما ذُكر (عددٌ صحيح، بلا فاصلةٍ عائمة). */
data class WasfMoney(val units: BigInteger, val currency: WasfCurrency?)

/**
 * مسودّةُ النموذج من الوصف. ⛔ ليست مدخلاً للحلّال: لا `Estate` فيها، والطريقُ إليه
 * `WasfConfirmed.confirm`. `unparsed` كلماتٌ لم تُستهلك (تُعلَّم بلونها في الواجهة).
 */
data class WasfDraft(
    val deceased: WasfSex?,
    val items: List<WasfItem>,
    val estate: WasfMoney? = null,
    val debt: WasfMoney? = null,
    val bequest: WasfMoney? = null,
    /** الوصيةُ كسراً من المال («أوصى بثلث ماله»): بسطٌ ومقام. */
    val bequestShare: Pair<Int, Int>? = null,
    val funeral: WasfMoney? = null,
    val asks: List<WasfAsk> = emptyList(),
    val unparsed: List<String> = emptyList(),
) {
    /** مجموعُ كلّ وارثٍ فيما فُهم — للاختبار والقياس داخل الوحدة، لا للحساب. */
    internal val heirs: Map<Heir, Int>
        get() = items.groupBy { it.heir }.mapValues { (_, v) -> v.sumOf { it.count } }
}

/**
 * النموذجُ المؤكَّد: لا يُنشأ إلا من مسودّةٍ أُجيب كلُّ سؤالٍ فيها. وهو وحده يحمل `Estate`.
 */
class WasfConfirmed private constructor(
    val estate: Estate,
    val deceased: WasfSex?,
    val draft: WasfDraft,
) {
    companion object {
        /**
         * `answers`: لكلّ سؤالٍ في `draft.asks` (بفهرسه) ما اختاره المستخدم من الورثة بعدده —
         * والخريطةُ الفارغة «لا أحد». وكلُّ مختارٍ من `options` إن لم تكن فارغة.
         * ويُرفض ما بقي سؤالُه بلا جواب، وجنسُ متوفٍّ مسؤولٌ عنه بلا جواب، والتركةُ المحالة.
         */
        fun confirm(
            draft: WasfDraft,
            answers: Map<Int, Map<Heir, Int>>,
            deceased: WasfSex? = draft.deceased,
        ): WasfConfirmed {
            val missing = draft.asks.indices.filter { it !in answers }
            require(missing.isEmpty()) { "أسئلةٌ بلا جواب: $missing" }
            require(answers.keys.all { it in draft.asks.indices }) { "جوابٌ لسؤالٍ غير موجود" }
            if (draft.asks.any { it.code == WasfAskCode.DECEASED_SEX }) {
                require(deceased != null) { "جنسُ المتوفّى لم يُؤكَّد" }
            }
            val estate = draft.heirs.toMutableMap()
            for ((i, picked) in answers) {
                val ask = draft.asks[i]
                for ((h, n) in picked) {
                    require(n >= 0) { "عددٌ سالب" }
                    require(ask.options.isEmpty() || h in ask.options) { "$h ليس من خيارات ${ask.code}" }
                    if (n > 0) estate[h] = (estate[h] ?: 0) + n
                }
            }
            val e = estate.filterValues { it > 0 }
            Faraid.validate(e)
            return WasfConfirmed(e, deceased, draft)
        }
    }
}

/** المحلِّل. حتميٌّ: النصُّ نفسُه يُخرج المسودّةَ نفسَها دائماً. */
object WasfParser {

    fun parse(text: String): WasfDraft = Run(tokenize(normalize(text))).go()

    // ───────────────────────────── التطبيع والتقطيع ─────────────────────────────

    /** يحذف التشكيل والتطويل، ويوحّد الألفات والياء، ويحوّل الأرقام الهندية والفارسية. ⛔ لا يمسّ التاء المربوطة. */
    internal fun normalize(s: String): String {
        val sb = StringBuilder(s.length)
        for (ch in s) {
            when {
                ch in 'ً'..'ٟ' || ch == 'ٰ' || ch == 'ـ' -> {}
                ch == 'أ' || ch == 'إ' || ch == 'آ' || ch == 'ٱ' -> sb.append('ا')
                ch == 'ى' -> sb.append('ي')
                ch in '٠'..'٩' -> sb.append('0' + (ch - '٠'))
                ch in '۰'..'۹' -> sb.append('0' + (ch - '۰'))
                ch == '٫' -> sb.append('.')
                ch == '٬' -> sb.append(',')
                else -> sb.append(ch.lowercaseChar())
            }
        }
        return sb.toString()
    }

    internal enum class K { WORD, NUM, PUNCT }
    internal data class Tok(val text: String, val kind: K)

    private val TOKEN = Regex("""\d+(?:[.,]\d+)*|[ء-ي]+|[^\s\dء-ي]""")

    internal fun tokenize(s: String): List<Tok> = TOKEN.findAll(s).map {
        val t = it.value
        when {
            t[0].isDigit() -> Tok(t, K.NUM)
            t[0] in 'ء'..'ي' -> Tok(t, K.WORD)
            else -> Tok(t, K.PUNCT)
        }
    }.toList()

    // ───────────────────────────── المعجم ─────────────────────────────

    /** رؤوسُ القرابة قبل حسمها إلى `Heir`. */
    internal enum class Head(val male: Boolean?) {
        SON(true), DAUGHTER(false), CHILD(null), WIFE(false), HUSBAND(true), SPOUSE(null),
        FATHER(true), MOTHER(false), PARENTS(null), GF(true), GM(false),
        BROTHER(true), SISTER(false), FULL_BRO(true), FULL_SIS(false),
        UNCLE(true), PAT_AUNT(false), MAT_UNCLE(true), MAT_AUNT(false),
        GRANDSON(true), GRANDDAUGHTER(false),
    }

    /** `num`: 1 مفرد · 2 مثنّى · 0 جمعٌ بلا عدد. `pron`: ضميرُ الغائب المتّصل. `first`: ضميرُ المتكلّم. */
    internal data class Lex(val head: Head, val num: Int, val pron: WasfSex? = null, val first: Boolean = false)

    private val LEX: Map<String, Lex> = buildMap {
        fun plain(h: Head, n: Int, vararg ws: String) = ws.forEach { putIfAbsent(it, Lex(h, n)) }
        fun suffixed(h: Head, n: Int, vararg stems: String) = stems.forEach { s ->
            putIfAbsent(s + "ه", Lex(h, n, WasfSex.MALE))
            putIfAbsent(s + "ها", Lex(h, n, WasfSex.FEMALE))
            putIfAbsent(s + "هم", Lex(h, n))
            putIfAbsent(s + "هما", Lex(h, n))
            putIfAbsent(s + "ي", Lex(h, n, first = true))
            putIfAbsent(s + "نا", Lex(h, n, first = true))
        }
        fun noun(h: Head, sg: List<String>, du: List<String>, pl: List<String>, sgS: List<String>, duS: List<String>, plS: List<String>) {
            plain(h, 1, *sg.toTypedArray()); plain(h, 2, *du.toTypedArray()); plain(h, 0, *pl.toTypedArray())
            suffixed(h, 1, *sgS.toTypedArray()); suffixed(h, 2, *duS.toTypedArray()); suffixed(h, 0, *plS.toTypedArray())
        }
        // ⛔ الترتيب مقصود: `putIfAbsent` يُبقي أوّلَ قراءة. «ابنه» ابنُه لا «ابنة».
        noun(Head.SON, listOf("ابن", "ابنا"), listOf("ابنان", "ابنين"), listOf("ابناء", "بنين", "بنون"),
            listOf("ابن"), listOf("ابني"), listOf("ابناء", "ابنائ", "ابناؤ", "بني"))
        noun(Head.DAUGHTER, listOf("بنت", "بنتا", "ابنة"), listOf("بنتان", "بنتين", "ابنتان", "ابنتين"), listOf("بنات"),
            listOf("بنت", "ابنت"), listOf("بنتي", "ابنتي"), listOf("بنات"))
        noun(Head.CHILD, listOf("ولد", "ولدا"), listOf("ولدان", "ولدين"), listOf("اولاد", "ولاد", "عيال"),
            listOf("ولد"), listOf("ولدي"), listOf("اولاد", "ولاد", "عيال"))
        put("زوجه", Lex(Head.WIFE, 1, WasfSex.MALE))            // زوجُه = زوجتُه (والمكتوبة بالهاء زوجة)
        noun(Head.WIFE, listOf("زوجة", "امراة", "ارملة"), listOf("زوجتان", "زوجتين", "امراتان", "امراتين"), listOf("زوجات", "نسوة"),
            listOf("زوجت", "امرات", "ارملت", "مرت", "مرات", "حرمت"), listOf("زوجتي"), listOf("زوجات"))
        put("زوجها", Lex(Head.HUSBAND, 1, WasfSex.FEMALE)); put("جوزها", Lex(Head.HUSBAND, 1, WasfSex.FEMALE))
        put("بعلها", Lex(Head.HUSBAND, 1, WasfSex.FEMALE))
        put("زوجي", Lex(Head.HUSBAND, 1, first = true)); put("جوزي", Lex(Head.HUSBAND, 1, first = true))
        plain(Head.SPOUSE, 1, "زوج", "زوجا", "جوز")
        noun(Head.PARENTS, emptyList(), listOf("ابوان", "ابوين", "والدان", "والدين"), emptyList(),
            emptyList(), listOf("ابوا", "ابوي", "والدا", "والدي"), emptyList())
        put("والدي", Lex(Head.FATHER, 1, first = true))         // «والدي» أبي (لا «والديَّ»)
        noun(Head.FATHER, listOf("اب", "ابا", "ابو", "والد", "والدا"), emptyList(), emptyList(),
            listOf("ابو", "ابا", "ابي", "والد"), emptyList(), emptyList())
        put("ابي", Lex(Head.FATHER, 1, first = true)); put("ابويا", Lex(Head.FATHER, 1, first = true))
        put("اخي", Lex(Head.BROTHER, 1, first = true)); put("اخويا", Lex(Head.BROTHER, 1, first = true))
        noun(Head.MOTHER, listOf("ام", "والدة", "اما"), emptyList(), emptyList(), listOf("ام", "والدت"), emptyList(), emptyList())
        noun(Head.GF, listOf("جد", "جدا"), listOf("جدان", "جدين"), listOf("اجداد"), listOf("جد"), emptyList(), emptyList())
        noun(Head.GM, listOf("جدة"), listOf("جدتان", "جدتين"), listOf("جدات"), listOf("جدت"), listOf("جدتي"), listOf("جدات"))
        noun(Head.BROTHER, listOf("اخ", "اخا", "اخو"), listOf("اخوان", "اخوين"), listOf("اخوة"),
            listOf("اخو", "اخا", "اخي"), listOf("اخوي"), listOf("اخوت", "اخوان"))
        noun(Head.SISTER, listOf("اخت", "اختا"), listOf("اختان", "اختين"), listOf("اخوات"),
            listOf("اخت"), listOf("اختي"), listOf("اخوات"))
        noun(Head.FULL_BRO, listOf("شقيق", "شقيقا"), listOf("شقيقان", "شقيقين"), listOf("اشقاء"),
            listOf("شقيق"), listOf("شقيقي"), listOf("اشقاء", "اشقائ"))
        noun(Head.FULL_SIS, listOf("شقيقة"), listOf("شقيقتان", "شقيقتين"), listOf("شقيقات"),
            listOf("شقيقت"), listOf("شقيقتي"), listOf("شقيقات"))
        noun(Head.UNCLE, listOf("عم", "عما"), listOf("عمان", "عمين"), listOf("اعمام"), listOf("عم"), listOf("عمي"), listOf("اعمام"))
        noun(Head.PAT_AUNT, listOf("عمة"), listOf("عمتان", "عمتين"), listOf("عمات"), listOf("عمت"), listOf("عمتي"), listOf("عمات"))
        noun(Head.MAT_UNCLE, listOf("خال", "خالا"), listOf("خالان", "خالين"), listOf("اخوال"), listOf("خال"), listOf("خالي"), listOf("اخوال"))
        noun(Head.MAT_AUNT, listOf("خالة"), listOf("خالتان", "خالتين"), listOf("خالات"), listOf("خالت"), listOf("خالتي"), listOf("خالات"))
        noun(Head.GRANDSON, listOf("حفيد", "حفيدا"), listOf("حفيدان", "حفيدين"), listOf("احفاد"),
            listOf("حفيد"), listOf("حفيدي"), listOf("احفاد"))
        noun(Head.GRANDDAUGHTER, listOf("حفيدة"), listOf("حفيدتان", "حفيدتين"), listOf("حفيدات"),
            listOf("حفيدت"), listOf("حفيدتي"), listOf("حفيدات"))
    }

    /** نتيجةُ البحث في المعجم مع ما نُزع من السوابق. */
    internal data class Found(val lex: Lex, val waw: Boolean, val article: Boolean)

    internal fun lookup(w: String): Found? {
        LEX[w]?.let { return Found(it, waw = false, article = false) }
        val noWaw = if (w.startsWith("و") && w.length >= 3) w.substring(1) else null
        noWaw?.let { LEX[it] }?.let { return Found(it, waw = true, article = false) }
        for ((cand, waw) in listOf(w to false, (noWaw ?: "") to true)) {
            if (cand.startsWith("ال") && cand.length >= 4) LEX[cand.substring(2)]?.let { return Found(it, waw, article = true) }
        }
        return null
    }

    // ─────────── الأعداد ───────────

    private val ONES = mapOf(
        "واحد" to 1, "واحدة" to 1, "واحدا" to 1,
        "اثنان" to 2, "اثنين" to 2, "اثنتان" to 2, "اثنتين" to 2, "ثنتان" to 2, "ثنتين" to 2, "اتنين" to 2, "اثنا" to 2, "اثني" to 2, "اثنتا" to 2,
        "ثلاث" to 3, "ثلاثة" to 3, "ثلاثه" to 3, "تلات" to 3, "تلاتة" to 3, "تلاته" to 3,
        "اربع" to 4, "اربعة" to 4, "اربعه" to 4,
        "خمس" to 5, "خمسة" to 5, "خمسه" to 5,
        "ست" to 6, "ستة" to 6, "سته" to 6,
        "سبع" to 7, "سبعة" to 7, "سبعه" to 7,
        "ثمان" to 8, "ثماني" to 8, "ثمانية" to 8, "ثمانيه" to 8, "تمن" to 8, "تمانية" to 8,
        "تسع" to 9, "تسعة" to 9, "تسعه" to 9,
        "عشر" to 10, "عشرة" to 10, "عشره" to 10,
    )
    private val TENS = mapOf(
        "عشرون" to 20, "عشرين" to 20, "ثلاثون" to 30, "ثلاثين" to 30, "تلاتين" to 30, "اربعون" to 40, "اربعين" to 40,
        "خمسون" to 50, "خمسين" to 50, "ستون" to 60, "ستين" to 60, "سبعون" to 70, "سبعين" to 70,
        "ثمانون" to 80, "ثمانين" to 80, "تسعون" to 90, "تسعين" to 90,
    )
    private val HUNDREDS = mapOf(
        "مئة" to 100, "مائة" to 100, "مية" to 100, "ميه" to 100, "مئتان" to 200, "مئتين" to 200, "مئتا" to 200, "مائتا" to 200, "مائتان" to 200, "مائتين" to 200,
        "ثلاثمئة" to 300, "ثلاثمائة" to 300, "اربعمئة" to 400, "اربعمائة" to 400, "خمسمئة" to 500, "خمسمائة" to 500,
        "ستمئة" to 600, "ستمائة" to 600, "سبعمئة" to 700, "سبعمائة" to 700, "ثمانمئة" to 800, "ثمانمائة" to 800,
        "ثمانيمئة" to 800, "تسعمئة" to 900, "تسعمائة" to 900,
    )
    /** المضاعِفات: القيمة، وهل الصيغةُ مثنّى (ألفين = 2000 بلا عدّ قبله). */
    private val MULT = mapOf(
        "الف" to (1_000L to false), "الفا" to (1_000L to false), "الاف" to (1_000L to false), "الوف" to (1_000L to false),
        "الفان" to (1_000L to true), "الفين" to (1_000L to true),
        "مليون" to (1_000_000L to false), "مليونا" to (1_000_000L to false), "ملايين" to (1_000_000L to false),
        "مليونان" to (1_000_000L to true), "مليونين" to (1_000_000L to true),
        "مليار" to (1_000_000_000L to false), "مليارا" to (1_000_000_000L to false), "مليارات" to (1_000_000_000L to false),
    )
    private val CURRENCY = mapOf(
        "ريال" to WasfCurrency.RIYAL, "ريالا" to WasfCurrency.RIYAL, "ريالات" to WasfCurrency.RIYAL,
        "دينار" to WasfCurrency.DINAR, "دينارا" to WasfCurrency.DINAR, "دنانير" to WasfCurrency.DINAR,
        "درهم" to WasfCurrency.DIRHAM, "درهما" to WasfCurrency.DIRHAM, "دراهم" to WasfCurrency.DIRHAM,
        "جنيه" to WasfCurrency.POUND, "جنيها" to WasfCurrency.POUND, "جنيهات" to WasfCurrency.POUND,
        "دولار" to WasfCurrency.DOLLAR, "دولارا" to WasfCurrency.DOLLAR, "دولارات" to WasfCurrency.DOLLAR,
        "ليرة" to WasfCurrency.LIRA, "ليرات" to WasfCurrency.LIRA, "يورو" to WasfCurrency.EURO,
        "روبية" to WasfCurrency.RUPEE, "روبيات" to WasfCurrency.RUPEE,
    )
    private val FRACTIONS = mapOf("ثلث" to (1 to 3), "ربع" to (1 to 4), "سدس" to (1 to 6), "خمس" to (1 to 5), "ثمن" to (1 to 8), "نصف" to (1 to 2))

    // ─────────── الكلمات الوظيفية ───────────

    private enum class MoneyField { ESTATE, DEBT, BEQUEST, FUNERAL }

    private val KW_DEBT = setOf("دين", "دينا", "ديون", "ديونه", "ديونها", "دينه", "دينها", "عليه", "عليها", "مدين", "مدينا", "مديون", "قرض", "قروض", "قرضا", "سلفة")
    private val KW_BEQUEST = setOf("اوصي", "اوصت", "وصية", "وصيه", "وصيته", "وصيتها", "بوصية", "موصي", "موصيا")
    private val KW_FUNERAL = setOf("تجهيز", "تجهيزه", "تجهيزها", "تكفين", "كفن", "كفنه", "دفن", "دفنه", "دفنها", "جنازة", "جنازته", "جنازتها")
    private val KW_ESTATE = setOf("ترك", "تركت", "تركة", "تركته", "تركتها", "خلف", "خلفت", "مال", "ماله", "مالها", "مالا", "اموال", "امواله",
        "مبلغ", "مبلغا", "بمبلغ", "رصيد", "ثروة", "ميراث", "ارث", "قيمتها", "قيمته", "بقيمة", "يملك", "تملك")

    /** أفعالُ الموت وصفاته بجنسها (null للمثنّى والجمع). */
    private val DEATH: Map<String, WasfSex?> = buildMap {
        listOf("مات", "توفي", "هلك", "متوفي", "المتوفي", "ميت", "الميت", "ميتا", "هالك", "الهالك", "المورث", "المرحوم", "مرحوم", "توفاه")
            .forEach { put(it, WasfSex.MALE) }
        listOf("ماتت", "توفيت", "هلكت", "متوفاة", "متوفاه", "المتوفاة", "المتوفاه", "متوفية", "ميتة", "الميتة", "هالكة", "الهالكة",
            "المورثة", "المرحومة", "مرحومة").forEach { put(it, WasfSex.FEMALE) }
        listOf("ماتا", "ماتوا", "متن", "توفيا", "توفوا", "متوفيان", "متوفيين", "متوفون", "متوفين", "متوفيات", "متوفيتان", "متوفيتين", "ميتون", "ميتين", "موتي")
            .forEach { put(it, null) }
    }
    private val DEATH_VERBS = setOf("مات", "توفي", "هلك", "ماتت", "توفيت", "هلكت")
    private val DEATH_PLURAL = setOf("ماتا", "ماتوا", "متن", "توفيا", "توفوا", "متوفيان", "متوفيين", "متوفون", "متوفين", "متوفيات", "متوفيتان", "متوفيتين", "ميتون", "ميتين", "موتي")

    private val SUBJ: Map<String, WasfSex?> = mapOf(
        "رجل" to WasfSex.MALE, "رجلا" to WasfSex.MALE, "شاب" to WasfSex.MALE, "شيخ" to WasfSex.MALE, "طفل" to WasfSex.MALE, "صبي" to WasfSex.MALE,
        "امراة" to WasfSex.FEMALE, "سيدة" to WasfSex.FEMALE, "فتاة" to WasfSex.FEMALE, "طفلة" to WasfSex.FEMALE, "عجوز" to null,
        "شخص" to null, "انسان" to null, "مسلم" to WasfSex.MALE, "مسلمة" to WasfSex.FEMALE, "هالك" to WasfSex.MALE, "هالكة" to WasfSex.FEMALE,
        "رجلان" to null,
    )
    /** ما بعده ليس مُسنَداً إليه الموت (ينتهي عنده التقاطُ اسم المتوفّى). */
    private val SUBJ_STOP = setOf("عن", "وترك", "وتركت", "ترك", "تركت", "تاركا", "تاركة", "مخلفا", "مخلفة", "وخلف", "وخلفت", "وله", "ولها",
        "له", "لها", "وعنده", "وعندها", "عنده", "عندها", "وكان", "وكانت", "قبل", "منذ", "في", "بعد", "وورثته", "وورثتها", "والورثة", "ورثته", "ورثتها")

    private val NEG = setOf("لم", "ليس", "ليست", "ليسوا", "لا", "ولا", "بلا", "بدون", "دون", "مافي", "ماعنده", "ماعندها", "معندوش", "معندهاش", "ولم", "وليس", "وليست")
    private val EXCEPT = setOf("الا", "سوي", "عدا", "ماعدا", "باستثناء", "غير")
    private val RESET = setOf("ترك", "تركت", "وترك", "وتركت", "خلف", "خلفت", "وخلف", "وخلفت", "عن", "لكن", "ولكن", "تاركا", "تاركة", "يرثه", "يرثها", "وارثه", "ورثته", "ورثتها",
        "وله", "ولها", "وعنده", "وعندها", "ولديه", "ولديها")
    private val FILLER = setOf("كان", "كانت", "وكان", "وكانت", "قد", "وقد", "هو", "هي", "ايضا", "قبله", "قبلها", "سابقا", "من", "قبل", "رحمه", "رحمها", "الله", "فقد", "كذلك")
    private val HAML_W = setOf("حامل", "حاملا", "الحامل", "حمل", "الحمل", "جنين", "الجنين", "حبلي")
    private val MAFQUD_W = setOf("مفقود", "مفقودا", "مفقودة", "المفقود", "المفقودة", "مفقودون", "غائب", "غائبا", "غائبة")
    private val KHUNTHA_W = setOf("خنثي", "الخنثي", "خنثيان")
    private val SEX_ADJ = mapOf(
        "ذكر" to WasfSex.MALE, "ذكرا" to WasfSex.MALE, "ذكور" to WasfSex.MALE, "ذكورا" to WasfSex.MALE, "ذكران" to WasfSex.MALE, "ذكرين" to WasfSex.MALE,
        "انثي" to WasfSex.FEMALE, "اناث" to WasfSex.FEMALE, "اناثا" to WasfSex.FEMALE, "انثيان" to WasfSex.FEMALE, "انثيين" to WasfSex.FEMALE,
    )
    private val COUNT_LEAD = setOf("عددهم", "عددهن", "وعددهم", "وعددهن", "عدد", "عددهما")
    private val STOP = setOf(
        "و", "عن", "ترك", "تركت", "وترك", "وتركت", "خلف", "خلفت", "وخلف", "وخلفت", "له", "لها", "لديه", "لديها", "عنده", "عندها", "وله", "ولها",
        "من", "في", "الي", "علي", "هو", "هي", "هم", "هن", "كان", "كانت", "وكان", "وكانت", "قد", "وقد", "ثم", "كما", "ايضا", "فقط", "الورثة", "ورثة",
        "ورثته", "ورثتها", "وورثته", "وورثتها", "والورثة", "وارث", "وارثا", "الوارث", "الوارثون", "التالي", "التالية", "التالين", "يلي", "كما",
        "مسالة", "المسالة", "ما", "كل", "احياء", "الاحياء", "قيد", "الحياة", "وحيد", "وحيدة", "بعد", "وفاته", "وفاتها", "حيث", "ان", "انه", "انها",
        "بان", "يرثه", "يرثها", "قدره", "قدرها", "وقدره", "وقدرها", "ب", "تاركا", "تاركة", "مخلفا", "مخلفة", "لكن", "ولكن", "غير", "الا", "سوي",
        "وعليه", "وعليها", "الله", "رحمه", "رحمها", "الهالك", "هالك", "يوجد", "توجد", "اخر", "اخري", "ثمة", "هناك", "معه", "معها", "حي", "احياء",
        "يعيش", "يعيشون", "على", "ذلك", "هذه", "هذا", "التي", "الذي", "الذين", "اللاتي", "منها", "منه", "منهم", "وهم", "وهي", "وهو", "فيها",
        "عليه", "عليها", "سوي", "وذلك", "انا", "مع", "ومع", "المذكور", "المذكورة", "تقريبا", "فقط", "كاملا", "اجمالي", "بالتساوي", "عدد", "عددهم",
        "عددهن", "وعددهم", "وعددهن", "صافي", "حوالي", "نحو", "شخصيا", "رسوم", "تكاليف", "مصاريف", "نفقات", "وتكاليف", "ومصاريف", "ونفقات",
        "لمسجد", "للمسجد", "لجمعية", "خيرية", "للفقراء", "لصديقه", "لصديقها", "لجاره", "لجارها", "لبناء", "لصالح", "وعليه", "اوصي", "اوصت",
    )

    // ─────────── أنواع الوصف الجانبيّ ───────────

    /** `AMBIG`: «لأبٍ وأمّ» — لا يُحسم وصفاً ولا يُعدّ الأمَّ وارثة. */
    internal enum class Kind { FULL, PAT, MAT, NOT_FULL, AMBIG }

    private val MOD_SINGLE: Map<String, Kind> = buildMap {
        listOf("شقيق", "شقيقة", "شقيقان", "شقيقين", "شقيقتان", "شقيقتين", "اشقاء", "شقيقات", "شقيقا").forEach {
            put(it, Kind.FULL); put("ال$it", Kind.FULL)
        }
        listOf("لابوين", "لابويه", "لابويها", "للابوين").forEach { put(it, Kind.FULL) }
        listOf("لاب", "لابيه", "لابيها", "للاب").forEach { put(it, Kind.PAT) }
        listOf("لام", "لامه", "لامها", "للام").forEach { put(it, Kind.MAT) }
    }
    private val SIDE_PAT = setOf("الاب", "ابيه", "ابيها", "اب", "ابوه", "ابوها")
    private val SIDE_MAT = setOf("الام", "امه", "امها", "ام")
    private val SIDE_FULL = setOf("الابوين", "ابويه", "ابويها", "ابوين")
    private val SIDE_LEAD = setOf("جهة", "جهه", "طرف", "ناحية", "ناحيه", "قبل")
    /** وصفُ الجارّ («لأب»، «من أم») بلا رأسٍ بعد عدد: معدودُه المحذوفُ مثلُ ما قبله («وثمانٍ لأب»). */
    private val MOD_PREP = setOf("لاب", "لابيه", "لابيها", "للاب", "لام", "لامه", "لامها", "للام", "لابوين", "لابويه", "لابويها", "للابوين", "من")
    /** «ثلاث أخوات متفرّقات»: واحدةٌ من كلّ جهة (شقيقة · لأب · لأم) — اصطلاحُ كتب الفرائض. */
    private val TAFARRUQ = setOf("متفرقات", "مفترقات", "متفرقين", "مفترقين", "متفرقون", "مفترقون")
    /** مثنّى مضافٌ حُذفت نونُه: «بنتا ابنٍ» بنتان، و«ابنا عمٍّ» ابنان (لا المفردُ المنصوب «بنتاً»). */
    private val DUAL_CONSTRUCT = setOf("بنتا", "ابنتا", "ابنا", "اختا", "اخوا")

    // ───────────────────────────── التحليل ─────────────────────────────

    private class Mention(
        val chain: List<Found>, val kind: Kind?, val nounableKind: Head?, val sexAdj: WasfSex?, val count: Int?,
        val start: Int, val end: Int, val span: String, val tafarruq: Boolean = false,
    )

    /** ملءٌ مؤقّت قبل حسم جنس المتوفّى؛ `pron` لما قد يعود على غيره، و`spouseBare` لـ«زوجة/زوج» بلا ضمير. */
    private data class Pending(val heir: Heir?, val count: Int?, val span: String, val pron: WasfSex?, val spouseBare: Boolean, val mentionId: Int)

    private class Run(val t: List<Tok>) {
        val n = t.size
        val used = BooleanArray(n)
        val fills = mutableListOf<Pending>()
        val asks = mutableListOf<WasfAsk>()
        val unparsed = mutableListOf<String>()
        val strong = mutableListOf<WasfSex>()    // فعلُ الموت وما أُسند إليه
        var perspective: Head? = null              // «توفي والدي» ⇒ FATHER
        var neg = false
        var mentionSeq = 0
        val mentionSpan = mutableMapOf<Int, String>()
        /** كلُّ ذكرٍ بمعرّفه — ليُعرف معدودُ العدد المحذوفِ رأسُه بعده («وثمانٍ لأب»). */
        val mentionOf = mutableMapOf<Int, Mention>()
        /** آخرُ ذكرٍ لوارث: (فهرسُ نهايته، معرّفُه، طولُ سلسلته)؛ ليُنسب إليه «متوفّى» بعده. */
        val mentions = mutableListOf<Triple<Int, Int, Int>>()
        var clauseStart = 0
        val money = mutableMapOf<MoneyField, WasfMoney?>()
        val moneyConflict = mutableSetOf<MoneyField>()
        var bequestShare: Pair<Int, Int>? = null
        var lastMoneyEnd = -1

        fun w(i: Int): String? = t.getOrNull(i)?.takeIf { it.kind == K.WORD }?.text
        fun bare(s: String): String = if (s.startsWith("و") && s.length >= 3) s.substring(1) else s
        fun ask(code: WasfAskCode, span: String, options: List<Heir> = emptyList(), count: Int? = null) {
            asks += WasfAsk(code, span, options, count)
        }

        fun go(): WasfDraft {
            var i = 0
            while (i < n) {
                if (used[i]) { i++; continue }
                val tok = t[i]
                if (tok.kind == K.PUNCT) { neg = false; clauseStart = i + 1; i++; continue }
                if (tok.kind == K.WORD && fractionOf(tok.text) != null && bequestKeywordBefore(i) &&
                    w(i + 1)?.let { numWord(it, false) in MULT || currencyOf(it) != null } != true && t.getOrNull(i + 1)?.kind != K.NUM
                ) { i = handleWord(i); continue }
                val num = parseNumber(i)
                if (num != null) { i = handleNumber(i, num); continue }
                i = handleWord(i)
            }
            return finish()
        }

        // ─── الأعداد والمبالغ ───

        inner class Num(val value: BigDecimal, val end: Int, val mult: Boolean)

        fun numWord(raw: String, first: Boolean): String {
            var s = raw
            if (s.startsWith("و") && s.length >= 3 && isNumberWord(s.substring(1))) s = s.substring(1)
            if (s.startsWith("ب") && s.length >= 3 && isNumberWord(s.substring(1))) s = s.substring(1)
            if (s.startsWith("وب") && s.length >= 4 && isNumberWord(s.substring(2))) s = s.substring(2)
            return s
        }
        fun isNumberWord(s: String) = s in ONES || s in TENS || s in HUNDREDS || s in MULT

        fun parseDigits(s: String): BigDecimal? {
            val grouped = Regex("""\d{1,3}(,\d{3})+""")
            return when {
                Regex("""\d{1,3}(\.\d{3})+""").matches(s) -> null   // «120.000»: ألوفٌ أم كسر؟ لا يُخمَّن
                grouped.matches(s) -> BigDecimal(s.replace(",", ""))
                Regex("""\d+""").matches(s) -> BigDecimal(s)
                Regex("""\d+\.\d+""").matches(s) -> BigDecimal(s)
                else -> null
            }
        }

        fun parseNumber(i: Int): Num? {
            var total = BigDecimal.ZERO
            var cur = BigDecimal.ZERO
            var any = false
            var mult = false
            var lastMult: BigDecimal? = null
            var prevOnes = false
            var j = i
            while (j < n) {
                val tk = t[j]
                if (j > i && tk.kind == K.WORD && tk.text == "و") {
                    val nx = t.getOrNull(j + 1)
                    val nxw = nx?.takeIf { it.kind == K.WORD }?.text
                    if (nx != null && (nx.kind == K.NUM || (nxw != null && (isNumberWord(nxw) || (nxw in setOf("نصف", "ربع") && lastMult != null))))) { j++; continue }
                    break
                }
                if (tk.kind == K.NUM) {
                    if (any && !mult) break
                    if (any && cur.signum() != 0) break
                    val v = parseDigits(tk.text) ?: return if (any) Num(total + cur, j, mult) else null
                    cur += v; any = true; prevOnes = false; j++; continue
                }
                if (tk.kind != K.WORD) break
                val s = numWord(tk.text, j == i)
                when {
                    s == "احد" && w(j + 1)?.let { it == "عشر" || it == "عشرة" } == true -> { cur += BigDecimal(11); j += 2; any = true; prevOnes = false; continue }
                    s in ONES -> { if (s == "عشر" || s == "عشرة") { cur += BigDecimal.TEN } else cur += BigDecimal(ONES.getValue(s)); prevOnes = s != "عشر" && s != "عشرة" }
                    s in TENS -> { cur += BigDecimal(TENS.getValue(s)); prevOnes = false }
                    s in HUNDREDS -> {
                        val h = HUNDREDS.getValue(s)
                        cur = if (h == 100 && prevOnes && cur.signum() > 0 && cur < BigDecimal.TEN) cur * BigDecimal(100) else cur + BigDecimal(h)
                        prevOnes = false
                    }
                    s in MULT -> {
                        val (base, dual) = MULT.getValue(s)
                        val b = BigDecimal(base)
                        total += if (dual && cur.signum() == 0) b * BigDecimal(2) else (if (cur.signum() == 0) BigDecimal.ONE else cur) * b
                        cur = BigDecimal.ZERO; mult = true; lastMult = b; prevOnes = false
                    }
                    (s == "نصف" || s == "ونصف") && lastMult != null && cur.signum() == 0 -> { total += lastMult.divide(BigDecimal(2)); lastMult = null }
                    (s == "ربع" || s == "وربع") && lastMult != null && cur.signum() == 0 -> { total += lastMult.divide(BigDecimal(4)); lastMult = null }
                    else -> break
                }
                any = true; j++
            }
            if (!any) return null
            return Num(total + cur, j, mult)
        }

        /** عددٌ قبل رأس قرابة = عدّ؛ وإلا فمبلغ إن دلّ عليه مضاعِفٌ أو عملةٌ أو كلمةُ مال. */
        fun handleNumber(i: Int, num: Num): Int {
            var end = num.end
            // عدٌّ للورثة: «ثلاثة أبناء» · «3 من الأبناء»
            val headAt = when {
                headWithoutWaw(end) -> end
                w(end) == "من" && headWithoutWaw(end + 1) -> end + 1
                else -> -1
            }
            if (!num.mult && headAt >= 0) {
                val c = num.value.toIntExactOrNull()
                if (c != null && c in 1..60) {
                    for (k in i until headAt) used[k] = true
                    return handleMention(headAt, c)
                }
            }
            // عددٌ معطوفٌ بوصف جارٍّ بلا رأس بعد ذكر إخوةٍ أو أخوات: «وأربعُ أخواتٍ لأمٍّ وثمانٍ لأب» — المعدودُ المحذوفُ مثلُ ما قبله
            if (!num.mult && t[i].text.startsWith("و") && w(end) in MOD_PREP) {
                val prev = mentions.lastOrNull()?.let { mentionOf[it.second] }
                val mod = modifierAt(end)
                val c = num.value.toIntExactOrNull()
                if (prev != null && mod != null && mod.first != Kind.AMBIG && c != null && c in 1..60 && prev.chain.size == 1 &&
                    prev.chain[0].lex.head in setOf(Head.BROTHER, Head.SISTER) && prev.kind != null && !prev.tafarruq && !neg
                ) {
                    for (k in i until mod.second) used[k] = true
                    val span = (i until mod.second).joinToString(" ") { t[it].text }
                    val m = Mention(prev.chain, mod.first, null, null, c, i, mod.second, span)
                    val id = ++mentionSeq
                    mentionSpan[id] = span; mentionOf[id] = m
                    resolveMention(m, id)
                    mentions += Triple(mod.second, id, 1)
                    return mod.second
                }
            }
            // عملة
            var currency: WasfCurrency? = null
            w(end)?.let { cw -> currencyOf(cw)?.let { currency = it; used[end] = true; end++ } }
            if (currency != null) w(end)?.let { adj ->
                if (!adj.startsWith("و") && adj.length >= 4 && (adj.endsWith("ي") || adj.endsWith("ية")) && lookup(adj) == null &&
                    adj !in DEATH && adj !in KW_BEQUEST && adj !in KW_DEBT && adj !in KW_ESTATE
                ) { used[end] = true; end++ }
            }
            val field = moneyFieldBefore(i)
            val wordsOnly = (i until num.end).none { t[it].kind == K.NUM }
            if (!num.mult && currency == null && (field == null || wordsOnly)) {
                for (k in i until num.end) { used[k] = true; unparsed += t[k].text }
                return num.end
            }
            for (k in i until end) used[k] = true
            val units = num.value.stripTrailingZeros().let { if (it.scale() <= 0) it.toBigIntegerExact() else null }
            if (units == null) {
                for (k in i until end) unparsed += t[k].text
                return end
            }
            val f = field ?: MoneyField.ESTATE
            if (f in money) { moneyConflict += f } else money[f] = WasfMoney(units, currency)
            lastMoneyEnd = end
            return end
        }

        fun currencyOf(s: String): WasfCurrency? = CURRENCY[s] ?: CURRENCY[s.removePrefix("ال")]

        /**
         * حقلُ المبلغ من أقرب كلمةٍ قبله: «ترك/خلّف» تفتح جملةَ التركة فتحسم؛ والدَّين والوصية
         * والتجهيز أخصّ من كلمات المال العامّة («بقيمة»، «مال») فتُقدَّم عليها.
         */
        fun moneyFieldBefore(i: Int): MoneyField? {
            var k = i - 1
            val stop = maxOf(lastMoneyEnd - 1, i - 7, -1)
            var general = false
            while (k > stop) {
                val s = w(k)?.let { bare(it) }
                if (s != null) {
                    val s2 = s.removePrefix("ال")
                    when {
                        s in setOf("ترك", "تركت", "خلف", "خلفت") -> return MoneyField.ESTATE
                        s in KW_DEBT || s2 in KW_DEBT -> return MoneyField.DEBT
                        s in KW_BEQUEST || s2 in KW_BEQUEST -> return MoneyField.BEQUEST
                        s in KW_FUNERAL || s2 in KW_FUNERAL -> return MoneyField.FUNERAL
                        s in KW_ESTATE || s2 in KW_ESTATE -> general = true
                    }
                }
                if (t[k].kind == K.PUNCT) break
                k--
            }
            return if (general) MoneyField.ESTATE else null
        }

        // ─── الكلمات ───

        /** رأسٌ ملتصقٌ بما قبله (بلا واو عطف): العددُ قبله عدُّه. */
        fun headWithoutWaw(j: Int): Boolean = isHeadStartAt(j) && lookup(w(j)!!)?.waw == false

        /** رأسٌ يبدأ به ذكر: ومنه «شقيق/شقيقة» مستقلّين (وفي السلسلة هما وصف). */
        fun isHeadStartAt(j: Int): Boolean {
            val s = w(j) ?: return false
            if (isHeadAt(j)) return true
            val core = s.removePrefix("ال")
            return (core.startsWith("شقيق") || core == "اشقاء") && lookup(s) != null
        }

        fun isHeadAt(j: Int): Boolean {
            val s = w(j) ?: return false
            if (s in MOD_SINGLE) return false
            val f = lookup(s) ?: return false
            // «عمّا» حرفٌ، و«جدّاً» توكيد، و«أمّا» تفصيل: قرابةٌ بوصفٍ بعدها وحده (أو «أمّاً» آخرَ الجملة)
            val core = bare(s)
            if (core == "عما" || core == "جدا") return modifierAt(j + 1) != null
            if (core == "اما") {
                val nx = t.getOrNull(j + 1)
                return nx == null || nx.kind == K.PUNCT || nx.text.startsWith("و")
            }
            return f.lex.num >= 0
        }

        fun handleWord(i: Int): Int {
            val raw = t[i].text
            val b = bare(raw)
            // فعلُ الموت أو صفتُه
            if (raw in DEATH || b in DEATH) return handleDeath(i, if (raw in DEATH) raw else b)
            // المتوفّى مسنداً إليه قبل الفعل: «رجلٌ مات عن…»
            if ((raw in SUBJ) && w(i + 1)?.let { bare(it) in DEATH } == true && i <= clauseStart + 1) {
                SUBJ[raw]?.let { strong += it }
                used[i] = true
                return i + 1
            }
            if (raw in NEG || (b in NEG && raw.startsWith("و"))) {
                if (raw == "ما" ) { /* لا يقع: «ما» في STOP */ }
                neg = true; used[i] = true; return i + 1
            }
            if (raw == "ما" && w(i + 1)?.let { it in setOf("عنده", "عندها", "له", "لها", "لديه", "لديها") } == true) {
                neg = true; used[i] = true; return i + 1
            }
            if (neg && (raw in EXCEPT || b in EXCEPT)) { neg = false; used[i] = true; return i + 1 }
            if (raw in RESET || b in RESET) { neg = false; used[i] = true; clauseStart = i + 1; return i + 1 }
            if (raw in HAML_W || b in HAML_W) { used[i] = true; ask(WasfAskCode.HAML, raw, listOf(Heir.HAML)); return i + 1 }
            if (raw in MAFQUD_W || b in MAFQUD_W) return attachToLast(i, WasfAskCode.MAFQUD, Heir.MAFQUD)
            if (raw in KHUNTHA_W || b in KHUNTHA_W) return attachToLast(i, WasfAskCode.KHUNTHA, Heir.KHUNTHA)
            // الوصيةُ كسراً: «أوصى بثلث ماله»
            fractionOf(raw)?.let { fr ->
                if (bequestKeywordBefore(i)) {
                    used[i] = true
                    if (bequestShare != null && bequestShare != fr) moneyConflict += MoneyField.BEQUEST else bequestShare = fr
                    var j = i + 1
                    while (w(j)?.let { it.removePrefix("ال") in setOf("ماله", "مالها", "مال", "تركة", "تركته", "تركتها", "اموال", "امواله") } == true) { used[j] = true; j++ }
                    return j
                }
            }
            // الموصى له بلام الجرّ: «أوصى لابن أخيه» — ليس وارثاً هنا
            if (raw.startsWith("ل") && raw !in MOD_SINGLE) {
                val cand = if (raw.startsWith("لل")) "ال" + raw.substring(2) else raw.substring(1)
                if (lookup(cand) != null) {
                    used[i] = true
                    var j = i + 1
                    while (j < n && isHeadAt(j) && lookup(w(j)!!)?.waw == false) { used[j] = true; j++ }
                    return j
                }
            }
            // «أبويا مات…» · «والدتي توفيت…»: قريبُ المتكلّم مسنداً إليه الموت أوّلَ الجملة
            lookup(raw)?.let { f ->
                if (f.lex.first && i <= clauseStart + 1 && w(i + 1)?.let { bare(it) in DEATH_VERBS } == true) {
                    perspective = f.lex.head
                    perspectiveSex(f.lex.head)?.let { strong += it }
                    used[i] = true; used[i + 1] = true
                    return i + 2
                }
            }
            if (isHeadStartAt(i)) return handleMention(i, null)
            if (raw == "انا" || raw == "وانا" || raw == "نحن" || raw == "ونحن") {
                used[i] = true; ask(WasfAskCode.PERSPECTIVE, raw); return i + 1
            }
            used[i] = true
            if (raw !in STOP && b !in STOP && raw !in KW_DEBT && b !in KW_DEBT && raw !in KW_BEQUEST && b !in KW_BEQUEST &&
                b !in KW_FUNERAL && b.removePrefix("ال") !in KW_FUNERAL && b !in KW_ESTATE && b.removePrefix("ال") !in KW_ESTATE &&
                raw !in FILLER && raw !in SEX_ADJ && raw !in COUNT_LEAD && currencyOf(b) == null
            ) unparsed += raw
            return i + 1
        }

        fun fractionOf(raw: String): Pair<Int, Int>? {
            var s = raw
            if (s.startsWith("و")) s = s.substring(1)
            if (s.startsWith("ب")) s = s.substring(1)
            if (s.startsWith("ال")) s = s.substring(2)
            return FRACTIONS[s]
        }

        fun bequestKeywordBefore(i: Int): Boolean {
            for (k in i - 1 downTo maxOf(0, i - 5)) {
                val s = w(k)?.let { bare(it) } ?: continue
                if (s in KW_BEQUEST || s.removePrefix("ال") in KW_BEQUEST) return true
            }
            return false
        }

        /** «مفقود/خنثى» بعد ذكرِ وارثٍ يعود عليه: لا يُملأ ويُسأل عنه. */
        fun attachToLast(i: Int, code: WasfAskCode, abstract: Heir): Int {
            used[i] = true
            val last = mentions.lastOrNull()
            if (last != null && adjacentAfter(last.first, i)) {
                val taken = fills.filter { it.mentionId == last.second }
                fills.removeAll { it.mentionId == last.second }
                ask(code, (taken.joinToString(" ") { it.span } + " " + t[i].text).trim(), taken.mapNotNull { it.heir } + abstract, taken.firstOrNull()?.count)
            } else ask(code, t[i].text, listOf(abstract))
            return i + 1
        }

        /** هل بين نهاية الذكر والكلمة حشوٌ وحده؟ */
        fun adjacentAfter(mentionEnd: Int, k: Int): Boolean {
            for (j in mentionEnd until k) {
                val s = w(j) ?: return false
                if (bare(s) !in FILLER && s !in FILLER) return false
            }
            return true
        }

        fun handleDeath(i: Int, word: String): Int {
            used[i] = true
            val last = mentions.lastOrNull()
            // موتُ قريبٍ ذُكر قبله: «وأمُّه متوفّاة»
            if (last != null && !t[i].text.startsWith("و") && last.first <= i && adjacentAfter(last.first, i)) {
                val isAdjWithArticle = word.startsWith("ال")
                if (last.third >= 2 && isAdjWithArticle) return i + 1   // «ابن ابنه المتوفّى»: يعود على الأوسط
                val ids = if (word in DEATH_PLURAL) mentions.filter { it.first > clauseStart }.map { it.second }.ifEmpty { listOf(last.second) }
                    else listOf(last.second)
                for (id in ids) {
                    val taken = fills.filter { it.mentionId == id }
                    fills.removeAll { it.mentionId == id }
                    if (taken.isNotEmpty()) ask(WasfAskCode.PREDECEASED, taken.joinToString(" ") { it.span }, taken.mapNotNull { it.heir }, taken.first().count)
                    else ask(WasfAskCode.PREDECEASED, mentionSpan[id] ?: "")
                }
                // قد يكون السؤالُ عن الذكر نفسِه معلَّقاً (نوعٌ أو عدد): يبقى سؤالاً واحداً عنه.
                return i + 1
            }
            // «وماتت أمُّه بعده» · «وتوفّي ابنُه قبله»: الفعلُ لقريبٍ مذكورٍ بعده، لا للمتوفّى
            if (word in DEATH_VERBS) {
                val nx = w(i + 1)?.let { lookup(it) }
                if (nx != null && !nx.waw && !nx.lex.first && (nx.lex.pron != null || mentions.isNotEmpty() || strong.isNotEmpty())) {
                    val end = handleMention(i + 1, null)
                    val id = mentionSeq
                    val taken = fills.filter { it.mentionId == id }
                    fills.removeAll { it.mentionId == id }
                    ask(WasfAskCode.PREDECEASED, (i until end).joinToString(" ") { t[it].text }, taken.mapNotNull { it.heir }, taken.firstOrNull()?.count)
                    return end
                }
            }
            DEATH[word]?.let { strong += it }
            if (word !in DEATH_VERBS) return i + 1
            // المسندُ إليه بعد الفعل: «توفي رجلٌ» · «توفيت والدتي» · «توفي محمد بن علي»
            var j = i + 1
            val first = w(j)
            val firstLex = first?.let { lookup(it) }
            if (first != null && first !in SUBJ_STOP && parseNumber(j) == null &&
                (first in SUBJ || firstLex?.waw == false || (firstLex == null && !first.startsWith("و")))
            ) {
                val f = lookup(first)
                when {
                    first in SUBJ -> { SUBJ[first]?.let { strong += it }; used[j] = true; j++ }
                    f != null && f.lex.first -> {
                        perspective = f.lex.head
                        perspectiveSex(f.lex.head)?.let { strong += it }
                        used[j] = true; j++
                    }
                    f != null && !f.lex.first && f.lex.pron == null -> { f.lex.head.male?.let { strong += if (it) WasfSex.MALE else WasfSex.FEMALE }; used[j] = true; j++ }
                    f == null -> { used[j] = true; j++ }                           // اسم علم
                    else -> {}
                }
                // بقيّةُ الاسم: «الحاج محمد بن علي»
                var guard = 0
                while (guard++ < 4) {
                    val s = w(j) ?: break
                    if (s in SUBJ_STOP || s.startsWith("و") || lookup(s) != null || s in DEATH || parseNumber(j) != null) break
                    if (s == "بن" || s == "بنت" || s == "ابو" || s == "ام" || lookup(s) == null) { used[j] = true; j++ } else break
                }
            }
            return j
        }

        fun perspectiveSex(h: Head): WasfSex? = when (h) {
            Head.FATHER, Head.SON, Head.BROTHER, Head.HUSBAND, Head.GF, Head.UNCLE, Head.MAT_UNCLE, Head.FULL_BRO, Head.GRANDSON -> WasfSex.MALE
            Head.MOTHER, Head.DAUGHTER, Head.SISTER, Head.WIFE, Head.GM, Head.PAT_AUNT, Head.MAT_AUNT, Head.FULL_SIS, Head.GRANDDAUGHTER -> WasfSex.FEMALE
            else -> null
        }

        // ─── ذكرُ وارث ───

        fun modifierAt(j: Int): Pair<Kind, Int>? {
            val s = w(j) ?: return null
            // ⛔ «لأبٍ وأمّ»: وصفٌ للشقيق، أم «لأب» ثم أمٌّ وارثة؟ لا يُخمَّن — يُسأل عن الذكر كلّه
            if (s in setOf("لاب", "للاب") && w(j + 1)?.let { it in setOf("وام", "والام") } == true) return Kind.AMBIG to j + 2
            if (s in setOf("لام", "للام") && w(j + 1)?.let { it in setOf("واب", "والاب") } == true) return Kind.AMBIG to j + 2
            MOD_SINGLE[s]?.let { return it to j + 1 }
            if (s == "غير" && w(j + 1)?.let { MOD_SINGLE[it] == Kind.FULL } == true) return Kind.NOT_FULL to j + 2
            if (s == "من") {
                var k = j + 1
                if (w(k) in SIDE_LEAD) k++
                val side = w(k) ?: return null
                val kind = when (side) {
                    in SIDE_FULL -> Kind.FULL
                    in SIDE_PAT -> Kind.PAT
                    in SIDE_MAT -> Kind.MAT
                    else -> return null
                }
                k++
                // «من الأب والأم» · «من أبيه وأمه»
                val nx = w(k)
                if (nx != null && nx.startsWith("و")) {
                    val other = nx.substring(1)
                    if ((kind == Kind.PAT && other in SIDE_MAT) || (kind == Kind.MAT && other in SIDE_PAT)) return Kind.FULL to k + 1
                }
                if (w(k) == "فقط") k++
                return kind to k
            }
            return null
        }

        fun handleMention(i: Int, preCount: Int?): Int {
            // «جدّتان أمُّ الأمّ وأمُّ الأب»: المثنّى أو الجمعُ عنوانٌ يفسّره البدلُ بعده، فلا يُعدّ ثانيةً ولا يُسأل عنه
            lookup(w(i)!!)?.let { f ->
                val nx = w(i + 1)?.let { lookup(it) }
                if (f.lex.head == Head.GM && f.lex.num != 1 && f.lex.pron == null && nx != null && !nx.waw && nx.lex.head == Head.MOTHER && isHeadAt(i + 1)) {
                    used[i] = true
                    return handleMention(i + 1, null)
                }
            }
            val chain = mutableListOf(lookup(w(i)!!)!!)
            val idx = mutableListOf(i)
            var j = i + 1
            // ⛔ كلُّ رأسٍ يبدأ سلسلةَ إضافة: «زوجةُ ابنه» كنّتُه لا زوجةٌ وابن، و«زوجُ أمّه» ليس زوجاً —
            // وما لا يُعرف من السلاسل يصير سؤالاً (`UNKNOWN_RELATIVE`) لا ملئاً.
            val chainable = Head.entries.toSet()
            var head0 = chain[0]
            // «أبي الأب» إضافةٌ لا متكلّم
            if (head0.lex.first && head0.lex.head == Head.FATHER && w(i)?.let { bare(it) == "ابي" } == true && isHeadAt(j) && lookup(w(j)!!)?.waw == false) {
                head0 = head0.copy(lex = head0.lex.copy(first = false)); chain[0] = head0
            }
            if (head0.lex.head in chainable && head0.lex.pron == null && !head0.lex.first) {
                while (j < n && chain.size < 4 && modifierAt(j) == null && isHeadAt(j)) {
                    var f = lookup(w(j)!!)!!
                    if (f.waw) break
                    if (f.lex.first && isHeadAt(j + 1) && lookup(w(j + 1)!!)?.waw == false) f = f.copy(lex = f.lex.copy(first = false))
                    chain += f; idx += j; j++
                    if (f.lex.pron != null || f.lex.first) break
                }
            }
            var kind: Kind? = null
            var nounable: Head? = null
            modifierAt(j)?.let { (k, e) ->
                kind = k
                val s = w(j)!!.removePrefix("ال")
                if (k == Kind.FULL && e == j + 1 && s.startsWith("شقيق")) nounable = if (s.startsWith("شقيقت") || s == "شقيقة" || s == "شقيقات") Head.FULL_SIS else Head.FULL_BRO
                if (k == Kind.FULL && e == j + 1 && s == "اشقاء") nounable = Head.FULL_BRO
                j = e
            }
            var sexAdj: WasfSex? = null
            w(j)?.let { s -> SEX_ADJ[s]?.let { if (chain.any { it.lex.head == Head.CHILD }) { sexAdj = it; j++ } } }
            if (sexAdj != null) w(j)?.let { s ->
                val other = SEX_ADJ[bare(s)]
                if (s.startsWith("و") && other != null && other != sexAdj) { sexAdj = null; j++ }   // ذكرٌ وأنثى: يُسأل
            }
            // عددٌ بعد الرأس: «أبناء ثلاثة» · «وعددهم ثلاثة»
            var postCount: Int? = null
            run {
                var k = j
                if (w(k) in COUNT_LEAD) k++
                val num = if (k < n && (t[k].kind == K.NUM || w(k)?.let { it in ONES || isNumberWord(numWord(it, false)) && !it.startsWith("و") } == true)) parseNumber(k) else null
                if (num != null && !num.mult && w(num.end)?.let { currencyOf(it) } == null && !headWithoutWaw(num.end)) {
                    val c = num.value.toIntExactOrNull()
                    if (c != null && c in 1..60) { postCount = c; j = num.end }
                }
            }
            // «أختٌ واحدةٌ لأبٍ وأم»: الوصفُ بعد العدد
            if (kind == null && postCount != null) modifierAt(j)?.let { (k, e) -> kind = k; j = e }
            // «ثلاثُ أخواتٍ متفرّقات»
            var tafarruq = false
            if (kind == null && chain.size == 1 && chain[0].lex.head in setOf(Head.BROTHER, Head.SISTER) && w(j) in TAFARRUQ) { tafarruq = true; j++ }
            // «بنتا ابنٍ»: مثنّى مضاف
            val dualConstruct = chain.size >= 2 && bare(w(i)!!) in DUAL_CONSTRUCT && !chain[0].lex.first && chain[0].lex.pron == null
            for (k in i until j) used[k] = true
            val span = (i until j).joinToString(" ") { t[it].text }
            val m = Mention(chain, kind, nounable, sexAdj, preCount ?: postCount ?: (if (dualConstruct) 2 else null), i, j, span, tafarruq)
            val id = ++mentionSeq
            mentionSpan[id] = span
            mentionOf[id] = m
            if (!neg) {
                resolveMention(m, id)
                mentions += Triple(j, id, chain.size)
            }
            return j
        }

        fun resolveMention(m: Mention, id: Int) {
            if (m.tafarruq) {
                val n = m.count ?: when (m.chain[0].lex.num) { 2 -> 2; 1 -> 1; else -> null }
                val (full, pat) = if (m.chain[0].lex.head == Head.SISTER) Heir.FULL_SISTER to Heir.PAT_SISTER else Heir.FULL_BROTHER to Heir.PAT_BROTHER
                if (n == null || n % 3 != 0) { ask(WasfAskCode.UNKNOWN_RELATIVE, m.span, listOf(full, pat, Heir.MAT_SIBLING), n); return }
                listOf(full, pat, Heir.MAT_SIBLING).forEach { fills += Pending(it, n / 3, m.span, null, false, id) }
                return
            }
            val firstPerson = m.chain.any { it.lex.first }
            val pron = m.chain.lastOrNull { it.lex.pron != null }?.lex?.pron
            val lead = m.chain[0].lex
            val count: Int? = m.count ?: when (lead.num) { 1 -> 1; 2 -> 2; else -> null }
            if (firstPerson) {
                val h = m.chain.singleOrNull()?.lex?.head
                when {
                    perspective == Head.FATHER && h == Head.MOTHER -> fills += Pending(Heir.WIFE, 1, m.span, null, false, id)
                    perspective == Head.MOTHER && h == Head.FATHER -> fills += Pending(Heir.HUSBAND, 1, m.span, null, false, id)
                    else -> ask(WasfAskCode.PERSPECTIVE, m.span, count = count)
                }
                return
            }
            var heads = m.chain.map { it.lex.head }
            var kind = m.kind
            if (m.nounableKind != null && heads.last() !in setOf(Head.BROTHER, Head.SISTER, Head.UNCLE, Head.PAT_AUNT, Head.MAT_UNCLE, Head.MAT_AUNT, Head.GF, Head.GM)) {
                heads = heads + m.nounableKind; kind = null
            }
            // «الجدّة أمّ الأم»: بدلٌ يفسّر الجهة
            if (heads.size >= 3 && heads[0] == Head.GM && heads[1] == Head.MOTHER) heads = heads.drop(1)
            if (heads.size >= 3 && heads[0] == Head.GF && heads[1] == Head.FATHER) heads = heads.drop(1)
            val r = resolve(heads, kind.takeIf { it != Kind.AMBIG }, m.sexAdj).let {
                if (kind == Kind.AMBIG) when (it) { is R.Ask -> it; else -> UNKNOWN } else it
            }
            when (r) {
                is R.Fill -> {
                    if (r.heirs.size > 1) {                       // الأبوان
                        r.heirs.forEach { fills += Pending(it, 1, m.span, pron, false, id) }
                        return
                    }
                    val h = r.heirs.single()
                    if (count == null) { ask(WasfAskCode.COUNT, m.span, listOf(h)); return }
                    val spouseBare = (h == Heir.WIFE || h == Heir.HUSBAND) && pron == null
                    fills += Pending(h, count, m.span, pron, spouseBare, id)
                }
                is R.Spouse -> fills += Pending(null, count ?: 1, m.span, pron, true, id)
                is R.Ask -> ask(r.code, m.span, r.options, count)
            }
        }

        fun finish(): WasfDraft {
            // ─── جنسُ المتوفّى: الفعلُ وما أُسند إليه أقوى، ثم الزوجان، ثم الضمائر ───
            val strongSet = strong.toSet()
            val spouseEv = fills.mapNotNull { p ->
                when {
                    p.heir == Heir.WIFE -> WasfSex.MALE
                    p.heir == Heir.HUSBAND -> WasfSex.FEMALE
                    p.heir == null -> WasfSex.FEMALE                  // «زوج» مجرّداً زوجٌ في الأصل
                    else -> null
                }
            }.toSet() + (if (asks.any { it.code == WasfAskCode.COUNT && it.options == listOf(Heir.WIFE) }) setOf(WasfSex.MALE) else emptySet())
            val prons = fills.filter { it.heir != Heir.WIFE && it.heir != Heir.HUSBAND && it.heir != null }.mapNotNull { it.pron }
            var conflict = false
            val spousePron = fills.filter { (it.heir == Heir.WIFE || it.heir == Heir.HUSBAND) && it.pron != null }
                .map { if (it.heir == Heir.WIFE) WasfSex.MALE else WasfSex.FEMALE }.toSet()
            val sex: WasfSex? = when {
                strongSet.size > 1 -> { conflict = true; null }
                strongSet.size == 1 && spousePron.any { it != strongSet.single() } -> { conflict = true; null }
                strongSet.size == 1 -> strongSet.single()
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
                val spouseMismatch = when (p.heir) {
                    Heir.WIFE -> sex != WasfSex.MALE
                    Heir.HUSBAND -> sex != WasfSex.FEMALE
                    null -> sex != WasfSex.FEMALE
                    else -> false
                }
                if (p.heir == null || p.heir == Heir.WIFE || p.heir == Heir.HUSBAND) {
                    if (spouseMismatch) { ask(WasfAskCode.SPOUSE_KIND, p.span, listOf(Heir.HUSBAND, Heir.WIFE), p.count); continue }
                    items += WasfItem(p.heir ?: Heir.HUSBAND, p.count!!, p.span)
                    continue
                }
                // ضميرٌ يخالف جنسَ المتوفّى يعود على غيره («زوجةٌ وأمُّها»)
                if (p.pron != null && (sex == null && conflict || sex != null && p.pron != sex)) {
                    ask(WasfAskCode.PRONOUN_REFERENT, p.span, listOf(p.heir), p.count); continue
                }
                items += WasfItem(p.heir, p.count!!, p.span)
            }
            // ─── ما لا يجتمع ───
            val agg = items.groupBy { it.heir }.mapValues { (_, v) -> v.sumOf { it.count } }
            val bad = mutableSetOf<Heir>()
            if (Heir.HUSBAND in agg && Heir.WIFE in agg) { bad += Heir.HUSBAND; bad += Heir.WIFE }
            listOf(Heir.HUSBAND, Heir.FATHER, Heir.MOTHER, Heir.GRANDFATHER, Heir.GRANDMOTHER_MAT, Heir.GRANDMOTHER_PAT, Heir.MAT_GRANDFATHER)
                .forEach { if ((agg[it] ?: 0) > 1) bad += it }
            if ((agg[Heir.WIFE] ?: 0) > 4) bad += Heir.WIFE
            val kept = items.filter { it.heir !in bad }
            bad.forEach { h -> ask(WasfAskCode.IMPOSSIBLE, items.filter { it.heir == h }.joinToString(" ، ") { it.span }, listOf(h), agg[h]) }
            moneyConflict.forEach { f ->
                ask(WasfAskCode.AMOUNT_CONFLICT, f.name)
            }
            fun m(f: MoneyField) = if (f in moneyConflict) null else money[f]
            return WasfDraft(
                deceased = sex,
                items = kept,
                estate = m(MoneyField.ESTATE), debt = m(MoneyField.DEBT), bequest = m(MoneyField.BEQUEST), funeral = m(MoneyField.FUNERAL),
                bequestShare = if (MoneyField.BEQUEST in moneyConflict) null else bequestShare,
                asks = asks.toList(), unparsed = unparsed.toList(),
            )
        }
    }

    private fun BigDecimal.toIntExactOrNull(): Int? = try { stripTrailingZeros().intValueExact() } catch (_: ArithmeticException) { null }

    // ───────────────────────────── حسمُ السلسلة ─────────────────────────────

    private sealed interface R {
        data class Fill(val heirs: List<Heir>) : R
        data object Spouse : R
        data class Ask(val code: WasfAskCode, val options: List<Heir>) : R
    }

    private fun fill(h: Heir) = R.Fill(listOf(h))
    private fun ask(c: WasfAskCode, vararg o: Heir) = R.Ask(c, o.toList())
    private val UNKNOWN = R.Ask(WasfAskCode.UNKNOWN_RELATIVE, emptyList())

    /** يحسم سلسلةَ الإضافة («ابن ابن»، «ابن الأخ الشقيق»…) ووصفَها إلى وارثٍ أو سؤال. */
    private fun resolve(h: List<Head>, kind: Kind?, sexAdj: WasfSex?): R {
        fun sib(full: Heir, pat: Heir, mat: Heir, code: WasfAskCode) = when (kind) {
            Kind.FULL -> fill(full); Kind.PAT -> fill(pat); Kind.MAT -> fill(mat)
            Kind.NOT_FULL -> ask(code, pat, mat); null, Kind.AMBIG -> ask(code, full, pat, mat)
        }
        fun rahm(full: Heir, code: WasfAskCode) = when (kind) {
            Kind.FULL -> fill(full); Kind.PAT, Kind.MAT, Kind.NOT_FULL -> fill(Heir.DHU_RAHM); null, Kind.AMBIG -> ask(code, full, Heir.DHU_RAHM)
        }
        val noKind = kind == null
        return when (h.size) {
            1 -> when (h[0]) {
                Head.SON -> if (noKind) fill(Heir.SON) else UNKNOWN
                Head.DAUGHTER -> if (noKind) fill(Heir.DAUGHTER) else UNKNOWN
                Head.CHILD -> if (!noKind) UNKNOWN else when (sexAdj) { WasfSex.MALE -> fill(Heir.SON); WasfSex.FEMALE -> fill(Heir.DAUGHTER); null -> ask(WasfAskCode.CHILD_SEX, Heir.SON, Heir.DAUGHTER) }
                Head.WIFE -> if (noKind) fill(Heir.WIFE) else UNKNOWN
                Head.HUSBAND -> if (noKind) fill(Heir.HUSBAND) else UNKNOWN
                Head.SPOUSE -> if (noKind) R.Spouse else UNKNOWN
                Head.FATHER -> if (noKind) fill(Heir.FATHER) else UNKNOWN
                Head.MOTHER -> if (noKind) fill(Heir.MOTHER) else UNKNOWN
                Head.PARENTS -> if (noKind) R.Fill(listOf(Heir.FATHER, Heir.MOTHER)) else UNKNOWN
                Head.GF -> when (kind) { Kind.PAT -> fill(Heir.GRANDFATHER); Kind.MAT -> fill(Heir.MAT_GRANDFATHER); else -> ask(WasfAskCode.GRANDFATHER_SIDE, Heir.GRANDFATHER, Heir.MAT_GRANDFATHER) }
                Head.GM -> when (kind) { Kind.PAT -> fill(Heir.GRANDMOTHER_PAT); Kind.MAT -> fill(Heir.GRANDMOTHER_MAT); else -> ask(WasfAskCode.GRANDMOTHER_SIDE, Heir.GRANDMOTHER_MAT, Heir.GRANDMOTHER_PAT) }
                Head.BROTHER -> sib(Heir.FULL_BROTHER, Heir.PAT_BROTHER, Heir.MAT_SIBLING, WasfAskCode.BROTHER_KIND)
                Head.SISTER -> sib(Heir.FULL_SISTER, Heir.PAT_SISTER, Heir.MAT_SIBLING, WasfAskCode.SISTER_KIND)
                Head.FULL_BRO -> if (noKind || kind == Kind.FULL) fill(Heir.FULL_BROTHER) else UNKNOWN
                Head.FULL_SIS -> if (noKind || kind == Kind.FULL) fill(Heir.FULL_SISTER) else UNKNOWN
                Head.UNCLE -> when (kind) { Kind.FULL -> fill(Heir.FULL_UNCLE); Kind.PAT -> fill(Heir.PAT_UNCLE); Kind.MAT -> fill(Heir.DHU_RAHM)
                    Kind.NOT_FULL -> ask(WasfAskCode.UNCLE_KIND, Heir.PAT_UNCLE, Heir.DHU_RAHM); null, Kind.AMBIG -> ask(WasfAskCode.UNCLE_KIND, Heir.FULL_UNCLE, Heir.PAT_UNCLE, Heir.DHU_RAHM) }
                Head.PAT_AUNT -> rahm(Heir.PAT_AUNT, WasfAskCode.AUNT_KIND)
                Head.MAT_UNCLE -> rahm(Heir.MAT_UNCLE, WasfAskCode.MAT_UNCLE_KIND)
                Head.MAT_AUNT -> rahm(Heir.MAT_AUNT, WasfAskCode.MAT_AUNT_KIND)
                Head.GRANDSON -> ask(WasfAskCode.GRANDCHILD_LINE, Heir.SON_SON, Heir.DAUGHTER_SON)
                Head.GRANDDAUGHTER -> ask(WasfAskCode.GRANDCHILD_LINE, Heir.SON_DAUGHTER, Heir.DAUGHTER_DAUGHTER)
            }
            2 -> {
                val (a, b) = h
                when {
                    a == Head.SON && b == Head.SON && noKind -> fill(Heir.SON_SON)
                    a == Head.DAUGHTER && b == Head.SON && noKind -> fill(Heir.SON_DAUGHTER)
                    a == Head.SON && b == Head.DAUGHTER && noKind -> fill(Heir.DAUGHTER_SON)
                    a == Head.DAUGHTER && b == Head.DAUGHTER && noKind -> fill(Heir.DAUGHTER_DAUGHTER)
                    a == Head.CHILD && b == Head.SON && noKind -> when (sexAdj) { WasfSex.MALE -> fill(Heir.SON_SON); WasfSex.FEMALE -> fill(Heir.SON_DAUGHTER); null -> ask(WasfAskCode.CHILD_SEX, Heir.SON_SON, Heir.SON_DAUGHTER) }
                    a == Head.CHILD && b == Head.DAUGHTER && noKind -> when (sexAdj) { WasfSex.MALE -> fill(Heir.DAUGHTER_SON); WasfSex.FEMALE -> fill(Heir.DAUGHTER_DAUGHTER); null -> ask(WasfAskCode.CHILD_SEX, Heir.DAUGHTER_SON, Heir.DAUGHTER_DAUGHTER) }
                    a == Head.SON && b == Head.BROTHER -> when (kind) { Kind.FULL -> fill(Heir.FULL_NEPHEW); Kind.PAT -> fill(Heir.PAT_NEPHEW); Kind.MAT -> fill(Heir.DHU_RAHM)
                        Kind.NOT_FULL -> ask(WasfAskCode.NEPHEW_KIND, Heir.PAT_NEPHEW, Heir.DHU_RAHM); null, Kind.AMBIG -> ask(WasfAskCode.NEPHEW_KIND, Heir.FULL_NEPHEW, Heir.PAT_NEPHEW, Heir.DHU_RAHM) }
                    a == Head.SON && b == Head.FULL_BRO && (noKind || kind == Kind.FULL) -> fill(Heir.FULL_NEPHEW)
                    a == Head.DAUGHTER && b == Head.BROTHER -> rahm(Heir.BROTHER_DAUGHTER, WasfAskCode.NIECE_KIND)
                    a == Head.DAUGHTER && b == Head.FULL_BRO && (noKind || kind == Kind.FULL) -> fill(Heir.BROTHER_DAUGHTER)
                    a == Head.SON && b == Head.SISTER -> rahm(Heir.SISTER_SON, WasfAskCode.SISTER_CHILD_KIND)
                    a == Head.SON && b == Head.FULL_SIS && (noKind || kind == Kind.FULL) -> fill(Heir.SISTER_SON)
                    a == Head.DAUGHTER && b == Head.SISTER -> rahm(Heir.SISTER_DAUGHTER, WasfAskCode.SISTER_CHILD_KIND)
                    a == Head.DAUGHTER && b == Head.FULL_SIS && (noKind || kind == Kind.FULL) -> fill(Heir.SISTER_DAUGHTER)
                    a == Head.SON && b == Head.UNCLE -> when (kind) { Kind.FULL -> fill(Heir.FULL_COUSIN); Kind.PAT -> fill(Heir.PAT_COUSIN); Kind.MAT -> fill(Heir.DHU_RAHM)
                        Kind.NOT_FULL -> ask(WasfAskCode.COUSIN_KIND, Heir.PAT_COUSIN, Heir.DHU_RAHM); null, Kind.AMBIG -> ask(WasfAskCode.COUSIN_KIND, Heir.FULL_COUSIN, Heir.PAT_COUSIN, Heir.DHU_RAHM) }
                    a == Head.DAUGHTER && b == Head.UNCLE -> fill(Heir.DHU_RAHM)
                    (a == Head.SON || a == Head.DAUGHTER) && b in setOf(Head.PAT_AUNT, Head.MAT_UNCLE, Head.MAT_AUNT) -> fill(Heir.DHU_RAHM)
                    a == Head.MOTHER && b == Head.MOTHER && noKind -> fill(Heir.GRANDMOTHER_MAT)
                    a == Head.MOTHER && b == Head.FATHER && noKind -> fill(Heir.GRANDMOTHER_PAT)
                    a == Head.FATHER && b == Head.FATHER && noKind -> fill(Heir.GRANDFATHER)
                    a == Head.FATHER && b == Head.MOTHER && noKind -> fill(Heir.MAT_GRANDFATHER)
                    a == Head.BROTHER && b == Head.FATHER -> when (kind) { Kind.FULL -> fill(Heir.FULL_UNCLE); Kind.PAT -> fill(Heir.PAT_UNCLE); Kind.MAT -> fill(Heir.DHU_RAHM)
                        else -> ask(WasfAskCode.UNCLE_KIND, Heir.FULL_UNCLE, Heir.PAT_UNCLE, Heir.DHU_RAHM) }
                    a == Head.FULL_BRO && b == Head.FATHER && noKind -> fill(Heir.FULL_UNCLE)
                    a == Head.SISTER && b == Head.FATHER -> rahm(Heir.PAT_AUNT, WasfAskCode.AUNT_KIND)
                    a == Head.BROTHER && b == Head.MOTHER -> rahm(Heir.MAT_UNCLE, WasfAskCode.MAT_UNCLE_KIND)
                    a == Head.SISTER && b == Head.MOTHER -> rahm(Heir.MAT_AUNT, WasfAskCode.MAT_AUNT_KIND)
                    else -> UNKNOWN
                }
            }
            else -> when {
                h.all { it == Head.SON } && noKind -> fill(Heir.SON_SON_LOWER)
                else -> UNKNOWN
            }
        }
    }
}
