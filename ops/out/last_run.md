# خلاصةُ شوط 2026-10-25 03:58Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الطهارة من النجس (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 32
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الطهارة من النجس remaining=2 
شطر 0:
```
✓ bidayat_al_mujtahid.p62najas: {'masail': 4, 'aqwal': 13, 'snapped': 11, 'rejected_excerpt': 11, 'agreed': 2, 'disputed': 0, 'sabab': 4}
✓ bidayat_al_mujtahid.p64najas: {'masail': 9, 'aqwal': 31, 'snapped': 29, 'rejected_excerpt': 27, 'agreed': 4, 'disputed': 0, 'sabab': 5}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p66najas (أطول قطعة 386ث)
تبقّى من كتاب الطهارة من النجس: 2 قطعة
{'masail': 9, 'aqwal': 31, 'snapped': 29, 'rejected_excerpt': 27, 'agreed': 4, 'disputed': 0, 'sabab': 5, 'remaining': 2}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 9044 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 24 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 28 بنداً)
  ⛔ 2 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 25 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 35 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 3 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 10 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 1 — أوّلُها: masala:salah.b44ghusl.mubasharat_al_haid: المتغيّرُ var:salah.b44ghusl.body_part يفرّق القائلين ولا يغيّر الحكم (JAIZ) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
