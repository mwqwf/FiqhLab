# خلاصةُ شوط 2026-10-28 11:45Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- → python -m fiqhlab_factory.curate autorank salah
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 1 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 761 ⇐ 760
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 760 ⇐ 760
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 760 ⇐ 760
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 9 كتاباً بلا خطأ شكل
2026-10-28 11:45 بدء zad-al-maad: الأوراق 48–133 من AAlexandrina-051321
2026-10-28 11:45 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 0)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p56ikhtiyar: {'masail': 2, 'aqwal': 8, 'snapped': 8, 'rejected_excerpt': 8, 'agreed': 0, 'disputed': 0}
✓ zad_al_maad.p60ikhtiyar: {'masail': 7, 'aqwal': 19, 'snapped': 19, 'rejected_excerpt': 8, 'agreed': 9, 'disputed': 2, 'ikhtiyar': 2, 'sabab': 1}
⏱ المهلة 2340ث: توقّفٌ نظيفٌ قبل zad_al_maad.p64ikhtiyar (أطول قطعة 1483ث)
تبقّى من كتاب الطهارة والصلاة: 18 قطعة
{'masail': 7, 'aqwal': 19, 'snapped': 19, 'rejected_excerpt': 8, 'agreed': 9, 'disputed': 2, 'ikhtiyar': 2, 'sabab': 1, 'remaining': 18}
2026-10-28 12:11 zad-al-maad: استُخرج 2 قطعة وبقي 18 — يُستأنف في الشوط التالي
2026-10-28 12:11 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 24836 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
