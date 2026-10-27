# خلاصةُ شوط 2026-10-27 21:02Z — الخطوة: books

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
شطر 1:
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 763 ⇐ 763
```
شطر 2:
```
✓ books.json: 9 كتاباً بلا خطأ شكل
2026-10-27 21:02 بدء zad-al-maad: الأوراق 48–133 من AAlexandrina-051321
2026-10-27 21:02 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 0)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p108: {'masail': 2, 'aqwal': 7, 'snapped': 7, 'rejected_excerpt': 0, 'agreed': 7, 'disputed': 0, 'sabab': 1}
✓ zad_al_maad.p112: {'masail': 5, 'aqwal': 14, 'snapped': 14, 'rejected_excerpt': 0, 'agreed': 14, 'disputed': 0, 'sabab': 2}
✓ zad_al_maad.p116: {'masail': 7, 'aqwal': 20, 'snapped': 20, 'rejected_excerpt': 0, 'agreed': 20, 'disputed': 0, 'sabab': 2}
✓ zad_al_maad.p120: {'masail': 11, 'aqwal': 29, 'snapped': 29, 'rejected_excerpt': 0, 'agreed': 29, 'disputed': 0, 'sabab': 2}
✓ zad_al_maad.p124: {'masail': 12, 'aqwal': 34, 'snapped': 34, 'rejected_excerpt': 4, 'agreed': 29, 'disputed': 1, 'sabab': 2}
⏱ المهلة 2339ث: توقّفٌ نظيفٌ قبل zad_al_maad.p128 (أطول قطعة 468ث)
تبقّى من كتاب الطهارة والصلاة: 2 قطعة
{'masail': 12, 'aqwal': 34, 'snapped': 34, 'rejected_excerpt': 4, 'agreed': 29, 'disputed': 1, 'sabab': 2, 'remaining': 2}
2026-10-27 21:33 zad-al-maad: استُخرج 5 قطعة وبقي 2 — يُستأنف في الشوط التالي
2026-10-27 21:33 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 23985 كياناً صحيحاً، والمعرّفات ثابتة
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
  ⛔ 18 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 63 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 2 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 257 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 741 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:00446dc9126102ed) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 1145 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 500 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 19 — أوّلُها: masala:faraid.b109taqrir.ijtema_jihatay_fard: المتغيّرُ var:faraid.b109taqrir.mode يفرّق القائلين ولا يغيّر الحكم (THABIT) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
