# خلاصةُ شوط 2026-11-01 10:47Z — الخطوة: verify-family

- ==== بدء خط الإنتاج السحابيّ (الخطوة: verify-family)
- (D-289) تحقّقُ عائلةٍ أخرى لسقف العائلة
- → python -m fiqhlab_factory.family_verify faraid --deadline 1800
```
→ سقفُ العائلة في faraid: 7 قولاً — qawl:faraid.b114.khuntha_mushkil_inheritance_rules.maliki.3, qawl:faraid.b148.waqf_ma_zad_ala_al_yaqin_lil_khuntha_al_marju.hanbali, qawl:faraid.b162.irth_alqatil_khata.hanafi.4, qawl:faraid.b194.dafw_miraath_shuraka_hamal.shafii.3, qawl:faraid.b280.butlan_al_wasiyya_li_warith.hanafi, qawl:faraid.b280.butlan_al_wasiyya_li_warith.maliki, qawl:faraid.b280.butlan_al_wasiyya_li_warith.shafii
→ ورقةٌ عمياء: 7 حقيقيّاً + 20 مزوّرة (البذرة 289)
⏸ استراحةُ 429 (60ث) عند البند c026، المحاولة 1
⏸ استراحةُ 429 (60ث) عند البند c026، المحاولة 2
✓ معايرةُ الحَكَم: رُدّت 19 من 20 مزوّرة (95%) — العتبة 85% · بلا حكم 0
✓ تحقّقُ عائلةٍ أخرى: {'accept': 7, 'reject': 0, 'abstain': 0, 'skipped': 0} · طُبّق: True
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 3575, 'R3': 328, 'R0': 837, 'R2': 54} — وتغيّر 7 قولاً في 5 ملفاً
```
- → python -m fiqhlab_factory.faraid_khilaf relink
```
✓ relink: رُقّي 7 ربطاً — (رمز × مذهب) مربوط 41 ⇐ 48 من 49
  + khilaf:al_qatil_khataan_la_yarith@hanafi: qawl:faraid.b162.irth_alqatil_khata.hanafi.4 (R3)
  + khilaf:al_wasiyya_li_warith@hanafi: qawl:faraid.b280.butlan_al_wasiyya_li_warith.hanafi (R3)
  + khilaf:al_wasiyya_li_warith@maliki: qawl:faraid.b280.butlan_al_wasiyya_li_warith.maliki (R3)
  + khilaf:al_wasiyya_li_warith@shafii: qawl:faraid.b280.butlan_al_wasiyya_li_warith.shafii (R3)
  + khilaf:haml_la_hadda_li_adadih@shafii: qawl:faraid.b194.dafw_miraath_shuraka_hamal.shafii.3 (R3)
  + khilaf:khuntha_al_adarr_wa_al_waqf@hanbali: qawl:faraid.b148.waqf_ma_zad_ala_al_yaqin_lil_khuntha_al_marju.hanbali (R3)
  + khilaf:khuntha_nisf_al_mirathayn@maliki: qawl:faraid.b114.khuntha_mushkil_inheritance_rules.maliki.3 (R3)
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 35445 كياناً صحيحاً، والمعرّفات ثابتة
```
- ==== انتهى تحقّقُ العائلة — الإيداعُ إلى فرع claude/family-verified في خطوة المسار التالية
