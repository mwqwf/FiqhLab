# خلاصةُ شوط 2026-10-27 13:11Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الزكاة (حزمة zakat) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في zakat: 3
- → python -m fiqhlab_factory.repair values zakat
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- الشوطُ التالي في السلسلة: kitab=كتاب الزكاة remaining=12 
شطر 0:
```
    return self.read(nbytes, buffer)
           ^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/hostedtoolcache/Python/3.11.17/x64/lib/python3.11/ssl.py", line 1179, in read
    return self._sslobj.read(len, buffer)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
KeyboardInterrupt
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 18448 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready zakat
```
  حرّاس: ثقةٌ 0 · قيمٌ 0 · حوافُّ 0 · مدوّنةٌ 0
  التعدادُ الشامل (D-141): لم يُبدأ — python -m fiqhlab_factory.audit_visual census zakat
  ⛔ 6 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 8 بنداً)
  ⛔ 2 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 7 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 7 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 1 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ zakat: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
```
- ==== انتهى خط الإنتاج
