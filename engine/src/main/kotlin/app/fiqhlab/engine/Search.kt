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
 * مطابقة بادئات لكل كلمات الاستعلام. يكفي حجم الحزم الأولى؛ وتُراجع الحاجة إلى FTS في M6.8.
 */
class SearchIndex(graph: Graph) {
    private data class Doc(val ref: String, val lang: String, val tokens: Set<String>)

    private val docs = buildList {
        for (t in graph.of("Text")) add(Doc(t.str("owner_ref"), t.str("lang"), Normalizer.tokens(t.str("body")).toSet()))
        for (t in graph.of("Term")) {
            val forms = listOf(t.str("ar")) + t.strs("translit")
            add(Doc(t.str("id"), "*", forms.flatMap(Normalizer::tokens).toSet()))
            @Suppress("UNCHECKED_CAST")
            (t["gloss"] as? Map<String, String>)?.forEach { (lang, g) -> add(Doc(t.str("id"), lang, Normalizer.tokens(g).toSet())) }
        }
    }

    fun search(query: String, lang: String? = null): List<String> {
        val q = Normalizer.tokens(query)
        if (q.isEmpty()) return emptyList()
        return docs.asSequence()
            .filter { lang == null || it.lang == lang || it.lang == "*" }
            .map { d -> d to q.count { w -> d.tokens.any { it.startsWith(w) } } }
            .filter { (_, hits) -> hits == q.size }
            .sortedBy { (d, _) -> d.tokens.size } // الأقصر أخصّ
            .map { it.first.ref }
            .distinct()
            .toList()
    }
}

/** نصوص العرض من L0 وL2 وL3 (D-008): الحكم من رمزه، والعربي متاح دائماً. */
class Texts(private val g: Graph) {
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

    fun hukm(code: String, lang: String) = term("term:hukm.${code.lowercase()}", lang)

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
            ref.startsWith("qawl:") -> e.strOrNull("holder")?.takeIf { it.isNotBlank() } ?: madhhab(e.str("madhhab"), lang)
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
            val nameKey = g[e.variable]?.strOrNull("name_key")
            fun enumLabel(v: Any?): String =
                nameKey?.let { text("$it.value.$v", lang) } ?: v.toString()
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

    fun renderQawl(qawlId: String, lang: String, level: String = "student"): String {
        val q = g.require(qawlId)
        val m = g.require(q.str("masala_id"))
        val pattern = g["tpl:qawl.$lang"]?.str("pattern") ?: "{madhhab}: {hukm} — {question}"
        // صاحبُ القول كما سمّاه الكتاب أولى من اسم المذهب: «الخرقي» لا «الحنابلة» (D-021)
        return pattern
            .replace("{madhhab}", q.strOrNull("holder")?.takeIf { it.isNotBlank() } ?: madhhab(q.str("madhhab"), lang))
            .replace("{hukm}", hukm(ExerciseGen.rulingOf(q), lang))
            .replace("{question}", text(m.strOrNull("question_key") ?: m.str("title_key"), lang, level) ?: "")
    }
}
