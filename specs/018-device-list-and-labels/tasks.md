# Tasks: فهرست دستگاه و برچسب‌ها

**Feature**: `specs/018-device-list-and-labels` | **Tests**: درخواست‌شده | **A-cases**: A18 (A15 در پلن ۰۰۷)
**وضعیت:** ۱۹/۱۹ انجام شد (۶ دسامبر ۲۰۲۶).

## Phase 1 — Setup

- [x] T001 [P] ایجاد `backend/tests/samples/test_device_list_export.py`
- [x] T002 [P] ایجاد `frontend/src/pages/samples/CopyCodeButton.tsx`
- [x] T003 افزودن مسیر `api/samples/device-list` به `apps/samples/api/urls.py`

## Phase 2 — Foundational

- [x] T004 مدل `DeviceListTemplate` (ستون‌ها، ترتیب، نسخه، وضعیت تأیید) — ناوابسته‌شدنی پس از تأیید
- [x] T005 مدل `DeviceListExport` (بازه، کاربر، زمان، فایل، هش) — فقط‌افزودنی
- [x] T006 مهاجرت `makemigrations samples` و بازبینی — `0003_devicelisttemplate_devicelistexport_and_more.py`
- [x] T007 [P] تست: ترتیب ستون‌ها و برچسب «نیازمند آزمون دستگاه» در فایل

## Phase 3 — US1: خروجی فهرست (P1)

- [x] T008 [US1] سرویس `export_device_list(filters, template)` با `openpyxl` و `csv` — `build_device_list` در `apps/samples/export/device_list.py`
- [x] T009 [US1] API `GET /api/samples/device-list?format=csv|xlsx` با مجوز و ثبت رویداد — پارامتر `file_format` (انحراف ۱)
- [x] T010 [US1] رفتار صریح با نمونهٔ باطل‌شده (حذف + شمارش در گزارش خروجی) — `include_voided` اختیاری
- [x] T011 [P] [US1] تست: خروجی شامل کد پذیرش/شناسهٔ گزارش و بدون شناسهٔ تکراری

## Phase 4 — US2: کپی و برچسب (P2)

- [x] T012 [US2] `CopyCodeButton.tsx` با کپی و پیام موفقیت
- [x] T013 [US2] `LabelPreview.tsx` با QR/بارکد محلی — QR با `segno==1.6.6` در سرور و SVG؛ فرانت فقط نمایش و چاپ
- [x] T014 [P] [US2] تست: برچسب بدون هیچ آدرس خارجی رندر می‌شود

## Phase 5 — US3: نسخهٔ قالب (P2)

- [x] T015 [US3] تغییر قالب فقط با مجوز `technical_manager` و ثبت نسخهٔ جدید
- [x] T016 [P] [US3] تست: خروجی با قالب قبلی پس از نسخهٔ جدید بازتولیدپذیر است

## Phase 6 — Polish

- [x] T017 اجرای `pytest tests/samples -q` و `npm run build` و ثبت نتیجه — 54 passed در پوشه، 447 در کل، build موفق
- [x] T018 ثبت Q15 (قالب دستگاه) در `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md` — بخش ۱۴ و Q40–Q41
- [x] T019 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md`

## انحراف‌ها و تصمیم‌های اجرا

1. **پارامتر `file_format` به‌جای `format`** — DRF پارامتر `format` را برای مذاکرهٔ محتوا می‌گیرد و برای مقدار ناشناخته ۴۰۴ می‌دهد؛ `?format=xlsx` همه‌وقت ۴۰۴ بود.
2. **کتابخانهٔ QR** — `segno==1.6.6` (خالص پایتون، MIT، بدون شبکه) به `requirements.lock.txt` اضافه شد؛ هیچ بستهٔ npm اضافه نشد.
3. **برچسب در سرور** — `GET /api/samples/samples/<pk>/label.svg` خود SVG با QR را می‌دهد؛ `LabelPreview` فقط نمایش و چاپ می‌کند.
4. **`lab_no` = `client_reference`** — شناسه‌ای که پذیرش از مشتری می‌گیرد و اپراتور در دستگاه تایپ می‌کند؛ کد پذیرش ستون جداست.
5. **فایل ذخیره نمی‌شود** — خروجی در حافظه ساخته و یک‌بار فرستاده می‌شود؛ `DeviceListExport` فقط هش، شمار ردیف و فیلترها را نگه می‌دارد.
6. **باطل پیش‌فرض حذف** — با `include_voided=1` می‌آید؛ در هر دو حالت شمارش در سابقه ثبت می‌شود.
7. **اعتبارسنجی ستون** — فقط هشت فیلد مجاز؛ ستون ناشناخته، تکراری یا خالی رد می‌شود.


## Dependencies

`T001–T007` → `T008–T011` → `T012–T014` → `T015–T016` → `T017–T019`

**وابستگی بیرونی:** ۰۰۷ (پذیرش)، ۰۱۰ (عناصر روش)، ۰۱۷ (نمای نمونه).

## Parallel Examples

- T001، T002، T007، T011، T014، T016 مستقل → موازی.

## MVP

US1 (تا T011): خروجی فهرست با برچسب هشدار؛ بیشترین اثر در کاهش خطای تایپ.
