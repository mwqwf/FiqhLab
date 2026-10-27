# خلاصةُ شوط 2026-10-26 23:52Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ books.json: 8 كتاباً بلا خطأ شكل
2026-10-26 23:52 بدء al-muhadhdhab: الأوراق 38–78 من AAlexandrina-116034
2026-10-26 23:52 al-muhadhdhab: قُرئ 41 من 41 ورقة (هذا الشوط: 0)
✓ al-muhadhdhab.jsonl: 41 صفحة ← 79 مقطعاً · 4 كتاباً
✓ al_muhadhdhab.p18: {'masail': 4, 'aqwal': 8, 'snapped': 8, 'rejected_excerpt': 0, 'agreed': 8, 'disputed': 0}
⏱ المهلة 899ث: توقّفٌ نظيفٌ قبل al_muhadhdhab.p26 (أطول قطعة 493ث)
تبقّى من كتاب الفرائض: 3 قطعة
{'masail': 4, 'aqwal': 8, 'snapped': 8, 'rejected_excerpt': 0, 'agreed': 8, 'disputed': 0, 'remaining': 3}
2026-10-27 00:01 al-muhadhdhab: استُخرج 1 قطعة وبقي 3 — يُستأنف في الشوط التالي
2026-10-27 00:01 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:faraid.b18.bay_al_tarika_idha_kana_ad_dayn_akthar_min_qimatiha: حكمان متناقضان لـ«shafii» من المصدر نفسه بلا وسم رواية/وجه: LA_YAJUZ ≠ WAJIB (qawl:faraid.b18.bay_al_tarika_idha_kana_ad_dayn_akthar_min_qimatiha.shafii, qawl:faraid.b18.bay_al_tarika_idha_kana_ad_dayn_akthar_min_qimatiha.shafii.2)
✗ masala:faraid.b18.infisakh_al_aqd_bi_al_tahaluf_qabl_al_itq: حكمان متناقضان لـ«shafii» من المصدر نفسه بلا وسم رواية/وجه: MUNTAFI ≠ THABIT (qawl:faraid.b18.infisakh_al_aqd_bi_al_tahaluf_qabl_al_itq.shafii, qawl:faraid.b18.infisakh_al_aqd_bi_al_tahaluf_qabl_al_itq.shafii.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
