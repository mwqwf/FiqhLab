# خلاصةُ شوط 2026-10-25 11:44Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 68
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=11 
شطر 0:
```
✓ bidayat_al_mujtahid.p131salaha: {'masail': 3, 'aqwal': 15, 'snapped': 15, 'rejected_excerpt': 0, 'agreed': 14, 'disputed': 1, 'sabab': 2}
✓ bidayat_al_mujtahid.p133salaha: {'masail': 7, 'aqwal': 27, 'snapped': 27, 'rejected_excerpt': 12, 'agreed': 14, 'disputed': 1, 'sabab': 2}
✓ bidayat_al_mujtahid.p135salaha: {'masail': 12, 'aqwal': 37, 'snapped': 37, 'rejected_excerpt': 22, 'agreed': 14, 'disputed': 1, 'sabab': 7}
⏱ المهلة 1080ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p137salaha (أطول قطعة 343ث)
تبقّى من كتاب الصلاة: 11 قطعة
{'masail': 12, 'aqwal': 37, 'snapped': 37, 'rejected_excerpt': 22, 'agreed': 14, 'disputed': 1, 'sabab': 7, 'remaining': 11}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 11645 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 64 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 70 بنداً)
  ⛔ 8 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 38 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 94 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 10 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 15 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 18 — أوّلُها: masala:salah.b111salaha.awla_bil_imamah_afqah_am_aqra: المتغيّرُ var:salah.b111salaha.preferred_attribute يفرّق القائلين ولا يغيّر الحكم (MANDUB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
