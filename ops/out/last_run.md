# خلاصةُ شوط 2026-10-25 07:13Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 50
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=29 
شطر 0:
```
✓ bidayat_al_mujtahid.p95salaha: {'masail': 0, 'aqwal': 0, 'snapped': 0, 'rejected_excerpt': 0, 'agreed': 0, 'disputed': 0}
✓ bidayat_al_mujtahid.p97salaha: {'masail': 4, 'aqwal': 17, 'snapped': 16, 'rejected_excerpt': 1, 'agreed': 14, 'disputed': 2, 'sabab': 1}
✓ bidayat_al_mujtahid.p99salaha: {'masail': 7, 'aqwal': 28, 'snapped': 27, 'rejected_excerpt': 2, 'agreed': 24, 'disputed': 2, 'sabab': 3}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p101salaha (أطول قطعة 527ث)
تبقّى من كتاب الصلاة: 29 قطعة
{'masail': 7, 'aqwal': 28, 'snapped': 27, 'rejected_excerpt': 2, 'agreed': 24, 'disputed': 2, 'sabab': 3, 'remaining': 29}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b83salaha.hukm_al_adhan: حكمان متناقضان لـ«maliki» من المصدر نفسه بلا وسم رواية/وجه: MANDUB ≠ WAJIB (qawl:salah.b83salaha.hukm_al_adhan.maliki, qawl:salah.b83salaha.hukm_al_adhan.maliki.2)
✗ masala:salah.b87salaha.prayer_inside_kaaba: حكمان متناقضان لـ«منهم» من المصدر نفسه بلا وسم رواية/وجه: JAIZ ≠ LA_YAJUZ (qawl:salah.b87salaha.prayer_inside_kaaba.other, qawl:salah.b87salaha.prayer_inside_kaaba.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
