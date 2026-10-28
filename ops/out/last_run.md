# خلاصةُ شوط 2026-10-28 10:56Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- ⚠️ خطّ الكتب لم يكتمل (حصة أو مهلة) — يُستأنف
- → python -m fiqhlab_factory.curate autorank salah
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 804 ⇐ 804
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 804 ⇐ 804
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 804 ⇐ 804
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 9 كتاباً بلا خطأ شكل
2026-10-28 10:56 بدء zad-al-maad: الأوراق 48–133 من AAlexandrina-051321
2026-10-28 10:56 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 0)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p48ikhtiyar: {'masail': 5, 'aqwal': 6, 'snapped': 6, 'rejected_excerpt': 5, 'agreed': 1, 'disputed': 0, 'ikhtiyar': 1}
✓ zad_al_maad.p52ikhtiyar: {'masail': 9, 'aqwal': 15, 'snapped': 15, 'rejected_excerpt': 5, 'agreed': 8, 'disputed': 2, 'ikhtiyar': 5}
Traceback (most recent call last):
KeyboardInterrupt
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 24672 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
