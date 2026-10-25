# خلاصةُ شوط 2026-10-25 05:19Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 38
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=41 
شطر 0:
```
✓ bidayat_al_mujtahid.p73salaha: {'masail': 4, 'aqwal': 10, 'snapped': 9, 'rejected_excerpt': 9, 'agreed': 1, 'disputed': 0, 'sabab': 0}
✓ bidayat_al_mujtahid.p75salaha: {'masail': 9, 'aqwal': 39, 'snapped': 38, 'rejected_excerpt': 9, 'agreed': 28, 'disputed': 2, 'sabab': 3}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p77salaha (أطول قطعة 925ث)
تبقّى من كتاب الصلاة: 41 قطعة
{'masail': 9, 'aqwal': 39, 'snapped': 38, 'rejected_excerpt': 9, 'agreed': 28, 'disputed': 2, 'sabab': 3, 'remaining': 41}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 9504 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
