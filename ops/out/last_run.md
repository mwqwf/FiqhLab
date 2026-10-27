# خلاصةُ شوط 2026-10-27 15:10Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الزكاة (حزمة zakat) على 3 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في zakat: 11
- → python -m fiqhlab_factory.repair values zakat
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- الشوطُ التالي في السلسلة: kitab=كتاب الزكاة remaining=4 
شطر 0:
```
✓ bidayat_al_mujtahid.p237zakat: {'masail': 3, 'aqwal': 10, 'snapped': 8, 'rejected_excerpt': 10, 'agreed': 0, 'disputed': 0, 'sabab': 0}
✓ bidayat_al_mujtahid.p243zakat: {'masail': 7, 'aqwal': 22, 'snapped': 20, 'rejected_excerpt': 11, 'agreed': 11, 'disputed': 0, 'sabab': 1}
✓ bidayat_al_mujtahid.p249zakat: {'masail': 10, 'aqwal': 32, 'snapped': 30, 'rejected_excerpt': 11, 'agreed': 21, 'disputed': 0, 'sabab': 2}
تبقّى من كتاب الزكاة: 6 قطعة
{'masail': 10, 'aqwal': 32, 'snapped': 30, 'rejected_excerpt': 11, 'agreed': 21, 'disputed': 0, 'sabab': 2, 'remaining': 6}
```
شطر 1:
```
✓ bidayat_al_mujtahid.p239zakat: {'masail': 8, 'aqwal': 25, 'snapped': 25, 'rejected_excerpt': 0, 'agreed': 22, 'disputed': 3, 'sabab': 3}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p245zakat (أطول قطعة 1401ث)
تبقّى من كتاب الزكاة: 4 قطعة
{'masail': 8, 'aqwal': 25, 'snapped': 25, 'rejected_excerpt': 0, 'agreed': 22, 'disputed': 3, 'sabab': 3, 'remaining': 4}
```
شطر 2:
```
✓ bidayat_al_mujtahid.p241zakat: {'masail': 5, 'aqwal': 11, 'snapped': 11, 'rejected_excerpt': 0, 'agreed': 10, 'disputed': 1, 'sabab': 2}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p247zakat (أطول قطعة 1102ث)
تبقّى من كتاب الزكاة: 5 قطعة
{'masail': 5, 'aqwal': 11, 'snapped': 11, 'rejected_excerpt': 0, 'agreed': 10, 'disputed': 1, 'sabab': 2, 'remaining': 5}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 19132 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready zakat
```
  التعدادُ الشامل (D-141): لم يُبدأ — python -m fiqhlab_factory.audit_visual census zakat
  ⛔ 10 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 13 بنداً)
  ⛔ 4 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 15 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 8 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 1 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ zakat: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 4 — أوّلُها: masala:zakat.b231zakat.zakat_plant_types: المتغيّرُ var:zakat.b231zakat.crop_nature يفرّق القائلين ولا يغيّر الحكم (WAJIB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
