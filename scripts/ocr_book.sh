#!/usr/bin/env bash
# OCR كتاب كامل بعمّال متوازين، كل عامل يُعاد تشغيله حتى يتم مداه (الاستئناف في ocr_gemini). D-020.
# الاستعمال: scripts/ocr_book.sh <archive_id> <prefix> <last_leaf> [workers]
set -u
cd "$(dirname "$0")/../factory"
id=$1; prefix=$2; last=$3; n=${4:-4}
step=$(( (last + n) / n ))
export PYTHONIOENCODING=utf-8
for ((a=0; a<=last; a+=step)); do
  b=$(( a + step - 1 )); (( b > last )) && b=$last
  (
    until python -m fiqhlab_factory.ocr_gemini "$id" $a $b "store/raw/${prefix}_$a.jsonl" "$HOME/.claude/skills/video-factory/keys.txt" >> "store/raw/ocr_$a.log" 2>&1; do
      sleep 30
    done
  ) &
done
wait
echo "✓ ${prefix}: $(cat store/raw/${prefix}_*.jsonl | wc -l) ورقة"
