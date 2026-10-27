# خلاصةُ شوط 2026-10-27 00:54Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: books)
- (1ج) خطّ كتب المذاهب
- ⚠️ خطّ الكتب لم يكتمل (حصة أو مهلة) — يُستأنف
- الشوطُ التالي في السلسلة: books (كتبٌ معلّقة)
سجلّ الكتب:
```
✓ 140 (64ث · gemini-3.6-flash)
✓ 141 (15ث · gemini-3.1-flash-lite)
✓ 142 (15ث · gemini-3.1-flash-lite)
✗ الورقة 143 · gemini-3.1-flash-lite · مفتاح 28 بعد 0ث: HTTP 429
✓ 143 (21ث · gemini-3.1-flash-lite)
✓ 144 (11ث · gemini-3.1-flash-lite)
✓ 145 (16ث · gemini-3.1-flash-lite)
✗ الورقة 146 · gemini-3.1-flash-lite · مفتاح 29 بعد 0ث: HTTP 429
✓ 146 (12ث · gemini-3.1-flash-lite)
✗ الورقة 147 · gemini-3.1-flash-lite · مفتاح 30 بعد 0ث: HTTP 429
✗ الورقة 147 · gemini-3.1-flash-lite · مفتاح 31 بعد 0ث: HTTP 429
✗ الورقة 147 · gemini-3.1-flash-lite · مفتاح 32 بعد 0ث: HTTP 429
✗ الورقة 147 · gemini-3.6-flash · مفتاح 33 بعد 0ث: HTTP 429
✓ 147 (31ث · gemini-3.6-flash)
✗ الورقة 148 · gemini-3.1-flash-lite · مفتاح 34 بعد 0ث: HTTP 429
✗ الورقة 148 · gemini-3.1-flash-lite · مفتاح 35 بعد 3ث: HTTP 503
✗ الورقة 148 · gemini-3.1-flash-lite · مفتاح 36 بعد 0ث: HTTP 429
✗ الورقة 148 · gemini-3.6-flash · مفتاح 37 بعد 0ث: HTTP 429
✗ الورقة 148 · gemini-3.6-flash · مفتاح 38 بعد 2ث: HTTP 503
✗ الورقة 148 · gemini-3.6-flash · مفتاح 39 بعد 6ث: HTTP 503
✗ الورقة 148 · gemini-3.1-flash · مفتاح 40 بعد 0ث: HTTP 404
✗ الورقة 148 · gemini-3.1-flash · مفتاح 41 بعد 0ث: HTTP 404
✗ الورقة 148 · gemini-3.1-flash · مفتاح 42 بعد 0ث: HTTP 404
✗ الورقة 148 أعيت كلَّ النماذج (HTTP 404) — تُسجَّل فارغةً بعلامة خطأ ويُمضى
✗ الورقة 149 · gemini-3.1-flash-lite · مفتاح 0 بعد 0ث: HTTP 429
✗ الورقة 149 · gemini-3.1-flash-lite · مفتاح 1 بعد 0ث: HTTP 429
✗ الورقة 149 · gemini-3.1-flash-lite · مفتاح 2 بعد 0ث: HTTP 429
✗ الورقة 149 · gemini-3.6-flash · مفتاح 3 بعد 12ث: HTTP 503
Traceback (most recent call last):
KeyboardInterrupt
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
