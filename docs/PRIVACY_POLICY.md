# سياسة الخصوصية — المصدر الوحيد لصفحة `privacy.html`

> **حالة هذا الملف: نصٌّ جاهزٌ غير منشور.** يُولَّد منه `site/privacy.html` بالأمر
> `python -m fiqhlab_factory.web_reference pages` (انظر `docs/WEB_REFERENCE.md`)، ويُنشر على صفحات
> مستودع الحزم العامّ حين يُنشأ (MC.8 · D-046). ⛔ لا يُعدَّل `site/privacy.html` باليد.
> والأسطرُ المبدوءة بـ`>` ملاحظاتٌ داخلية لا تُنشر؛ والمنشورُ ما بين علامتي `publish` وحده.
> والحقولُ بين قوسين معقوفين (`{developer_name}` · `{contact_email}` · `{issues_url}` · `{effective_date}`)
> تُملأ من `site/site.json`، ولا يُبنى الإصدارُ المنشور (`--release`) وفيها حقلٌ فارغ.
> ⛔ **كلُّ سطرٍ هنا يجب أن يطابق ما يفعله التطبيق فعلاً**؛ فإن أُضيف إرسالُ بلاغات النسبة أو تحليلاتٌ أو
> إعلانات فهذه الصفحةُ وإجاباتُ «أمان البيانات» في `docs/STORE_LISTING.md` تتغيّران **قبل** الإصدار.

<!-- publish:ar -->
# سياسة الخصوصية لتطبيق لباب العلم

**تاريخ السريان:** {effective_date}

تنطبق هذه السياسة على تطبيق **لباب العلم** (معرّف الحزمة `com.ali.fiqhlab`) على Google Play، وعلى ملفّات المحتوى التي ينزّلها. والمسؤول عن التطبيق هو **{developer_name}**، وهو المطوّر المسمّى في صفحة التطبيق على Google Play.

## الخلاصة
- **لا نجمع نحن عنك أيّ بيانات، ولا نشاركها مع أحد، ولا نبيعها.** والاستثناءُ الوحيد سجلّاتُ تشخيصٍ ترسلها مكتبةُ الفوترة من Google إلى Google حين تفتح صفحة الاشتراك، وحين يتحقّق التطبيق تلقائياً من اشتراكك عند فتحه إن كنت مشتركاً، ونُعلنها في إقرار أمان البيانات في Google Play؛ ولا نتلقّاها نحن.
- لا حساب ولا تسجيل دخول، ولا تحليلات استعمال منّا، ولا تتبّع، ولا إعلانات، ولا معرّف إعلانيّ.
- كلُّ ما تفعله في التطبيق يبقى على جهازك.

## ما يُحفظ على جهازك وحده
يحفظ التطبيق في مساحته الخاصة على جهازك: إعداداتك (اللغة، ومستوى العرض، والمذهب المختار)، وتقدّمك في التمارين وخريطة المستوى، وبلاغات «خطأ في النسبة» التي تكتبها، وحزم المحتوى المنزّلة. **لا يُرسل شيءٌ من ذلك إلينا ولا إلى غيرنا.** وزرّ «تصدير النسخة الاحتياطية» يفتح قائمة المشاركة في نظامك، فلا يخرج النصّ من جهازك إلا إلى الموضع الذي تختاره أنت.

## الاتصال بالإنترنت
يعمل التطبيق كاملاً بلا إنترنت. ولا يتّصل إلا في ثلاثة مواضع: تنزيلِ تحديثات حزم المحتوى، وصفحةِ الاشتراك عبر Google Play، والتحقّقِ التلقائيّ من حالة اشتراكك عبر Google Play كلّما فتحتَ التطبيق أو عدتَ إليه إن كنت مشتركاً أو كان لك شراءٌ لم يُؤكَّد بعد (انظر «المشتريات والاشتراكات»). فالحزمُ تُنزَّل من إصدارات مستودعٍ عامّ على GitHub، وهي ملفّاتٌ عامّة واحدة لكل المستخدمين يُتحقَّق من بصمتها قبل تحميلها، ولا يحمل الطلب أيّ معلومةٍ عنك أو عن استعمالك. وككلّ اتصالٍ بالشبكة يرى الخادمُ المستضيف (GitHub) عنوانَ IP لجهازك وبيانات الطلب المعتادة، ويخضع ذلك لـ[بيان خصوصية GitHub](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement)؛ ونحن لا نتلقّى تلك السجلّات ولا نحتفظ بها.

## المشتريات والاشتراكات
الاشتراك في Pro وخطة المؤسسين يتمّان عبر **نظام الفوترة في Google Play** وحده. فبيانات الدفع (البطاقة ونحوها) تتعامل معها Google ولا نراها أبداً، ويخضع ذلك لـ[سياسة خصوصية Google](https://policies.google.com/privacy). ولا يتلقّى التطبيق من Google Play إلا حالة الشراء (المنتج المشترى ورمز الشراء) ليفتح مزايا Pro على جهازك. وحين تفتح صفحة الاشتراك، وكذلك تلقائياً كلّما فتحتَ التطبيق أو عدتَ إليه وأنت مشترك (أو لك شراءٌ لم يُؤكَّد بعد) للتحقّق من أنّ اشتراكك ما زال سارياً، تتّصل **مكتبةُ الفوترة من Google (Play Billing Library)** بخدمات Google Play، وترسل إلى Google سجلّاتِ تشخيصٍ عن عمليات الفوترة (عبر خدمة النقل في Google Play)، تعالجها Google وفق سياستها ولا نتلقّاها نحن. والاشتراك يتجدّد تلقائياً حتى تلغيه، ويُلغى في أيّ وقتٍ من **Google Play ← الدفعات والاشتراكات ← الاشتراكات**، أو من زرّ «إدارة الاشتراك» في التطبيق.

## الأذونات
يطلب التطبيق إذن **الإنترنت** لتحديث الحزم وللاتصال بـGoogle Play. وتضيف مكتبةُ الفوترة من Google إذنين: `com.android.vending.BILLING` للشراء عبر Play، و`ACCESS_NETWORK_STATE` لتعرف توفّر الشبكة قبل إرسال سجلّاتها. ولا يصل إلى جهات الاتصال ولا الموقع ولا الكاميرا ولا الميكروفون ولا الملفّات.

## الاحتفاظ بالبيانات وحذفها
لأنّنا لا نجمع نحن بيانات فليس عندنا ما نحتفظ به أو نحذفه، وسجلّاتُ تشخيص مكتبة الفوترة تحفظها Google وفق سياستها. وبياناتك المحلية تحذفها متى شئت بمسح بيانات التطبيق من إعدادات جهازك أو بإلغاء تثبيته. أمّا سجلّ مشترياتك فتحتفظ به Google في حسابك وفق سياستها.

## الأطفال
التطبيق مرجعٌ تعليميّ ليس موجّهاً إلى الأطفال دون الثالثة عشرة، ولا يجمع بياناتٍ من أيّ مستخدمٍ في أيّ سنّ.

## الأمان
تُنزَّل الحزم عبر اتصالٍ مشفّر (HTTPS)، ويرفض التطبيق أيّ ملفٍّ لا تطابق بصمتُه البصمةَ المعلنة في بيان الحزمة.

## تغيير هذه السياسة
إن تغيّرت هذه السياسة نُشرت هنا بتاريخ سريانٍ جديد، وإن تغيّر شيءٌ جوهريّ (كأن يُرسل التطبيق بياناتٍ لم يكن يرسلها) فلن يقع إلا بموافقتك الصريحة داخل التطبيق قبل أيّ إرسال.

## التواصل
لأيّ سؤالٍ عن الخصوصية: راسلنا على **{contact_email}**، أو اكتب لنا في صفحة البلاغات العامّة: {issues_url} (ولا تكتب فيها ما لا تريد أن يراه الناس).
<!-- /publish -->

<!-- publish:en -->
# Lubab al-Ilm Privacy Policy

**Effective date:** {effective_date}

This policy covers the **Lubab al-Ilm** app (package `com.ali.fiqhlab`) on Google Play and the content files it downloads. The app is published by **{developer_name}**, the developer named on the app's Google Play listing.

## Summary
- **We ourselves do not collect any data about you, we do not share it, and we do not sell it.** The one exception is diagnostic logs that Google’s billing library sends to Google when you open the subscription page, and when the app automatically checks your subscription on opening if you are a subscriber; we declare them in the Google Play Data safety form, and we never receive them.
- No account, no sign-in, no usage analytics by us, no tracking, no ads, no advertising ID.
- Everything you do in the app stays on your device.

## What is stored on your device only
The app keeps, in its private storage on your device: your settings (language, depth, chosen school), your exercise progress and mastery map, any "attribution error" reports you write, and the downloaded content packs. **None of this is sent to us or to anyone else.** The "export backup" button opens your system share sheet, so the text leaves your device only to the destination you choose.

## Internet use
The app works fully offline. It goes online in only three cases: downloading content-pack updates, the subscription page through Google Play, and an automatic check of your subscription status through Google Play whenever you open or return to the app, if you are a subscriber or have a purchase not yet confirmed (see "Purchases and subscriptions"). Packs come from the releases of a public GitHub repository; these are the same public files for every user, their fingerprints are verified before loading, and the request carries no information about you or your usage. As with any network request, the hosting server (GitHub) sees your device's IP address and standard request data, which is governed by the [GitHub Privacy Statement](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement); we do not receive or keep those logs.

## Purchases and subscriptions
The Pro subscription and the founders plan are sold only through **Google Play's billing system**. Payment details (card and the like) are handled by Google and never seen by us, under the [Google Privacy Policy](https://policies.google.com/privacy). The app receives from Google Play only the purchase status (the product bought and its purchase token) to unlock Pro on your device. When you open the subscription page, and also automatically whenever you open or return to the app as a subscriber (or with a purchase not yet confirmed) to check that your subscription is still active, **Google's Play Billing Library** connects to Google Play services and sends Google diagnostic logs about billing operations (through Google Play's transport service); Google processes them under its own policy and we do not receive them. Subscriptions renew automatically until you cancel, which you can do at any time in **Google Play → Payments & subscriptions → Subscriptions**, or from the "Manage subscription" button in the app.

## Permissions
The app requests the **Internet** permission to update packs and to reach Google Play. Google's billing library adds two more: `com.android.vending.BILLING`, to buy through Play, and `ACCESS_NETWORK_STATE`, to check connectivity before sending its logs. It does not access your contacts, location, camera, microphone or files.

## Data retention and deletion
Because we ourselves collect no data, we hold nothing to retain or delete; the billing library’s diagnostic logs are kept by Google under its own policy. You can delete your local data at any time by clearing the app's data in your device settings or by uninstalling it. Your purchase history is kept by Google in your account under its own policy.

## Children
The app is an educational reference that is not directed at children under 13, and we collect no data from any user of any age (apart from the billing library’s diagnostics described above, which go to Google).

## Security
Packs are downloaded over an encrypted connection (HTTPS), and the app rejects any file whose fingerprint does not match the one declared in the pack manifest.

## Changes to this policy
If this policy changes, the new version will be posted here with a new effective date. Any material change (such as the app sending data it did not send before) will happen only with your explicit consent inside the app before anything is sent.

## Contact
For any privacy question: email **{contact_email}**, or write to us on the public issue tracker at {issues_url} (do not post anything there you would not want others to see).
<!-- /publish -->
