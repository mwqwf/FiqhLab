# خلاصةُ شوط 2026-10-27 14:04Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الزكاة (حزمة zakat) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في zakat: 4
- → python -m fiqhlab_factory.repair values zakat
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- الشوطُ التالي في السلسلة: kitab=كتاب الزكاة remaining=11 
شطر 0:
```
✓ bidayat_al_mujtahid.p231zakat: {'masail': 5, 'aqwal': 15, 'snapped': 15, 'rejected_excerpt': 0, 'agreed': 15, 'disputed': 0, 'sabab': 2}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p233zakat (أطول قطعة 1175ث)
تبقّى من كتاب الزكاة: 11 قطعة
{'masail': 5, 'aqwal': 15, 'snapped': 15, 'rejected_excerpt': 0, 'agreed': 15, 'disputed': 0, 'sabab': 2, 'remaining': 11}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:zakat.b231zakat.zakat_huli_kiraa: حكمان متناقضان لـ«maliki» من المصدر نفسه بلا وسم رواية/وجه: MUNTAFI ≠ WAJIB (qawl:zakat.b231zakat.zakat_huli_kiraa.maliki, qawl:zakat.b231zakat.zakat_huli_kiraa.maliki.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
