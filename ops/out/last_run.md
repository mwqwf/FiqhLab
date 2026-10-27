# خلاصةُ شوط 2026-10-27 20:34Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:hashiyat-al-bajuri-shanshuri > كتاب الفرائض (حزمة faraid) على 3 شطر
- انتهى الاستخراج — قطع src:hashiyat-al-bajuri-shanshuri في faraid: 97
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
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 774 ⇐ 774
```
- انتهى محورُ taqrir (D-202) — تقف سلسلتُه في مسارها
شطر 0:
```
✓ hashiyat_al_bajuri_shanshuri.p87taqrir: {'masail': 0, 'aqwal': 0, 'snapped': 0, 'rejected_excerpt': 0, 'agreed': 0, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p94taqrir: {'masail': 3, 'aqwal': 3, 'snapped': 2, 'rejected_excerpt': 1, 'agreed': 2, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p113taqrir: {'masail': 8, 'aqwal': 9, 'snapped': 4, 'rejected_excerpt': 5, 'agreed': 4, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p119taqrir: {'masail': 10, 'aqwal': 12, 'snapped': 6, 'rejected_excerpt': 6, 'agreed': 6, 'disputed': 0, 'sabab': 1}
تبقّى من كتاب الفرائض: 1 قطعة
{'masail': 10, 'aqwal': 12, 'snapped': 6, 'rejected_excerpt': 6, 'agreed': 6, 'disputed': 0, 'sabab': 1, 'remaining': 1}
```
شطر 1:
```
✓ hashiyat_al_bajuri_shanshuri.p115taqrir: {'masail': 3, 'aqwal': 11, 'snapped': 8, 'rejected_excerpt': 3, 'agreed': 7, 'disputed': 1}
✓ hashiyat_al_bajuri_shanshuri.p121taqrir: {'masail': 4, 'aqwal': 16, 'snapped': 10, 'rejected_excerpt': 6, 'agreed': 9, 'disputed': 1}
تبقّى من كتاب الفرائض: 5 قطعة
{'masail': 4, 'aqwal': 16, 'snapped': 10, 'rejected_excerpt': 6, 'agreed': 9, 'disputed': 1, 'remaining': 5}
```
شطر 2:
```
✓ hashiyat_al_bajuri_shanshuri.p85taqrir: {'masail': 8, 'aqwal': 9, 'snapped': 3, 'rejected_excerpt': 6, 'agreed': 2, 'disputed': 1}
✓ hashiyat_al_bajuri_shanshuri.p91taqrir: {'masail': 12, 'aqwal': 14, 'snapped': 7, 'rejected_excerpt': 7, 'agreed': 5, 'disputed': 2}
✓ hashiyat_al_bajuri_shanshuri.p111taqrir: {'masail': 15, 'aqwal': 18, 'snapped': 10, 'rejected_excerpt': 8, 'agreed': 8, 'disputed': 2}
✓ hashiyat_al_bajuri_shanshuri.p117taqrir: {'masail': 19, 'aqwal': 24, 'snapped': 13, 'rejected_excerpt': 11, 'agreed': 9, 'disputed': 4}
تبقّى من كتاب الفرائض: 0 قطعة
{'masail': 19, 'aqwal': 24, 'snapped': 13, 'rejected_excerpt': 11, 'agreed': 9, 'disputed': 4, 'remaining': 0}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 23985 كياناً صحيحاً، والمعرّفات ثابتة
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready faraid
```
  ⛔ 18 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 63 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 2 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 257 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 741 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:00446dc9126102ed) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 1145 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 500 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 19 — أوّلُها: masala:faraid.b109taqrir.ijtema_jihatay_fard: المتغيّرُ var:faraid.b109taqrir.mode يفرّق القائلين ولا يغيّر الحكم (THABIT) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
