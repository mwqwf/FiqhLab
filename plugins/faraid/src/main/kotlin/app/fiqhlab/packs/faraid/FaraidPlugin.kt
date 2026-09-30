package app.fiqhlab.packs.faraid

import app.fiqhlab.engine.Evaluator
import app.fiqhlab.engine.Facts
import app.fiqhlab.engine.Graph
import app.fiqhlab.engine.Step
import app.fiqhlab.engine.StepSolver
import app.fiqhlab.engine.TableEvaluator
import app.fiqhlab.engine.Verdict

/**
 * ربط الحلّال بواجهتي المحرك (M4.2): `Evaluator` لحكم «أيرث هذا الوارث؟»، و`StepSolver` لشرح
 * الخطوات (قالب 11). ولا نصّ هنا ألبتّة: الخطوة رمزٌ وقيمة (INV-11)، والعرض يُبنى عليها بمفاتيح
 * نصّ في الحزمة.
 *
 * الوقائع: `faraid:<HEIR>` ← العدد (‏`Int`)، و`faraid:subject` ← اسم رمز الوارث المسؤول عنه.
 * وما لم يُدعم لا يُخترع له حكم: `UNKNOWN` مع رمز سببه في الخطوات (INV-06).
 */
object FaraidPlugin : Evaluator, StepSolver {

    const val PREFIX = "faraid:"
    const val SUBJECT = "faraid:subject"
    /** `faraid:madhhab` ← اسم رمز المذهب (`HANAFI`…)؛ وغيابه = مواضع الخلاف تُعلن ولا تُحسم. */
    const val MADHHAB = "faraid:madhhab"

    /**
     * `faraid:majhul` ← مجهول الحال بجهته (M5.1): `KHUNTHA:<Jiha>` · `HAML:<Jiha>` · `MAFQUD:<Heir>`،
     * و`faraid:yurja` ← أيُرجى اتضاح الخنثى (لا يُحتاج إليه إلا عند الحنابلة).
     */
    const val MAJHUL = "faraid:majhul"
    const val YURJA = "faraid:yurja"

    /** يفكّ المجهول من الوقائع؛ وقيمةٌ لا تُفهم = `null` (فلا يُخترع لها معنى). */
    fun majhulOf(facts: Facts): Majhul? {
        val raw = facts[MAJHUL] as? String ?: return null
        val (kind, what) = raw.split(':').takeIf { it.size == 2 } ?: return null
        val jiha = Jiha.entries.firstOrNull { it.name == what }
        return when (kind) {
            "KHUNTHA" -> jiha?.let { KhunthaMushkil(it, facts[YURJA] as? Boolean) }
            "HAML" -> jiha?.let { Haml(it) }
            "MAFQUD" -> Heir.entries.firstOrNull { it.name == what }?.let { Mafqud(it) }
            else -> null
        }
    }

    fun madhhabOf(facts: Facts): Madhhab? = (facts[MADHHAB] as? String)?.let { m -> Madhhab.entries.firstOrNull { it.name == m } }

    fun estateOf(facts: Facts): Estate = Heir.entries.mapNotNull { h ->
        val v = facts["$PREFIX${h.name}"]
        val n = when (v) {
            is Int -> v
            is Long -> v.toInt()
            is Number -> v.toInt()
            is Boolean -> if (v) 1 else 0
            else -> null
        }
        if (n != null && n > 0) h to n else null
    }.toMap()

    /** THABIT = يرث · MUNTAFI = لا يرث (محجوبٌ أو غيرُ وارث) · UNKNOWN = لم يُنصّ أو لم يُدعم. */
    override fun evaluate(graph: Graph, masalaId: String, scope: String, facts: Facts): Verdict {
        // الإضافة تُجيب فيما تعرف وحده: مسألةُ بابٍ بمتغيّراتٍ ليست من لغة الحلّال (تركةٌ بورثتها)
        // يحكم فيها المقيِّم العام بجداولها — وإلا صار وجودُ الإضافة يُعمي الباب عن جداوله.
        val estate = estateOf(facts)
        val majhul = majhulOf(facts)
        if (estate.isEmpty() && majhul == null) return TableEvaluator.evaluate(graph, masalaId, scope, facts)
        val subject = facts[SUBJECT] as? String ?: return Verdict(Verdict.UNKNOWN, missing = setOf(SUBJECT))
        val heir = Heir.entries.firstOrNull { it.name == subject }
            ?: return Verdict(Verdict.UNKNOWN, missing = setOf(SUBJECT))
        if (majhul != null) {
            // يرث يقيناً إن كان له في كل حالٍ نصيب، ولا يرث إن لم يكن له في حالٍ منها، وإلا فحكمه
            // موقوفٌ على البيان — `UNKNOWN` لا حكمٌ مخترع
            val t = runCatching { Taqdir.solve(estate, majhul, madhhabOf(facts)) }.getOrNull()
            if (t == null || !t.solved || t.ahwal.isEmpty()) return Verdict(Verdict.UNKNOWN)
            val k = majhul as? KhunthaMushkil
            val isKhuntha = k != null && heir == Heir.KHUNTHA
            // قسمةٌ باتّة بلا موقوف (الحنفية في الخنثى): الحكم بما أُعطي فعلاً
            if (t.mawquf == 0L) {
                val v = if (isKhuntha) t.majhulGiven else t.given[heir] ?: 0L
                return Verdict(if (v > 0) "THABIT" else "MUNTAFI")
            }
            val inAll = t.ahwal.map { h ->
                val who = if (isKhuntha) (if (h.code == "dhakar") k!!.jiha.male else k!!.jiha.female) else heir
                (h.solution.sharesPerHead[who] ?: 0) > 0
            }
            return when {
                inAll.all { it } -> Verdict("THABIT")
                inAll.none { it } -> Verdict("MUNTAFI")
                else -> Verdict(Verdict.UNKNOWN)
            }
        }
        val s = runCatching { Faraid.solve(estate, madhhabOf(facts)) }.getOrNull()
            ?: return Verdict(Verdict.UNKNOWN)                  // تركة محالة: لا حكم لها
        if (!s.solved) return Verdict(Verdict.UNKNOWN)          // خلافٌ معلن لا حكمٌ مخترع
        return Verdict(if ((s.sharesPerHead[heir] ?: 0) > 0) "THABIT" else "MUNTAFI")
    }

    override fun steps(graph: Graph, masalaId: String, facts: Facts): List<Step> {
        val majhul = majhulOf(facts)
        return if (majhul != null) taqdirSteps(estateOf(facts), majhul, madhhabOf(facts)) else steps(estateOf(facts), madhhabOf(facts))
    }

    /** خطوات مسألة التقدير برموزها: الخلاف، فالطريقة، فالأحوال، فالجامعة، فالعطاء، فالموقوف. */
    fun taqdirSteps(estate: Estate, majhul: Majhul, madhhab: Madhhab? = null): List<Step> {
        val t = runCatching { Taqdir.solve(estate, majhul, madhhab) }.getOrNull()
            ?: return listOf(Step("faraid:invalid", true))
        if (!t.solved) return listOf(Step("faraid:unsupported", t.unsupported!!.name))
        val out = mutableListOf<Step>()
        t.khilaf.forEach { out += Step("faraid:khilaf", "$it@${t.madhhab}") }
        out += Step("faraid:taqdir", t.method!!)
        t.ahwal.forEach { out += Step("faraid:hal", "${it.code}=${it.solution.corrected}") }
        out += Step("faraid:jamia", t.jamia)
        t.laHadd.forEach { out += Step("faraid:la_hadd", it.name) }
        t.given.forEach { (h, v) -> out += Step("faraid:yuta", "${h.name}=$v") }
        if (majhul is KhunthaMushkil) out += Step("faraid:yuta", "KHUNTHA=${t.majhulGiven}")
        if (t.baytAlMal > 0) out += Step("faraid:bayt_al_mal", t.baytAlMal)
        out += Step("faraid:mawquf", t.mawquf)
        return out
    }

    /** خطوات الحلّ برموزها: الحجب، فالفروض، فالتعصيب، فالأصل والعول، فالتصحيح، فالسهام. */
    fun steps(estate: Estate, madhhab: Madhhab? = null): List<Step> {
        val s = runCatching { Faraid.solve(estate, madhhab) }.getOrNull()
            ?: return listOf(Step("faraid:invalid", true))
        if (!s.solved) return listOf(Step("faraid:unsupported", s.unsupported!!.name))
        val out = mutableListOf<Step>()
        s.khilaf.forEach { out += Step("faraid:khilaf", "$it@${s.madhhab}") }
        s.blocked.forEach { out += Step("faraid:hajb", "${it.heir.name}<${it.by.name}") }
        s.exhausted.forEach { out += Step("faraid:istighraq", it.name) }
        s.excluded.forEach { out += Step("faraid:la_yarith", it.name) }          // ذو رحمٍ في مذهبٍ لا يورّثه
        s.parts.forEach { p -> out += Step("faraid:${p.code}", "${p.members.keys.joinToString("+") { it.name }}=${p.share}") }
        out += Step("faraid:asl", s.base)
        if (s.awl > 0) out += Step("faraid:awl", s.awl)
        if (s.radd) out += Step("faraid:radd", true)
        if (s.corrected != (if (s.awl > 0) s.awl else s.base)) out += Step("faraid:tashih", s.corrected)
        s.sharesPerHead.forEach { (h, v) -> out += Step("faraid:sahm", "${h.name}=$v") }
        return out
    }
}
