# خلاصةُ شوط 2026-10-25 14:07Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة الثاني (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 81
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة الثاني remaining=9 
شطر 0:
```
✓ bidayat_al_mujtahid.p158salahb: {'masail': 1, 'aqwal': 3, 'snapped': 3, 'rejected_excerpt': 3, 'agreed': 0, 'disputed': 0, 'sabab': 0}
✓ bidayat_al_mujtahid.p160salahb: {'masail': 5, 'aqwal': 16, 'snapped': 16, 'rejected_excerpt': 3, 'agreed': 12, 'disputed': 1, 'sabab': 2}
⏱ المهلة 1080ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p162salahb (أطول قطعة 1001ث)
تبقّى من كتاب الصلاة الثاني: 9 قطعة
{'masail': 5, 'aqwal': 16, 'snapped': 16, 'rejected_excerpt': 3, 'agreed': 12, 'disputed': 1, 'sabab': 2, 'remaining': 9}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 12737 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
