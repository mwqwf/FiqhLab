# خلاصةُ شوط 2026-10-25 16:49Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة الثاني (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 90
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الطهارة من الحدث remaining=1 
شطر 0:
```
✓ bidayat_al_mujtahid.p176salahb: {'masail': 2, 'aqwal': 7, 'snapped': 7, 'rejected_excerpt': 0, 'agreed': 7, 'disputed': 0, 'sabab': 1}
✓ bidayat_al_mujtahid.p178salahb: {'masail': 6, 'aqwal': 17, 'snapped': 17, 'rejected_excerpt': 0, 'agreed': 16, 'disputed': 1, 'sabab': 1}
تبقّى من كتاب الصلاة الثاني: 0 قطعة
{'masail': 6, 'aqwal': 17, 'snapped': 17, 'rejected_excerpt': 0, 'agreed': 16, 'disputed': 1, 'sabab': 1, 'remaining': 0}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 13665 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 81 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 87 بنداً)
  ⛔ 8 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 53 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 137 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 17 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 17 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 34 — أوّلُها: masala:salah.b111salaha.awla_bil_imamah_afqah_am_aqra: المتغيّرُ var:salah.b111salaha.preferred_attribute يفرّق القائلين ولا يغيّر الحكم (MANDUB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
