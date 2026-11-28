# Research: ورود امن اکسل ICP-OES

**Feature**: `specs/001-icp-oes-xlsx-import` | همهٔ تصمیم‌ها با اجرای واقعی آزموده شده‌اند.

## D1. موتور خواندن اکسل

- **Decision**: `openpyxl` در حالت `read_only=True, data_only=True`.
- **Rationale**: تنها وابستگی از قبل موجود در پروژه؛ حالت read-only مصرف حافظه را برای فایل بزرگ مهار می‌کند و `data_only` مقدار محاسبه‌شده را برمی‌گرداند نه فرمول.
- **Alternatives**: `pandas.read_excel` (وابستگی سنگین و از دست رفتن مختصات سلول)، `xlrd` (پشتیبانی xlsx ندارد).

## D2. برخورد با خانه‌های خالی در حالت read-only

- **Decision**: بازسازی مختصات از جایگاه تاپل (`enumerate` + `get_column_letter`) وقتی سلول `EmptyCell` است.
- **Rationale**: در `read_only`، خانه‌های خالی شیئی بدون `column`/`coordinate` هستند؛ آزمون A12 این شکست را در عمل نشان داد (`AttributeError: 'EmptyCell' object has no attribute 'column'`).
- **Alternatives**: خاموش‌کردن `read_only` (مصرف حافظه بالا)؛ حذف خانه‌های خالی (نقض provenance).

## D3. طبقه‌بندی معنایی مقدار

- **Decision**: هشت وضعیت `numeric|zero|negative|text|empty|less_than|greater_than|parse_error` و حفظ متن خام.
- **Rationale**: قانون ۶ قانون اساسی: تبدیل `<`, `>`, متن، خالی و منفی به صفر ممنوع است.
- **Alternatives**: تبدیل همه به `float` و ثبت هشدار (نقض صریح قانون).

## D4. تشخیص بلوک سرستون تکراری

- **Decision**: `_HEADER_RE` روی الگوی `Element wavelength (unit)` و آستانهٔ «حداقل ۳ سلول سرستون در یک ردیف» برای شروع بلوک جدید.
- **Rationale**: فایل دستگاه می‌تواند چند بلوک سرستون داشته باشد (A02)؛ آستانه مانع فعال‌شدن نادرست روی یک سلول شبیه سرستون می‌شود.
- **Alternatives**: فرض یک بلوک ثابت در ردیف مشخص (شکننده در برابر تغییر قالب).

## D5. شناسایی فایل تکراری

- **Decision**: SHA-256 روی بایت‌های خام؛ `409 duplicate_file` بدون `confirm_duplicate`.
- **Rationale**: A12 و حفظ تغییرناپذیری؛ نام فایل قابل اعتماد نیست.
- **Alternatives**: مقایسهٔ نام+اندازه (قابل دور زدن).

## D6. اعتبارسنجی آپلود

- **Decision**: بررسی رشتهٔ جادویی، سقف ۲۵ مگابایت خام، ۲۰۰ مگابایت بازشده و نسبت فشرده‌سازی ۱۰۰.
- **Rationale**: جلوگیری از ZIP bomb و آپلود غیر XLSX، بدون وابستگی جدید.
- **Alternatives**: اعتماد به پسوند (ناامن)؛ اسکن آنتی‌ویروس (خارج از دامنه).

## D7. ذخیرهٔ فایل

- **Decision**: نام ذخیره‌سازی از هش ساخته می‌شود، زیر `MEDIA_ROOT` خصوصی و خارج از static.
- **Rationale**: جداسازی دادهٔ آزمایشگاه از دارایی عمومی (قانون ۱۰).
- **Alternatives**: نگهداری در دیتابیس (حجیم و کند).

## D8. جداسازی پارسر از Django

- **Decision**: بستهٔ `parser/` هیچ import از Django ندارد.
- **Rationale**: آزمون ساختاری بدون settings/راز ممکن می‌شود؛ همان مسیری که در این محیط قفل‌شده نجات‌بخش بود (۲۵ تست با `-p no:django`).
- **Alternatives**: تست فقط با دیتابیس واقعی (در محیط فعلی غیرممکن).

## D9. محیط اجرای آزمون در نبود راز

- **Decision**: افزودن `config/settings_offline.py` با SQLite در حافظه، فقط برای راستی‌آزمایی.
- **Rationale**: `backend.env` ناخواناست و `config/settings.py` فقط‌خواندنی؛ بدون این ماژول هیچ آزمون سطح Django اجرا نمی‌شد.
- **Alternatives**: تغییر `config/settings.py` (مسدود)؛ اجرای دستی آزمون (تکرارناپذیر).

## D10. نسخه و تغییرناپذیری پارس

- **Decision**: `parser_version` روی هر فایل ذخیره می‌شود.
- **Rationale**: بازتولید خروجی (A13) نیازمند دانستن نسخهٔ پارسر است.
- **Alternatives**: ثبت در لاگ (از دست‌رفتنی).
