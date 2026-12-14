# Tasks: نگهداری داده و حسابرسی

**Feature**: `specs/020-data-retention-and-audit` | **Tests**: درخواست‌شده | **A-cases**: A25 (A22 و بکاپ در پلن ００۸)

## Phase 1 — Setup

- [x] T001 ایجاد اپ `backend/apps/audit/` و افزودن به `INSTALLED_APPS`
- [x] T002 [P] ایجاد `backend/tests/audit/__init__.py`
- [x] T003 افزودن بخش `LOGGING` با `RotatingFileHandler` به `config/settings.py`

## Phase 2 — Foundational

- [x] T004 مدل `RetentionPolicy` (نوع داده، مهلت، مبنا، تأییدکننده) با پیش‌فرض «تعریف‌نشده»
- [x] T005 مدل `RedactionRequest` (هدف، دلیل، درخواست‌کننده، تأییدکننده، زمان، نتیجه)
- [x] T006 مهاجرت `makemigrations audit` و بازبینی
- [x] T007 [P] تست: بدون سیاست، هیچ رکوردی «واجد حذف» اعلام نمی‌شود — `tests/audit/test_retention_policy.py::test_without_policy_no_record_is_eligible`

## Phase 3 — US1: سیاست و فهرست واجد حذف (P1)

- [x] T008 [US1] دستور `manage.py retention_report` فقط‌خواندنی با خروجی جدول
- [x] T009 [US1] API `GET /api/audit/retention/report` با مجوز `admin`
- [x] T010 [P] [US1] تست: مهلت کوتاه → فهرست درست و بدون تغییر داده — `test_short_policy_lists_only_the_old_records` و `test_report_changes_no_data`

## Phase 4 — US2: حذف قانونی (P1)

- [x] T011 [US2] سرویس `request_redaction` و `approve_redaction` با تأیید دوم اجباری
- [x] T012 [US2] دستور `manage.py redact_record --confirm --requested-by <user> --approved-by <user>` که فیلدهای هویتی را خالی می‌کند؛ دو کاربر متفاوت اجباری است (در بخش ۳۲ `WORK_LOG.md` اصلاح شد)
- [x] T013 [P] [US2] تست: پس از حذف، نتیجه/قرائت/گزارش سالم و رویداد ثبت‌شده — `test_redaction_clears_identity_and_keeps_the_scientific_record`
- [x] T014 [P] [US2] تست: حذف بدون تأیید دوم → رد — `test_redaction_without_second_confirmation_is_refused` و `test_approval_by_the_requester_is_refused`

## Phase 5 — US3: لاگ و خروجی حسابرسی (P2)

- [x] T015 [US3] فیلتر لاگ برای حذف کد ملی/گذرواژه/توکن
- [x] T016 [US3] API `GET /api/audit/export?from=&to=` با CSV و مجوز
- [x] T017 [P] [US3] تست: خروجی لاگ هیچ الگوی حساس ندارد — `tests/audit/test_log_filter.py` (۵ تست)

## Phase 6 — Polish

- [x] T018 مستندسازی «غیرقابل‌دستکاری مطلق ادعا نمی‌شود» در `ops/README.md` (بدون تکرار رویهٔ بکاپ/چرخش دیسک که در ۰۰۸ است)
- [x] T019 اجرای `pytest tests/audit -q` و ثبت نتیجه — ۲۰ passed؛ `pytest tests -q` → ۴۶۷ passed
- [x] T020 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md`

## Phase 7 — تصحیح پس از بازبینی (۱۴ دسامبر ۲۰۲۶)

- [x] T021 نوشتن ۲۰ تست برای `backend/tests/audit/` (پوشه فقط `__init__.py` داشت و هیچ تستی اجرا نشده بود)
- [x] T022 رفع ایراد: `redact_record` بدون `--requested-by`/`--approved-by` یا با یک کاربر رد می‌شود؛ سرویس هم بدون دو طرف حذف نمی‌کند
- [x] T023 اجرای دوبارهٔ `pytest tests -q` → ۴۶۷ passed و `ruff` → All checks passed

## Dependencies

`T001–T007` → `T008–T010` → `T011–T014` → `T015–T017` → `T018–T020`

**وابستگی بیرونی:** ۰۰۷/۰۱۷ (مدل نمونه و اطلاعات هویتی)، ۰۰۸ (بکاپ).

## Parallel Examples

- T002، T007، T010، T013، T014، T017 مستقل → موازی.

## MVP

US2 (حذف قانونی با حفظ سوابق): پاسخ به الزام حریم خصوصی بدون آسیب به داده علمی.