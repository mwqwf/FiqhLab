# خلاصةُ شوط 2026-10-27 18:26Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:hashiyat-al-bajuri-shanshuri > كتاب الفرائض (حزمة faraid) على 3 شطر
- انتهى الاستخراج — قطع src:hashiyat-al-bajuri-shanshuri في faraid: 71
- → python -m fiqhlab_factory.repair values faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 609 ⇐ 609
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 2 قولاً
  qawl:faraid.b50taqrir.killer_inheritance_from_bayt_al_mal.shafii ⇐ wajh · آليّاً من نصّ الصفحة «وجهان» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
  qawl:faraid.b50taqrir.killer_inheritance_from_bayt_al_mal.shafii.2 ⇐ wajh · آليّاً من نصّ الصفحة «وجهان» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
✓ التصحيح: نُقل 0 قولاً · تقاعد 0 مكرَّراً · 0 مسألةً مدموجة · 2 رتبةً في المذهب · 0 متغيّراً مفكوكاً
✓ سؤالُ القيمة: 0 نصَّ سؤالٍ أُعيد · 0 قولاً أُعيد ترميزه · 0 أُسقط · 0 مسألةً حُجبت (value_question:held)
✓ قيمةُ الجواب: 0 قولاً · 0 نصَّ قيمةٍ صُحّح · 0 مسألةً رُفع حجبُها
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 645 ⇐ 645
```
- الشوطُ التالي في السلسلة: kitab=كتاب الفرائض remaining=26 
شطر 0:
```
✓ hashiyat_al_bajuri_shanshuri.p50taqrir: {'masail': 4, 'aqwal': 9, 'snapped': 9, 'rejected_excerpt': 0, 'agreed': 7, 'disputed': 2, 'sabab': 0}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p57taqrir (أطول قطعة 1955ث)
تبقّى من كتاب الفرائض: 26 قطعة
{'masail': 4, 'aqwal': 9, 'snapped': 9, 'rejected_excerpt': 0, 'agreed': 7, 'disputed': 2, 'sabab': 0, 'remaining': 26}
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ hashiyat_al_bajuri_shanshuri.p46taqrir: {'masail': 4, 'aqwal': 7, 'snapped': 7, 'rejected_excerpt': 0, 'agreed': 7, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p52taqrir: {'masail': 6, 'aqwal': 13, 'snapped': 11, 'rejected_excerpt': 2, 'agreed': 11, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p59taqrir: {'masail': 13, 'aqwal': 29, 'snapped': 26, 'rejected_excerpt': 3, 'agreed': 23, 'disputed': 3}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p65taqrir (أطول قطعة 1119ث)
تبقّى من كتاب الفرائض: 27 قطعة
{'masail': 13, 'aqwal': 29, 'snapped': 26, 'rejected_excerpt': 3, 'agreed': 23, 'disputed': 3, 'remaining': 27}
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ hashiyat_al_bajuri_shanshuri.p48taqrir: {'masail': 6, 'aqwal': 10, 'snapped': 9, 'rejected_excerpt': 1, 'agreed': 6, 'disputed': 3}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p55taqrir (أطول قطعة 1073ث)
تبقّى من كتاب الفرائض: 28 قطعة
{'masail': 6, 'aqwal': 10, 'snapped': 9, 'rejected_excerpt': 1, 'agreed': 6, 'disputed': 3, 'remaining': 28}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 21556 كياناً صحيحاً، والمعرّفات ثابتة
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
  ⛔ 6 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 22 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 1 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 183 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 565 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:0159f505f53ef287) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 969 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 324 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 5 — أوّلُها: masala:faraid.b18taqrir.ikhtilaf_thalathat_abid_fi_ada: المتغيّرُ var:faraid.b18taqrir.tariq_ashab يفرّق القائلين ولا يغيّر الحكم (JAIZ) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
