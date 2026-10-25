# خلاصةُ شوط 2026-10-24 23:53Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الوضوء (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 3
- الشوطُ التالي في السلسلة: kitab=كتاب الوضوء remaining=12 
شطر 0:
```
✓ bidayat_al_mujtahid.p9wudu: {'masail': 9, 'aqwal': 23, 'snapped': 22, 'rejected_excerpt': 1, 'agreed': 21, 'disputed': 1, 'sabab': 1}
⏱ المهلة 1260ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p11wudu (متوسّط القطعة 596ث)
تبقّى من كتاب الوضوء: 12 قطعة
{'masail': 9, 'aqwal': 23, 'snapped': 22, 'rejected_excerpt': 1, 'agreed': 21, 'disputed': 1, 'sabab': 1, 'remaining': 12}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 6906 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  أقوالٌ حيّة: 60 (سوى 0 مقاعَدة) · منها R0: 2 · طابورٌ يحسمه التحكيم: 10
  حرّاس: ثقةٌ 0 · قيمٌ 0 · حوافُّ 0 · مدوّنةٌ 0
  التعدادُ الشامل (D-141): لم يُبدأ — python -m fiqhlab_factory.audit_visual census salah
  ⛔ 2 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 10 بنداً)
  ⛔ 7 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 4 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 1 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
```
- ==== انتهى خط الإنتاج
