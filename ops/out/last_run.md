# خلاصةُ شوط 2026-10-27 17:06Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:al-muhadhdhab > كتاب الفرائض (حزمة faraid) على 3 شطر
- انتهى الاستخراج — قطع src:al-muhadhdhab في faraid: 11
- → python -m fiqhlab_factory.repair values faraid
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank faraid
```
  qawl:faraid.b26taqrir.irth_ma_jamaahu_al_mubaddad.shafii.2 ⇐ qawl · آليّاً من نصّ الصفحة «فيه قولان» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
  qawl:faraid.b26taqrir.irth_mutaallaqa_marad_al_mawt.shafii ⇐ qawl · آليّاً من نصّ الصفحة «القولين» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
  qawl:faraid.b26taqrir.irth_mutaallaqa_marad_al_mawt.shafii.2 ⇐ qawl · آليّاً من نصّ الصفحة «القولين» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
  qawl:faraid.b30taqrir.inheriting_by_two_capacities.shafii ⇐ wajh · آليّاً من نصّ الصفحة «فيه وجهان» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
  qawl:faraid.b30taqrir.inheriting_by_two_capacities.shafii.2 ⇐ wajh · آليّاً من نصّ الصفحة «فيه وجهان» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
✓ التصحيح: نُقل 0 قولاً · تقاعد 0 مكرَّراً · 0 مسألةً مدموجة · 12 رتبةً في المذهب · 0 متغيّراً مفكوكاً
✓ سؤالُ القيمة: 0 نصَّ سؤالٍ أُعيد · 0 قولاً أُعيد ترميزه · 0 أُسقط · 0 مسألةً حُجبت (value_question:held)
✓ قيمةُ الجواب: 0 قولاً · 0 نصَّ قيمةٍ صُحّح · 0 مسألةً رُفع حجبُها
```
- الشوطُ التالي في السلسلة: kitab=كتاب الفرائض remaining=50 
شطر 0:
```
✓ al_muhadhdhab.p18taqrir: {'masail': 6, 'aqwal': 12, 'snapped': 12, 'rejected_excerpt': 0, 'agreed': 10, 'disputed': 2}
✓ al_muhadhdhab.p28taqrir: {'masail': 10, 'aqwal': 19, 'snapped': 19, 'rejected_excerpt': 0, 'agreed': 16, 'disputed': 3}
✓ al_muhadhdhab.p34taqrir: {'masail': 12, 'aqwal': 26, 'snapped': 26, 'rejected_excerpt': 0, 'agreed': 22, 'disputed': 4}
تبقّى من كتاب الفرائض: 0 قطعة
{'masail': 12, 'aqwal': 26, 'snapped': 26, 'rejected_excerpt': 0, 'agreed': 22, 'disputed': 4, 'remaining': 0}
```
شطر 1:
```
✓ al_muhadhdhab.p20taqrir: {'masail': 3, 'aqwal': 5, 'snapped': 5, 'rejected_excerpt': 0, 'agreed': 5, 'disputed': 0}
✓ al_muhadhdhab.p30taqrir: {'masail': 6, 'aqwal': 11, 'snapped': 11, 'rejected_excerpt': 0, 'agreed': 11, 'disputed': 0}
تبقّى من كتاب الفرائض: 3 قطعة
{'masail': 6, 'aqwal': 11, 'snapped': 11, 'rejected_excerpt': 0, 'agreed': 11, 'disputed': 0, 'remaining': 3}
```
شطر 2:
```
✓ al_muhadhdhab.p26taqrir: {'masail': 6, 'aqwal': 13, 'snapped': 13, 'rejected_excerpt': 0, 'agreed': 12, 'disputed': 1, 'sabab': 0}
✓ al_muhadhdhab.p32taqrir: {'masail': 10, 'aqwal': 21, 'snapped': 20, 'rejected_excerpt': 1, 'agreed': 16, 'disputed': 4, 'sabab': 0}
تبقّى من كتاب الفرائض: 1 قطعة
{'masail': 10, 'aqwal': 21, 'snapped': 20, 'rejected_excerpt': 1, 'agreed': 16, 'disputed': 4, 'sabab': 0, 'remaining': 1}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 21496 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
