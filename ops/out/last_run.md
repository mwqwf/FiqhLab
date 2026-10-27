# خلاصةُ شوط 2026-10-27 18:12Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:hashiyat-al-bajuri-shanshuri > كتاب الفرائض (حزمة faraid) على 3 شطر
- انتهى الاستخراج — قطع src:hashiyat-al-bajuri-shanshuri في faraid: 63
- → python -m fiqhlab_factory.repair values faraid
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.curate autorank faraid
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- → python -m fiqhlab_factory.review reconcile faraid
```
✓ مصالحةُ الطابور (faraid): أُعيد 0 قولاً مختلفاً فيه · خرج 0 بنداً إلى السجلّ بوسم stale (0 قيداً جديداً) · الطابور 632 ⇐ 632
```
- الشوطُ التالي في السلسلة: kitab=كتاب الفرائض remaining=34 
شطر 0:
```
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/extract.py", line 172, in single
    return ver.ask(verify_prompt(title=title, excerpt=it["shown"], who=it["who"], question=question,
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/llm.py", line 289, in ask
    raise Exhausted("نفدت المفاتيح أو النماذج" + (f" — {detail}" if detail else ""))
fiqhlab_factory.llm.Exhausted: نفدت المفاتيح أو النماذج — gemma-4-26b-a4b-it: HTTP 429 { "error": { "code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED" } } · gemma-4-31b-it: HTTP 429 { "error": { "code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED" } } · github:deepseek/DeepSeek-V3-0324: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:microsoft/Phi-4: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:xai/grok-3-mini: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK
```
شطر 1:
```
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/extract.py", line 172, in single
    return ver.ask(verify_prompt(title=title, excerpt=it["shown"], who=it["who"], question=question,
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/llm.py", line 289, in ask
    raise Exhausted("نفدت المفاتيح أو النماذج" + (f" — {detail}" if detail else ""))
fiqhlab_factory.llm.Exhausted: نفدت المفاتيح أو النماذج — gemma-4-26b-a4b-it: HTTP 429 { "error": { "code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED" } } · gemma-4-31b-it: HTTP 429 { "error": { "code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED" } } · github:deepseek/DeepSeek-V3-0324: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:microsoft/Phi-4: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:xai/grok-3-mini: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK
```
شطر 2:
```
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/extract.py", line 172, in single
    return ver.ask(verify_prompt(title=title, excerpt=it["shown"], who=it["who"], question=question,
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/llm.py", line 289, in ask
    raise Exhausted("نفدت المفاتيح أو النماذج" + (f" — {detail}" if detail else ""))
fiqhlab_factory.llm.Exhausted: نفدت المفاتيح أو النماذج — gemma-4-26b-a4b-it: HTTP 429 { "error": { "code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED" } } · gemma-4-31b-it: HTTP 429 { "error": { "code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED" } } · github:deepseek/DeepSeek-V3-0324: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:microsoft/Phi-4: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:xai/grok-3-mini: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK
```
- → python -m fiqhlab_factory.claims --lock
```
✗ masala:faraid.b22taqrir.salat_on_non_prophets_independently: حكمان متناقضان لـ«قيل» من المصدر نفسه بلا وسم رواية/وجه: HARAM ≠ MAKRUH (qawl:faraid.b22taqrir.salat_on_non_prophets_independently.other, qawl:faraid.b22taqrir.salat_on_non_prophets_independently.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
