# خلاصةُ شوط 2026-11-01 20:02Z — الخطوة: verify-family

- ==== بدء خط الإنتاج السحابيّ (الخطوة: verify-family)
- (D-289) تحقّقُ عائلةٍ أخرى لسقف العائلة
- → python -m fiqhlab_factory.family_verify faraid --deadline 1800
```
→ سقفُ العائلة في faraid: 2 قولاً — qawl:faraid.b306.tashrik_in_mushtaraka.other.3, qawl:faraid.b306.tashrik_in_mushtaraka.other.4
→ ورقةٌ عمياء: 4 حقيقيّاً + 20 مزوّرة (البذرة 289)
✓ معايرةُ الحَكَم: رُدّت 20 من 20 مزوّرة (100%) — العتبة 85% · بلا حكم 0
✓ تحقّقُ عائلةٍ أخرى: {'accept': 4, 'reject': 0, 'abstain': 0, 'skipped': 0} · طُبّق: True
```
- → python -m fiqhlab_factory.trust --reindex
```
✓ أُعيد احتساب الرتب: {'R2': 154, 'R3': 390, 'R1': 3414, 'R0': 838} — وتغيّر 2 قولاً في 1 ملفاً
```
- → python -m fiqhlab_factory.faraid_khilaf relink
```
✓ relink: رُقّي 0 ربطاً — (رمز × مذهب) مربوط 49 ⇐ 49 من 49
```
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 35780 كياناً صحيحاً، والمعرّفات ثابتة
```
- ==== انتهى تحقّقُ العائلة — الإيداعُ إلى فرع claude/family-verified في خطوة المسار التالية
