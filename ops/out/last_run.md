# خلاصةُ شوط 2026-10-25 03:21Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب التيمم (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 28
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الطهارة من النجس remaining=6 
شطر 0:
```
✓ bidayat_al_mujtahid.p53tayammum: {'masail': 2, 'aqwal': 10, 'snapped': 10, 'rejected_excerpt': 10, 'agreed': 0, 'disputed': 0, 'sabab': 1}
✓ bidayat_al_mujtahid.p55tayammum: {'masail': 6, 'aqwal': 23, 'snapped': 23, 'rejected_excerpt': 23, 'agreed': 0, 'disputed': 0, 'sabab': 2}
✓ bidayat_al_mujtahid.p57tayammum: {'masail': 10, 'aqwal': 33, 'snapped': 33, 'rejected_excerpt': 23, 'agreed': 10, 'disputed': 0, 'sabab': 2}
تبقّى من كتاب التيمم: 0 قطعة
{'masail': 10, 'aqwal': 33, 'snapped': 33, 'rejected_excerpt': 23, 'agreed': 10, 'disputed': 0, 'sabab': 2, 'remaining': 0}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 8857 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  التعدادُ الشامل (D-141): لم يُبدأ — python -m fiqhlab_factory.audit_visual census salah
  ⛔ 21 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 25 بنداً)
  ⛔ 25 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 31 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 3 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 10 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 1 — أوّلُها: masala:salah.b44ghusl.mubasharat_al_haid: المتغيّرُ var:salah.b44ghusl.body_part يفرّق القائلين ولا يغيّر الحكم (JAIZ) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
