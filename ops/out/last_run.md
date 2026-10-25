# خلاصةُ شوط 2026-10-25 00:52Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الوضوء (حزمة salah) على 1 شطر
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 14
- → python -m fiqhlab_factory.repair values salah
```
✓ bidayat_al_mujtahid.p15wudu.jsonl: +6 نصّ قيمة
✓ bidayat_al_mujtahid.p17wudu.jsonl: +10 نصّ قيمة
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0, 'named': 8}
```
- الشوطُ التالي في السلسلة: kitab=كتاب الوضوء remaining=1 
شطر 0:
```
✓ bidayat_al_mujtahid.p27wudu: {'masail': 2, 'aqwal': 9, 'snapped': 9, 'rejected_excerpt': 0, 'agreed': 8, 'disputed': 1, 'sabab': 2}
✓ bidayat_al_mujtahid.p29wudu: {'masail': 4, 'aqwal': 20, 'snapped': 20, 'rejected_excerpt': 0, 'agreed': 18, 'disputed': 2, 'sabab': 4}
✓ bidayat_al_mujtahid.p31wudu: {'masail': 12, 'aqwal': 37, 'snapped': 37, 'rejected_excerpt': 0, 'agreed': 35, 'disputed': 2, 'sabab': 8}
⏱ المهلة 1140ث: توقّفٌ نظيفٌ قبل bidayat_al_mujtahid.p33wudu (متوسّط القطعة 463ث)
تبقّى من كتاب الوضوء: 1 قطعة
{'masail': 12, 'aqwal': 37, 'snapped': 37, 'rejected_excerpt': 0, 'agreed': 35, 'disputed': 2, 'sabab': 8, 'remaining': 1}
```
- → python -m fiqhlab_factory.claims --lock
```
✗ text:salah.b23wudu.x.title.ar: حروف لاتينية داخل نص عربي
✗ text:salah.b23wudu.x.q.ar: حروف لاتينية داخل نص عربي
✗ masala:salah.b17wudu.al_ma_al_yaseer_khaltathu_najasa_lam_tughayyirhu: حكمان متناقضان لـ«maliki» من المصدر نفسه بلا وسم رواية/وجه: FASID ≠ MAKRUH (qawl:salah.b17wudu.al_ma_al_yaseer_khaltathu_najasa_lam_tughayyirhu.maliki.2, qawl:salah.b17wudu.al_ma_al_yaseer_khaltathu_najasa_lam_tughayyirhu.maliki.3)
✗ masala:salah.b27wudu.naqd_alwudu_bilnaum: حكمان متناقضان لـ«قوم من العلماء» من المصدر نفسه بلا وسم رواية/وجه: MUNTAFI ≠ WAJIB (qawl:salah.b27wudu.naqd_alwudu_bilnaum.other, qawl:salah.b27wudu.naqd_alwudu_bilnaum.other.2)
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.claims --lock
- (5) الفحص
- ⛔ الفحص أحمر (1) — انظر آخر السجل
