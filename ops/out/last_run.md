# خلاصةُ شوط 2026-10-27 05:40Z — الخطوة: books

- ==== بدء خط الإنتاج السحابيّ (الخطوة: critical)
- (⚡) المسارُ الحرج مركّباً (D-108)
- → python -m fiqhlab_factory.adjudicate salah --deadline 2100
```
→ مصالحةُ الطابور: {'added': 4, 'stale': 10}
✗ لا تحكيمَ اليوم: نفدت الحصة أثناء المعايرة بعد 0 من 20 — لا حكمَ على الحَكَم اليوم، ويُستأنف غداً بلا تغيير عتبة [github:meta/Llama-4-Scout-17B-16E-Instruct: JSONDecodeError Expecting value: line 1 column 1 (char 0) · github:mistral-ai/mistral-small-2503: JSONDecodeError Expecting value: line 1 column 1 (char 0) · github:openai/gpt-4.1-mini: JSONDecodeError Expecting value: line 1 column 1 (char 0)]
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 1661, 'R0': 519, 'R3': 119, 'R2': 43} — وتغيّر 42 قولاً في 16 ملفاً
```
- → python -m fiqhlab_factory.corroborate salah bidayat_al_mujtahid al_mughni
```
✓ books.json: 8 كتاباً بلا خطأ شكل
2026-10-27 05:40 بدء hashiyat-al-bajuri-shanshuri: الأوراق 0–217 من AAlexandrina-101583
2026-10-27 05:40 hashiyat-al-bajuri-shanshuri: قُرئ 218 من 218 ورقة (هذا الشوط: 0)
✓ hashiyat-al-bajuri-shanshuri.jsonl: 218 صفحة ← 370 مقطعاً · 1 كتاباً
✓ hashiyat_al_bajuri_shanshuri.p61: {'masail': 6, 'aqwal': 11, 'snapped': 10, 'rejected_excerpt': 1, 'agreed': 6, 'disputed': 4}
⏱ المهلة 900ث: توقّفٌ نظيفٌ قبل hashiyat_al_bajuri_shanshuri.p65 (أطول قطعة 633ث)
تبقّى من كتاب الفرائض: 33 قطعة
{'masail': 6, 'aqwal': 11, 'snapped': 10, 'rejected_excerpt': 1, 'agreed': 6, 'disputed': 4, 'remaining': 33}
2026-10-27 05:51 hashiyat-al-bajuri-shanshuri: استُخرج 1 قطعة وبقي 33 — يُستأنف في الشوط التالي
2026-10-27 05:51 ==== انتهى خط الكتب
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 16908 كياناً صحيحاً، والمعرّفات ثابتة
```
- ⚠️ لا ImageMagick على المشغّل — تُحفظ الأوراقُ خاماً بلا إعادة ضغط
- → python -m fiqhlab_factory.audit_visual fetch-leaves salah --workers 4 --timeout 60 --deadline 300
```
  ⛔ 16 قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)
  ⛔ 35 مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)
  ⛔ 1 قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)
  ⛔ 114 قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)
  ⛔ faraid: آخر تدقيق لم يجتز (مرّت 1 مزوّرة: claim:5ce5ff45a9695be8(condition→correct) · الدقّة 97.50% دون العتبة 98%)
  ⛔ faraid: 417 دعوى في الحزمة اليوم ليست في مجتمع الورقة faraid.v6.jsonl (أوّلها claim:02bb18a359342ca1) — أعد السحب (D-140)
  ⛔ faraid: التعدادُ الشامل (faraid.census.jsonl) لم يكتمل — موثوقٌ صحيح 645 من 821 · خطأ 0 · مشتبه 0 · بلا حكمٍ موثوق 176 (D-141)
  ⛔ مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها: 16 — أوّلُها: masala:faraid.b115.divorce_in_terminal_illness_inheritance: المتغيّرُ var:faraid.b115.divorce_type يفرّق القائلين ولا يغيّر الحكم (THABIT) — سؤالُ قيمةٍ لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)
```
- → python -m fiqhlab_factory.audit_visual leaves salah
```
✓	178	12	qa/audits/leaves/bidayat-al-mujtahid/178.jpg
✓	179	8	qa/audits/leaves/bidayat-al-mujtahid/179.jpg
✓	180	12	qa/audits/leaves/bidayat-al-mujtahid/180.jpg
✓	181	4	qa/audits/leaves/bidayat-al-mujtahid/181.jpg
✓	182	4	qa/audits/leaves/bidayat-al-mujtahid/182.jpg
✓	183	9	qa/audits/leaves/bidayat-al-mujtahid/183.jpg
✓	184	0	qa/audits/leaves/bidayat-al-mujtahid/184.jpg
— 170 ورقة مطلوبة لدعاوى salah النشطة: موجودٌ 170 وناقصٌ 0
```
- الشوطُ التالي في السلسلة: critical (salah · بقي 104 بنداً في الطابور)
- ==== انتهى المسارُ الحرج — الإيداعُ والدفعُ في خطوة المسار التالية
