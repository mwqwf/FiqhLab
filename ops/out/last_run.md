# خلاصةُ شوط 2026-10-28 13:09Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- → python -m fiqhlab_factory.curate autorank salah
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 763 ⇐ 763
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 763 ⇐ 763
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 763 ⇐ 763
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 9 كتاباً بلا خطأ شكل
2026-10-28 13:09 بدء zad-al-maad: الأوراق 48–133 من AAlexandrina-051321
2026-10-28 13:09 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 0)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p72ikhtiyar: {'masail': 3, 'aqwal': 14, 'snapped': 13, 'rejected_excerpt': 1, 'agreed': 11, 'disputed': 2, 'sabab': 1}
✓ zad_al_maad.p76ikhtiyar: {'masail': 5, 'aqwal': 20, 'snapped': 19, 'rejected_excerpt': 1, 'agreed': 15, 'disputed': 4, 'sabab': 1, 'ikhtiyar': 3}
⏱ المهلة 2340ث: توقّفٌ نظيفٌ قبل zad_al_maad.p80ikhtiyar (أطول قطعة 918ث)
تبقّى من كتاب الطهارة والصلاة: 14 قطعة
{'masail': 5, 'aqwal': 20, 'snapped': 19, 'rejected_excerpt': 1, 'agreed': 15, 'disputed': 4, 'sabab': 1, 'ikhtiyar': 3, 'remaining': 14}
2026-10-28 13:33 zad-al-maad: استُخرج 2 قطعة وبقي 14 — يُستأنف في الشوط التالي
2026-10-28 13:33 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 25029 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
