# Data Model: ورود امن اکسل ICP-OES

**Feature**: `specs/001-icp-oes-xlsx-import` | **پیاده‌سازی‌شده در**: `backend/apps/imports/models.py` + `migrations/0001_initial.py`

## UploadedFile

| فیلد | نوع | قید | معنا |
|---|---|---|---|
| `original_filename` | CharField(255) | لازم | نام اصلی برای نمایش؛ در مسیر ذخیره استفاده نمی‌شود |
| `sha256` | CharField(64) | ایندکس‌شده + ایندکس ترکیبی با `parse_status` | اثرانگشت محتوای خام |
| `storage_path` | CharField(500) | لازم | مسیر نسبی خصوصی فایل ذخیره‌شده |
| `size_bytes` | BigInteger | لازم | اندازهٔ اصلی |
| `parser_version` | CharField(40) | پیش‌فرض `imports-parser-0.1.0` | نسخهٔ پارسر برای بازتولید |
| `parse_status` | CharField(20) | `FILE_UPLOADED`/`PARSED`/`NEEDS_MAPPING`/`PARSE_FAILED` | وضعیت پارس |
| `parse_finished_at` | DateTime | nullable | زمان پایان پارس |
| `duplicate_of` | FK(self) | nullable, SET_NULL | نسخهٔ اصلی در صورت تکرار تأییدشده |
| `uploaded_by` | FK(user) | nullable, SET_NULL | آپلودکننده |
| `uploaded_at` | DateTime | auto_now_add | زمان آپلود |

**قواعد**: `sha256` تغییرناپذیر است؛ رکورد تکرار فقط با `confirm_duplicate=true` ساخته می‌شود و همیشه `duplicate_of` دارد.

## RunReading

| فیلد | نوع | قید |
|---|---|---|
| `source_file` | FK(UploadedFile, CASCADE) | لازم |
| `sheet` | CharField(120) | لازم |
| `row_number` | Integer | لازم |
| `sequence_no` | Integer | لازم |
| `raw_sample_id` | CharField(255) | متن خام، بدون استنتاج |
| `read_at_text` | CharField(120) | متن زمان خام |
| `kind` | CharField(20) | پیش‌فرض `unknown` |
| `device_fields` | JSONField | فیلدهای دستگاه به‌صورت خام |

**قید**: `UniqueConstraint(source_file, sheet, row_number)` = `uniq_reading_per_source_row`

## MeasuredValue

| فیلد | نوع | قید |
|---|---|---|
| `reading` | FK(RunReading, CASCADE) | لازم |
| `element` | CharField(8) | از سرستون فعال |
| `wavelength_nm` | Decimal(9,4) | nullable |
| `unit` | CharField(32) | از سرستون |
| `active_header` | CharField(120) | متن کامل سرستون |
| `raw_text` | CharField(255) | متن اصلی سلول |
| `numeric_value` | Decimal(24,10) | فقط برای وضعیت عددی/مرزی |
| `value_state` | CharField(20) | یکی از ۸ وضعیت |
| `source_sheet`, `source_row`, `source_column`, `source_cell` | — | provenance کامل |

**قید**: `UniqueConstraint(reading, source_sheet, source_cell, element, wavelength_nm, unit)` = `uniq_value_per_source_cell`
**ایندکس**: `(element, wavelength_nm)`
**قاعدهٔ حیاتی**: برای `less_than`/`greater_than` مقدار مرز در `numeric_value` می‌ماند ولی `value_state` هرگز به `numeric` تبدیل نمی‌شود؛ برای `text`/`empty`/`negative`/`parse_error` هیچ عدد مصنوعی ساخته نمی‌شود.

## ParseIssue

`source_file` (FK), `severity` (`info`/`warning`/`error`), `code`, `sheet`, `cell`, `message`, `created_at`.

## وضعیت‌های مقدار (`value_state`)

`numeric` · `zero` · `negative` · `text` · `empty` · `less_than` · `greater_than` · `parse_error`

## روابط

```text
UploadedFile 1─n RunReading 1─n MeasuredValue
UploadedFile 1─n ParseIssue
UploadedFile 1─1 UploadedFile (duplicate_of)
```

## خارج از دامنهٔ این برش

`InstrumentRun`, `Sample`, `MethodVersion`, `QcEvaluation`, `ResultValue` — به ترتیب در ویژگی‌های ۰۰۲، ۰۰۴، ۰۰۵، ۰۰۶.
