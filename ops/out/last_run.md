# خلاصةُ شوط 2026-10-27 00:13Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 8 كتاباً بلا خطأ شكل
2026-10-27 00:13 بدء al-muhadhdhab: الأوراق 38–78 من AAlexandrina-116034
2026-10-27 00:13 al-muhadhdhab: قُرئ 41 من 41 ورقة (هذا الشوط: 0)
✓ al-muhadhdhab.jsonl: 41 صفحة ← 79 مقطعاً · 4 كتاباً
✓ al_muhadhdhab.p30: {'masail': 6, 'aqwal': 12, 'snapped': 12, 'rejected_excerpt': 0, 'agreed': 11, 'disputed': 1}
⏱ المهلة 900ث: توقّفٌ نظيفٌ قبل al_muhadhdhab.p34 (أطول قطعة 462ث)
تبقّى من كتاب الفرائض: 1 قطعة
{'masail': 6, 'aqwal': 12, 'snapped': 12, 'rejected_excerpt': 0, 'agreed': 11, 'disputed': 1, 'remaining': 1}
2026-10-27 00:21 al-muhadhdhab: استُخرج 1 قطعة وبقي 1 — يُستأنف في الشوط التالي
2026-10-27 00:21 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:faraid.b18.bay_al_tarika_idha_kana_ad_dayn_akthar_min_qimatiha: حكمان متناقضان لـ«shafii» من المصدر نفسه بلا وسم رواية/وجه: LA_YAJUZ ≠ WAJIB (qawl:faraid.b18.bay_al_tarika_idha_kana_ad_dayn_akthar_min_qimatiha.shafii, qawl:faraid.b18.bay_al_tarika_idha_kana_ad_dayn_akthar_min_qimatiha.shafii.2)
✗ masala:faraid.b18.infisakh_al_aqd_bi_al_tahaluf_qabl_al_itq: حكمان متناقضان لـ«shafii» من المصدر نفسه بلا وسم رواية/وجه: MUNTAFI ≠ THABIT (qawl:faraid.b18.infisakh_al_aqd_bi_al_tahaluf_qabl_al_itq.shafii, qawl:faraid.b18.infisakh_al_aqd_bi_al_tahaluf_qabl_al_itq.shafii.2)
✗ masala:faraid.b26.near_paternal_far_maternal_grandmother: حكمان متناقضان لـ«shafii» من المصدر نفسه بلا وسم رواية/وجه: MANI ≠ MUNTAFI (qawl:faraid.b26.near_paternal_far_maternal_grandmother.shafii, qawl:faraid.b26.near_paternal_far_maternal_grandmother.shafii.2)
✗ masala:faraid.b30.khuntha_urine_quantity: حكمان متناقضان لـ«shafii» من المصدر نفسه بلا وسم رواية/وجه: MUNTAFI ≠ THABIT (qawl:faraid.b30.khuntha_urine_quantity.shafii, qawl:faraid.b30.khuntha_urine_quantity.shafii.2)
✗ masala:faraid.b30.radd_and_dhawu_al_arham_without_just_imam: حكمان متناقضان لـ«shafii» من المصدر نفسه بلا وسم رواية/وجه: MUNTAFI ≠ THABIT (qawl:faraid.b30.radd_and_dhawu_al_arham_without_just_imam.shafii, qawl:faraid.b30.radd_and_dhawu_al_arham_without_just_imam.shafii.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
