# خلاصةُ شوط 2026-10-27 15:27Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:tabyin-al-haqaiq > كتاب الفرائض (حزمة faraid) على 3 شطر
- انتهى الاستخراج — قطع src:tabyin-al-haqaiq في faraid: 18
- → python -m fiqhlab_factory.repair values faraid
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- الشوطُ التالي في السلسلة: kitab=كتاب الفرائض remaining=24 
شطر 0:
```
✓ tabyin_al_haqaiq.p237taqrir: {'masail': 4, 'aqwal': 6, 'snapped': 6, 'rejected_excerpt': 0, 'agreed': 6, 'disputed': 0}
✓ tabyin_al_haqaiq.p243taqrir: {'masail': 8, 'aqwal': 14, 'snapped': 14, 'rejected_excerpt': 8, 'agreed': 6, 'disputed': 0}
✓ tabyin_al_haqaiq.p249taqrir: {'masail': 10, 'aqwal': 17, 'snapped': 16, 'rejected_excerpt': 9, 'agreed': 8, 'disputed': 0}
تبقّى من كتاب الفرائض: 0 قطعة
{'masail': 10, 'aqwal': 17, 'snapped': 16, 'rejected_excerpt': 9, 'agreed': 8, 'disputed': 0, 'remaining': 0}
```
شطر 1:
```
تبقّى من كتاب الفرائض: 3 قطعة
{'masail': 0, 'aqwal': 0, 'snapped': 0, 'rejected_excerpt': 0, 'agreed': 0, 'disputed': 0, 'remaining': 3}
```
شطر 2:
```
تبقّى من كتاب الفرائض: 3 قطعة
{'masail': 0, 'aqwal': 0, 'snapped': 0, 'rejected_excerpt': 0, 'agreed': 0, 'disputed': 0, 'remaining': 3}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 19204 كياناً صحيحاً، والمعرّفات ثابتة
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
