# خلاصةُ شوط 2026-10-27 21:35Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- → python -m fiqhlab_factory.curate autorank salah
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 792 ⇐ 792
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 792 ⇐ 792
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 792 ⇐ 792
```
- لا كتابَ معلّقاً — السلسلةُ تنتقل إلى المسار الحرج (critical · salah · 34 بنداً)
سجلّ الكتب:
```
✓ books.json: 9 كتاباً بلا خطأ شكل
2026-10-27 21:35 بدء zad-al-maad: الأوراق 48–133 من AAlexandrina-051321
2026-10-27 21:35 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 0)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p128: {'masail': 2, 'aqwal': 7, 'snapped': 7, 'rejected_excerpt': 0, 'agreed': 7, 'disputed': 0}
✓ zad_al_maad.p132: {'masail': 5, 'aqwal': 21, 'snapped': 21, 'rejected_excerpt': 0, 'agreed': 21, 'disputed': 0}
تبقّى من كتاب الطهارة والصلاة: 0 قطعة
{'masail': 5, 'aqwal': 21, 'snapped': 21, 'rejected_excerpt': 0, 'agreed': 21, 'disputed': 0, 'remaining': 0}
✓ وُسم منجزاً: zad-al-maad
2026-10-27 21:45 zad-al-maad: أُدخل المخزن واستُخرج بابه كلُّه (108 مقطعاً من «كتاب الطهارة والصلاة» · 2 قطعة في هذا الشوط)
2026-10-27 21:45 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b100.travel_on_friday: حكمان متناقضان لـ«hanbali» من المصدر نفسه بلا وسم رواية/وجه: JAIZ ≠ LA_YAJUZ (qawl:salah.b100.travel_on_friday.hanbali, qawl:salah.b100.travel_on_friday.hanbali.2)
✗ masala:salah.b132.qasr_ahli_makkah_arafa: حكمان متناقضان لـ«hanbali» من المصدر نفسه بلا وسم رواية/وجه: JAIZ ≠ LA_YAJUZ (qawl:salah.b132.qasr_ahli_makkah_arafa.hanbali, qawl:salah.b132.qasr_ahli_makkah_arafa.hanbali.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
