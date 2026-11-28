# Tasks: بهره‌برداری آفلاین و بازیابی

**Feature**: `specs/008-offline-ops-restore` | **Tests**: سند/تمرین اجراشده | **A-cases**: A20, A22
**وضعیت**: نیازمند دسترسی مدیر سرور و تأیید مالک

## Phase 1 — Setup

- [ ] T001 ثبت نسخهٔ هدف ویندوز، پایتون، PostgreSQL و مسیرها در `ops/DEPLOY_WINDOWS.md`
- [ ] T002 [P] بازبینی ACL مسیر رازها و ثبت انحراف‌ها در `docs/BOOTSTRAP_AUDIT_FA.md` (بخش ۸.۱)

## Phase 2 — Foundational

- [ ] T003 [P] اطمینان از محلی‌بودن همهٔ فونت/استایل/JS در خروجی build با جست‌وجوی `http` در `frontend/dist`
- [ ] T004 قفل وابستگی‌ها (`requirements.txt` با هش) برای نصب بازتولیدپذیر
- [ ] T005 نوشتن `ops/scripts/install-service.ps1` با حساب سرویس کم‌دسترسی
- [ ] T006 تنظیم bind به `127.0.0.1` یا شبکهٔ داخلی و مستندسازی پورت‌ها

## Phase 3 — US1: کارکرد بدون اینترنت (P1)

- [ ] T007 [P] [US1] نوشتن `ops/OFFLINE_CHECKLIST.md` با گام‌های چرخهٔ کامل
- [ ] T008 [US1] اجرای چرخهٔ کامل روی ماشین با خروجی بسته و ثبت لاگ‌ها
- [ ] T009 [US1] ثبت نتیجهٔ A20 با تاریخ، نسخه و امضا در `ops/OFFLINE_CHECKLIST.md`

## Phase 4 — US2: پیکربندی امن (P1)

- [ ] T010 [P] [US2] بازرسی مخزن برای نبود راز/فایل محیطی (`git grep` روی الگوها)
- [ ] T011 [US2] بازرسی `netstat -ano` و ثبت پورت‌های گوش‌دهنده
- [ ] T012 [US2] مستندسازی مسیر راز و ACL در `ops/DEPLOY_WINDOWS.md`

## Phase 5 — US3: بکاپ و بازیابی (P1)

- [ ] T013 [P] [US3] `ops/scripts/backup.ps1` با `pg_dump -Fc`, کپی فایل‌ها و manifest SHA-256
- [ ] T014 [P] [US3] `ops/scripts/verify-backup.ps1` برای بررسی سلامت بکاپ
- [ ] T015 [US3] `ops/scripts/restore.ps1` با مسیرهای پارامتری
- [ ] T016 [US3] اجرای تمرین بازیابی روی محل جدا و ثبت در `ops/RESTORE_DRILL.md`
- [ ] T017 [US3] مقایسهٔ شمارش رکوردها و هش فایل‌های خام پس از بازیابی (A22)

## Phase 6 — Polish

- [ ] T018 [P] مستندسازی چرخش لاگ و پایش فضای دیسک
- [ ] T019 بازبینی: هیچ ارسال داده به سرویس ابری در پیکربندی نباشد
- [ ] T020 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` برای A20/A22 با مدرک واقعی

## Dependencies

`T001–T006` → `T007–T009` → `T010–T012` → `T013–T017` → `T018–T020`

## Parallel Examples

- T003، T007، T010، T013، T014 مستقل → موازی.

## MVP

US3 (بکاپ/بازیابی) می‌تواند پیش از A20 کامل شود و بیشترین ریسک عملیاتی را می‌پوشاند.
