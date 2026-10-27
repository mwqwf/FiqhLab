# خلاصةُ شوط 2026-10-27 02:20Z — الخطوة: books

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
2026-10-27 02:20 بدء hashiyat-al-bajuri-shanshuri: الأوراق 0–217 من AAlexandrina-101583
2026-10-27 02:20 hashiyat-al-bajuri-shanshuri: قُرئ 218 من 218 ورقة (هذا الشوط: 0)
✓ hashiyat-al-bajuri-shanshuri.jsonl: 218 صفحة ← 370 مقطعاً · 1 كتاباً
✓ hashiyat_al_bajuri_shanshuri.p24: {'masail': 2, 'aqwal': 3, 'snapped': 3, 'rejected_excerpt': 3, 'agreed': 0, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p28: {'masail': 5, 'aqwal': 9, 'snapped': 8, 'rejected_excerpt': 4, 'agreed': 5, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p32: {'masail': 7, 'aqwal': 11, 'snapped': 10, 'rejected_excerpt': 4, 'agreed': 7, 'disputed': 0}
⏱ المهلة 899ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p36 (أطول قطعة 339ث)
تبقّى من كتاب الفرائض: 40 قطعة
{'masail': 7, 'aqwal': 11, 'snapped': 10, 'rejected_excerpt': 4, 'agreed': 7, 'disputed': 0, 'remaining': 40}
2026-10-27 02:30 hashiyat-al-bajuri-shanshuri: استُخرج 3 قطعة وبقي 40 — يُستأنف في الشوط التالي
2026-10-27 02:30 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 16494 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
  ⛔ 11 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 25 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 1 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 97 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 377 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:02bb18a359342ca1) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 781 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 136 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 16 — أوّلُها: masala:faraid.b115.divorce_in_terminal_illness_inheritance: المتغيّرُ var:faraid.b115.divorce_type يفرّق القائلين ولا يغيّر الحكم (THABIT) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
