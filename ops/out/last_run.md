# خلاصةُ شوط 2026-10-27 16:16Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:al-kharshi > كتاب الفرائض (حزمة faraid) على 3 شطر
- انتهى الاستخراج — قطع src:al-kharshi في faraid: 36
- → python -m fiqhlab_factory.repair values faraid
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- لا كتابَ باقياً في الحزمة zakat — السلسلةُ تنتقل إلى الإصلاح (repair)
شطر 0:
```
✓ al_kharshi.p324taqrir: {'masail': 1, 'aqwal': 2, 'snapped': 2, 'rejected_excerpt': 0, 'agreed': 1, 'disputed': 1}
تبقّى من كتاب الفرائض: 6 قطعة
{'masail': 1, 'aqwal': 2, 'snapped': 2, 'rejected_excerpt': 0, 'agreed': 1, 'disputed': 1, 'remaining': 6}
```
شطر 1:
```
✓ al_kharshi.p308taqrir: {'masail': 10, 'aqwal': 18, 'snapped': 13, 'rejected_excerpt': 5, 'agreed': 10, 'disputed': 3}
✓ al_kharshi.p314taqrir: {'masail': 13, 'aqwal': 25, 'snapped': 17, 'rejected_excerpt': 8, 'agreed': 13, 'disputed': 4}
✓ al_kharshi.p320taqrir: {'masail': 17, 'aqwal': 30, 'snapped': 20, 'rejected_excerpt': 10, 'agreed': 16, 'disputed': 4}
✓ al_kharshi.p326taqrir: {'masail': 17, 'aqwal': 30, 'snapped': 20, 'rejected_excerpt': 10, 'agreed': 16, 'disputed': 4}
تبقّى من كتاب الفرائض: 0 قطعة
{'masail': 17, 'aqwal': 30, 'snapped': 20, 'rejected_excerpt': 10, 'agreed': 16, 'disputed': 4, 'remaining': 0}
```
شطر 2:
```
تبقّى من كتاب الفرائض: 7 قطعة
{'masail': 0, 'aqwal': 0, 'snapped': 0, 'rejected_excerpt': 0, 'agreed': 0, 'disputed': 0, 'remaining': 7}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 20327 كياناً صحيحاً، والمعرّفات ثابتة
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
