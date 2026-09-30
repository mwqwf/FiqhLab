# خلاصةُ شوط 2026-09-30 07:25Z — الخطوة: all

- ==== بدء خط الإنتاج السحابيّ (الخطوة: all)
- (1) استخراج src:al-mughni > كتاب الفرائض (حزمة faraid) على أربعة أشطار
- انتهى الاستخراج — قطع src:al-mughni في faraid: 54
- → python -m fiqhlab_factory.repair faraid
```
✓ لا بند من هذا الصنف
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R0': 221, 'R1': 402, 'R3': 62} — وتغيّر 0 قولاً في 0 ملفاً
```
- → python -m fiqhlab_factory.reextract faraid
```
✓ qawl:faraid.b62.jadd_with_ikwah.zahiri: نازع المدقّق
✓ qawl:faraid.b86.tanzil_al_ammah.hanbali: وافق المدقّق
✓ qawl:faraid.b86.tanzil_al_khalah.hanbali: وافق المدقّق
✓ qawl:faraid.b154.gamm_siham_al_muqar_bih_ila_al_muqir_ind_abu_hanifa.hanafi: وافق المدقّق
✓ qawl:faraid.b170.islam_kafir_qabla_qismat_mirath.hanbali: وافق المدقّق
✓ qawl:faraid.b198.khuruj_bad_al_walad_hayan_thuma_infisaluhu_mayitan.shafii: وافق المدقّق
✓ qawl:faraid.b162.irth_alqatil_khata.zahiri: وافق المدقّق
✓ إعادة الاستخراج: {'tried': 23, 'resnapped': 10, 'not_found': 13, 'failed': 3, 'agreed': 7, 'disputed': 3}
```
- → python -m fiqhlab_factory.repair values faraid
```
✓ نصوص القيم: {'vars': 0, 'values': 0, 'failed': 0}
```
- → python -m fiqhlab_factory.adjudicate faraid
```
✗ لا تحكيمَ اليوم: نفدت الحصة أثناء المعايرة بعد 0 من 20 — لا حكمَ على الحَكَم اليوم، ويُستأنف غداً بلا تغيير عتبة
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R0': 224, 'R1': 406, 'R3': 65} — وتغيّر 3 قولاً في 2 ملفاً
```
- (1ج) خطّ كتب المذاهب
- → python -m fiqhlab_factory.audit_visual cycle faraid --limit 60
```
→ لا يُبدأ التدقيقُ بعد: في الطابور 215 بنداً يحسمها التحكيم (D-048)، وحسمُها يكبّر المجتمعَ فيُبطل الورقة. شغّل `adjudicate` أوّلاً (أو `--force` إن كنتَ تريد قياساً لا شحناً).
```
- → python -m fiqhlab_factory.corroborate faraid bidayat_al_mujtahid al_mughni
```
    print(run(*sys.argv[1:4]))
          ^^^^^^^^^^^^^^^^^^^
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/corroborate.py", line 65, in run
    ans, _ = client.ask(MATCH_PROMPT.format(a=primary, b=secondary, listing=listing, q=q), tag=f"match:{m['id']}")
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/home/runner/work/FiqhLab/FiqhLab/factory/fiqhlab_factory/llm.py", line 240, in ask
    raise Exhausted("نفدت المفاتيح أو النماذج")
fiqhlab_factory.llm.Exhausted: نفدت المفاتيح أو النماذج
```
- ⚠️ فشلت (1): python -m fiqhlab_factory.corroborate faraid bidayat_al_mujtahid al_mughni
- → python -m fiqhlab_factory.sabab harvest faraid bidayat-al-mujtahid al-mughni
```
✓ مرشّحو سبب الخلاف: 5 — مربوطٌ بمسألة 4 · عامٌّ للباب 1 · بلا ربط 0 ⇐ qa/sabab_candidates.jsonl
```
- → python -m fiqhlab_factory.sabab verify faraid --limit 40
```
✓ تحقّقُ أسباب الخلاف: {'asked': 3, 'accepted': 1, 'rejected': 2, 'skipped': 2}
```
- → python -m fiqhlab_factory.edges_harvest harvest faraid bidayat-al-mujtahid al-mughni
```
✓ مرشّحو الحوافّ المحكيّة: 15 ⇐ qa/edge_candidates.jsonl
  - qaida: 6 — مربوطٌ 3 · بلا ربط 3
  - asl: 5 — مربوطٌ 4 · بلا ربط 1
  - exception: 4 — مربوطٌ 2 · بلا ربط 2
```
- → python -m fiqhlab_factory.edges_harvest verify faraid --limit 40
