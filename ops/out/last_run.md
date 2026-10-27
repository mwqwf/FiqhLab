# خلاصةُ شوط 2026-10-27 14:26Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الزكاة (حزمة zakat) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في zakat: 6
- → python -m fiqhlab_factory.repair values zakat
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- الشوطُ التالي في السلسلة: kitab=كتاب الزكاة remaining=9 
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
✗ masala:zakat.b231zakat.zakat_huli_kiraa: حكمان متناقضان لـ«maliki» من المصدر نفسه بلا وسم رواية/وجه: MUNTAFI ≠ WAJIB (qawl:zakat.b231zakat.zakat_huli_kiraa.maliki, qawl:zakat.b231zakat.zakat_huli_kiraa.maliki.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
