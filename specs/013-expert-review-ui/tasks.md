# Tasks: صفحهٔ کارشناس و بازبینی نتایج

**Feature**: `specs/013-expert-review-ui` | **Tests**: درخواست‌شده | **A-cases**: A19, A28, A34 (A10 کامل در پلن ۰۱۶)

## Phase 1 — Setup

- [x] T001 [P] ایجاد `frontend/src/api/results.ts` با تایپ نتیجه/نسخه/trace
- [x] T002 [P] ایجاد `backend/tests/review/__init__.py` و fixture نوبت با دو عنصر متفاوت (`tests/fixtures/review_data.py`)
- [x] T003 اطمینان از مسیر `GET /api/runs/{id}/results` با صفحه‌بندی و فیلتر — مسیر نهایی `GET /api/reporting/runs/{id}/results/` در `apps/reporting/api/review.py` (توضیح در بخش «انحراف‌ها»)

## Phase 2 — Foundational

- [x] T004 [P] تست: نتیجه با مقدار `<0.01` متن اصلی را نگه می‌دارد و صفر نمی‌شود (`tests/review/test_run_results.py::test_less_than_value_keeps_its_original_text`)
- [x] T005 endpoint فیلتر `needs_review` (هشدار باز یا QC نامشخص) در `backend/apps/reporting/api/review.py`

## Phase 3 — US1: جدول نتایج (P1)

- [x] T006 [US1] `ResultsTable.tsx` با ستون‌های بند ۸.۱، اسکرول افقی و ستون شناسه ثابت
- [x] T007 [US1] نشان دادن وضعیت هر عنصر جدا (قبول/رد/نامشخص/نیازمند بررسی) با متن فارسی
- [x] T008 [P] [US1] تست: دو عنصر با وضعیت متفاوت حکم یکپارچه نمی‌گیرند (`test_each_element_keeps_its_own_verdict`)

## Phase 4 — US2: جزئیات محاسبه (P1)

- [x] T009 [US2] `TraceDrawer.tsx` با زنجیرهٔ فایل → شیت/سلول → روش → QC → ضریب → خروجی
- [x] T010 [P] [US2] تست: مقادیر Drawer با trace ذخیره‌شده یکی است (بدون محاسبهٔ دوباره در مرورگر) — `test_trace_matches_the_stored_steps_without_recalculation`

## Phase 5 — US3: تغییر با دلیل (P1)

- [x] T011 [US3] `ChangeValueModal.tsx` با فیلد مقدار/طول‌موج و دلیل اجباری
- [x] T012 [US3] اتصال به `POST /api/results/{id}/versions` و نمایش نسخهٔ جدید با تأیید تازه — مسیر پیاده‌شده `POST /api/reporting/results/{id}/review/` با `expected_version_no`
- [x] T013 [P] [US3] تست: دلیل خالی → ۴۰۰؛ دلیل معتبر → نسخهٔ جدید؛ مقدار خام ثابت (`test_reason_required.py`)
- [x] T014 [P] [US3] تست مجوز: نقش غیرمجاز → ۴۰۳ + رویداد (`test_operator_cannot_change_and_the_attempt_is_recorded`)

## Phase 6 — US4: تأیید گروهی (P2)

- [x] T015 [US4] `BulkApproveBar.tsx` با انتخاب ردیف و تأیید گروهی
- [x] T016 [US4] endpoint bulk با اعتبارسنجی ردیف‌به‌ردیف و رد ردیف هشداردار (`BulkApproveView`)
- [x] T017 [P] [US4] تست: تأیید گروهی ردیف هشداردار را رد می‌کند (`test_bulk_approve_guard.py`)
- [x] T018 [US4] دکمهٔ پیوند «چرخهٔ رقیق‌سازی» به مسیر پلن ۰۱۶ (بدون مدل/مسیر تکراری) — دکمهٔ غیرفعال با توضیح + `retest.available = false` از API

## Phase 7 — Polish

- [x] T020 فیلتر/جست‌وجوی ساده (هشدار، وضعیت، عنصر، شناسه)
- [x] T021 اجرای `pytest tests/review -q` و `npm run build` و ثبت نتیجه
- [x] T022 به‌روزرسانی `docs/ACCEPTANCE_TRACEABILITY_FA.md` و `WORK_LOG.md`

## نتیجهٔ اجرا (۶ دسامبر ۲۰۲۶)

| چک | خروجی |
|---|---|
| `pytest tests/review -q` | ۲۰ passed |
| `pytest tests -q` | ۳۳۸ passed |
| `ruff check --select E4,E7,E9,F,B apps tests` | All checks passed |
| `manage.py check` | System check identified no issues |
| `npm run build` | موفق (هشدار chunk > 500kB طبیعی) |

## انحراف‌ها و تصمیم‌های اجرا

1. **مسیر API** — به‌جای `/api/runs/{id}/results` از `/api/reporting/runs/{id}/results/` استفاده شد تا endpointهای نتیجه در اپ `reporting` بمانند و ایمپورت حلقه‌ای با `labconfig` ساخته نشود.
2. **`pending_approval` افزوده شد** — نسخهٔ `draft` هشدار نیست؛ بدون این تفکیک، تأیید گروهی هیچ ردیفی برای تأیید پیدا نمی‌کرد. `needs_review` فقط حکم موتور/QC را نشان می‌دهد.
3. **`RetestRequestModal.tsx` ساخته نشد** — پلن ۰۱۶ مالک چرخه است؛ این پلن فقط دکمهٔ غیرفعال و فیلد `retest` را می‌دهد.
4. **قفل خوش‌بینانه** — `expected_version_no` در سرور: نسخهٔ کهنه ۴۰۹ `stale_result` می‌گیرد.
5. **دلیل خالی** — فیلد سریالایزر `allow_blank=True` شد تا کد پایدار `reason_required` با ۴۰۰ برگردد.
6. **تست UI اجرا نشد** — فرانت test runner ندارد؛ صفحه در مرورگر باز و کلیک نشد.

## Dependencies

`T001–T005` → `T006–T008` → `T009–T010` → `T011–T014` → `T015–T018` → `T020–T022`

**وابستگی بیرونی:** ۰۰۵ (ارزیابی/پیشنهاد)، ۰۰۶ (نسخهٔ نتیجه)، ۰۱۱ (پوسته و ورود)، ۰۱۶ (چرخهٔ رقیق‌سازی).

## Parallel Examples

- T004، T008، T010، T013، T014، T017 مستقل → موازی.

## MVP

US1 + US3 (تا T014): دیدن نتایج و تغییر با دلیل؛ پیش‌نیاز بازبینی واقعی.
