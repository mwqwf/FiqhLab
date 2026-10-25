# خلاصةُ شوط 2026-10-25 02:59Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب التيمم (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 25
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب التيمم remaining=3 
شطر 0:
```
✓ bidayat_al_mujtahid.p49tayammum: {'masail': 2, 'aqwal': 3, 'snapped': 3, 'rejected_excerpt': 0, 'agreed': 3, 'disputed': 0, 'sabab': 1}
✓ bidayat_al_mujtahid.p51tayammum: {'masail': 10, 'aqwal': 21, 'snapped': 21, 'rejected_excerpt': 0, 'agreed': 20, 'disputed': 1, 'sabab': 3}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p53tayammum (أطول قطعة 522ث)
تبقّى من كتاب التيمم: 3 قطعة
{'masail': 10, 'aqwal': 21, 'snapped': 21, 'rejected_excerpt': 0, 'agreed': 20, 'disputed': 1, 'sabab': 3, 'remaining': 3}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 8750 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  التعدادُ الشامل (D-141): لم يُبدأ — python -m fiqhlab_factory.audit_visual census salah
  ⛔ 21 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 25 بنداً)
  ⛔ 24 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 30 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 3 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 10 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 1 — أوّلُها: masala:salah.b44ghusl.mubasharat_al_haid: المتغيّرُ var:salah.b44ghusl.body_part يفرّق القائلين ولا يغيّر الحكم (JAIZ) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
