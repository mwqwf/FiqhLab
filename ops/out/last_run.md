# خلاصةُ شوط 2026-10-27 18:44Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:hashiyat-al-bajuri-shanshuri > كتاب الفرائض (حزمة faraid) على 3 شطر
- انتهى الاستخراج — قطع src:hashiyat-al-bajuri-shanshuri في faraid: 71
- → python -m fiqhlab_factory.repair values faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 668 ⇐ 668
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 2 قولاً
  qawl:faraid.b50taqrir.killer_inheritance_from_bayt_al_mal.shafii ⇐ wajh · آليّاً من نصّ الصفحة «وجهان» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
  qawl:faraid.b50taqrir.killer_inheritance_from_bayt_al_mal.shafii.2 ⇐ wajh · آليّاً من نصّ الصفحة «وجهان» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
✓ التصحيح: نُقل 0 قولاً · تقاعد 0 مكرَّراً · 0 مسألةً مدموجة · 2 رتبةً في المذهب · 0 متغيّراً مفكوكاً
✓ سؤالُ القيمة: 0 نصَّ سؤالٍ أُعيد · 0 قولاً أُعيد ترميزه · 0 أُسقط · 0 مسألةً حُجبت (value_question:held)
✓ قيمةُ الجواب: 0 قولاً · 0 نصَّ قيمةٍ صُحّح · 0 مسألةً رُفع حجبُها
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 668 ⇐ 668
```
- الشوطُ التالي في السلسلة: kitab=كتاب الفرائض remaining=26 
شطر 0:
```
✓ hashiyat_al_bajuri_shanshuri.p50taqrir: {'masail': 4, 'aqwal': 9, 'snapped': 9, 'rejected_excerpt': 0, 'agreed': 7, 'disputed': 2, 'sabab': 0}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p57taqrir (أطول قطعة 1955ث)
تبقّى من كتاب الفرائض: 26 قطعة
{'masail': 4, 'aqwal': 9, 'snapped': 9, 'rejected_excerpt': 0, 'agreed': 7, 'disputed': 2, 'sabab': 0, 'remaining': 26}
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 668 ⇐ 668
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 9 كتاباً بلا خطأ شكل
2026-10-27 18:44 بدء zad-al-maad: الأوراق 48–133 من AAlexandrina-051321
2026-10-27 18:44 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 0)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p52: {'masail': 4, 'aqwal': 9, 'snapped': 9, 'rejected_excerpt': 9, 'agreed': 0, 'disputed': 0}
✓ zad_al_maad.p56: {'masail': 6, 'aqwal': 21, 'snapped': 21, 'rejected_excerpt': 21, 'agreed': 0, 'disputed': 0}
✓ zad_al_maad.p60: {'masail': 11, 'aqwal': 33, 'snapped': 33, 'rejected_excerpt': 21, 'agreed': 8, 'disputed': 4, 'sabab': 0}
⏱ المهلة 2339ث: توقّفٌ نظيفٌ قبل zad_al_maad.p64 (أطول قطعة 1239ث)
تبقّى من كتاب الطهارة والصلاة: 18 قطعة
{'masail': 11, 'aqwal': 33, 'snapped': 33, 'rejected_excerpt': 21, 'agreed': 8, 'disputed': 4, 'sabab': 0, 'remaining': 18}
2026-10-27 19:05 zad-al-maad: استُخرج 3 قطعة وبقي 18 — يُستأنف في الشوط التالي
2026-10-27 19:05 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:faraid.b22taqrir.salat_on_non_prophets_independently: حكمان متناقضان لـ«قيل» من المصدر نفسه بلا وسم رواية/وجه: HARAM ≠ MAKRUH (qawl:faraid.b22taqrir.salat_on_non_prophets_independently.other, qawl:faraid.b22taqrir.salat_on_non_prophets_independently.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
