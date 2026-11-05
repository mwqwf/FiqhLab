package app.fiqhlab.engine

/**
 * المطبِّع العربي الموحَّد — نسخة مطابقة لـ factory/fiqhlab_factory/arabic.py (اختبار مشترك يحرس التطابق).
 * بلا java.text.Normalizer ليبقى المحرك قابلاً للنقل إلى commonMain (D-015).
 */
object Normalizer {
    private val MAP = mapOf(
        'آ' to 'ا', 'أ' to 'ا', 'إ' to 'ا', 'ٱ' to 'ا',
        'ى' to 'ي', 'ة' to 'ه', 'ؤ' to 'و', 'ئ' to 'ي',
    )

    // الحروف اللاتينية ذات العلامات الشائعة في النقحرة
    private val LATIN = mapOf(
        'ā' to 'a', 'á' to 'a', 'â' to 'a', 'ī' to 'i', 'í' to 'i', 'ū' to 'u', 'ú' to 'u',
        'ṣ' to 's', 'ḍ' to 'd', 'ṭ' to 't', 'ẓ' to 'z', 'ḥ' to 'h', 'ḏ' to 'd', 'ṯ' to 't', 'ġ' to 'g', 'š' to 's',
        'é' to 'e', 'è' to 'e', 'ç' to 'c', 'ö' to 'o', 'ü' to 'u', 'ş' to 's', 'ğ' to 'g', 'ı' to 'i',
    )

    private fun isMark(c: Char): Boolean {
        val x = c.code
        return x in 0x0610..0x061A || x in 0x064B..0x065F || x == 0x0670 || x in 0x06D6..0x06ED || x == 0x0640 ||
            x in 0x0300..0x036F || c == 'ʿ' || c == 'ʾ' || c == '\''
    }

    fun normalize(text: String): String {
        val sb = StringBuilder(text.length)
        for (ch in text.lowercase()) {
            if (isMark(ch)) continue
            sb.append(MAP[ch] ?: LATIN[ch] ?: ch)
        }
        return sb.toString().trim().replace(Regex("\\s+"), " ")
    }

    fun tokens(text: String): List<String> =
        normalize(text).split(Regex("[^\\p{L}\\p{N}]+")).filter { it.isNotEmpty() }
}

/**
 * فهرس بحث في الذاكرة على النصوص والمصطلحات، يردّ إلى المعرّفات (ARCHITECTURE: البحث متعدد اللغات).
 * مطابقة بادئات لكل كلمات الاستعلام بفهرس كلمات مرتب وقوائم مواضع، بلا مسح نصوص الحزمة لكل ضغطة.
 *
 * **السوابق العربيّة (D-236):** كانت «كتاب» لا تجد «الكتاب» ولا «والكتاب»، و«سدس» لا تجد «السدس»، لأنّ
 * المطابقة بادئةُ الرمز كما كُتب. وقيس على نصوص الحزمتين المشحونتين (1014 نصّاً عربيّاً) بأكثر 300 كلمةٍ
 * تُكتب مجرّدة: فاتت المطابقةُ 2502 من 4164 (60.1٪). فصار لكلّ رمزٍ عربيٍّ صورٌ إضافيّة بلا سوابقه
 * (`variants`)، تُبحث مع الرمز نفسه. والنتائج القديمة تبقى أوّلاً بترتيبها القديم، ثمّ تُلحق بعدها ما وُجد
 * بالصور الإضافيّة وحدها. ⛔ والاستعلامُ نفسُه لا يُجرَّد: من كتب «القاتل» يجد ما كان يجده بترتيبه.
 */
class SearchIndex(graph: Graph) {
    /** تبقى الكلمات الأصلية للترتيب؛ صورها بلا سوابق تعيش في الفهرس وحده. */
    private class Doc(val ref: String, val lang: String, val tokens: Set<String>)

    companion object {
        /** أداةُ التعريف بحروف العطف والجرّ قبلها، ثمّ الحرفُ الواحد — والأطولُ أوّلاً. */
        private val PROCLITICS = listOf("وال", "فال", "بال", "كال", "لل", "ال", "و", "ف", "ب", "ل", "ك")

        /**
         * صورُ الرمز بلا سابقة: كلُّ سابقةٍ يبقى بعدها ثلاثةُ أحرفٍ فأكثر («والكتاب» ⇐ «كتاب» و«الكتاب»).
         * وشرطُ الثلاثة يمنع «الله» ⇐ «له» و«ولد» ⇐ «لد». وقد تخرج صورةٌ لا معنى لها («وجود» ⇐ «جود»)،
         * فلا تضرّ إلا من بحث بها، ونتيجتُها بعد كلّ نتيجةٍ بالرمز نفسه.
         */
        internal fun variants(token: String): List<String> =
            PROCLITICS.filter { token.startsWith(it) && token.length - it.length >= 3 }.map { token.substring(it.length) }
    }

    private val docs = buildList {
        for (t in graph.of("Text")) add(Doc(t.str("owner_ref"), t.str("lang"), Normalizer.tokens(t.str("body")).toSet()))
        // معجمُ المعسكرات أسماءٌ تُعرض بها الأقوال، لا مصطلحاتٌ تُبحث: نتيجتُها صفٌّ لا يفتح شيئاً (D-143)
        for (t in graph.of("Term").filterNot { it.str("id").startsWith(Texts.CAMP) }) {
            val forms = listOf(t.str("ar")) + t.strs("translit")
            add(Doc(t.str("id"), "*", forms.flatMap(Normalizer::tokens).toSet()))
            @Suppress("UNCHECKED_CAST")
            (t["gloss"] as? Map<String, String>)?.forEach { (lang, g) -> add(Doc(t.str("id"), lang, Normalizer.tokens(g).toSet())) }
        }
    }

    // نفهرس الكلمات الكاملة وصورها فقط، لا كل بادئاتها؛ يبقى الحجم تابعاً لمحتوى الحزمة.
    private val postings: Map<String, IntArray> = buildMap {
        val collected = HashMap<String, MutableList<Int>>()
        docs.forEachIndexed { index, doc ->
            val forms = doc.tokens + doc.tokens.flatMapTo(HashSet()) { variants(it) }
            for (token in forms) collected.getOrPut(token) { ArrayList() }.add(index)
        }
        collected.forEach { (token, ids) -> put(token, ids.toIntArray()) }
    }
    private val vocabulary = postings.keys.sorted()

    /** أول كلمة لا تسبق البادئة؛ تبقى كل الكلمات المطابقة متجاورة في المعجم. */
    private fun matchingDocuments(prefix: String, lang: String?): Set<Int> {
        var low = 0
        var high = vocabulary.size
        while (low < high) {
            val mid = low + (high - low) / 2
            if (vocabulary[mid] < prefix) low = mid + 1 else high = mid
        }
        // قد تحوي بادئة واحدة كلمات أكثر من الوثائق بكثير. نحدد نهاية نطاقها ببحث ثنائي أيضاً،
        // ثم نختار المسح المباشر عندئذ، كيلا نمشي مئات الآلاف من قوائم المواضع في سؤال قصير.
        val start = low
        high = vocabulary.size
        while (low < high) {
            val mid = low + (high - low) / 2
            if (vocabulary[mid].startsWith(prefix)) low = mid + 1 else high = mid
        }
        val end = low
        if (end - start > docs.size) {
            return docs.indices.filterTo(HashSet()) { id ->
                val doc = docs[id]
                (lang == null || doc.lang == lang || doc.lang == "*") &&
                    (doc.tokens.any { it.startsWith(prefix) } || doc.tokens.any { token ->
                        PROCLITICS.any { clitic ->
                            token.startsWith(clitic) && token.length - clitic.length >= 3 &&
                                token.startsWith(prefix, clitic.length)
                        }
                    })
            }
        }
        val matches = HashSet<Int>()
        low = start
        while (low < end) {
            for (id in postings.getValue(vocabulary[low])) {
                if (lang == null || docs[id].lang == lang || docs[id].lang == "*") matches.add(id)
            }
            low++
        }
        return matches
    }

    fun search(query: String, lang: String? = null): List<String> {
        val q = Normalizer.tokens(query).distinct()
        if (q.isEmpty()) return emptyList()
        var candidates: Set<Int>? = null
        // البادئات الأطول أولاً تقلل العمل غالباً؛ ترتيب النتائج مستقل عن ترتيب كلمات السؤال.
        for (word in q.sortedByDescending { it.length }) {
            val matches = matchingDocuments(word, lang)
            candidates = candidates?.intersect(matches) ?: matches
            if (candidates.isEmpty()) return emptyList()
        }
        fun Set<String>.has(w: String) = any { it.startsWith(w) }
        return candidates.orEmpty().asSequence()
            .map { id -> id to q.all { w -> docs[id].tokens.has(w) } }
            // ما طابق بالرمز نفسه أوّلاً (والترتيبُ ثابت، فهو ترتيبُه القديم)، والأقصرُ أخصّ
            .sortedWith(compareBy({ !it.second }, { docs[it.first].tokens.size }, { it.first }))
            .map { docs[it.first].ref }
            .distinct()
            .toList()
    }
}

/** نصوص العرض من L0 وL2 وL3 (D-008): الحكم من رمزه، والعربي متاح دائماً. */
class Texts(private val g: Graph) {
    companion object {
        /** بادئةُ معجم المعسكرات: أسماءُ أصحاب الأقوال الثابتة بلغاتها (D-143). */
        const val CAMP = "term:camp."
    }

    private val byKey = g.of("Text").groupBy { it.str("key") }

    fun text(key: String?, lang: String, level: String = "student"): String? {
        val all = byKey[key ?: return null] ?: return null
        val order = listOf(level) + Capabilities.LENSES.filter { it != level }
        for (lv in order) all.firstOrNull { it.str("lang") == lang && it.str("level") == lv }?.let { return it.str("body") }
        return all.firstOrNull { it.str("lang") == "ar" }?.str("body") // العربي بديل دائم
    }

    fun term(id: String, lang: String): String {
        val t = g[id] ?: return id.substringAfterLast('.')
        @Suppress("UNCHECKED_CAST")
        return if (lang == "ar") t.str("ar") else (t["gloss"] as? Map<String, String>)?.get(lang) ?: t.str("ar")
    }

    fun madhhab(code: String, lang: String) = term("term:madhhab.$code", lang)

    // معجمُ المعسكرات الثابتة (`term:camp.*` في claims/common/terms_camps.jsonl): الاسمُ كما في الكتاب
    // مطبَّعاً ⇐ مصطلحُه. والمطابقةُ بالمطبِّع لا بالحرف («مالك واصحابه» = «مالك وأصحابه»).
    private val camps: Map<String, Entity> by lazy {
        g.of("Term").filter { it.str("id").startsWith(CAMP) }.associateBy { Normalizer.normalize(it.str("ar")) }
    }

    @Suppress("UNCHECKED_CAST")
    private fun campGloss(holder: String, lang: String): String? =
        (camps[Normalizer.normalize(holder)]?.get("gloss") as? Map<String, String>)?.get(lang)?.takeIf { it.isNotBlank() }

    /**
     * صاحبُ القول بلغة العرض (INV-11 · D-021 · D-044 · D-143):
     * - بالعربية: اسمُه كما سمّاه الكتاب («الخرقي» لا «الحنابلة»)، وإلا اسمُ مذهبه.
     * - بغيرها: ترجمتُه من معجم المعسكرات إن كان معسكراً ثابتاً («الجمهور»، «الشافعي»)، وإلا اسمُ
     *   مذهبه إن سمّاه الكتاب. وإلا **null**: لا اسمَ له بهذه اللغة، فيضع العارضُ بديلاً عامّاً من موارد
     *   الواجهة ويعرض الاسمَ العربيَّ (`holderOriginal`) سطراً مستقلاً مقتبساً.
     * ⛔ لا يُترجم اسمٌ مقتبسٌ من الكتاب ترجمةً مخترعة (D-039)، ولا يُدمج حرفٌ عربيٌّ في جملةٍ بلغةٍ أخرى.
     */
    fun holderName(qawlId: String, lang: String): String? {
        val q = g[qawlId] ?: return null
        val holder = q.strOrNull("holder")?.takeIf { it.isNotBlank() }
        val code = q.str("madhhab")
        if (lang == "ar") return holder ?: madhhab(code, lang)
        holder?.let { h -> campGloss(h, lang)?.let { return it } }
        return if (code != "other" && g["term:madhhab.$code"] != null) madhhab(code, lang) else null
    }

    /** الاسمُ العربيُّ كما في الكتاب حين لم يُترجم إلى لغة العرض — يُعرض مقتبساً في سطرٍ مستقلّ (INV-11). */
    fun holderOriginal(qawlId: String, lang: String): String? {
        if (lang == "ar") return null
        val holder = g[qawlId]?.strOrNull("holder")?.takeIf { it.isNotBlank() } ?: return null
        return holder.takeIf { campGloss(it, lang) == null }
    }

    fun hukm(code: String, lang: String) = term("term:hukm.${code.lowercase()}", lang)

    /** نصُّ قيمة المتغيّر المعدود بمفتاحه المشتقّ من مفتاح اسمه (INV-11)، وإلا القيمةُ نفسُها. */
    fun valueLabel(variable: String, value: Any?, lang: String): String =
        g[variable]?.strOrNull("name_key")?.let { text("$it.value.$value", lang) } ?: value.toString()

    /**
     * الحكمُ المعروض: الرمزُ، ومعه قيمةُ الجواب إن كانت (P-012) — «واجب: نصيب أربعة». ⛔ لا يُعرض الرمزُ وحده
     * لقولٍ جوابُه قيمة: «واجب» بلا القيمة جوابٌ عن سؤالٍ لم يُسأل، ويوهم اتفاقَ من اختلفوا في القيمة.
     */
    fun ruling(hukm: String, valueVar: String?, value: String?, lang: String): String =
        hukm(hukm, lang) + if (valueVar != null && value != null) ": " + valueLabel(valueVar, value, lang) else ""

    fun ruling(qawl: Entity, lang: String): String =
        ExerciseGen.valueOf(qawl).let { ruling(ExerciseGen.rulingOf(qawl), it?.first, it?.second, lang) }

    /** عنوان أي كيان له مفتاح اسم أو عنوان. */
    fun label(ref: String, lang: String, level: String = "student"): String {
        val e = g[ref] ?: return text(ref, lang, level) ?: ref
        for (k in listOf("title_key", "name_key", "text_key", "wajh_key", "question_key")) {
            text(e.strOrNull(k), lang, level)?.let { return it }
        }
        return when {
            ref.startsWith("term:") -> term(ref, lang)
            // القولُ يُنسب إلى صاحبه المسمّى إن سمّاه الكتاب («الخرقي»، «ابن مسعود»)، وإلا فمذهبُه:
            // «الحكاية قبل الدعوى» (D-021) تقتضي أن يُرى الاسمُ كما هو في المصدر.
            // وبغير العربية اسمُه المترجم إن كان له، وإلا الاسمُ العربيُّ كما هو (سطرُ عنوانٍ مستقلّ لا جملة؛
            // والجملُ تبنيها الواجهةُ من `holderName` ببديلٍ عامّ)
            ref.startsWith("qawl:") -> holderName(ref, lang) ?: e.strOrNull("holder")?.takeIf { it.isNotBlank() }
                ?: madhhab(e.str("madhhab"), lang)
            else -> ref
        }
    }

    /** كلمات الربط بلغة العرض (من موارد الواجهة L5). */
    data class Words(val and: String, val or: String, val not: String, val yes: String, val no: String)

    /**
     * وصف الشرط بلغة العرض من Expr نفسه، فلا يُعرض حكم مجرّداً من قيده (INV-12).
     * الشروط العامة المشتركة بين كل أقوال المسألة (`skip`) تُحذف لأنها في السؤال نفسه.
     */
    fun conditions(e: Expr, lang: String, w: Words, skip: Set<Expr> = emptySet()): String = when (e) {
        is Expr.All -> e.items.filter { it !in skip }.map { conditions(it, lang, w, skip) }.filter { it.isNotEmpty() }.joinToString(" ${w.and} ")
        is Expr.AnyOf -> "(" + e.items.joinToString(" ${w.or} ") { conditions(it, lang, w, skip) } + ")"
        is Expr.Not -> "${w.not} (" + conditions(e.inner, lang, w, skip) + ")"
        is Expr.Const -> ""
        is Expr.Cmp -> {
            val name = label(e.variable, lang)
            // قيمةُ المتغيّر المعدود نصٌّ بمفتاحه لا رمزٌ لاتينيّ خام (INV-11): كانت تُعرض `ziyada`
            // مفتاح قيمة المعدود مشتقٌّ من مفتاح اسم المتغيّر نفسه، فلا يُفترض شكلُ المعرّف
            fun enumLabel(v: Any?): String = valueLabel(e.variable, v, lang)
            val value = when (e.value) {
                true -> w.yes
                false -> w.no
                is List<*> -> (e.value as List<*>).joinToString("/") { enumLabel(it) }
                else -> enumLabel(e.value)
            }
            val op = when (e.op) { "eq" -> ":"; "ne" -> " ≠"; "in" -> " ∈"; "has" -> " ∋"; "lt" -> " <"; "le" -> " ≤"; "gt" -> " >"; else -> " ≥" }
            "$name$op $value"
        }
    }

    /** الشروط المشتركة بين كل أقوال المسألة (تُحذف من العرض لأنها موضوع السؤال). */
    fun sharedConditions(qawls: List<Entity>): Set<Expr> {
        val sets = qawls.map { q -> (conditionOf(q) as? Expr.All)?.items?.toSet() ?: setOf(conditionOf(q)) }
        return if (sets.isEmpty()) emptySet() else sets.reduce { a, b -> a intersect b }
    }

    @Suppress("UNCHECKED_CAST")
    fun conditionOf(qawl: Entity): Expr = Expr.from((qawl["ruling"] as Map<String, Any?>)["conditions"])

    /** `cited`: البديلُ العامّ بلغة العرض (من موارد الواجهة) لصاحب قولٍ لا اسمَ له بها — انظر `holderName`. */
    fun renderQawl(qawlId: String, lang: String, level: String = "student", cited: String? = null): String {
        val q = g.require(qawlId)
        val m = g.require(q.str("masala_id"))
        val pattern = g["tpl:qawl.$lang"]?.str("pattern") ?: "{madhhab}: {hukm} — {question}"
        // صاحبُ القول كما سمّاه الكتاب أولى من اسم المذهب: «الخرقي» لا «الحنابلة» (D-021)
        return pattern
            .replace("{madhhab}", holderName(qawlId, lang) ?: cited ?: label(qawlId, lang))
            .replace("{hukm}", ruling(q, lang))   // ومعه قيمةُ الجواب (P-012)
            .replace("{question}", text(m.strOrNull("question_key") ?: m.str("title_key"), lang, level) ?: "")
    }
}
