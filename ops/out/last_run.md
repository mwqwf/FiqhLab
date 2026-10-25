# خلاصةُ شوط 2026-10-25 02:23Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الغسل (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 22
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الغسل remaining=1 
شطر 0:
```
✓ bidayat_al_mujtahid.p44ghusl: {'masail': 3, 'aqwal': 14, 'snapped': 13, 'rejected_excerpt': 1, 'agreed': 13, 'disputed': 0, 'sabab': 2}
✓ bidayat_al_mujtahid.p46ghusl: {'masail': 5, 'aqwal': 26, 'snapped': 23, 'rejected_excerpt': 4, 'agreed': 22, 'disputed': 0, 'sabab': 4}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p48ghusl (أطول قطعة 447ث)
تبقّى من كتاب الغسل: 1 قطعة
{'masail': 5, 'aqwal': 26, 'snapped': 23, 'rejected_excerpt': 4, 'agreed': 22, 'disputed': 0, 'sabab': 4, 'remaining': 1}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 8531 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  التعدادُ الشامل (D-141): لم يُبدأ — python -m fiqhlab_factory.audit_visual census salah
  ⛔ 20 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 24 بنداً)
  ⛔ 21 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 30 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 3 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 10 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 1 — أوّلُها: masala:salah.b44ghusl.mubasharat_al_haid: المتغيّرُ var:salah.b44ghusl.body_part يفرّق القائلين ولا يغيّر الحكم (JAIZ) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
