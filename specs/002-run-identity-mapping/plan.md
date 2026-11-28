# Implementation Plan: نگاشت شناسهٔ خام به نمونهٔ تأییدشده

**Branch**: `002-run-identity-mapping` | **Spec**: `specs/002-run-identity-mapping/spec.md`
**Roadmap**: برش S4 | **Acceptance**: A11 + حالت نامشخص

## Summary

شناسهٔ خام هر قرائت را به نمونهٔ آزمایشگاهی متصل می‌کند، اما فقط از طریق تصمیم صریح و ثبت‌شدهٔ انسان. هیچ حدس، پیشوندخوانی یا تطبیق فازی در مسیر تصمیم نیست. نوع ردیف (نمونه/بلنک/CRM/…) نیز پیش‌فرض «نامشخص» دارد تا ارزیابی QC روی ردیف اشتباه اجرا نشود.

## Technical Context

- Python 3.13 / Django 5.2 / DRF؛ ادامهٔ اپ موجود `backend/apps/imports`
- دیتابیس: PostgreSQL 17 در محیط واقعی؛ SQLite آفلاین برای تست (`config/settings_offline.py`)
- تست: pytest + pytest-django؛ fixture ساختگی موجود در `backend/tests/fixtures/`
- رابط: در این برش فقط API؛ نمایش در ویژگی ۰۰۳
- وابستگی بیرونی جدید: ندارد (بدون fuzzy matching، بدون NLP)

## Constitution Check

| اصل | وضعیت | توضیح |
|---|---|---|
| ۳ (دادهٔ خام تغییرناپذیر + provenance) | PASS | نگاشت روی رکورد قرائت موجود اضافه می‌شود، مقدار خام دست نمی‌خورد |
| ۴ (بدون حدس، BLOCK/REVIEW) | PASS | شناسهٔ نامشخص → `NEEDS_MAPPING`، بدون تطبیق خودکار |
| ۵ (فقط نسخهٔ مصوب) | N/A | این ویژگی محاسبهٔ علمی ندارد |
| ۸ (آزمون صریح A11) | PASS | تست مستقل + حالت نامشخص |
| ۹ (استک ثابت) | PASS | بدون وابستگی جدید |
| ۱۰ (جداسازی داده و راز) | PASS | بدون تغییر در مسیر رازها |

## Phase 0 — تصمیم‌های طراحی

1. **مدل نگاشت** ← `SampleIdMapping(raw_text, sample, status, approved_by, approved_at, reason)`؛ یکتایی روی `(source_file, raw_text)` و امکان نگاشت یکسان در فایل‌های مختلف.
2. **وضعیت** ← `draft` | `approved`؛ فقط `approved` در محاسبه مصرف می‌شود.
3. **تعارض** ← نگاشت یک `raw_text` به دو نمونهٔ متفاوت در دو فایل → `MappingConflict` ثبت و وضعیت فایل `NEEDS_MAPPING`.
4. **رویداد** ← `MappingEvent` تغییرناپذیر با `previous_value`, `new_value`, `actor`, `at`, `reason`.
5. **نوع ردیف** ← مقدار پیش‌فرض `unknown`؛ تغییر با رویداد؛ مقدار از ستون صریح یا انتخاب کارشناس.
6. **جلوگیری از حدس** ← هیچ کدی مسیر «similarity score» نمی‌سازد؛ در بازبینی کد این موضوع چک می‌شود.

## Phase 1 — طراحی

- **مدل‌ها**: `SampleIdMapping`, `MappingEvent`, `Sample` (حداقلی تا ویژگی ۰۰۷)، `RunReading.kind`
- **API**:
  - `GET /api/imports/files/{id}/identifiers` → فهرست شناسهٔ خام + تعداد قرائت + وضعیت نگاشت
  - `POST /api/imports/files/{id}/mappings` → ساخت/به‌روزرسانی نگاشت با `reason`
  - `POST /api/imports/files/{id}/mappings/{mapping_id}/approve` → تأیید
  - `PATCH /api/imports/files/{id}/readings/{reading_id}/kind` → تعیین نوع ردیف
- **قواعد وضعیت**: `PARSED` → `NEEDS_MAPPING` تا وقتی همهٔ شناسه‌های لازم `approved` نشوند → `READY_FOR_QC`
- **تست‌ها** (`backend/tests/imports/`):
  - `test_id_mapping.py` (A11): بدون تأیید هیچ اتصالی نیست
  - `test_unknown_kind_default.py`: `blk` بدون ستون نوع → `unknown`
  - `test_mapping_events.py`: ثبت دو رویداد مستقل
  - `test_mapping_conflict.py`: تعارض بین فایل‌ها
  - `test_status_gate.py`: نگاشت ناقص → بدون عبور به QC

## Project Structure

```text
backend/apps/imports/
├── models.py            (ویرایش: SampleIdMapping, MappingEvent, kind choices)
├── services/id_mapping.py   (جدید)
├── api/views.py         (ویرایش: endpoints شناسه/نگاشت/نوع)
└── api/urls.py          (ویرایش)
backend/tests/imports/   (جدید)
```

## Risks

| ریسک | کاهش |
|---|---|
| تبدیل «شبیه‌بودن نام» به تطبیق خودکار در آینده | قاعدهٔ صریح در بازبینی کد + تست منفی |
| تغییر نگاشت پس از تولید نتیجه | نسخه‌دارکردن نگاشت در S8؛ فعلاً ممنوعیت حذف |
| رشد تعداد شناسه‌ها | صفحه‌بندی API و فهرست تجمیعی |

## Done When

- A11 و حالت نامشخص با تست واقعی پاس شوند
- هیچ مسیر کدی تطبیق خودکار شناسه نسازد
- گذار وضعیت فایل با کاربر/زمان قابل ردیابی باشد
