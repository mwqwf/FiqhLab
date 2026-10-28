# خلاصةُ شوط 2026-10-28 14:55Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- → python -m fiqhlab_factory.curate autorank salah
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 4 قولاً
  qawl:salah.b100ikhtiyar.safar_yawm_al_jumuah.hanbali ⇐ riwaya · آليّاً من نصّ الصفحة «روايات منصوصات» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
  qawl:salah.b100ikhtiyar.safar_yawm_al_jumuah.hanbali.2 ⇐ riwaya · آليّاً من نصّ الصفحة «روايات منصوصات» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
  qawl:salah.b100ikhtiyar.safar_yawm_al_jumuah.shafii.2 ⇐ qawl · آليّاً من نصّ الصفحة «فيه قولان» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
  qawl:salah.b100ikhtiyar.safar_yawm_al_jumuah.shafii.3 ⇐ qawl · آليّاً من نصّ الصفحة «فيه قولان» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
✓ التصحيح: نُقل 0 قولاً · تقاعد 0 مكرَّراً · 0 مسألةً مدموجة · 4 رتبةً في المذهب · 0 متغيّراً مفكوكاً
✓ سؤالُ القيمة: 0 نصَّ سؤالٍ أُعيد · 0 قولاً أُعيد ترميزه · 0 أُسقط · 0 مسألةً حُجبت (value_question:held)
✓ قيمةُ الجواب: 0 قولاً · 0 نصَّ قيمةٍ صُحّح · 0 مسألةً رُفع حجبُها
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 808 ⇐ 808
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 808 ⇐ 808
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 808 ⇐ 808
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 9 كتاباً بلا خطأ شكل
2026-10-28 14:55 بدء zad-al-maad: الأوراق 48–133 من AAlexandrina-051321
2026-10-28 14:55 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 0)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p96ikhtiyar: {'masail': 2, 'aqwal': 4, 'snapped': 4, 'rejected_excerpt': 0, 'agreed': 4, 'disputed': 0, 'ikhtiyar': 1}
✓ zad_al_maad.p100ikhtiyar: {'masail': 7, 'aqwal': 29, 'snapped': 25, 'rejected_excerpt': 4, 'agreed': 21, 'disputed': 4, 'ikhtiyar': 3}
⏱ المهلة 2339ث: توقّفٌ نظيفٌ قبل zad_al_maad.p104ikhtiyar (أطول قطعة 1183ث)
تبقّى من كتاب الطهارة والصلاة: 8 قطعة
{'masail': 7, 'aqwal': 29, 'snapped': 25, 'rejected_excerpt': 4, 'agreed': 21, 'disputed': 4, 'ikhtiyar': 3, 'remaining': 8}
2026-10-28 15:18 zad-al-maad: استُخرج 2 قطعة وبقي 8 — يُستأنف في الشوط التالي
2026-10-28 15:18 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b80ikhtiyar.idtija_bad_sunnat_fajr: حكمان متناقضان لـ«طائفة من الفقهاء» من المصدر نفسه بلا وسم رواية/وجه: MAKRUH ≠ MANDUB (qawl:salah.b80ikhtiyar.idtija_bad_sunnat_fajr.other, qawl:salah.b80ikhtiyar.idtija_bad_sunnat_fajr.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
