# خلاصةُ شوط 2026-10-25 20:59Z — الخطوة: repair

- ==== بدء خط الإنتاج السحابيّ (الخطوة: repair)
- → timeout --signal=INT --kill-after=20 1140 python -m fiqhlab_factory.repair salah --deadline=720
```
✓ masala:salah.b158salahb.sifat_al_witr: أُعلن 0 متغيّراً، وأُصلح 0 قولاً
✓ masala:salah.b55tayammum.tayammum_nullification_by_another_fard_intent: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b55tayammum.tayammum_number_of_strikes: أُعلن 1 متغيّراً، وأُصلح 3 قولاً
✓ masala:salah.b55tayammum.transferring_dust_to_limbs: أُعلن 1 متغيّراً، وأُصلح 3 قولاً
✓ masala:salah.b62najas.hukm_al_dam_al_qalil: أُعلن 1 متغيّراً، وأُصلح 1 قولاً
✓ masala:salah.b62najas.najasat_bawl_al_hayawan_wa_rawthih: أُعلن 1 متغيّراً، وأُصلح 3 قولاً
⏱ المهلة 720ث: توقّفٌ نظيفٌ — بقيت 33 مسألة للشوط التالي
✓ الإصلاح: {'masail': 10, 'declared': 5, 'fixed': 12, 'agreed': 11, 'disputed': 1, 'failed': 56, 'remaining_masail': 33}
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 1465, 'R0': 491, 'R3': 77, 'R2': 43} — وتغيّر 0 قولاً في 0 ملفاً
```
- الشوطُ التالي في السلسلة: repair (salah) — بقيت بنود
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 14476 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 99 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 105 بنداً)
  ⛔ 5 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 54 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 153 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 17 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 20 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 36 — أوّلُها: masala:salah.b111salaha.awla_bil_imamah_afqah_am_aqra: المتغيّرُ var:salah.b111salaha.preferred_attribute يفرّق القائلين ولا يغيّر الحكم (MANDUB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
