# خلاصةُ شوط 2026-10-25 19:27Z — الخطوة: repair

- ==== بدء خط الإنتاج السحابيّ (الخطوة: repair)
- → timeout --signal=INT --kill-after=20 1140 python -m fiqhlab_factory.repair salah --deadline=720
```
✓ masala:salah.b133salaha.aljam_bayn_alssalatayn_fi_ghayr_arafah_walmuzdalifah: أُعلن 1 متغيّراً، وأُصلح 0 قولاً
✓ masala:salah.b133salaha.muddat_aliqama_almuqatia_lillqasr: أُعلن 1 متغيّراً، وأُصلح 0 قولاً
✓ masala:salah.b133salaha.qasr_almusafir_almuhtabas_lieaaiq: أُعلن 1 متغيّراً، وأُصلح 0 قولاً
✓ masala:salah.b135salaha.al_jam_fi_al_hadhar_li_ghayr_udhr: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b135salaha.al_jam_fi_al_hadhar_lil_matar: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b135salaha.ishtirat_hath_al_sayr_lil_jam: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
⏱ المهلة 720ث: توقّفٌ نظيفٌ — بقيت 70 مسألة للشوط التالي
✓ الإصلاح: {'masail': 8, 'declared': 8, 'fixed': 8, 'agreed': 7, 'disputed': 1, 'failed': 12, 'remaining_masail': 70}
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 1404, 'R0': 489, 'R3': 77, 'R2': 43} — وتغيّر 0 قولاً في 0 ملفاً
```
- الشوطُ التالي في السلسلة: repair (salah) — بقيت بنود
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 14091 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 97 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 103 بنداً)
  ⛔ 4 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 54 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 144 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 17 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 17 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 36 — أوّلُها: masala:salah.b111salaha.awla_bil_imamah_afqah_am_aqra: المتغيّرُ var:salah.b111salaha.preferred_attribute يفرّق القائلين ولا يغيّر الحكم (MANDUB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
