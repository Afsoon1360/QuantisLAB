# Tasks: نگاشت شناسهٔ خام به نمونهٔ تأییدشده

**Feature**: `specs/002-run-identity-mapping` | **Tests**: درخواست‌شده (A11) | **A-cases**: A11 + حالت نامشخص

## Phase 1 — Setup

- [ ] T001 افزودن مقدارهای نوع ردیف (`sample`, `blank`, `calibration_standard`, `icv_ccv`, `crm_lcs`, `ms_msd`, `duplicate`, `structural`, `unknown`) به `backend/apps/imports/parser/constants.py`
- [ ] T002 [P] ایجاد پکیج `backend/tests/imports/__init__.py` و helper ساخت فایل با شناسه‌های خام در `backend/tests/fixtures/raw_identifiers.py`

## Phase 2 — Foundational

- [ ] T003 افزودن گارد تغییرناپذیری `UploadedFile.sha256`/`storage_path` در `backend/apps/imports/models.py` (اگر در S2 انجام نشده)
- [ ] T004 ایجاد مدل `Sample` حداقلی (`code`, `project_code`) در `backend/apps/imports/models.py` با یکتایی روی `code`
- [ ] T005 نوشتن migration جدید و اجرای `makemigrations imports` (بدون ویرایش دستی فایل migration)
- [ ] T006 افزودن سرویس `set_row_kind(reading, kind, actor, reason)` در `backend/apps/imports/services/row_kind.py`

## Phase 3 — US1: نگاشت دستی تأییدشده (P1)

**Goal**: اتصال شناسهٔ خام به نمونه فقط با تأیید صریح؛ پیش از تأیید هیچ اتصالی.

- [ ] T007 [P] [US1] تست A11 در `backend/tests/imports/test_id_mapping.py`: `s1` + `BMU-S1` → پیش از تأیید هیچ اتصالی نیست
- [ ] T008 [US1] مدل `SampleIdMapping(raw_text, sample, source_file, status, approved_by, approved_at, reason)` در `backend/apps/imports/models.py`
- [ ] T009 [US1] سرویس `create_mapping`, `approve_mapping`, `resolve_mapping` در `backend/apps/imports/services/id_mapping.py` بدون هیچ منطق شباهت متنی
- [ ] T010 [US1] endpoint `GET /api/imports/files/{id}/identifiers` در `backend/apps/imports/api/views.py`
- [ ] T011 [US1] endpoint `POST /api/imports/files/{id}/mappings` و `POST .../mappings/{mapping_id}/approve` در `backend/apps/imports/api/views.py`
- [ ] T012 [US1] ثبت مسیرها در `backend/apps/imports/api/urls.py`
- [ ] T013 [P] [US1] تست `backend/tests/imports/test_status_gate.py`: نگاشت ناقص → `NEEDS_MAPPING` و مسدودبودن ورود به QC

## Phase 4 — US2: نوع ردیف بدون حدس (P2)

**Goal**: پیش‌فرض «نامشخص» و تغییر فقط با تصمیم ثبت‌شده.

- [ ] T014 [P] [US2] تست `backend/tests/imports/test_unknown_kind_default.py`: `blk` بدون ستون نوع → `unknown`
- [ ] T015 [US2] endpoint `PATCH /api/imports/files/{id}/readings/{reading_id}/kind` در `backend/apps/imports/api/views.py`
- [ ] T016 [US2] حذف هر استنتاج نام‌محور از `backend/apps/imports/parser/readings.py` و ثبت `issue` برای نوع نامشخص

## Phase 5 — US3: تاریخچهٔ تصمیم‌ها (P3)

- [ ] T017 [P] [US3] تست `backend/tests/imports/test_mapping_events.py`: دو رویداد مستقل با کاربر/زمان
- [ ] T018 [US3] مدل `MappingEvent(previous_value, new_value, actor, at, reason)` در `backend/apps/imports/models.py`
- [ ] T019 [US3] ثبت رویداد در همهٔ مسیرهای تغییر نگاشت/نوع در `backend/apps/imports/services/id_mapping.py`

## Phase 6 — Polish

- [ ] T020 [P] تست `backend/tests/imports/test_mapping_conflict.py`: یک شناسه در دو فایل با دو نمونه → تعارض و نیاز به بررسی
- [ ] T021 اجرای `pytest tests/imports -q --ds=config.settings_offline` و ثبت خروجی در `docs/ACCEPTANCE_TRACEABILITY_FA.md`
- [ ] T022 بازبینی کد برای اطمینان از نبود هیچ مسیر تطبیق خودکار/فازی شناسه

## Dependencies

`T001–T006` → `T007–T013` → `T014–T016` → `T017–T019` → `T020–T022`

## Parallel Examples

- T007 و T014 و T017 مستقل‌اند و می‌توانند هم‌زمان نوشته شوند.
- T010 و T011 هر دو در `views.py` هستند → سریالی.

## MVP

US1 تنها (T001–T013) ارزش اصلی را می‌دهد: هیچ اتصال حدسی و گیت وضعیت.
