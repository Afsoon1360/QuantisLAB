# Tasks: نگهداری داده و حسابرسی

**Feature**: `specs/020-data-retention-and-audit` | **Tests**: درخواست‌شده | **A-cases**: A25 (A22 و بکاپ در پلن ００۸)

## Phase 1 — Setup

- [ ] T001 ایجاد اپ `backend/apps/audit/` و افزودن به `INSTALLED_APPS`
- [ ] T002 [P] ایجاد `backend/tests/audit/__init__.py`
- [ ] T003 افزودن بخش `LOGGING` با `RotatingFileHandler` به `config/settings.py`

## Phase 2 — Foundational

- [ ] T004 مدل `RetentionPolicy` (نوع داده، مهلت، مبنا، تأییدکننده) با پیش‌فرض «تعریف‌نشده»
- [ ] T005 مدل `RedactionRequest` (هدف، دلیل، درخواست‌کننده، تأییدکننده، زمان، نتیجه)
- [ ] T006 مهاجرت `makemigrations audit` و بازبینی
- [ ] T007 [P] تست: بدون سیاست، هیچ رکوردی «واجد حذف» اعلام نمی‌شود

## Phase 3 — US1: سیاست و فهرست واجد حذف (P1)

- [ ] T008 [US1] دستور `manage.py retention_report` فقط‌خواندنی با خروجی جدول
- [ ] T009 [US1] API `GET /api/audit/retention/report` با مجوز `admin`
- [ ] T010 [P] [US1] تست: مهلت کوتاه → فهرست درست و بدون تغییر داده

## Phase 4 — US2: حذف قانونی (P1)

- [ ] T011 [US2] سرویس `request_redaction` و `approve_redaction` با تأیید دوم اجباری
- [ ] T012 [US2] دستور `manage.py redact_record --confirm` که فیلدهای هویتی را خالی می‌کند
- [ ] T013 [P] [US2] تست: پس از حذف، نتیجه/قرائت/گزارش سالم و رویداد ثبت‌شده
- [ ] T014 [P] [US2] تست: حذف بدون تأیید دوم → رد

## Phase 5 — US3: لاگ و خروجی حسابرسی (P2)

- [ ] T015 [US3] فیلتر لاگ برای حذف کد ملی/گذرواژه/توکن
- [ ] T016 [US3] API `GET /api/audit/export?from=&to=` با CSV و مجوز
- [ ] T017 [P] [US3] تست: خروجی لاگ هیچ الگوی حساس ندارد

## Phase 6 — Polish

- [ ] T018 مستندسازی «غیرقابل‌دستکاری مطلق ادعا نمی‌شود» در `ops/README.md` (بدون تکرار رویهٔ بکاپ/چرخش دیسک که در ۰۰۸ است)
- [ ] T019 اجرای `pytest tests/audit -q` و ثبت نتیجه
- [ ] T020 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md`

## Dependencies

`T001–T007` → `T008–T010` → `T011–T014` → `T015–T017` → `T018–T020`

**وابستگی بیرونی:** ۰۰۷/۰۱۷ (مدل نمونه و اطلاعات هویتی)، ۰۰۸ (بکاپ).

## Parallel Examples

- T002، T007، T010، T013، T014، T017 مستقل → موازی.

## MVP

US2 (حذف قانونی با حفظ سوابق): پاسخ به الزام حریم خصوصی بدون آسیب به داده علمی.
