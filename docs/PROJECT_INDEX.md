# فهرس المشروع الآليّ — `FiqhLab`

> ⛔ مولَّد آلياً بـ`tools/agents/gen_project_index.py` (سير عمل `project-index` عند الدفع إلى الفرع الرئيسيّ). لا تعدّله يدوياً.
> الحالة والخطة والعمل المفتوح في `docs/PROJECT_STATE.md` (يحدّثها الوكلاء في كل تغيير).

## وحدات Gradle
`:engine` · `:plugins:faraid` · `:plugins:zakat` · `:app`

## البنية (عدد الملفات المتتبَّعة)
| المجلد | الملفات |
|---|---|
| `.agents/` | 229 |
| `.github/` | 6 |
| `app/` | 114 |
| `claims/` | 472 |
| `docs/` | 86 |
| `engine/` | 48 |
| `factory/` | 278 |
| `gradle/` | 2 |
| `ops/` | 1388 |
| `packs/` | 60 |
| `packs_dev/` | 3 |
| `plugins/` | 59 |
| `qa/` | 3525 |
| `scripts/` | 19 |
| `site/` | 4 |
| `store_assets/` | 20 |
| `tools/` | 1 |

## سير العمل (6)
| الملف | الاسم | المحفّزات | الجدول (cron UTC) | المشغّل |
|---|---|---|---|---|
| `app-build.yml` | app-build | workflow_dispatch | — | ubuntu |
| `factory-daily.yml` | factory-daily | workflow_dispatch | — | ubuntu |
| `fetch-leaves.yml` | fetch-leaves | workflow_dispatch | — | ubuntu |
| `journey.yml` | journey | workflow_dispatch | — | ubuntu |
| `project-index.yml` | project-index | push, workflow_dispatch | — | ubuntu |
| `release.yml` | release | push, workflow_dispatch, repository_dispatch | — | ubuntu |

## المهارات (24) — `.agents/skills/` (و`.claude/skills/` روابط لها)
`adaptive` (مركزية) · `agp-9-upgrade` (مركزية) · `android-cli` (مركزية) · `android-performance` (مركزية) · `android-play-aso` (مركزية) · `android-security-hardening` (مركزية) · `arabic-rtl-and-islamic-typography` (مركزية) · `automation-first` (مركزية) · `edge-to-edge` (مركزية) · `fiqhlab-engineering` (مركزية) · `google-play-publish` (مركزية) · `kotlin-tooling-agp9-migration` (مركزية) · `mwqwf-workflow` (مركزية) · `navigation-3` (مركزية) · `navigation-event` (مركزية) · `play-policy-insights` (مركزية) · `project-registry` (مركزية) · `receiving-code-review` (مركزية) · `systematic-debugging` (مركزية) · `test-driven-development` (مركزية) · `testing-setup` (مركزية) · `verification-before-completion` (مركزية) · `verify-and-review` (مركزية) · `writing-plans` (مركزية)

## وثائق `docs/`
[`ARCHITECTURE.md`](ARCHITECTURE.md) · [`CLOUD_FIRST.md`](CLOUD_FIRST.md) · [`DECISIONS.md`](DECISIONS.md) · [`FAILED_EXPERIMENTS.md`](FAILED_EXPERIMENTS.md) · [`FILE_PROVIDER.md`](FILE_PROVIDER.md) · [`HISTORY.md`](HISTORY.md) · [`INVARIANTS.md`](INVARIANTS.md) · [`LANDING_COPY.md`](LANDING_COPY.md) · [`LOCAL_TASKS.md`](LOCAL_TASKS.md) · [`M11_SOURCES_PREP.md`](M11_SOURCES_PREP.md) · [`M9_SOURCES_PREP.md`](M9_SOURCES_PREP.md) · [`MONETIZATION.md`](MONETIZATION.md) · [`MUASIRUN_LICENSING_2026-10-25.md`](MUASIRUN_LICENSING_2026-10-25.md) · [`OWNER_AUDIT_2026-10-02.md`](OWNER_AUDIT_2026-10-02.md) · [`P-012_VALUE_DESIGN.md`](P-012_VALUE_DESIGN.md) · [`PLAN_FIQH_MUSHAFAK.md`](PLAN_FIQH_MUSHAFAK.md) · [`PLAN_REVIEW_2026-09-20.md`](PLAN_REVIEW_2026-09-20.md) · [`PLAY_COMPLIANCE.md`](PLAY_COMPLIANCE.md) · [`PRIVACY_POLICY.md`](PRIVACY_POLICY.md) · [`PROJECT_STATE.md`](PROJECT_STATE.md) · [`PROPOSALS.md`](PROPOSALS.md) · [`QA_2026-11-02_D312_MERGED.md`](QA_2026-11-02_D312_MERGED.md) · [`QA_2026-11-02_HAWI_INTEGRATION.md`](QA_2026-11-02_HAWI_INTEGRATION.md) · [`QA_2026-11-02_RECOVERY_INTEGRATION.md`](QA_2026-11-02_RECOVERY_INTEGRATION.md) · [`RENAME_CHECKLIST.md`](RENAME_CHECKLIST.md) · [`RISKS.md`](RISKS.md) · [`ROADMAP.md`](ROADMAP.md) · [`SOURCES_REGISTRY.md`](SOURCES_REGISTRY.md) · [`STATE.md`](STATE.md) · [`STORE_LISTING.md`](STORE_LISTING.md) · [`STUDY_2026-09-18.md`](STUDY_2026-09-18.md) · [`TRUST_MODEL.md`](TRUST_MODEL.md) · [`VISION.md`](VISION.md) · [`WEB_REFERENCE.md`](WEB_REFERENCE.md)
