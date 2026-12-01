# Tasks: حساب‌ها، نقش‌ها و مجوزها

**Feature**: `specs/009-accounts-and-roles` | **Tests**: اجباری | **ترتیب**: پیش از 004

## Phase 1 — Setup

- [ ] T001 ایجاد اپ `backend/apps/accounts/` و افزودن به `INSTALLED_APPS`
- [ ] T002 تعریف ثابت‌های نقش در `backend/apps/accounts/roles.py`
- [ ] T003 [P] ایجاد `backend/tests/accounts/__init__.py` و fixture کاربران سه‌نقشی

## Phase 2 — Foundational

- [ ] T004 سرویس `ensure_roles_exist()` (ایجاد گروه‌ها در migration/datamigration) در `backend/apps/accounts/roles.py`
- [ ] T005 مدل `RoleAssignmentEvent` و `SecurityEvent` در `backend/apps/accounts/models.py`
- [ ] T006 مهاجرت `makemigrations accounts` و بازبینی
- [ ] T007 permission classes (`IsOperator`, `IsTechnicalManager`, `IsAdmin`) در `backend/apps/accounts/permissions.py`

## Phase 3 — US1: نقش‌ها و default deny (P1)

- [ ] T008 [P] [US1] تست `backend/tests/accounts/test_roles_default_deny.py`: کاربر بدون نقش → 403
- [ ] T009 [US1] اعمال permission classes روی endpointهای imports (`backend/apps/imports/api/views.py`)
- [ ] T010 [P] [US1] تست `backend/tests/accounts/test_capability_matrix.py`: operator مجاز به آپلود، غیرمجاز به تأیید قاعده

## Phase 4 — US2: اصل چشم دوم (P1)

- [ ] T011 [US2] سرویس `assert_second_eye(version, actor)` در `backend/apps/accounts/services.py`
- [ ] T012 [US2] سرویس `override_second_eye(version, actor, reason)` فقط برای ادمین با دلیل اجباری
- [ ] T013 [P] [US2] تست `backend/tests/accounts/test_second_eye.py`: سازنده رد می‌شود
- [ ] T014 [P] [US2] تست `backend/tests/accounts/test_second_eye_override.py`: دلیل خالی رد، با دلیل پذیرفته + رویداد

## Phase 5 — US3: تغییر نقش (P2)

- [ ] T015 [US3] سرویس `assign_role(user, role, actor, reason)` با گارد آخرین ادمین در `backend/apps/accounts/services.py`
- [ ] T016 [US3] API `POST /api/accounts/users/{id}/roles` و `GET /api/accounts/me`
- [ ] T017 [P] [US3] تست `backend/tests/accounts/test_role_assignment.py` (اعطا/سلب + رویداد)
- [ ] T018 [P] [US3] تست `backend/tests/accounts/test_last_admin_guard.py`

## Phase 6 — US4: فهرست کاربران (P3)

- [ ] T019 [US4] API `GET /api/accounts/users` فقط برای ادمین
- [ ] T020 [P] [US4] تست `backend/tests/accounts/test_user_list_visibility.py`

## Phase 7 — Polish

- [ ] T021 [P] تست `backend/tests/accounts/test_inactive_user_denied.py`
- [ ] T022 اجرای `pytest tests/accounts -q --ds=config.settings_offline` و ثبت نتیجه
- [ ] T023 به‌روزرسانی ارجاع‌های 004/006/007 به `backend/apps/accounts/roles.py`

## Dependencies

`T001–T007` → `T008–T010` → `T011–T014` → `T015–T018` → `T019–T020` → `T021–T023`

## MVP

US1 + US2 (T001–T014): نقش‌های پایه و اصل چشم دوم، که پیش‌نیاز ۰۰۴ است.
