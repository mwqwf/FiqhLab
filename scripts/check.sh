#!/usr/bin/env bash
# الفحص الواحد لكل FiqhLab (M0.5): الحراس، واختبارات المصنع، واختبارات المحرك، وبناء التطبيق.
# على جهاز المالك: كل شيء محلياً وبلا شبكة (--offline).
# في بيئة بلا SDK أندرويد (جلسة سحابية): يُستثنى :app تلقائياً ويبقى المحرك مبنيّاً ومُختبَراً
# (‏`--no-android` يفرض ذلك، و`FIQHLAB_ANDROID=off` كذلك). لا CI سحابي بعدُ.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONIOENCODING=utf-8
# أسماء الاختبارات عربية، وتقرير Gradle يفشل بترميز غير UTF-8
export LANG="${LANG:-C.UTF-8}" LC_ALL="${LC_ALL:-C.UTF-8}"
if [ -z "${JAVA_HOME:-}" ] && [ -d "/c/Program Files/Android/Android Studio/jbr" ]; then
  export JAVA_HOME="/c/Program Files/Android/Android Studio/jbr"
fi

# ☁️ حاويةُ الجلسة السحابية: وكيلُها في `HTTPS_PROXY` ومنفذُه يتبدّل كلَّ جلسة، وGradle لا يقرؤه
#    بنفسه (D-089). فيُشتقّ منه مضيفٌ ومنفذ ما لم يُعطَ Gradle وكيلاً صريحاً.
if [ -n "${HTTPS_PROXY:-}" ] && [[ "${GRADLE_OPTS:-}" != *proxyHost* ]]; then
  hp="${HTTPS_PROXY#*://}"; hp="${hp##*@}"; hp="${hp%%/*}"
  export GRADLE_OPTS="${GRADLE_OPTS:-} -Dhttp.proxyHost=${hp%:*} -Dhttp.proxyPort=${hp##*:} -Dhttps.proxyHost=${hp%:*} -Dhttps.proxyPort=${hp##*:}"
fi

# ☁️ وفي الحاوية نفسِها يردّ Central بـ429 (عنوانٌ مشترك) فيسقط قسمُ المحرك: مرآةُ Google الرسميّة
#    تسبق Central بالاستثناءات نفسِها. لا تمسّ جهازَ المالك ولا CI (لا `HTTPS_PROXY` فيهما).
gradle_init=()
[ -n "${HTTPS_PROXY:-}" ] && gradle_init=(--init-script scripts/gradle/central-mirror.init.gradle)

android="${FIQHLAB_ANDROID:-auto}"
[ "${1:-}" = "--no-android" ] && android=off
if [ "$android" = auto ]; then
  if [ -f local.properties ] || [ -n "${ANDROID_HOME:-}" ] || [ -n "${ANDROID_SDK_ROOT:-}" ]; then
    android=on
  else
    android=off
  fi
fi

echo "== 0/3 قوائم متجر Play (ops/play/listings)"
python scripts/check_listings.py

echo "== 1/3 حراس الوثائق والدعاوى"
(cd factory && python -m fiqhlab_factory.guards && python -m fiqhlab_factory.claims \
   && python -m fiqhlab_factory.i18n && python -m fiqhlab_factory.strings_guard \
   && python -m fiqhlab_factory.trust && python -m fiqhlab_factory.books check)

echo "== 2/3 اختبارات المصنع"
(cd factory && python -m unittest discover -s tests -q)

# ⛔ `--offline` لجهاز المالك وحده (شبكةٌ شحيحة وكاشٌ دافئ). وفي بيئةٍ نظيفة —
#    مشغّلُ Actions أو حاويةُ جلسة — الكاشُ فارغ، فيسقط البناءُ بـ
#    `could not resolve plugin artifact 'com.android.tools.build:gradle:9.3.1'`
#    والملفُّ منشورٌ فعلاً (قيس 2026-09-20: pom وmodule يردّان 200). فيُرفع العلمُ في CI.
offline="--offline"
[ -n "${CI:-}" ] && offline=""
# وحاويةُ الجلسة السحابية تُعرف بوكيلها (العلامةُ نفسُها التي تختار مرآةَ Central)؛
# قيس 2026-10-22: بـ`--offline` سقط الفحصُ في حاويةٍ نظيفة، وبدونه حُلّ AGP وkotlin-stdlib.
[ -n "${HTTPS_PROXY:-}" ] && offline=""
# ‏Robolectric يجلب `android-all` بنفسه من Central فيردّه 429 في الحاوية؛ فيُوجَّه إلى مرآة Google.
if [ -n "${HTTPS_PROXY:-}" ] && [[ "${JAVA_TOOL_OPTIONS:-}" != *robolectric.dependency.repo.url* ]]; then
  export JAVA_TOOL_OPTIONS="${JAVA_TOOL_OPTIONS:-} -Drobolectric.dependency.repo.url=https://maven-central.storage-download.googleapis.com/maven2"
fi
[ "${FIQHLAB_GRADLE_ONLINE:-}" = "1" ] && offline=""

# MW.4 (P-015 A5): ناتجُ حلّال Kotlin على المسائل المولَّدة (كتبه `DifferentialExportTest` ضمن
# ‏`:plugins:faraid:test`) يُقارَن كسراً بكسر بالتنفيذ الثاني المستقلّ في المصنع؛ ويسقط الفحصُ بفرقٍ غيرِ معلَّل.
faraid_diff() {
  echo "== المقارنة التفاضلية للمواريث (MW.4)"
  (cd factory && python -m fiqhlab_factory.faraid_diff compare)
}

# MZ (§ك): ناتجُ محرّك الزكاة في Kotlin على المسائل المولَّدة والذهبيّة (كتبه `DifferentialExportTest` ضمن
# ‏`:plugins:zakat:test`) يُقارَن كسراً بكسر بالتنفيذ الثاني المستقلّ في المصنع؛ ويسقط الفحصُ بفرقٍ غيرِ معلَّل.
zakat_diff() {
  echo "== المقارنة التفاضلية للزكاة (MZ)"
  (cd factory && python -m fiqhlab_factory.zakat_diff compare)
}

if [ "$android" = on ]; then
  echo "== 3/3 المحرك والتطبيق${offline:+ (بلا شبكة)}"
  # ‏`:app:testDebugUnitTest` يحوي **حارسَ اللقطات** (MC.6): يقارن بالمرجعية في `qa/screenshots/`
  # ويسقط عند الفرق. وتحديثُ المرجعية بعلمٍ لا صامتاً:
  #   FIQHLAB_RECORD=1 ./gradlew :app:testDebugUnitTest
  ./gradlew "${gradle_init[@]}" $offline -q :engine:test :plugins:faraid:test :plugins:zakat:test :app:testDebugUnitTest :app:assembleDebug
  faraid_diff
  zakat_diff
  echo "✓ check أخضر"
else
  echo "== 3/3 المحرك وحزمتا المواريث والزكاة (لا SDK أندرويد هنا)"
  ./gradlew "${gradle_init[@]}" -Pfiqhlab.android=off -q :engine:test :plugins:faraid:test :plugins:zakat:test
  faraid_diff
  zakat_diff
  echo "✓ check أخضر — ⚠️ بلا التطبيق: :app:assembleDebug لم يُبنَ (انظر docs/LOCAL_TASKS.md)"
fi
