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

# ⛔⛔ **ولا يُعلَّق النشرُ على `gh`:** لا وجودَ له في حاويات الجلسات السحابية (قِيس)، وكان
# هذا السطرُ وحدَه يُعطّل MC.8 كلَّها في البيئة التي يُفترض أن تنشر منها. فيُجرَّب `gh` إن وُجد،
# وإلا فنقطةُ REST بـ`GITHUB_TOKEN` مباشرةً — وقد قِيس وصولُها (‏`/releases` يردّ 200، بخلاف
# `/actions/` المحجوب بالوسيط). والاصطلاحُ واحدٌ في الطريقين فلا يختلف اسمُ أصلٍ باختلاف الأداة.
API="https://api.github.com/repos/$REPO"
TOKEN="${GH_TOKEN:-${GITHUB_TOKEN:-}}"

# `FIQHLAB_PUBLISH_VIA=rest` يفرض الطريقَ بلا `gh` (للاختبار، ولبيئةٍ فيها `gh` بلا اعتماد)
if [ "${FIQHLAB_PUBLISH_VIA:-}" != rest ] && command -v gh >/dev/null 2>&1; then
  gh release view "$TAG" --repo "$REPO" >/dev/null 2>&1 ||
    gh release create "$TAG" --repo "$REPO" --title "حزم FiqhLab" \
       --notes "أحدثُ الحزم المتحقَّقة. يُحرَّك هذا الوسم مع كل نشرة."
  gh release upload "$TAG" --repo "$REPO" --clobber "$stage"/*
else
  [ -n "$TOKEN" ] || { echo "✗ لا gh ولا GITHUB_TOKEN — لا سبيلَ إلى النشر"; exit 1; }
  # ⛔ `--fail-with-body`: بدونه يخرج `curl` بصفرٍ على 401/422 فيصير `|| exit 1` حبراً على ورق
  #    (قِيس: رُدّ `already_exists` فطُبع «✓ نُشرت» ولم يُرفع شيء).
  api() { curl -sS --fail-with-body -m 300 -H "Authorization: Bearer $TOKEN" \
               -H "Accept: application/vnd.github+json" "$@"; }
  rel=$(api "$API/releases/tags/$TAG" 2>/dev/null | python3 -c 'import sys,json;print(json.load(sys.stdin).get("id",""))' 2>/dev/null || true)
  if [ -z "$rel" ]; then
    rel=$(api -X POST -H 'Content-Type: application/json' "$API/releases" \
          --data @- <<JSON | python3 -c 'import sys,json;print(json.load(sys.stdin).get("id",""))'
{"tag_name": "$TAG", "name": "حزم FiqhLab", "body": "أحدثُ الحزم المتحقَّقة. يُحرَّك هذا الوسم مع كل نشرة."}
JSON
)
    [ -n "$rel" ] || { echo "✗ تعذّر إنشاءُ الإصدار $TAG"; exit 1; }
  fi
  # ⛔ والجردُ بمئةٍ في الصفحة وبتصفّح: ما بعد الثلاثين كان لا يُحذف، فيصطدم الرفعُ بـ422
  #    وتبقى قطعةُ أمسٍ ببصمةٍ تخالف البيانَ الجديد — وهو عينُ ما يُفسد التحديثَ التفاضليّ.
  # ⛔ وبسقفٍ صلب: حلقةُ تصفّحٍ بلا حدٍّ تدور إلى الأبد إن ردّ الخادمُ صفحةً غيرَ فارغةٍ دائماً
  #    (كُشف بمحاكاةٍ: بلغت الصفحةَ 6094 قبل أن تُقطع). ومئةُ صفحةٍ = عشرةُ آلاف أصل، وما بعدها
  #    عطبٌ لا بيانات — ولا يُنشر على جردٍ مشكوكٍ فيه.
  page=1; assets=""
  while [ "$page" -le 100 ]; do
    got=$(api "$API/releases/$rel/assets?per_page=100&page=$page" \
          | python3 -c 'import sys,json;print(" ".join(str(a["id"])+":"+a["name"] for a in json.load(sys.stdin)))')
    [ -z "$got" ] && break
    assets="$assets $got"; page=$((page + 1))
  done
  [ "$page" -gt 100 ] && { echo "✗ جردُ الأصول لا ينتهي — لا يُنشر على جردٍ مشكوكٍ فيه"; exit 1; }
  for f in "$stage"/*; do
    name=$(basename "$f")
    for a in $assets; do
      [ "${a#*:}" = "$name" ] && api -X DELETE "$API/releases/assets/${a%%:*}" >/dev/null
    done
    api -X POST -H 'Content-Type: application/octet-stream' --data-binary @"$f" \
        "https://uploads.github.com/repos/$REPO/releases/$rel/assets?name=$name" >/dev/null \
      || { echo "✗ تعذّر رفعُ $name"; exit 1; }
    echo "  ↑ $name"
  done
fi
echo "✓ نُشرت $id v$ver"
