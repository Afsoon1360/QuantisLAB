---
description: "فهرست وظایف برش نخست ورود امن XLSX و پیش‌نمایش"
---

# Tasks: ورود امن اکسل ICP-OES و پیش‌نمایش قابل ردیابی

**Input**: `specs/001-icp-oes-xlsx-import/spec.md`, `plan.md`

**Tests**: در این پروژه تست‌ها **اجباری** هستند (قانون ۸ و ۱۲ قانون اساسی). هر وظیفهٔ پیاده‌سازی بدون تست متناظر کامل نیست.

**Organization**: وظایف بر اساس داستان کاربر گروه‌بندی شده‌اند تا هر داستان مستقل قابل پیاده‌سازی و آزمون باشد.

> این فایل پیش‌نویس دستی بر پایهٔ قالب `tasks-template.md` است؛ خروجی اجرای `/speckit.tasks` نیست. هیچ کدام از وظایف انجام نشده است.

## Phase 1: Setup

- [ ] T001 حل پیش‌نیازهای P1–P4 (`docs/PHASE_1_ROADMAP_FA.md`): commit اولیه، دسترسی settings، رفع `EPERM` روی `frontend/dist`، محدودکردن PostgreSQL به loopback — **نیازمند تأیید مالک**
- [ ] T002 ساخت app `imports` با `backend/apps/imports/__init__.py` و ثبت در `INSTALLED_APPS`
- [ ] T003 [P] پیکربندی pytest برای دیتابیس تست بدون افشای راز در `backend/pytest.ini` / `backend/tests/conftest.py`
- [ ] T004 [P] ساخت fixture ساختگیِ ۹ شیتی برچسب‌دار در `backend/tests/fixtures/` (شامل شیت خالی، سرستون تکراری، متن/`<`/`>`/خالی/منفی)

---

## Phase 2: Foundational

**⚠️ بدون این فاز هیچ داستانی قابل شروع نیست.**

- [ ] T005 مدل `UploadedFile` و `InstrumentRun` در `backend/apps/imports/models.py` (هش یکتا، مسیر، نسخهٔ پارسر، وضعیت)
- [ ] T006 [P] مدل `RunReading` و `MeasuredValue` با فیلدهای provenance و `value_state`
- [ ] T007 [P] مدل `ParseIssue` برای هشدار/خطای ساختاری
- [ ] T008 سرویس ذخیره‌سازی خصوصی و محاسبهٔ هش در `backend/apps/imports/services/storage.py`
- [ ] T009 روتر API و مجوز پیش‌فرض بسته در `backend/config/urls.py` و `backend/apps/imports/api/__init__.py`
- [ ] T010 migration اولیهٔ `imports` و اجرای آن فقط روی دیتابیس توسعه پس از تأیید

**Checkpoint**: مدل‌ها و مسیر API آماده — داستان ۱ می‌تواند شروع شود.

---

## Phase 3: User Story 1 — بارگذاری امن (Priority: P1) 🎯 MVP

**Goal**: آپلود امن `.xlsx`، هش SHA-256، جلوگیری از تکرار، رد فایل نامعتبر.

**Independent Test**: آپلود معتبر → رکورد+هش؛ تکرار همان فایل → هشدار بدون رکورد دوم؛ فایل غیرمجاز → رد و بدون فایل یتیم.

### Tests

- [ ] T011 [P] [US1] `backend/tests/api/test_upload_security.py` — پسوند جعلی، محتوای غیر XLSX، حجم بیش از حد، ZIP bomb → **A12 (بخش امنیت)**
- [ ] T012 [P] [US1] `backend/tests/api/test_duplicate_hash.py` — آپلود دوباره با نام متفاوت → **A12**
- [ ] T013 [P] [US1] `backend/tests/api/test_upload_permissions.py` — درخواست ناشناس 401/403 → FR-012

### Implementation

- [ ] T014 [US1] endpoint `POST /api/imports/files` در `backend/apps/imports/api/upload.py`
- [ ] T015 [US1] اعتبارسنجی نوع واقعی/حجم/نسبت استخراج پیش از ذخیره در `services/storage.py`
- [ ] T016 [US1] ثبت رویداد وضعیت `FILE_UPLOADED` در `services/state.py`
- [ ] T017 [US1] پیام خطای فارسی بدون افشای مسیر داخلی

**Checkpoint**: فایل با اطمینان پذیرفته/رد می‌شود؛ A12 سبز.

---

## Phase 4: User Story 2 — ساختار ۹ شیت و سرستون تکراری (Priority: P1)

**Goal**: پارس ساختاری کامل با provenance، بدون هیچ محاسبه.

**Independent Test**: پیش‌نمایش ساختاری fixture نمونه، همهٔ شیت‌ها/بخش‌ها/مقادیر را با provenance نشان می‌دهد و `value_state` درست است.

### Tests

- [ ] T018 [P] [US2] `backend/tests/parser/test_nine_sheets.py` — **A01**
- [ ] T019 [P] [US2] `backend/tests/parser/test_repeated_headers.py` — **A02**
- [ ] T020 [P] [US2] `backend/tests/parser/test_reference_material_repeats.py` — **A03**
- [ ] T021 [P] [US2] `backend/tests/parser/test_empty_internal_standards.py` — **A07**
- [ ] T022 [P] [US2] `backend/tests/parser/test_value_states.py` — **A23**

### Implementation

- [ ] T023 [US2] تشخیص ۹ شیت در `parser/sheets.py`
- [ ] T024 [US2] بخش‌بندی سرستون تکراری و استخراج عنصر/طول‌موج/واحد در `parser/header_map.py`
- [ ] T025 [US2] تولید `RunReading`/`MeasuredValue` با آدرس سلول و `value_state` در `parser/readings.py`
- [ ] T026 [US2] ذخیرهٔ فیلدهای دستگاهی به‌صورت خام (بدون تفسیر `QC Status`)
- [ ] T027 [US2] ثبت `ParseIssue` برای ساختار ناسازگار و گذار `PARSED`/`PARSE_FAILED`
- [ ] T028 [US2] اجرای پارس در تراکنش: نبود رکورد نیمه‌کاره در صورت خطا

**Checkpoint**: A01, A02, A03, A07, A23 سبز؛ هیچ عددی «نتیجه» نیست.

---

## Phase 5: User Story 3 — پیش‌نمایش (Priority: P2)

**Goal**: صفحهٔ پیش‌نمایش RTL با شمارش‌ها و خطاهای ساختاری، بدون دکمهٔ تأیید علمی.

**Independent Test**: صفحه پس از آپلود باز می‌شود، شمارش‌ها/خطاها/موارد نامشخص را نشان می‌دهد و هیچ کنترل تأیید/ضریب ندارد.

### Tests

- [ ] T029 [P] [US3] `backend/tests/api/test_preview_payload.py` — ساختار پاسخ، نبود هر فیلد نتیجه/QC
- [ ] T030 [P] [US3] آزمون دستی ثبت‌شدهٔ `tsc --noEmit` و `vite build` پس از افزودن صفحه

### Implementation

- [ ] T031 [US3] endpoint `GET /api/imports/runs/{id}/preview` در `api/preview.py`
- [ ] T032 [US3] صفحهٔ بارگذاری و پیش‌نمایش در `frontend/src/pages/Import/` با برچسب «مقدار خام، بدون اعتبار علمی»
- [ ] T033 [US3] جدول RTL با اسکرول افقی برای عنصر/طول‌موج/واحد و نمایش `value_state` غیرعددی

---

## Phase N: Polish

- [ ] T034 [P] به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` با خروجی واقعی اجرا (فقط پس از اجرا)
- [ ] T035 [P] بازبینی امنیتی آپلود طبق `.agents/skills/security-privacy/SKILL.md`
- [ ] T036 بازبینی نهایی طبق `.agents/skills/code-review/SKILL.md` و ثبت شواهد در گزارش

---

## Dependencies & Execution Order

- T001 پیش‌نیاز همه چیز است (بدون دسترسی settings، هیچ تستی اجرا نمی‌شود).
- Phase 2 (T005–T010) داستان‌ها را مسدود می‌کند.
- US1 و US2 می‌توانند موازی شوند؛ US3 به US2 وابسته است.
- هیچ وظیفه‌ای نباید وضعیت آزمون را پیش از اجرای واقعی «پاس» علامت بزند.
