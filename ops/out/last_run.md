# خلاصةُ شوط 2026-10-25 13:14Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 77
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=2 
شطر 0:
```
✓ bidayat_al_mujtahid.p151salaha: {'masail': 2, 'aqwal': 9, 'snapped': 9, 'rejected_excerpt': 0, 'agreed': 9, 'disputed': 0, 'sabab': 1}
✓ bidayat_al_mujtahid.p153salaha: {'masail': 7, 'aqwal': 21, 'snapped': 20, 'rejected_excerpt': 1, 'agreed': 20, 'disputed': 0, 'sabab': 1}
⏱ المهلة 1080ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p155salaha (أطول قطعة 411ث)
تبقّى من كتاب الصلاة: 2 قطعة
{'masail': 7, 'aqwal': 21, 'snapped': 20, 'rejected_excerpt': 1, 'agreed': 20, 'disputed': 0, 'sabab': 1, 'remaining': 2}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 12430 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 67 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 73 بنداً)
  ⛔ 8 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 41 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 111 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 11 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 15 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 23 — أوّلُها: masala:salah.b111salaha.awla_bil_imamah_afqah_am_aqra: المتغيّرُ var:salah.b111salaha.preferred_attribute يفرّق القائلين ولا يغيّر الحكم (MANDUB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
