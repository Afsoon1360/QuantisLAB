# Tasks: موتور ارزیابی QC و تصحیح Decimal

**Feature**: `specs/005-decimal-correction-engine` | **Tests**: درخواست‌شده | **A-cases**: A05, A08, A10, A13, A27, A28, A29, A30, A31, A33 + (از پلن ادغام‌شدهٔ ۰۱۹) A06, A24

> ۲ دسامبر ۲۰۲۶: پلن `019-extended-qc-controls-and-trend` حذف و فرمول‌های هر نوع کنترل به فاز ۹ (T035–T043) منتقل شد؛ تحلیل روند QC در پلن ۰۱۴ ماند.

## Phase 1 — Setup

- [ ] T001 ایجاد اپ `backend/apps/engine/` و افزودن به `INSTALLED_APPS` (نیازمند رفع ACL)
- [ ] T002 [P] ایجاد `backend/tests/qc/`، `backend/tests/correction/`، `backend/tests/results/` با `__init__.py`
- [ ] T003 [P] تنظیم `getcontext().prec = 28` و سیاست گردکردن از نسخهٔ روش در `backend/apps/engine/decimal_context.py`

## Phase 2 — Foundational

- [ ] T004 مدل `QcEvaluation`, `CorrectionApplication`, `CalculationTrace`, `ResultValue` در `backend/apps/engine/models.py`
- [ ] T005 مهاجرت `makemigrations engine` و بازبینی قیدها
- [ ] T006 سرویس `evaluate_qc(reading, method_version)` در `backend/apps/engine/qc.py` بدون هیچ فراخوانی تصحیح
- [ ] T007 سرویس تبدیل‌های مجاز (`none`, `fixed_factor`, `qc_factor`, `time_interpolated`, `blank_subtraction`) در `backend/apps/engine/corrections.py`
- [ ] T008 گاردهای ورودی (QC صفر، واحد ناسازگار، بازهٔ ناقص، تعارض قواعد) در `backend/apps/engine/guards.py`
- [ ] T009 حلقهٔ هماهنگ‌کننده `process_file(file, method_version)` در `backend/apps/engine/pipeline.py`

## Phase 3 — US1: QC مستقل از تصحیح (P1)

- [ ] T010 [P] [US1] تست A05 در `backend/tests/correction/test_accepted_qc_no_multiply.py`
- [ ] T011 [P] [US1] تست A27 در `backend/tests/correction/test_mode_off.py`
- [ ] T012 [US1] اطمینان از اینکه `evaluate_qc` هیچ مقدار نتیجه را نمی‌نویسد (`backend/apps/engine/qc.py`)
- [ ] T013 [US1] ثبت وضعیت‌های «قبول/رد/نامشخص/نیازمند بررسی» در `QcEvaluation`
- [ ] T014 [P] [US1] تست A04-integration در `backend/tests/qc/test_missing_reference.py`

## Phase 4 — US2: حالت preview (P1)

- [ ] T015 [P] [US2] تست A28 در `backend/tests/correction/test_mode_preview.py`
- [ ] T016 [US2] ذخیرهٔ `proposed_value` جدا از `official_value` در `backend/apps/engine/models.py`
- [ ] T017 [US2] مسدودکردن نوشتن مقدار رسمی در حالت `preview` (`backend/apps/engine/pipeline.py`)

## Phase 5 — US3: approved_auto با همهٔ گاردها (P2)

- [ ] T018 [P] [US3] تست A29 در `backend/tests/correction/test_mode_approved_auto.py`
- [ ] T019 [US3] پیاده‌سازی `can_apply_auto(...)` با شش گارد در `backend/apps/engine/guards.py`
- [ ] T020 [US3] ثبت `CorrectionApplication` + `CalculationTrace` برای هر اعمال در `backend/apps/engine/trace.py`
- [ ] T021 [P] [US3] تست A30 در `backend/tests/correction/test_invalid_inputs_stop.py`

## Phase 6 — US4: ممنوعیت‌های سخت (P1)

- [ ] T022 [P] [US4] تست A33 در `backend/tests/correction/test_no_extrapolation.py`
- [ ] T023 [US4] گارد بازه در `interpolate(points, t)` (`backend/apps/engine/corrections.py`)
- [ ] T024 [P] [US4] تست A08 در `backend/tests/correction/test_no_double_blank.py`
- [ ] T025 [US4] حذف `blank_subtraction` از تبدیل‌های مجاز وقتی روش می‌گوید در دستگاه اعمال شده
- [ ] T026 [P] [US4] تست A10 در `backend/tests/correction/test_out_of_range_retest.py`
- [ ] T027 [US4] ثبت `RETEST_OR_DILUTION_REQUIRED` و حفظ مقدار خام

## Phase 7 — US5: بازتولیدپذیری و تغییرناپذیری (P2)

- [ ] T028 [P] [US5] تست A13 در `backend/tests/results/test_reproducibility.py`
- [ ] T029 [US5] تست A31 در `backend/tests/results/test_rule_change_immutability.py`
- [ ] T030 [US5] اطمینان از اینکه ورودی موتور فقط از رکوردهای ذخیره‌شده و نسخهٔ مصوب ساخته می‌شود

## Phase 8 — Polish

- [ ] T031 [P] تست A32 در `backend/tests/correction/test_conflicting_rules_stop.py`
- [ ] T032 بازبینی: نبود `float`، `round()` میان‌مرحله‌ای و `eval`/`exec` در `backend/apps/engine/`
- [ ] T033 اجرای `pytest tests/qc tests/correction tests/results -q --ds=config.settings_offline` و ثبت نتیجه
- [ ] T034 ثبت وضعیت A13 به‌عنوان pending تا تأیید کارشناس با دادهٔ واقعی بی‌نام

## Phase 9 — US6: فرمول هر نوع کنترل (ادغام پلن ۰۱۹، ۲ دسامبر ۲۰۲۶)

- [ ] T035 `QcControlType` و توابع خالص Decimal برای Recovery، Bias، MS، RPD و RSD در `backend/apps/engine/qc_kinds.py`
- [ ] T036 مدل/سرویس `QcPairing` برای جفت نمونه/افزوده و A/B با تأیید کارشناس
- [ ] T037 [P] [US6] تست A06: QC خارج از حد → هشدار و مسدودسازی انتشار، بدون ضرب خودکار
- [ ] T038 [P] [US6] تست A24: معیار نزدیک LOQ از نسخهٔ روش، نه حد عمومی
- [ ] T039 [P] [US6] تست عددی `test_ms_rpd_formulas.py`: MS با ۱۲/۸/۴ → ۱۰۰٪ و تکرار ۱۰/۹ → ۱۰.۵۳٪
- [ ] T040 [US6] ارزیابی ICV/CCV/LCS با بازیابی و ICB/CCB/بلنک با معیار اختلاف مطلق یا حد اختصاصی
- [ ] T041 [US6] نگاشت نوع کنترل با فهرست شناسه و تأیید کارشناس (بدون پیشوند نام) + تست نام گمراه‌کننده
- [ ] T042 [P] [US6] تست: مخرج صفر، واحد ناسازگار یا جفت ناقص → «نیازمند بررسی»
- [ ] T043 [US6] ثبت «قانون تعریف‌نشده» در نبود معیار و مسدودسازی انتشار

## Dependencies

`T001–T009` → `T010–T014` → `T015–T017` → `T018–T021` → `T022–T027` → `T028–T030` → `T031–T034` → `T035–T043`

## Parallel Examples

- T010/T011/T014/T015/T018/T021/T022/T024/T026 فایل‌های تست مستقل → موازی.
- T019 به T008 وابسته است.

## MVP

US1 + US2 + US4 (T001–T027 بدون T018–T021): ارزیابی QC و اثبات اینکه هیچ ضربی در `off`/`preview` رخ نمی‌دهد و ممنوعیت‌های سخت برقرارند.
