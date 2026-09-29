package app.fiqhlab.engine

/**
 * M6.6 بلاغُ خطأ النسبة — **صيغةٌ يقرؤها المصنع**، لا سطرٌ يبقى في الجهاز وحده.
 *
 * كان البلاغ يُحفظ `"$ref\t$note"` ويُعدّ في «عن التطبيق» ولا يخرج أبداً: فلا يصل إلى من يصحّح
 * الدعوى. وكانت ملاحظةٌ فيها «Tab» تشطر السطر فتُقرأ بقيّتُها مرجعاً. هنا:
 *  ١. [line] يطهّر الملاحظة (لا فواصل ولا أسطر، وبحدٍّ أعلى) فالسطرُ يُقرأ كما كُتب؛
 *  ٢. [digest] يبني من البلاغات **JSON واحداً** يحمل مع كل بلاغٍ دعاواه ومواضعه من الرسم المحمّل،
 *     فيعرف المراجعُ أيَّ دعوى يفتح بلا بحث. ويُرسله المستخدم **بنفسه** من ورقة المشاركة.
 *
 * ⛔ لا يُرسل التطبيق شيئاً من تلقاء نفسه (إفصاحُ أمان البيانات «لا جمع»، STORE_LISTING)،
 * ولا يحمل البلاغُ شيئاً عن المستخدم: لا معرّفَ جهاز ولا لغةً ولا تقدّماً — المرجعُ وملاحظتُه فقط.
 */
data class ErrorReport(val ref: String, val note: String)

object ErrorReports {
    const val FORMAT = "fiqhlab-report"
    const val VERSION = 1L
    const val MAX_NOTE = 1000

    /** سطرُ الحفظ المحلي: `ref<TAB>note` بملاحظةٍ مطهَّرة. المرجعُ معرّفُ كيانٍ لا يحوي فراغاً. */
    fun line(ref: String, note: String): String {
        require(ref.isNotBlank() && ref.none { it.isWhitespace() }) { "مرجع بلاغ غير صالح: «$ref»" }
        return ref + "\t" + clean(note)
    }

    /** يقرأ السطر المحفوظ — ومنه ما حُفظ قبل هذا الملف بلا تطهير (الأول مرجعٌ وما بعده ملاحظة). */
    fun parse(line: String): ErrorReport? {
        val ref = line.substringBefore('\t').trim()
        if (ref.isEmpty() || ref.any { it.isWhitespace() }) return null
        return ErrorReport(ref, clean(line.substringAfter('\t', "")))
    }

    fun clean(note: String): String =
        note.map { if (it.isWhitespace() || it.code < 0x20) ' ' else it }.joinToString("")
            .split(' ').filter { it.isNotEmpty() }.joinToString(" ").take(MAX_NOTE)

    /**
     * البلاغات مجمّعةً للمراجع: لكل بلاغٍ مرجعُه وملاحظتُه، ودعاواه ومواضعُها من الرسم إن وُجد فيه.
     * مسألةٌ ⇐ دعاوى أقوالها · قولٌ ⇐ دعاواه · دعوى ⇐ نفسُها · موضعٌ ⇐ نفسُه. وما لم يُعرف يبقى بلا دعاوى
     * (حزمةٌ أخرى أو معرّفٌ قديم) ولا يُسقط البلاغ.
     */
    fun digest(lines: List<String>, graph: Graph?, packId: String, packVersion: Int): String {
        val reports = lines.mapNotNull(::parse).distinct()
        return Json.write(
            mapOf(
                "format" to FORMAT, "v" to VERSION, "pack" to packId, "pack_version" to packVersion,
                "reports" to reports.map { r ->
                    val claims = graph?.let { claimsOf(it, r.ref) }.orEmpty()
                    val loci = (claims.flatMap { c -> graph?.get(c)?.strs("locus_ids").orEmpty() } +
                        listOfNotNull(r.ref.takeIf { graph?.entityType(it) == "Locus" })).distinct()
                    mapOf("ref" to r.ref, "note" to r.note, "claims" to claims, "loci" to loci)
                },
            ),
        )
    }

    private fun claimsOf(g: Graph, ref: String): List<String> {
        return when (g.entityType(ref)) {
            "Qawl" -> g[ref]!!.strs("claims")
            "Masala" -> g.qawlsOf(ref).flatMap { it.strs("claims") }
            "Claim" -> listOf(ref)
            else -> emptyList()
        }.distinct()
    }
}
