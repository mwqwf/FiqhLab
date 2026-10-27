# خلاصةُ شوط 2026-10-27 07:26Z — الخطوة: books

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
2026-10-27 07:26 بدء hashiyat-al-bajuri-shanshuri: الأوراق 0–217 من AAlexandrina-101583
2026-10-27 07:26 hashiyat-al-bajuri-shanshuri: قُرئ 218 من 218 ورقة (هذا الشوط: 0)
✓ hashiyat-al-bajuri-shanshuri.jsonl: 218 صفحة ← 370 مقطعاً · 1 كتاباً
✓ hashiyat_al_bajuri_shanshuri.p123: {'masail': 3, 'aqwal': 5, 'snapped': 4, 'rejected_excerpt': 1, 'agreed': 4, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p127: {'masail': 6, 'aqwal': 12, 'snapped': 9, 'rejected_excerpt': 3, 'agreed': 8, 'disputed': 1}
✓ hashiyat_al_bajuri_shanshuri.p131: {'masail': 8, 'aqwal': 17, 'snapped': 13, 'rejected_excerpt': 4, 'agreed': 11, 'disputed': 2}
✓ hashiyat_al_bajuri_shanshuri.p135: {'masail': 10, 'aqwal': 22, 'snapped': 17, 'rejected_excerpt': 5, 'agreed': 15, 'disputed': 2}
✓ hashiyat_al_bajuri_shanshuri.p139: {'masail': 11, 'aqwal': 24, 'snapped': 19, 'rejected_excerpt': 5, 'agreed': 16, 'disputed': 3, 'sabab': 1}
✓ hashiyat_al_bajuri_shanshuri.p143: {'masail': 13, 'aqwal': 28, 'snapped': 19, 'rejected_excerpt': 9, 'agreed': 16, 'disputed': 3, 'sabab': 1}
⏱ المهلة 2339ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p147 (أطول قطعة 465ث)
تبقّى من كتاب الفرائض: 16 قطعة
{'masail': 13, 'aqwal': 28, 'snapped': 19, 'rejected_excerpt': 9, 'agreed': 16, 'disputed': 3, 'sabab': 1, 'remaining': 16}
2026-10-27 07:56 hashiyat-al-bajuri-shanshuri: استُخرج 6 قطعة وبقي 16 — يُستأنف في الشوط التالي
2026-10-27 07:56 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 17629 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
  ⛔ 16 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 43 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 1 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 143 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 459 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:02bb18a359342ca1) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 863 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 218 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 20 — أوّلُها: masala:faraid.b115.divorce_in_terminal_illness_inheritance: المتغيّرُ var:faraid.b115.divorce_type يفرّق القائلين ولا يغيّر الحكم (THABIT) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
