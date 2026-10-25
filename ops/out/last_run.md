# خلاصةُ شوط 2026-10-25 02:02Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الغسل (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 20
- → python -m fiqhlab_factory.repair values salah
```
✓ bidayat_al_mujtahid.p15wudu.jsonl: +6 نصّ قيمة
✓ bidayat_al_mujtahid.p17wudu.jsonl: +10 نصّ قيمة
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0, 'deduped': 24, 'named': 8}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الغسل remaining=3 
شطر 0:
```
✓ bidayat_al_mujtahid.p40ghusl: {'masail': 5, 'aqwal': 22, 'snapped': 21, 'rejected_excerpt': 22, 'agreed': 0, 'disputed': 0, 'sabab': 1}
✓ bidayat_al_mujtahid.p42ghusl: {'masail': 8, 'aqwal': 36, 'snapped': 34, 'rejected_excerpt': 23, 'agreed': 11, 'disputed': 2, 'sabab': 3}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p44ghusl (أطول قطعة 721ث)
تبقّى من كتاب الغسل: 3 قطعة
{'masail': 8, 'aqwal': 36, 'snapped': 34, 'rejected_excerpt': 23, 'agreed': 11, 'disputed': 2, 'sabab': 3, 'remaining': 3}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 8390 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  حرّاس: ثقةٌ 0 · قيمٌ 0 · حوافُّ 0 · مدوّنةٌ 0
  التعدادُ الشامل (D-141): لم يُبدأ — python -m fiqhlab_factory.audit_visual census salah
  ⛔ 20 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 24 بنداً)
  ⛔ 21 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 27 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 3 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 10 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
```
- ==== انتهى خط الإنتاج
