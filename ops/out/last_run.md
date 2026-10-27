# خلاصةُ شوط 2026-10-27 14:56Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:tabyin-al-haqaiq > كتاب الفرائض (حزمة faraid) على 3 شطر
- انتهى الاستخراج — قطع src:tabyin-al-haqaiq في faraid: 15
- → python -m fiqhlab_factory.repair values faraid
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- الشوطُ التالي في السلسلة: kitab=كتاب الفرائض remaining=3 
شطر 0:
```
✓ tabyin_al_haqaiq.p231taqrir: {'masail': 6, 'aqwal': 16, 'snapped': 16, 'rejected_excerpt': 0, 'agreed': 16, 'disputed': 0, 'sabab': 1}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل tabyin_al_haqaiq.p237taqrir (أطول قطعة 1057ث)
تبقّى من كتاب الفرائض: 5 قطعة
{'masail': 6, 'aqwal': 16, 'snapped': 16, 'rejected_excerpt': 0, 'agreed': 16, 'disputed': 0, 'sabab': 1, 'remaining': 5}
```
شطر 1:
```
✓ tabyin_al_haqaiq.p233taqrir: {'masail': 3, 'aqwal': 8, 'snapped': 7, 'rejected_excerpt': 1, 'agreed': 6, 'disputed': 1, 'sabab': 0}
✓ tabyin_al_haqaiq.p239taqrir: {'masail': 6, 'aqwal': 15, 'snapped': 14, 'rejected_excerpt': 5, 'agreed': 9, 'disputed': 1, 'sabab': 0}
✓ tabyin_al_haqaiq.p245taqrir: {'masail': 7, 'aqwal': 16, 'snapped': 15, 'rejected_excerpt': 5, 'agreed': 10, 'disputed': 1, 'sabab': 0}
✓ tabyin_al_haqaiq.p251taqrir: {'masail': 8, 'aqwal': 17, 'snapped': 16, 'rejected_excerpt': 6, 'agreed': 10, 'disputed': 1, 'sabab': 0}
تبقّى من كتاب الفرائض: 6 قطعة
{'masail': 8, 'aqwal': 17, 'snapped': 16, 'rejected_excerpt': 6, 'agreed': 10, 'disputed': 1, 'sabab': 0, 'remaining': 6}
```
شطر 2:
```
✓ tabyin_al_haqaiq.p235taqrir: {'masail': 0, 'aqwal': 0, 'snapped': 0, 'rejected_excerpt': 0, 'agreed': 0, 'disputed': 0}
✓ tabyin_al_haqaiq.p241taqrir: {'masail': 3, 'aqwal': 11, 'snapped': 11, 'rejected_excerpt': 0, 'agreed': 10, 'disputed': 1, 'sabab': 0}
✓ tabyin_al_haqaiq.p247taqrir: {'masail': 5, 'aqwal': 16, 'snapped': 16, 'rejected_excerpt': 0, 'agreed': 13, 'disputed': 3, 'sabab': 1}
✓ tabyin_al_haqaiq.p253taqrir: {'masail': 5, 'aqwal': 16, 'snapped': 16, 'rejected_excerpt': 0, 'agreed': 13, 'disputed': 3, 'sabab': 1}
تبقّى من كتاب الفرائض: 3 قطعة
{'masail': 5, 'aqwal': 16, 'snapped': 16, 'rejected_excerpt': 0, 'agreed': 13, 'disputed': 3, 'sabab': 1, 'remaining': 3}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 18904 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
