# خلاصةُ شوط 2026-10-27 11:10Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- → python -m fiqhlab_factory.curate autorank salah
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 0 قولاً
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 8 كتاباً بلا خطأ شكل
2026-10-27 11:10 بدء hashiyat-al-bajuri-shanshuri: الأوراق 0–217 من AAlexandrina-101583
2026-10-27 11:10 hashiyat-al-bajuri-shanshuri: قُرئ 218 من 218 ورقة (هذا الشوط: 0)
✓ hashiyat-al-bajuri-shanshuri.jsonl: 218 صفحة ← 370 مقطعاً · 1 كتاباً
✓ hashiyat_al_bajuri_shanshuri.p183: {'masail': 1, 'aqwal': 2, 'snapped': 2, 'rejected_excerpt': 0, 'agreed': 2, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p188: {'masail': 5, 'aqwal': 12, 'snapped': 11, 'rejected_excerpt': 4, 'agreed': 6, 'disputed': 2}
✓ hashiyat_al_bajuri_shanshuri.p195: {'masail': 9, 'aqwal': 23, 'snapped': 22, 'rejected_excerpt': 8, 'agreed': 11, 'disputed': 4}
✓ hashiyat_al_bajuri_shanshuri.p203: {'masail': 12, 'aqwal': 31, 'snapped': 22, 'rejected_excerpt': 16, 'agreed': 11, 'disputed': 4}
✓ hashiyat_al_bajuri_shanshuri.p208: {'masail': 15, 'aqwal': 38, 'snapped': 26, 'rejected_excerpt': 19, 'agreed': 14, 'disputed': 5}
⏱ المهلة 2339ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p212 (أطول قطعة 692ث)
تبقّى من كتاب الفرائض: 3 قطعة
{'masail': 15, 'aqwal': 38, 'snapped': 26, 'rejected_excerpt': 19, 'agreed': 14, 'disputed': 5, 'remaining': 3}
2026-10-27 11:38 hashiyat-al-bajuri-shanshuri: استُخرج 5 قطعة وبقي 3 — يُستأنف في الشوط التالي
2026-10-27 11:38 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✗ text:faraid.b208.dhawi_al_arham_inheritance_method.q.ar: لفظ ترجيح في نص لا يملكه قول R3+ (INV-03)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
