# Feature Specification: سخت‌سازی پیاده‌سازی برش نخست

**Feature Branch**: `000-foundation-hardening`

**Created**: 2026-11-23

**Status**: Draft

**Input**: بازخورد مالک بر شکاف‌های واقعی پیاده‌سازی 001 (قید یکتایی دارای ستون NULL، شمارش نادرست پیش‌نمایش، نبود آزمون دسترسی، نبود ردیف حسابرسی)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - یکتایی provenance در PostgreSQL واقعی (Priority: P1)

در PostgreSQL، قید یکتایی شامل ستون `wavelength_nm` است که می‌تواند NULL باشد؛ دو ردیف با `wavelength_nm = NULL` از نظر PostgreSQL یکتا محسوب نمی‌شوند و یکتایی عملاً نقض می‌شود. باید قید به ستون‌های همیشه‌پر `(reading, source_sheet, source_cell)` منتقل شود.

**Why this priority**: یکتایی provenance پایهٔ ردیابی است؛ نقض آن یعنی دو مقدار برای یک سلول و دو مقدار متناقض در گزارش.

**Independent Test**: درج دو `MeasuredValue` با همان `(reading, source_sheet, source_cell)` و `wavelength_nm` یکی NULL → باید `IntegrityError` رخ دهد.

**Acceptance Scenarios**:

1. **Given** دو مقدار برای یک سلول با `wavelength_nm` یکی NULL و دیگری پر، **When** درج انجام می‌شود، **Then** درج دوم با نقض قید رد می‌شود.
2. **Given** دو مقدار برای دو سلول متفاوت، **When** درج انجام می‌شود، **Then** هر دو پذیرفته می‌شوند.

---

### User Story 2 - شمارش و صفحه‌بندی درست پیش‌نمایش (Priority: P1)

`value_state_counts` و `element_counts` باید روی کل فایل در دیتابیس محاسبه شوند، نه فقط ۵۰۰ قرائت اول؛ و `readings` باید با صفحه‌بندی واقعی برگردد، بدون واکشی کل داده در حافظه.

**Why this priority**: برای فایل واقعی با هزاران سلول، شمارش ناقص، کارشناس را به تصمیم غلط می‌رساند.

**Independent Test**: فایلی با ۶۰۰ قرائت؛ مجموع شمارش‌ها باید برابر کل مقادیر فایل باشد و صفحه اول فقط `page_size` ردیف برگرداند.

**Acceptance Scenarios**:

1. **Given** فایلی با ۶۰۰ قرائت و ۱۲۰۰ مقدار، **When** پیش‌نمایش با `page_size=100` درخواست می‌شود، **Then** `pagination.total_readings=600`، `len(readings)=100` و مجموع شمارش‌ها ۱۲۰۰ است.
2. **Given** همان فایل، **When** صفحهٔ دوم درخواست می‌شود، **Then** ردیف‌های صفحهٔ دوم بدون هم‌پوشانی با صفحهٔ اول برمی‌گردند.

---

### User Story 3 - دسترسی ناشناس بسته (Priority: P1)

هر دو endpoint آپلود و پیش‌نمایش باید برای کاربر ناشناس `401`/`403` برگردانند و هیچ ردیفی ایجاد نکنند.

**Why this priority**: قانون ۱۰ قانون اساسی (default deny) و دادهٔ آزمایشگاهی.

**Independent Test**: درخواست بدون احراز هویت به هر دو مسیر.

**Acceptance Scenarios**:

1. **Given** کاربر ناشناس، **When** `POST /api/imports/files`، **Then** پاسخ `401`/`403` و `UploadedFile.objects.count()==0`.
2. **Given** کاربر ناشناس، **When** `GET /api/imports/files/{id}/preview`، **Then** پاسخ `401`/`403` و هیچ رویداد حسابرسی ثبت نمی‌شود.

---

### User Story 4 - ردیف حسابرسی آپلود و مشاهده (Priority: P2)

هر آپلود و هر مشاهدهٔ پیش‌نمایش باید رویداد حسابرسی با کاربر، فایل و زمان ثبت کند.

**Why this priority**: پاسخ‌گویی؛ بدون آن نمی‌توان گفت چه کسی چه فایلی را دیده است.

**Independent Test**: یک آپلود + یک مشاهده → دو رویداد با اکشن‌های متفاوت و همان کاربر.

**Acceptance Scenarios**:

1. **Given** کاربر واردشده، **When** فایل را آپلود می‌کند، **Then** رویداد `file_uploaded` با `actor` و `file_sha256` ثبت می‌شود.
2. **Given** همان کاربر، **When** پیش‌نمایش را می‌بیند، **Then** رویداد `file_viewed` ثبت می‌شود و رویداد آپلود تغییر نمی‌کند.

---

### User Story 5 - اجرای واقعی روی PostgreSQL (Priority: P2)

مهاجرت و کل تست‌ها باید روی PostgreSQL واقعی اجرا شوند تا قیدها و رفتار NULL واقعاً سنجیده شوند.

**Why this priority**: SQLite برخی قیدها را متفاوت اعمال می‌کند؛ تضمین واقعی فقط روی همان موتور تولید است.

**Independent Test**: `manage.py migrate` و `pytest -q` با `config.settings` واقعی.

**Acceptance Scenarios**:

1. **Given** دسترسی به راز، **When** `manage.py migrate` اجرا می‌شود، **Then** مهاجرت‌ها بدون خطا اعمال می‌شوند.
2. **Given** نبود دسترسی به راز، **When** اجرا تلاش می‌شود، **Then** وضعیت `BLOCKED` با متن خطای دقیق گزارش می‌شود و «PASS» اعلام نمی‌شود.

### Edge Cases

- فایل با ۰ قرائت → `pagination.total_readings=0` و `total_pages=0`، بدون خطای تقسیم.
- `page` بزرگ‌تر از تعداد صفحات → پاسخ `404` یا صفحهٔ خالی با پیام روشن (نه خطای ۵۰۰).
- `page_size` بزرگ‌تر از سقف → محدود به سقف.
- حذف فایل: رویداد حسابرسی نباید با CASCADE از بین برود.
- درج هم‌زمان دو مقدار برای یک سلول → یکی رد می‌شود.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: سیستم MUST یکتایی مقدار را با قید `(reading, source_sheet, source_cell)` تضمین کند و هیچ ستون قابل NULL در قید نباشد.
- **FR-002**: مهاجرت این تغییر MUST با `makemigrations` تولید و روی PostgreSQL آزموده شود.
- **FR-003**: شمارش `value_state_counts` و `element_counts` MUST با `aggregate`/`annotate` روی کل فایل محاسبه شود.
- **FR-004**: `readings` MUST با صفحه‌بندی واقعی (`page`, `page_size`) و سقف مشخص برگردد.
- **FR-005**: سیستم MUST از واکشی کل قرائت‌ها/مقادیر در یک درخواست خودداری کند (`prefetch` کل داده حذف شود).
- **FR-006**: هر دو endpoint MUST برای کاربر ناشناس `401`/`403` برگردانند.
- **FR-007**: سیستم MUST برای هر آپلود و هر مشاهدهٔ پیش‌نمایش رویداد حسابرسی با کاربر، فایل، اکشن و زمان ثبت کند.
- **FR-008**: رویداد حسابرسی MUST فقط افزودنی باشد (بدون مسیر ویرایش/حذف) و با حذف فایل از بین نرود.
- **FR-009**: مهاجرت و کل تست‌ها MUST روی PostgreSQL واقعی اجرا شوند؛ در نبود دسترسی، وضعیت `BLOCKED` با مدرک گزارش شود.
- **FR-010**: اتصال app به `config/settings.py` و `config/urls.py` MUST انجام شود، مگر آنکه فایل‌ها قفل باشند؛ در آن صورت فقط وضعیت گزارش می‌شود.

### Key Entities

- **AuditEvent**: کاربر، اکشن (`file_uploaded`/`file_viewed`)، فایل، اثرانگشت فایل، جزئیات، زمان.
- **MeasuredValue (قید اصلاح‌شده)**: یکتایی روی `(reading, source_sheet, source_cell)`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: ۰ مسیر درج که بتواند دو مقدار برای یک سلول ثبت کند.
- **SC-002**: شمارش پیش‌نمایش برای فایل ۶۰۰ قرائتی برابر کل مقادیر فایل (۰ اختلاف).
- **SC-003**: ۱۰۰٪ درخواست‌های ناشناس رد و بدون رکورد.
- **SC-004**: ۱۰۰٪ آپلودها و مشاهده‌ها رویداد حسابرسی دارند.

## Assumptions

- فایل‌های `config/settings.py`, `config/urls.py` و `backend.env` همچنان برای حساب جاری قفل‌اند؛ تا بازشدن ACL، اجرای PostgreSQL فقط گزارش می‌شود.
- آزمون‌ها روی SQLite آفلاین اجرا می‌شوند، اما قید جدید روی ستون‌های غیرNULL است تا در هر دو موتور معتبر باشد.
- صفحه‌بندی با `page_size` پیش‌فرض ۱۰۰ و سقف ۵۰۰.
- هیچ دادهٔ واقعی آزمایشگاه در آزمون‌ها استفاده نمی‌شود.
