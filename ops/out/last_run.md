# خلاصةُ شوط 2026-10-27 06:46Z — الخطوة: books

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
2026-10-27 06:46 بدء hashiyat-al-bajuri-shanshuri: الأوراق 0–217 من AAlexandrina-101583
2026-10-27 06:46 hashiyat-al-bajuri-shanshuri: قُرئ 218 من 218 ورقة (هذا الشوط: 0)
✓ hashiyat-al-bajuri-shanshuri.jsonl: 218 صفحة ← 370 مقطعاً · 1 كتاباً
✓ hashiyat_al_bajuri_shanshuri.p85: {'masail': 2, 'aqwal': 4, 'snapped': 4, 'rejected_excerpt': 0, 'agreed': 1, 'disputed': 3, 'sabab': 0}
✓ hashiyat_al_bajuri_shanshuri.p89: {'masail': 6, 'aqwal': 10, 'snapped': 8, 'rejected_excerpt': 2, 'agreed': 5, 'disputed': 3, 'sabab': 0}
✓ hashiyat_al_bajuri_shanshuri.p94: {'masail': 7, 'aqwal': 15, 'snapped': 13, 'rejected_excerpt': 2, 'agreed': 10, 'disputed': 3, 'sabab': 0}
✓ hashiyat_al_bajuri_shanshuri.p111: {'masail': 9, 'aqwal': 18, 'snapped': 14, 'rejected_excerpt': 4, 'agreed': 11, 'disputed': 3, 'sabab': 0}
✓ hashiyat_al_bajuri_shanshuri.p115: {'masail': 12, 'aqwal': 24, 'snapped': 16, 'rejected_excerpt': 8, 'agreed': 11, 'disputed': 5, 'sabab': 0}
✓ hashiyat_al_bajuri_shanshuri.p119: {'masail': 15, 'aqwal': 34, 'snapped': 18, 'rejected_excerpt': 16, 'agreed': 13, 'disputed': 5, 'sabab': 0}
⏱ المهلة 2339ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p123 (أطول قطعة 544ث)
تبقّى من كتاب الفرائض: 22 قطعة
{'masail': 15, 'aqwal': 34, 'snapped': 18, 'rejected_excerpt': 16, 'agreed': 13, 'disputed': 5, 'sabab': 0, 'remaining': 22}
2026-10-27 07:18 hashiyat-al-bajuri-shanshuri: استُخرج 6 قطعة وبقي 22 — يُستأنف في الشوط التالي
2026-10-27 07:18 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 17338 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
  ⛔ 16 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 41 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 1 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 131 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 442 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:02bb18a359342ca1) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 846 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 201 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 20 — أوّلُها: masala:faraid.b115.divorce_in_terminal_illness_inheritance: المتغيّرُ var:faraid.b115.divorce_type يفرّق القائلين ولا يغيّر الحكم (THABIT) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
