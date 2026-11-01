#!/usr/bin/env bash
# ☁️ تفويضُ عملِ النماذج من جلسةٍ لا تملك مفاتيح (O-10 · D-059 · D-065).
#
# **الجلسةُ السحابية لا تحتاج نقلَ الأسرار.** يقرأ `factory-daily.yml` أسرارَ المستودع، وهذا
# السكربتُ يُشغّل منه **خطوةً واحدة** وينتظرها ويطبع حصيلتَها. مفاتيح Gemini تكفي للخطوات
# القديمة، وأما `adjudicate` و`audit` فيحتاجان `GROQ_API_KEY` المستقل (O-12 · D-091/D-092)؛
# فلا يُطلقا لمجرد وجود سر Gemini.
# فلا يُنقل سرٌّ إلى موضعٍ جديد، ولا يبقى عملُ النماذج معلّقاً على المالك.
#
# الاستعمال:
#   bash scripts/cloud_run.sh adjudicate      # تحكيمُ الطابور (D-048)
#   bash scripts/cloud_run.sh reextract       # إعادةُ استخراج المقتطفات التي لم تُلصق
#   bash scripts/cloud_run.sh books           # قراءةُ كتب المذاهب من الأرشيف (D-047)
#   bash scripts/cloud_run.sh audit           # التدقيقُ البصريّ الآليّ — بوّابةُ الشحن (MC.7)
#   bash scripts/cloud_run.sh sabab           # تحقّقُ أسباب الخلاف المحصودة حتميّاً (D-094)
#   bash scripts/cloud_run.sh edges           # تحقّقُ حوافّ القاعدة والأصل والاستثناء المحصودة (M3.12)
#   bash scripts/cloud_run.sh critical        # المسارُ الحرج مركّباً: تحكيمٌ (GitHub Models) ← … ← جلبُ أوراق التدقيق (D-108)
#   bash scripts/cloud_run.sh verify-family   # تحقّقُ عائلةٍ أخرى لسقف العائلة (D-289) ⇐ فرعُ claude/family-verified لا main
#   bash scripts/cloud_run.sh corroborate|translate|extract|repair|values|all
#
# **ثلاثةُ طرقٍ للإشعال، تُجرَّب بالترتيب ولا يقف العملُ على واحدةٍ منها (D-065):**
#   ١. `gh workflow run` إن وُجد `gh` وكان مأذوناً.
#   ٢. نقطةُ REST بـ`GITHUB_TOKEN` مباشرةً (بلا `gh`).
#   ٣. ⚡ **زنادُ الدفع:** سطرٌ يُلحق بـ`ops/kick.txt` ويُدفع، إذ رمزُ الجلسة **يدفع ولا يُطلق**
#      (‏`403 Resource not accessible by integration`). ⛔ مُعطَّلٌ بأمر المالك منذ 2026-09-20:
#      يتحقّق السكربتُ من سطر `paths` على main ويخرج بـ3 بلا دفعٍ ما دام مُعلَّقاً.
#
# ⛔ وكلُّ شوطٍ يُنفق من رصيد المالك (D-056/D-058): السقفُ ≤ 900 د/شهر، فلا يُطلق إلا لحاجةٍ
#    حقيقية، ولا يُكرَّر على الحال نفسها.
set -uo pipefail
cd "$(dirname "$0")/.."
REPO="${FIQHLAB_REPO:-mwqwf/FiqhLab}"
API="https://api.github.com/repos/$REPO"
STEP="${1:-all}"
case "$STEP" in
  all|critical|verify-family|extract|repair|reextract|values|adjudicate|books|audit|corroborate|sabab|edges|translate|pack) ;;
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
  # ⛔⛔ **ولا يُدفع إلا سطرُ الزناد وحدَه.** كان `git push HEAD:main` من فرعِ عملٍ متقدّمٍ
  #    بعشراتِ الإيداعات **ينشرها كلَّها في مصدر الحقيقة** — فيصير أمرُ تشغيلٍ نشراً كاملاً
  #    بلا قصد. فيُبنى الإيداعُ **على رأس `origin/main` نفسِه** ويُدفع وحدَه، وشجرةُ العمل لا تُمسّ.
  git fetch -q origin main || { echo "⛔ تعذّر جلبُ main"; exit 1; }
  # ⛔ الزنادُ معطّلٌ بأمر المالك (2026-09-20) ما دام سطرُ `paths` في factory-daily مُعلَّقاً:
  #    الدفعُ حينئذٍ إيداعٌ بلا أثرٍ في main ثمّ انتظارُ دقائق بلا شوط. فيُتحقَّق قبل أيّ دفع.
  if ! git show origin/main:.github/workflows/factory-daily.yml 2>/dev/null \
       | grep -qE "^[[:space:]]*paths:.*ops/kick\.txt"; then
    echo "⛔ زنادُ ops/kick.txt معطّلٌ في factory-daily.yml على main — لم يُدفع شيء."
    echo "   اكتب الحاجةَ بنداً في docs/LOCAL_TASKS.md (O-xx) وامضِ إلى البند التالي."
    exit 3
  fi
  tmp=$(mktemp -d) || exit 1
  trap 'rm -rf "$tmp"' EXIT
  git worktree add -q --detach "$tmp" origin/main || { echo "⛔ تعذّرت شجرةُ العمل المؤقّتة"; exit 1; }
  (
    cd "$tmp"
    mkdir -p ops
    printf '%s  # %s\n' "$STEP" "$(date -u '+%Y-%m-%dT%H:%MZ')" >> ops/kick.txt
    git add -- ops/kick.txt
    git -c user.name='FiqhLab Session' -c user.email='199390446+mwqwf@users.noreply.github.com' \
        commit -q -m "ops: زنادُ خطوة «$STEP»" -- ops/kick.txt
    for i in 1 2 4 8 16; do
      git push -q origin HEAD:main && exit 0
      echo "  تعذّر الدفع — إعادةٌ بعد ${i}ث"; sleep "$i"
      git fetch -q origin main && git rebase -q origin/main || true
    done
    exit 1
  ) && fired="kick"
  git worktree remove -f "$tmp" 2>/dev/null || true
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

# الشوطُ يودِع ويدفع بنفسه، فالنتيجةُ تُجلب لا تُنتظر.
# ⛔ **ولا `rebase` على شجرة العمل:** كتابةُ تاريخِ فرعِ جلسةٍ من سكربتِ تشغيلٍ أثرٌ لا رجعةَ فيه
#    ولم يطلبه أحد (وقاعدةُ المشروع: عند التعذّر `merge --no-edit` لا `rebase`). فيُجلب ويُقال.
echo "→ جلبُ ما أودعه الشوط"
git fetch -q origin main && echo "  origin/main الآن: $(git log --oneline -1 origin/main)"
git merge-base --is-ancestor origin/main HEAD 2>/dev/null \
  || echo "  ⚠️ فيه جديدٌ ليس عندك — ادمجه حين تشاء: git merge --no-edit origin/main" 
if [ "$STEP" = verify-family ]; then
  # D-289: النتيجةُ في فرعٍ لا في main — تُجلب وتُفحص ثم تدمجها الجلسة (نسقُ claude/leaves-fetched)
  if git fetch -q origin claude/family-verified 2>/dev/null; then
    echo "  النتيجة: origin/claude/family-verified — $(git log --oneline -1 origin/claude/family-verified)"
  else
    echo "  لا فرعَ claude/family-verified — لم يتغيّر شيء أو لم يُدفع"
  fi
fi
echo "$st" | grep -q success || { echo "⛔ الشوط لم ينجح — اقرأ سجلَّه على صفحة الشوط أعلاه"; exit 1; }
echo "✓ تمّت الخطوة «$STEP»"
