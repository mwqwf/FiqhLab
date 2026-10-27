# خلاصةُ شوط 2026-10-27 17:58Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- → python -m fiqhlab_factory.curate autorank salah
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 609 ⇐ 609
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 609 ⇐ 609
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 609 ⇐ 609
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ 118 (8ث · gemini-3.1-flash-lite)
✗ الورقة 119 · gemini-3.1-flash-lite · مفتاح 39 بعد 2ث: HTTP 503
✓ 119 (9ث · gemini-3.1-flash-lite)
✓ 120 (15ث · gemini-3.1-flash-lite)
✓ 121 (17ث · gemini-3.1-flash-lite)
✓ 122 (17ث · gemini-3.1-flash-lite)
✓ 123 (28ث · gemini-3.1-flash-lite)
✗ الورقة 124 · gemini-3.1-flash-lite · مفتاح 40 بعد 2ث: HTTP 503
✓ 124 (11ث · gemini-3.1-flash-lite)
✓ 125 (9ث · gemini-3.1-flash-lite)
✗ الورقة 126 · gemini-3.1-flash-lite · مفتاح 41 بعد 2ث: HTTP 503
✓ 126 (7ث · gemini-3.1-flash-lite)
✗ الورقة 127 · gemini-3.1-flash-lite · مفتاح 42 بعد 2ث: HTTP 503
✗ الورقة 127 · gemini-3.1-flash-lite · مفتاح 0 بعد 3ث: HTTP 503
✓ 127 (59ث · gemini-3.1-flash-lite)
✓ 128 (7ث · gemini-3.1-flash-lite)
✓ 129 (12ث · gemini-3.1-flash-lite)
✗ الورقة 130 · gemini-3.1-flash-lite · مفتاح 1 بعد 2ث: HTTP 503
✓ 130 (30ث · gemini-3.1-flash-lite)
✓ 131 (9ث · gemini-3.1-flash-lite)
✓ 132 (10ث · gemini-3.1-flash-lite)
✓ 133 (9ث · gemini-3.1-flash-lite)
2026-10-27 18:26 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 86)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p48: {'masail': 4, 'aqwal': 5, 'snapped': 3, 'rejected_excerpt': 2, 'agreed': 3, 'disputed': 0}
⏱ المهلة 624ث: توقّفٌ نظيفٌ قبل zad_al_maad.p52 (أطول قطعة 311ث)
تبقّى من كتاب الطهارة والصلاة: 21 قطعة
{'masail': 4, 'aqwal': 5, 'snapped': 3, 'rejected_excerpt': 2, 'agreed': 3, 'disputed': 0, 'remaining': 21}
2026-10-27 18:31 zad-al-maad: استُخرج 1 قطعة وبقي 21 — يُستأنف في الشوط التالي
2026-10-27 18:31 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 21556 كياناً صحيحاً، والمعرّفات ثابتة
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
  ⛔ 6 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 22 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 1 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 183 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 565 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:0159f505f53ef287) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 969 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 324 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 5 — أوّلُها: masala:faraid.b18taqrir.ikhtilaf_thalathat_abid_fi_ada: المتغيّرُ var:faraid.b18taqrir.tariq_ashab يفرّق القائلين ولا يغيّر الحكم (JAIZ) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
