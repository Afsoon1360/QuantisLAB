# Tasks: فهرست دستگاه و برچسب‌ها

**Feature**: `specs/018-device-list-and-labels` | **Tests**: درخواست‌شده | **A-cases**: A18 (A15 در پلن ۰۰۷)

## Phase 1 — Setup

- [ ] T001 [P] ایجاد `backend/tests/samples/test_device_list_export.py`
- [ ] T002 [P] ایجاد `frontend/src/pages/samples/CopyCodeButton.tsx`
- [ ] T003 افزودن مسیر `api/samples/device-list` به `apps/samples/api/urls.py`

## Phase 2 — Foundational

- [ ] T004 مدل `DeviceListTemplate` (ستون‌ها، ترتیب، نسخه، وضعیت تأیید)
- [ ] T005 مدل `DeviceListExport` (بازه، کاربر، زمان، فایل، هش)
- [ ] T006 مهاجرت `makemigrations samples` و بازبینی
- [ ] T007 [P] تست: ترتیب ستون‌ها و برچسب «نیازمند آزمون دستگاه» در فایل

## Phase 3 — US1: خروجی فهرست (P1)

- [ ] T008 [US1] سرویس `export_device_list(filters, template)` با `openpyxl` و `csv`
- [ ] T009 [US1] API `GET /api/samples/device-list?format=csv|xlsx` با مجوز و ثبت رویداد
- [ ] T010 [US1] رفتار صریح با نمونهٔ باطل‌شده (حذف + شمارش در گزارش خروجی)
- [ ] T011 [P] [US1] تست: خروجی شامل کد پذیرش/شناسهٔ گزارش و بدون شناسهٔ تکراری

## Phase 4 — US2: کپی و برچسب (P2)

- [ ] T012 [US2] `CopyCodeButton.tsx` با کپی و پیام موفقیت
- [ ] T013 [US2] `LabelPreview.tsx` با QR/بارکد محلی (کتابخانهٔ سبک، فقط پس از تأیید Phase 0)
- [ ] T014 [P] [US2] تست: برچسب بدون هیچ آدرس خارجی رندر می‌شود

## Phase 5 — US3: نسخهٔ قالب (P2)

- [ ] T015 [US3] تغییر قالب فقط با مجوز `technical_manager` و ثبت نسخهٔ جدید
- [ ] T016 [P] [US3] تست: خروجی با قالب قبلی پس از نسخهٔ جدید بازتولیدپذیر است

## Phase 6 — Polish

- [ ] T017 اجرای `pytest tests/samples -q` و `npm run build` و ثبت نتیجه
- [ ] T018 ثبت Q15 (قالب دستگاه) در `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md`
- [ ] T019 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md`

## Dependencies

`T001–T007` → `T008–T011` → `T012–T014` → `T015–T016` → `T017–T019`

**وابستگی بیرونی:** ۰۰۷ (پذیرش)، ۰۱۰ (عناصر روش)، ۰۱۷ (نمای نمونه).

## Parallel Examples

- T001، T002، T007، T011، T014، T016 مستقل → موازی.

## MVP

US1 (تا T011): خروجی فهرست با برچسب هشدار؛ بیشترین اثر در کاهش خطای تایپ.
