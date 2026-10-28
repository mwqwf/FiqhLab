# خلاصةُ شوط 2026-10-28 16:59Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- → python -m fiqhlab_factory.curate autorank salah
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 852 ⇐ 852
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 852 ⇐ 852
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 852 ⇐ 852
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 9 كتاباً بلا خطأ شكل
2026-10-28 16:59 بدء zad-al-maad: الأوراق 48–133 من AAlexandrina-051321
2026-10-28 16:59 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 0)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p124ikhtiyar: {'masail': 1, 'aqwal': 6, 'snapped': 6, 'rejected_excerpt': 6, 'agreed': 0, 'disputed': 0, 'sabab': 0}
✓ zad_al_maad.p128ikhtiyar: {'masail': 4, 'aqwal': 15, 'snapped': 15, 'rejected_excerpt': 6, 'agreed': 4, 'disputed': 5, 'sabab': 0, 'ikhtiyar': 2}
⏱ المهلة 2340ث: توقّفٌ نظيفٌ قبل zad_al_maad.p132ikhtiyar (أطول قطعة 996ث)
تبقّى من كتاب الطهارة والصلاة: 1 قطعة
{'masail': 4, 'aqwal': 15, 'snapped': 15, 'rejected_excerpt': 6, 'agreed': 4, 'disputed': 5, 'sabab': 0, 'ikhtiyar': 2, 'remaining': 1}
2026-10-28 17:25 zad-al-maad: استُخرج 2 قطعة وبقي 1 — يُستأنف في الشوط التالي
2026-10-28 17:25 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b80ikhtiyar.idtija_bad_sunnat_fajr: حكمان متناقضان لـ«طائفة من الفقهاء» من المصدر نفسه بلا وسم رواية/وجه: MAKRUH ≠ MANDUB (qawl:salah.b80ikhtiyar.idtija_bad_sunnat_fajr.other, qawl:salah.b80ikhtiyar.idtija_bad_sunnat_fajr.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
