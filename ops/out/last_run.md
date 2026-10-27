# خلاصةُ شوط 2026-10-27 06:39Z — الخطوة: critical

- ==== بدء خط الإنتاج السحابيّ (الخطوة: critical)
- (⚡) المسارُ الحرج مركّباً (D-108)
- → python -m fiqhlab_factory.adjudicate salah --deadline 2100
```
✗ لا تحكيمَ اليوم: نفدت الحصة أثناء المعايرة بعد 0 من 20 — لا حكمَ على الحَكَم اليوم، ويُستأنف غداً بلا تغيير عتبة [ghazure:Mistral-small: URLError <urlopen error [Errno -2] Name or service not known> · ghazure:gpt-4.1-mini: URLError <urlopen error [Errno -2] Name or service not known> · github:meta/Llama-4-Scout-17B-16E-Instruct: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:mistral-ai/mistral-small-2503: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:openai/gpt-4.1-mini: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK]
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 1667, 'R0': 523, 'R3': 119, 'R2': 43} — وتغيّر 0 قولاً في 0 ملفاً
```
- → python -m fiqhlab_factory.corroborate salah bidayat_al_mujtahid al_mughni
```
{'matched': 0, 'unmatched': 0, 'claims_joined': 0, 'qawl_added': 0}
```
- → python -m fiqhlab_factory.sabab verify salah --limit 40
```
✓ تحقّقُ أسباب الخلاف: {'asked': 0, 'accepted': 0, 'rejected': 0, 'skipped': 27}
```
- → python -m fiqhlab_factory.edges_harvest verify salah --limit 40
```
✓ تحقّقُ الحوافّ المحكيّة: {'asked': 0, 'accepted': 0, 'rejected': 0, 'skipped': 15}
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 16911 كياناً صحيحاً، والمعرّفات ثابتة
```
- ⚠️ لا ImageMagick على المشغّل — تُحفظ الأوراقُ خاماً بلا إعادة ضغط
- → python -m fiqhlab_factory.audit_visual fetch-leaves salah --workers 4 --timeout 60 --deadline 300
```
✓ أوراق التدقيق: {'needed': 170, 'had': 170, 'fetched': 0, 'failed': 0, 'late': 0, 'mb': 40.0}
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
- ⛔ التحكيمُ لم يحسم بندًا في هذا الشوط (الطابور 104 ⇐ 104) — تقف سلسلةُ التحكيم؛ انظر سطرَ «لا تحكيمَ اليوم» أعلاه
- ==== انتهى المسارُ الحرج — الإيداعُ والدفعُ في خطوة المسار التالية
