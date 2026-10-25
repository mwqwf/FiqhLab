# خلاصةُ شوط 2026-10-25 01:43Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الغسل (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 18
- → python -m fiqhlab_factory.repair values salah
```
✓ bidayat_al_mujtahid.p15wudu.jsonl: +6 نصّ قيمة
✓ bidayat_al_mujtahid.p17wudu.jsonl: +10 نصّ قيمة
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0, 'named': 8}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الغسل remaining=5 
شطر 0:
```
✓ bidayat_al_mujtahid.p36ghusl: {'masail': 5, 'aqwal': 12, 'snapped': 12, 'rejected_excerpt': 0, 'agreed': 12, 'disputed': 0, 'sabab': 1}
✓ bidayat_al_mujtahid.p38ghusl: {'masail': 12, 'aqwal': 31, 'snapped': 30, 'rejected_excerpt': 1, 'agreed': 29, 'disputed': 1, 'sabab': 1}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p40ghusl (متوسّط القطعة 441ث)
تبقّى من كتاب الغسل: 5 قطعة
{'masail': 12, 'aqwal': 31, 'snapped': 30, 'rejected_excerpt': 1, 'agreed': 29, 'disputed': 1, 'sabab': 1, 'remaining': 5}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ معرّف جديد غير مسجَّل var:salah.b34ghusl.wudu_performed — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b36ghusl.ejaculation — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b36ghusl.entry_type — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b36ghusl.repeat_ghusl — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b36ghusl.saw_fluid — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b36ghusl.with_pleasure — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b38ghusl.amount_of_recitation — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b38ghusl.state_of_person — شغّل: python -m fiqhlab_factory.claims --lock
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
