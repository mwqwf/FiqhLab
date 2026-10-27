#!/usr/bin/env bash
# ☁️ خطُّ كتب المذاهب — نسخةُ السحابة (MC.2 · D-047).
# لكل كتابٍ في `factory/books.json`: قراءةٌ بصرية ← إدخالٌ للمخزن ← استخراجُ الباب.
# كلُّ خطوةٍ تتخطّى ما أُنجز (الاستئناف بالأوراق في ocr_gemini، وبالقطع في extract).
# ⛔ الترتيبُ مقصود: الكتابُ الأوّل يُستكمل قبل أن يُبدأ الثاني — فبابُ مذهبٍ تامٌّ خيرٌ من بابَين مبتورَين.
set -uo pipefail
cd "$(dirname "$0")/../factory"
export PYTHONIOENCODING=utf-8
log="store/raw/books.log"
mkdir -p store/raw
note() { echo "$(date -u '+%Y-%m-%d %H:%M') $*" | tee -a "$log"; }

# قارئُ books.json: `fiqhlab_factory.books pending` يُخرج سطراً لكل كتابٍ غير منجَز بأعمدةٍ مفصولةٍ بـ\x1f
# (لا بالجدولة: حقلان فارغان متتاليان ينهاران فيها فتنزاح الأعمدة):
#   store archive from to layout source_id pack kitab scope margin
# والحقولُ الأربعة الأخيرة اختياريّةٌ في books.json، وافتراضيُّها بابُ الفرائض كما كان الخطُّ حرفاً
# (‏faraid · «كتاب الفرائض» · بلا نطاق · بلا margin) — فلا يتغيّر شيءٌ في كتب الفرائض.
# ⛔ ويُفحص الملفُّ أولاً: اسمُ مخزنٍ يخالف لاحقةَ المصدر يُقرأ ثم لا يجده الاستخراج (سطر الباجوري).
python -m fiqhlab_factory.books check >>"$log" 2>&1 || { note '⛔ books.json فيه خطأ شكل — انظر books.log'; exit 1; }
mapfile -t books < <(python -m fiqhlab_factory.books pending)
# D-191: ميزانيةُ الشوط تُعرف هنا (يمرّرها خطُّ المصنع) ليقف الاستخراجُ بمهلةٍ نظيفة قبل القاطع فتُسجَّل حصيلتُه
START=$(date +%s); B_HARD="${FIQHLAB_B_HARD:-2400}"
left_seconds() { echo $(( B_HARD - ( $(date +%s) - START ) - 60 )); }
# ⛔ D-191: حجمُ القطعة وحدودُها كما يستخرج الخطُّ نفسُه (BOOK_CHUNK، بلا --leaves): بحجمٍ آخر تختلف أسماءُ القطع
#   فلا يبلغ العدُّ صفراً أبداً ولا يُوسم الكتاب (قِيس 2026-10-26: القطعُ p231/p235 بحجم 4 والعدُّ بحجم 2 قال «بقي 10»)
BOOK_CHUNK="${FIQHLAB_BOOK_CHUNK:-4}"
chunks_left() { python -c "import sys;from fiqhlab_factory.extract import remaining;print(remaining(sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[5]),sys.argv[4]))" "$pack" "$source_id" "$kitab" "$scope" "$BOOK_CHUNK" 2>/dev/null || echo "?"; }

for line in "${books[@]}"; do
  IFS=$'\x1f' read -r store archive a z layout source_id pack kitab scope margin <<<"$line"
  ocr="store/raw/${store}_ocr.jsonl"
  want=$((z - a + 1))
  note "بدء $store: الأوراق $a–$z من $archive"
  if [ "$layout" = "top-bottom" ]; then export OCR_LAYOUT=top-bottom; else unset OCR_LAYOUT; fi
  before_n=0; [ -f "$ocr" ] && before_n=$(wc -l <"$ocr")
  python -m fiqhlab_factory.ocr_gemini "$archive" "$a" "$z" "$ocr" >>"$log" 2>&1 || true
  done_n=0
  [ -f "$ocr" ] && done_n=$(wc -l <"$ocr")
  note "$store: قُرئ $done_n من $want ورقة (هذا الشوط: $((done_n - before_n)))"
  # ⛔ D-187: شوطٌ لا يقرأ ورقةً واحدة يترك علامةَ تعثّرٍ **مودَعة** (`raw/books.stall.json`)؛ وشوطُ تقدّمٍ يمحوها.
  #    خطُّ المصنع يقرؤها: تعثّرٌ ثانٍ متتالٍ يوقف سلسلةَ الكتب بدل أن تلتهم شوطاً بعد شوط (13 شوطاً ضاعت 2026-10-26).
  stall() { printf '{"store": "%s", "leaves": %s, "why": "%s", "at": "%s"}\n' "$store" "$done_n" "$1" "$(date -u +%FT%TZ)" > store/raw/books.stall.json; }
  # D-189: التعثّرُ يُقاس حيث كانت أوراقٌ تنتظر؛ شوطُ استخراجٍ صرف (الأوراقُ كلُّها مقروءةٌ من قبل) ليس تعثّراً
  if [ "$before_n" -lt "$want" ] && [ "$done_n" -le "$before_n" ]; then
    stall "ocr"
    note "⛔ $store: لا تقدّم في هذا الشوط — انظر أسطر ✗ أعلاه (علامةُ تعثّر)"
  elif [ "$done_n" -gt "$before_n" ]; then
    rm -f store/raw/books.stall.json
  fi
  if [ "$done_n" -lt "$want" ]; then
    note "$store: لم يكتمل (حصة) — يُستأنف غداً، ولا يُدخل المخزن ناقصاً"
    break
  fi
  # D-189: كتابُ البداية هو كتابُ البند (مدى الأوراق اختير له)؛ وكان «مقدمة» يُخفي المخزنَ كلَّه عن الاستخراج
  python -m fiqhlab_factory.ingest "$store" "$ocr" --kitab="$kitab" ${margin:+--margin=$margin} >>"$log" 2>&1 \
    || { stall "ingest"; note "⛔ تعذّر إدخال $store — انظر السطر ⛔ أعلاه (علامةُ تعثّر)"; break; }   # D-192: لا دورانَ بلا علامة
  n_kitab=$(python -c "import json,sys;print(sum(1 for l in open(sys.argv[1],encoding='utf-8') if json.loads(l)['path'][0]==sys.argv[2]))" "store/$store.jsonl" "$kitab")
  if [ "${n_kitab:-0}" -eq 0 ]; then
    stall "no-kitab"
    note "⛔ $store: لا مقطعَ من «$kitab» في المخزن — لا استخراجَ ولا وسم (علامةُ تعثّر)"
    break
  fi
  # D-189: الوسمُ منجزاً بعد استخراجٍ تامٍّ وحده: استخراجٌ أخفق كان يُوسم فيضيع البابُ صامتاً (تبيين الحقائق والخرشي)
  # D-191: الاستخراجُ بمهلةٍ نظيفة من بقيّة الشوط (يقف بين القطع) لا بالقاطع (يقتل الخطَّ قبل أن يسجّل شيئاً):
  #   التقدّمُ يُقاس بعدد القطع المتبقّية قبلُ وبعدُ، فشوطٌ لم يُنجز قطعةً واحدةً تعثّرٌ (علامة `extract`)،
  #   وشوطٌ أنجز بعضَها يُستأنف بلا علامة، وصفرُ قطعٍ متبقّية هو الوسم. (الشوط 117: 16 دقيقةً صامتةً وصفرُ قطع.)
  left=$(left_seconds)
  if [ "$left" -lt 150 ]; then note "$store: لا وقتَ للاستخراج في هذا الشوط (${left}ث) — يُستأنف"; break; fi
  before_c=$(chunks_left)
  python -m fiqhlab_factory.extract "$pack" "$source_id" "$kitab" "$BOOK_CHUNK" ${scope:+--scope=$scope} "--deadline=$left" >>"$log" 2>&1 || note "⚠️ استخراج $store خرج برمز $?"
  after_c=$(chunks_left)
  if [ "${after_c:-1}" = "0" ]; then
    # D-180: يُوسم منجزاً آليّاً وإلا بقي «معلّقاً» فأعاده كلُّ شوطٍ (كان الوسمُ يدويّاً)
    python -m fiqhlab_factory.books mark-done "$store" >>"$log" 2>&1 || note "⚠️ تعذّر وسمُ $store منجزاً"
    rm -f store/raw/books.stall.json
    note "$store: أُدخل المخزن واستُخرج بابه كلُّه ($n_kitab مقطعاً من «$kitab» · $before_c قطعة في هذا الشوط)"
  elif [ "$after_c" != "?" ] && [ "$before_c" != "?" ] && [ "$after_c" -lt "$before_c" ]; then
    rm -f store/raw/books.stall.json
    note "$store: استُخرج $((before_c - after_c)) قطعة وبقي $after_c — يُستأنف في الشوط التالي"
    break
  else
    stall "extract"
    note "⛔ $store: لم تُنجَز قطعةٌ واحدة (بقي $after_c) — انظر أسطر ✗ أعلاه (علامةُ تعثّر)"
    break
  fi
done
note '==== انتهى خط الكتب'
