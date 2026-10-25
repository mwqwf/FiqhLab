# خلاصةُ شوط 2026-10-25 00:33Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الوضوء (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 11
- الشوطُ التالي في السلسلة: kitab=كتاب الوضوء remaining=4 
شطر 0:
```
✓ bidayat_al_mujtahid.p21wudu: {'masail': 4, 'aqwal': 20, 'snapped': 20, 'rejected_excerpt': 0, 'agreed': 18, 'disputed': 2, 'sabab': 1}
✓ bidayat_al_mujtahid.p23wudu: {'masail': 6, 'aqwal': 23, 'snapped': 22, 'rejected_excerpt': 3, 'agreed': 18, 'disputed': 2, 'sabab': 2}
✓ bidayat_al_mujtahid.p25wudu: {'masail': 9, 'aqwal': 32, 'snapped': 31, 'rejected_excerpt': 3, 'agreed': 25, 'disputed': 4, 'sabab': 2}
⏱ المهلة 1260ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p27wudu (متوسّط القطعة 262ث)
تبقّى من كتاب الوضوء: 4 قطعة
{'masail': 9, 'aqwal': 32, 'snapped': 31, 'rejected_excerpt': 3, 'agreed': 25, 'disputed': 4, 'sabab': 2, 'remaining': 4}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ معرّف جديد غير مسجَّل var:salah.b21wudu.subject_type — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b25wudu.excreted_substance — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b25wudu.exit_place — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b25wudu.fluid_type — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b25wudu.health_status — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b25wudu.in_health_state — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b25wudu.is_travel — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b25wudu.substance_nature — شغّل: python -m fiqhlab_factory.claims --lock
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
