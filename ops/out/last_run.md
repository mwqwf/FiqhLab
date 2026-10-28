# خلاصةُ شوط 2026-10-28 14:27Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- → python -m fiqhlab_factory.curate autorank salah
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 800 ⇐ 800
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 800 ⇐ 800
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 800 ⇐ 800
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 9 كتاباً بلا خطأ شكل
2026-10-28 14:27 بدء zad-al-maad: الأوراق 48–133 من AAlexandrina-051321
2026-10-28 14:27 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 0)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p88ikhtiyar: {'masail': 4, 'aqwal': 9, 'snapped': 9, 'rejected_excerpt': 8, 'agreed': 0, 'disputed': 1, 'ikhtiyar': 1}
✓ zad_al_maad.p92ikhtiyar: {'masail': 7, 'aqwal': 16, 'snapped': 16, 'rejected_excerpt': 8, 'agreed': 5, 'disputed': 3, 'ikhtiyar': 4, 'sabab': 0}
⏱ المهلة 2339ث: توقّفٌ نظيفٌ قبل zad_al_maad.p96ikhtiyar (أطول قطعة 1293ث)
تبقّى من كتاب الطهارة والصلاة: 10 قطعة
{'masail': 7, 'aqwal': 16, 'snapped': 16, 'rejected_excerpt': 8, 'agreed': 5, 'disputed': 3, 'ikhtiyar': 4, 'sabab': 0, 'remaining': 10}
2026-10-28 14:51 zad-al-maad: استُخرج 2 قطعة وبقي 10 — يُستأنف في الشوط التالي
2026-10-28 14:51 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b80ikhtiyar.idtija_bad_sunnat_fajr: حكمان متناقضان لـ«طائفة من الفقهاء» من المصدر نفسه بلا وسم رواية/وجه: MAKRUH ≠ MANDUB (qawl:salah.b80ikhtiyar.idtija_bad_sunnat_fajr.other, qawl:salah.b80ikhtiyar.idtija_bad_sunnat_fajr.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
