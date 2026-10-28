# خلاصةُ شوط 2026-10-28 17:44Z — الخطوة: critical

- ==== بدء خط الإنتاج السحابيّ (الخطوة: critical)
- (⚡) المسارُ الحرج مركّباً (D-108)
- → python -m fiqhlab_factory.adjudicate salah --deadline 2100
```
✗ لا تحكيمَ اليوم: نفدت الحصة أثناء المعايرة بعد 0 من 20 — لا حكمَ على الحَكَم اليوم، ويُستأنف غداً بلا تغيير عتبة [github:meta/Llama-4-Scout-17B-16E-Instruct: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:mistral-ai/mistral-small-2503: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:openai/gpt-4.1-mini: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK]
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 2516, 'R3': 307, 'R0': 490, 'R2': 46} — وتغيّر 0 قولاً في 0 ملفاً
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
✗ masala:salah.b80ikhtiyar.idtija_bad_sunnat_fajr: حكمان متناقضان لـ«طائفة من الفقهاء» من المصدر نفسه بلا وسم رواية/وجه: MAKRUH ≠ MANDUB (qawl:salah.b80ikhtiyar.idtija_bad_sunnat_fajr.other, qawl:salah.b80ikhtiyar.idtija_bad_sunnat_fajr.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- ⚠️ لا ImageMagick على المشغّل — تُحفظ الأوراقُ خاماً بلا إعادة ضغط
- → python -m fiqhlab_factory.audit_visual fetch-leaves salah --workers 4 --timeout 60 --deadline 300
```
✓ أوراق التدقيق: {'needed': 221, 'had': 212, 'fetched': 9, 'failed': 0, 'late': 0, 'mb': 57.6}
```
- → python -m fiqhlab_factory.audit_visual leaves salah
```
✓	121	8	qa/audits/leaves/zad-al-maad/121.jpg
✓	123	4	qa/audits/leaves/zad-al-maad/123.jpg
✓	125	1	qa/audits/leaves/zad-al-maad/125.jpg
✓	130	6	qa/audits/leaves/zad-al-maad/130.jpg
✓	131	5	qa/audits/leaves/zad-al-maad/131.jpg
✓	132	1	qa/audits/leaves/zad-al-maad/132.jpg
✓	133	25	qa/audits/leaves/zad-al-maad/133.jpg
— 221 ورقة مطلوبة لدعاوى salah النشطة: موجودٌ 221 وناقصٌ 0
```
- ⛔ التحكيمُ لم يحسم بندًا في هذا الشوط (الطابور 41 ⇐ 41) — تقف سلسلةُ التحكيم؛ انظر سطرَ «لا تحكيمَ اليوم» أعلاه
- ==== انتهى المسارُ الحرج — الإيداعُ والدفعُ في خطوة المسار التالية
