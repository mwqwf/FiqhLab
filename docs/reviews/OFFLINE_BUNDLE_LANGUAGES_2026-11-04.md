# حفظ لغتي الواجهة في التثبيت الموجّه من AAB

التاريخ: 2026-11-04. الأساس: `d619f1d31146d8396829e83860e7454b1eb4c2e1`. هذا إصلاح محدود لـ M6.9 و INV-07 وإعداد حزمة M7، لا إغلاق للمرحلة أو نشر للتطبيق.

## المشكلة المثبتة

يغيّر التطبيق لغة موارده داخلياً باستقلال عن لغة الجهاز. كانت AAB تُبنى بالإعداد الافتراضي لفصل اللغات، فيختار التثبيت من Play موارد لغة الجهاز فقط. أُعيد إنتاج النقص محلياً باستخدام bundletool الرسمي 1.18.3: مجموعة APKs المختارة لجهاز لغته الوحيدة العربية (arm64-v8a، كثافة 420، API35) لا تحمل **1058 قيمة string إنجليزية خاصة بالتطبيق** موجودة في المجموعة المختارة للجهاز الإنجليزي. ومنها `tab_reference` و`tab_settings` و`tab_lab` و`tab_level`.

هذه نتيجة تغليف فعلية، وليست إثبات انهيار. غياب الإنجليزية قد يسبب الرجوع الصامت إلى النص العربي مع اتجاه LTR. لا يكفي نجاح APK شامل أو اختبارات JVM، ولا مجرد وجود الإنجليزية داخل AAB الأصلي، لإثبات وصولها إلى الجهاز.

## الإصلاح والحارس

- `app/build.gradle.kts`: إضافة `bundle { language { enableSplit = false } }` فقط لإعداد التغليف. طُوبق الاسم مع واجهة AGP9.3.1 المثبتة. لم يُعطّل فصل ABI أو الكثافة، ولم يُضف تنزيل عند الطلب أو Play Core.
- `scripts/check_release_artifact.py`: يشترط عند AAB وجود `BundleConfig.pb` واحد وسجل LANGUAGE واحد مع `negate=true` صراحة. يستعمل محلل protobuf الموجود، وفق `Config.proto` الرسمي: `optimizations(2) → splits_config(1) → split_dimension(1) → value(1)=LANGUAGE(3), negate(2)=true`. يرفض الغياب والافتراضي والتفعيل والفساد والتكرار والتعارض، ويسمح بالحقول المستقبلية السليمة. لا يتغير فحص APK أو الأذونات أو 16KB.
- `factory/tests/test_release_artifact.py`: عشرة اختبارات جديدة، مع بقاء 26 اختباراً سابقاً. أُضيف إعداد اللغة الصريح لعينات AAB التي يفترض نجاحها، دون تخفيف الشروط السابقة.
- مسار الإصدار الموجود يستدعي هذا الحارس على AAB بالفعل؛ لا تعديل لأي workflow ولا تشغيل له. التشدد في الحقول المفردة المكررة والقيم المنطقية غير القياسية مقصود لخرج البناء الرسمي، لا ادعاء بأنه مدقق protobuf عام.

## نتائج التحقق الجديدة

- نجحت **36 حالة Python** للحارس، وأعاد المراجع المستقل تشغيلها. الحزمة القديمة تُرفض بسبب اللغة وحدها، مع نجاح الأذونات الأربع ومحاذاة المكتبات الأربع. الحزمة المصححة تجتاز الحارس، و APK السابق ما زال يجتازه.
- نجح `bundleRelease` مع R8، و`lintDebug`: **صفر أخطاء، 42 تحذيراً و 8 تلميحات**؛ اختفى `AppBundleLocaleChanges` دون suppression أو baseline.
- نجحت **6 تنفيذات اختبار تطبيق**: اختبارا موارد Compose للتبديل عربي→إنجليزي→عربي، وأربعة تنفيذات التوافق على API24/25. لا تُنسب اختبارات 710 من الإيداع السابق إلى هذا الشوط، ولم تُعد مجموعة المصنع الكاملة.
- تولدت مجموعات APK بالتقسيم العادي، لا `--mode=universal`، واختيرت بستة device-specs: العربية أو الإنجليزية أو الفرنسية وحدها، لكل من API24 و 35، مع arm64-v8a وكثافة 420. استُخدم مفتاح debug المحلي للاختبار فقط، لا مفتاح الإصدار.
- فحص `aapt2 dump resources` مجموع APKs المختارة ذات الموارد، ولم يفترض اسماً ثابتاً للـ master. قيّدت المقارنة بمفاتيح string المعلنة في `values-en/strings.xml` والحية في الحزمة، لا نصوص مكتبة خارجية. المجموعة القديمة العربية تفشل بسبب غياب 1058 قيمة إنجليزية؛ **المجموعات الست المصححة تحتفظ بالقيم 2116 كلها**:1058 افتراضية عربية و 1058 إنجليزية، مطابقةً حرفياً للمجموعة المرجعية الإنجليزية.
- داخل AAB القديم والمصحح، جميع أسماء الملفات ومحتوياتها متطابقة باستثناء **BundleConfig.pb وحده**. لم تتغير DEX أو موارد التطبيق أو الحزم أو المكتبات الأصلية. لا حاجة لإعادة تسجيل صور واجهة لم تتغير.

## الأثر والحدود

AAB القديم:6,507,053 بايت، SHA-256 `96deee04af0703c385404ebf1783a136e76f8eaf5d1ef6954f638b52b655695c`.

AAB المصحح:6,507,057 بايت، SHA-256 `b245d8722c48a9a165c71c9316e94cd4a8ffafd3af0ebe08f9e25eadd77b96f8`. كلاهما غير موقع. في عينة الجهاز العربي API35 ارتفع مجموع بايتات APKs المختارة 5,152,698→5,779,239، أي 626,541 بايت لحمل الموارد محلياً. هذا قياس ملفات الاختبار، لا تقدير تنزيل Play أو مساحة التثبيت.

لا جهاز أو محاكي فعلي: الفحص يثبت الموارد في ملفات التثبيت المختارة، ولا يدّعي رحلة تشغيل كاملة في وضع الطيران أو إغلاق MC.9. لم يتغير حجب الإنجليزية أو الحاسبات أو الرتب أو بيانات الفقه أو قرار M5.3 المعلق. لم تُشغّل Actions ولا نُشر التطبيق، ولا إنفاق جديد. النسخة المحلية ما زالت مدخلات جزئية موثقة، لا شجرة مستودع كاملة.

## إعادة التحقق

```bash
python -m unittest discover -s factory/tests -p test_release_artifact.py -v
./gradlew --no-daemon :app:bundleRelease :app:lintDebug :app:testDebugUnitTest --tests app.fiqhlab.LocalizedResourcesTest --tests app.fiqhlab.AndroidCompatibilityTest --console=plain --max-workers=2
python scripts/check_release_artifact.py app/build/outputs/bundle/release/app-release.aab
java -jar bundletool-all-1.18.3.jar dump config --bundle=app-release.aab
java -jar bundletool-all-1.18.3.jar build-apks --bundle=app-release.aab --output=release.apks
java -jar bundletool-all-1.18.3.jar extract-apks --apks=release.apks --device-spec=ar-only-api35.json --output-dir=selected-ar
```

ملف الجهاز يحتوي `supportedLocales:["ar"]` وحدها، و`supportedAbis:["arm64-v8a"]` و`screenDensity:420` و`sdkVersion:35`؛ تُكرر الحالات للغتين الأخريين و API24. تُقرأ موارد كل APK يحتوي resources.arsc بـ aapt2، وتُقارن قيم التطبيق بالعربية الافتراضية والإنجليزية، لا أسماء splits فقط. التحقق المحلي استعمل حد heap2GB لعامل الاختبار كما في تقرير الإيداع السابق؛ لا تغيير إعداد مشروع دائم.

المصادر الرسمية: [تغيير اللغة مع App Bundle](https://developer.android.com/guide/app-bundle/configure-base#handling_language_changes)، [bundletool](https://developer.android.com/tools/bundletool)، [Config.proto 1.18.3](https://raw.githubusercontent.com/google/bundletool/1.18.3/src/main/proto/config.proto).
