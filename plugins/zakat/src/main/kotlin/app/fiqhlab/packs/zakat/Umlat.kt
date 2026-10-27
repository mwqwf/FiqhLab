package app.fiqhlab.packs.zakat

import java.math.BigInteger
import java.util.Currency
import java.util.Locale

/**
 * العملاتُ الحاليّة كلُّها: قائمةُ ISO 4217 من المنصّة نفسها بلا شبكة (`java.util.Currency`) — الرمزُ
 * والاسمُ بلغة العرض وخاناتُ الكسر (الوحدةُ الصغرى). والتنفيذُ الثاني في المصنع يحمل جدولاً ثابتاً
 * (`factory/fiqhlab_factory/iso4217.py`) يُقارَن بهذه القائمة في `zakat_diff compare`.
 *
 * خاناتُ الكسر كما تنصّها ISO 4217 لا كما يُتعامل بها في السوق: الينُ صفر، والدينارُ الكويتيّ والبحرينيّ
 * والأردنيّ والعُمانيّ (الريال) والليبيّ والتونسيّ والعراقيّ ثلاث، وأكثرُها اثنتان. ⚠️ والريالُ الإيرانيّ
 * في ISO اثنتان وإن كان يُتداول بلا كسور. و«-1» للرموز التي لا وحدةَ صغرى لها (XXX · XAU…): لا تقريبَ
 * فيها، وتُعرض القيمةُ دقيقةً وحدها.
 *
 * (`java.util.Currency` خاصٌّ بـJVM؛ ونقلُ الإضافة إلى commonMain عند M14 يستبدله بجدولٍ مولَّد بالبيانات نفسها.)
 */
data class Umla(val code: String, val digits: Int) {
    fun name(locale: Locale): String = Currency.getInstance(code).getDisplayName(locale)
}

object Umlat {
    private val byCode: Map<String, Umla> by lazy {
        Currency.getAvailableCurrencies().map { Umla(it.currencyCode, it.defaultFractionDigits) }
            .sortedBy { it.code }.associateBy { it.code }
    }

    fun all(): List<Umla> = byCode.values.toList()
    fun exists(code: String) = code in byCode
    fun digits(code: String): Int = byCode[code]?.digits ?: error("عملةٌ ليست في ISO 4217: $code")
}

/**
 * التقريبُ **للعرض وحده**: نصفٌ فأكثر يُرفع (للقيم غير السالبة)، بعدد خانات العملة. والحسابُ كلُّه
 * قبله كسورٌ تامّة؛ ولا يدخل ناتجُ هذه الدالّة حساباً آخر.
 */
object Taqrib {
    fun round(k: Kasr, digits: Int): String {
        require(digits >= 0) { "خاناتٌ سالبة" }
        require(!k.isNegative) { "لا تقريبَ لسالب" }
        val scale = BigInteger.TEN.pow(digits)
        val units = (k * Kasr.of(scale) + Kasr.of(1, 2)).floor
        if (digits == 0) return units.toString()
        val s = units.toString().padStart(digits + 1, '0')
        return s.dropLast(digits) + "." + s.takeLast(digits)
    }

    /** بخانات العملة، أو `null` لعملةٍ بلا وحدةٍ صغرى. */
    fun forUmla(k: Kasr?, umla: String): String? {
        if (k == null) return null
        val d = Umlat.digits(umla)
        return if (d < 0) null else round(k, d)
    }
}
