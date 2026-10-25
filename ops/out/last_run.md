# خلاصةُ شوط 2026-10-25 09:07Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 59
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=20 
شطر 0:
```
✓ bidayat_al_mujtahid.p117salaha: {'masail': 5, 'aqwal': 15, 'snapped': 15, 'rejected_excerpt': 0, 'agreed': 15, 'disputed': 0, 'sabab': 2}
⏱ المهلة 1080ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p119salaha (أطول قطعة 618ث)
تبقّى من كتاب الصلاة: 20 قطعة
{'masail': 5, 'aqwal': 15, 'snapped': 15, 'rejected_excerpt': 0, 'agreed': 15, 'disputed': 0, 'sabab': 2, 'remaining': 20}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b105salaha.itidal_in_ruku: حكمان متناقضان لـ«أصحاب مالك» من المصدر نفسه بلا وسم رواية/وجه: MANDUB ≠ WAJIB (qawl:salah.b105salaha.itidal_in_ruku.other, qawl:salah.b105salaha.itidal_in_ruku.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
