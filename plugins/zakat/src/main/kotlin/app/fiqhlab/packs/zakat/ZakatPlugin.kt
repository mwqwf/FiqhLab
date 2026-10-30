package app.fiqhlab.packs.zakat

import app.fiqhlab.engine.Evaluator
import app.fiqhlab.engine.Facts
import app.fiqhlab.engine.Graph
import app.fiqhlab.engine.Step
import app.fiqhlab.engine.StepSolver
import app.fiqhlab.engine.TableEvaluator
import app.fiqhlab.engine.Verdict

/**
 * ربطُ حاسبة الزكاة بواجهتي المحرّك (M4.2) كما رُبطت المواريث: `Evaluator` لحكم «أتجب الزكاةُ في هذا
 * الصنف؟»، و`StepSolver` لخطوات الحلّ رموزاً وقيماً (INV-11). ولا نصَّ هنا.
 *
 * الوقائع: `zakat:input` ← `ZakatInput` (أو خريطةٌ بصيغة `ZakatData.input`)، و`zakat:subject` ← مفتاحُ
 * الصنف (`NAQD` · `IBIL` · `ZAR#0`…)، و`zakat:madhhab` ← اسمُ المذهب، و`zakat:allow_unbound` ← منطقيّ
 * (للاختبار والتطوير وحدهما)، و`zakat:rabt` ← جسرُ الأوجه (`ZakatRabt` أو نصُّ `khilaf_map.jsonl` من الحزمة، D-226).
 */
object ZakatPlugin : Evaluator, StepSolver {

    const val INPUT = "zakat:input"
    const val SUBJECT = "zakat:subject"
    const val MADHHAB = "zakat:madhhab"
    const val ALLOW_UNBOUND = "zakat:allow_unbound"
    const val RABT = "zakat:rabt"

    @Suppress("UNCHECKED_CAST")
    fun inputOf(facts: Facts): ZakatInput? = when (val v = facts[INPUT]) {
        is ZakatInput -> v
        is Map<*, *> -> runCatching { ZakatData.input(v as Map<String, Any?>) }.getOrNull()
        else -> null
    }

    fun ikhtiyarOf(facts: Facts) = Ikhtiyar(
        madhhab = (facts[MADHHAB] as? String)?.let { m -> Madhhab.entries.firstOrNull { it.name == m } },
        allowUnbound = facts[ALLOW_UNBOUND] == true,
        rabt = when (val r = facts[RABT]) {
            is ZakatRabt -> r
            is String -> ZakatRabt.parse(r)
            else -> ZakatRabt.EMPTY
        },
    )

    /** THABIT = تجب · MUNTAFI = لا تجب (دون النصاب أو لمانع) · UNKNOWN = خلافٌ موقوف أو غيرُ مربوط أو مدخلٌ ناقص. */
    override fun evaluate(graph: Graph, masalaId: String, scope: String, facts: Facts): Verdict {
        // الإضافةُ تجيب فيما تعرف وحده: مسألةٌ في الباب بمتغيّراتٍ ليست من لغتها يحكم فيها المقيِّمُ العام بجداولها
        val input = inputOf(facts) ?: return TableEvaluator.evaluate(graph, masalaId, scope, facts)
        val subject = facts[SUBJECT] as? String ?: return Verdict(Verdict.UNKNOWN, missing = setOf(SUBJECT))
        val r = runCatching { Zakat.solve(input, ikhtiyarOf(facts)) }.getOrNull() ?: return Verdict(Verdict.UNKNOWN)
        val s = r[subject] ?: return Verdict("MUNTAFI")               // صنفٌ لم يُدخَل منه شيء
        return when (s.hal) {
            Hal.WAJIB -> Verdict("THABIT")
            Hal.DUNA_NISAB, Hal.LA_ZAKAT -> Verdict("MUNTAFI")
            else -> Verdict(Verdict.UNKNOWN)
        }
    }

    override fun steps(graph: Graph, masalaId: String, facts: Facts): List<Step> {
        val input = inputOf(facts) ?: return listOf(Step("zakat:invalid", true))
        return steps(input, ikhtiyarOf(facts))
    }

    /** خطوات الحلّ برموزها: الأوجه، ثمّ لكلّ صنفٍ حالُه وسببُه وواجبُه، ثمّ المجموع. */
    fun steps(input: ZakatInput, ikh: Ikhtiyar = Ikhtiyar()): List<Step> {
        val r = runCatching { Zakat.solve(input, ikh) }.getOrNull() ?: return listOf(Step("zakat:invalid", true))
        val out = mutableListOf<Step>()
        r.awjuh.forEach { out += Step("zakat:wajh", "${it.key}=${it.value}") }
        for (s in r.asnaf) {
            out += Step("zakat:hal", "${s.key}=${s.hal.name}")
            if (s.mawqufBi != null) out += Step("zakat:mawquf", "${s.key}=${s.mawqufBi}")
            if (s.sabab.isNotEmpty()) out += Step("zakat:sabab", "${s.key}=${s.sabab}")
            s.khiyarat.forEachIndexed { i, alt -> alt.forEach { out += Step("zakat:wajib", "${s.key}#$i=${it.naw.name}:${it.qadr}") } }
        }
        r.majmuNaqdan?.let { out += Step("zakat:majmu", it.toString()) }
        return out
    }
}
