# خلاصةُ شوط 2026-10-25 21:47Z — الخطوة: repair

- ==== بدء خط الإنتاج السحابيّ (الخطوة: repair)
- → timeout --signal=INT --kill-after=20 1140 python -m fiqhlab_factory.repair salah --deadline=720
```
✓ masala:salah.b62najas.taharat_dam_al_samak: أُعلن 1 متغيّراً، وأُصلح 3 قولاً
✓ masala:salah.b62najas.tathir_jild_al_maytah_bi_aldibagh: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b64najas.al_istijmar_bi_ghayr_al_ahjar: أُعلن 1 متغيّراً، وأُصلح 3 قولاً
✓ masala:salah.b64najas.ghasl_al_dhakar_min_al_madhy: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b64najas.izalat_al_najasa_bi_ghayr_al_maa: أُعلن 2 متغيّراً، وأُصلح 3 قولاً
✓ masala:salah.b64najas.qaleel_al_najasa: أُعلن 2 متغيّراً، وأُصلح 3 قولاً
⏱ المهلة 720ث: توقّفٌ نظيفٌ — بقيت 27 مسألة للشوط التالي
✓ الإصلاح: {'masail': 11, 'declared': 8, 'fixed': 16, 'agreed': 15, 'disputed': 1, 'failed': 56, 'remaining_masail': 27}
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 1480, 'R0': 492, 'R3': 77, 'R2': 43} — وتغيّر 0 قولاً في 0 ملفاً
```
- الشوطُ التالي في السلسلة: repair (salah) — بقيت بنود
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 14602 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 100 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 106 بنداً)
  ⛔ 3 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 54 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 153 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 17 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 20 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 36 — أوّلُها: masala:salah.b111salaha.awla_bil_imamah_afqah_am_aqra: المتغيّرُ var:salah.b111salaha.preferred_attribute يفرّق القائلين ولا يغيّر الحكم (MANDUB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
