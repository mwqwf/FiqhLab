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

# قارئُ books.json يُخرج سطراً لكل كتابٍ غير منجَز: store<TAB>archive<TAB>from<TAB>to<TAB>layout<TAB>source_id
mapfile -t books < <(python - <<'PY'
import json
for b in json.load(open("books.json", encoding="utf-8"))["books"]:
    if b.get("done"):
        continue
    print("\t".join([b["store"], b["archive"], str(b["leaves"][0]), str(b["leaves"][1]),
                     b.get("layout", "margin"), b["source_id"]]))
PY
)

for line in "${books[@]}"; do
  IFS=$'\t' read -r store archive a z layout source_id <<<"$line"
  ocr="store/raw/${store}_ocr.jsonl"
  want=$((z - a + 1))
  note "بدء $store: الأوراق $a–$z من $archive"
  if [ "$layout" = "top-bottom" ]; then export OCR_LAYOUT=top-bottom; else unset OCR_LAYOUT; fi
  python -m fiqhlab_factory.ocr_gemini "$archive" "$a" "$z" "$ocr" >>"$log" 2>&1 || true
  done_n=0
  [ -f "$ocr" ] && done_n=$(wc -l <"$ocr")
  note "$store: قُرئ $done_n من $want ورقة"
  if [ "$done_n" -lt "$want" ]; then
    note "$store: لم يكتمل (حصة) — يُستأنف غداً، ولا يُدخل المخزن ناقصاً"
    break
  fi
  python -m fiqhlab_factory.ingest "$store" "$ocr" >>"$log" 2>&1 || { note "⚠️ تعذّر إدخال $store"; break; }
  python -m fiqhlab_factory.extract faraid "$source_id" 'كتاب الفرائض' >>"$log" 2>&1 || note "⚠️ استخراج $store لم يكتمل"
  note "$store: أُدخل المخزن واستُخرج بابه"
done
note '==== انتهى خط الكتب'
