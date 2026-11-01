#!/usr/bin/env bash
# ☁️ خطُّ المصنع اليوميّ — نسخةُ السحابة (MC.2 · D-049).
# منقولٌ حرفَ ترتيبٍ عن `resume_extract.ps1` الويندوزيّ، ويعمل على ubuntu-latest وفي أي جلسة.
# كلُّ خطوةٍ تتخطّى ما أُنجز، فإعادةُ التشغيل آمنة. ونفادُ الحصّة ليس فشلاً: يُكتب ما تمّ ويُستأنف غداً.
#
# الترتيب (لا يُغيَّر): استخراج ← إصلاح ← إعادةُ استخراج ← نصوصُ القيم ← تحكيم ← كتبُ المذاهب
#                    ← تدقيقٌ بصريّ ← تعاضد ← ترجمة ← قفلُ المعرّفات ← فحص.  (التعاضدُ قبل القفل — D-037)
set -uo pipefail
cd "$(dirname "$0")/.."
root="$PWD"
export PYTHONIOENCODING=utf-8 LANG="${LANG:-C.UTF-8}" LC_ALL="${LC_ALL:-C.UTF-8}"
log="$root/factory/store/raw/pipeline.log"
mkdir -p "$(dirname "$log")"

# ⛔⛔ **أثرُ الشوط يُودَع في المستودع، لا في ملفٍّ مستثنىً ولا في أثرٍ محجوب.**
# `factory/store/.gitignore` يستثني `raw/*.log`، وأثرُ الشوط يُرفع إلى مضيفٍ لا تبلغه الجلساتُ
# السحابية، وسجلُّ الوظيفة يُقرأ بصعوبة. فثلاثةُ طرقٍ كلُّها لا تُبلغ من يراقب. وهذا رابعٌ يبلغ:
# خلاصةٌ قصيرةٌ في `ops/out/` تُودَع مع بقيّة الناتج، فيقرؤها من يسحب المستودع بلا أذونات.
summary="$root/ops/out/last_run.md"
mkdir -p "$(dirname "$summary")"
: > "$summary"
say() { printf '%s\n' "$*" >> "$summary"; }
note() { echo "$(date -u '+%Y-%m-%d %H:%M') $*" | tee -a "$log"; say "- $*"; }
# لا يوقف الخطَّ فشلُ خطوة: السبب يُكتب ويُمضى إلى التالية (أمر «لا تتوقّف أبداً»)
# ⛔⛔ **وحصيلةُ كلّ خطوةٍ تُطبع على الشاشة لا في الملفّ وحدَه:** `factory/store/.gitignore`
# يستثني `raw/*.log`، وأثرُ الشوط يُرفع إلى مضيفٍ **محجوبٍ عن الجلسات السحابية** — فكان
# الشوطُ يخرج `success` ولا سبيل إلى معرفة ما فعل. (‏شوطُ تحكيمٍ «ناجح» لم يحسم بنداً واحداً،
# وعلّتُه سطرٌ واحدٌ في الملفّ لم يكن يبلغني.) فيُطبع آخرُ ما قالته الخطوةُ في سجلّ الوظيفة.
run() {
  note "→ $*"
  # ⛔⛔ **يُكتب تباعاً لا يُحبس.** كان `out=$( … )` يحبس الناتجَ حتى يخرج الأمر، فإذا قُطع
  # الشوطُ عند سقف المشغّل (وقد وقع) لم يُكتب شيءٌ أصلاً — فيُرفع الأثرُ فارغاً، وهو نقيضُ
  # الغرض. و`tee` تكتب في السجلّ **وفي الشاشة** لحظةً بلحظة، فما قُطع يبقى منه ما مضى.
  local rc
  ( cd "$root/factory" && "$@" 2>&1 ) | tee -a "$log" | tee "$root/ops/out/.step" | sed 's/^/   | /'
  rc=${PIPESTATUS[0]}
  LAST_RC=$rc   # تقرؤه السلسلةُ: خطوةٌ سقطت لا تُعاد شوطاً بعد شوط (الإصلاحُ أعاد سقوطه ثلاثَ مرّات 2026-10-25)
  # آخرُ ثمانيةِ أسطرٍ من الخطوة في الخلاصة المودَعة — وفيها سطرُ المعايرة وحصيلةُ التدقيق
  say '```'; tail -n 8 "$root/ops/out/.step" >> "$summary" 2>/dev/null; say '```'
  [ "$rc" -eq 0 ] || note "⚠️ فشلت ($rc): $*"
}

# ☁️ خطوةٌ واحدة بدل الخطّ كلِّه: `FIQHLAB_STEP=adjudicate bash scripts/factory_daily.sh`
# تستعملها **الجلسةُ السحابية** التي لا تملك مفاتيح: تُفوّض العملَ إلى مسار Actions الذي يملكها
# (‏`gh workflow run factory-daily.yml -f step=adjudicate`). والقيمةُ الافتراضية `all`.
STEP="${FIQHLAB_STEP:-all}"
case "$STEP" in
  all|critical|verify-family|extract|repair|reextract|values|adjudicate|books|audit|corroborate|sabab|edges|translate|pack) ;;
  *) echo "⛔ خطوةٌ غير معروفة: $STEP"; exit 2 ;;
esac
want() { [ "$STEP" = all ] || [ "$STEP" = "$1" ]; }

say "# خلاصةُ شوط $(date -u '+%Y-%m-%d %H:%M')Z — الخطوة: $STEP"
say ""
note "==== بدء خط الإنتاج السحابيّ (الخطوة: $STEP)"
# `FIQHLAB_KEYS` يُقبل **مساراً أو قيمةً** (D-062)، فيُفحص الوجهان قبل الإنذار
[ -s "${FIQHLAB_KEYS:-/nonexistent}" ] || [ -n "${FIQHLAB_KEYS:-}" ] \
  || note '⚠️ لا مفاتيح نماذج (FIQHLAB_KEYS) — تجري الخطواتُ الحتميّة وحدها'

# ⚡ (D-108) **المسارُ الحرج مركّباً في شوطٍ واحد** — `FIQHLAB_STEP=critical`:
#    تحكيمٌ (GitHub Models بـ`GITHUB_TOKEN`) ← إعادةُ فهرسة الثقة ← تعاضد ← تحقّقُ أسباب الخلاف
#    ← تحقّقُ الحوافّ ← قفلُ المعرّفات ← جلبُ كلّ أوراق التدقيق إلى `qa/audits/leaves/`.
#    والإيداعُ والدفعُ في خطوة المسار التالية كما في الخطّ اليوميّ. ⛔ لا يُشغَّل بـ`all` (ليس جزءاً
#    من الخطّ اليوميّ)، ولا يُدقّق هنا: المدقّقُ وكلاءُ الجلسة عبر المزوّد الملفّيّ بعد جلب الأوراق.
#    ⏱️ والمهلُ داخليّةٌ دون سقف الوظيفة (25 د): التحكيمُ يقف عند `FIQHLAB_ADJ_DEADLINE` (780ث)
#    بنقطة حفظٍ نظيفة، وجلبُ الأوراق عند `FIQHLAB_LEAVES_DEADLINE` (300ث).
# D-177: الحزمةُ متغيّرٌ في الخطّ كلّه (الافتراضيُّ الفرائض حرفاً كما كان)؛ ومصادرُ التعاضد والسبب والحوافّ
#   بمعرّفاتها في المخزن (شرطتان) أو في أسماء الملفّات (شرطة سفلية) — الافتراضيُّ المصدران الأصليّان
PACK="${FIQHLAB_PACK:-faraid}"
SRC_SLUGS="${FIQHLAB_SOURCES:-bidayat-al-mujtahid al-mughni}"
SRC_UNDERS=$(printf '%s' "$SRC_SLUGS" | tr '-' '_')
# (D-289) **تحقّقُ عائلةٍ أخرى لسقف العائلة** — `FIQHLAB_STEP=verify-family`: الأقوالُ المقبولةُ التي يحبسها سقفُ D-266
#    عند R1 (كاتبُها وحكّامُها Claude) تُعرض بورقةٍ عمياء بمزوّراتها على Gemini 3.6/3.1 واحتياطِه Gemma (لا نماذجُ D-096)،
#    ولا يُطبَّق حكمٌ إلا بعد اجتياز المعايرة؛ ثم إعادةُ الرتب، وترقيةُ جسر الخلاف، والقفل. ⛔ لا يُشغَّل بـ`all`،
#    ولا فحصَ ولا بناءَ هنا: النتيجةُ تُدفع إلى فرع `claude/family-verified` (خطوةُ الإيداع في المسار) لا إلى main،
#    فتدمجها جلسةٌ بعد الفحص والتعداد والحزمة (نسقُ `fetch-leaves` ⇐ `claude/leaves-fetched`).
if [ "$STEP" = verify-family ]; then
  note '(D-289) تحقّقُ عائلةٍ أخرى لسقف العائلة'
  run python -m fiqhlab_factory.family_verify "$PACK" --deadline "${FIQHLAB_FAMILY_DEADLINE:-1800}"
  run python -m fiqhlab_factory.trust --reindex
  if [ "$PACK" = faraid ]; then run python -m fiqhlab_factory.faraid_khilaf relink; fi
  run python -m fiqhlab_factory.claims --lock
  rm -f "$root/ops/out/.step"
  note '==== انتهى تحقّقُ العائلة — الإيداعُ إلى فرع claude/family-verified في خطوة المسار التالية'
  exit 0
fi
if [ "$STEP" = critical ]; then
  note '(⚡) المسارُ الحرج مركّباً (D-108)'
  before_q=$(cd "$root/factory" && python -m fiqhlab_factory.adjudicate pending "$PACK" 2>/dev/null || echo 0)
  run python -m fiqhlab_factory.adjudicate "$PACK" --deadline "${FIQHLAB_ADJ_DEADLINE:-2100}"
  run python -m fiqhlab_factory.trust --reindex
  run python -m fiqhlab_factory.corroborate "$PACK" $SRC_UNDERS
  run python -m fiqhlab_factory.sabab verify "$PACK" --limit 40
  run python -m fiqhlab_factory.edges_harvest verify "$PACK" --limit 40
  run python -m fiqhlab_factory.claims --lock
  command -v convert >/dev/null || command -v magick >/dev/null \
    || note '⚠️ لا ImageMagick على المشغّل — تُحفظ الأوراقُ خاماً بلا إعادة ضغط'
  run python -m fiqhlab_factory.audit_visual fetch-leaves "$PACK" --workers 4 --timeout 60 \
      --deadline "${FIQHLAB_LEAVES_DEADLINE:-300}"
  run python -m fiqhlab_factory.audit_visual leaves "$PACK"
  rm -f "$root/ops/out/.step"
  # D-190: المسارُ الحرج حلقةٌ في السلسلة: ما بقي في طابور الحزمة بندٌ مختلفٌ عليه أُطلق شوطُ `critical` تالٍ
  #   (التحكيمُ يقف عند مهلته بنقطة حفظ)، وإلا وقفت السلسلة هنا وسُمّي ذلك في الخلاصة.
  chain_env="$root/factory/store/raw/chain.env"; rm -f "$chain_env"
  left=$(cd "$root/factory" && python -m fiqhlab_factory.adjudicate pending "$PACK" 2>/dev/null || echo 0)
  # D-197: شوطٌ لم يُنقص الطابورَ بندًا (حَكَمٌ معطوبٌ أو حصّةٌ نافدة) لا يُطلق تالياً — دارت السلسلةُ كلَّ 3 دقائق بلا حكم
  if [ "${left:-0}" -gt 0 ] 2>/dev/null && [ "${left:-0}" -ge "${before_q:-0}" ] 2>/dev/null; then
    note "⛔ التحكيمُ لم يحسم بندًا في هذا الشوط (الطابور $before_q ⇐ $left) — تقف سلسلةُ التحكيم؛ انظر سطرَ «لا تحكيمَ اليوم» أعلاه"
  elif [ "${left:-0}" -gt 0 ] 2>/dev/null; then
    printf 'step=critical\npack=%s\n' "$PACK" > "$chain_env"; note "الشوطُ التالي في السلسلة: critical ($PACK · بقي $left بنداً في الطابور)"
  else
    note "طابورُ $PACK صافٍ — تقف السلسلةُ بعد المسار الحرج"
  fi
  note '==== انتهى المسارُ الحرج — الإيداعُ والدفعُ في خطوة المسار التالية'
  exit 0
fi

# (1) استخراجُ الباب على أربعة أشطارٍ متوازية (تتخطّى القطعَ المنجزة)
#     الافتراضيُّ ما كان الخطُّ عليه حرفاً: المغني > كتاب الفرائض في حزمة faraid. ولبابٍ آخر (M9):
#     FIQHLAB_STEP=extract FIQHLAB_PACK=salah FIQHLAB_SOURCE=src:bidayat-al-mujtahid \
#       FIQHLAB_KITAB='كتاب الصلاة' FIQHLAB_SCOPE=salaha FIQHLAB_LEAVES=74-163 bash scripts/factory_daily.sh
#     (والأوامرُ المقيسةُ كلُّها: `python -m fiqhlab_factory.books plan m9` — docs/M9_SOURCES_PREP.md)
#     ⛔ والخطواتُ التالية (repair · adjudicate · audit · ready · pack) تبقى على faraid: بابٌ جديدٌ
#     يُستخرج هنا ثم تُفتح له خطواتُه بقرارٍ حين تصير له حزمةٌ في `plugins/` — لا قبل ذلك.
if want extract; then
X_PACK="$PACK"
X_SOURCE="${FIQHLAB_SOURCE:-src:al-mughni}"
X_KITAB="${FIQHLAB_KITAB:-كتاب الفرائض}"
# حجمُ القطعة صفحتان افتراضاً (كان 4): قطعةٌ أصغر تُكتب أسرع فلا يضيع عملُها إن قطع السقفُ الشوط (2026-10-24)
X_CHUNK="${FIQHLAB_CHUNK:-2}"
x_flags=("$X_CHUNK")
[ -n "${FIQHLAB_SCOPE:-}" ] && x_flags+=("--scope=$FIQHLAB_SCOPE")
[ -n "${FIQHLAB_LEAVES:-}" ] && x_flags+=("--leaves=$FIQHLAB_LEAVES")
# D-178: مهلةُ الاستخراج 16 دقيقة (960ث) دون سقف الوظيفة (25 د): لا تبدأ قطعةٌ لا تتّسع، فيُختم الشوطُ نظيفاً
#   ويبقى للإيداع والدفع والسلسلة ما يكفي. (كانت الأشواطُ 20–24 تُقطع عند السقف وتضيع القطعةُ الجارية.)
# D-195: المهلُ بنسبة السقف الجديد (55 د): الاستخراج 38 د، والقاطع 42 د، والكتب 40 د، والإصلاح والتحكيم 35 د
x_flags+=("--deadline=${FIQHLAB_X_DEADLINE:-2280}")
x_slug=$(printf '%s' "${X_SOURCE#src:}" | tr -c 'a-z0-9\n' '_')
# ⛔ كانت الأشطارُ شطراً واحداً (قِيس 2026-10-24): حدُّ Gemma حدُّ المشروع (~15 نداءً/دقيقة).
# D-206: لكنّ القياسَ (2026-10-27، `llm_usage.jsonl`) أن النداءَ صغيرٌ (~500 رمز دخلاً و~300 خرجاً) ويستغرق
#   40–276ث، فالنجاحُ ~1/دقيقة بشطرٍ واحد: الإيقاعُ تحكمه **مدّةُ الردّ لا الحدّ**، فكان الشوطُ قطعةً واحدة (الزكاة).
#   ثلاثةُ أشطارٍ ≈ 3 نداءات/دقيقة، دون الحدّ بخمسة أضعاف؛ وما جاء 429 تمهّل له `llm.Client` كما كان.
N_SHARDS="${FIQHLAB_SHARDS:-3}"
note "(1) استخراج $X_SOURCE > $X_KITAB (حزمة $X_PACK) على $N_SHARDS شطر"
# D-178: ملفُّ السلسلة يُكتب **قبل** الاستخراج أيضاً (الكتابُ الحاليُّ ما بقيت له قطع): شوطٌ قطعه سقفُ المشغّل
#   في منتصف قطعةٍ كان لا يصل إلى كتابة الملفّ فتموت السلسلةُ صامتةً (وقع 2026-10-25 في الشوط 55).
#   ويُكتب ثانيةً بعد الاستخراج بالقيمة الطازجة.
chain_env="$root/factory/store/raw/chain.env"
( cd "$root/factory" && python -m fiqhlab_factory.books next "$X_PACK" "${FIQHLAB_SCOPE:-}" "$X_CHUNK" ) > "$chain_env" 2>/dev/null || : > "$chain_env"
[ -s "$chain_env" ] || rm -f "$chain_env"
# ⏱️ قاطعٌ صلبٌ (19 د) دون سقف الوظيفة (25 د): المهلةُ النظيفة (`--deadline`) تقدّر بأطول قطعةٍ مضت، وقطعةٌ
#   شاذّةٌ (جولاتُ 429) تتجاوزها فيقتل المشغّلُ الشوطَ كلَّه بلا إيداعٍ ولا سلسلة. `timeout` يقطع الاستخراجَ وحده
#   ويبقى ما كُتب، ثمّ يمضي الخطُّ إلى الإصلاح والسلسلة والإيداع.
# (الشوط 66 بلغ السقفَ بقاطع 1320ث: التجهيزُ والإصلاحُ والقفلُ والإيداعُ تحتاج ~5 دقائق بعده) 
X_HARD="${FIQHLAB_X_HARD:-2520}"
pids=()
for i in $(seq 0 $((N_SHARDS - 1))); do
  ( cd "$root/factory" && EXTRACT_SHARD="$i/$N_SHARDS" timeout --signal=INT --kill-after=20 "$X_HARD" \
      python -m fiqhlab_factory.extract "$X_PACK" "$X_SOURCE" "$X_KITAB" \
      "${x_flags[@]}" >"$root/factory/store/raw/ext_m$i.log" 2>&1 ) &
  pids+=($!)
done
for p in "${pids[@]}"; do wait "$p" || true; done
parts=$(ls "$root"/claims/"$X_PACK"/"$x_slug".* 2>/dev/null | wc -l)
note "انتهى الاستخراج — قطع $X_SOURCE في $X_PACK: $parts"
# (1أ) ما نقص من نصوص المتغيّرات (الاسمُ والقيم — INV-11) يُلحَق في الشوط نفسه، فلا يبقى الفحصُ أحمرَ
#      حتى شوطٍ يدويّ (وقع 2026-10-25: ثمانيةُ متغيّراتٍ بلا اسم منعت القفلَ في شوطَي السلسلة 25 و26)
run python -m fiqhlab_factory.repair values "$X_PACK"
# D-193: الخلافُ داخل المذهب («وجهان/قولان/روايتان» في نصّ الصفحة) يُوسم آليّاً فلا يحمرّ حارسُ الاتّساق بلا علّة
run python -m fiqhlab_factory.curate autorank "$X_PACK"
# D-212: مصالحةُ الطابور في كلّ شوط — بندٌ لقولٍ غائبٍ (شطرٌ قُطع قبل D-212، أو سطرٌ محذوفٌ أعاده دمجُ الاتّحاد بين
#   المسارات) كان يُحمّر `test_integrity_2026_09_29` على main حتى تعالجه جلسة؛ والآن يُعالَج في الشوط نفسه
run python -m fiqhlab_factory.review reconcile "$X_PACK"
# D-178: **السلسلة الذاتيّة** — الكتابُ التالي الذي بقيت له قطعٌ (الحاليُّ أوّلاً) يُكتب أسطرَ بيئةٍ في ملفٍّ
#   مستثنىً من الإيداع، فيقرؤه سيرُ العمل ويُطلق الشوطَ التالي بنفسه ما دام عدّادُ السلسلة (`chain`) موجباً.
#   ولا ملفَّ حين لا يبقى شيء، فتقف السلسلةُ من تلقائها. (الفرائض بلا نطاقٍ بلا مرشّحين فلا سلسلةَ لها؛
#   ونطاقُ `taqrir` — إعادةُ استخراج كتب المذاهب بعد D-202 — محورٌ في books.json يُعرف بنطاقه، فتمضي فيه كتاباً كتاباً.)
rm -f "$chain_env"
( cd "$root/factory" && python -m fiqhlab_factory.books next "$X_PACK" "${FIQHLAB_SCOPE:-}" "$X_CHUNK" ) > "$chain_env" 2>/dev/null || : > "$chain_env"
if [ -s "$chain_env" ]; then
  note "الشوطُ التالي في السلسلة: $(grep -E '^(kitab|remaining)=' "$chain_env" | tr '\n' ' ')"
elif [ "${FIQHLAB_SCOPE:-}" = taqrir ]; then
  # D-206: محورُ `taqrir` مسارٌ مستقلّ؛ انتقالُه إلى الإصلاح أو الكتب يُطلق شوطاً في `main` يُلغي منتظرَ سلسلتها
  rm -f "$chain_env"; note "انتهى محورُ taqrir (D-202) — تقف سلسلتُه في مسارها"
elif [ "$(cd "$root/factory" && python -m fiqhlab_factory.repair pending "$X_PACK" 2>/dev/null || echo 0)" != "0" ]; then
  # D-182: انتهى استخراجُ الحزمة وفي طابورها شروطٌ شاردة ⇐ `repair` أوّلاً (ثمّ الكتب)
  printf 'step=repair\npack=%s\n' "$X_PACK" > "$chain_env"; note "لا كتابَ باقياً في الحزمة $X_PACK — السلسلةُ تنتقل إلى الإصلاح (repair)"
elif [ -n "$(cd "$root/factory" && python -m fiqhlab_factory.books pending 2>/dev/null)" ]; then
  # D-180: انتهى استخراجُ الحزمة فتنتقل السلسلةُ وحدها إلى كتب المذاهب والاختيارات (`books`) ما بقي كتابٌ معلّق
  printf 'step=books\n' > "$chain_env"; note "لا كتابَ باقياً في الحزمة $X_PACK — السلسلةُ تنتقل إلى خطّ الكتب (books)"
else
  rm -f "$chain_env"; note "لا كتابَ باقياً في الحزمة $X_PACK ولا كتابَ معلّقاً — تقف السلسلة"
fi
# ⛔ سجلّاتُ الأشطار مستثناةٌ من الإيداع، فذيلُها إلى الخلاصة المودَعة وإلا ضاع سببُ شوطٍ بلا قطع (وقع 2026-10-24)
for i in $(seq 0 $((N_SHARDS - 1))); do say "شطر $i:"; say '```'; tail -n 6 "$root/factory/store/raw/ext_m$i.log" >> "$summary" 2>/dev/null; say '```'; done
fi

# (1ب) إصلاح «شرطٌ يقرأ متغيّراً ليس من المسألة» (D-045): علّةُ مصنعٍ لا حسمٌ بشريّ
if want repair; then
# D-182: مهلةٌ نظيفة بين المسائل (الإصلاحُ نداءان لكلّ قول: 253 قولاً في الصلاة لا تتّسع في شوط)، ثمّ ملفُّ السلسلة:
#   `repair` ما بقي بندٌ شارد، وإلا `books` ما بقي كتابٌ معلّق — فتجري الحزمةُ كلُّها بلا تدخّل
# المهلةُ النظيفة أقصر (720ث: مسألةٌ ذاتُ أقوالٍ كثيرة قد تطول) وقاطعٌ صلب كالاستخراج (الشوط 79 بلغ السقف)
run timeout --signal=INT --kill-after=20 "${FIQHLAB_X_HARD:-2520}" python -m fiqhlab_factory.repair "$PACK" "--deadline=${FIQHLAB_R_DEADLINE:-2100}"
repair_rc=${LAST_RC:-0}
run python -m fiqhlab_factory.trust --reindex
chain_env="$root/factory/store/raw/chain.env"; rm -f "$chain_env"
if [ "$repair_rc" != 0 ]; then
  # ⛔ سقط الإصلاحُ نفسُه (استثناء): لا يُعاد شوطاً بعد شوط؛ تمضي السلسلةُ إلى الكتب ويبقى الإصلاحُ للجلسة بعد علاجه
  note "⛔ الإصلاحُ سقط ($repair_rc) — لا يُعاد في السلسلة؛ يُعالَج في الشيفرة ثمّ يُطلق"
  [ -n "$(cd "$root/factory" && python -m fiqhlab_factory.books pending 2>/dev/null)" ] && printf 'step=books\n' > "$chain_env"
elif [ "$(cd "$root/factory" && python -m fiqhlab_factory.repair pending "$PACK" 2>/dev/null || echo 0)" != "0" ]; then
  printf 'step=repair\npack=%s\n' "$PACK" > "$chain_env"; note "الشوطُ التالي في السلسلة: repair ($PACK) — بقيت بنود"
elif [ -n "$(cd "$root/factory" && python -m fiqhlab_factory.books pending 2>/dev/null)" ]; then
  printf 'step=books\n' > "$chain_env"; note 'الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)'
else
  note 'لا بندَ شارداً ولا كتابَ معلّقاً — تقف السلسلة'
fi
fi

# (1ب١) إعادةُ استخراج المقتطفات التي لم تُلصق («غير موجود» و«يعبر عنواناً»)
if want reextract; then run python -m fiqhlab_factory.reextract "$PACK"; fi

# (1ب٢) نصوصُ قيم المتغيّرات المعدودة (INV-11)
if want values; then run python -m fiqhlab_factory.repair values "$PACK"; fi

# (1د) التحكيمُ الآليّ في الطابور (D-048) — وقبله معايرةٌ بدعاوى مزوّرة داخل الأداة نفسها
if want adjudicate; then
run python -m fiqhlab_factory.adjudicate "$PACK"
run python -m fiqhlab_factory.trust --reindex
fi

# (1ج) كتبُ المذاهب (D-047): قراءةٌ بصرية ← مخزن ← استخراج، كتاباً بعد كتاب
if want books; then
note '(1ج) خطّ كتب المذاهب'
# D-180: قاطعٌ صلبٌ دون سقف الوظيفة (القراءةُ البصريّة تُستأنف بالأوراق)، ثمّ ملفُّ السلسلة `step=books` ما بقي كتابٌ معلّق
# ⛔ D-185: قاطعُ الكتب 16 دقيقةً (960ث) لا 19: ما بعده ثابتٌ مقيس (القفل 27ث + الفحص 4:21 + ready 15ث + الإيداع 30ث
#    + التجهيز 30ث ≈ 6 دقائق)، فبـ1140ث بلغ الشوطان 93 و94 سقفَ الوظيفة في منتصف الفحص وأُلغيا (الإيداعُ نجا
#    لأنّه `if: always()`، لكنّ الفحصَ لم يُختم والدقائقُ ضاعت). والقراءةُ البصريّة ~5 أوراق/دقيقة فتكفي 16 دقيقةً لـ~80 ورقة.
stall="$root/factory/store/raw/books.stall.json"
stalled_before=""; [ -f "$stall" ] && stalled_before=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['leaves'])" "$stall" 2>/dev/null || echo "?")
export FIQHLAB_B_HARD="${FIQHLAB_B_HARD:-2400}"   # D-191: خطُّ الكتب يقرأ ميزانيتَه ليقف الاستخراجُ نظيفاً قبل القاطع
timeout --signal=INT --kill-after=20 "$FIQHLAB_B_HARD" bash "$root/scripts/books_pipeline.sh" || note '⚠️ خطّ الكتب لم يكتمل (حصة أو مهلة) — يُستأنف'
# D-193: كتبُ المذاهب تحكي الوجهين والقولين في كلّ باب — تُوسم آليّاً من نصّ الصفحة قبل الفحص
# D-212: وكتبُ الخطّ تكتب في الزكاة أيضاً (books.json) ⇐ تُرتَّب حزمُها كلُّها ثمّ يُصالَح طابورُ كلٍّ منها
for ap in $(printf '%s\n' ${FIQHLAB_CRITICAL_PACKS:-salah faraid} ${FIQHLAB_EXTRACT_PACKS:-zakat} | awk '!s[$0]++'); do
  run python -m fiqhlab_factory.curate autorank "$ap"; run python -m fiqhlab_factory.review reconcile "$ap"
done
chain_env="$root/factory/store/raw/chain.env"; rm -f "$chain_env"
# ⛔ D-187: علامةُ التعثّر من الشوط السابق **و** هذا الشوط = لا تقدّم في شوطين متتاليين ⇒ تقف السلسلةُ هنا (لا تُطلق تالياً)
#    وتُسمّى العلّةُ في الخلاصة؛ من يستأنف يقرأ أسطرَ ✗ في «سجلّ الكتب» أدناه ثمّ يطلق `step=books` بعد الإصلاح.
if [ -n "$stalled_before" ] && [ -f "$stall" ]; then
  note "⛔ سلسلةُ الكتب توقّفت: لا تقدّم في شوطين متتاليين ($(cat "$stall")) — تُستأنف يدويّاً بعد قراءة أسطر ✗"
elif [ -n "$(cd "$root/factory" && python -m fiqhlab_factory.books pending 2>/dev/null)" ]; then
  printf 'step=books\n' > "$chain_env"; note 'الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)'
else
  # D-196: انتهت الكتبُ ⇐ استخراجُ الحزم التالية في خطّ Gemini (الزكاة أوّلاً — §ك) ما بقيت لها قطع؛
  #   والتحكيمُ صار مساراً موازياً مستقلّاً (D-195) فلا يحتاج خطُّ Gemini أن ينتظره
  for xp in ${FIQHLAB_EXTRACT_PACKS:-zakat}; do
    ( cd "$root/factory" && python -m fiqhlab_factory.books next "$xp" "" 2 ) > "$chain_env" 2>/dev/null || : > "$chain_env"
    if [ -s "$chain_env" ]; then break; fi
  done
  if [ -s "$chain_env" ]; then
    note "لا كتابَ معلّقاً — السلسلةُ تنتقل إلى استخراج: $(grep -E '^(pack|kitab|remaining)=' "$chain_env" | tr '\n' ' ')"
  else
  rm -f "$chain_env"
  # D-190: انتهت الكتبُ ⇐ المسارُ الحرج للحزمة التي ينتظر طابورُها (الصلاة أوّلاً ثمّ الفرائض)، وإلا تقف السلسلة
  next_pack=""
  for cp in ${FIQHLAB_CRITICAL_PACKS:-salah faraid}; do
    n=$(cd "$root/factory" && python -m fiqhlab_factory.adjudicate pending "$cp" 2>/dev/null || echo 0)
    if [ "${n:-0}" -gt 0 ] 2>/dev/null; then next_pack="$cp"; break; fi
  done
  if [ -n "$next_pack" ]; then
    printf 'step=critical\npack=%s\n' "$next_pack" > "$chain_env"; note "لا كتابَ معلّقاً — السلسلةُ تنتقل إلى المسار الحرج (critical · $next_pack · $n بنداً)"
  else
    note 'لا كتابَ معلّقاً ولا طابورَ تحكيم — تقف السلسلة'
  fi
  fi
fi
# ذيلُ سجلّ الكتب (مستثنىً من الإيداع) إلى الخلاصة المودَعة: «قُرئ 0» بلا سببٍ لا يُصلَح (وقع 2026-10-24)
# D-191: أسطرُ الخطّ لا إطاراتُ التتبّع (المسافةُ البادئة): كانت 12 سطراً من `socket.py` تحجب كلَّ ما قبلها
say 'سجلّ الكتب:'; say '```'; grep -v '^[[:space:]]' "$root/factory/store/raw/books.log" 2>/dev/null | tail -n 30 >> "$summary"; say '```'
fi

# (1هـ) التدقيقُ البصريّ الآليّ — بوّابةُ الشحن (MC.7 · D-060). يستأنف ورقتَه ما دام
#       مجتمعُ الباب لم يكبر، فتكتمل عيّنةٌ واحدةٌ عبر الأيام بدل أن تُبدَّأ كلَّ يوم.
#       ⛔ ولا يوقف الخطَّ عدمُ اجتيازها: البوّابةُ تمنع الشحنَ وحدَها.
# ⛔ ويتخطّى نفسَه ما دام الطابورُ لم يُحسم: التحكيمُ يكبّر المجتمعَ فيُبطل الورقة (D-068)
if want audit; then run python -m fiqhlab_factory.audit_visual cycle "$PACK" --limit 60; fi

# (2) تعاضدُ المصدرين قبل القفل
if want corroborate; then run python -m fiqhlab_factory.corroborate "$PACK" $SRC_UNDERS; fi

# (2ب) أسبابُ الخلاف: حصادٌ حتميّ من نصّ الكتاب ثم محقّقٌ يوافق أو يردّ (D-094)
if want sabab; then
  run python -m fiqhlab_factory.sabab harvest "$PACK" $SRC_SLUGS
  run python -m fiqhlab_factory.sabab verify "$PACK" --limit 40
fi

# (2ج) حوافُّ الرسم المحكيّة: قاعدةٌ وأصلٌ واستثناء بحصادٍ حتميّ ثم محقّقٌ يوافق أو يردّ (M3.12)
if want edges; then
  run python -m fiqhlab_factory.edges_harvest harvest "$PACK" $SRC_SLUGS
  run python -m fiqhlab_factory.edges_harvest verify "$PACK" --limit 40
fi

# (3) ترجمةُ ما لم يُترجم (M3.9 · D-039)
if want translate; then run python -m fiqhlab_factory.translate "$PACK" --limit 40; fi

# (4) قفلُ المعرّفات (INV-08) بعد أن استقرّت
run python -m fiqhlab_factory.claims --lock

# (5) الفحص — بلا أندرويد هنا (مسارٌ آخر يبنيه: app-build.yml)
note '(5) الفحص'
if bash "$root/scripts/check.sh" --no-android >>"$log" 2>&1; then
  note '✓ الفحص أخضر'
else
  note "⛔ الفحص أحمر ($?) — انظر آخر السجل"
  tail -40 "$log"
  exit 1
fi
# ⛔ وكلُّ شوطٍ يُنهي خلاصتَه بجوابِ السؤال الوحيد: **ما الذي يمنع أوّلَ حزمة؟** — مقيساً
#    من البناء نفسِه لا من مستندٍ يتقادم، فيعرفه من يقرأ بلا أن يشغّل شيئاً.
# ⛔ ويُشغَّل **مرّةً واحدة**: كان يُنادى ثلاثاً في الشوط (تقريراً، وشرطَ بوّابة، وفحصاً)
#    وكلُّ نداءٍ يُحمّل المدوّنةَ كاملة. والحصيلةُ تُقرأ من رمز الخروج لا من نداءٍ آخر.
run python -m fiqhlab_factory.ready "$PACK"

# ⭐⭐ **والحلقةُ تُغلق هنا: إن زال المانعُ بُنيت الحزمةُ في الشوط نفسِه.**
# فأوّلُ حزمةٍ حقيقيّةٍ في المشروع لا تنتظر أن ينتبه أحدٌ إلى أن الطريق خلا — تُبنى لحظةَ خلوِّه،
# وتُودَع مع بقيّة الناتج. ⛔ **ولا يُتجاوز بهذا حارس**: `ready` يقرأ الحرّاسَ ولا يُعطّلها،
# و`pack` يُشغّلها كلَّها من جديدٍ عند البناء فيردّ ما لا يستحقّ — فهذا تعجيلٌ لا تخفيف.
# ⛔ وما يلي البناءَ (النشرُ في مستودعٍ عامّ) **لا يُفعل آلياً**: فعلٌ ظاهرٌ للناس يُقرَّر لا يُستأنس.
if want pack || want all; then
  if ( cd "$root/factory" && python - <<'PYCHK'
import sys
sys.path.insert(0, ".")
from fiqhlab_factory.ready import blockers
sys.exit(0 if blockers(__import__("os").environ.get("FIQHLAB_PACK", "faraid"))["ready"] else 1)
PYCHK
     ); then
    note '🎉 زال المانعُ — تُبنى حزمةُ الفرائض'
    run python -m fiqhlab_factory.pack "$PACK"
  else
    note 'الحزمةُ لم تُبنَ بعد: المانعُ مذكورٌ أعلاه'
  fi
fi
rm -f "$root/ops/out/.step"
note '==== انتهى خط الإنتاج'
