#!/usr/bin/env bash
# تهيئةُ بيئة الجلسة السحابية لـFiqhLab — تُلصق مرّةً واحدة في «Setup script» في إعدادات البيئة.
# آمنةٌ للتكرار، ولا تُفشل الجلسة إن كان نطاقٌ محجوباً: تتخطّى الخطوة وتطبع السبب.
set -u
SDK=/opt/android-sdk

# ١) أدوات اختبار المصنع (pytest يُثبَّت في مفسّر النظام نفسه فيرى الوحدة).
python3 -m pip install -q pytest >/dev/null 2>&1 || echo "⚠️ تعذّر تثبيت pytest"

# ٢) أدوات أندرويد (تحتاج السماح بـ dl.google.com في «Network access»).
if [ ! -x "$SDK/cmdline-tools/latest/bin/sdkmanager" ]; then
  if curl -fsS -m 20 -o /tmp/clt.zip \
      https://dl.google.com/android/repository/commandlinetools-linux-13114758_latest.zip; then
    mkdir -p "$SDK/cmdline-tools" && unzip -qo /tmp/clt.zip -d "$SDK/cmdline-tools" \
      && rm -rf "$SDK/cmdline-tools/latest" && mv "$SDK/cmdline-tools/cmdline-tools" "$SDK/cmdline-tools/latest"
    rm -f /tmp/clt.zip
  else
    echo "⚠️ dl.google.com محجوب: لا أدوات أندرويد، فالتطبيق :app لا يُبنى في هذه الجلسة"
  fi
fi
if [ -x "$SDK/cmdline-tools/latest/bin/sdkmanager" ]; then
  yes | "$SDK/cmdline-tools/latest/bin/sdkmanager" --sdk_root="$SDK" --licenses >/dev/null 2>&1
  "$SDK/cmdline-tools/latest/bin/sdkmanager" --sdk_root="$SDK" \
    "platforms;android-36" "build-tools;36.0.0" "platform-tools" >/dev/null 2>&1 \
    || echo "⚠️ تعذّر تنزيل حزم SDK"
  echo "export ANDROID_HOME=$SDK ANDROID_SDK_ROOT=$SDK" > /etc/profile.d/android.sh
  # sdk.dir لكلّ نسخةٍ من المستودع في الحاوية (local.properties مستثنى من git).
  for d in /home/user/*/; do
    [ -f "$d/settings.gradle.kts" ] && echo "sdk.dir=$SDK" > "$d/local.properties"
  done
fi
exit 0
