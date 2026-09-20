package app.fiqhlab.engine

/**
 * قارئ JSON صغير بلا اعتمادات (الحزم تخزّن الشروط والجداول نصوصَ JSON).
 * الأنواع: Map<String, Any?> · List<Any?> · String · Double/Long · Boolean · null.
 */
object Json {
    fun parse(text: String): Any? {
        val p = Parser(text)
        val v = p.value()
        p.ws()
        require(p.i == text.length) { "JSON: نص زائد عند ${p.i}" }
        return v
    }

    /** كتابة JSON (للنسخ الاحتياطي المحلي لحالة المتعلم، M6.7). */
    fun write(v: Any?): String = StringBuilder().also { write(v, it) }.toString()

    private fun write(v: Any?, b: StringBuilder) {
        when (v) {
            null -> b.append("null")
            is Boolean, is Int, is Long -> b.append(v)
            // ‏NaN وInfinity ليسا JSON صالحاً: يُرفضان صراحةً ولا يُكتب نصٌّ لا يُقرأ (نسخةٌ احتياطية تكسر صامتةً)
            is Number -> {
                val d = v.toDouble()
                require(!d.isNaN() && !d.isInfinite()) { "عدد لا يُكتب في JSON: $v" }
                b.append(d)
            }
            is String -> {
                b.append('"')
                for (c in v) {
                    when {
                        c == '"' -> b.append('\\').append('"')
                        c == '\\' -> b.append('\\').append('\\')
                        c.code < 0x20 -> b.append('\\').append('u').append(c.code.toString(16).padStart(4, '0'))
                        else -> b.append(c)
                    }
                }
                b.append('"')
            }
            is Map<*, *> -> {
                b.append('{')
                v.entries.forEachIndexed { i, (k, x) ->
                    if (i > 0) b.append(',')
                    write(k.toString(), b)
                    b.append(':')
                    write(x, b)
                }
                b.append('}')
            }
            is Iterable<*> -> {
                b.append('[')
                v.forEachIndexed { i, x ->
                    if (i > 0) b.append(',')
                    write(x, b)
                }
                b.append(']')
            }
            else -> write(v.toString(), b)
        }
    }

    private class Parser(val s: String) {
        var i = 0

        fun ws() {
            while (i < s.length && s[i].isWhitespace()) i++
        }

        fun value(): Any? {
            ws()
            require(i < s.length) { "JSON: نهاية مبكرة" }
            return when (val c = s[i]) {
                '{' -> obj()
                '[' -> arr()
                '"' -> str()
                't' -> lit("true", true)
                'f' -> lit("false", false)
                'n' -> lit("null", null)
                else -> if (c == '-' || c.isDigit()) num() else throw IllegalArgumentException("JSON: رمز غير متوقع '$c' عند $i")
            }
        }

        fun lit(w: String, v: Any?): Any? {
            require(s.startsWith(w, i)) { "JSON: متوقع $w عند $i" }
            i += w.length
            return v
        }

        fun num(): Any {
            val st = i
            while (i < s.length && (s[i].isDigit() || s[i] in "+-.eE")) i++
            val t = s.substring(st, i)
            // عددٌ مشوَّه («1-2») يُعطي خطأ JSON مفهوماً بموضعه، لا استثناءَ تحويلٍ غامضاً
            return runCatching { if (t.any { it in ".eE" }) t.toDouble() else t.toLong() }
                .getOrElse { throw IllegalArgumentException("JSON: عدد غير صالح «$t» عند $st") }
        }

        fun str(): String {
            val b = StringBuilder()
            i++
            while (true) {
                require(i < s.length) { "JSON: نص غير مغلق" }
                val c = s[i++]
                if (c == '"') return b.toString()
                if (c != '\\') {
                    b.append(c)
                    continue
                }
                when (val e = s[i++]) {
                    'n' -> b.append('\n')
                    't' -> b.append('\t')
                    'r' -> b.append('\r')
                    'b' -> b.append(8.toChar())
                    'f' -> b.append(12.toChar())
                    'u' -> {
                        // أربعُ خاناتٍ ستّ عشرية لا أقلّ ولا بإشارة: `\u-12f` و`\u12` خطأُ JSON مفهوم
                        require(i + 4 <= s.length) { "JSON: هروب يونيكود مبتور عند $i" }
                        val hex = s.substring(i, i + 4)
                        require(hex.all { it.isDigit() || it.lowercaseChar() in 'a'..'f' }) { "JSON: هروب يونيكود غير صالح: \\u$hex" }
                        b.append(hex.toInt(16).toChar())
                        i += 4
                    }
                    else -> b.append(e)
                }
            }
        }

        fun arr(): List<Any?> {
            val out = ArrayList<Any?>()
            i++
            ws()
            require(i < s.length) { "JSON: مصفوفة غير مغلقة" }
            if (s[i] == ']') {
                i++
                return out
            }
            while (true) {
                out.add(value())
                ws()
                when (s[i++]) {
                    ']' -> return out
                    ',' -> {}
                    else -> throw IllegalArgumentException("JSON: متوقع , أو ] عند ${i - 1}")
                }
            }
        }

        fun obj(): Map<String, Any?> {
            val out = LinkedHashMap<String, Any?>()
            i++
            ws()
            require(i < s.length) { "JSON: كائن غير مغلق" }
            if (s[i] == '}') {
                i++
                return out
            }
            while (true) {
                ws()
                val k = str()
                ws()
                require(s[i++] == ':') { "JSON: متوقع : عند ${i - 1}" }
                out[k] = value()
                ws()
                when (s[i++]) {
                    '}' -> return out
                    ',' -> {}
                    else -> throw IllegalArgumentException("JSON: متوقع , أو } عند ${i - 1}")
                }
            }
        }
    }
}
