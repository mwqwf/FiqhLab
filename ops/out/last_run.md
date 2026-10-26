# خلاصةُ شوط 2026-10-26 07:46Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 8 كتاباً بلا خطأ شكل
2026-10-26 07:46 بدء al-kharshi: الأوراق 193–239 من khrchi-00/khrchi-8.pdf
✗ الورقة 204 · gemini-3.1-flash-lite · مفتاح 21 بعد 118ث: JSONDecodeError: Unterminated string starting at: line 56 column 13 (char 4729)
✗ الورقة 204 · gemini-3.1-flash-lite · مفتاح 22 بعد 115ث: JSONDecodeError: Unterminated string starting at: line 56 column 13 (char 4729)
✗ الورقة 204 · gemini-3.1-flash-lite · مفتاح 23 بعد 127ث: JSONDecodeError: Unterminated string starting at: line 56 column 13 (char 4729)
✗ الورقة 204 · gemini-3.1-flash-lite · مفتاح 24 بعد 104ث: JSONDecodeError: Unterminated string starting at: line 56 column 13 (char 4729)
✗ الورقة 204 تجاوزت ميزانيتها (420ث) — يُغلق الشوط (D-187)
2026-10-26 07:54 al-kharshi: قُرئ 11 من 47 ورقة (هذا الشوط: 0)
2026-10-26 07:54 ⛔ al-kharshi: لا تقدّم في هذا الشوط — انظر أسطر ✗ أعلاه (علامةُ تعثّر)
2026-10-26 07:54 al-kharshi: لم يكتمل (حصة) — يُستأنف غداً، ولا يُدخل المخزن ناقصاً
2026-10-26 07:54 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 15126 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
  جسرُ الخلاف (MW.0 · تقريرٌ لا مانع حتى MW.7): (رمز × مذهب) مربوط 19 من 46 في الحزمة (19 في المدوّنة) · رموزٌ بلا صفّ 0 — التفصيل: python -m fiqhlab_factory.faraid_khilaf
  ⛔ 3 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 1 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 6 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 252 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:02bb18a359342ca1) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 656 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 11 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 2 — أوّلُها: masala:faraid.b115.divorce_in_terminal_illness_inheritance: المتغيّرُ var:faraid.b115.divorce_type يفرّق القائلين ولا يغيّر الحكم (THABIT) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
