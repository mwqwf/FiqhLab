# MW.6 — ancestor ambiguity, 2026-11-03

## Scope

The English parser now recognizes `ancestor` and `ancestors` as an unspecified relation. It asks `UNKNOWN_RELATIVE` and does not infer a supported heir class, generation, side, or deceased sex. Explicit male/female modifiers do not turn the relation into a grandfather or grandmother.

This is a narrow parser repair, not a shipping approval. English remains gated by the existing independent-evaluation requirement. No source claims, ranks, corpus labels, UI, or release gates changed.

## Safety paths

- Negative mentions remain excluded; adjacent independently named heirs survive.
- Singular and plural possessive chains and `of` chains containing an ancestor remain ambiguous as a whole. Their descendants are not silently filled as the deceased's own children.
- Nested numeric determiners are consumed only on the ancestor path. Counts outside the supported range are not invented.
- A plural-possessive apostrophe is retained only after an attached `ancestors`, with a word/number following and no list conjunction. Quoted mentions at tested list/sentence boundaries remain questions.
- Whole-word matching excludes `ancestral`, `ancestry`, and `ancestorhood`.

## Evidence and limits

Baseline synthetic tests failed in 4 of 6 test methods. The first repair passed the prior parser suite, but independent review found plural possessives, nested counts, and quoted-list boundaries that needed additional regressions. These were repaired before final delivery.

Final clean local Kotlin run: 100 engine + 219 faraid (211 prior and 8 new test methods) + 66 zakat; 385 total, zero failures/errors/skips. `WasfParserTest` includes the existing Arabic/English/book/store regression corpora. An independent Java probe passed 15 additional synthetic phrases against the final compiled parser.

The source baseline is WasfEn.kt SHA-256 `6d879820766143f1a28615ffa827942f6a3591ac12b8b2edecaeed02a3db2d08` (the already-delivered parent-phrase v2). The engine here is the existing 100-test baseline, not the pending lab-engine port. Integrators must compare the parser baseline and retest the combined tree if other changes land.

No Rumsey holdout was executed or copied into development data. This makes no new independent accuracy claim and does not repair the remaining unrelated English fills. No Android, APK, factory-wide run, device/emulator test, remote write, or GitHub Actions run occurred in this repair.

## Integration above 2c89da9f

The reviewed parser and eight synthetic test methods were integrated above the current lab UI tree. A clean offline run re-executed all 58 Gradle tasks: 153 engine + 219 faraid + 66 zakat + 211 app tests, 649 total, with zero failures/errors/skips, and assembleDebug succeeded. Screenshot verification ran without record mode. This supersedes the repair-only Android/build limit above, not its independent-accuracy limitation.

No factory-wide rerun, device/emulator test, or holdout evaluation was performed. The factory, source data, rank gates, and English shipping status remain unchanged. The delivery changes only the parser, its new synthetic test file, this report, and an appended STATE entry.
