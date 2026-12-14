# Tasks: واردکنندهٔ دستگاه دوم

**Feature**: `specs/023-second-instrument-importer` | **Tests**: انجام‌شده برای بخش ممکن | **A-cases**: A01, A02, A07
**وضعیت**: نیمه‌انجام (۹ از ۱۳). مسدودسازی و رجیستری پروفایل آماده است؛ قالب دوم مسدود است (فایل واقعی دستگاه دوم نرسیده).

## Phase 1 — Setup

- [x] T001 [P] ایجاد `backend/tests/parser/test_profile_dispatch.py` (۴ تست)
- [x] T002 [P] ایجاد `backend/tests/parser/test_no_profile_blocks_upload.py` (۴ تست)
- [x] T003 استخراج رابط `ParserProfile` در `apps/imports/parser/profiles/base.py` — `name`, `label`, `version`, `tested`, `detect`, `parse`

## Phase 2 — Foundational

- [x] T004 انتقال پارسر فعلی به `profiles/icp_oes.py` بدون تغییر رفتار — **بدون جابه‌جایی فایل**: پروفایل، `parse_workbook` موجود را می‌پیچد تا ریسک تغییر رفتار صفر بماند؛ تست برابری خروجی اضافه شد
- [x] T005 اجرای کامل تست‌های پارسر ۰۰۱ و تأیید عدم تغییر — ۱۷ تست پارسر پاس شد؛ `pytest tests -q` → ۴۹۷ passed
- [x] T006 مدل `InstrumentFormat`/`ParserProfile` (نسخه، دستگاه، وضعیت آمادگی) — مدل تازه ساخته **نشد**؛ رجیستری کدی `PROFILES` استفاده شد و آمادگی دستگاه از `Instrument.has_tested_importer` (پلن ۰۱۰) خوانده می‌شود
- [x] T007 مهاجرت و بازبینی — `imports/0007_uploadedfile_parser_profile.py` (فیلد `parser_profile`)

## Phase 3 — US1: مسدودسازی دستگاه بدون واردکننده (P2)

- [x] T008 [US1] رد آپلود برای دستگاه بدون پروفایل آزموده با پیام «واردکننده ندارد» — کد `instrument_not_ready` (۴۰۹) و `profile_not_tested` (۴۰۹)؛ هیچ فایلی ذخیره نمی‌شود
- [x] T009 [P] [US1] تست: آپلود روی دستگاه دوم تعریف‌شده ولی بدون پروفایل → ۴۰۹ — `test_device_without_a_tested_importer_is_blocked`

## Phase 4 — US2: واردکنندهٔ قالب دوم (P1، مسدود)

- [ ] T010 [US2] دریافت نمونهٔ واقعی بی‌نام دستگاه دوم و ثبت ساختار در `docs/SOURCES.md` — **مسدود: فایل نرسیده است**
- [ ] T011 [US2] پیاده‌سازی `profiles/<second>.py` با حفظ provenance کامل — **مسدود: کد حدسی نوشته نمی‌شود (FR-006)**
- [ ] T012 [US2] تست: شیت/سرستون تکراری، واحد متفاوت و مقادیر ویژه بدون تبدیل — **مسدود**
- [ ] T013 [US2] ثبت `parser_version` و بازتولید نتیجه با همان نسخه — **مسدود برای قالب دوم؛ برای قالب نخست پاس است**

## Phase 5 — Polish

- [x] T014 اجرای `pytest tests/parser -q` و ثبت نتیجه — ۱۷ passed (۹ تست تازه + ۸ تست ۰۰۱)
- [x] T015 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md` — بخش ۳۵

## Dependencies

`T001–T007` → `T008–T009` → (مسدود) T010–T013 → `T014–T015`

## Parallel Examples

- T001، T002، T009 مستقل → موازی.

## MVP

US1 (مسدودسازی) + رجیستری پروفایل: جلوگیری از خطای قالب اشتباه، بدون کد حدسی. انجام شد.
