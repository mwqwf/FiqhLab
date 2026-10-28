# خلاصةُ شوط 2026-10-27 21:47Z — الخطوة: critical

- ==== بدء خط الإنتاج السحابيّ (الخطوة: critical)
- (⚡) المسارُ الحرج مركّباً (D-108)
- → python -m fiqhlab_factory.adjudicate salah --deadline 2100
```
✗ لا تحكيمَ اليوم: نفدت الحصة أثناء المعايرة بعد 0 من 20 — لا حكمَ على الحَكَم اليوم، ويُستأنف غداً بلا تغيير عتبة [github:meta/Llama-4-Scout-17B-16E-Instruct: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:mistral-ai/mistral-small-2503: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK · github:openai/gpt-4.1-mini: ValueError ردٌّ غيرُ JSON: HTTP 200 · text/plain · OK]
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 2391, 'R3': 277, 'R0': 495, 'R2': 46} — وتغيّر 85 قولاً في 44 ملفاً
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
✗ masala:salah.b100.travel_on_friday: حكمان متناقضان لـ«hanbali» من المصدر نفسه بلا وسم رواية/وجه: JAIZ ≠ LA_YAJUZ (qawl:salah.b100.travel_on_friday.hanbali, qawl:salah.b100.travel_on_friday.hanbali.2)
✗ masala:salah.b132.qasr_ahli_makkah_arafa: حكمان متناقضان لـ«hanbali» من المصدر نفسه بلا وسم رواية/وجه: JAIZ ≠ LA_YAJUZ (qawl:salah.b132.qasr_ahli_makkah_arafa.hanbali, qawl:salah.b132.qasr_ahli_makkah_arafa.hanbali.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- ⚠️ لا ImageMagick على المشغّل — تُحفظ الأوراقُ خاماً بلا إعادة ضغط
- → python -m fiqhlab_factory.audit_visual fetch-leaves salah --workers 4 --timeout 60 --deadline 300
```
✓ أوراق التدقيق: {'needed': 212, 'had': 169, 'fetched': 43, 'failed': 0, 'late': 0, 'mb': 54.5}
```
- → python -m fiqhlab_factory.audit_visual leaves salah
```
✓	119	2	qa/audits/leaves/zad-al-maad/119.jpg
✓	120	0	qa/audits/leaves/zad-al-maad/120.jpg
✓	121	6	qa/audits/leaves/zad-al-maad/121.jpg
✓	123	3	qa/audits/leaves/zad-al-maad/123.jpg
✓	130	4	qa/audits/leaves/zad-al-maad/130.jpg
✓	131	3	qa/audits/leaves/zad-al-maad/131.jpg
✓	133	14	qa/audits/leaves/zad-al-maad/133.jpg
— 212 ورقة مطلوبة لدعاوى salah النشطة: موجودٌ 212 وناقصٌ 0
```
- ⛔ التحكيمُ لم يحسم بندًا في هذا الشوط (الطابور 34 ⇐ 34) — تقف سلسلةُ التحكيم؛ انظر سطرَ «لا تحكيمَ اليوم» أعلاه
- ==== انتهى المسارُ الحرج — الإيداعُ والدفعُ في خطوة المسار التالية
