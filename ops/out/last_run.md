# خلاصةُ شوط 2026-10-25 12:02Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 71
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=8 
شطر 0:
```
✓ bidayat_al_mujtahid.p137salaha: {'masail': 4, 'aqwal': 9, 'snapped': 9, 'rejected_excerpt': 0, 'agreed': 9, 'disputed': 0, 'sabab': 2}
✓ bidayat_al_mujtahid.p139salaha: {'masail': 8, 'aqwal': 19, 'snapped': 19, 'rejected_excerpt': 0, 'agreed': 19, 'disputed': 0, 'sabab': 3}
✓ bidayat_al_mujtahid.p141salaha: {'masail': 14, 'aqwal': 38, 'snapped': 38, 'rejected_excerpt': 0, 'agreed': 37, 'disputed': 1, 'sabab': 4}
⏱ المهلة 1080ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p143salaha (أطول قطعة 582ث)
تبقّى من كتاب الصلاة: 8 قطعة
{'masail': 14, 'aqwal': 38, 'snapped': 38, 'rejected_excerpt': 0, 'agreed': 37, 'disputed': 1, 'sabab': 4, 'remaining': 8}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 11959 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 65 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 71 بنداً)
  ⛔ 8 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 41 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 101 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 10 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 15 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 21 — أوّلُها: masala:salah.b111salaha.awla_bil_imamah_afqah_am_aqra: المتغيّرُ var:salah.b111salaha.preferred_attribute يفرّق القائلين ولا يغيّر الحكم (MANDUB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
