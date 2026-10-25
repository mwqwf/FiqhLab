# خلاصةُ شوط 2026-10-25 06:51Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الصلاة (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 47
- → python -m fiqhlab_factory.repair values salah
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الصلاة remaining=32 
شطر 0:
```
✓ bidayat_al_mujtahid.p89salaha: {'masail': 0, 'aqwal': 0, 'snapped': 0, 'rejected_excerpt': 0, 'agreed': 0, 'disputed': 0}
✓ bidayat_al_mujtahid.p91salaha: {'masail': 8, 'aqwal': 24, 'snapped': 24, 'rejected_excerpt': 22, 'agreed': 2, 'disputed': 0, 'sabab': 0}
✓ bidayat_al_mujtahid.p93salaha: {'masail': 12, 'aqwal': 34, 'snapped': 34, 'rejected_excerpt': 22, 'agreed': 10, 'disputed': 2, 'sabab': 2}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p95salaha (أطول قطعة 742ث)
تبقّى من كتاب الصلاة: 32 قطعة
{'masail': 12, 'aqwal': 34, 'snapped': 34, 'rejected_excerpt': 22, 'agreed': 10, 'disputed': 2, 'sabab': 2, 'remaining': 32}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:salah.b83salaha.hukm_al_adhan: حكمان متناقضان لـ«maliki» من المصدر نفسه بلا وسم رواية/وجه: MANDUB ≠ WAJIB (qawl:salah.b83salaha.hukm_al_adhan.maliki, qawl:salah.b83salaha.hukm_al_adhan.maliki.2)
✗ masala:salah.b87salaha.prayer_inside_kaaba: حكمان متناقضان لـ«منهم» من المصدر نفسه بلا وسم رواية/وجه: JAIZ ≠ LA_YAJUZ (qawl:salah.b87salaha.prayer_inside_kaaba.other, qawl:salah.b87salaha.prayer_inside_kaaba.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
