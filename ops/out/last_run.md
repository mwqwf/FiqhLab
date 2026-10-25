# خلاصةُ شوط 2026-10-25 06:07Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 42
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=37 
شطر 0:
```
✓ bidayat_al_mujtahid.p81salaha: {'masail': 2, 'aqwal': 7, 'snapped': 7, 'rejected_excerpt': 7, 'agreed': 0, 'disputed': 0, 'sabab': 0}
✓ bidayat_al_mujtahid.p83salaha: {'masail': 6, 'aqwal': 23, 'snapped': 22, 'rejected_excerpt': 8, 'agreed': 13, 'disputed': 2, 'sabab': 1}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p85salaha (أطول قطعة 612ث)
تبقّى من كتاب الصلاة: 37 قطعة
{'masail': 6, 'aqwal': 23, 'snapped': 22, 'rejected_excerpt': 8, 'agreed': 13, 'disputed': 2, 'sabab': 1, 'remaining': 37}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b83salaha.hukm_al_adhan: حكمان متناقضان لـ«maliki» من المصدر نفسه بلا وسم رواية/وجه: MANDUB ≠ WAJIB (qawl:salah.b83salaha.hukm_al_adhan.maliki, qawl:salah.b83salaha.hukm_al_adhan.maliki.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
