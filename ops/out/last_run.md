# خلاصةُ شوط 2026-10-25 08:43Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 58
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=21 
شطر 0:
```
✓ bidayat_al_mujtahid.p113salaha: {'masail': 5, 'aqwal': 18, 'snapped': 18, 'rejected_excerpt': 11, 'agreed': 6, 'disputed': 1, 'sabab': 2}
✓ bidayat_al_mujtahid.p115salaha: {'masail': 14, 'aqwal': 43, 'snapped': 43, 'rejected_excerpt': 11, 'agreed': 24, 'disputed': 8, 'sabab': 6}
⏱ المهلة 1080ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p117salaha (أطول قطعة 1025ث)
تبقّى من كتاب الصلاة: 21 قطعة
{'masail': 14, 'aqwal': 43, 'snapped': 43, 'rejected_excerpt': 11, 'agreed': 24, 'disputed': 8, 'sabab': 6, 'remaining': 21}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b105salaha.itidal_in_ruku: حكمان متناقضان لـ«أصحاب مالك» من المصدر نفسه بلا وسم رواية/وجه: MANDUB ≠ WAJIB (qawl:salah.b105salaha.itidal_in_ruku.other, qawl:salah.b105salaha.itidal_in_ruku.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
