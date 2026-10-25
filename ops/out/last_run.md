# خلاصةُ شوط 2026-10-25 07:34Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 51
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=28 
شطر 0:
```
✓ bidayat_al_mujtahid.p101salaha: {'masail': 8, 'aqwal': 23, 'snapped': 23, 'rejected_excerpt': 6, 'agreed': 16, 'disputed': 1, 'sabab': 0}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p103salaha (أطول قطعة 602ث)
تبقّى من كتاب الصلاة: 28 قطعة
{'masail': 8, 'aqwal': 23, 'snapped': 23, 'rejected_excerpt': 6, 'agreed': 16, 'disputed': 1, 'sabab': 0, 'remaining': 28}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b83salaha.hukm_al_adhan: حكمان متناقضان لـ«maliki» من المصدر نفسه بلا وسم رواية/وجه: MANDUB ≠ WAJIB (qawl:salah.b83salaha.hukm_al_adhan.maliki, qawl:salah.b83salaha.hukm_al_adhan.maliki.2)
✗ masala:salah.b87salaha.prayer_inside_kaaba: حكمان متناقضان لـ«منهم» من المصدر نفسه بلا وسم رواية/وجه: JAIZ ≠ LA_YAJUZ (qawl:salah.b87salaha.prayer_inside_kaaba.other, qawl:salah.b87salaha.prayer_inside_kaaba.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
