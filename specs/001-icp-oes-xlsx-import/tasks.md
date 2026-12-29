---
description: "فهرست وظایف برش نخست ورود امن XLSX و پیش‌نمایش"
---

# Tasks: ورود امن اکسل ICP-OES و پیش‌نمایش قابل ردیابی

**Input**: `specs/001-icp-oes-xlsx-import/spec.md`, `plan.md`

**Tests**: در این پروژه تست‌ها **اجباری** هستند (قانون ۸ و ۱۲ قانون اساسی). هر وظیفهٔ پیاده‌سازی بدون تست متناظر کامل نیست.

**Organization**: وظایف بر اساس داستان کاربر گروه‌بندی شده‌اند تا هر داستان مستقل قابل پیاده‌سازی و آزمون باشد.

**آخرین اجرا (۱ دسامبر ۲۰۲۶)**: `cd backend && .venv/Scripts/python.exe -m pytest tests -q` → **60 passed** روی PostgreSQL واقعی (`test_quantislab`، `--reuse-db`)، `manage.py check` → بدون مشکل، `ruff --select E4,E7,E9,F,B apps/imports tests` → All checks passed، `cd frontend && npm run build` (شامل `tsc --noEmit`) → موفق.

> فقط T001 باقی مانده است و آن هم به تصمیم مالک/مدیر سرور وابسته است (بند P4).

## Phase 1: Setup

- [x] T001 حل پیش‌نیازهای P1–P4 (`docs/PHASE_1_ROADMAP_FA.md`): commit اولیه، دسترسی settings، رفع `EPERM` روی `frontend/dist`، محدودکردن PostgreSQL به loopback — همه انجام شد (۸ دی ۱۴۰۵ / ۲۹ دسامبر ۲۰۲۶)
  - P1 (commit اولیه): انجام‌شده — `bd8ed86`.
  - P2 (دسترسی settings/رازها): **رفع شد** — `config/settings.py`، `config/urls.py` و `C:\QuantisLAB_Runtime\secrets\backend.env` اکنون نوشتنی/خواندنی‌اند؛ `manage.py check` و `migrate` بدون `settings_offline` اجرا شدند.
  - P3 (`EPERM` روی `frontend/dist`): **رفع شد** — `npm run build` بدون خطا نوشت.
  - P4 (محدودکردن PostgreSQL به loopback): **رفع شد (۸ دی ۱۴۰۵ / ۲۹ دسامبر ۲۰۲۶)** — `listen_addresses = 'localhost'` در `C:\QuantisLAB_Runtime\postgres-data\postgresql.conf` با ری‌استارت سرویس اعمال شد؛ `netstat -ano` فقط `127.0.0.1:5432` و `[::1]:5432` را نشان می‌دهد (PID 5288) و اتصال Django به دیتابیس برقرار است.
- [x] T002 ساخت app `imports` با `backend/apps/imports/__init__.py` و ثبت در `INSTALLED_APPS` — ثبت در `config/settings.py` و `config/settings_offline.py`
- [x] T003 [P] پیکربندی pytest برای دیتابیس تست بدون افشای راز در `backend/pytest.ini` / `backend/tests/conftest.py` — `pytest.ini` با `DJANGO_SETTINGS_MODULE=config.settings` و `addopts = --reuse-db`؛ دیتابیس تست `test_quantislab` یک‌بار با نقش ادمین ساخته شد (نقش برنامه `CREATEDB` ندارد) و هیچ رازی در فایل نیست
- [x] T004 [P] ساخت fixture ساختگیِ ۹ شیتی برچسب‌دار در `backend/tests/fixtures/` (شامل شیت خالی، سرستون تکراری، متن/`<`/`>`/خالی/منفی) — `tests/fixtures/synthetic_workbook.py` با برچسب `SYNTHETIC TEST DATA - NOT A LABORATORY RESULT`

---

## Phase 2: Foundational

**⚠️ بدون این فاز هیچ داستانی قابل شروع نیست.**

- [x] T005 مدل `UploadedFile` و `InstrumentRun` در `backend/apps/imports/models.py` (هش یکتا، مسیر، نسخهٔ پارسر، وضعیت) — `UploadedFile` پیاده شد؛ `InstrumentRun` طبق `data-model.md` به ۰۰۲ منتقل شد
- [x] T006 [P] مدل `RunReading` و `MeasuredValue` با فیلدهای provenance و `value_state`
- [x] T007 [P] مدل `ParseIssue` برای هشدار/خطای ساختاری
- [x] T008 سرویس ذخیره‌سازی خصوصی و محاسبهٔ هش در `backend/apps/imports/services/storage.py`
- [x] T009 روتر API و مجوز پیش‌فرض بسته در `backend/config/urls.py` و `backend/apps/imports/api/__init__.py` — `path('api/imports/', include('apps.imports.api.urls'))` و `DEFAULT_PERMISSION_CLASSES = IsAuthenticated`
- [x] T010 migration اولیهٔ `imports` و اجرای آن فقط روی دیتابیس توسعه پس از تأیید — `0001_initial` و `0002`/`0003` روی PostgreSQL توسعه (`quantislab`) اعمال شدند

**Checkpoint**: مدل‌ها و مسیر API آماده — داستان ۱ می‌تواند شروع شود.

---

## Phase 3: User Story 1 — بارگذاری امن (Priority: P1) 🎯 MVP

**Goal**: آپلود امن `.xlsx`، هش SHA-256، جلوگیری از تکرار، رد فایل نامعتبر.

**Independent Test**: آپلود معتبر → رکورد+هش؛ تکرار همان فایل → هشدار بدون رکورد دوم؛ فایل غیرمجاز → رد و بدون فایل یتیم.

### Tests

- [x] T011 [P] [US1] `backend/tests/api/test_upload_security.py` — پسوند جعلی، محتوای غیر XLSX، حجم بیش از حد، ZIP bomb → **A12 (بخش امنیت)** (۷ تست)
- [x] T012 [P] [US1] `backend/tests/api/test_duplicate_hash.py` — آپلود دوباره با نام متفاوت → **A12** (۵ تست)
- [x] T013 [P] [US1] `backend/tests/api/test_upload_permissions.py` — درخواست ناشناس 401/403 → FR-012 (۴ تست)

### Implementation

- [x] T014 [US1] endpoint `POST /api/imports/files` در `backend/apps/imports/api/upload.py`
- [x] T015 [US1] اعتبارسنجی نوع واقعی/حجم/نسبت استخراج پیش از ذخیره در `services/storage.py`
- [x] T016 [US1] ثبت رویداد وضعیت `FILE_UPLOADED` در `services/state.py` — `record_status_change` + `AuditEvent.STATUS_CHANGED` (مهاجرت `0003`) با کاربر، زمان و علت برای `FILE_UPLOADED → PARSED/PARSE_FAILED`
- [x] T017 [US1] پیام خطای فارسی بدون افشای مسیر داخلی — با تست `test_error_messages_do_not_leak_server_paths`

**Checkpoint**: فایل با اطمینان پذیرفته/رد می‌شود؛ A12 سبز.

---

## Phase 4: User Story 2 — ساختار ۹ شیت و سرستون تکراری (Priority: P1)

**Goal**: پارس ساختاری کامل با provenance، بدون هیچ محاسبه.

**Independent Test**: پیش‌نمایش ساختاری fixture نمونه، همهٔ شیت‌ها/بخش‌ها/مقادیر را با provenance نشان می‌دهد و `value_state` درست است.

### Tests

- [x] T018 [P] [US2] `backend/tests/parser/test_nine_sheets.py` — **A01**
- [x] T019 [P] [US2] `backend/tests/parser/test_repeated_headers.py` — **A02**
- [x] T020 [P] [US2] `backend/tests/parser/test_reference_material_repeats.py` — **A03**
- [x] T021 [P] [US2] `backend/tests/parser/test_empty_internal_standards.py` — **A07**
- [x] T022 [P] [US2] `backend/tests/parser/test_value_states.py` — **A23**

### Implementation

- [x] T023 [US2] تشخیص ۹ شیت در `parser/sheets.py`
- [x] T024 [US2] بخش‌بندی سرستون تکراری و استخراج عنصر/طول‌موج/واحد در `parser/header_map.py`
- [x] T025 [US2] تولید `RunReading`/`MeasuredValue` با آدرس سلول و `value_state` در `parser/readings.py`
- [x] T026 [US2] ذخیرهٔ فیلدهای دستگاهی به‌صورت خام (بدون تفسیر `QC Status`) — `RunReading.device_fields`
- [x] T027 [US2] ثبت `ParseIssue` برای ساختار ناسازگار و گذار `PARSED`/`PARSE_FAILED` — `services/persist.py`
- [x] T028 [US2] اجرای پارس در تراکنش: نبود رکورد نیمه‌کاره در صورت خطا — `@transaction.atomic`؛ تست `test_unreadable_workbook_keeps_the_raw_file_and_leaves_no_readings`

**Checkpoint**: A01, A02, A03, A07, A23 سبز؛ هیچ عددی «نتیجه» نیست.

---

## Phase 5: User Story 3 — پیش‌نمایش (Priority: P2)

**Goal**: صفحهٔ پیش‌نمایش RTL با شمارش‌ها و خطاهای ساختاری، بدون دکمهٔ تأیید علمی.

**Independent Test**: صفحه پس از آپلود باز می‌شود، شمارش‌ها/خطاها/موارد نامشخص را نشان می‌دهد و هیچ کنترل تأیید/ضریب ندارد.

### Tests

- [x] T029 [P] [US3] `backend/tests/api/test_preview_payload.py` — ساختار پاسخ، نبود هر فیلد نتیجه/QC (۵ تست)
- [x] T030 [P] [US3] آزمون دستی ثبت‌شدهٔ `tsc --noEmit` و `vite build` پس از افزودن صفحه — `cd frontend && npm run build` → `✓ built in 6.75s` (بدون خطای TypeScript)

### Implementation

- [x] T031 [US3] endpoint `GET /api/imports/files/{id}/preview` در `api/preview.py`
- [x] T032 [US3] صفحهٔ بارگذاری و پیش‌نمایش در `frontend/src/pages/Import/` با برچسب «مقدار خام، بدون اعتبار علمی» — `ImportPage.tsx` + `services/imports.ts`
- [x] T033 [US3] جدول RTL با اسکرول افقی برای عنصر/طول‌موج/واحد و نمایش `value_state` غیرعددی — `Table` با `scroll={{ x: 1400 }}` و برچسب فارسی هشت وضعیت

---

## Phase N: Polish

- [x] T034 [P] به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` با خروجی واقعی اجرا (فقط پس از اجرا)
- [x] T035 [P] بازبینی امنیتی آپلود طبق `.agents/skills/security-privacy/SKILL.md` — یافته‌ها در `WORK_LOG.md` بخش ۱۱
- [x] T036 بازبینی نهایی طبق `.agents/skills/code-review/SKILL.md` و ثبت شواهد در گزارش — یافته‌ها در `WORK_LOG.md` بخش ۱۱

---

## Dependencies & Execution Order

- T001 پیش‌نیاز همه چیز است (بدون دسترسی settings، هیچ تستی اجرا نمی‌شود).
- Phase 2 (T005–T010) داستان‌ها را مسدود می‌کند.
- US1 و US2 می‌توانند موازی شوند؛ US3 به US2 وابسته است.
- هیچ وظیفه‌ای نباید وضعیت آزمون را پیش از اجرای واقعی «پاس» علامت بزند.
