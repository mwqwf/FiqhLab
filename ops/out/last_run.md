# خلاصةُ شوط 2026-10-25 12:48Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 75
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=4 
شطر 0:
```
✓ bidayat_al_mujtahid.p145salaha: {'masail': 3, 'aqwal': 9, 'snapped': 9, 'rejected_excerpt': 0, 'agreed': 8, 'disputed': 1, 'sabab': 2}
✓ bidayat_al_mujtahid.p147salaha: {'masail': 6, 'aqwal': 17, 'snapped': 17, 'rejected_excerpt': 8, 'agreed': 8, 'disputed': 1, 'sabab': 3}
✓ bidayat_al_mujtahid.p149salaha: {'masail': 12, 'aqwal': 36, 'snapped': 34, 'rejected_excerpt': 10, 'agreed': 24, 'disputed': 2, 'sabab': 5}
⏱ المهلة 1080ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p151salaha (أطول قطعة 672ث)
تبقّى من كتاب الصلاة: 4 قطعة
{'masail': 12, 'aqwal': 36, 'snapped': 34, 'rejected_excerpt': 10, 'agreed': 24, 'disputed': 2, 'sabab': 5, 'remaining': 4}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 12264 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
