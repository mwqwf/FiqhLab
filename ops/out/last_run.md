# خلاصةُ شوط 2026-10-27 01:47Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 8 كتاباً بلا خطأ شكل
2026-10-27 01:47 بدء hashiyat-al-bajuri-shanshuri: الأوراق 0–217 من AAlexandrina-101583
2026-10-27 01:47 hashiyat-al-bajuri-shanshuri: قُرئ 218 من 218 ورقة (هذا الشوط: 0)
✓ hashiyat-al-bajuri-shanshuri.jsonl: 218 صفحة ← 370 مقطعاً · 1 كتاباً
✓ hashiyat_al_bajuri_shanshuri.p16: {'masail': 5, 'aqwal': 9, 'snapped': 8, 'rejected_excerpt': 1, 'agreed': 6, 'disputed': 2}
⏱ المهلة 900ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p20 (أطول قطعة 504ث)
تبقّى من كتاب الفرائض: 44 قطعة
{'masail': 5, 'aqwal': 9, 'snapped': 8, 'rejected_excerpt': 1, 'agreed': 6, 'disputed': 2, 'remaining': 44}
2026-10-27 01:55 hashiyat-al-bajuri-shanshuri: استُخرج 1 قطعة وبقي 44 — يُستأنف في الشوط التالي
2026-10-27 01:55 ==== انتهى خط الكتب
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
