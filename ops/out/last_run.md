# خلاصةُ شوط 2026-10-25 22:39Z — الخطوة: repair

- ==== بدء خط الإنتاج السحابيّ (الخطوة: repair)
- → timeout --signal=INT --kill-after=20 1140 python -m fiqhlab_factory.repair salah --deadline=720
```
✓ masala:salah.b73salaha.dhuhr_asr_overlap: أُعلن 1 متغيّراً، وأُصلح 1 قولاً
✓ masala:salah.b73salaha.dhuhr_end_asr_start: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b73salaha.dhuhr_preferred_time: أُعلن 2 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b77salaha.joint_necessity_time_for_prayers: أُعلن 1 متغيّراً، وأُصلح 3 قولاً
✓ masala:salah.b77salaha.limit_of_joint_necessity_time: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b77salaha.unconscious_person_prayer_necessity_time: أُعلن 1 متغيّراً، وأُصلح 3 قولاً
⏱ المهلة 720ث: توقّفٌ نظيفٌ — بقيت 15 مسألة للشوط التالي
✓ الإصلاح: {'masail': 8, 'declared': 9, 'fixed': 19, 'agreed': 17, 'disputed': 2, 'failed': 0, 'remaining_masail': 15}
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 1508, 'R0': 494, 'R3': 77, 'R2': 43} — وتغيّر 0 قولاً في 0 ملفاً
```
- الشوطُ التالي في السلسلة: repair (salah) — بقيت بنود
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 14798 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 102 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 108 بنداً)
  ⛔ 3 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 56 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 157 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 17 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 20 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 37 — أوّلُها: masala:salah.b111salaha.awla_bil_imamah_afqah_am_aqra: المتغيّرُ var:salah.b111salaha.preferred_attribute يفرّق القائلين ولا يغيّر الحكم (MANDUB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
