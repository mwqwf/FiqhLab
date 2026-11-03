package app.fiqhlab

import app.fiqhlab.packs.faraid.Heir
import app.fiqhlab.packs.faraid.WasfAskCode
import app.fiqhlab.packs.faraid.WasfDraft
import app.fiqhlab.packs.faraid.WasfParser
import app.fiqhlab.packs.faraid.WasfSex

/**
 * جلسة الوصف ومشتقاته فقط، قيم خالصة في الذاكرة بلا نموذج يدوي أو نتيجة أو تخزين.
 * لا مساواة بنيوية للجلسة: إعادة تحليل النص نفسه يجب أن تنشر هوية جديدة في Compose،
 * ولو تساوت المسودتان بالقيمة، كي لا يبقى زر أو جواب مرتبطًا بالتحليل السابق.
 */
class WasfSession private constructor(
    val text: String,
    val draft: WasfDraft? = null,
    val answers: Map<Int, Map<Heir, Int>> = emptyMap(),
    val deceased: WasfSex? = null,
    val error: Msg? = null,
    val notes: List<Msg> = emptyList(),
    private val parsedText: String? = null,
) {
    constructor() : this(text = "")

    /** أي اختلاف حرفي يبطل مشتقات النص وحدها؛ القيمة نفسها لا تهدم جوابًا قائمًا. */
    fun edit(text: String): WasfSession = if (text == this.text) this else WasfSession(text)

    /** التحليل العربي القائم، بلا نقل للأجوبة من تحليل سابق ولو للنص نفسه. */
    fun parse(): WasfSession {
        val d = WasfParser.parse(text)
        return WasfSession(text, draft = d, deceased = d.deceased, parsedText = text)
    }

    /** الهوية تمنع حدثًا قديمًا بعد إعادة التحليل؛ والنص يحرس أصل المسودة عند الفعل نفسه. */
    private fun owns(expected: WasfDraft?): Boolean =
        expected != null && draft === expected && parsedText == text

    fun answer(expected: WasfDraft, index: Int, counts: Map<Heir, Int>): WasfSession {
        if (!owns(expected) || index !in expected.asks.indices ||
            expected.asks[index].code == WasfAskCode.DECEASED_SEX) return this
        return withAnswer(index, counts.toMap(), deceased)
    }

    /** الجنس وعلامة إجابة سؤاله انتقال واحد، ولا يقبل سؤالًا من مسودة قديمة. */
    fun answerSex(expected: WasfDraft, index: Int, sex: WasfSex): WasfSession {
        if (!owns(expected) || index !in expected.asks.indices ||
            expected.asks[index].code != WasfAskCode.DECEASED_SEX) return this
        return withAnswer(index, emptyMap(), sex)
    }

    private fun withAnswer(index: Int, counts: Map<Heir, Int>, sex: WasfSex?): WasfSession =
        WasfSession(text, draft, answers + (index to counts), sex, error, notes, parsedText)

    fun ready(expected: WasfDraft?): Boolean =
        owns(expected) && wasfReady(expected!!, answers, deceased)

    /** يستهلك التحليل عند نجاح التأكيد فقط؛ الحدث القديم لا يملأ شيئًا ولا يغير الرسائل الحديثة. */
    fun fill(expected: WasfDraft?): WasfSessionFill {
        if (!owns(expected)) return WasfSessionFill(this, null)
        val (fill, err) = wasfFill(expected!!, answers, deceased)
        if (fill == null) {
            return WasfSessionFill(WasfSession(text, draft, answers, deceased, err, notes, parsedText), null)
        }
        val next = WasfSession(text, notes = listOf(Msg("faraid_mw_wasf_filled")) + fill.notes)
        return WasfSessionFill(next, fill)
    }
}

/** جلسة ما بعد الفعل، وقيمة الملء المسموح بتطبيقها على النموذج إن وجدت. */
data class WasfSessionFill(val session: WasfSession, val fill: WasfFill?)
