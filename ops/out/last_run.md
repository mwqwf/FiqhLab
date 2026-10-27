# خلاصةُ شوط 2026-10-27 10:31Z — الخطوة: books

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
2026-10-27 10:31 بدء hashiyat-al-bajuri-shanshuri: الأوراق 0–217 من AAlexandrina-101583
2026-10-27 10:31 hashiyat-al-bajuri-shanshuri: قُرئ 218 من 218 ورقة (هذا الشوط: 0)
✓ hashiyat-al-bajuri-shanshuri.jsonl: 218 صفحة ← 370 مقطعاً · 1 كتاباً
✓ hashiyat_al_bajuri_shanshuri.p147: {'masail': 3, 'aqwal': 5, 'snapped': 4, 'rejected_excerpt': 1, 'agreed': 1, 'disputed': 3}
✓ hashiyat_al_bajuri_shanshuri.p151: {'masail': 4, 'aqwal': 8, 'snapped': 5, 'rejected_excerpt': 3, 'agreed': 2, 'disputed': 3}
✓ hashiyat_al_bajuri_shanshuri.p155: {'masail': 7, 'aqwal': 11, 'snapped': 6, 'rejected_excerpt': 5, 'agreed': 3, 'disputed': 3}
✓ hashiyat_al_bajuri_shanshuri.p160: {'masail': 8, 'aqwal': 15, 'snapped': 9, 'rejected_excerpt': 6, 'agreed': 6, 'disputed': 3}
✓ hashiyat_al_bajuri_shanshuri.p164: {'masail': 10, 'aqwal': 17, 'snapped': 10, 'rejected_excerpt': 7, 'agreed': 7, 'disputed': 3}
✓ hashiyat_al_bajuri_shanshuri.p170: {'masail': 12, 'aqwal': 19, 'snapped': 12, 'rejected_excerpt': 7, 'agreed': 9, 'disputed': 3}
✓ hashiyat_al_bajuri_shanshuri.p174: {'masail': 13, 'aqwal': 21, 'snapped': 14, 'rejected_excerpt': 7, 'agreed': 11, 'disputed': 3}
✓ hashiyat_al_bajuri_shanshuri.p179: {'masail': 14, 'aqwal': 23, 'snapped': 16, 'rejected_excerpt': 7, 'agreed': 13, 'disputed': 3}
⏱ المهلة 2339ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p183 (أطول قطعة 531ث)
تبقّى من كتاب الفرائض: 8 قطعة
{'masail': 14, 'aqwal': 23, 'snapped': 16, 'rejected_excerpt': 7, 'agreed': 13, 'disputed': 3, 'remaining': 8}
2026-10-27 11:00 hashiyat-al-bajuri-shanshuri: استُخرج 8 قطعة وبقي 8 — يُستأنف في الشوط التالي
2026-10-27 11:00 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 17837 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
  ⛔ 17 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 46 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 1 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 149 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 475 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:02bb18a359342ca1) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 879 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 234 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 20 — أوّلُها: masala:faraid.b115.divorce_in_terminal_illness_inheritance: المتغيّرُ var:faraid.b115.divorce_type يفرّق القائلين ولا يغيّر الحكم (THABIT) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
