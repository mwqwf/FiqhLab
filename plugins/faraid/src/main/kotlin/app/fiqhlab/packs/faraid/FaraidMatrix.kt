package app.fiqhlab.packs.faraid

import app.fiqhlab.engine.Json

/**
 * MW.5 — المصفوفةُ الرباعية: المسألةُ الواحدة محلولةً بالمذاهب الأربعة جنباً إلى جنب (P-015 · D-144).
 *
 * ⛔ **حكايةٌ لا ترجيح:** لا عمودَ «راجح» ولا ترتيبَ تفضيل؛ كلُّ عمودٍ هو `Faraid.solve` لمذهبه
 * حرفاً بحرف (لا حلَّ ثانياً هنا)، والمصفوفةُ تُعلّم ما اختلف ورمزَ الخلاف المسبِّب، وتُحيل كلَّ رمزٍ
 * إلى مسألته وقوله من `claims/faraid/khilaf_map.jsonl` — وما لم يُربط يُعلَّم «لم يُربط مصدره»
 * بسببه ولا يُكتم (A8).
 */

/** مصدرُ رمز خلافٍ في مذهبٍ واحد: مربوطٌ بقولٍ ≥R2 بموضعه، أو غيرُ مربوطٍ بسببٍ مكتوب. */
sealed class KhilafSource {
    data class Linked(val refs: List<Ref>) : KhilafSource()
    data class Unlinked(val reason: String) : KhilafSource()
    data class Ref(val masalaId: String, val qawlId: String, val why: String)

    companion object {
        const val NOT_LINKED = "لم يُربط مصدره"
    }
}

/** جسرُ الخلاف إلى المصادر كما في `khilaf_map.jsonl` (يُقرأ نصاً؛ الإضافةُ لا تقرأ ملفات). */
class KhilafMap(private val rows: Map<String, Map<Madhhab, KhilafSource>>) {

    /** مصدرُ الرمز في المذهب؛ وما ليس في الخريطة أصلاً يُعلَّم «لم يُربط مصدره» لا يُسقط. */
    fun source(code: String, m: Madhhab): KhilafSource =
        rows[code]?.get(m) ?: KhilafSource.Unlinked(KhilafSource.NOT_LINKED)

    companion object {
        val EMPTY = KhilafMap(emptyMap())

        private fun madhhab(s: String) = Madhhab.entries.firstOrNull { it.name.equals(s, ignoreCase = true) }

        @Suppress("UNCHECKED_CAST")
        fun parse(jsonl: String): KhilafMap {
            val out = mutableMapOf<String, MutableMap<Madhhab, KhilafSource>>()
            jsonl.lineSequence().map { it.trim() }.filter { it.isNotEmpty() }.forEach { line ->
                val o = Json.parse(line) as Map<String, Any?>
                val code = o["code"] as? String ?: return@forEach
                val row = out.getOrPut(code) { mutableMapOf() }
                (o["links"] as? Map<String, Any?>).orEmpty().forEach { (k, v) ->
                    val m = madhhab(k) ?: return@forEach
                    val refs = (v as? List<Any?>).orEmpty().mapNotNull { r ->
                        val e = r as? Map<String, Any?> ?: return@mapNotNull null
                        KhilafSource.Ref(e["masala_id"] as String, e["qawl_id"] as String, e["why"] as? String ?: "")
                    }
                    if (refs.isNotEmpty()) row[m] = KhilafSource.Linked(refs)
                }
                (o["unlinked"] as? Map<String, Any?>).orEmpty().forEach { (k, v) ->
                    val m = madhhab(k) ?: return@forEach
                    if (m !in row) row[m] = KhilafSource.Unlinked("${KhilafSource.NOT_LINKED}: ${v as? String ?: ""}")
                }
            }
            return KhilafMap(out)
        }
    }
}

/**
 * خليّةُ (وارث × مذهب). `share` نصيبُ الصنف كلّه من أصل المال، و`sharesPerHead`/`corrected` سهمُ
 * الرأس من المصحّ، و`amount` مبلغُ الصنف كلّه إن أُعطيت تركة. خليّةُ مذهبٍ امتنع فيه الحلّ فارغةٌ
 * (`share == null`) ويُعلن السببُ في `MadhhabColumn.unsupported` — لا تُقرَّب.
 */
data class MatrixCell(
    val share: Fraction?,
    val sharesPerHead: Long?,
    val corrected: Long?,
    val amount: BigFraction? = null,
    val blocked: Boolean = false,
    val exhausted: Boolean = false,
    val excluded: Boolean = false,
    /** مُنع مَن في الخليّة من الإرث بمانعٍ قام به (‏`Mawani`) في هذا المذهب — كلُّهم لا بعضُهم (MW.7). */
    val mamnu: Boolean = false,
)

data class MatrixRow(
    val heir: Heir,
    val count: Int,
    val cells: Map<Madhhab, MatrixCell>,
    /** اختلفت الخلايا بين المذاهب (نصيباً أو مبلغاً أو حالاً). */
    val differs: Boolean,
    /** رموزُ الخلاف المسبِّبة (ما لم يتّفق عليه الأربعة) — فارغةٌ إن لم يختلف الصفّ. */
    val causes: List<String>,
)

/** عمودُ المذهب: حلُّه كما هو، ومبلغُه إن أُعطيت تركة. */
data class MadhhabColumn(
    val madhhab: Madhhab,
    val solution: Solution,
    val tarika: TarikaResult? = null,
    /** مَن حُذف بمانعٍ في هذا المذهب ورمزُ خطوته (فارغٌ بلا موانع أو حين امتنع الحساب). */
    val mamnu: List<Pair<Mani, String>> = emptyList(),
) {
    val unsupported get() = solution.unsupported
}

data class FaraidMatrix(
    val estate: Estate,
    val columns: Map<Madhhab, MadhhabColumn>,
    val rows: List<MatrixRow>,
    /** نصيبُ بيت المال في كلّ مذهب (صفرٌ حيث رُدّ). */
    val baytAlMal: Map<Madhhab, Fraction>,
    val baytAlMalDiffers: Boolean,
    /** كلُّ رمز خلافٍ لم يتّفق عليه الأربعة ⇐ مصدرُه في كلّ مذهبٍ أخرجه. */
    val sources: Map<String, Map<Madhhab, KhilafSource>>,
) {
    val differs get() = baytAlMalDiffers || rows.any { it.differs }
}

/**
 * ⚠️ مساواةُ `Fraction` (صنفُ بيانات) على الحقلين الخامين لا المختصرين، فـ`1/2 ≠ 3/6` بـ`equals`؛
 * والمصفوفةُ تقارن الخلايا بالمساواة، فتُخزَّن كسورُها مختصرةً ليكون الاتّفاقُ اتّفاقاً حقاً.
 */
private fun reduced(num: Long, den: Long): Fraction = Fraction(num, den).let { Fraction(it.n, it.d) }

/**
 * يحلّ المسألة بالمذاهب الأربعة (`Faraid.solve` لكلّ مذهب، و`TarikaSolver` إن أُعطيت تركة).
 * ترتيبُ الأعمدة ترتيبُ `Madhhab.entries` الزمنيّ لا ترتيبُ تفضيل.
 *
 * `mawani` (MW.7): موانعُ الإرث كما في `Mawani.solve` لكلّ مذهبٍ بعينه — فالقاتلُ خطأً يُحذف عند مَن يمنعه، ويُعلن
 * امتناعُ الحساب عند المالكيّة؛ وكلُّ عمودٍ يحسب ورثتَه الباقين **بأعدادهم بعد الحذف**، والتركةُ بالمبلغ عليهم.
 * وبلا موانع فالحسابُ هو نفسُه حرفاً بحرف.
 */
fun Faraid.solveAll(
    estate: Estate,
    tarika: Tarika? = null,
    khilafMap: KhilafMap = KhilafMap.EMPTY,
    mawani: List<Mani> = emptyList(),
): FaraidMatrix {
    val c = estate.filterValues { it > 0 }
    // الورثةُ الباقون في كلّ مذهبٍ بعد الموانع (وحيث امتنع الحسابُ بمانعٍ: الورثةُ كما أُدخلوا، والعمودُ ممتنع)
    val left = mutableMapOf<Madhhab, Estate>()
    val cols = Madhhab.entries.associateWith { m ->
        if (mawani.isEmpty()) {
            left[m] = c
            MadhhabColumn(m, solve(c, m), tarika?.let { TarikaSolver.solve(c, it, m) })
        } else {
            val r = Mawani.solve(c, mawani, m)
            val rest = c.toMutableMap()
            r.mamnu.forEach { (mani, _) -> rest[mani.heir] = (rest[mani.heir] ?: 0) - mani.count }
            val e = rest.filterValues { it > 0 }
            left[m] = e
            // التركةُ بالمبلغ لا تُقسم في عمودٍ امتنع حسابُه (بمانعٍ أو بغيره): لا قسمةَ بلا حكم
            val tr = if (r.solved && e.isNotEmpty()) tarika?.let { TarikaSolver.solve(e, it, m) } else null
            MadhhabColumn(m, r.solution, tr, r.mamnu)
        }
    }
    // وامتناعُ الحلّ في مذهبٍ دون غيره سببٌ معلنٌ أيضاً برمزه في الخريطة (`unsupported:*`)
    val codeSets = cols.mapValues { (_, col) ->
        col.solution.khilaf.toSet() + listOfNotNull(col.unsupported?.let { "unsupported:${it.name}" })
    }
    val common = codeSets.values.reduce { a, b -> a intersect b }
    val disputed = codeSets.values.flatten().distinct().filter { it !in common }

    fun cell(col: MadhhabColumn, h: Heir): MatrixCell {
        val s = col.solution
        val amount = col.tarika?.byHeir?.get(h)
        // كلُّ مَن في الصنف ممنوع: لا يرث ولا يحجب، ونصيبُه صفرٌ معلَّمٌ بسببه (لا «محجوب»)
        val allMamnu = col.mamnu.isNotEmpty() && (left.getValue(col.madhhab)[h] ?: 0) == 0
        if (allMamnu && s.solved) return MatrixCell(Fraction.ZERO, 0L, s.corrected, amount, mamnu = true)
        if (!s.solved || s.corrected == 0L) return MatrixCell(null, null, null, amount)
        val per = s.sharesPerHead[h] ?: 0L
        return MatrixCell(
            share = reduced(per * (left.getValue(col.madhhab)[h] ?: 0), s.corrected),
            sharesPerHead = per,
            corrected = s.corrected,
            amount = amount,
            blocked = s.blocked.any { it.heir == h },
            exhausted = h in s.exhausted,
            excluded = h in s.excluded,
        )
    }

    val rows = c.keys.sortedBy { it.ordinal }.map { h ->
        val cells = cols.mapValues { (_, col) -> cell(col, h) }
        // الاختلافُ في النصيب أو المبلغ أو الحال، لا في المصحّ (فالمصحُّ يختلف بلا اختلاف نصيب)
        val keys = cells.values.map { listOf(it.share, it.amount, it.blocked, it.exhausted, it.excluded, it.mamnu) }
        val differs = keys.distinct().size > 1
        MatrixRow(h, c[h]!!, cells, differs, if (differs) disputed else emptyList())
    }
    val bayt = cols.mapValues { (_, col) ->
        val s = col.solution
        if (s.solved && s.corrected > 0) reduced(s.baytAlMal, s.corrected) else Fraction.ZERO
    }
    val sources = disputed.associateWith { code ->
        codeSets.filterValues { code in it }.keys.associateWith { m -> khilafMap.source(code, m) }
    }
    return FaraidMatrix(c, cols, rows, bayt, bayt.values.distinct().size > 1, sources)
}
