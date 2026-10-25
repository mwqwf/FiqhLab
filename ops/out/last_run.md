# خلاصةُ شوط 2026-10-25 07:50Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 53
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=26 
شطر 0:
```
✓ bidayat_al_mujtahid.p103salaha: {'masail': 4, 'aqwal': 22, 'snapped': 22, 'rejected_excerpt': 19, 'agreed': 2, 'disputed': 1, 'sabab': 1}
✓ bidayat_al_mujtahid.p105salaha: {'masail': 8, 'aqwal': 40, 'snapped': 39, 'rejected_excerpt': 26, 'agreed': 13, 'disputed': 1, 'sabab': 2}
⏱ المهلة 1080ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p107salaha (أطول قطعة 728ث)
تبقّى من كتاب الصلاة: 26 قطعة
{'masail': 8, 'aqwal': 40, 'snapped': 39, 'rejected_excerpt': 26, 'agreed': 13, 'disputed': 1, 'sabab': 2, 'remaining': 26}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b105salaha.itidal_in_ruku: حكمان متناقضان لـ«أصحاب مالك» من المصدر نفسه بلا وسم رواية/وجه: MANDUB ≠ WAJIB (qawl:salah.b105salaha.itidal_in_ruku.other, qawl:salah.b105salaha.itidal_in_ruku.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
