# خلاصةُ شوط 2026-10-25 17:48Z — الخطوة: repair

- ==== بدء خط الإنتاج السحابيّ (الخطوة: repair)
- → python -m fiqhlab_factory.repair salah --deadline=960
```
    raise SystemExit(main())
                     ^^^^^^
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/repair.py", line 383, in main
    repair(pos[0], pos[1] if len(pos) > 1 else None, deadline=float(opts.get("--deadline", 0) or 0))
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/repair.py", line 143, in repair
    page = int(mid.split(".b", 1)[1].split(".", 1)[0])
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
ValueError: invalid literal for int() with base 10: '101salaha'
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.repair salah --deadline=960
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 1357, 'R0': 473, 'R3': 77, 'R2': 43} — وتغيّر 0 قولاً في 0 ملفاً
```
- الشوطُ التالي في السلسلة: repair (salah) — بقيت بنود
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 13683 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
  ⛔ 81 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 87 بنداً)
  ⛔ 8 مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)
  ⛔ 53 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 137 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 17 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 17 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 34 — أوّلُها: masala:salah.b111salaha.awla_bil_imamah_afqah_am_aqra: المتغيّرُ var:salah.b111salaha.preferred_attribute يفرّق القائلين ولا يغيّر الحكم (MANDUB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
