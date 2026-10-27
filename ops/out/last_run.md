# خلاصةُ شوط 2026-10-27 01:32Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✗ الورقة 214 · gemini-3.6-flash · مفتاح 22 بعد 0ث: HTTP 429
✗ الورقة 214 · gemini-3.6-flash · مفتاح 23 بعد 0ث: HTTP 429
✗ الورقة 214 · gemini-3.6-flash · مفتاح 24 بعد 19ث: HTTP 503
✗ الورقة 214 · gemini-3.1-flash · مفتاح 25 بعد 0ث: HTTP 404
✗ الورقة 214 · gemini-3.1-flash · مفتاح 26 بعد 0ث: HTTP 404
✗ الورقة 214 · gemini-3.1-flash · مفتاح 27 بعد 0ث: HTTP 404
✗ الورقة 214 أعيت كلَّ النماذج (HTTP 404) — تُسجَّل فارغةً بعلامة خطأ ويُمضى
✗ الورقة 215 · gemini-3.1-flash-lite · مفتاح 28 بعد 0ث: HTTP 429
✗ الورقة 215 · gemini-3.1-flash-lite · مفتاح 29 بعد 0ث: HTTP 429
✗ الورقة 215 · gemini-3.1-flash-lite · مفتاح 30 بعد 0ث: HTTP 429
✓ 215 (37ث · gemini-3.6-flash)
✗ الورقة 216 · gemini-3.1-flash-lite · مفتاح 31 بعد 2ث: HTTP 503
✗ الورقة 216 · gemini-3.1-flash-lite · مفتاح 32 بعد 0ث: HTTP 429
✗ الورقة 216 · gemini-3.1-flash-lite · مفتاح 33 بعد 0ث: HTTP 429
✗ الورقة 216 · gemini-3.6-flash · مفتاح 34 بعد 0ث: HTTP 429
✗ الورقة 216 · gemini-3.6-flash · مفتاح 35 بعد 0ث: HTTP 429
✓ 216 (55ث · gemini-3.6-flash)
✗ الورقة 217 · gemini-3.1-flash-lite · مفتاح 38 بعد 0ث: HTTP 429
✗ الورقة 217 · gemini-3.1-flash-lite · مفتاح 39 بعد 0ث: HTTP 429
✗ الورقة 217 · gemini-3.1-flash-lite · مفتاح 40 بعد 0ث: HTTP 429
✓ 217 (12ث · gemini-3.6-flash)
2026-10-27 01:39 hashiyat-al-bajuri-shanshuri: قُرئ 218 من 218 ورقة (هذا الشوط: 21)
✓ hashiyat-al-bajuri-shanshuri.jsonl: 218 صفحة ← 370 مقطعاً · 1 كتاباً
✓ hashiyat_al_bajuri_shanshuri.p8: {'masail': 2, 'aqwal': 3, 'snapped': 2, 'rejected_excerpt': 1, 'agreed': 2, 'disputed': 0}
✓ hashiyat_al_bajuri_shanshuri.p12: {'masail': 4, 'aqwal': 8, 'snapped': 6, 'rejected_excerpt': 2, 'agreed': 6, 'disputed': 0}
⏱ المهلة 444ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p16 (أطول قطعة 198ث)
تبقّى من كتاب الفرائض: 45 قطعة
{'masail': 4, 'aqwal': 8, 'snapped': 6, 'rejected_excerpt': 2, 'agreed': 6, 'disputed': 0, 'remaining': 45}
2026-10-27 01:45 hashiyat-al-bajuri-shanshuri: استُخرج 2 قطعة وبقي 45 — يُستأنف في الشوط التالي
2026-10-27 01:45 ==== انتهى خط الكتب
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
