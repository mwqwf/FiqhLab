# خلاصةُ شوط 2026-10-27 05:59Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- ⚠️ خطّ الكتب لم يكتمل (حصة أو مهلة) — يُستأنف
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
2026-10-27 05:59 بدء hashiyat-al-bajuri-shanshuri: الأوراق 0–217 من AAlexandrina-101583
2026-10-27 05:59 hashiyat-al-bajuri-shanshuri: قُرئ 218 من 218 ورقة (هذا الشوط: 0)
✓ hashiyat-al-bajuri-shanshuri.jsonl: 218 صفحة ← 370 مقطعاً · 1 كتاباً
✓ hashiyat_al_bajuri_shanshuri.p65: {'masail': 3, 'aqwal': 5, 'snapped': 5, 'rejected_excerpt': 2, 'agreed': 1, 'disputed': 2}
✓ hashiyat_al_bajuri_shanshuri.p69: {'masail': 6, 'aqwal': 10, 'snapped': 9, 'rejected_excerpt': 3, 'agreed': 4, 'disputed': 3}
✓ hashiyat_al_bajuri_shanshuri.p73: {'masail': 9, 'aqwal': 14, 'snapped': 13, 'rejected_excerpt': 3, 'agreed': 7, 'disputed': 4}
✓ hashiyat_al_bajuri_shanshuri.p77: {'masail': 11, 'aqwal': 18, 'snapped': 17, 'rejected_excerpt': 3, 'agreed': 11, 'disputed': 4, 'sabab': 1}
✓ hashiyat_al_bajuri_shanshuri.p81: {'masail': 14, 'aqwal': 26, 'snapped': 20, 'rejected_excerpt': 8, 'agreed': 11, 'disputed': 7, 'sabab': 1}
Traceback (most recent call last):
KeyboardInterrupt
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 17131 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
  ⛔ 16 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 38 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 1 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 121 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 429 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:02bb18a359342ca1) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 833 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 188 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 20 — أوّلُها: masala:faraid.b115.divorce_in_terminal_illness_inheritance: المتغيّرُ var:faraid.b115.divorce_type يفرّق القائلين ولا يغيّر الحكم (THABIT) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
