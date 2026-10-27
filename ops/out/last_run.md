# خلاصةُ شوط 2026-10-27 16:46Z — الخطوة: repair

- ==== بدء خط الإنتاج السحابيّ (الخطوة: repair)
- → timeout --signal=INT --kill-after=20 2520 python -m fiqhlab_factory.repair zakat --deadline=2100
```
✓ masala:zakat.b237zakat.ijma_nisab_alibl: أُعلن 1 متغيّراً، وأُصلح 0 قولاً
✓ masala:zakat.b237zakat.zakat_alibl_above_120: أُعلن 1 متغيّراً، وأُصلح 0 قولاً
✓ masala:zakat.b237zakat.zakat_almadan: أُعلن 1 متغيّراً، وأُصلح 0 قولاً
✓ masala:zakat.b243zakat.x: أُعلن 1 متغيّراً، وأُصلح 1 قولاً
✓ الإصلاح: {'masail': 4, 'declared': 4, 'fixed': 1, 'agreed': 1, 'disputed': 0, 'failed': 8}
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 2133, 'R3': 193, 'R0': 446, 'R2': 46} — وتغيّر 9 قولاً في 6 ملفاً
```
- لا بندَ شارداً ولا كتابَ معلّقاً — تقف السلسلة
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 21052 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready zakat
```
  التعدادُ الشامل (D-141): لم يُبدأ — python -m fiqhlab_factory.audit_visual census zakat
  ⛔ 4 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 7 بنداً)
  ⛔ 6 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 29 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 11 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 2 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ zakat: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 11 — أوّلُها: masala:zakat.b231zakat.zakat_plant_types: المتغيّرُ var:zakat.b231zakat.crop_nature يفرّق القائلين ولا يغيّر الحكم (WAJIB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
