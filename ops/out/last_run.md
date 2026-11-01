# خلاصةُ شوط 2026-11-01 03:51Z — الخطوة: verify-family

- ==== بدء خط الإنتاج السحابيّ (الخطوة: verify-family)
- (D-289) تحقّقُ عائلةٍ أخرى لسقف العائلة
- → python -m fiqhlab_factory.family_verify faraid --deadline 1800
```
→ سقفُ العائلة في faraid: 7 قولاً — qawl:faraid.b114.khuntha_mushkil_inheritance_rules.shafii.3, qawl:faraid.b194.miqdar_al_mouqaf_lil_hamal.hanafi, qawl:faraid.b230.taarud_akthariya_asbaqiya_khuntha.maliki.2, qawl:faraid.b292.malik_vs_zaid_special_case.maliki.2, qawl:faraid.b306.tashrik_in_mushtaraka.maliki, qawl:faraid.b314.qismat_al_tarikah_in_mata_bad_al_waratha_bi_nafs_al_jihah.maliki, qawl:faraid.b66.tawrith_aljadd_ma_alikhwah.maliki.4
→ ورقةٌ عمياء: 7 حقيقيّاً + 20 مزوّرة (البذرة 289)
✓ معايرةُ الحَكَم: رُدّت 19 من 20 مزوّرة (95%) — العتبة 85% · بلا حكم 0
✓ تحقّقُ عائلةٍ أخرى: {'accept': 5, 'reject': 2, 'abstain': 0, 'skipped': 0} · طُبّق: True
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 3577, 'R3': 319, 'R0': 836, 'R2': 54} — وتغيّر 5 قولاً في 5 ملفاً
```
- → python -m fiqhlab_factory.faraid_khilaf relink
```
✓ relink: رُقّي 2 ربطاً — (رمز × مذهب) مربوط 37 ⇐ 39 من 49
  + khilaf:jadd_muqasama@maliki: qawl:faraid.b66.tawrith_aljadd_ma_alikhwah.maliki.4 (R3)
  + khilaf:malikiyya@maliki: qawl:faraid.b292.malik_vs_zaid_special_case.maliki.2 (R3)
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 35403 كياناً صحيحاً، والمعرّفات ثابتة
```
- ==== انتهى تحقّقُ العائلة — الإيداعُ إلى فرع claude/family-verified في خطوة المسار التالية
