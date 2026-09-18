#!/usr/bin/env bash
# الفحص الواحد لكل FiqhLab (M0.5): الحراس، واختبارات المصنع، واختبارات المحرك، وبناء التطبيق.
# محلي أولاً وبلا شبكة (--offline). لا CI سحابي قبل قرار (مهارة github-actions-cost-control).
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONIOENCODING=utf-8
if [ -z "${JAVA_HOME:-}" ] && [ -d "/c/Program Files/Android/Android Studio/jbr" ]; then
  export JAVA_HOME="/c/Program Files/Android/Android Studio/jbr"
fi

echo "== 1/3 حراس الوثائق والدعاوى"
(cd factory && python -m fiqhlab_factory.guards && python -m fiqhlab_factory.claims)

echo "== 2/3 اختبارات المصنع"
(cd factory && python -m unittest discover -s tests -q)

echo "== 3/3 المحرك والتطبيق"
./gradlew --offline -q :engine:test :app:assembleDebug

echo "✓ check أخضر"
