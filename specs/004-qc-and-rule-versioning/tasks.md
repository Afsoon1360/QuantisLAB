# Tasks: نسخه‌دارسازی قواعد و گردش تأیید

**Feature**: `specs/004-qc-and-rule-versioning` | **Tests**: درخواست‌شده | **A-cases**: A04, A06, A09, A24, A26, A32, A34 (+ تعریف A27–A30)

**وضعیت اجرا (۲ دسامبر ۲۰۲۶)**: ۴۲/۴۲ تسک انجام شد. `pytest tests -q` → **۲۰۲ passed** (PostgreSQL)؛ `pytest tests/rules -q --ds=config.settings_offline` → **۷۰ passed، ۴ skipped** (تست‌های تریگر PostgreSQL)؛ `ruff check --select E4,E7,E9,F,B apps tests` → پاس؛ `manage.py check` → بدون مشکل. مهاجرت‌های `rules.0001_initial` و `rules.0002_locked_version_guard` اعمال شدند.

## Phase 1 — Setup

- [x] T001 ایجاد اپ `backend/apps/rules/` و افزودن به `INSTALLED_APPS` (هر دو `config/settings.py` و `config/settings_offline.py`)
- [x] T002 [P] ایجاد `backend/tests/rules/__init__.py` و fixture نسخهٔ «فرضی مصوب» با برچسب `HYPOTHETICAL APPROVED RULE - NOT LAB APPROVED` در `backend/tests/fixtures/hypothetical_rules.py`
- [x] T003 [P] مصرف نقش `technical_manager` از `backend/apps/accounts/roles.py` و `apps.accounts.permissions.CanApproveVersion` در `backend/apps/rules/permissions.py` (بدون تعریف مجدد نقش)

## Phase 2 — Foundational

- [x] T004 مدل `MethodVersion` (کد روش، شمارهٔ نسخه، وضعیت، `execution_mode` پیش‌فرض `off`) در `backend/apps/rules/models.py`
- [x] T005 مدل `QcRuleVersion` و `CorrectionRuleVersion` با `UniqueConstraint(rule_set, version_number)` (به‌صورت `rule_set_code`)
- [x] T006 مدل `RuleApprovalEvent` (کاربر، زمان، اقدام، یادداشت) — فقط‌افزودنی
- [x] T007 مدل `ReferenceMaterial` و `ReferenceValue` (عنصر، مقدار، واحد، عدم‌قطعیت، بازهٔ اعتبار)
- [x] T008 گارد تغییرناپذیری نسخهٔ مصوب در لایهٔ برنامه (`save()`، `QuerySet.update()`، `delete()`)
- [x] T009 تولید migration با `makemigrations rules` و بازبینی قیدها (`0001_initial`)
- [x] T010 سرویس `create_draft_from(version, actor)` (با کپی طول‌موج‌های روش و زنجیرهٔ `source_version`)

## Phase 3 — US1: ثبت و تأیید نسخه (P1)

- [x] T011 [P] [US1] تست `backend/tests/rules/test_approval_flow.py`: پیش‌نویس مصرف نمی‌شود؛ پس از تأیید مصرف می‌شود
- [x] T012 [US1] سرویس `approve_version(version, actor, note)` با `transaction.atomic` و قفل ردیف
- [x] T013 [US1] API `GET/POST /api/rules/methods` و `POST /api/rules/methods/{id}/approve`
- [x] T014 [US1] سرویس `resolve_active_version(method_code, at)` (نام مستعار `resolve_active_method`) برای مصرف موتور

## Phase 4 — US2: تغییر حد بدون کد و بدون اثر بر گذشته (P1)

- [x] T015 [P] [US2] تست A26 در `backend/tests/rules/test_rule_versioning.py`
- [x] T016 [US2] مسیر ویرایش: `PATCH` روی نسخهٔ غیرپیش‌نویس ۴۰۹ می‌دهد و `POST .../new-draft` نسخهٔ جدید را با `create_draft_from` می‌سازد
- [x] T017 [US2] گارد ویرایش درجای نسخهٔ مصوب با خطای ۴۰۹، پیام فارسی و `hint` مسیر `new-draft`

## Phase 5 — US3: مجوز و رویداد (P2)

- [x] T018 [P] [US3] تست A34 در `backend/tests/rules/test_activation_permission.py`
- [x] T019 [US3] `IsTechnicalManager` permission class در `backend/apps/rules/permissions.py` (مصرف capability در ۰۰۹)
- [x] T020 [US3] ثبت رویداد تلاش غیرمجاز با `accounts.services.record_security_event` (بدون دادهٔ حساس)

## Phase 6 — US4: دادهٔ مرجع و حالت اجرا (P2)

- [x] T021 [P] [US4] تست A04 در `backend/tests/rules/test_reference_missing.py`
- [x] T022 [US4] API ثبت مادهٔ مرجع و مقدار گواهی‌شده (`reference-materials`, `.../values`)
- [x] T023 [US4] API تغییر `execution_mode` فقط برای مسئول فنی با ثبت رویداد (`methods/{id}/execution-mode`)
- [x] T024 [P] [US4] تست A09 در `backend/tests/rules/test_wavelength_policy.py`: طول‌موج مبنا از روش

## Phase 7 — Polish

- [x] T025 [P] تست A32 در `backend/tests/rules/test_conflicting_rules.py`
- [x] T026 [P] تست A24 در `backend/tests/rules/test_near_loq_criterion.py` (معیار غلظت‌محور از نسخهٔ روش)
- [x] T027 [P] تست A06 در `backend/tests/rules/test_out_of_limit_blocks.py` (هشدار و مسدودسازی انتشار، بدون ضرب)
- [x] T028 بازبینی کد برای نبود هر حد/درصد پیش‌فرض در `backend/apps/rules/` → `backend/tests/rules/test_no_default_threshold.py`
- [x] T029 اجرای `pytest tests/rules -q --ds=config.settings_offline` → ۷۰ passed، ۴ skipped

## Phase 8 — اصلاحات بازبینی مالک (هر تست تسک ساخت دارد)

- [x] T030 [US2] گارد تغییرناپذیری نسخهٔ مصوب در سطح PostgreSQL: تریگر `BEFORE UPDATE OR DELETE` در `apps/rules/migrations/0002_locked_version_guard.py` (اجازهٔ فقط `status`/`retired_at`/`approved_*`/`updated_at`/`execution_mode`)
- [x] T031 [P] [US2] تست گارد پایگاه‌داده در `backend/tests/rules/test_db_immutability_guard.py` (روی PostgreSQL؛ روی SQLite skip)
- [x] T032 [US2] `RuleApprovalEvent` فقط‌افزودنی + `ModelAdmin` فقط‌خواندنی + تست `test_approval_event_append_only.py`
- [x] T033 [US3] `reject_version()` و `retire_version()` با ثبت رویداد + تست `test_reject_and_retire.py`
- [x] T034 [US4] ذخیرهٔ طول‌موج مبنا در روش و تغییر آن فقط با دلیل و در نسخهٔ جدید (گارد سرویس + گارد مدل) — تست: T024
- [x] T035 [US4] تشخیص تعارض قواعد و توقف پیش از فعال‌سازی — تست: T025
- [x] T036 [US4] معیار نزدیک LOQ غلظت‌محور از نسخهٔ روش — تست: T026
- [x] T037 [US4] مسدودسازی انتشار وقتی QC خارج از حد است، بدون ضرب خودکار — تست: T027
- [x] T038 [P] [US4] سریالایزر محدود با whitelist و رد فیلد ناشناخته (`api/serializers.py`) + تست `test_restricted_form_fields.py`
- [x] T039 [US1] `VersionPin(method_version, rule_version)` به اجرا/نتیجه + تست `test_version_pinning.py`
- [x] T040 [US1] `is_hypothetical` در هر سه مدل نسخه + قید پایگاه‌داده `hypothetical_method_not_approved_auto` + تست `test_hypothetical_versions.py`
- [x] T041 [US2] اصل چشم دوم با `accounts.services.assert_second_eye` + مسیر override ادمین با دلیل اجباری + رویداد + تست `test_second_eye_approval.py`
- [x] T042 اجرای `pytest tests/rules -q --ds=config.settings_offline` و ثبت نتیجه در `docs/ACCEPTANCE_TRACEABILITY_FA.md`

## Dependencies

`T001–T010` → `T011–T014` → `T015–T017` → `T018–T020` → `T021–T024` → `T025–T029` → `T030–T042`

**وابستگی بیرونی:** T041 به `009-accounts-and-roles` (سرویس چشم دوم) وابسته بود و ۰۰۹ پیش از ۰۰۴ اجرا شد.

## MVP

US1 + US2 (T001–T017): نسخه‌دارسازی با تأیید، که A26 را پاس می‌کند و پیش‌نیاز موتور است. — **انجام شد.**

## تصمیم‌های ثبت‌شدهٔ اجرا

1. **دامنهٔ تعارض** شامل `method_version`, `qc_type`, `element`, `level_code`, `unit` است و نسخه‌های «همان مجموعهٔ قاعده» از آن کنار گذاشته می‌شوند؛ نسخهٔ بالاتر یک بازنگری جایگزین است (A26)، نه تعارض (A32).
2. **`execution_mode`** تنها فیلد غیرعلمی است که روی نسخهٔ مصوب تغییر می‌کند و آن هم فقط از سرویس با رویداد؛ تریگر پایگاه‌داده همین یک ستون را استثنا می‌کند.
3. **طول‌موج مبنا** یک ردیف به‌ازای هر عنصر در هر نسخه است؛ تغییر آن روی نسخهٔ مصوب هم از سرویس و هم از مدل رد می‌شود.
4. **رد تأیید** وضعیت را تغییر نمی‌دهد (پیش‌نویس می‌ماند) و فقط رویداد `rejected` می‌سازد.
5. **`SecurityEvent`/`RuleApprovalEvent`** بیرون از تراکنش نوشتن تأیید ثبت می‌شوند تا رد شدن تأیید، ردپای خودش را پاک نکند.
