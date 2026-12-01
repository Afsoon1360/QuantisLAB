# Tasks: نگاشت شناسهٔ خام به نمونهٔ تأییدشده

**Feature**: `specs/002-run-identity-mapping` | **Tests**: درخواست‌شده (A11) | **A-cases**: A11 + حالت نامشخص

**آخرین اجرا (۱ دسامبر ۲۰۲۶)**: `cd backend && .venv/Scripts/python.exe -m pytest tests -q` → **83 passed** روی PostgreSQL واقعی؛ `manage.py check` → بدون مشکل؛ `ruff --select E4,E7,E9,F,B apps/imports tests` → All checks passed؛ مهاجرت `0004_sample_alter_runreading_kind_and_more` اعمال شد.

## Phase 1 — Setup

- [x] T001 افزودن مقدارهای نوع ردیف (`sample`, `blank`, `calibration_standard`, `icv_ccv`, `crm_lcs`, `ms_msd`, `duplicate`, `structural`, `unknown`) به `backend/apps/imports/parser/constants.py` — همراه `ROW_KINDS` و `KIND_LABELS` فارسی
- [x] T002 [P] ایجاد پکیج `backend/tests/imports/__init__.py` و helper ساخت فایل با شناسه‌های خام در `backend/tests/fixtures/raw_identifiers.py` — `make_sample`, `stored_file`, `reading_of`

## Phase 2 — Foundational

- [x] T003 افزودن گارد تغییرناپذیری `UploadedFile.sha256`/`storage_path` در `backend/apps/imports/models.py` — `IMMUTABLE_FIELDS` + بازنویسی `save()` با `ValueError`
- [x] T004 ایجاد مدل `Sample` حداقلی (`code`, `project_code`) در `backend/apps/imports/models.py` با یکتایی روی `code`
- [x] T005 نوشتن migration جدید و اجرای `makemigrations imports` — `0004_sample_alter_runreading_kind_and_more.py` (تولیدشده، بدون ویرایش دستی) و `migrate` موفق
- [x] T006 افزودن سرویس `set_row_kind(reading, kind, actor, reason)` در `backend/apps/imports/services/row_kind.py`

## Phase 3 — US1: نگاشت دستی تأییدشده (P1)

**Goal**: اتصال شناسهٔ خام به نمونه فقط با تأیید صریح؛ پیش از تأیید هیچ اتصالی.

- [x] T007 [P] [US1] تست A11 در `backend/tests/imports/test_id_mapping.py`: `s1` + `BMU-S1` → پیش از تأیید هیچ اتصالی نیست (۶ تست)
- [x] T008 [US1] مدل `SampleIdMapping(raw_text, sample, source_file, status, approved_by, approved_at, reason)` در `backend/apps/imports/models.py` + قید یکتایی `(source_file, raw_text)`
- [x] T009 [US1] سرویس `create_mapping`, `approve_mapping`, `resolve_mapping` در `backend/apps/imports/services/id_mapping.py` بدون هیچ منطق شباهت متنی — `get_or_create_mapping`, `approve_mapping`, `unmapped_identifiers/is_ready_for_qc`
- [x] T010 [US1] endpoint `GET /api/imports/files/{id}/identifiers` در `backend/apps/imports/api/mapping.py`
- [x] T011 [US1] endpoint `POST /api/imports/files/{id}/mappings` و `POST .../mappings/{mapping_id}/approve` در `backend/apps/imports/api/mapping.py`
- [x] T012 [US1] ثبت مسیرها در `backend/apps/imports/api/urls.py`
- [x] T013 [P] [US1] تست `backend/tests/imports/test_status_gate.py`: نگاشت ناقص → `NEEDS_MAPPING` و مسدودبودن ورود به QC (۴ تست)

## Phase 4 — US2: نوع ردیف بدون حدس (P2)

**Goal**: پیش‌فرض «نامشخص» و تغییر فقط با تصمیم ثبت‌شده.

- [x] T014 [P] [US2] تست `backend/tests/imports/test_unknown_kind_default.py`: `blk` بدون ستون نوع → `unknown` (۶ تست)
- [x] T015 [US2] endpoint `PATCH /api/imports/files/{id}/readings/{reading_id}/kind` در `backend/apps/imports/api/mapping.py`
- [x] T016 [US2] حذف هر استنتاج نام‌محور از `backend/apps/imports/parser/readings.py` و ثبت `issue` برای نوع نامشخص — `ParseIssue(code="row_kind_unknown", severity="info")` در هر شیت

## Phase 5 — US3: تاریخچهٔ تصمیم‌ها (P3)

- [x] T017 [P] [US3] تست `backend/tests/imports/test_mapping_events.py`: دو رویداد مستقل با کاربر/زمان (۴ تست)
- [x] T018 [US3] مدل `MappingEvent(previous_value, new_value, actor, at, reason)` در `backend/apps/imports/models.py` — فقط‌افزودنی: `save()` روی ردیف موجود و `delete()` خطا می‌دهند
- [x] T019 [US3] ثبت رویداد در همهٔ مسیرهای تغییر نگاشت/نوع در `backend/apps/imports/services/id_mapping.py` و `services/row_kind.py`

## Phase 6 — Polish

- [x] T020 [P] تست `backend/tests/imports/test_mapping_conflict.py`: یک شناسه در دو فایل با دو نمونه → تعارض و نیاز به بررسی (۳ تست)
- [x] T021 اجرای `pytest tests/imports -q` و ثبت خروجی در `docs/ACCEPTANCE_TRACEABILITY_FA.md` — کل مجموعه روی PostgreSQL: **83 passed**
- [x] T022 بازبینی کد برای اطمینان از نبود هیچ مسیر تطبیق خودکار/فازی شناسه — جست‌وجوی `difflib|SequenceMatcher|fuzz|similarity|levenshtein|startswith` هیچ مسیر کدی پیدا نکرد؛ تست `test_raw_text_is_compared_exactly_and_never_fuzzily` نیز تطبیق حساس به حروف را رد می‌کند

## Dependencies

`T001–T006` → `T007–T013` → `T014–T016` → `T017–T019` → `T020–T022`

## Parallel Examples

- T007 و T014 و T017 مستقل‌اند و می‌توانند هم‌زمان نوشته شوند.
- T010 و T011 هر دو در `api/mapping.py` هستند → سریالی.

## MVP

US1 تنها (T001–T013) ارزش اصلی را می‌دهد: هیچ اتصال حدسی و گیت وضعیت.
