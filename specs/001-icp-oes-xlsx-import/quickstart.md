# Quickstart Validation: ورود امن اکسل ICP-OES

**Feature**: `specs/001-icp-oes-xlsx-import`

## پیش‌نیازها

- Python 3.13 در `backend/.venv`
- بدون نیاز به دیتابیس واقعی: از `config/settings_offline.py` استفاده می‌شود (SQLite در حافظه، بدون راز)
- هیچ فایل واقعی آزمایشگاه لازم نیست؛ fixture ساختگی برچسب‌دار کافی است

## ۱. آزمون سریع ساختاری (بدون Django)

```bash
cd backend
.venv/Scripts/python.exe -m pytest tests/parser tests/services -p no:django -q
```

انتظار: **۲۵ passed**

## ۲. آزمون کامل با Django روی SQLite آفلاین

```bash
cd backend
.venv/Scripts/python.exe -m pytest tests -q --ds=config.settings_offline
```

انتظار: **۳۰ passed** (شامل ۵ تست API)

## ۳. بررسی سلامت پیکربندی

```bash
cd backend
.venv/Scripts/python.exe manage.py check --settings=config.settings_offline
```

انتظار: `System check identified no issues (0 silenced).`

## ۴. سناریوی دستی آپلود تکراری (A12)

1. یک کاربر بسازید و با `APIClient` احراز هویت کنید.
2. `POST /api/imports/files` با `synthetic_xlsx_bytes()` → انتظار `201` و `parse_status=PARSED`.
3. همان بایت‌ها را با نام دیگر بفرستید → انتظار `409` با `code=duplicate_file` و `UploadedFile.objects.count() == 1`.
4. همان بایت‌ها با `confirm_duplicate=true` → انتظار `201` و `duplicate_of` برابر شناسهٔ اول.

## ۵. سناریوی دستی پیش‌نمایش (A01/A23)

1. `GET /api/imports/files/{id}/preview`.
2. بررسی کنید همهٔ ۹ شیت در `sheets` آمده‌اند (غایب‌ها با `present=false`).
3. بررسی کنید مقدار `<0.01` با `value_state=less_than` و `raw_text="<0.01"` برگردد و هیچ فیلد نتیجه/ضریب در پاسخ نباشد.

## چه چیزی این برش اثبات نمی‌کند

- هیچ ارزیابی QC، ضریب یا نتیجهٔ علمی‌ای وجود ندارد و نباید انتظار آن داشت.
- اجرا روی PostgreSQL واقعی انجام نشده است (`backend.env` ناخوانا)؛ migration فقط روی SQLite آزموده شده.
- API در سرور واقعی سرو نمی‌شود تا وقتی `config/urls.py` اتصال بگیرد.
