# خلاصةُ شوط 2026-10-25 05:46Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 40
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=39 
شطر 0:
```
✓ bidayat_al_mujtahid.p77salaha: {'masail': 3, 'aqwal': 8, 'snapped': 8, 'rejected_excerpt': 8, 'agreed': 0, 'disputed': 0, 'sabab': 1}
✓ bidayat_al_mujtahid.p79salaha: {'masail': 8, 'aqwal': 21, 'snapped': 19, 'rejected_excerpt': 10, 'agreed': 11, 'disputed': 0, 'sabab': 3}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p81salaha (أطول قطعة 642ث)
تبقّى من كتاب الصلاة: 39 قطعة
{'masail': 8, 'aqwal': 21, 'snapped': 19, 'rejected_excerpt': 10, 'agreed': 11, 'disputed': 0, 'sabab': 3, 'remaining': 39}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 9611 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 31 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 35 بنداً)
  ⛔ 2 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 26 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 49 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 3 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 10 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 9 — أوّلُها: masala:salah.b44ghusl.mubasharat_al_haid: المتغيّرُ var:salah.b44ghusl.body_part يفرّق القائلين ولا يغيّر الحكم (JAIZ) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
