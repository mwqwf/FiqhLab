"""استيراد نص طبعة مصوّرة إلى المخزن الداخلي (M2.2) بمسارات «كتاب > باب» وأرقام الصفحات المطبوعة.

المدخل: JSONL من ocr_gemini ({leaf, page_label, body, margin}). المخرج: factory/store/<name>.jsonl
بمقاطع {path, page, leaf, origin, text}: المتن `author`، والهامش `modern_addition` (D-014: لا يُعدّ متن المؤلف).
تشغيل: python -m fiqhlab_factory.ingest <name> <ocr_glob...> [--margin=other_work] [--kitab=كتاب …] [--replace]
"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

from .ocr_gemini import shape
from .trust import STORE

_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
FRAME = "()*﴿﴾«»[]{}-ـ.:،؛ "
ORNAMENT_RE = re.compile(r"^(?:ه\s+)?(.*?)(?:\s+ه)?$")  # الزخرفة حول العناوين تُقرأ «ه»
# رأسُ الصفحة الجاري: اسمُ الطبعة يطبعه الناشرُ أعلى كلّ صفحة («(المغني والشرح الكبير) <موضوع الصفحة>»
# أو وحده) — ليس عنوانَ باب (عيب 2026-10-23: صار `path` لنحو 60 موضعاً، «كتاب الفرائض > المغني والشرح الكبير»)
RUNNING_HEADER_RE = re.compile(r"المغن[يى]\s*والشرح\s*الكبير")
# والرأسُ الطويلُ (موضوعُه يتجاوز 70 حرفاً أو 10 كلمات، أو فيه رقمُ الصفحة) لم يكن «مؤطّراً» فبقي في النصّ:
# أوّلُ السطر اسمُ الطبعة مغلَقاً بقوسه («(المغني والشرح الكبير) <موضوع> ٣»)، أو آخرُه مفتوحاً بقوسه
# («٤٦ <موضوع> ( المغني والشرح الكبير )») — ورقمُ الصفحة قبله أو بعده (`long_running_header`، 2026-10-23)
_N = r"[\s0-9٠-٩۰-۹]*"
LONG_HEADER_RE = re.compile(rf"^{_N}\(?\s*{RUNNING_HEADER_RE.pattern}\s*\)|\(\s*{RUNNING_HEADER_RE.pattern}\s*\)?{_N}$")
# وتوقيعُ الملزمة أسفلَ أوّل صفحاتها: «( الجزء السابع )» ورقمُها «( V )» (‏٧ مقروءاً لاتينيّاً) — المغني ص49 وص161 وص177
SIGNATURE_RE = re.compile(r"^الجزء\s+\S+$")
ARABIC_LETTER_RE = re.compile(r"[\u0621-\u064A]")
# سطرُ متنٍ يبدأ بحرفٍ عربيٍّ غيرِ مقوَّس ثم يفتح قوساً لآيةٍ أو اقتباسٍ فيه نصّ: «والزوجة ثبت بقوله تعالى ( ولهن الربع مما تركتم )»
INLINE_QUOTE_RE = re.compile(r"^[\u0621-\u064A][^()﴿﴾]*?[(﴿]\s*[^()﴿﴾\s]")


def inline_quote(line: str) -> bool:
    """السطرُ متنٌ فيه اقتباسٌ مقوَّسٌ لا عنوان (عيب ص63 من المغني، 2026-10-23).

    `heading` يعدّ السطرَ القصيرَ الذي فيه قوسٌ «مؤطّراً» إذا لم يزد على نصّه المجرَّد بأكثر من حرفين، فسطرُ
    «والزوجة ثبت بقوله تعالى ( ولهن الربع مما تركتم )» — وآخرُه قوسُ الآية — صار باباً ومسارَ ما يليه.
    والعنوانُ المؤطَّر يُفتح بقوسه أو زخرفته؛ أمّا سطرٌ أوّلُه نصٌّ غيرُ مقوَّس وأوّلُ قوسٍ فيه فتحٌ يليه نصّ
    فاقتباسٌ في أثناء الكلام. ⛔ يُستثنى ما أوّلُه كلمةٌ بنيويّة («فصل ( في كذا )»، «باب …»: `STRUCTURAL_RE`)،
    وما بعد الزخرفة «ه» يُفحص كذلك. ولا يمسّ رأسَ الصفحة («موضوع (المغني والشرح الكبير)») فيُفحص بعده.
    """
    core = ORNAMENT_RE.match(line.strip()).group(1).strip()
    return bool(INLINE_QUOTE_RE.match(core)) and not STRUCTURAL_RE.match(core)


def long_running_header(line: str) -> bool:
    """السطرُ رأسُ صفحةٍ جارٍ مهما طال: يبدأ باسم الطبعة مغلَقاً بقوسه أو ينتهي به مفتوحاً بقوسه (`LONG_HEADER_RE`).

    ⛔ عيب 2026-10-23: `heading` لا يعدّ السطرَ «مؤطّراً» إلا إن لم يزد نصُّه على 70 حرفاً و10 كلمات ولا رقمَ فيه،
    فبقي 107 رؤوسٍ في نصّ متن المغني (منها «المغنى» ص74 وص104 وص189 التي فاتت نمطَ `lint_claims` الحرفيّ).
    واسمُ الطبعة لا يقع في كلام المؤلّف، والقوسُ الملاصقُ له على طرف السطر شرطٌ فلا يُطوى سطرٌ ذُكر فيه في أثنائه.
    """
    return bool(LONG_HEADER_RE.search(line.strip()))


def heading(line: str, aside_guard: bool = True, long_header: bool = True, lemma_guard: bool = True) -> tuple[str, str] | None:
    """(kind, title) إن كان السطر عنواناً: kitab لـ«كتاب …»، وbab لما أحاطته أقواس أو نجوم أو زخرفة،
    وheader لرأس الصفحة الجاري (`running_header`، والطويلُ `long_running_header`): يُطوى من النصّ ولا يغيّر المسار.
    `aside_guard=False` = سلوكُ ما قبل إصلاح الاقتباس المقوَّس (`inline_quote`) — لـ`repath` وحده.
    `long_header=False` = سلوكُ ما قبل طيّ الرأس الطويل (`long_running_header`) — لـ`repath` وحده."""
    raw = line.strip()
    inner = re.sub(r"[\s0-9٠-٩۰-۹]+$", "", ORNAMENT_RE.match(raw).group(1).strip(FRAME)).strip(FRAME)
    if long_header and long_running_header(raw):
        return "header", inner
    if not inner or inner.startswith("بسم الله") or re.search(r"[0-9٠-٩۰-۹]", inner):
        return None  # البسملة وتذييل الصفحة ليسا عناوين
    framed = any(ch in raw for ch in "()*﴿﴾") and len(inner) <= 70
    if inner.startswith("كتاب") and len(inner.split()) <= 7 and (framed or len(raw.split()) <= 5):
        return "kitab", re.sub(r"\s*[:.].*$", "", inner).strip()
    if framed and len(inner.split()) <= 10 and raw.lstrip(FRAME + "ه")[:1] and inner and not inner.endswith(("?", "؟")):
        stripped = raw.strip(FRAME + "ه ")
        if stripped == inner or len(stripped) - len(inner) <= 2:
            if running_header(inner):
                return "header", inner
            if aside_guard and inline_quote(raw):
                return None
            # D-189: لمّةُ شرح، أو بيتُ شعرٍ بفاصلةِ شطرَيه «*» (تقاريظُ آخر الخرشي). `lemma_guard=False` لـ`repath` وحده.
            if lemma_guard and (LEMMA_RE.match(inner) or "*" in inner):
                return None
            return "bab", inner
    return None


def running_header(title: str) -> bool:
    """العنوانُ رأسُ صفحةٍ جارٍ لا باب: فيه اسمُ الطبعة «المغني والشرح الكبير».

    ⛔ اسمُ الطبعة جمعُ ناشرٍ لكتابين في مجلّدٍ واحد (المغني لابن قدامة وفي هامشه الشرح الكبير)، فلا يقع في
    عنوانٍ وضعه المؤلّف. والموضوعُ الذي يتبعه («… ) توريث ذوي الأرحام مع الزوج والزوجة») ملخّصُ الناشر
    لتلك الصفحة وحدها: فلو صار باباً لورثته الصفحاتُ التالية بلا رأسٍ مقروءٍ عنواناً (وأكثرُ الرؤوس فيها رقمُ
    الصفحة فلا تُقرأ عنواناً أصلاً)، والتطبيقُ يعرض المسارَ مرجعاً للموضع «كتاب > باب · ج/ص» والصفحةُ فيه بعد.
    فيُسقط الرأسُ كلُّه ويرث المقطعُ مسارَ آخر عنوانٍ حقيقيّ قبله.

    ومثلُه توقيعُ الملزمة «( الجزء السابع )» و«( V )»: كان الرأسُ التالي يغطّيه، فلمّا سقط الرأسُ ظهر مساراً
    («كتاب الفرائض > الجزء السابع» لص178–191) — وعنوانٌ بلا حرفٍ عربيٍّ ليس عنواناً في كتابٍ عربيّ.
    """
    t = title.strip()
    return bool(RUNNING_HEADER_RE.search(t) or SIGNATURE_RE.match(t) or not ARABIC_LETTER_RE.search(t))


SENTENCE_END = (".", ":", "؟", "?", "!", "»")
# D-189: في الشروح على المتون يُطبع مطلعُ الجملة المشروحة بين قوسين «(قوله تجعل فريضة الانكار) هذا…» — لمّةٌ لا باب.
#   الخرشي (98 مقطعاً) صار كلُّه أبواباً من هذا القبيل.
LEMMA_RE = re.compile(r"^(?:قوله|قولها|قولهم|قال)\b")
STRUCTURAL_RE = re.compile(r"(?:مسئلة|مسألة|فصل|الفصل|باب|الباب|كتاب|الركن|القول)\b")


def paren_depth(line: str, depth: int = 0) -> int:
    """عمقُ الأقواس الهلاليّة المفتوحة بعد السطر (لا ينزل عن صفر: قوسُ إغلاقٍ زائدٌ لا يُبقي ديناً)."""
    for ch in line:
        if ch == "(":
            depth += 1
        elif ch == ")" and depth:
            depth -= 1
    return depth


def continues_quote(line: str, prev: str, depth: int) -> bool:
    """السطرُ تتمّةُ قوسٍ فُتح قبله لا عنوان (عيب ص7 من الشرح الكبير، 2026-10-23).

    المتنُ المشروح يُطبع بين قوسين ويلتفّ على أسطر: «(وللأب ثلاثة أحوال … وهي مع ذكور» ثم
    «الولد أو ولد الابن … ومن معه )». فالسطرُ الثاني قصيرٌ وفيه قوسٌ فعدّه `heading` عنواناً «مؤطّراً»،
    فبُتر المقطعُ عند «ذكور» وصار ما بعده `path` لكلّ ما يليه. والتتمّةُ: قوسٌ مفتوحٌ قبلها (`depth`)،
    وأوّلُ قوسٍ فيها إغلاق، والسطرُ السابق لم ينته بفاصلة جملة (فعنوانُ «الباب الرابع )» بعد جملةٍ
    تامّةٍ يبقى عنواناً وإن بقي قبله قوسٌ مفتوحٌ من خطأ قراءة).
    """
    first = next((ch for ch in line if ch in "()"), "")
    if depth <= 0 or first != ")" or prev.rstrip().endswith(SENTENCE_END):
        return False
    # «مسئلة ) قال ( …» سقط قوسُ فتحه قبل «مسئلة»: فاتحةُ مسألةٍ لا تتمّة
    return not STRUCTURAL_RE.match(line.strip().lstrip(FRAME + "ه"))


def page_number(label: str) -> int | None:
    m = re.search(r"\d+", (label or "").translate(_DIGITS))
    return int(m.group()) if m else None


def segments(pages: list[dict], margin_origin: str = "modern_addition",
             pinned: dict[int, int] | None = None, quote_guard: bool = True,
             header_guard: bool = True, aside_guard: bool = True, long_header_guard: bool = True,
             kitab0: str = "مقدمة", lemma_guard: bool = True) -> list[dict]:
    """يحوّل الصفحات المرتبة إلى مقاطع؛ العناوين تغيّر المسار، والمقطع = ما بين عنوانين في الصفحة.

    `pinned` = {الورقة: الصفحةُ المطبوعة المتحقَّقة بصرياً} من `qa/repaginate.jsonl` (D-154): تُقدَّم على الإزاحة.
    `quote_guard=False` = سلوكُ ما قبل 2026-10-23 (تتمّةُ القوس عنوان) — لا يستعمله إلا `repath` ليتحقّق أنّ
    وصفةَ الإدخال تعيد المخزنَ القائمَ بايتاً ببايت قبل أن يستبدله.
    `header_guard=False` = سلوكُ ما قبل إصلاح رأس الصفحة (2026-10-23): الرأسُ الجاري عنوانُ باب — لـ`repath` كذلك.
    `aside_guard=False` = سلوكُ ما قبل إصلاح الاقتباس المقوَّس (`inline_quote`، ص63 من المغني) — لـ`repath` كذلك.
    `long_header_guard=False` = سلوكُ ما قبل طيّ الرأس الطويل (`long_running_header`) — لـ`repath` كذلك.
    """
    # D-189: `kitab0` كتابُ البداية: مدى الأوراق في books.json يُختار بابَ كتابٍ بعينه (الخرشي 193–239 = الفرائض)
    #   فلا يُنتظر عنوانُ «كتاب …» في أوّله؛ وكان الافتراضُ «مقدمة» يُخفي الكتابَ كلَّه عن الاستخراج (الخرشي وتبيين الحقائق).
    kitab, bab = kitab0, ""
    out: list[dict] = []
    depth, prev = 0, ""  # القوسُ المفتوح يعبر الأسطرَ والصفحات (تتمّةُ المتن المشروح أوّلَ الصفحة التالية)
    # رقم الصفحة المطبوع يُقرأ خطأً أحياناً، والمجلد قد يضمّ جزأين بترقيمين؛ فالمرجع إزاحة الأغلبية
    # بين الورقة والصفحة في الجوار (±10 أوراق)، والمخالف لها يُصحَّح بها
    reads = {p["leaf"]: page_number(p.get("page_label", "")) for p in pages}

    def local_offset(leaf: int) -> int | None:
        near = [n - lf for lf, n in reads.items() if n is not None and abs(lf - leaf) <= 10]
        return max(set(near), key=near.count) if near else None

    for p in sorted(pages, key=lambda r: r["leaf"]):
        read, off = reads[p["leaf"]], local_offset(p["leaf"])
        page = p["leaf"] + off if off is not None and (read is None or read - p["leaf"] != off) else read
        # ⛔ D-154: ورقةٌ مكرّرةٌ في المسح وأخرى ساقطة تجعل القراءةَ الصحيحةَ مخالفةً للإزاحة فتُصحَّح خطأً
        #    (المغني ج7: الورقتان 126 و127 = ص124 وص125 صارتا ص122 وص123) — فالمتحقَّقُ بصرياً يُقدَّم
        if pinned and p["leaf"] in pinned:
            page = pinned[p["leaf"]]
        buf: list[str] = []

        def flush():
            if buf:
                out.append({"path": [kitab] + ([bab] if bab else []), "page": page, "leaf": p["leaf"],
                            "origin": "author", "text": "\n".join(buf)})
                buf.clear()

        for line in (p.get("body") or "").splitlines():
            if not line.strip():
                continue
            h = heading(line, aside_guard, long_header_guard, lemma_guard)
            if h and h[0] == "header" and not header_guard:
                h = ("bab", h[1])
            # ورأسُ الطبعة على طرف السطر لا يكون تتمّةَ قوس («المغني والشرح الكبير) فروع في ميراث المفقود» ص207
            # أوّلُ قوسٍ فيه إغلاقٌ بعد قوسٍ مفتوح فبقي نصّاً): يُطوى (`long_header_guard`)
            edge = long_header_guard and h and h[0] == "header" and long_running_header(line)
            if h and (edge or not (quote_guard and h[0] in ("bab", "header") and continues_quote(line, prev, depth))):
                if h[0] == "header":   # رأسُ الصفحة: يُطوى من النصّ كما كان، ولا يقطع المقطعَ ولا يغيّر المسار
                    depth, prev = paren_depth(line, depth), line
                    continue
                flush()
                if h[0] == "kitab":
                    kitab, bab = h[1], ""
                else:
                    bab = h[1]
            else:
                buf.append(line.strip())
            depth, prev = paren_depth(line, depth), line
        flush()
        if (p.get("margin") or "").strip():
            out.append({"path": [kitab] + ([bab] if bab else []), "page": page, "leaf": p["leaf"],
                        "origin": margin_origin, "text": p["margin"].strip()})
    return out


def lost_kutub(store_file: Path, new_segs: list[dict]) -> set[str]:
    """كتبُ المخزن القائم التي لا يحملها الإدخالُ الجديد (فيمحوها لو كُتب)."""
    if not store_file.exists():
        return set()
    old = {json.loads(ln)["path"][0] for ln in store_file.read_text(encoding="utf-8").splitlines() if ln.strip()}
    # D-192: «مقدمة» ليست كتاباً بل مسارُ ما سبق أوّلَ عنوان؛ إعادةُ الإدخال بكتاب البداية (D-189) تطويها عمداً
    #   (المهذّب: 4 مقاطع «مقدمة» ⇒ كتابُ الفرائض) — فلا تُعدّ محواً، وإلا رُفض الإدخالُ ودارت السلسلةُ بلا نهاية.
    return old - {s["path"][0] for s in new_segs} - {"مقدمة"}


def main(argv: list[str]) -> int:
    # --margin=other_work: الهامش كتاب آخر (مثل الشرح الكبير تحت المغني)، لا إضافة محقق؛ ولا يُنسب إلى المصدر في الحالين
    margin_origin = next((a.split("=", 1)[1] for a in argv if a.startswith("--margin=")), "modern_addition")
    replace = "--replace" in argv
    kitab0 = next((a.split("=", 1)[1] for a in argv if a.startswith("--kitab=")), "مقدمة")
    argv = [a for a in argv if not a.startswith(("--margin=", "--kitab=")) and a != "--replace"]
    name, patterns = argv[0], argv[1:]
    pages = [json.loads(ln) for pat in patterns for f in glob.glob(pat)
             for ln in Path(f).read_text(encoding="utf-8").splitlines() if ln.strip()]
    pages = [{**p, **shape(p)} for p in pages]  # سطور قديمة قبل توحيد الشكل
    from .repaginate import pins
    segs = segments(pages, margin_origin, pins(name), kitab0=kitab0)
    # وتصحيحاتُ القراءة المؤكَّدة (D-271، `qa/store_readings.jsonl`) — فلا يعود الخطأُ بإعادة الإدخال
    from .readings import fix_segments
    segs = fix_segments(name, segs)
    out = STORE / f"{name}.jsonl"
    # ⛔⛔ الإدخالُ يكتب المخزنَ كلَّه من جديد. فإدخالُ مجلَّدٍ آخر من الكتاب نفسه (أبوابُ الصلاة من ج1
    #    بعد الفرائض من ج6) كان سيمحو الفرائضَ صامتاً وعليها دعاوى مقفلة. فيُرفض ما لم يُطلب `--replace`.
    lost = sorted(lost_kutub(out, segs))
    if lost and not replace:
        print(f"⛔ {out.name}: الإدخالُ يمحو كتباً قائمةً في المخزن ({'، '.join(lost[:5])}"
              f"{'…' if len(lost) > 5 else ''}) — مجلَّدٌ آخر يحتاج مخزناً آخر، أو `--replace` عن علم",
              file=sys.stderr)
        return 2
    out.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in segs), encoding="utf-8")
    kutub = sorted({s["path"][0] for s in segs})
    print(f"✓ {out.name}: {len(pages)} صفحة ← {len(segs)} مقطعاً · {len(kutub)} كتاباً")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
