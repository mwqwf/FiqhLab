#!/usr/bin/env bash
# ⛔ بوّابةُ إنفاق Actions — الحكمُ آليٌّ، والإذنُ يبقى للمالك (D-053 · D-055).
#
# لماذا هذا السكربت: لم يكن الوكيلُ يستطيع قراءة الفوترة (‏`gh` بلا صلاحية `user`)، فبقي
# فتحُ البوّابة معلّقاً على نظرٍ بشريّ. وهذا السكربت ينقل **الحكم** إلى قاعدةٍ محسوبة،
# فلا يبقى على المالك إلا تمريرُ الصلاحية مرّةً واحدة.
#
# القاعدة التي يطبّقها — وهي كافيةٌ وحدها لمنع أيّ فوترة:
#   إن كان **الباقي من الحصّة المجانية ≥ الميزانيةُ المخطَّطة لكل مسارات FiqhLab**،
#   فـFiqhLab **لا يستطيع** أن يتجاوز الحصّة، فلا يُفوتَر شيءٌ **مهما كان حدُّ الإنفاق**.
#   وإن نقص الباقي عن ذلك، تبقى البوّابةُ مغلقةً ويُنتظر تجدّدُ الشهر.
#
# ⚠️ الحالُ المقيس 2026-09-20 (D-056): هذا الحسابُ **تجاوز الحصّة المجانية ويدفع فعلاً**
#    («الإجراءات» 10.08$ من ميزانية 20$)، فهذا السكربت سيرفض الفتحَ ما دام ذلك قائماً.
#    ويصير نافعاً حين يتجدّد الشهرُ أو يُخفَّض استهلاكُ المستودعات الخاصّة الأخرى.
#
# الاستعمال:
#   bash scripts/actions_budget_check.sh            # يفحص ويحكم ولا يغيّر شيئاً
#   bash scripts/actions_budget_check.sh --apply    # يفتح البوّابة إن اجتاز الشرط وحده
set -uo pipefail

REPO="${FIQHLAB_REPO:-mwqwf/FiqhLab}"
OWNER="${REPO%%/*}"
NEED=900          # الميزانيةُ الشهرية المخطَّطة (CLOUD_FIRST §٤)؛ تُرفع فقط إن رُفعت السقوف
VAR=FIQHLAB_ACTIONS_BUDGET
apply=0; [ "${1:-}" = "--apply" ] && apply=1

command -v gh >/dev/null || { echo "⛔ لا gh في المسار"; exit 2; }

scopes=$(curl -sI -H "Authorization: Bearer $(gh auth token 2>/dev/null)" \
           https://api.github.com/user 2>/dev/null | tr -d '\r' | sed -n 's/^[Xx]-[Oo][Aa]uth-[Ss]copes: //p')
echo "صلاحيات الرمز: ${scopes:-（غير معروفة）}"

if ! printf '%s' "$scopes" | grep -qw user; then
  cat <<'MSG'

⛔ الرمزُ الحاليّ لا يملك صلاحية `user`، وبها وحدها تُقرأ الفوترة.
   شغّل هذا مرّةً واحدة (يفتح المتصفّح ويطلب رمزاً من ثمانية أحرف)، ثم أعد تشغيل هذا السكربت:

     gh auth refresh -h github.com -s user

   (في Windows PowerShell لا تُوصَل الأوامر بـ&& فهي خطأُ تحليل؛ نفّذ كلَّ أمرٍ وحده.)

   ولن يُفتح شيءٌ قبل ذلك. (وإن لم ترغب: افتح github.com/settings/billing وانظر بنفسك،
   فإن بقي ≥ 900 دقيقة فشغّل الأمر المطبوع في آخر هذا الملف.)
MSG
  exit 3
fi

json=$(gh api "users/$OWNER/settings/billing/actions" 2>/dev/null) || {
  echo "⛔ تعذّرت قراءة الفوترة رغم الصلاحية — البوّابةُ تبقى مغلقة."; exit 3; }

used=$(printf '%s' "$json" | python -c "import json,sys;d=json.load(sys.stdin);print(d.get('total_minutes_used',0))")
inc=$(printf '%s' "$json"  | python -c "import json,sys;d=json.load(sys.stdin);print(d.get('included_minutes',0))")
paid=$(printf '%s' "$json" | python -c "import json,sys;d=json.load(sys.stdin);print(d.get('total_paid_minutes_used',0))")
left=$(( inc - used ))

echo "الحصّة المضمَّنة: $inc د · المستهلَك: $used د · **الباقي: $left د** · مدفوعٌ حتى الآن: $paid د"
echo "ميزانيةُ FiqhLab المخطَّطة: $NEED د/شهر"

if [ "$paid" -gt 0 ]; then
  echo "⚠️ هذا الحساب صرف دقائقَ مدفوعةً هذا الشهر ($paid د) — البوّابةُ تبقى مغلقة،"
  echo "   ولا تُفتح إلا بقرارٍ ماليٍّ صريحٍ منك بنصّه."
  exit 1
fi

if [ "$left" -ge "$NEED" ]; then
  echo "✓ الباقي يغطّي الميزانية كلَّها ⇒ لا يمكن لـFiqhLab أن يتجاوز الحصّة، فلا فوترة."
  if [ "$apply" = 1 ]; then
    gh variable set "$VAR" --body ok --repo "$REPO" && echo "✓ فُتحت البوّابة: $VAR=ok"
  else
    echo "  للفتح:  bash scripts/actions_budget_check.sh --apply"
    echo "  أو:     gh variable set $VAR --body ok --repo $REPO"
  fi
  exit 0
fi

echo "⛔ الباقي ($left د) دون الميزانية ($NEED د) — البوّابةُ تبقى مغلقة حتى يتجدّد الشهر."
echo "   وفي الأثناء يبقى كلُّ عملٍ حتميٍّ ممكناً، و`bash scripts/factory_daily.sh` يُشغَّل بيدك."
if gh variable list --repo "$REPO" 2>/dev/null | grep -q "$VAR"; then
  echo "   ⚠️ والبوّابةُ مفتوحةٌ الآن! أغلقها:  gh variable delete $VAR --repo $REPO"
fi
exit 1
