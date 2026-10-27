# خلاصةُ شوط 2026-10-27 12:25Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الزكاة (حزمة zakat) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في zakat: 2
- → python -m fiqhlab_factory.repair values zakat
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- الشوطُ التالي في السلسلة: kitab=كتاب الزكاة remaining=13 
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
✗ text:faraid.b208.dhawi_al_arham_inheritance_method.q.ar: لفظ ترجيح في نص لا يملكه قول R3+ (INV-03)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
