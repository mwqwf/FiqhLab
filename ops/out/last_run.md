# خلاصةُ شوط 2026-11-01 13:14Z — الخطوة: verify-family

- ==== بدء خط الإنتاج السحابيّ (الخطوة: verify-family)
- (D-289) تحقّقُ عائلةٍ أخرى لسقف العائلة
- → python -m fiqhlab_factory.family_verify faraid --deadline 1800
```
→ سقفُ العائلة في faraid: 1 قولاً — qawl:faraid.b280.butlan_al_wasiyya_li_warith.hanbali.2
→ ورقةٌ عمياء: 1 حقيقيّاً + 20 مزوّرة (البذرة 289)
✓ معايرةُ الحَكَم: رُدّت 20 من 20 مزوّرة (100%) — العتبة 85% · بلا حكم 0
✓ تحقّقُ عائلةٍ أخرى: {'accept': 0, 'reject': 1, 'abstain': 0, 'skipped': 0} · طُبّق: True
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R1': 3576, 'R3': 328, 'R0': 837, 'R2': 54} — وتغيّر 0 قولاً في 0 ملفاً
```
- → python -m fiqhlab_factory.faraid_khilaf relink
```
✓ relink: رُقّي 0 ربطاً — (رمز × مذهب) مربوط 48 ⇐ 48 من 49
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 35449 كياناً صحيحاً، والمعرّفات ثابتة
```
- ==== انتهى تحقّقُ العائلة — الإيداعُ إلى فرع claude/family-verified في خطوة المسار التالية
