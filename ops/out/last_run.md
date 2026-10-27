# خلاصةُ شوط 2026-10-27 05:55Z — الخطوة: critical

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
✓ الدعاوى: 16821 كياناً صحيحاً، والمعرّفات ثابتة
```
- ⚠️ لا ImageMagick على المشغّل — تُحفظ الأوراقُ خاماً بلا إعادة ضغط
- → python -m fiqhlab_factory.audit_visual fetch-leaves salah --workers 4 --timeout 60 --deadline 300
```
✓ أوراق التدقيق: {'needed': 170, 'had': 0, 'fetched': 170, 'failed': 0, 'late': 0, 'mb': 40.0}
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
