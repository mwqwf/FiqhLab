# خلاصةُ شوط 2026-10-27 15:44Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الزكاة (حزمة zakat) على 3 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في zakat: 15
- → python -m fiqhlab_factory.repair values zakat
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- الشوطُ التالي في السلسلة: kitab=كتاب زكاة الفطر remaining=3 
شطر 0:
```
تبقّى من كتاب الزكاة: 4 قطعة
{'masail': 0, 'aqwal': 0, 'snapped': 0, 'rejected_excerpt': 0, 'agreed': 0, 'disputed': 0, 'remaining': 4}
```
شطر 1:
```
✓ bidayat_al_mujtahid.p245zakat: {'masail': 5, 'aqwal': 11, 'snapped': 11, 'rejected_excerpt': 0, 'agreed': 11, 'disputed': 0, 'sabab': 0}
✓ bidayat_al_mujtahid.p251zakat: {'masail': 12, 'aqwal': 37, 'snapped': 37, 'rejected_excerpt': 0, 'agreed': 37, 'disputed': 0, 'sabab': 2}
تبقّى من كتاب الزكاة: 0 قطعة
{'masail': 12, 'aqwal': 37, 'snapped': 37, 'rejected_excerpt': 0, 'agreed': 37, 'disputed': 0, 'sabab': 2, 'remaining': 0}
```
شطر 2:
```
✓ bidayat_al_mujtahid.p247zakat: {'masail': 5, 'aqwal': 16, 'snapped': 15, 'rejected_excerpt': 1, 'agreed': 14, 'disputed': 1}
✓ bidayat_al_mujtahid.p253zakat: {'masail': 7, 'aqwal': 18, 'snapped': 17, 'rejected_excerpt': 1, 'agreed': 15, 'disputed': 2}
تبقّى من كتاب الزكاة: 2 قطعة
{'masail': 7, 'aqwal': 18, 'snapped': 17, 'rejected_excerpt': 1, 'agreed': 15, 'disputed': 2, 'remaining': 2}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 19997 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
