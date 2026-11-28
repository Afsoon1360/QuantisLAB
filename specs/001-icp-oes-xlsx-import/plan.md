# Implementation Plan: ورود امن اکسل ICP-OES و پیش‌نمایش قابل ردیابی

**Branch**: `001-icp-oes-xlsx-import` (شاخه ساخته نشده) | **Date**: ۱ آذر ۱۴۰۵ | **Spec**: [spec.md](./spec.md)

**Input**: `specs/001-icp-oes-xlsx-import/spec.md`

**Design artifacts**: `research.md` (تصمیم‌های فنی و دلیل هر یک)، `data-model.md` (موجودیت‌ها و قیدها)، `contracts/imports-files-api.md` (قرارداد API)، `quickstart.md` (گام‌های راستی‌آزمایی). این فایل بر پایهٔ `.specify/templates/plan-template.md` تدوین شده است.

## Summary

پیاده‌سازی نخستین برش کاربردی QuantisLAB: پذیرش امن فایل XLSX دستگاه ICP-OES، ذخیرهٔ تغییرناپذیر فایل خام با هش SHA-256، پارس ساختاری ۹ شیت با نگهداشت کامل provenance و وضعیت معنایی هر مقدار، و پیش‌نمایش فقط‌خواندنی برای کارشناس — بدون هیچ ارزیابی QC، ضریب یا نتیجهٔ علمی.

## Technical Context

**Language/Version**: Python 3.13.17 (backend)، TypeScript 5.9 + React 19 (frontend)

**Primary Dependencies**: Django 5.2.19، Django REST Framework 3.17.2، openpyxl 3.1.5، psycopg 3.3.9، Ant Design 6، Vite 7

**Storage**: PostgreSQL 17 (فقط متادیتا و مقادیر پارس‌شده)؛ فایل خام در `C:\QuantisLAB_Runtime\private-files` خارج از مخزن و خارج از static

**Testing**: pytest 9.2 + pytest-django 4.14 (بک‌اند)، `tsc --noEmit` + `vite build` (فرانت‌اند)

**Target Platform**: Windows Server داخلی، تک‌سرور، مرورگر RTL فارسی، بدون اینترنت

**Project Type**: web application (backend/ + frontend/)

**Performance Goals**: پارس فایل نمونهٔ متعارف (۹ شیت، چند صد ردیف) در چند ثانیه؛ پاسخ پیش‌نمایش زیر ۲ ثانیه پس از پارس

**Constraints**: بدون AI/ابر، بدون Celery/Redis، بدون پردازش پس‌زمینه؛ آپلود محدود به `.xlsx`؛ هیچ مقدار غیرعددی تبدیل نشود؛ هیچ تصمیم علمی در این برش

**Scale/Scope**: چند کاربر هم‌زمان در شبکهٔ داخلی؛ در این برش ۱ app جدید (`imports`) و ۲ endpoint و ۱ صفحهٔ پیش‌نمایش

## Constitution Check

*GATE: باید پیش از پیاده‌سازی و پس از آن دوباره بررسی شود.*

| اصل قانون اساسی | وضعیت | توضیح |
|---|---|---|
| ۱. سند ۲.۱ تنها مرجع | PASS | دامنه مستقیماً از §6 و §17 گرفته شده است |
| ۲. جریان نخست = ورود اکسل تا خروجی | PASS | این برش آغاز همان جریان است |
| ۳. تغییرناپذیری فایل خام و provenance کامل | PASS (طرح) | FR-003/004/007 |
| ۴. بدون ضرب/حد پیش‌فرض علمی | PASS | FR-010 صریحاً ممنوع می‌کند |
| ۵. فقط نسخهٔ مصوب بر نتیجه اثر دارد | N/A در این برش | هنوز هیچ قاعده‌ای وجود ندارد |
| ۶. ممنوعیت extrapolation/انتخاب طول‌موج/coercion | PASS | FR-008, FR-010 |
| ۷. نسخه‌دار بودن تغییر بازبین | N/A در این برش | در برش ۸ |
| ۸. A01–A34 پیش از ادعای آمادگی | PASS (طرح) | A01, A02, A03, A07, A12, A23 در دامنه |
| ۹. استک مصوب | PASS | نسخه‌ها در ممیزی تأیید شدند |
| ۱۰. پیش‌فرض بسته، بدون راز/دادهٔ واقعی در Git | PASS (طرح) | FR-012، `.gitignore` موجود |
| ۱۱. Bootstrap فقط DEV | PASS | هیچ انتشار شبکه‌ای در دامنه نیست |
| ۱۲. specify→plan→tests→implement→check | PASS | تست‌ها پیش از پیاده‌سازی نوشته می‌شوند |

**Deviation پیش‌نیازی:** `manage.py check` و `pytest` در حال حاضر به‌دلیل عدم دسترسی به `backend.env` اجرا نمی‌شوند. تا رفع این مانع (پیش‌نیاز P2 در نقشه)، «سبز شدن تست‌ها» قابل اثبات نیست.

## Project Structure

### Documentation (this feature)

```text
specs/001-icp-oes-xlsx-import/
├── spec.md              # این برش (Draft)
├── plan.md              # این فایل (Draft)
└── tasks.md             # فهرست وظایف (Draft)
# research.md / data-model.md / contracts/ در نوبت بعد با /speckit.plan
```

### Source Code (repository root)

```text
backend/
├── apps/
│   └── imports/
│       ├── models.py                 # UploadedFile, InstrumentRun, RunReading, MeasuredValue, ParseIssue
│       ├── parser/
│       │   ├── sheets.py             # تشخیص ۹ شیت و وضعیت خالی/غایب
│       │   ├── header_map.py         # بخش‌بندی سرستون تکراری + عنصر/طول‌موج/واحد
│       │   └── readings.py           # تولید ردیف/مقدار با provenance و value_state
│       ├── services/
│       │   ├── storage.py            # مسیر خصوصی، هش، محدودیت حجم/نوع
│       │   └── state.py              # گذار وضعیت + رویداد
│       ├── api/
│       │   ├── upload.py             # POST /api/imports/files
│       │   └── preview.py            # GET  /api/imports/runs/{id}/preview
│       └── migrations/
├── config/                           # settings/urls (ویرایش حداقلی)
└── tests/
    ├── api/                          # test_upload_security.py, test_duplicate_hash.py
    ├── parser/                       # test_nine_sheets.py, test_repeated_headers.py,
    │                                 # test_value_states.py, test_empty_internal_standards.py
    └── fixtures/                     # fixture ساختگیِ برچسب‌دار (بدون دادهٔ واقعی)

frontend/
└── src/
    ├── pages/Import/                 # Upload + Preview (جدول RTL با اسکرول افقی)
    └── services/imports.ts
```

**Structure Decision**: ساختار موجود مخزن (backend/ + frontend/) حفظ می‌شود؛ تنها یک app جدید `imports` اضافه می‌شود، مطابق فهرست appهای پیشنهادی `backend/apps/README.md`. هیچ app دیگری در این برش ساخته نمی‌شود.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| (هیچ نقضی شناسایی نشد) | — | — |

## Risks

| ریسک | اثر | کاهش |
|---|---|---|
| فرض ساختار ثابت شیت (A1:CB58) | خطای پارس روی فایل واقعی | پیمایش مبتنی بر سرستون، آزمون با fixture متنوع |
| تفسیر ناخواستهٔ `QC Status` | ادعای علمی بی‌پایه | ذخیرهٔ متن خام + ممنوعیت صریح در FR-009 |
| تبدیل متن/`<`/منفی به عدد | ازدست‌رفتن معنای داده | `value_state` اجباری، تست A23 |
| فایل حجیم/ZIP bomb | DoS | سقف حجم و نسبت استخراج |
| عدم دسترسی به settings | عدم امکان اجرای تست | رفع پیش‌نیاز P2 پیش از پیاده‌سازی |
