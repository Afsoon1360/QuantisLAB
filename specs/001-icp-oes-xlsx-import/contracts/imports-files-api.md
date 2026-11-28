# API Contract: ورود فایل و پیش‌نمایش ساختاری

**Feature**: `specs/001-icp-oes-xlsx-import` | **پیاده‌سازی**: `backend/apps/imports/api/`

همهٔ مسیرها نیازمند احراز هویت‌اند (`IsAuthenticated`). پاسخ‌های بدون ورود: `401`/`403`.
مسیرها در `config/urls.py` با پیشوند `api/imports/` قرار می‌گیرند (اتصال هنوز مسدود است؛ در حالت آفلاین `config/urls_offline.py` همین پیشوند را سرو می‌کند).

## POST `/api/imports/files`

بدنهٔ `multipart/form-data`:

| فیلد | نوع | لازم | توضیح |
|---|---|---|---|
| `file` | file | بله | فایل XLSX؛ رشتهٔ جادویی `PK\x03\x04` بررسی می‌شود |
| `confirm_duplicate` | string | خیر | `true` برای ثبت صریح نسخهٔ تکراری |

**پاسخ ۲۰۱**:

```json
{
  "id": 1,
  "original_filename": "run.xlsx",
  "sha256": "<64 hex>",
  "parse_status": "PARSED",
  "parser_version": "imports-parser-0.1.0",
  "duplicate_of": null,
  "sheets": [{"name": "Corrected Intensities", "present": true, "status": "populated", "row_count": 12}],
  "reading_count": 3,
  "value_count": 24,
  "issue_count": 0
}
```

**خطاها**:

| کد | HTTP | `code` |
|---|---|---|
| فایل ارسال نشده | 400 | `no_file` |
| نوع/حجم/نسبت فشرده‌سازی نامعتبر | 400 | `not_xlsx` / `too_large` / `suspicious_compression` |
| همان بایت‌ها قبلاً ثبت شده | 409 | `duplicate_file` (همراه `existing_id`, `existing_uploaded_at`, `hint`) |
| XLSX قابل خواندن نیست | 422 | `parse_failed` |
| سقف ساختاری رد شد | 422 | `parse_limit_exceeded` |

## GET `/api/imports/files/{id}/preview`

**پاسخ ۲۰۰** (نمای ساختاری، بدون هیچ ادعای علمی):

```json
{
  "id": 1,
  "original_filename": "run.xlsx",
  "sha256": "<64 hex>",
  "parse_status": "PARSED",
  "parser_version": "imports-parser-0.1.0",
  "notice": "مقدار خام، بدون اعتبار علمی؛ در این مرحله هیچ ارزیابی QC یا ضریبی اعمال نشده است.",
  "reading_count": 3,
  "value_count": 24,
  "value_state_counts": {"numeric": 12, "less_than": 1, "text": 2, "empty": 1},
  "element_counts": {"Al": 4, "Fe": 4},
  "issues": [{"severity": "warning", "code": "…", "sheet": "…", "cell": "B7", "message": "…"}],
  "readings": [
    {"id": 1, "sheet": "…", "row_number": 7, "raw_sample_id": "s1", "read_at_text": "…", "kind": "unknown",
     "device_fields": {}, "values": [{"element": "Al", "wavelength_nm": "396.1530", "unit": "wt%",
     "active_header": "Al 396.153 (wt%)", "raw_text": "<0.01", "numeric_value": "0.01",
     "value_state": "less_than", "source_cell": "D7"}]}
  ]
}
```

**خطاها**: `404 not_found`.

## تضمین‌های قرارداد

1. هیچ فیلدی به نام `result`, `qc_status`, `corrected_value`, `factor` در پاسخ‌ها وجود ندارد و نباید اضافه شود.
2. `source_cell` و `source_row` برای هر مقدار همیشه پر است.
3. ترتیب `values` بر اساس `source_column` است تا نمای کلاینت با فایل یکی باشد.
4. حداکثر ۵۰۰ ردیف در پیش‌نمایش و ۲۰۰ خطا در هر پاسخ برگردانده می‌شود.
