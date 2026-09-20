#!/usr/bin/env bash
# ☁️ تفويضُ عملِ النماذج من جلسةٍ لا تملك مفاتيح (O-10 · D-059 · D-065).
#
# **الجلسةُ السحابية لا تحتاج مفاتيحَ Gemini أصلاً.** المفاتيحُ سرٌّ في المستودع يقرؤه مسارُ
# `factory-daily.yml` وحده، وهذا السكربتُ يُشغّل منه **خطوةً واحدة** وينتظرها ويطبع حصيلتَها.
# فلا يُنقل سرٌّ إلى موضعٍ جديد، ولا يبقى عملُ النماذج معلّقاً على المالك.
#
# الاستعمال:
#   bash scripts/cloud_run.sh adjudicate      # تحكيمُ الطابور (D-048)
#   bash scripts/cloud_run.sh reextract       # إعادةُ استخراج المقتطفات التي لم تُلصق
#   bash scripts/cloud_run.sh books           # قراءةُ كتب المذاهب من الأرشيف (D-047)
#   bash scripts/cloud_run.sh audit           # التدقيقُ البصريّ الآليّ — بوّابةُ الشحن (MC.7)
#   bash scripts/cloud_run.sh corroborate|translate|extract|repair|values|all
#
# **ثلاثةُ طرقٍ للإشعال، تُجرَّب بالترتيب ولا يقف العملُ على واحدةٍ منها (D-065):**
#   ١. `gh workflow run` إن وُجد `gh` وكان مأذوناً.
#   ٢. نقطةُ REST بـ`GITHUB_TOKEN` مباشرةً (بلا `gh`).
#   ٣. ⚡ **زنادُ الدفع:** سطرٌ يُلحق بـ`ops/kick.txt` ويُدفع — وهو الذي يعمل في جلساتنا اليوم،
#      إذ رمزُ الجلسة **يدفع ولا يُطلق** (‏`403 Resource not accessible by integration`).
#
# ⛔ وكلُّ شوطٍ يُنفق من رصيد المالك (D-056/D-058): السقفُ ≤ 900 د/شهر، فلا يُطلق إلا لحاجةٍ
#    حقيقية، ولا يُكرَّر على الحال نفسها.
set -uo pipefail
cd "$(dirname "$0")/.."
REPO="${FIQHLAB_REPO:-mwqwf/FiqhLab}"
API="https://api.github.com/repos/$REPO"
STEP="${1:-all}"
case "$STEP" in
  all|extract|repair|reextract|values|adjudicate|books|audit|corroborate|translate) ;;
  *) echo "⛔ خطوةٌ غير معروفة: $STEP"; sed -n '/الاستعمال:/,/^#$/p' "$0"; exit 2 ;;
esac

TOKEN="${GH_TOKEN:-${GITHUB_TOKEN:-}}"
api() { curl -sS -m 60 -H "Authorization: Bearer $TOKEN" -H "Accept: application/vnd.github+json" "$@"; }

runs_head() { api "$API/actions/runs?per_page=1" | python3 -c 'import sys,json;print(json.load(sys.stdin)["workflow_runs"][0]["id"])' 2>/dev/null || echo 0; }
before=$(runs_head)

echo "→ تفويضُ الخطوة «$STEP» إلى factory-daily على $REPO"
fired=""
if command -v gh >/dev/null && gh workflow run factory-daily.yml --repo "$REPO" -f step="$STEP" 2>/dev/null; then
  fired="gh"
elif [ -n "$TOKEN" ] && [ "$(api -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' \
      "$API/actions/workflows/factory-daily.yml/dispatches" -d "{\"ref\":\"main\",\"inputs\":{\"step\":\"$STEP\"}}")" = "204" ]; then
  fired="rest"
else
  # ⚡ الزناد الذي لا يحتاج إلا حقَّ الدفع
  mkdir -p ops
  echo "$STEP  # $(date -u '+%Y-%m-%dT%H:%MZ')" >> ops/kick.txt
  git add -- ops/kick.txt && git commit -q -m "ops: زنادُ خطوة «$STEP»" -- ops/kick.txt || true
  for i in 1 2 4 8 16; do
    git push -q origin HEAD:main && { fired="kick"; break; }
    echo "  تعذّر الدفع — إعادةٌ بعد ${i}ث"; sleep "$i"
    git pull -q --rebase origin main || true
  done
fi
[ -n "$fired" ] || { echo "⛔ تعذّرت طرقُ الإشعال الثلاث — اكتب السببَ في docs/LOCAL_TASKS.md وتجاوز"; exit 1; }
echo "  أُشعل بـ«$fired»"

rid=""
for _ in $(seq 1 20); do
  sleep 8
  rid=$(runs_head)
  [ -n "$rid" ] && [ "$rid" != "$before" ] && break
done
[ -n "$rid" ] || { echo "⚠️ لم أتعرّف على الشوط — تابعه على صفحة الأشغال"; exit 0; }
echo "  الشوط: $rid — https://github.com/$REPO/actions/runs/$rid"

st=""
for _ in $(seq 1 60); do
  st=$(api "$API/actions/runs/$rid" | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d["status"],d.get("conclusion") or "-")' 2>/dev/null) || { sleep 25; continue; }
  case "$st" in completed*) echo "  الحصيلة: $st"; break;; esac
  sleep 30
done

# الشوطُ يودِع ويدفع بنفسه، فالنتيجةُ تُسحب لا تُنتظر
echo "→ سحبُ ما أودعه الشوط"
git pull --rebase --autostash origin main 2>&1 | tail -2
echo "$st" | grep -q success || { echo "⛔ الشوط لم ينجح — اقرأ سجلَّه على صفحة الشوط أعلاه"; exit 1; }
echo "✓ تمّت الخطوة «$STEP»"
