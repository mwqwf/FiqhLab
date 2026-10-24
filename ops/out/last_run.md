# خلاصةُ شوط 2026-10-24 20:57Z — الخطوة: extract

- ==== بدء خط الإنتاج السحابيّ (الخطوة: extract)
- (1) استخراج src:bidayat-al-mujtahid > كتاب الوضوء (حزمة salah) على أربعة أشطار
- انتهى الاستخراج — قطع src:bidayat-al-mujtahid في salah: 0
- → python -m fiqhlab_factory.claims --lock
```
✓ الدعاوى: 6544 كياناً صحيحاً، والمعرّفات ثابتة
```
- (5) الفحص
- ✓ الفحص أخضر
- → python -m fiqhlab_factory.ready salah
```
— ما يمنع حزمةَ «salah» (مقيساً من البناء) —
  أقوالٌ حيّة: 0 (سوى 0 مقاعَدة) · منها R0: 0 · طابورٌ يحسمه التحكيم: 5
  حرّاس: ثقةٌ 0 · قيمٌ 0 · حوافُّ 0 · مدوّنةٌ 0
  التعدادُ الشامل (D-141): لم يُبدأ — python -m fiqhlab_factory.audit_visual census salah
  ⛔ salah: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)
```
- ==== انتهى خط الإنتاج
