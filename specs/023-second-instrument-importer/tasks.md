# Tasks: واردکنندهٔ دستگاه دوم

**Feature**: `specs/023-second-instrument-importer` | **Tests**: درخواست‌شده | **A-cases**: A01, A02, A07
**وضعیت**: مسدود تا دریافت فایل واقعی بی‌نام دستگاه دوم

## Phase 1 — Setup

- [ ] T001 [P] ایجاد `backend/tests/parser/test_profile_dispatch.py`
- [ ] T002 [P] ایجاد `backend/tests/parser/test_no_profile_blocks_upload.py`
- [ ] T003 استخراج رابط `ParserProfile` در `apps/imports/parser/profiles/base.py`

## Phase 2 — Foundational

- [ ] T004 انتقال پارسر فعلی به `profiles/icp_oes.py` بدون تغییر رفتار
- [ ] T005 اجرای کامل تست‌های پارسر ۰۰۱ و تأیید عدم تغییر
- [ ] T006 مدل `InstrumentFormat`/`ParserProfile` (نسخه، دستگاه، وضعیت آمادگی)
- [ ] T007 مهاجرت و بازبینی

## Phase 3 — US1: مسدودسازی دستگاه بدون واردکننده (P2)

- [ ] T008 [US1] رد آپلود برای دستگاه بدون پروفایل آزموده با پیام «واردکننده ندارد»
- [ ] T009 [P] [US1] تست: آپلود روی دستگاه دوم تعریف‌شده ولی بدون پروفایل → ۴۰۹

## Phase 4 — US2: واردکنندهٔ قالب دوم (P1، مسدود)

- [ ] T010 [US2] دریافت نمونهٔ واقعی بی‌نام دستگاه دوم و ثبت ساختار در `docs/SOURCES.md`
- [ ] T011 [US2] پیاده‌سازی `profiles/<second>.py` با حفظ provenance کامل
- [ ] T012 [US2] تست: شیت/سرستون تکراری، واحد متفاوت و مقادیر ویژه بدون تبدیل
- [ ] T013 [US2] ثبت `parser_version` و بازتولید نتیجه با همان نسخه

## Phase 5 — Polish

- [ ] T014 اجرای `pytest tests/parser -q` و ثبت نتیجه
- [ ] T015 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md`

## Dependencies

`T001–T007` → `T008–T009` → (مسدود) T010–T013 → `T014–T015`

## Parallel Examples

- T001، T002، T009 مستقل → موازی.

## MVP

US1 (مسدودسازی) + بازآرایی پروفایل: جلوگیری از خطا و آماده‌سازی بدون کد حدسی.
