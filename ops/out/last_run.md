# خلاصةُ شوط 2026-10-25 03:39Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الطهارة من النجس (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 30
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الطهارة من النجس remaining=4 
شطر 0:
```
✓ bidayat_al_mujtahid.p58najas: {'masail': 2, 'aqwal': 7, 'snapped': 6, 'rejected_excerpt': 1, 'agreed': 4, 'disputed': 2, 'sabab': 1}
✓ bidayat_al_mujtahid.p60najas: {'masail': 5, 'aqwal': 18, 'snapped': 17, 'rejected_excerpt': 1, 'agreed': 14, 'disputed': 3, 'sabab': 1}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p62najas (أطول قطعة 473ث)
تبقّى من كتاب الطهارة من النجس: 4 قطعة
{'masail': 5, 'aqwal': 18, 'snapped': 17, 'rejected_excerpt': 1, 'agreed': 14, 'disputed': 3, 'sabab': 1, 'remaining': 4}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 8968 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  التعدادُ الشامل (D-141): لم يُبدأ — python -m fiqhlab_factory.audit_visual census salah
  ⛔ 24 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 28 بنداً)
  ⛔ 25 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 33 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 3 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 10 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 1 — أوّلُها: masala:salah.b44ghusl.mubasharat_al_haid: المتغيّرُ var:salah.b44ghusl.body_part يفرّق القائلين ولا يغيّر الحكم (JAIZ) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
