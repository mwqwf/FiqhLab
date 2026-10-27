# خلاصةُ شوط 2026-10-27 19:58Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- → python -m fiqhlab_factory.curate autorank salah
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 720 ⇐ 720
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 720 ⇐ 720
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 720 ⇐ 720
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 9 كتاباً بلا خطأ شكل
2026-10-27 19:58 بدء zad-al-maad: الأوراق 48–133 من AAlexandrina-051321
2026-10-27 19:58 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 0)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p84: {'masail': 4, 'aqwal': 9, 'snapped': 9, 'rejected_excerpt': 9, 'agreed': 0, 'disputed': 0}
✓ zad_al_maad.p88: {'masail': 9, 'aqwal': 19, 'snapped': 18, 'rejected_excerpt': 10, 'agreed': 6, 'disputed': 3}
✓ zad_al_maad.p92: {'masail': 11, 'aqwal': 25, 'snapped': 24, 'rejected_excerpt': 10, 'agreed': 10, 'disputed': 5, 'sabab': 0}
⏱ المهلة 2340ث: توقّفٌ نظيفٌ قبل zad_al_maad.p96 (أطول قطعة 989ث)
تبقّى من كتاب الطهارة والصلاة: 10 قطعة
{'masail': 11, 'aqwal': 25, 'snapped': 24, 'rejected_excerpt': 10, 'agreed': 10, 'disputed': 5, 'sabab': 0, 'remaining': 10}
2026-10-27 20:22 zad-al-maad: استُخرج 3 قطعة وبقي 10 — يُستأنف في الشوط التالي
2026-10-27 20:22 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 23175 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
  ⛔ 17 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 50 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 2 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 228 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 681 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:01064248fa499f16) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 1085 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 440 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 14 — أوّلُها: masala:faraid.b12taqrir.meaning_of_al_in_alhamdulillah: المتغيّرُ var:faraid.b12taqrir.al_meaning يفرّق القائلين ولا يغيّر الحكم (THABIT) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
