# خلاصةُ شوط 2026-10-27 11:40Z — الخطوة: books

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
- لا كتابَ معلّقاً — السلسلةُ تنتقل إلى استخراج: pack=zakat kitab=كتاب الزكاة remaining=15 
سجلّ الكتب:
```
✓ books.json: 8 كتاباً بلا خطأ شكل
2026-10-27 11:40 بدء hashiyat-al-bajuri-shanshuri: الأوراق 0–217 من AAlexandrina-101583
2026-10-27 11:41 hashiyat-al-bajuri-shanshuri: قُرئ 218 من 218 ورقة (هذا الشوط: 0)
✓ hashiyat-al-bajuri-shanshuri.jsonl: 218 صفحة ← 370 مقطعاً · 1 كتاباً
✓ hashiyat_al_bajuri_shanshuri.p212: {'masail': 4, 'aqwal': 7, 'snapped': 5, 'rejected_excerpt': 2, 'agreed': 5, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p218: {'masail': 4, 'aqwal': 7, 'snapped': 5, 'rejected_excerpt': 2, 'agreed': 5, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p225: {'masail': 7, 'aqwal': 11, 'snapped': 9, 'rejected_excerpt': 2, 'agreed': 9, 'disputed': 0}
تبقّى من كتاب الفرائض: 0 قطعة
{'masail': 7, 'aqwal': 11, 'snapped': 9, 'rejected_excerpt': 2, 'agreed': 9, 'disputed': 0, 'remaining': 0}
✓ وُسم منجزاً: hashiyat-al-bajuri-shanshuri
2026-10-27 11:57 hashiyat-al-bajuri-shanshuri: أُدخل المخزن واستُخرج بابه كلُّه (370 مقطعاً من «كتاب الفرائض» · 3 قطعة في هذا الشوط)
2026-10-27 11:57 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✗ text:faraid.b208.dhawi_al_arham_inheritance_method.q.ar: لفظ ترجيح في نص لا يملكه قول R3+ (INV-03)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
