# خلاصةُ شوط 2026-10-27 11:59Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الزكاة (حزمة zakat) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في zakat: 1
- → python -m fiqhlab_factory.repair values zakat
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- الشوطُ التالي في السلسلة: kitab=كتاب الزكاة remaining=14 
شطر 0:
```
✓ bidayat_al_mujtahid.p225zakat: {'masail': 6, 'aqwal': 16, 'snapped': 15, 'rejected_excerpt': 1, 'agreed': 13, 'disputed': 2}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p227zakat (أطول قطعة 1412ث)
تبقّى من كتاب الزكاة: 14 قطعة
{'masail': 6, 'aqwal': 16, 'snapped': 15, 'rejected_excerpt': 1, 'agreed': 13, 'disputed': 2, 'remaining': 14}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ text:faraid.b208.dhawi_al_arham_inheritance_method.q.ar: لفظ ترجيح في نص لا يملكه قول R3+ (INV-03)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
