# Tasks: نسخه‌دارسازی قواعد و گردش تأیید

**Feature**: `specs/004-qc-and-rule-versioning` | **Tests**: درخواست‌شده | **A-cases**: A04, A06, A09, A24, A26, A32, A34 (+ تعریف A27–A30)

## Phase 1 — Setup

- [ ] T001 ایجاد اپ `backend/apps/rules/` (`apps.py`, `__init__.py`) و افزودن به `INSTALLED_APPS` (نیازمند رفع ACL `config/settings.py`)
- [ ] T002 [P] ایجاد `backend/tests/rules/__init__.py` و fixture نسخهٔ «فرضی مصوب» با برچسب `HYPOTHETICAL APPROVED RULE - NOT LAB APPROVED` در `backend/tests/fixtures/hypothetical_rules.py`
- [ ] T003 [P] مصرف نقش `technical_manager` از منبع واحد `backend/apps/accounts/roles.py` و `apps.accounts.permissions.CanApproveVersion` در `backend/apps/rules/permissions.py` (تعریف مجدد نقش ممنوع — تکمیل‌شده در ۰۰۹)

## Phase 2 — Foundational

- [ ] T004 مدل `MethodVersion` (کد روش، شمارهٔ نسخه، وضعیت، `execution_mode` پیش‌فرض `off`) در `backend/apps/rules/models.py`
- [ ] T005 مدل `QcRuleVersion` و `CorrectionRuleVersion` با `UniqueConstraint(rule_set, version_number)` در `backend/apps/rules/models.py`
- [ ] T006 مدل `RuleApprovalEvent` (کاربر، زمان، اقدام، یادداشت) در `backend/apps/rules/models.py`
- [ ] T007 مدل `ReferenceMaterial` و `ReferenceValue` (عنصر، مقدار، واحد، عدم‌قطعیت، بازهٔ اعتبار) در `backend/apps/rules/models.py`
- [ ] T008 گارد تغییرناپذیری نسخهٔ مصوب در لایهٔ برنامه (`save()`، `QuerySet.update()`, `delete()`) در `backend/apps/rules/models.py` — گارد سطح پایگاه‌داده در T030
- [ ] T009 تولید migration با `makemigrations rules` و بازبینی قیدها
- [ ] T010 سرویس `create_draft_from(version, actor)` در `backend/apps/rules/services.py`

## Phase 3 — US1: ثبت و تأیید نسخه (P1)

- [ ] T011 [P] [US1] تست `backend/tests/rules/test_approval_flow.py`: پیش‌نویس مصرف نمی‌شود؛ پس از تأیید مصرف می‌شود
- [ ] T012 [US1] سرویس `approve_version(version, actor, note)` با `transaction.atomic` در `backend/apps/rules/services.py`
- [ ] T013 [US1] API `GET/POST /api/rules/methods` و `POST /api/rules/methods/{id}/approve` در `backend/apps/rules/api/`
- [ ] T014 [US1] سرویس `resolve_active_version(method_code, at)` برای مصرف در موتور (`backend/apps/rules/services.py`)

## Phase 4 — US2: تغییر حد بدون کد و بدون اثر بر گذشته (P1)

- [ ] T015 [P] [US2] تست A26 در `backend/tests/rules/test_rule_versioning.py`
- [ ] T016 [US2] API ویرایش که به‌جای تغییر نسخهٔ مصوب، `create_draft_from` را صدا می‌زند (`backend/apps/rules/api/views.py`)
- [ ] T017 [US2] گارد ویرایش درجای نسخهٔ مصوب با خطای 409 و پیام فارسی

## Phase 5 — US3: مجوز و رویداد (P2)

- [ ] T018 [P] [US3] تست A34 در `backend/tests/rules/test_activation_permission.py`
- [ ] T019 [US3] `IsTechnicalManager` permission class در `backend/apps/rules/permissions.py`
- [ ] T020 [US3] ثبت رویداد تلاش غیرمجاز در `backend/apps/rules/services.py` و لاگ امن

## Phase 6 — US4: دادهٔ مرجع و حالت اجرا (P2)

- [ ] T021 [P] [US4] تست A04 در `backend/tests/rules/test_reference_missing.py`
- [ ] T022 [US4] API ثبت مادهٔ مرجع و مقدار گواهی‌شده در `backend/apps/rules/api/views.py`
- [ ] T023 [US4] API تغییر `execution_mode` فقط برای مسئول فنی با ثبت رویداد
- [ ] T024 [P] [US4] تست A09 در `backend/tests/rules/test_wavelength_policy.py`: طول‌موج مبنا از روش

## Phase 7 — Polish

- [ ] T025 [P] تست A32 در `backend/tests/rules/test_conflicting_rules.py`
- [ ] T026 [P] تست A24 در `backend/tests/rules/test_near_loq_criterion.py` (معیار غلظت‌محور از نسخهٔ روش)
- [ ] T027 [P] تست A06 در `backend/tests/rules/test_out_of_limit_blocks.py` (هشدار و مسدودسازی، بدون ضرب)
- [ ] T028 بازبینی کد برای نبود هر حد/درصد پیش‌فرض در `backend/apps/rules/`
- [ ] T029 اجرای `pytest tests/rules -q --ds=config.settings_offline` و ثبت نتیجه

## Phase 8 — اصلاحات بازبینی مالک (هر تست تسک ساخت دارد)

> قاعده: تسک تست بدون تسک پیاده‌سازی مجاز نیست.

- [ ] T030 [US2] گارد تغییرناپذیری نسخهٔ مصوب در سطح PostgreSQL (تریگر `BEFORE UPDATE OR DELETE` یا قید معادل) در مهاجرت `backend/apps/rules/migrations/`
- [ ] T031 [P] [US2] تست گارد پایگاه‌داده: `UPDATE` خام روی نسخهٔ مصوب باید رد شود (`backend/tests/rules/test_db_immutability_guard.py`)
- [ ] T032 [US2] `RuleApprovalEvent` فقط‌افزودنی: ممنوعیت update/delete در سرویس + `ModelAdmin` فقط‌خواندنی + تست `backend/tests/rules/test_approval_event_append_only.py`
- [ ] T033 [US3] پیاده‌سازی `reject_version()` و `retire_version()` با ثبت رویداد (FR-009) در `backend/apps/rules/services.py` + تست `backend/tests/rules/test_reject_and_retire.py`
- [ ] T034 [US4] پیاده‌سازی ذخیرهٔ طول‌موج مبنا در روش و تغییر آن فقط با دلیل و در نسخهٔ جدید (FR-006) — تست مرتبط: T024
- [ ] T035 [US4] پیاده‌سازی تشخیص تعارض قواعد و توقف پیش از فعال‌سازی (FR-008) — تست مرتبط: T025
- [ ] T036 [US4] پیاده‌سازی معیار نزدیک LOQ غلظت‌محور از نسخهٔ روش (A24) — تست مرتبط: T026
- [ ] T037 [US4] پیاده‌سازی مسدودسازی انتشار وقتی QC خارج از حد است، بدون ضرب خودکار (A06) — تست مرتبط: T027
- [ ] T038 [P] [US4] پیاده‌سازی فرم/سریالایزر محدود با whitelist فیلدها و رد فیلد ناشناخته (FR-010) + تست `backend/tests/rules/test_restricted_form_fields.py`
- [ ] T039 [US1] افزودن `VersionPin(method_version, rule_version)` به اجرا/نتیجه (FR-011) + تست `backend/tests/rules/test_version_pinning.py`
- [ ] T040 [US1] افزودن `is_hypothetical` به هر سه مدل نسخه + مهاجرت (FR-012) + تست `backend/tests/rules/test_hypothetical_versions.py` (فرضی نه `approved_auto` نه خروجی رسمی)
- [ ] T041 [US2] اعمال اصل چشم دوم با `accounts.services.assert_second_eye` + مسیر override ادمین با دلیل اجباری و رویداد (FR-013/014) + تست `backend/tests/rules/test_second_eye_approval.py`
- [ ] T042 اجرای `pytest tests/rules -q --ds=config.settings_offline` و ثبت نتیجه در `docs/ACCEPTANCE_TRACEABILITY_FA.md`

## Dependencies

`T001–T010` → `T011–T014` → `T015–T017` → `T018–T020` → `T021–T024` → `T025–T029` → `T030–T042`

**وابستگی بیرونی جدید:** T041 به ویژگی `009-accounts-and-roles` (سرویس چشم دوم) وابسته است؛ ۰۰۹ پیش از ۰۰۴ اجرا می‌شود.

## Parallel Examples

- T004/T005/T006/T007 مدل‌های مستقل → یک فایل مشترک، سریالی.
- T011، T015، T018، T021، T024 فایل‌های تست مستقل → موازی.

## MVP

US1 + US2 (T001–T017): نسخه‌دارسازی با تأیید، که A26 را پاس می‌کند و پیش‌نیاز موتور است.
