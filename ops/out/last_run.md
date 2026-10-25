# خلاصةُ شوط 2026-10-25 11:31Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 65
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=14 
شطر 0:
```
✓ bidayat_al_mujtahid.p129salaha: {'masail': 8, 'aqwal': 19, 'snapped': 19, 'rejected_excerpt': 0, 'agreed': 14, 'disputed': 5, 'sabab': 1}
⏱ المهلة 1080ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p131salaha (أطول قطعة 669ث)
تبقّى من كتاب الصلاة: 14 قطعة
{'masail': 8, 'aqwal': 19, 'snapped': 19, 'rejected_excerpt': 0, 'agreed': 14, 'disputed': 5, 'sabab': 1, 'remaining': 14}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b127salaha.rad_salam_tashmit_khutbah: حكمان متناقضان لـ«other» من المصدر نفسه بلا وسم رواية/وجه: JAIZ ≠ LA_YAJUZ (qawl:salah.b127salaha.rad_salam_tashmit_khutbah.other, qawl:salah.b127salaha.rad_salam_tashmit_khutbah.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
