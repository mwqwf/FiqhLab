package app.fiqhlab.engine

/** SHA-256 بكوتلن نقية (بلا java.security، D-015) للتحقق من سلامة الحزمة. */
object Sha256 {
    private val K = longArrayOf(
        0x428a2f98L, 0x71374491L, 0xb5c0fbcfL, 0xe9b5dba5L, 0x3956c25bL, 0x59f111f1L, 0x923f82a4L, 0xab1c5ed5L,
        0xd807aa98L, 0x12835b01L, 0x243185beL, 0x550c7dc3L, 0x72be5d74L, 0x80deb1feL, 0x9bdc06a7L, 0xc19bf174L,
        0xe49b69c1L, 0xefbe4786L, 0x0fc19dc6L, 0x240ca1ccL, 0x2de92c6fL, 0x4a7484aaL, 0x5cb0a9dcL, 0x76f988daL,
        0x983e5152L, 0xa831c66dL, 0xb00327c8L, 0xbf597fc7L, 0xc6e00bf3L, 0xd5a79147L, 0x06ca6351L, 0x14292967L,
        0x27b70a85L, 0x2e1b2138L, 0x4d2c6dfcL, 0x53380d13L, 0x650a7354L, 0x766a0abbL, 0x81c2c92eL, 0x92722c85L,
        0xa2bfe8a1L, 0xa81a664bL, 0xc24b8b70L, 0xc76c51a3L, 0xd192e819L, 0xd6990624L, 0xf40e3585L, 0x106aa070L,
        0x19a4c116L, 0x1e376c08L, 0x2748774cL, 0x34b0bcb5L, 0x391c0cb3L, 0x4ed8aa4aL, 0x5b9cca4fL, 0x682e6ff3L,
        0x748f82eeL, 0x78a5636fL, 0x84c87814L, 0x8cc70208L, 0x90befffaL, 0xa4506cebL, 0xbef9a3f7L, 0xc67178f2L,
    ).map { it.toInt() }.toIntArray()

    fun hex(data: ByteArray): String {
        val h = longArrayOf(0x6a09e667L, 0xbb67ae85L, 0x3c6ef372L, 0xa54ff53aL, 0x510e527fL, 0x9b05688cL, 0x1f83d9abL, 0x5be0cd19L).map { it.toInt() }.toIntArray()
        val bitLen = data.size.toLong() * 8
        val padLen = ((data.size + 9 + 63) / 64) * 64
        val msg = data.copyOf(padLen)
        msg[data.size] = 0x80.toByte()
        for (i in 0 until 8) msg[padLen - 1 - i] = (bitLen ushr (8 * i)).toByte()
        val w = IntArray(64)
        for (chunk in 0 until padLen step 64) {
            for (i in 0 until 16) {
                val j = chunk + i * 4
                w[i] = (msg[j].toInt() and 0xff shl 24) or (msg[j + 1].toInt() and 0xff shl 16) or
                    (msg[j + 2].toInt() and 0xff shl 8) or (msg[j + 3].toInt() and 0xff)
            }
            for (i in 16 until 64) {
                val s0 = w[i - 15].rotateRight(7) xor w[i - 15].rotateRight(18) xor (w[i - 15] ushr 3)
                val s1 = w[i - 2].rotateRight(17) xor w[i - 2].rotateRight(19) xor (w[i - 2] ushr 10)
                w[i] = w[i - 16] + s0 + w[i - 7] + s1
            }
            var a = h[0]; var b = h[1]; var c = h[2]; var d = h[3]
            var e = h[4]; var f = h[5]; var g = h[6]; var hh = h[7]
            for (i in 0 until 64) {
                val t1 = hh + (e.rotateRight(6) xor e.rotateRight(11) xor e.rotateRight(25)) + ((e and f) xor (e.inv() and g)) + K[i] + w[i]
                val t2 = (a.rotateRight(2) xor a.rotateRight(13) xor a.rotateRight(22)) + ((a and b) xor (a and c) xor (b and c))
                hh = g; g = f; f = e; e = d + t1; d = c; c = b; b = a; a = t1 + t2
            }
            h[0] += a; h[1] += b; h[2] += c; h[3] += d; h[4] += e; h[5] += f; h[6] += g; h[7] += hh
        }
        return h.joinToString("") { it.toUInt().toString(16).padStart(8, '0') }
    }
}

/** بيان الحزمة (ARCHITECTURE: الحزمة .flpack). */
data class PackManifest(
    val id: String, val version: Int, val engineMin: Int, val dev: Boolean, val sha256: String,
    /**
     * من دقّق هذه الحزمة: `human` (إنسانٌ مسمّى) · `machine` (تدقيقٌ آليّ بصريّ، D-050) · `none`.
     * ⛔ وبيانٌ قديمٌ بلا هذا الحقل يُقرأ `none` لا `human`: الصمتُ ليس شهادة.
     */
    val audit: String = "none",
) {
    companion object {
        @Suppress("UNCHECKED_CAST")
        fun parse(json: String): PackManifest {
            val m = Json.parse(json) as Map<String, Any?>
            return PackManifest(
                m["id"] as String, (m["version"] as Number).toInt(), (m["engine_min"] as Number).toInt(),
                m["dev"] as Boolean, m["sha256"] as String, (m["audit"] as? String) ?: "none",
            )
        }
    }
}

class PackException(msg: String) : Exception(msg)

/** تحميل حزمة بعد التحقق من التوافق والبصمة (M6.1). لا يُحمَّل رسم معطوب أو مُعدَّل. */
object PackLoader {
    /**
     * حزمٌ عدّة في رسمٍ واحد (D-177): كلٌّ تُتحقَّق بصمتُها وحدها ثم تُدمج. والبيانُ الجامع: معرّفُه
     * معرّفاتُها بترتيبها، وإصدارُه ومحرّكُه الأعلى، وبصمتُه بصمةُ بصماتها، و`dev` إن كانت فيها واحدة،
     * ووسمُ تدقيقه **الأدنى** بينها (`none` < `machine` < `human`): لا تشهد حزمةٌ مدقَّقة لأختها.
     */
    fun loadAll(packs: List<Pair<String, ByteArray>>): Pair<PackManifest, Graph> {
        require(packs.isNotEmpty()) { "لا حزمة" }
        val loaded = packs.map { (m, g) -> load(m, g) }
        if (loaded.size == 1) return loaded[0]
        val ms = loaded.map { it.first }
        val rank = listOf("none", "machine", "human")
        val audit = ms.map { it.audit }.minByOrNull { rank.indexOf(it).let { i -> if (i < 0) 0 else i } } ?: "none"
        val manifest = PackManifest(
            id = ms.joinToString("+") { it.id }, version = ms.maxOf { it.version },
            engineMin = ms.maxOf { it.engineMin }, dev = ms.any { it.dev },
            sha256 = Sha256.hex(ms.joinToString("\n") { it.sha256 }.encodeToByteArray()), audit = audit,
        )
        return manifest to Graph.merge(loaded.map { it.second })
    }

    fun load(manifestJson: String, graphBytes: ByteArray): Pair<PackManifest, Graph> {
        val m = PackManifest.parse(manifestJson)
        if (m.engineMin > EngineInfo.SCHEMA_VERSION) throw PackException("الحزمة تحتاج محركاً أحدث (${m.engineMin})")
        if (Sha256.hex(graphBytes) != m.sha256) throw PackException("بصمة الحزمة لا تطابق بيانها")
        return m to Graph.fromJsonl(graphBytes.decodeToString())
    }
}

/**
 * أيُّ حزمةٍ مضمّنةٍ تُفتح عند الإقلاع (M6.1 · M7). كان التطبيق يرجع إلى `dev` بلا شرط — وحارسُ
 * الإصدار (`releasePackGuard`) **يمنع** شحن حزمة التطوير، فكان بناءُ الإصدار الأوّل بحزمة الفرائض
 * وحدها سيفتح على «pack error» لكل مستخدم (يُرفض به التطبيق في Play: «الحدّ الأدنى من الوظيفة»).
 *
 * الترتيب: المحفوظة إن كانت مضمّنة · ثم `dev` إن وُجدت (سلوك بناء التطوير كما كان) · ثم أوّل حزمةٍ
 * بترتيبٍ ثابت · وإلا `null` (لا حزمة أصلاً — يقوله التطبيق ولا يخترع).
 */
object PackChoice {
    const val DEV = "dev"

    fun choose(saved: String?, available: List<String>): String? = when {
        saved != null && saved in available -> saved
        DEV in available -> DEV
        else -> available.sorted().firstOrNull()
    }
}
