# خلاصةُ شوط 2026-10-25 11:15Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 64
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=15 
شطر 0:
```
✓ bidayat_al_mujtahid.p125salaha: {'masail': 6, 'aqwal': 11, 'snapped': 10, 'rejected_excerpt': 3, 'agreed': 8, 'disputed': 0, 'sabab': 0}
✓ bidayat_al_mujtahid.p127salaha: {'masail': 11, 'aqwal': 23, 'snapped': 22, 'rejected_excerpt': 3, 'agreed': 20, 'disputed': 0, 'sabab': 2}
⏱ المهلة 1080ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p129salaha (أطول قطعة 508ث)
تبقّى من كتاب الصلاة: 15 قطعة
{'masail': 11, 'aqwal': 23, 'snapped': 22, 'rejected_excerpt': 3, 'agreed': 20, 'disputed': 0, 'sabab': 2, 'remaining': 15}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b127salaha.rad_salam_tashmit_khutbah: حكمان متناقضان لـ«other» من المصدر نفسه بلا وسم رواية/وجه: JAIZ ≠ LA_YAJUZ (qawl:salah.b127salaha.rad_salam_tashmit_khutbah.other, qawl:salah.b127salaha.rad_salam_tashmit_khutbah.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
