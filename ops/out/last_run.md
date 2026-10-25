# خلاصةُ شوط 2026-10-25 18:58Z — الخطوة: repair

- ==== بدء خط الإنتاج السحابيّ (الخطوة: repair)
- → timeout --signal=INT --kill-after=20 1140 python -m fiqhlab_factory.repair salah --deadline=720
```
✓ masala:salah.b113salaha.afqah_vs_aqra_imama: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b113salaha.imamat_al_fasiq: أُعلن 1 متغيّراً، وأُصلح 4 قولاً
✓ masala:salah.b113salaha.imamat_al_maraah: أُعلن 1 متغيّراً، وأُصلح 3 قولاً
✓ masala:salah.b113salaha.imamat_al_sabi: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b119salaha.imamat_al_qaid_wa_salat_al_mamum_khalfahu: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b119salaha.waqt_takbir_al_mamum: أُعلن 1 متغيّراً، وأُصلح 4 قولاً
⏱ المهلة 720ث: توقّفٌ نظيفٌ — بقيت 78 مسألة للشوط التالي
✓ الإصلاح: {'masail': 7, 'declared': 7, 'fixed': 19, 'agreed': 18, 'disputed': 1, 'failed': 0, 'remaining_masail': 78}
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 1397, 'R0': 488, 'R3': 77, 'R2': 43} — وتغيّر 0 قولاً في 0 ملفاً
```
- الشوطُ التالي في السلسلة: repair (salah) — بقيت بنود
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 14010 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 96 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 102 بنداً)
  ⛔ 4 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 53 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 143 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 17 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 17 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 35 — أوّلُها: masala:salah.b111salaha.awla_bil_imamah_afqah_am_aqra: المتغيّرُ var:salah.b111salaha.preferred_attribute يفرّق القائلين ولا يغيّر الحكم (MANDUB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
