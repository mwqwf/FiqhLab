# خلاصةُ شوط 2026-10-27 19:04Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:hashiyat-al-bajuri-shanshuri > كتاب الفرائض (حزمة faraid) على 3 شطر
- انتهى الاستخراج — قطع src:hashiyat-al-bajuri-shanshuri في faraid: 78
- → python -m fiqhlab_factory.repair values faraid
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 647 ⇐ 647
```
- الشوطُ التالي في السلسلة: kitab=كتاب الفرائض remaining=19 
شطر 0:
```
✓ hashiyat_al_bajuri_shanshuri.p57taqrir: {'masail': 6, 'aqwal': 15, 'snapped': 10, 'rejected_excerpt': 5, 'agreed': 8, 'disputed': 2}
✓ hashiyat_al_bajuri_shanshuri.p63taqrir: {'masail': 10, 'aqwal': 20, 'snapped': 12, 'rejected_excerpt': 8, 'agreed': 10, 'disputed': 2}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p69taqrir (أطول قطعة 1018ث)
تبقّى من كتاب الفرائض: 19 قطعة
{'masail': 10, 'aqwal': 20, 'snapped': 12, 'rejected_excerpt': 8, 'agreed': 10, 'disputed': 2, 'remaining': 19}
```
شطر 1:
```
✓ hashiyat_al_bajuri_shanshuri.p65taqrir: {'masail': 1, 'aqwal': 2, 'snapped': 2, 'rejected_excerpt': 0, 'agreed': 0, 'disputed': 2}
✓ hashiyat_al_bajuri_shanshuri.p71taqrir: {'masail': 3, 'aqwal': 4, 'snapped': 4, 'rejected_excerpt': 0, 'agreed': 2, 'disputed': 2}
✓ hashiyat_al_bajuri_shanshuri.p77taqrir: {'masail': 5, 'aqwal': 8, 'snapped': 8, 'rejected_excerpt': 0, 'agreed': 4, 'disputed': 4, 'sabab': 1}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p83taqrir (أطول قطعة 773ث)
تبقّى من كتاب الفرائض: 20 قطعة
{'masail': 5, 'aqwal': 8, 'snapped': 8, 'rejected_excerpt': 0, 'agreed': 4, 'disputed': 4, 'sabab': 1, 'remaining': 20}
```
شطر 2:
```
✓ hashiyat_al_bajuri_shanshuri.p55taqrir: {'masail': 4, 'aqwal': 9, 'snapped': 2, 'rejected_excerpt': 7, 'agreed': 2, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p61taqrir: {'masail': 6, 'aqwal': 17, 'snapped': 9, 'rejected_excerpt': 8, 'agreed': 6, 'disputed': 3}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p67taqrir (أطول قطعة 1037ث)
تبقّى من كتاب الفرائض: 21 قطعة
{'masail': 6, 'aqwal': 17, 'snapped': 9, 'rejected_excerpt': 8, 'agreed': 6, 'disputed': 3, 'remaining': 21}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 22653 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
  ⛔ 17 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 50 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 2 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 228 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 681 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:01064248fa499f16) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 1085 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 440 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 14 — أوّلُها: masala:faraid.b12taqrir.meaning_of_al_in_alhamdulillah: المتغيّرُ var:faraid.b12taqrir.al_meaning يفرّق القائلين ولا يغيّر الحكم (THABIT) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
