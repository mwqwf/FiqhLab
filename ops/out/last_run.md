# خلاصةُ شوط 2026-10-25 06:37Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 44
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=35 
شطر 0:
```
✓ bidayat_al_mujtahid.p87salaha: {'masail': 4, 'aqwal': 13, 'snapped': 12, 'rejected_excerpt': 7, 'agreed': 6, 'disputed': 0, 'sabab': 2}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p89salaha (أطول قطعة 724ث)
تبقّى من كتاب الصلاة: 35 قطعة
{'masail': 4, 'aqwal': 13, 'snapped': 12, 'rejected_excerpt': 7, 'agreed': 6, 'disputed': 0, 'sabab': 2, 'remaining': 35}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b83salaha.hukm_al_adhan: حكمان متناقضان لـ«maliki» من المصدر نفسه بلا وسم رواية/وجه: MANDUB ≠ WAJIB (qawl:salah.b83salaha.hukm_al_adhan.maliki, qawl:salah.b83salaha.hukm_al_adhan.maliki.2)
✗ masala:salah.b87salaha.prayer_inside_kaaba: حكمان متناقضان لـ«منهم» من المصدر نفسه بلا وسم رواية/وجه: JAIZ ≠ LA_YAJUZ (qawl:salah.b87salaha.prayer_inside_kaaba.other, qawl:salah.b87salaha.prayer_inside_kaaba.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
