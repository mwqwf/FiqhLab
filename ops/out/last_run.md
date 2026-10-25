# خلاصةُ شوط 2026-10-25 08:24Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 56
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=23 
شطر 0:
```
✓ bidayat_al_mujtahid.p109salaha: {'masail': 4, 'aqwal': 11, 'snapped': 11, 'rejected_excerpt': 0, 'agreed': 8, 'disputed': 3, 'sabab': 2}
✓ bidayat_al_mujtahid.p111salaha: {'masail': 8, 'aqwal': 25, 'snapped': 25, 'rejected_excerpt': 0, 'agreed': 22, 'disputed': 3, 'sabab': 4}
⏱ المهلة 1080ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p113salaha (أطول قطعة 451ث)
تبقّى من كتاب الصلاة: 23 قطعة
{'masail': 8, 'aqwal': 25, 'snapped': 25, 'rejected_excerpt': 0, 'agreed': 22, 'disputed': 3, 'sabab': 4, 'remaining': 23}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b105salaha.itidal_in_ruku: حكمان متناقضان لـ«أصحاب مالك» من المصدر نفسه بلا وسم رواية/وجه: MANDUB ≠ WAJIB (qawl:salah.b105salaha.itidal_in_ruku.other, qawl:salah.b105salaha.itidal_in_ruku.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
