# خلاصةُ شوط 2026-10-25 19:47Z — الخطوة: repair

- ==== بدء خط الإنتاج السحابيّ (الخطوة: repair)
- → timeout --signal=INT --kill-after=20 1140 python -m fiqhlab_factory.repair salah --deadline=720
```
✓ masala:salah.b147salaha.al_sahu_an_ittiba_al_imam_fi_al_ruku: أُعلن 1 متغيّراً، وأُصلح 3 قولاً
✓ masala:salah.b147salaha.qada_al_masbuq_lima_fatahu: أُعلن 1 متغيّراً، وأُصلح 3 قولاً
✓ masala:salah.b147salaha.takbirat_ad_dukhul_wa_al_imam_raki: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b158salahb.sifat_al_witr: أُعلن 1 متغيّراً، وأُصلح 0 قولاً
✓ masala:salah.b23wudu.su_r_al_kalb_wa_taharatuhu: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b40ghusl.intermittent_haid_talfeeq: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
⏱ المهلة 720ث: توقّفٌ نظيفٌ — بقيت 62 مسألة للشوط التالي
✓ الإصلاح: {'masail': 12, 'declared': 8, 'fixed': 16, 'agreed': 15, 'disputed': 1, 'failed': 15, 'remaining_masail': 62}
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 1419, 'R0': 490, 'R3': 77, 'R2': 43} — وتغيّر 0 قولاً في 0 ملفاً
```
- الشوطُ التالي في السلسلة: repair (salah) — بقيت بنود
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 14212 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 98 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 104 بنداً)
  ⛔ 4 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 54 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 149 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 17 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 17 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 36 — أوّلُها: masala:salah.b111salaha.awla_bil_imamah_afqah_am_aqra: المتغيّرُ var:salah.b111salaha.preferred_attribute يفرّق القائلين ولا يغيّر الحكم (MANDUB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
