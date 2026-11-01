# خلاصةُ شوط 2026-11-01 14:50Z — الخطوة: verify-family

- ==== بدء خط الإنتاج السحابيّ (الخطوة: verify-family)
- (D-289) تحقّقُ عائلةٍ أخرى لسقف العائلة
- → python -m fiqhlab_factory.family_verify faraid --deadline 1800
```
→ سقفُ العائلة في faraid: 1 قولاً — qawl:faraid.b280.butlan_al_wasiyya_li_warith.hanbali.3
→ ورقةٌ عمياء: 1 حقيقيّاً + 20 مزوّرة (البذرة 289)
✓ معايرةُ الحَكَم: رُدّت 20 من 20 مزوّرة (100%) — العتبة 85% · بلا حكم 0
✓ تحقّقُ عائلةٍ أخرى: {'accept': 1, 'reject': 0, 'abstain': 0, 'skipped': 0} · طُبّق: True
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 3575, 'R3': 329, 'R0': 838, 'R2': 54} — وتغيّر 1 قولاً في 1 ملفاً
```
- → python -m fiqhlab_factory.faraid_khilaf relink
```
✓ relink: رُقّي 1 ربطاً — (رمز × مذهب) مربوط 48 ⇐ 49 من 49
  + khilaf:al_wasiyya_li_warith@hanbali: qawl:faraid.b280.butlan_al_wasiyya_li_warith.hanbali.3 (R3)
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 35453 كياناً صحيحاً، والمعرّفات ثابتة
```
- ==== انتهى تحقّقُ العائلة — الإيداعُ إلى فرع claude/family-verified في خطوة المسار التالية
