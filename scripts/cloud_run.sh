#!/usr/bin/env bash
# ☁️ تفويضُ عملِ النماذج من جلسةٍ لا تملك مفاتيح (O-10 · D-059).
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
# ⛔ وكلُّ شوطٍ يُنفق من رصيد المالك (حصّتُه المجانية نفدت — D-056): السقفُ ≤ 900 د/شهر،
#    فلا تُطلقه إلا لحاجةٍ حقيقية، ولا تُكرّره على الحال نفسها.
set -uo pipefail
REPO="${FIQHLAB_REPO:-mwqwf/FiqhLab}"
STEP="${1:-all}"
case "$STEP" in
  all|extract|repair|reextract|values|adjudicate|books|audit|corroborate|translate) ;;
  *) echo "⛔ خطوةٌ غير معروفة: $STEP"; sed -n '/الاستعمال:/,/^#$/p' "$0"; exit 2 ;;
esac

command -v gh >/dev/null || { echo "⛔ لا gh في المسار"; exit 2; }
before=$(gh api "repos/$REPO/actions/runs?per_page=1" -q '.workflow_runs[0].id' 2>/dev/null || echo 0)

echo "→ تفويضُ الخطوة «$STEP» إلى factory-daily على $REPO"
gh workflow run factory-daily.yml --repo "$REPO" -f step="$STEP" || { echo "⛔ تعذّر الإطلاق"; exit 1; }

rid=""
for _ in $(seq 1 20); do
  sleep 8
  rid=$(gh api "repos/$REPO/actions/runs?per_page=1" -q '.workflow_runs[0].id' 2>/dev/null || echo "")
  [ -n "$rid" ] && [ "$rid" != "$before" ] && break
done
[ -n "$rid" ] || { echo "⚠️ لم أتعرّف على الشوط — تابعه بـ: gh run list --repo $REPO"; exit 0; }
echo "  الشوط: $rid — https://github.com/$REPO/actions/runs/$rid"

for _ in $(seq 1 60); do
  st=$(gh api "repos/$REPO/actions/runs/$rid" -q '[.status,(.conclusion//"-")]|@tsv' 2>/dev/null) || { sleep 25; continue; }
  case "$st" in completed*) echo "  الحصيلة: $st"; break;; esac
  sleep 30
done

# الشوطُ يودِع ويدفع بنفسه، فالنتيجةُ تُسحب لا تُنتظر
echo "→ سحبُ ما أودعه الشوط"
git pull --rebase --autostash origin main 2>&1 | tail -2
echo "$st" | grep -q success || { echo "⛔ الشوط لم ينجح — اقرأ سجلّه بـ: gh run view $rid --log-failed --repo $REPO"; exit 1; }
echo "✓ تمّت الخطوة «$STEP»"
