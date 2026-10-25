# خلاصةُ شوط 2026-10-25 23:02Z — الخطوة: repair

- ==== بدء خط الإنتاج السحابيّ (الخطوة: repair)
- → timeout --signal=INT --kill-after=20 1140 python -m fiqhlab_factory.repair salah --deadline=720
```
✓ masala:salah.b87salaha.qibla_ain_or_jiha: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b87salaha.qibla_mistake_repetition: أُعلن 1 متغيّراً، وأُصلح 1 قولاً
✓ masala:salah.b91salaha.iadat_marah_salat_idha_sallat_makshufa: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b91salaha.izalat_najasa_shart_sihhat_salat: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
✓ masala:salah.b91salaha.salat_fi_amakin_makhsusa: أُعلن 1 متغيّراً، وأُصلح 6 قولاً
✓ masala:salah.b91salaha.salat_fi_biya_wa_kanais: أُعلن 1 متغيّراً، وأُصلح 2 قولاً
⏱ المهلة 720ث: توقّفٌ نظيفٌ — بقيت 5 مسألة للشوط التالي
✓ الإصلاح: {'masail': 10, 'declared': 11, 'fixed': 18, 'agreed': 16, 'disputed': 2, 'failed': 7, 'remaining_masail': 5}
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 1524, 'R0': 496, 'R3': 77, 'R2': 43} — وتغيّر 0 قولاً في 0 ملفاً
```
- الشوطُ التالي في السلسلة: repair (salah) — بقيت بنود
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 14949 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 104 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 110 بنداً)
  ⛔ 2 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 57 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 159 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 17 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 22 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 37 — أوّلُها: masala:salah.b111salaha.awla_bil_imamah_afqah_am_aqra: المتغيّرُ var:salah.b111salaha.preferred_attribute يفرّق القائلين ولا يغيّر الحكم (MANDUB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
