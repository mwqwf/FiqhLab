# خلاصةُ شوط 2026-10-25 00:09Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الوضوء (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 7
- الشوطُ التالي في السلسلة: kitab=كتاب الوضوء remaining=8 
شطر 0:
```
✓ bidayat_al_mujtahid.p15wudu: {'masail': 4, 'aqwal': 15, 'snapped': 15, 'rejected_excerpt': 0, 'agreed': 15, 'disputed': 0, 'sabab': 3}
✓ bidayat_al_mujtahid.p17wudu: {'masail': 9, 'aqwal': 42, 'snapped': 42, 'rejected_excerpt': 0, 'agreed': 39, 'disputed': 3, 'sabab': 4}
⏱ المهلة 1260ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p19wudu (متوسّط القطعة 462ث)
تبقّى من كتاب الوضوء: 8 قطعة
{'masail': 9, 'aqwal': 42, 'snapped': 42, 'rejected_excerpt': 0, 'agreed': 39, 'disputed': 3, 'sabab': 4, 'remaining': 8}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ معرّف جديد غير مسجَّل var:salah.b15wudu.is_tahir_upon_wearing — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b15wudu.jawrab_type — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b15wudu.kharq_type — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b17wudu.action_after_removal — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b17wudu.has_upper_khuff — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b17wudu.timing_of_wearing — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b17wudu.water_quantity — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b17wudu.water_type — شغّل: python -m fiqhlab_factory.claims --lock
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
