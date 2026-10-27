# خلاصةُ شوط 2026-10-27 00:02Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 8 كتاباً بلا خطأ شكل
2026-10-27 00:02 بدء al-muhadhdhab: الأوراق 38–78 من AAlexandrina-116034
2026-10-27 00:02 al-muhadhdhab: قُرئ 41 من 41 ورقة (هذا الشوط: 0)
✓ al-muhadhdhab.jsonl: 41 صفحة ← 79 مقطعاً · 4 كتاباً
✓ al_muhadhdhab.p26: {'masail': 8, 'aqwal': 17, 'snapped': 17, 'rejected_excerpt': 7, 'agreed': 10, 'disputed': 0}
⏱ المهلة 899ث: توقّفٌ نظيفٌ قبل al_muhadhdhab.p30 (أطول قطعة 517ث)
تبقّى من كتاب الفرائض: 2 قطعة
{'masail': 8, 'aqwal': 17, 'snapped': 17, 'rejected_excerpt': 7, 'agreed': 10, 'disputed': 0, 'remaining': 2}
2026-10-27 00:11 al-muhadhdhab: استُخرج 1 قطعة وبقي 2 — يُستأنف في الشوط التالي
2026-10-27 00:11 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:faraid.b18.bay_al_tarika_idha_kana_ad_dayn_akthar_min_qimatiha: حكمان متناقضان لـ«shafii» من المصدر نفسه بلا وسم رواية/وجه: LA_YAJUZ ≠ WAJIB (qawl:faraid.b18.bay_al_tarika_idha_kana_ad_dayn_akthar_min_qimatiha.shafii, qawl:faraid.b18.bay_al_tarika_idha_kana_ad_dayn_akthar_min_qimatiha.shafii.2)
✗ masala:faraid.b18.infisakh_al_aqd_bi_al_tahaluf_qabl_al_itq: حكمان متناقضان لـ«shafii» من المصدر نفسه بلا وسم رواية/وجه: MUNTAFI ≠ THABIT (qawl:faraid.b18.infisakh_al_aqd_bi_al_tahaluf_qabl_al_itq.shafii, qawl:faraid.b18.infisakh_al_aqd_bi_al_tahaluf_qabl_al_itq.shafii.2)
✗ masala:faraid.b26.near_paternal_far_maternal_grandmother: حكمان متناقضان لـ«shafii» من المصدر نفسه بلا وسم رواية/وجه: MANI ≠ MUNTAFI (qawl:faraid.b26.near_paternal_far_maternal_grandmother.shafii, qawl:faraid.b26.near_paternal_far_maternal_grandmother.shafii.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
