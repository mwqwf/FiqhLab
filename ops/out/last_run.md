# خلاصةُ شوط 2026-10-27 16:46Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:al-muhadhdhab > كتاب الفرائض (حزمة faraid) على 3 شطر
- انتهى الاستخراج — قطع src:al-muhadhdhab في faraid: 4
- → python -m fiqhlab_factory.repair values faraid
```
✓ masala:zakat.b237zakat.ijma_nisab_alibl: أُعلن 1 متغيّراً، وأُصلح 0 قولاً
✓ masala:zakat.b237zakat.zakat_alibl_above_120: أُعلن 1 متغيّراً، وأُصلح 0 قولاً
✓ masala:zakat.b237zakat.zakat_almadan: أُعلن 1 متغيّراً، وأُصلح 0 قولاً
✓ masala:zakat.b243zakat.x: أُعلن 1 متغيّراً، وأُصلح 1 قولاً
✓ الإصلاح: {'masail': 4, 'declared': 4, 'fixed': 1, 'agreed': 1, 'disputed': 0, 'failed': 8}
```
- → python -m fiqhlab_factory.trust --reindex
```
وسمٌ آليٌّ للخلاف داخل المذهب (faraid): 0 قولاً
```
- الشوطُ التالي في السلسلة: kitab=كتاب الفرائض remaining=7 
شطر 0:
```
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/extract.py", line 172, in single
    return ver.ask(verify_prompt(title=title, excerpt=it["shown"], who=it["who"], question=question,
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/llm.py", line 286, in ask
    raise Exhausted("نفدت المفاتيح أو النماذج" + (f" — {detail}" if detail else ""))
fiqhlab_factory.llm.Exhausted: نفدت المفاتيح أو النماذج — gemma-4-26b-a4b-it: HTTP 429 { "error": { "code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED" } } · gemma-4-31b-it: HTTP 429 { "error": { "code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED" } } · github:deepseek/DeepSeek-V3-0324: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:microsoft/Phi-4: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:xai/grok-3-mini: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK
```
شطر 1:
```
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/extract.py", line 172, in single
    return ver.ask(verify_prompt(title=title, excerpt=it["shown"], who=it["who"], question=question,
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/llm.py", line 286, in ask
    raise Exhausted("نفدت المفاتيح أو النماذج" + (f" — {detail}" if detail else ""))
fiqhlab_factory.llm.Exhausted: نفدت المفاتيح أو النماذج — gemma-4-26b-a4b-it: HTTP 429 { "error": { "code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED" } } · gemma-4-31b-it: HTTP 429 { "error": { "code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED" } } · github:deepseek/DeepSeek-V3-0324: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:microsoft/Phi-4: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:xai/grok-3-mini: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK
```
شطر 2:
```
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/extract.py", line 172, in single
    return ver.ask(verify_prompt(title=title, excerpt=it["shown"], who=it["who"], question=question,
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/llm.py", line 286, in ask
    raise Exhausted("نفدت المفاتيح أو النماذج" + (f" — {detail}" if detail else ""))
fiqhlab_factory.llm.Exhausted: نفدت المفاتيح أو النماذج — gemma-4-26b-a4b-it: HTTP 429 { "error": { "code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED" } } · gemma-4-31b-it: HTTP 429 { "error": { "code": 429, "message": "Resource has been exhausted (e.g. check quota).", "status": "RESOURCE_EXHAUSTED" } } · github:deepseek/DeepSeek-V3-0324: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:microsoft/Phi-4: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:xai/grok-3-mini: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK
```
- لا بندَ شارداً ولا كتابَ معلّقاً — تقف السلسلة
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 21024 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready zakat
```
  التعدادُ الشامل (D-141): لم يُبدأ — python -m fiqhlab_factory.audit_visual census zakat
  ⛔ 4 قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم (في الطابور 7 بنداً)
  ⛔ 6 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 29 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 11 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 2 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ zakat: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 11 — أوّلُها: masala:zakat.b231zakat.zakat_plant_types: المتغيّرُ var:zakat.b231zakat.crop_nature يفرّق القائلين ولا يغيّر الحكم (WAJIB) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- ==== انتهى خط الإنتاج
