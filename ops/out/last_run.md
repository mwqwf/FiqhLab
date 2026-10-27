# خلاصةُ شوط 2026-10-27 19:42Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:hashiyat-al-bajuri-shanshuri > كتاب الفرائض (حزمة faraid) على 3 شطر
- انتهى الاستخراج — قطع src:hashiyat-al-bajuri-shanshuri في faraid: 87
- → python -m fiqhlab_factory.repair values faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (salah): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile salah
```
✓ مصالحةُ الطابور (salah): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 720 ⇐ 720
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 706 ⇐ 706
```
- الشوطُ التالي في السلسلة: kitab=كتاب الفرائض remaining=10 
شطر 0:
```
✓ hashiyat_al_bajuri_shanshuri.p69taqrir: {'masail': 2, 'aqwal': 4, 'snapped': 4, 'rejected_excerpt': 4, 'agreed': 0, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p75taqrir: {'masail': 5, 'aqwal': 8, 'snapped': 7, 'rejected_excerpt': 6, 'agreed': 2, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p81taqrir: {'masail': 8, 'aqwal': 14, 'snapped': 13, 'rejected_excerpt': 6, 'agreed': 5, 'disputed': 3, 'sabab': 0}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p87taqrir (أطول قطعة 1527ث)
تبقّى من كتاب الفرائض: 10 قطعة
{'masail': 8, 'aqwal': 14, 'snapped': 13, 'rejected_excerpt': 6, 'agreed': 5, 'disputed': 3, 'sabab': 0, 'remaining': 10}
```
- → python -m fiqhlab_factory.review reconcile zakat
```
✓ hashiyat_al_bajuri_shanshuri.p83taqrir: {'masail': 2, 'aqwal': 5, 'snapped': 1, 'rejected_excerpt': 4, 'agreed': 1, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p89taqrir: {'masail': 6, 'aqwal': 12, 'snapped': 7, 'rejected_excerpt': 5, 'agreed': 7, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p109taqrir: {'masail': 8, 'aqwal': 27, 'snapped': 22, 'rejected_excerpt': 5, 'agreed': 21, 'disputed': 1}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p115taqrir (أطول قطعة 685ث)
تبقّى من كتاب الفرائض: 11 قطعة
{'masail': 8, 'aqwal': 27, 'snapped': 22, 'rejected_excerpt': 5, 'agreed': 21, 'disputed': 1, 'remaining': 11}
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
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
✓ الدعاوى: 23183 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
  ⛔ 18 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 59 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 2 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 248 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 716 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:00446dc9126102ed) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 1120 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 475 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 18 — أوّلُها: masala:faraid.b109taqrir.ijtema_jihatay_fard: المتغيّرُ var:faraid.b109taqrir.mode يفرّق القائلين ولا يغيّر الحكم (THABIT) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
