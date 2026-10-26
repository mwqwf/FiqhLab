# خلاصةُ شوط 2026-10-26 00:21Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- ⚠️ خطّ الكتب لم يكتمل (حصة أو مهلة) — يُستأنف
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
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
✓ الدعاوى: 15024 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
— ما يمنع حزمةَ «faraid» (مقيساً من البناء) —
  أقوالٌ حيّة: 589 (سوى 0 مقاعَدة) · منها R0: 0 · طابورٌ يحسمه التحكيم: 0
  حرّاس: ثقةٌ 0 · قيمٌ 0 · حوافُّ 0 · مدوّنةٌ 0
  التعدادُ الشامل (D-141): محكوم 645 · موثوق 645 (صحيح 645) · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 0 من 645 · دفعاتٌ مفتوحة 0 · دفعاتٌ مرّت مزوّرتُها 5 · أحكامٌ مطروحة 45 (منها wrong 4) — ✅ مكتمل
  جسرُ الخلاف (MW.0 · تقريرٌ لا مانع حتى MW.7): (رمز × مذهب) مربوط 19 من 46 في الحزمة (19 في المدوّنة) · رموزٌ بلا صفّ 0 — التفصيل: python -m fiqhlab_factory.faraid_khilaf
  ✅ **لا مانع** — ابنِ الحزمة: python -m fiqhlab_factory.pack faraid
```
- ==== انتهى خط الإنتاج
