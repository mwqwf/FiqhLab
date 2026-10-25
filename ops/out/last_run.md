# خلاصةُ شوط 2026-10-25 01:31Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الغسل (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 16
- → python -m fiqhlab_factory.repair values salah
```
✓ bidayat_al_mujtahid.p15wudu.jsonl: +6 نصّ قيمة
✓ bidayat_al_mujtahid.p17wudu.jsonl: +10 نصّ قيمة
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0, 'named': 8}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الغسل remaining=7 
شطر 0:
```
✓ bidayat_al_mujtahid.p34ghusl: {'masail': 6, 'aqwal': 18, 'snapped': 13, 'rejected_excerpt': 5, 'agreed': 13, 'disputed': 0, 'sabab': 1}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p36ghusl (متوسّط القطعة 570ث)
تبقّى من كتاب الغسل: 7 قطعة
{'masail': 6, 'aqwal': 18, 'snapped': 13, 'rejected_excerpt': 5, 'agreed': 13, 'disputed': 0, 'sabab': 1, 'remaining': 7}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ معرّف جديد غير مسجَّل text:salah.b34ghusl.wudu_performed.name.en — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل text:salah.b34ghusl.wujub_ghusl_al_janaba.q.ar — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل text:salah.b34ghusl.wujub_ghusl_al_janaba.q.en — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل text:salah.b34ghusl.wujub_ghusl_al_janaba.title.ar — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل text:salah.b34ghusl.wujub_ghusl_al_janaba.title.en — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b34ghusl.niyyah_exists — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b34ghusl.passing_hand — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل var:salah.b34ghusl.wudu_performed — شغّل: python -m fiqhlab_factory.claims --lock
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
