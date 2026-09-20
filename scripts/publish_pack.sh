#!/usr/bin/env bash
# نشرُ حزمةٍ متحقَّقة إلى مستضيف الحزم (D-046): إصداراتُ مستودعٍ عامٍّ للحزم وحدها.
#
# لماذا هكذا: مجانيٌّ بلا حدّ نقل، وبلا سرٍّ في التطبيق، وبلا خدمةٍ تُدار؛ وشبكةُ المالك
# ضعيفة فلا يُرفع إلا ما تغيّرت بصمتُه. والمستودعُ الأصليّ يبقى خاصّاً.
#
# ⛔ لا يُنشر إلا ما اجتاز بوّابة التدقيق: الحزمةُ لا تُبنى أصلاً قبلها (`pack.audit_gate`)،
# وحزمةُ التطوير (`dev: true`) مرفوضةٌ هنا صراحةً حتى لا تُشحن بالخطأ.
#
# الأصول مسطّحة في الإصدار بلا مجلّدات، فاسمُ الحزمة بادئة:
#   faraid-manifest.json · faraid-chunks-000 … — ويطابقها `Updater.BASE_URL` في التطبيق.
#
# تشغيل: scripts/publish_pack.sh <pack-dir> [--dry-run]
set -euo pipefail

REPO="${FIQHLAB_PACKS_REPO:-mwqwf/fiqhlab-packs}"
TAG="packs-latest"
dir="${1:?الاستعمال: publish_pack.sh <pack-dir> [--dry-run]}"
dry="${2:-}"
root="$(cd "$(dirname "$0")/.." && pwd)"
man="$dir/manifest.json"
[ -f "$man" ] || { echo "✗ لا بيان في $dir"; exit 1; }

id=$(python -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8'))['id'])" "$man")
ver=$(python -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8'))['version'])" "$man")
if python -c "import json,sys;sys.exit(0 if json.load(open(sys.argv[1],encoding='utf-8')).get('dev') else 1)" "$man"; then
  echo "✗ حزمةُ تطوير (dev) لا تُنشر — ابنِ حزمةً حقيقية بعد بوّابة التدقيق"; exit 1
fi

stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
# البيانُ يُعاد كتابةُ مسارات قطعه مسطّحةً؛ وبصماتُ القطع لا تتغيّر بتغيّر الاسم
python - "$man" "$stage/$id-manifest.json" <<'PY'
import json, sys
m = json.load(open(sys.argv[1], encoding="utf-8"))
for c in m.get("chunks", []):
    c["path"] = c["path"].replace("/", "-")
json.dump(m, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
PY
for f in "$dir"/chunks/*; do
  cp "$f" "$stage/$id-chunks-$(basename "$f")"
done

n=$(ls -1 "$stage" | wc -l)
echo "✓ جاهزٌ للنشر: $id v$ver — $n أصلاً إلى $REPO@$TAG"
if [ "$dry" = "--dry-run" ]; then ls -1 "$stage"; exit 0; fi

gh release view "$TAG" --repo "$REPO" >/dev/null 2>&1 ||
  gh release create "$TAG" --repo "$REPO" --title "حزم FiqhLab" \
     --notes "أحدثُ الحزم المتحقَّقة. يُحرَّك هذا الوسم مع كل نشرة."
gh release upload "$TAG" --repo "$REPO" --clobber "$stage"/*
echo "✓ نُشرت $id v$ver"
