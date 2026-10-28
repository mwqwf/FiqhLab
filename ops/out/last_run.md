# خلاصةُ شوط 2026-10-28 17:29Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- → python -m fiqhlab_factory.curate autorank salah
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 2 قولاً
  qawl:salah.b132ikhtiyar.qasr_ahl_makkah_arafah.hanbali ⇐ riwaya · آليّاً من نصّ الصفحة «احدي الروايات» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
  qawl:salah.b132ikhtiyar.qasr_ahl_makkah_arafah.hanbali.2 ⇐ riwaya · آليّاً من نصّ الصفحة «الروايه الاخري» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)
✓ التصحيح: نُقل 0 قولاً · تقاعد 0 مكرَّراً · 0 مسألةً مدموجة · 2 رتبةً في المذهب · 0 متغيّراً مفكوكاً
✓ سؤالُ القيمة: 0 نصَّ سؤالٍ أُعيد · 0 قولاً أُعيد ترميزه · 0 أُسقط · 0 مسألةً حُجبت (value_question:held)
✓ قيمةُ الجواب: 0 قولاً · 0 نصَّ قيمةٍ صُحّح · 0 مسألةً رُفع حجبُها
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 854 ⇐ 854
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 854 ⇐ 854
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 854 ⇐ 854
```
- لا كتابَ معلّقاً — السلسلةُ تنتقل إلى المسار الحرج (critical · salah · 41 بنداً)
سجلّ الكتب:
```
✓ books.json: 9 كتاباً بلا خطأ شكل
2026-10-28 17:29 بدء zad-al-maad: الأوراق 48–133 من AAlexandrina-051321
2026-10-28 17:29 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 0)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p132ikhtiyar: {'masail': 4, 'aqwal': 14, 'snapped': 14, 'rejected_excerpt': 0, 'agreed': 12, 'disputed': 2, 'ikhtiyar': 4}
تبقّى من كتاب الطهارة والصلاة: 0 قطعة
{'masail': 4, 'aqwal': 14, 'snapped': 14, 'rejected_excerpt': 0, 'agreed': 12, 'disputed': 2, 'ikhtiyar': 4, 'remaining': 0}
✓ وُسم منجزاً: zad-al-maad
2026-10-28 17:41 zad-al-maad: أُدخل المخزن واستُخرج بابه كلُّه (108 مقطعاً من «كتاب الطهارة والصلاة» · 1 قطعة في هذا الشوط)
2026-10-28 17:41 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b80ikhtiyar.idtija_bad_sunnat_fajr: حكمان متناقضان لـ«طائفة من الفقهاء» من المصدر نفسه بلا وسم رواية/وجه: MAKRUH ≠ MANDUB (qawl:salah.b80ikhtiyar.idtija_bad_sunnat_fajr.other, qawl:salah.b80ikhtiyar.idtija_bad_sunnat_fajr.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
