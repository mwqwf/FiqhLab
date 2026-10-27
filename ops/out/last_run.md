# خلاصةُ شوط 2026-10-27 19:09Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- ⚠️ خطّ الكتب لم يكتمل (حصة أو مهلة) — يُستأنف
- → python -m fiqhlab_factory.curate autorank salah
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 674 ⇐ 674
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 674 ⇐ 674
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
شطر 1:
```
✓ مصالحةُ الطابور (zakat): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 674 ⇐ 674
```
شطر 2:
```
✓ books.json: 9 كتاباً بلا خطأ شكل
2026-10-27 19:09 بدء zad-al-maad: الأوراق 48–133 من AAlexandrina-051321
2026-10-27 19:09 zad-al-maad: قُرئ 86 من 86 ورقة (هذا الشوط: 0)
✓ zad-al-maad.jsonl: 86 صفحة ← 108 مقطعاً · 1 كتاباً
✓ zad_al_maad.p64: {'masail': 2, 'aqwal': 4, 'snapped': 4, 'rejected_excerpt': 0, 'agreed': 2, 'disputed': 2, 'sabab': 1}
✓ zad_al_maad.p68: {'masail': 4, 'aqwal': 8, 'snapped': 8, 'rejected_excerpt': 0, 'agreed': 5, 'disputed': 3, 'sabab': 1}
✓ zad_al_maad.p72: {'masail': 7, 'aqwal': 17, 'snapped': 17, 'rejected_excerpt': 0, 'agreed': 9, 'disputed': 8, 'sabab': 2}
✓ zad_al_maad.p76: {'masail': 11, 'aqwal': 25, 'snapped': 25, 'rejected_excerpt': 5, 'agreed': 12, 'disputed': 8, 'sabab': 2}
✓ zad_al_maad.p80: {'masail': 14, 'aqwal': 35, 'snapped': 35, 'rejected_excerpt': 5, 'agreed': 19, 'disputed': 11, 'sabab': 3}
Traceback (most recent call last):
KeyboardInterrupt
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 22744 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
  ⛔ 17 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 47 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 1 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 218 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 660 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:01064248fa499f16) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 1064 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 419 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 12 — أوّلُها: masala:faraid.b12taqrir.meaning_of_al_in_alhamdulillah: المتغيّرُ var:faraid.b12taqrir.al_meaning يفرّق القائلين ولا يغيّر الحكم (THABIT) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
