# خلاصةُ شوط 2026-10-25 01:19Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الوضوء (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 15
- → python -m fiqhlab_factory.repair values salah
```
✓ bidayat_al_mujtahid.p15wudu.jsonl: +6 نصّ قيمة
✓ bidayat_al_mujtahid.p17wudu.jsonl: +10 نصّ قيمة
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0, 'named': 8}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الغسل remaining=8 
شطر 0:
```
✓ bidayat_al_mujtahid.p33wudu: {'masail': 4, 'aqwal': 9, 'snapped': 9, 'rejected_excerpt': 0, 'agreed': 7, 'disputed': 2, 'sabab': 1}
تبقّى من كتاب الوضوء: 0 قطعة
{'masail': 4, 'aqwal': 9, 'snapped': 9, 'rejected_excerpt': 0, 'agreed': 7, 'disputed': 2, 'sabab': 1, 'remaining': 0}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ معرّف جديد غير مسجَّل text:salah.b33wudu.wudu_junub_eat_drink_intercourse.q.ar — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل text:salah.b33wudu.wudu_junub_eat_drink_intercourse.q.en — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل text:salah.b33wudu.wudu_junub_eat_drink_intercourse.title.ar — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل text:salah.b33wudu.wudu_junub_eat_drink_intercourse.title.en — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل text:salah.b33wudu.wudu_junub_sleep.q.ar — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل text:salah.b33wudu.wudu_junub_sleep.q.en — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل text:salah.b33wudu.wudu_junub_sleep.title.ar — شغّل: python -m fiqhlab_factory.claims --lock
✗ معرّف جديد غير مسجَّل text:salah.b33wudu.wudu_junub_sleep.title.en — شغّل: python -m fiqhlab_factory.claims --lock
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
