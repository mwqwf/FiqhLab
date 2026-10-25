# خلاصةُ شوط 2026-10-25 04:16Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الطهارة من النجس (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 34
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=45 
شطر 0:
```
✓ bidayat_al_mujtahid.p66najas: {'masail': 4, 'aqwal': 9, 'snapped': 9, 'rejected_excerpt': 9, 'agreed': 0, 'disputed': 0, 'sabab': 2}
✓ bidayat_al_mujtahid.p68najas: {'masail': 7, 'aqwal': 21, 'snapped': 21, 'rejected_excerpt': 9, 'agreed': 10, 'disputed': 2, 'sabab': 4}
تبقّى من كتاب الطهارة من النجس: 0 قطعة
{'masail': 7, 'aqwal': 21, 'snapped': 21, 'rejected_excerpt': 9, 'agreed': 10, 'disputed': 2, 'sabab': 4, 'remaining': 0}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 9158 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 26 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 30 بنداً)
  ⛔ 2 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 25 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 37 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 3 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 10 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 2 — أوّلُها: masala:salah.b44ghusl.mubasharat_al_haid: المتغيّرُ var:salah.b44ghusl.body_part يفرّق القائلين ولا يغيّر الحكم (JAIZ) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
