# خلاصةُ شوط 2026-10-27 15:44Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:al-kharshi > كتاب الفرائض (حزمة faraid) على 3 شطر
- انتهى الاستخراج — قطع src:al-kharshi في faraid: 29
- → python -m fiqhlab_factory.repair values faraid
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank zakat
```
وسمٌ آليٌّ للخلاف داخل المذهب (zakat): 0 قولاً
```
- الشوطُ التالي في السلسلة: kitab=كتاب الفرائض remaining=7 
شطر 0:
```
✓ al_kharshi.p306taqrir: {'masail': 14, 'aqwal': 26, 'snapped': 21, 'rejected_excerpt': 7, 'agreed': 12, 'disputed': 7}
✓ al_kharshi.p312taqrir: {'masail': 15, 'aqwal': 27, 'snapped': 22, 'rejected_excerpt': 7, 'agreed': 12, 'disputed': 8}
✓ al_kharshi.p318taqrir: {'masail': 18, 'aqwal': 31, 'snapped': 26, 'rejected_excerpt': 7, 'agreed': 16, 'disputed': 8}
⏱ المهلة 2280ث: توقّفٌ نظيفٌ قبل al_kharshi.p324taqrir (أطول قطعة 533ث)
تبقّى من كتاب الفرائض: 7 قطعة
{'masail': 18, 'aqwal': 31, 'snapped': 26, 'rejected_excerpt': 7, 'agreed': 16, 'disputed': 8, 'remaining': 7}
```
شطر 1:
```
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/extract.py", line 434, in run
    draft, model = ext.ask(extract_prompt(title=title, text=text, taqrir=taq), tag=f"extract:{part}")
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/llm.py", line 286, in ask
    raise Exhausted("نفدت المفاتيح أو النماذج" + (f" — {detail}" if detail else ""))
fiqhlab_factory.llm.Exhausted: نفدت المفاتيح أو النماذج — gemini-3.1-flash-lite: HTTP 429 { "error": { "code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED" } } · gemini-3.6-flash: HTTP 429 { "error": { "code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED" } }
```
شطر 2:
```
✓ al_kharshi.p310taqrir: {'masail': 8, 'aqwal': 19, 'snapped': 19, 'rejected_excerpt': 5, 'agreed': 13, 'disputed': 1, 'sabab': 0}
✓ al_kharshi.p316taqrir: {'masail': 10, 'aqwal': 23, 'snapped': 21, 'rejected_excerpt': 7, 'agreed': 15, 'disputed': 1, 'sabab': 0}
✓ al_kharshi.p322taqrir: {'masail': 13, 'aqwal': 28, 'snapped': 26, 'rejected_excerpt': 11, 'agreed': 16, 'disputed': 1, 'sabab': 0}
✓ al_kharshi.p329taqrir: {'masail': 14, 'aqwal': 29, 'snapped': 27, 'rejected_excerpt': 12, 'agreed': 16, 'disputed': 1, 'sabab': 0}
تبقّى من كتاب الفرائض: 10 قطعة
{'masail': 14, 'aqwal': 29, 'snapped': 27, 'rejected_excerpt': 12, 'agreed': 16, 'disputed': 1, 'sabab': 0, 'remaining': 10}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ text:faraid.b230taqrir.murajjah.name.ar: لفظ ترجيح في نص لا يملكه قول R3+ (INV-03)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
