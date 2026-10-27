# خلاصةُ شوط 2026-10-27 20:31Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:hashiyat-al-bajuri-shanshuri > كتاب الفرائض (حزمة faraid) على 3 شطر
- انتهى الاستخراج — قطع src:hashiyat-al-bajuri-shanshuri في faraid: 87
- → python -m fiqhlab_factory.repair values faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 2 قولاً
  qawl:salah.b100.travel_on_friday.shafii.2 ⇐ qawl · آليّاً من نصّ الصفحة «فيه قولان» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
  qawl:salah.b100.travel_on_friday.shafii.3 ⇐ qawl · آليّاً من نصّ الصفحة «فيه قولان» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
✓ التصحيح: نُقل 0 قولاً · تقاعد 0 مكرَّراً · 0 مسألةً مدموجة · 2 رتبةً في المذهب · 0 متغيّراً مفكوكاً
✓ سؤالُ القيمة: 0 نصَّ سؤالٍ أُعيد · 0 قولاً أُعيد ترميزه · 0 أُسقط · 0 مسألةً حُجبت (value_question:held)
✓ قيمةُ الجواب: 0 قولاً · 0 نصَّ قيمةٍ صُحّح · 0 مسألةً رُفع حجبُها
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 731 ⇐ 731
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 731 ⇐ 731
```
- الشوطُ التالي في السلسلة: kitab=كتاب الفرائض remaining=10 
شطر 0:
```
✓ hashiyat_al_bajuri_shanshuri.p69taqrir: {'masail': 2, 'aqwal': 4, 'snapped': 4, 'rejected_excerpt': 4, 'agreed': 0, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p75taqrir: {'masail': 5, 'aqwal': 8, 'snapped': 7, 'rejected_excerpt': 6, 'agreed': 2, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p81taqrir: {'masail': 8, 'aqwal': 14, 'snapped': 13, 'rejected_excerpt': 6, 'agreed': 5, 'disputed': 3, 'sabab': 0}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p87taqrir (أطول قطعة 1527ث)
تبقّى من كتاب الفرائض: 10 قطعة
{'masail': 8, 'aqwal': 14, 'snapped': 13, 'rejected_excerpt': 6, 'agreed': 5, 'disputed': 3, 'sabab': 0, 'remaining': 10}
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 731 ⇐ 731
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 9 كتاباً بلا خطأ شكل
2026-10-27 20:31 بدء zad-al-maad: الأوراق 48–133 من AAlexandrina-051321
2026-10-27 20:31 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 0)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p96: {'masail': 1, 'aqwal': 2, 'snapped': 2, 'rejected_excerpt': 0, 'agreed': 1, 'disputed': 1}
✓ zad_al_maad.p100: {'masail': 5, 'aqwal': 22, 'snapped': 20, 'rejected_excerpt': 2, 'agreed': 16, 'disputed': 4}
✓ zad_al_maad.p104: {'masail': 11, 'aqwal': 35, 'snapped': 33, 'rejected_excerpt': 2, 'agreed': 25, 'disputed': 8, 'sabab': 2}
⏱ المهلة 2340ث: توقّفٌ نظيفٌ قبل zad_al_maad.p108 (أطول قطعة 870ث)
تبقّى من كتاب الطهارة والصلاة: 7 قطعة
{'masail': 11, 'aqwal': 35, 'snapped': 33, 'rejected_excerpt': 2, 'agreed': 25, 'disputed': 8, 'sabab': 2, 'remaining': 7}
2026-10-27 20:59 zad-al-maad: استُخرج 3 قطعة وبقي 7 — يُستأنف في الشوط التالي
2026-10-27 20:59 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b100.travel_on_friday: حكمان متناقضان لـ«hanbali» من المصدر نفسه بلا وسم رواية/وجه: JAIZ ≠ LA_YAJUZ (qawl:salah.b100.travel_on_friday.hanbali, qawl:salah.b100.travel_on_friday.hanbali.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
