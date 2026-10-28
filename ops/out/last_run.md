# خلاصةُ شوط 2026-10-28 15:23Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- → python -m fiqhlab_factory.curate autorank salah
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 834 ⇐ 834
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 834 ⇐ 834
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 834 ⇐ 834
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 9 كتاباً بلا خطأ شكل
2026-10-28 15:23 بدء zad-al-maad: الأوراق 48–133 من AAlexandrina-051321
2026-10-28 15:23 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 0)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p104ikhtiyar: {'masail': 4, 'aqwal': 10, 'snapped': 9, 'rejected_excerpt': 7, 'agreed': 2, 'disputed': 1, 'ikhtiyar': 1, 'sabab': 1}
✓ zad_al_maad.p108ikhtiyar: {'masail': 6, 'aqwal': 18, 'snapped': 17, 'rejected_excerpt': 14, 'agreed': 3, 'disputed': 1, 'ikhtiyar': 2, 'sabab': 2}
✓ zad_al_maad.p112ikhtiyar: {'masail': 8, 'aqwal': 24, 'snapped': 23, 'rejected_excerpt': 18, 'agreed': 5, 'disputed': 1, 'ikhtiyar': 2, 'sabab': 3}
⏱ المهلة 2339ث: توقّفٌ نظيفٌ قبل zad_al_maad.p116ikhtiyar (أطول قطعة 704ث)
تبقّى من كتاب الطهارة والصلاة: 5 قطعة
{'masail': 8, 'aqwal': 24, 'snapped': 23, 'rejected_excerpt': 18, 'agreed': 5, 'disputed': 1, 'ikhtiyar': 2, 'sabab': 3, 'remaining': 5}
2026-10-28 15:56 zad-al-maad: استُخرج 3 قطعة وبقي 5 — يُستأنف في الشوط التالي
2026-10-28 15:56 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b80ikhtiyar.idtija_bad_sunnat_fajr: حكمان متناقضان لـ«طائفة من الفقهاء» من المصدر نفسه بلا وسم رواية/وجه: MAKRUH ≠ MANDUB (qawl:salah.b80ikhtiyar.idtija_bad_sunnat_fajr.other, qawl:salah.b80ikhtiyar.idtija_bad_sunnat_fajr.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
