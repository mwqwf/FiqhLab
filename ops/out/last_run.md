# خلاصةُ شوط 2026-10-26 10:17Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- ⚠️ خطّ الكتب لم يكتمل (حصة أو مهلة) — يُستأنف
- ⛔ سلسلةُ الكتب توقّفت: لا تقدّم في شوطين متتاليين ({"store": "al-muhadhdhab", "leaves": 41, "at": "2026-10-26T09:52:12Z"}) — تُستأنف يدويّاً بعد قراءة أسطر ✗
سجلّ الكتب:
```
    line = str(self.fp.readline(_MAXLINE + 1), "iso-8859-1")
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/hostedtoolcache/Python/3.11.17/x64/lib/python3.11/socket.py", line 718, in readinto
    return self._sock.recv_into(b)
           ^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/hostedtoolcache/Python/3.11.17/x64/lib/python3.11/ssl.py", line 1327, in recv_into
    return self.read(nbytes, buffer)
           ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/hostedtoolcache/Python/3.11.17/x64/lib/python3.11/ssl.py", line 1179, in read
    return self._sslobj.read(len, buffer)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
KeyboardInterrupt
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
