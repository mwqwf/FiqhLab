# خلاصةُ شوط 2026-10-25 23:24Z — الخطوة: repair

- ==== بدء خط الإنتاج السحابيّ (الخطوة: repair)
- → timeout --signal=INT --kill-after=20 1140 python -m fiqhlab_factory.repair salah --deadline=720
```
✓ masala:salah.b91salaha.salat_khadim_makshufat_ras_qadamayn: أُعلن 1 متغيّراً، وأُصلح 3 قولاً
✓ masala:salah.b91salaha.salat_rajul_fi_thawb_harir: أُعلن 1 متغيّراً، وأُصلح 3 قولاً
✓ masala:salah.b91salaha.salat_rajul_makshuf_dahr_batn: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b91salaha.sujud_ala_hasir_wa_tanafis: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b99salaha.qiraah_in_four_rakah_prayer: أُعلن 1 متغيّراً، وأُصلح 1 قولاً
✓ الإصلاح: {'masail': 5, 'declared': 5, 'fixed': 11, 'agreed': 11, 'disputed': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 1535, 'R0': 496, 'R3': 77, 'R2': 43} — وتغيّر 0 قولاً في 0 ملفاً
```
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 15024 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 104 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 110 بنداً)
  ⛔ 1 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 57 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 161 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 17 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 22 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 37 — أوّلُها: masala:salah.b111salaha.awla_bil_imamah_afqah_am_aqra: المتغيّرُ var:salah.b111salaha.preferred_attribute يفرّق القائلين ولا يغيّر الحكم (MANDUB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
