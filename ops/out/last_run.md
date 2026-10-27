# خلاصةُ شوط 2026-10-27 16:15Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب زكاة الفطر (حزمة zakat) على 3 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في zakat: 18
- → python -m fiqhlab_factory.repair values zakat
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- لا كتابَ باقياً في الحزمة zakat — السلسلةُ تنتقل إلى الإصلاح (repair)
شطر 0:
```
✓ bidayat_al_mujtahid.p253fitr: {'masail': 7, 'aqwal': 20, 'snapped': 19, 'rejected_excerpt': 1, 'agreed': 17, 'disputed': 2, 'sabab': 1}
تبقّى من كتاب زكاة الفطر: 1 قطعة
{'masail': 7, 'aqwal': 20, 'snapped': 19, 'rejected_excerpt': 1, 'agreed': 17, 'disputed': 2, 'sabab': 1, 'remaining': 1}
```
شطر 1:
```
✓ bidayat_al_mujtahid.p255fitr: {'masail': 11, 'aqwal': 27, 'snapped': 25, 'rejected_excerpt': 2, 'agreed': 25, 'disputed': 0, 'sabab': 2}
تبقّى من كتاب زكاة الفطر: 0 قطعة
{'masail': 11, 'aqwal': 27, 'snapped': 25, 'rejected_excerpt': 2, 'agreed': 25, 'disputed': 0, 'sabab': 2, 'remaining': 0}
```
شطر 2:
```
✓ bidayat_al_mujtahid.p257fitr: {'masail': 0, 'aqwal': 0, 'snapped': 0, 'rejected_excerpt': 0, 'agreed': 0, 'disputed': 0}
تبقّى من كتاب زكاة الفطر: 2 قطعة
{'masail': 0, 'aqwal': 0, 'snapped': 0, 'rejected_excerpt': 0, 'agreed': 0, 'disputed': 0, 'remaining': 2}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 20327 كياناً صحيحاً، والمعرّفات ثابتة
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
