# Tasks: حساب‌ها، نقش‌ها و مجوزها

**Feature**: `specs/009-accounts-and-roles` | **Tests**: اجباری | **ترتیب**: پیش از 004

**وضعیت اجرا (۲ دسامبر ۲۰۲۶)**: ۲۳/۲۳ تسک انجام شد. `pytest tests -q` → **۱۲۸ passed** (PostgreSQL)؛ `pytest tests/accounts -q --ds=config.settings_offline` → **۴۰ passed**؛ `ruff check --select E4,E7,E9,F,B apps tests` → پاس؛ `manage.py check` → بدون مشکل. مهاجرت‌های `accounts.0001_initial` و `accounts.0002_seed_roles` اعمال شدند.

## Phase 1 — Setup

- [x] T001 ایجاد اپ `backend/apps/accounts/` و افزودن به `INSTALLED_APPS` (`config/settings.py` و `config/settings_offline.py`)
- [x] T002 تعریف ثابت‌های نقش در `backend/apps/accounts/roles.py` (`ROLE_OPERATOR`, `ROLE_TECHNICAL_MANAGER`, `ROLE_ADMIN`, ماتریس `ROLE_CAPABILITIES`)
- [x] T003 [P] ایجاد `backend/tests/accounts/__init__.py` و fixture کاربران سه‌نقشی (`tests/accounts/conftest.py` + `helpers.make_user`)

## Phase 2 — Foundational

- [x] T004 سرویس `ensure_roles_exist()` در `backend/apps/accounts/roles.py` + مهاجرت دادهٔ `0002_seed_roles` (بدون وابستگی به کد برنامه)
- [x] T005 مدل `RoleAssignmentEvent` و `SecurityEvent` در `backend/apps/accounts/models.py` (هر دو فقط‌افزودنی؛ snapshot نام کاربری در کنار FK)
- [x] T006 مهاجرت `makemigrations accounts` و بازبینی (`0001_initial` + `0002_seed_roles`)
- [x] T007 permission classes (`IsOperator`, `IsTechnicalManager`, `IsAdmin`, `CanApproveVersion`, `CanManageAccounts`, `CanUseImports`) در `backend/apps/accounts/permissions.py`

## Phase 3 — US3: نقش‌ها و default deny (P1)

- [x] T008 [P] [US1] تست `backend/tests/accounts/test_roles_default_deny.py`: کاربر بدون نقش → 403 + `SecurityEvent`
- [x] T009 [US1] اعمال permission classes روی endpointهای imports (`api/upload.py`, `api/preview.py`, `api/files.py`, `api/mapping.py`) و به‌روزرسانی ۱۲ فایل تست موجود به کاربر نقش‌دار
- [x] T010 [P] [US1] تست `backend/tests/accounts/test_capability_matrix.py`: operator مجاز به آپلود، غیرمجاز به تأیید قاعده

## Phase 4 — US2: اصل چشم دوم (P1)

- [x] T011 [US2] سرویس `assert_second_eye(version, actor)` در `backend/apps/accounts/services.py`
- [x] T012 [US2] سرویس `override_second_eye(version, actor, reason)` فقط برای ادمین با دلیل اجباری + رویداد `second_eye_override`
- [x] T013 [P] [US2] تست `backend/tests/accounts/test_second_eye.py`: سازنده رد می‌شود
- [x] T014 [P] [US2] تست `backend/tests/accounts/test_second_eye_override.py`: دلیل خالی رد، با دلیل پذیرفته + رویداد

## Phase 5 — US3: تغییر نقش (P2)

- [x] T015 [US3] سرویس `assign_role`/`revoke_role` با گارد آخرین ادمین و گارد تغییر نقش خود در `backend/apps/accounts/services.py`
- [x] T016 [US3] API `POST /api/accounts/users/{id}/roles` و `GET /api/accounts/me` (`apps/accounts/api/`)
- [x] T017 [P] [US3] تست `backend/tests/accounts/test_role_assignment.py` (اعطا/سلب + رویداد + مسیر HTTP)
- [x] T018 [P] [US3] تست `backend/tests/accounts/test_last_admin_guard.py`

## Phase 6 — US4: فهرست کاربران (P3)

- [x] T019 [US4] API `GET /api/accounts/users` فقط برای ادمین (فهرست ۲۰۰ کاربر با نقش‌ها و آخرین ورود)
- [x] T020 [P] [US4] تست `backend/tests/accounts/test_user_list_visibility.py`

## Phase 7 — Polish

- [x] T021 [P] تست `backend/tests/accounts/test_inactive_user_denied.py`
- [x] T022 اجرای `pytest tests/accounts -q --ds=config.settings_offline` → ۴۰ passed؛ اجرای کامل `pytest tests -q` روی PostgreSQL → ۱۲۸ passed
- [x] T023 به‌روزرسانی ارجاع‌های 004/007 به `backend/apps/accounts/roles.py` (منبع واحد نقش‌ها)

## Dependencies

`T001–T007` → `T008–T010` → `T011–T014` → `T015–T018` → `T019–T020` → `T021–T023`

## MVP

US1 + US2 (T001–T014): نقش‌های پایه و اصل چشم دوم، که پیش‌نیاز ۰۰۴ است. — **انجام شد.**

## تصمیم‌های ثبت‌شدهٔ اجرا

1. **ماتریس مجوز**: `operator` = `import.view` + `import.upload`؛ `technical_manager` = `import.view` + `import.upload` + `rules.approve` + `results.approve`؛ `admin` = همه + `accounts.manage`. اعطای `import.upload` به نقش فنی آگاهانه است تا تأیید نگاشت شناسه (۰۰۲) برای نقش علمی مسدود نشود.
2. **تغییر نقش خود ممنوع است** برای همه، از جمله ادمین؛ این هم FR-007 (سلب نقش مدیر از خود) و هم سناریوی لبه (`technical_manager` که نقش خودش را عوض می‌کند) را پوشش می‌دهد.
3. **کاربر غیرفعال** با علت `inactive_account` رد و ثبت می‌شود؛ درخواست ناشناس ثبت نمی‌شود (هویت برای ثبت وجود ندارد).
4. جزئیات `SecurityEvent` فقط متد/مسیر و نقش‌های درخواست‌کننده است؛ هیچ بار داده، نام شخص یا محتوای فایل ثبت نمی‌شود.
