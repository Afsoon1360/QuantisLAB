# WORK_LOG — گزارش کار QuantisLAB

**آخرین به‌روزرسانی:** ۸ دی ۱۴۰۵ / ۲۹ دسامبر ۲۰۲۶
**محدودهٔ این گزارش:** مرحله صفر (ممیزی/برنامه‌ریزی) + برش S2/S3 (آپلود امن، پارسر ساختاری، مدل‌ها، API، migration)

> این فایل تجمعی است. هیچ نتیجهٔ آزمونی در آن ثبت نشده مگر با اجرای واقعی و خروجی قابل بازتولید.

---

## ۱. خلاصهٔ وضعیت

| بخش | وضعیت |
|---|---|
| اسناد مرحله صفر (ممیزی، تصمیم‌های علمی، نقشه، ماتریس A01–A34) | **انجام شد** |
| پیش‌نویس Spec Kit برش نخست (`specs/001-icp-oes-xlsx-import/`) | **انجام شد** (دستی) |
| پارسر ساختاری (۹ شیت، سرستون تکراری، provenance، `value_state`) | **PASS — ۲۵ تست** |
| سرویس آپلود امن (هش SHA-256، محدودیت حجم، ZIP bomb، مسیر خصوصی) | **PASS** |
| مدل‌ها، API، admin | **PASS — اجرای واقعی روی SQLite آفلاین** |
| migration اولیه | **تولید و بازبینی شد** (`0001_initial.py`) |
| `manage.py check` | **PASS** با تنظیمات آفلاین |
| آزمون A12 (آپلود تکراری، سطح API) | **PASS — ۵ تست** |
| اتصال واقعی app به `config/settings.py` و `config/urls.py` | **مسدود — فایل‌ها فقط‌خواندنی** |
| اجرا با PostgreSQL و `backend.env` واقعی | **مسدود — راز ناخوانا** |

هیچ ارزیابی QC، ضریب تصحیح، تبدیل واحد یا تفسیر `QC Status` در کد وجود ندارد.

---

## ۲. فایل‌های ایجادشده

### ۲.۱. اسناد (مرحله صفر)

| فایل | هدف |
|---|---|
| `docs/BOOTSTRAP_AUDIT_FA.md` | ممیزی غیرتخریبی محیط: PASS/FAIL/BLOCKED، ریسک‌ها، پیوست ACL |
| `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md` | ۱۶ پرسش باز با پیش‌فرض ایمن و اثر هر پاسخ |
| `docs/PHASE_1_ROADMAP_FA.md` | پیش‌نیازها و ۸ برش اجرایی با معیار اتمام |
| `docs/ACCEPTANCE_TRACEABILITY_FA.md` | ماتریس A01–A34 با وضعیت واقعی |
| `specs/001-icp-oes-xlsx-import/spec.md` | مشخصهٔ برش نخست (برچسب Draft) |
| `specs/001-icp-oes-xlsx-import/plan.md` | نقشهٔ پیاده‌سازی و Constitution Check |
| `specs/001-icp-oes-xlsx-import/tasks.md` | وظایف کوچک با نگاشت به آزمون‌های پذیرش |

### ۲.۲. کد بک‌اند (`backend/`)

| فایل | هدف |
|---|---|
| `apps/__init__.py`, `apps/imports/__init__.py` | بسته‌بندی |
| `apps/imports/apps.py` | `ImportsConfig` |
| `apps/imports/models.py` | `UploadedFile`, `RunReading`, `MeasuredValue`, `ParseIssue` |
| `apps/imports/admin.py` | ثبت مدل‌ها |
| `apps/imports/migrations/0001_initial.py` | **migration واقعی تولیدشده توسط Django 5.2.19** |
| `apps/imports/parser/{constants,values,headers,sheets,readings}.py` | پارسر بدون وابستگی Django |
| `apps/imports/services/{storage,persist}.py` | اعتبارسنجی/ذخیرهٔ خصوصی و ذخیرهٔ اتمیک |
| `apps/imports/api/{urls,views}.py` | آپلود با تشخیص تکرار + پیش‌نمایش ساختاری |
| `config/settings_offline.py` | **جدید:** تنظیمات راستی‌آزمایی آفلاین (SQLite در حافظه، بدون راز) |
| `config/urls_offline.py` | **جدید:** URLconf مورد انتظار برای اجرای API در حالت آفلاین |
| `conftest.py` | افزودن ریشهٔ backend به `sys.path` |

### ۲.۳. تست‌ها (`backend/tests/`)

| فایل | آزمون | نتیجه |
|---|---|---|
| `fixtures/synthetic_workbook.py` | سازندهٔ فایل ساختگی برچسب‌دار | — |
| `parser/test_nine_sheets.py` | A01 | PASS |
| `parser/test_repeated_headers.py` | A02 | PASS |
| `parser/test_reference_material_repeats.py` | A03 | PASS |
| `parser/test_empty_internal_standards.py` | A07 (سطح پارسر) | PASS |
| `parser/test_value_states.py` | A23 | PASS |
| `services/test_upload_validation.py` | اعتبارسنجی آپلود | PASS |
| `api/test_duplicate_hash.py` | A12 | **PASS (۵ تست)** |

---

## ۳. فایل‌های ویرایش‌شده

| فایل | تغییر | دلیل |
|---|---|---|
| `backend/apps/imports/api/views.py` | `upload.filename` → `upload.name` | باگ واقعی: `InMemoryUploadedFile` صفت `filename` ندارد؛ آپلود با خطای ۵۰۰ شکست می‌خورد. با تست A12 کشف شد. |
| `backend/apps/imports/parser/sheets.py` | افزودن `_row_cells()` و مقاوم‌سازی `rows_from_worksheet` | باگ واقعی: در حالت `read_only`، خانه‌های خالی `EmptyCell` هستند و `column`/`coordinate` ندارند؛ پارس فایل واقعی با `AttributeError` شکست می‌خورد. ستون از جایگاه تاپل و مختصات از حرف ستون بازسازی می‌شود تا provenance حفظ شود. |
| `docs/ACCEPTANCE_TRACEABILITY_FA.md` | A12 → PASS، افزودن یادداشت محیط اجرا | ثبت نتیجهٔ واقعی |
| `docs/BOOTSTRAP_AUDIT_FA.md` | افزودن بخش ۸.۱ (ACL) | یافتهٔ محیطی |

**فایل‌های bootstrap موجود ویرایش نشدند.** دو ویرایش اتصال هنوز انجام نشده (فایل‌ها فقط‌خواندنی):
1. `config/settings.py` → `'apps.imports'` در `INSTALLED_APPS`
2. `config/urls.py` → `from django.urls import include, path` + `path("api/imports/", include("apps.imports.api.urls"))`

تا زمانی که این دو خط اعمال نشود، API در سرور واقعی سرو نمی‌شود؛ پوشش فعلی از طریق `config/urls_offline.py` است.

---

## ۴. نتیجهٔ آزمون‌ها (اجراهای واقعی)

| فرمان | نتیجه |
|---|---|
| `pytest tests -q --ds=config.settings_offline` | **۳۰ passed** in 1.14s |
| `pytest tests/api --ds=config.settings_offline -q` | **۵ passed** in 0.90s |
| `pytest tests/parser tests/services -p no:django -q` | **۲۵ passed** in 0.48s |
| `manage.py check --settings=config.settings_offline` | **System check identified no issues (0 silenced)** |
| `manage.py makemigrations imports --settings=config.settings_offline` | **`0001_initial.py` created** (۴ مدل، ۲ ایندکس، ۲ قید یگانگی) |
| `ruff check --select E4,E7,E9,F,B apps/imports tests config/settings_offline.py config/urls_offline.py` | **All checks passed** |
| `compileall -q apps/imports tests config/settings_offline.py config/urls_offline.py` | **موفق** (exit 0) |
| `tsc --noEmit` (frontend) | **PASS** (exit 0) |
| `npm run build` (frontend) | **FAIL (محیط)** — `EPERM frontend\dist\assets` |
| `npx vite build --outDir .audit-build` | **PASS** (`✓ built`) — پوشهٔ موقت حذف شد |

**اجرا نشد:** هیچ اجرایی روی PostgreSQL و `backend.env` واقعی؛ بنابراین مهاجرت روی دیتابیس واقعی اعمال نشده است.

---

## ۵. آزمون‌های پذیرش

| آزمون | وضعیت |
|---|---|
| A01 | **PASS** — پارسر + مسیر آپلود API |
| A02 | **PASS** — پارسر |
| A03 | **PASS** — پارسر |
| A07 | **PASS** (سطح پارسر؛ بخش موتور در S7) |
| A12 | **PASS** — ۵ تست API |
| A23 | **PASS** — پارسر |
| بقیه (A04–A06, A08–A11, A13–A22, A24–A34) | PLANNED / NOT RUN |

---

## ۶. مسدودکننده‌ها

1. **ACL فایل‌ها:** فایل‌های اصلی مخزن برای `afsoon` فقط `Users:(RX)` دارند؛ نشست با توکن فیلترشده اجرا می‌شود و ارتقای UAC تأیید نشد. `settings.py`/`urls.py` قابل نوشتن نیستند.
2. **راز محیط:** `C:\QuantisLAB_Runtime\secrets\backend.env` ناخوانا است (نه خوانده و نه چاپ شد).
3. **`frontend/dist`:** خطای `EPERM`، همان ریشهٔ ACL.

## ۷. گام بعدی

1. در پنجرهٔ **Administrator**:
   ```powershell
   icacls "C:\QuantisLAB" /grant "afsoon:(OI)(CI)M"
   icacls "C:\QuantisLAB_Runtime\secrets" /grant "afsoon:(OI)(CI)R"
   ```
2. اعمال دو خط اتصال (بخش ۳) و سپس حذف `config/urls_offline.py` و تنظیم `pytest.ini` روی settings واقعی.
3. `manage.py migrate` روی PostgreSQL و `pytest -q` کامل با settings واقعی.
4. به‌روزرسانی همین فایل و ماتریس پذیرش با خروجی واقعی.

---

## ۸. انتشار در مخزن گیت

| مورد | مقدار |
|---|---|
| مخزن | `https://github.com/Afsoon1360/QuantisLAB.git` |
| شاخه | `master` |
| کامیت اولیه | `2f5dce7` — ۱۳۱ فایل |
| وضعیت remote | `refs/heads/master` = همان کامیت؛ درخت کاری پاک |
| حجم `.git` | ۶۳۲ کیلوبایت |

**آپلود نشد (طبق `.gitignore` و `.freebuffignore`):** `backend/.venv/`، `frontend/node_modules/`، `frontend/dist/`، `__pycache__/`، `*.pyc`، `.pytest_cache/`، `.ruff_cache/`، `.env`/`.env.*`، `**/secrets/`، `**/private-files/`، `**/raw-data/`، همهٔ `*.xlsx`/`*.xls`/`*.xlsm` و `*.log`.

**نکتهٔ محیطی:** فایل `.git/config` نیز (مثل بقیهٔ فایل‌های bootstrap) برای حساب جاری فقط‌خواندنی است؛ بنابراین `git remote add`، تنظیم `user.name/user.email` و helper اعتبارنامه در آن ذخیره نشدند و هر فرمان گیت با `-c remote.origin.url=... -c user.name=... -c user.email=...` اجرا می‌شود. بعد از بازشدن ACL، یک‌بار `git remote add origin <url>` و `git config user.name/user.email` را اجرا کنید تا تنظیمات پایدار شوند.

**هویت کامیت:** `Afsoon1360 <Afsoon1360@users.noreply.github.com>` (چون هیچ `gitconfig` سراسری روی این دستگاه وجود نداشت). اگر هویت دیگری می‌خواهید، `git commit --amend --reset-author` را با ایمیل خودتان اجرا کنید.

ورود به GitHub با Git Credential Manager انجام شد و اعتبارنامه در آن ذخیره شده است.

---

## ۹. مجموعهٔ پلن Spec Kit (۲۳ نوامبر ۲۰۲۶)

پس از بازخورد مالک («باید بر اساس `docs/FREEBUFF_FIRST_PROMPT_FA.md` تمامی پلن‌ها ساخته شوند»)، مجموعهٔ کامل ویژگی‌ها با اسکریپت رسمی `.specify/scripts/powershell/create-new-feature.ps1` ساخته شد و برای هر ویژگی `spec.md`, `plan.md`, `tasks.md`, `checklists/requirements.md` نوشته شد.

| # | ویژگی | آزمون |
|---|---|---|
| 001 | `icp-oes-xlsx-import` (تکمیل‌شده با research/data-model/contracts/quickstart) | A01,A02,A03,A07,A12,A23 |
| 002 | `run-identity-mapping` | A11 |
| 003 | `structural-preview-ui` | A01/A23 (UX) |
| 004 | `qc-and-rule-versioning` | A04,A06,A09,A24,A26,A32,A34 |
| 005 | `decimal-correction-engine` | A05,A08,A10,A13,A27–A31,A33 |
| 006 | `report-export` | A14,A19,A25,A31 |
| 007 | `sample-reception-numbering` | A15–A18,A21 |
| 008 | `offline-ops-restore` | A20,A22 |

فهرست و نگاشت کامل در `specs/FEATURE_INDEX.md`.

**تفاوت با روش دستی قبلی:** اکنون هر واحد کار یک داستان کاربر اولویت‌دار، FRهای آزمون‌پذیر، SCهای قابل اندازه‌گیری، برنامهٔ فنی، ریسک‌ها و وظایف شماره‌دار با مسیر فایل دارد. تنها ویژگی 001 کد دارد.

**محدودیت:** فایل‌های `specs/README.md` و `.gitignore` برای این حساب فقط‌خواندنی‌اند، بنابراین فهرست در `specs/FEATURE_INDEX.md` نگه داشته می‌شود.

---

## ۱۰. سخت‌سازی پایه و ویژگی نقش‌ها (۲۸ نوامبر ۲۰۲۶)

### کد تغییرکرده

| فایل | تغییر |
|---|---|
| `backend/apps/imports/models.py` | قید یکتایی به `(reading, source_sheet, source_cell)`؛ مدل جدید `AuditEvent` |
| `backend/apps/imports/migrations/0002_auditevent_and_more.py` | **جدید** (تولیدشده): ساخت `AuditEvent` + `RemoveConstraint`/`AddConstraint` |
| `backend/apps/imports/api/views.py` | شمارش با `COUNT` روی کل فایل، صفحه‌بندی `page`/`page_size`، حذف `prefetch` کل فایل، ثبت حسابرسی در آپلود و مشاهده |
| `backend/apps/imports/services/audit.py` | **جدید**: `record_audit(...)` فقط‌افزودنی |
| `backend/apps/imports/admin.py` | `AuditEventAdmin` فقط‌خواندنی |
| `backend/tests/imports/` | **جدید**: `test_measured_value_constraint.py` (۳)، `test_preview_pagination.py` (۴)، `test_endpoints_require_auth.py` (۲)، `test_audit_events.py` (۴) |

### اسناد تغییرکرده

`specs/000-foundation-hardening/` (spec, plan, tasks, checklists)، `specs/009-accounts-and-roles/` (spec, plan, tasks, checklists)، `specs/004-qc-and-rule-versioning/{spec,tasks}.md` (FR-011..014 و T030–T042)، `specs/007-sample-reception-numbering/{spec,plan,tasks}.md` (انتقال نقش‌ها به ۰۰۹)، `specs/FEATURE_INDEX.md`، `specs/001-icp-oes-xlsx-import/contracts/imports-files-api.md` (صفحه‌بندی و قید).

### نتیجهٔ آزمون‌ها

```
pytest tests -q --ds=config.settings_offline  →  43 passed in 1.73s
ruff check --select E4,E7,E9,F,B apps/imports tests  →  All checks passed
manage.py check --settings=config.settings_offline  →  no issues
manage.py check (config.settings واقعی)  →  PermissionError: backend.env  →  BLOCKED
```

هیچ commit/push در این نوبت انجام نشد (درخواست مالک).

**پوشهٔ `.obsidian/`:** این پوشه (وضعیت ویرایشگر Obsidian، شامل `workspace.json`) فقط تنظیمات محلی است و نباید منتشر شود. در کامیت `90ed9ce` به‌اشتباه همراه شد و سپس با `git rm -r --cached .obsidian` از مخزن خارج شد (فایل‌ها روی دیسک باقی می‌مانند). چون `.gitignore` هم برای این حساب فقط‌خواندنی است، الگوی `.obsidian/` هنوز به آن اضافه نشده؛ پس از بازشدن ACL یک خط `.obsidian/` زیر بخش «OS/editor» اضافه کنید.

---

## ۱۱. اجرای کامل پلن ۰۰۱ و بازشدن ACL (۱ دسامبر ۲۰۲۶)

### وضعیت پیش‌نیازها

| پیش‌نیاز | وضعیت | شاهد |
|---|---|---|
| P1 commit اولیه | انجام‌شده | `bd8ed86` |
| P2 دسترسی settings/رازها | **رفع شد** | `config/settings.py` و `config/urls.py` نوشتنی؛ `backend.env` خواندنی؛ `manage.py check` و `migrate` با `config.settings` |
| P3 `EPERM` روی `frontend/dist` | **رفع شد** | `npm run build` موفق |
| P4 محدودکردن PostgreSQL به loopback | **باز** | `netstat`: `0.0.0.0:5432` — نیازمند تأیید مدیر سرور |

### اتصال واقعی app

- `backend/config/settings.py`: افزودن `'apps.imports'` به `INSTALLED_APPS`.
- `backend/config/urls.py`: `path('api/imports/', include('apps.imports.api.urls'))`.
- مهاجرت‌ها روی PostgreSQL توسعه اعمال شد: `0001_initial`، `0002_auditevent_and_more`، `0003_alter_auditevent_action`.
- دیتابیس تست: نقش برنامه `CREATEDB` ندارد، بنابراین `test_quantislab` یک‌بار با نقش ادمین ساخته شد و `pytest.ini` با `addopts = --reuse-db` تنظیم شد.

### کد تغییرکرده یا اضافه‌شده

| فایل | تغییر |
|---|---|
| `backend/apps/imports/api/upload.py` | **جدید**: endpoint آپلود؛ رد حجم اعلام‌شده پیش از خواندن بدنه؛ ثبت گذار وضعیت |
| `backend/apps/imports/api/preview.py` | **جدید**: endpoint پیش‌نمایش (منتقل از `views.py`) |
| `backend/apps/imports/api/views.py` | **حذف شد** (به دو ماژول بالا تفکیک شد) |
| `backend/apps/imports/services/state.py` | **جدید**: `record_status_change(...)` فقط‌افزودنی برای FR-011 |
| `backend/apps/imports/services/storage.py` | `check_declared_size(...)` برای رد زودهنگام حجم |
| `backend/apps/imports/models.py` | `AuditEvent.Action.STATUS_CHANGED` |
| `backend/apps/imports/migrations/0003_alter_auditevent_action.py` | **جدید** (تولیدشده) |
| `backend/apps/imports/parser/headers.py` → `header_map.py` | تغییر نام مطابق T024؛ `readings.py` هم به‌روز شد |
| `backend/tests/api/test_upload_security.py` | **جدید** (۷ تست) |
| `backend/tests/api/test_upload_permissions.py` | **جدید** (۴ تست) |
| `backend/tests/api/test_preview_payload.py` | **جدید** (۵ تست) |
| `backend/pytest.ini` | `addopts = --reuse-db` + توضیح دیتابیس تست |
| `frontend/src/services/imports.ts` | **جدید**: کلاینت تایپ‌دار + CSRF |
| `frontend/src/pages/Import/ImportPage.tsx` | **جدید**: بارگذاری، خلاصهٔ ساختاری، جدول RTL با اسکرول افقی |
| `frontend/src/App.tsx` | نمایش صفحهٔ Import به‌جای اسکلت |

### اسناد به‌روزشده

`specs/001-icp-oes-xlsx-import/tasks.md` (۳۵ تیک + T001 باز)، `specs/001-icp-oes-xlsx-import/contracts/imports-files-api.md` (اتصال واقعی، کد خطای `file_too_large`، رویداد `status_changed`)، `docs/ACCEPTANCE_TRACEABILITY_FA.md` (A01/A12/A23 با شواهد واقعی)، `specs/FEATURE_INDEX.md`.

### نتیجهٔ آزمون‌ها (اجرای واقعی)

```text
cd backend && .venv/Scripts/python.exe -m pytest tests -q      →  60 passed in 6.97s   (PostgreSQL واقعی)
.venv/Scripts/python.exe manage.py check                        →  no issues
.venv/Scripts/python.exe -m ruff check --select E4,E7,E9,F,B apps/imports tests  →  All checks passed
cd frontend && npm run build (tsc --noEmit + vite build)        →  ✓ built in 6.75s
```

### بازبینی امنیتی (T035)

| مورد | وضعیت |
|---|---|
| نوع واقعی محتوا مستقل از پسوند + ZIP/نسبت فشرده‌سازی | PASS — `validate_xlsx_bytes` و تست‌های امنیتی |
| حجم: رد پیش از خواندن بدنه | اصلاح شد — `check_declared_size(upload.size)` |
| ذخیره خارج از مسیر استاتیک | PASS — `MEDIA_ROOT` = `C:\QuantisLAB_Runtime\private-files`، هیچ route استاتیکی برای آن نیست |
| خطا بدون افشای مسیر/ردپا | PASS — تست `test_error_messages_do_not_leak_server_paths` |
| پیش‌فرض بسته (بدون ورود ۴۰۱/۴۰۳) | PASS — `IsAuthenticated` سراسری + تست |
| حسابرسی آپلود/مشاهده/گذار وضعیت | PASS — `AuditEvent` فقط‌افزودنی، ادمین فقط‌خواندنی |
| **ریسک باقی‌مانده P2**: دو آپلود هم‌زمان با بایت یکسان می‌توانند دو رکورد بسازند | ثبت‌شده؛ رفع کامل با قید دیتابیس در ۰۰۲/۰۰۴ بررسی شود |
| **ریسک باقی‌مانده P2**: هر کاربر واردشده می‌تواند پیش‌نمایش هر فایل را ببیند | نقش‌ها و دامنهٔ دسترسی در ویژگی ۰۰۹ تعیین می‌شود |

### بازبینی نهایی (T036)

- هیچ فیلد نتیجه/QC/ضریب در پاسخ‌ها نیست و تست `test_preview_payload` کلیدهای ممنوع را در کل JSON بررسی می‌کند.
- مقادیر غیرعددی هرگز عدد ساختگی نمی‌گیرند (`value_state` اجباری)؛ مقادیر مرزی `<`/`>` مقدار مرز را با همان وضعیت نگه می‌دارند.
- مهاجرت `0003` فقط `choices` فیلد `action` را تغییر می‌دهد (بدون تغییر داده) و برگشت‌پذیر است.
- **تصمیم باز برای مسئول فنی:** ساختار واقعی ۹ شیت و معنا/کدهای `QC Status` تا دریافت فایل مجاز و مستند سازنده نامعلوم است؛ هیچ تفسیری در کد انجام نشده است.
- صفحهٔ فرانت‌اند فقط با `build` بررسی شد و با مرورگر بازبینی نشده است.

هیچ commit/push در این نوبت انجام نشد (بدون اجازهٔ صریح مالک).

---

## ۱۲. اجرای کامل پلن ۰۰۲ — نگاشت شناسهٔ خام (۱ دسامبر ۲۰۲۶)

### مدل‌ها و مهاجرت

| مورد | توضیح |
|---|---|
| `Sample` | حداقلی: `code` یکتا + `project_code`؛ پذیرش کامل در ۰۰۷ |
| `SampleIdMapping` | `(source_file, raw_text)` یکتا، وضعیت `draft`/`approved`، تأییدکننده/زمان/علت |
| `MappingEvent` | فقط‌افزودنی؛ `save()` روی ردیف موجود و `delete()` خطا می‌دهند |
| `UploadedFile` | `READY_FOR_QC` به وضعیت‌ها؛ `sha256`/`storage_path` تغییرناپذیر شدند |
| `RunReading.kind` | نُه نوع؛ پیش‌فرض `unknown` |
| مهاجرت | `0004_sample_alter_runreading_kind_and_more` (تولیدشده و اعمال‌شده) |

### کد جدید

- `backend/apps/imports/services/id_mapping.py`: `identifiers_for_file`, `get_or_create_mapping`, `approve_mapping`, `conflicts_for_file`, `unmapped_identifiers`, `is_ready_for_qc`, `refresh_file_status` — بدون هیچ منطق شباهت متنی.
- `backend/apps/imports/services/row_kind.py`: `set_row_kind` با اعتبارسنجی نوع و ثبت رویداد.
- `backend/apps/imports/api/mapping.py`: چهار endpoint شناسه/نگاشت/تأیید/نوع.
- `backend/apps/imports/services/persist.py`: فایل با شناسهٔ خام مستقیماً `NEEDS_MAPPING` می‌شود.
- `backend/apps/imports/parser/readings.py`: `ParseIssue(row_kind_unknown, info)` برای هر شیت.
- ادمین: `Sample` قابل ثبت؛ `SampleIdMapping` و `MappingEvent` فقط‌خواندنی (تغییر فقط از سرویس تا رویداد ثبت شود).

### تست‌های جدید (۲۳ تست)

`backend/tests/imports/test_id_mapping.py` (۶)، `test_status_gate.py` (۴)، `test_unknown_kind_default.py` (۶)، `test_mapping_events.py` (۴)، `test_mapping_conflict.py` (۳) و helper `tests/fixtures/raw_identifiers.py`.

### نتیجهٔ اجرا

```text
manage.py migrate                                              → 0004 applied
pytest tests -q                                                → 83 passed in 12.18s  (PostgreSQL)
ruff --select E4,E7,E9,F,B apps/imports tests                  → All checks passed
```

### بازبینی

- هیچ مسیر تطبیق خودکار/فازی شناسه وجود ندارد (جست‌وجوی `difflib|fuzz|similarity|levenshtein` خالی است) و تست `test_raw_text_is_compared_exactly_and_never_fuzzily` تطبیق حساس به حروف را تأیید می‌کند.
- تغییر نگاشت تأییدشده آن را به `draft` برمی‌گرداند و فایل را دوباره به `NEEDS_MAPPING` می‌برد؛ رویداد قبلی حفظ می‌شود.
- **تصمیم باز برای مسئول فنی:** معنای ستون‌های نوع ردیف در فایل واقعی دستگاه تا دریافت فایل مجاز نامعلوم است؛ هیچ حدسی زده نشده و همه‌چیز `unknown` می‌ماند تا تصمیم ثبت‌شده.
- رابط کاربری این پلن (طبق plan) در برش ۰۰۳ می‌آید؛ در این نوبت فقط API ساخته شد.

## ۱۳. اجرای کامل پلن ۰۰۳ — پیش‌نمایش ساختاری RTL (۱ دسامبر ۲۰۲۶)

### بک‌اند

| مورد | توضیح |
|---|---|
| `UploadedFile.sheet_summary` | گزارش ۹ شیت (نام، حاضر/غایب، خالی/دارای داده، شمارش ردیف) در زمان پارس ذخیره می‌شود؛ مهاجرت `0005_uploadedfile_sheet_summary` |
| `services/persist.py` | نوشتن `sheet_summary` در همان تراکنش پارس |
| `api/preview.py` | کلید `sheets` به پاسخ پیش‌نمایش اضافه شد (`value_state_counts` و `issues` از قبل موجود بودند) |
| `api/files.py` | `file_list_payload()` (فهرست ۲۰۰ فایل آخر با شمارش) و `ImportFileStatusHistoryView` (زنجیرهٔ وضعیت از `AuditEvent`) |
| `api/upload.py` | `GET /api/imports/files` روی همان URL آپلود (تفکیک بر اساس متد) |
| `api/urls.py` | مسیر `files/<int:pk>/status-history` |

یادآوری: هیچ فیلد نتیجه/QC/ضریب در هیچ‌یک از پاسخ‌ها نیست و هر دو endpoint با `IsAuthenticated` محافظت می‌شوند.

### فرانت‌اند (React 19 + Ant Design 6 RTL)

- `src/api/imports.ts`: کلاینت تایپ‌شدهٔ API (آپلود، فهرست، پیش‌نمایش، تاریخچهٔ وضعیت، شناسه‌ها) با پیام خطای فارسی و بدون دادهٔ نمونه؛ `src/services/` و `src/pages/Import/` حذف شدند.
- `src/components/RawDataBadge.tsx`: منبع واحد متن «مقدار خام، بدون اعتبار علمی؛ هیچ ارزیابی QC اعمال نشده است.» در دو حالت `Alert` و `Tag`.
- `src/pages/imports/`: `ImportFileList` (آپلود + فهرست), `ImportPreview` (صفحهٔ اصلی), `SheetStatusCards` (۹ شیت), `ValueStateSummary` (توزیع هشت‌وضعیتی + عناصر), `ParseIssuesTable` (شیت/سلول/شدت), `FileStatusTimeline` (کاربر/زمان/علت), `ValuesTable` (اسکرول دو محور، سرستون چسبان، صفحه‌بندی کلاینتی) و `src/utils/format.ts` (اعداد و تاریخ فارسی).
- `src/App.tsx`: مسیرهای `/imports` و `/imports/:id` با `react-router-dom`.
- `main.tsx` از قبل `ConfigProvider direction="rtl"` و `fa_IR` داشت؛ `style.css` فونت محلی و `unicode-bidi: isolate` برای شناسه‌های لاتین را تثبیت می‌کند. هیچ منبع خارجی/CDN اضافه نشد.

### نتیجهٔ اجرا

```text
manage.py migrate                                            → 0005 applied
pytest tests -q                                              → 88 passed in 12.56s  (PostgreSQL)
ruff check --select E4,E7,E9,F,B apps tests                   → All checks passed
manage.py check                                               → no issues
cd frontend && npm run build (tsc --noEmit + vite build)      → built in 7.42s
```

### بازبینی چشمی (fixture ساختگی، مرورگر واقعی)

- `http://127.0.0.1:5173/imports`: فهرست فایل با وضعیت، شمارش‌ها، تعداد شیت‌های غایب؛ آپلود بدون خطای کنسول.
- `http://127.0.0.1:5173/imports/1`: ۹ کارت شیت، توزیع ۳۶ مقدار (شامل `<0.01`، `>20`، `n.a.`، خانهٔ خالی و `-0.5` با وضعیت خودشان و متن خام)، ۳ نکتهٔ ساختاری، زنجیرهٔ دو گذار وضعیت، سه شناسهٔ نگاشت‌نشده و جدول مقادیر.
- هیچ دکمهٔ «تأیید نتیجه»/«انتشار نتیجه» در DOM نیست (SC-003)؛ فقط «فهرست فایل‌ها»، «تازه‌سازی»، «کپی» و صفحه‌بندی.
- خطای کنسول بعد از رفع ناسازگاری `unmapped` (رشته در برابر شیء): هیچ.

### تصمیم‌های باز

- معنای ستون نوع ردیف دستگاه (از ۰۰۲) هنوز تصمیم ثبت‌شدهٔ مسئول فنی ندارد؛ این صفحه فقط `unknown` را نشان می‌دهد.
- صفحه‌بندی هنوز سمت API است (۵۰۰ ردیف در هر درخواست) به‌همراه صفحه‌بندی کلاینتی جدول؛ بارگذاری تدریجی نامحدود در برش ۰۰۶/۰۰۸ اگر لازم شد.

## ۱۴. اجرای کامل پلن ۰۰۹ — حساب‌ها، نقش‌ها و مجوزها (۲ دسامبر ۲۰۲۶)

**دامنه**: سه نقش ثابت `operator` / `technical_manager` / `admin`، مجوز پیش‌فرض بسته، اصل چشم دوم با override ادمین، و رهگیری تغییر نقش‌ها — پیش‌نیاز پلن ۰۰۴.

### بک‌اند

- `backend/apps/accounts/roles.py`: منبع واحد نقش‌ها و ماتریس مجوز (`ROLE_CAPABILITIES`)؛ `ensure_roles_exist`, `roles_for_user`, `has_role`, `has_capability`, `is_admin`. گروه‌های ناشناخته هیچ دسترسی نمی‌دهند.
- `backend/apps/accounts/models.py`: `RoleAssignmentEvent` (هدف، نقش، `granted`/`revoked`، عامل، زمان، دلیل) و `SecurityEvent` (رد دسترسی، `second_eye_override`، گاردها) — هر دو فقط‌افزودنی با snapshot نام کاربری تا حذف حساب، رد را پاک نکند.
- `backend/apps/accounts/services.py`: `assert_second_eye`, `override_second_eye` (فقط ادمین + دلیل اجباری)، `assign_role`/`revoke_role`/`set_role` با گارد `last_admin_guard` و `self_role_change`، `record_security_event`.
- `backend/apps/accounts/permissions.py`: `IsOperator`, `IsTechnicalManager`, `IsAdmin`, `CanApproveVersion`, `CanManageAccounts`, `CanUseImports` (خواندن = `import.view`، نوشتن = `import.upload`)؛ هر رد توسط کاربر شناخته‌شده یک `SecurityEvent` می‌سازد.
- `backend/apps/accounts/api/`: `GET /api/accounts/me`، `GET /api/accounts/users` (فقط ادمین)، `POST /api/accounts/users/{id}/roles`.
- مهاجرت‌ها: `accounts.0001_initial` و `accounts.0002_seed_roles` (سه گروه ثابت). `config/urls.py` و `config/urls_offline.py` مسیر `api/accounts/` را دارند.
- **تغییر رفتار آگاهانه**: `apps/imports/api/{upload,preview,files,mapping}.py` از `IsAuthenticated` به `CanUseImports` منتقل شدند؛ ۱۲ فایل تست موجود با کاربر نقش‌دار (`tests/accounts/helpers.make_user`) بازنویسی شدند، چون «احراز هویت» دیگر به‌تنهایی مجوز نیست.

### آزمون‌ها (`backend/tests/accounts/`, ۴۰ تست)

`test_roles_default_deny`, `test_capability_matrix`, `test_second_eye`, `test_second_eye_override`, `test_role_assignment`, `test_last_admin_guard`, `test_user_list_visibility`, `test_inactive_user_denied`.

### نتیجهٔ اجرا

```text
manage.py migrate accounts                                     → 0001_initial، 0002_seed_roles applied
pytest tests -q                                                → 128 passed in 22.28s  (PostgreSQL)
pytest tests/accounts -q --ds=config.settings_offline          → 40 passed in 0.82s
ruff check --select E4,E7,E9,F,B apps tests                    → All checks passed
manage.py check                                                → no issues
```

### تصمیم‌های ثبت‌شده

1. `technical_manager` علاوه بر مجوز علمی، `import.upload` هم دارد تا تأیید نگاشت شناسه (۰۰۲) برای نقش علمی مسدود نشود؛ در ماتریس مجوز صریح ثبت شد.
2. تغییر نقش خود برای همه (از جمله ادمین) ممنوع است؛ هم FR-007 (سلب نقش مدیر از خود) و هم سناریوی لبهٔ `technical_manager` را پوشش می‌دهد.
3. درخواست ناشناس در `SecurityEvent` ثبت نمی‌شود (هویتی برای ثبت وجود ندارد و نوشتن بی‌کران ناشناس ریسک است)؛ هر تلاش کاربر شناخته‌شده ثبت می‌شود.
4. `SecurityEvent` فقط متد/مسیر، شناسه‌های نقش و نقش‌های درخواست‌کننده را نگه می‌دارد؛ هیچ محتوا، نام شخص یا دادهٔ فایل ثبت نمی‌شود.

### تصمیم باز

- رابط کاربری مدیریت نقش‌ها (فرانت‌اند) در تسک‌های ۰۰۹ وجود ندارد؛ ادمین فعلاً از Django admin یا همان API استفاده می‌کند. اگر مالک بخواهد، صفحهٔ «کاربران و نقش‌ها» در برش بعدی افزوده می‌شود.

## ۱۵. اجرای کامل پلن ۰۰۴ — نسخه‌دارسازی روش/QC/تصحیح و گردش تأیید (۲ دسامبر ۲۰۲۶)

**دامنه**: تبدیل قواعد علمی به موجودیت‌های نسخه‌دار `draft → approved → retired` با تأیید مسئول فنی و اصل چشم دوم؛ پیش‌نیاز موتور Decimal در ۰۰۵.

### بک‌اند (`backend/apps/rules/`)

- `models.py`: `MethodVersion`, `MethodWavelength`, `QcRuleVersion`, `CorrectionRuleVersion`, `RuleApprovalEvent` (فقط‌افزودنی), `ReferenceMaterial`, `ReferenceValue`, `VersionPin`. هر نسخه `created_by`/`approved_by` جدا، `is_hypothetical` و `status` دارد.
- گارد تغییرناپذیری در دو لایه: `VersionedRule.save()` فقط گذار `status`/`approved_*`/`retired_at`/`execution_mode` را روی نسخهٔ قفل‌شده می‌پذیرد و `QuerySet.update/delete` بسته است؛ تریگر PostgreSQL در مهاجرت `0002_locked_version_guard` همان قید را در سطح پایگاه‌داده اعمال می‌کند.
- `services.py`: `create_method_draft`, `create_qc_rule_draft`, `create_correction_rule_draft`, `create_draft_from`, `update_draft`, `approve_version` (نقش فنی + چشم دوم + تعارض + قید), `reject_version`, `retire_version`, `set_execution_mode`, `resolve_active_version`/`require_active_method`, `base_wavelength`/`set_base_wavelength`, `detect_conflicts`/`assert_no_conflicts`, `criterion_limit`/`assert_within_rule`, `publication_allowed`, `reference_value_for`/`qc_reference_status`, `pin_versions`.
- `permissions.py`: `IsTechnicalManager`/`CanManageRules`, `CanReadRules` — همه از ماتریس مجوز ۰۰۹، بدون تعریف مجدد نقش.
- `api/`: `GET/POST /api/rules/methods`, `PATCH /api/rules/methods/{id}`, اکشن‌های `approve|reject|retire|new-draft|execution-mode|wavelengths`, مسیرهای `qc`, `corrections`, `reference-materials`, `events`. سریالایزرها فقط فیلدهای اعلام‌شده را می‌پذیرند و فیلد ناشناخته را رد می‌کنند.
- قیدهای پایگاه‌داده: یکتایی `(code, version_number)` برای هر سه نوع، حد مثبت/مرتب، واحد اجباری، `allow_extrapolation = FALSE`، و `~(is_hypothetical AND execution_mode='approved_auto')`.
- `admin.py`: `RuleApprovalEvent` فقط‌خواندنی.

### آزمون‌ها (`backend/tests/rules/`, ۷۴ تست)

`test_approval_flow`, `test_rule_versioning` (A26), `test_activation_permission` (A34), `test_reference_missing` (A04), `test_wavelength_policy` (A09), `test_conflicting_rules` (A32), `test_near_loq_criterion` (A24), `test_out_of_limit_blocks` (A06), `test_no_default_threshold`, `test_db_immutability_guard`, `test_approval_event_append_only`, `test_reject_and_retire`, `test_restricted_form_fields`, `test_version_pinning`, `test_hypothetical_versions`, `test_second_eye_approval`.

### نتیجهٔ اجرا

```text
manage.py migrate rules                                        → 0001_initial، 0002_locked_version_guard applied
pytest tests -q                                                → 202 passed in 36.74s  (PostgreSQL)
pytest tests/rules -q --ds=config.settings_offline             → 70 passed, 4 skipped (تریگر PostgreSQL)
ruff check --select E4,E7,E9,F,B apps tests                    → All checks passed
manage.py check                                                → no issues
```

### تصمیم‌های ثبت‌شده

1. **دامنهٔ تعارض** = `(method_version, qc_type, element, level_code, unit)` و نسخه‌های همان مجموعهٔ قاعده از آن کنار گذاشته می‌شوند؛ نسخهٔ بالاتر بازنگری جایگزین است (A26) نه تعارض (A32).
2. **`execution_mode`** تنها ستونی است که روی نسخهٔ مصوب تغییر می‌کند و آن هم فقط با سرویس و رویداد `execution_mode_changed`؛ تریگر همین یک ستون را استثنا می‌کند.
3. **رد تأیید** وضعیت را عوض نمی‌کند؛ فقط رویداد `rejected` ثبت می‌شود.
4. `SecurityEvent`/`RuleApprovalEvent` بیرون از تراکنش نوشتن تأیید ثبت می‌شوند تا رد شدن تأیید، ردپای خودش را پاک نکند.

### تصمیم‌های باز نیازمند مسئول فنی

- هیچ حد، روش، طول‌موج یا مادهٔ مرجع واقعی در این برش ثبت نشد؛ همهٔ تست‌ها با نسخهٔ برچسب‌دار `HYPOTHETICAL APPROVED RULE - NOT LAB APPROVED` ساخته شده‌اند. مقداردهی واقعی پس از پاسخ Q1–Q9 و تأیید مسئول فنی انجام می‌شود.
- رابط کاربری مدیریت قواعد در تسک‌های ۰۰۴ نبود؛ ادمین/مسئول فنی فعلاً از API استفاده می‌کند.

---

## ۱۶. تکمیل شکاف پلن‌ها — ساخت ۱۴ پلن مکمل (۲ دسامبر ۲۰۲۶)

### چه چیزی انجام شد

پس از مقایسهٔ کامل سند `docs/QuantisLab_Final_Spec_FA_v2.1.md`، نقشهٔ اجرایی، ماتریس آزمون و پلن‌های ۰۰۰–۰۰۹، مشخص شد پوشش بک‌اند تقریباً کامل است ولی **رابط کاربری، تنظیمات پایه، حدود اندازه‌گیری، چرخهٔ رقیق‌سازی، پیگیری نمونه، فهرست دستگاه، کنترل‌های QC گسترده، نگهداری داده، PDF رسمی، دادهٔ golden و واردکنندهٔ دستگاه دوم** در هیچ پلنی نبودند.

### پلن‌های ساخته‌شده

`010` تنظیمات پایه · `011` پوستهٔ اپ و ورود · `012` پنل قواعد · `013` صفحهٔ کارشناس · `014` داشبورد/گزارش · `015` حدود و سیاست اعداد · `016` رقیق‌سازی/تکرار · `017` پیگیری نمونه و درخواست آزمون · `018` فهرست دستگاه و برچسب · `019` کنترل‌های QC و روند · `020` نگهداری داده و حسابرسی · `021` PDF و اصلاحیه · `022` دادهٔ بی‌نام/golden/راهنما (مسدود) · `023` واردکنندهٔ دستگاه دوم (مسدود).

هر پلن چهار فایل دارد: `spec.md`، `plan.md`، `tasks.md` و `checklists/requirements.md`، مطابق اسکیل `spec-workflow`.

### فایل‌های تغییریافته

- `specs/010-…` تا `specs/023-…` (۱۴ پوشه، ۵۶ فایل)
- `specs/FEATURE_INDEX.md` (جدول پلن‌های مکمل، ترتیب اجرا، پوشش A)
- `docs/PHASE_1_ROADMAP_FA.md` (بخش برش‌های مکمل)
- `docs/ACCEPTANCE_TRACEABILITY_FA.md` (نگاشت پلن→آزمون، بدون تغییر وضعیت)
- `docs/TEST_MATRIX.md` (ردیف آزمون هر پلن)
- `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md` (Q17–Q22)

### چک‌ها

- هیچ کد محصول تغییر نکرد؛ این برش فقط برنامه‌ریزی است، بنابراین `pytest`/`ruff` لازم نبود.
- مسیرهای «مسدود» صریح علامت خورده‌اند تا با حدس شروع نشوند (۰۲۲ دادهٔ واقعی، ۰۲۳ فایل دستگاه دوم).

### تصمیم‌های ثبت‌شده

1. تفکیک پلن‌ها بر اساس **حوزه** است، نه اندازه: هر حوزه (تنظیمات پایه، هر صفحهٔ کاربری، هر چرخهٔ علمی/عملیاتی) یک پلن جدا دارد.
2. پلن‌های ۰۱۰–۰۲۳ اولویت S1–S8 را تغییر نمی‌دهند؛ تکمیل پس از فاز ۱ هستند.
3. آزمون‌های A13/A19/A22 با هیچ پلن کدی PASS نمی‌شوند؛ فقط با دادهٔ واقعی بی‌نام و امضای مسئول فنی (پلن ۰۲۲).

### موارد باز

- Q17–Q22 در `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md` نیازمند پاسخ‌اند.
- P4 پلن ۰۰۱ (محدودکردن PostgreSQL به loopback) هنوز باز است.

---

## ۳۰. اجرای پلن ۰۱۸ — فهرست دستگاه و برچسب‌ها (۶ دسامبر ۲۰۲۶)

### چه ساخته شد

۱. **مدل‌ها** — `DeviceListTemplate` (کد، شمارهٔ نسخه، ستون‌ها، وضعیت، تأییدکننده) و `DeviceListExport` (قالب، فیلترها، شمار ردیف، شمار باطل حذف‌شده، نام و SHA-256 فایل، سازنده، زمان).
۲. **سرویس** — `backend/apps/samples/export/device_list.py`: `validate_columns`، `active_template`، `create_template_version`، `approve_template`، `build_device_list` (CSV/XLSX در حافظه) و `label_svg` (QR محلی با `segno`).
۳. **API** — `api/device_list.py`: `GET samples/device-list/`، `GET/POST samples/device-list/templates/`، `POST .../templates/<pk>/approve/`، `GET .../device-list/exports/`، `GET samples/<pk>/label.svg`.
۴. **مهاجرت** — `apps/samples/migrations/0003_devicelisttemplate_devicelistexport_and_more.py`.
۵. **فرانت** — `api/deviceList.ts`، `DeviceListPanel.tsx` (فیلترها، دریافت فایل، نسخهٔ قالب، سابقهٔ خروجی)، `CopyCodeButton.tsx`، `LabelPreview.tsx`؛ هر دو در جدول `SampleList` نصب شدند.
۶. **تست‌ها** — `tests/samples/test_device_list_export.py` (۱۱ تست).

### تصمیم‌های اجرا

- **QR در سرور با `segno`** — خالص پایتون، MIT، بدون شبکه؛ به `requirements.lock.txt` اضافه شد. هیچ بستهٔ npm اضافه نشد.
- **`file_format` به‌جای `format`** — پارامتر `format` در DRF برای مذاکرهٔ محتوا رزرو است و ۴۰۴ می‌داد.
- **فایل ذخیره نمی‌شود** — بایت‌ها یک‌بار فرستاده می‌شوند؛ `DeviceListExport` هش و شمارش را نگه می‌دارد.
- **نسخهٔ تأییدشده قفل** — تغییر ستون‌ها `template_locked` می‌دهد؛ نسخهٔ تازه شمارهٔ بعدی می‌گیرد و نسخهٔ قبلی `retired` می‌شود.
- **`lab_no` = `client_reference`** — شناسهٔ طرف مشتری که اپراتور در دستگاه وارد می‌کند.
- **هشدار داخل فایل** — خط اول CSV و ردیف اول XLSX؛ قابل خاموش‌کردن نیست (SC-002).

### چک‌ها

| چک | نتیجه |
|---|---|
| `pytest tests/samples -q` | **54 passed** |
| `pytest tests -q` | **447 passed** (۴۳۶ + ۱۱) |
| `ruff check --select E4,E7,E9,F,B apps tests` | All checks passed |
| `manage.py check` | بدون ایراد |
| `makemigrations --check --dry-run` | No changes detected |
| `npm run build` (frontend) | موفق؛ فقط هشدار حجم chunk |
| بازرسی `dist` | هیچ آدرس خارجی زمان‌اجرا نبود (فقط رشته‌های خطا) |

### آنچه بررسی نشد

- فایل فهرست در نرم‌افزار دستگاه بار نشد؛ آزمون واقعی دستگاه انجام نشده و Q40 باز است.
- کپی کد و چاپ برچسب در مرورگر کلیک نشد؛ فقط build و تست SVG انجام شد.
- Q40 و Q41 در `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md` منتظر پاسخ مسئول فنی است.

---

## ۲۹. اجرای پلن ۰۱۷ — پیگیری نمونه، درخواست آزمون و پرونده (۶ دسامبر ۲۰۲۶)

### چه ساخته شد

۱. **مدل‌ها** — در `backend/apps/samples/models.py`: `Sample.status` (شش مقدار: `accepted`, `queued`, `resulted`, `reviewed`, `reported`, `voided`)، `voided_at`/`void_reason`، `TestRequest` و `SampleStatusEvent` (فقط‌افزودنی).
۲. **سرویس‌ها** — `backend/apps/samples/services/tracking.py`: `STATUS_FLOW` و `BACKWARD_FLOW`، `create_test_request`، `transition_status`، `void_sample`، `ensure_case`، `search_samples`، `status_counts`.
۳. **API** — `api/requests.py` و `api/search.py`، مسیرهای `samples/search/`، `samples/<pk>/`، `samples/<pk>/requests/`، `samples/<pk>/status/`، `samples/<pk>/void/`، `samples/<pk>/case/`، `cases/<pk>/`، `test-types/`.
۴. **مهاجرت** — `apps/samples/migrations/0002_sample_status_sample_void_reason_sample_voided_at_and_more.py`.
۵. **فرانت** — `frontend/src/api/samples.ts`، صفحه‌های `samples/SampleList.tsx`، `SampleDetail.tsx`، `SampleForm.tsx`، `CaseView.tsx`، مسیرهای `/samples`، `/samples/:id`، `/cases/:id` و آیتم منوی «نمونه‌ها و پرونده‌ها».
۶. **تست‌ها** — `tests/samples/test_test_requests.py` (۶)، `test_status_transitions.py` (۶)، `test_search.py` (۶)، `test_no_delete_with_history.py` (۵)؛ ۲۳ تست تازه در کل.

### تصمیم‌های اجرا

- **نقشهٔ گذار در `tracking.py`** — پوشهٔ `services` رشته‌ای از ماژول دارد؛ فایل `status.py` جدا ساخته نشد تا دو منبع حقیقت نسازیم.
- **بازگشت فقط یک گام** — از «گزارش‌شده» تنها به «بازبینی‌شده» با مجوز `results.approve` و دلیل اجباری.
- **باطل‌سازی نه حذف** — `Sample.delete()` همیشه رد می‌شود؛ `void` وضعیت را عوض می‌کند و رویداد می‌نویسد.
- **پروندهٔ خودکار** — `AUTO-<reception_number>` و رویداد `case_changed`؛ بدون پروندهٔ دستی اجباری.
- **مسیر تازهٔ نوع آزمون** — `GET /api/samples/test-types/` اضافه شد چون مسیر `labconfig` فقط برای مدیر سامانه باز است و اپراتور فرم را پر نمی‌توانست.
- **نگاشت پیش‌نویس** — نتیجه با `mapping_status=draft` و برچسب «نگاشت تأییدنشده» برمی‌گردد؛ جست‌وجو هیچ نگاشتی را خودکار تأیید نمی‌کند.

### چک‌ها

| چک | نتیجه |
|---|---|
| `pytest tests/samples -q` | **43 passed** |
| `pytest tests -q` | **436 passed** (۴۱۳ + ۲۳ تازه) |
| `ruff check --select E4,E7,E9,F,B apps tests` | All checks passed |
| `manage.py check` | بدون ایراد |
| `makemigrations --check --dry-run` | No changes detected |
| `npm run build` (frontend) | موفق؛ فقط هشدار حجم chunk |

### آنچه بررسی نشد

- صفحه‌های `/samples`، `/samples/:id` و `/cases/:id` در مرورگر باز و کلیک نشدند؛ فقط `tsc`/`vite build` اجرا شد.
- آزمون A17/A18 با فایل واقعی ۱۰۰ نمونه و دادهٔ واقعی انجام نشد؛ fixture ساختگی است.
- Q37–Q39 در `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md` منتظر پاسخ مسئول فنی است.

---

## ۲۸. اجرای پلن ۰۱۶ — چرخهٔ رقیق‌سازی و آزمون تکراری (۶ دسامبر ۲۰۲۶)

### چه ساخته شد

۱. **اپ تازه** — `backend/apps/retest/` با `models.py`، `services.py`، `permissions.py`، `api/` و `admin.py` فقط‌خواندنی؛ در `INSTALLED_APPS` و `config/urls.py` ثبت شد.
۲. **مدل‌ها** — `RetestCycle` (باز/بسته، دلیل بستن، نسخهٔ روش)، `DilutionEvent` (قرائت پایه، عامل، مقدار، واحد، علت، کاربر)، `RetestRequest`, `RetestReading` (مقدار یا ردیف قرائت، دستگاه) و `ReadingSelection` (قرائت انتخاب‌شده، قرائت جایگزین، دلیل، کاربر).
۳. **قیدها** — یک چرخهٔ باز برای هر نمونه؛ عامل رقیق‌سازی مثبت؛ واحد/علت/عنصر اجباری؛ یک انتخاب فعال در هر `(cycle, element)` با قید جزئی؛ تنها تغییر مجاز روی انتخاب، یک گام رو‌به‌جلو (`superseded_at`).
۴. **سرویس‌ها** — `open_cycle`، `record_dilution` (با هشدار غیرمسدودکننده برای مقدار زیر حد بالا)، `request_retest`، `record_retest_reading`، `select_reading`، `close_cycle`، `provenance` و `provenance_for_file`.
۵. **API** — `POST/GET /api/retest/cycles`، `GET /api/retest/cycles/{id}`، `POST /api/retest/cycles/{id}/close`، `POST /api/retest/dilutions`، `/requests`، `/readings`، `/select`.
۶. **گزارش** — دو ستون «Reading source» و «Dilution» به انتهای `INTERNAL_EXTRA_COLUMNS` اضافه شد و در `exporter.py` از نگاشت تأییدشده پر می‌شود؛ شیت مشتری بی‌تغییر.
۷. **فرانت** — `frontend/src/api/retest.ts` و `frontend/src/pages/review/RetestCyclePanel.tsx` (فرم رقیق‌سازی، درخواست/ثبت قرائت مجدد، انتخاب قرائت، بستن چرخه) در پایین صفحهٔ `/review` نصب شد.
۸. **مهاجرت** — `apps/retest/migrations/0001_initial.py`.
۹. **تست‌ها** — `tests/retest/test_dilution_validation.py` (۹)، `test_reading_selection.py` (۸)، `test_no_silent_replace.py` (۹)؛ کل ۲۶ تست تازه.

### تصمیم‌های اجرا

- **لنگر نمونه** → `apps.imports.models.Sample`، چون نگاشت شناسه و گزارش همین مدل را می‌شناسند.
- **نسخهٔ روش روی چرخه** → برای هشدار «زیر حد» لازم است؛ بدون آن هیچ نسخه‌ای حدس زده نمی‌شود.
- **مجوز** → ثبت با `import.upload`، انتخاب قرائت با `results.approve`.
- **بدون تضریب خودکار** → عامل فقط ثبت می‌شود؛ مقدار تازه از قرائت مجدد می‌آید.
- **FR-008 بدون کد تازه** → یکتایی `(measured_value, method_version)` و قفل `official_value` در موتور ۰۰۵ بازپردازش را به نسخهٔ نتیجهٔ تازه می‌برد.

### چک‌ها

| چک | نتیجه |
|---|---|
| `pytest tests/retest -q` | **26 passed** |
| `pytest tests -q` | **413 passed** (۳۸۷ + ۲۶) |
| `ruff check --select E4,E7,E9,F,B apps tests` | All checks passed |
| `manage.py check` | بدون ایراد |
| `makemigrations --check --dry-run` | مهاجرت ۰۱۶ ساخته شد؛ بدون تغییر باقی‌مانده |
| `npm run build` (frontend) | موفق؛ فقط هشدار حجم chunk |

### آنچه بررسی نشد

- پنل `RetestCyclePanel` در مرورگر باز و کلیک نشد؛ فقط `tsc`/`vite build` اجرا شد.
- آزمون A10 با دادهٔ واقعی بی‌نام و امضای مسئول فنی باز است (پلن ۰۲۲).
- Q34–Q36 در `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md` منتظر پاسخ مسئول فنی است.

---

## ۲۷. اجرای پلن ۰۱۵ — حدود اندازه‌گیری و سیاست اعداد (۶ دسامبر ۲۰۲۶)

### چه ساخته شد

۱. **چهار حد جدا** — `MeasurementLimit` در `backend/apps/rules/models.py` با یکتایی `(method_version, element, limit_kind)`، واحد اجباری، مقدار نامنفی و انواع `mdl`، `loq`، `low_report`، `high_linear`. برچسب تا تأیید مسئول فنی «حد گزارش فعلی» است (`meaning_confirmed`).
۲. **سیاست اعداد** — `NumberPolicy` برای هر عنصر: ۱ تا ۶ رقم معنادار، روش گرد‌کردن و متن عدم قطعیت اختیاری.
۳. **سیاست نمایش** — `QualifierPolicy` برای هر نسخهٔ روش: سبک زیر حد، سبک بالای حد، رفتار مقدار منفی و رفتار صفر؛ پیش‌فرض هر چهار «تعریف‌نشده».
۴. **سرویس حدود** — `backend/apps/rules/limits.py`: اعتبارسنجی واحد و ترتیب حدها، `limit_status` (`below`/`within`/`above`/`unknown`)، برچسب خنثی، `missing_report_limits` و `snapshot_limits`.
۵. **لایهٔ نمایش** — `backend/apps/reporting/services/formatting.py`: `round_significant` (فقط کپی) و `format_result` که متن، نشانهٔ `<`/`>`، پرچم منفی و «نیازمند رقیق‌سازی» را برمی‌گرداند.
۶. **خروجی** — `exporter.py` مقدار را از `format_result` می‌نویسد؛ نشانهٔ `<`/`>` متن می‌ماند و مقدار ساده عدد. شیت داخلی دو ستون تازه گرفت: «Limit status» و «Uncertainty».
۷. **دروازهٔ انتشار و snapshot** — `issue_report()` بدون «حد پایین گزارش» هر عنصر با `limit_not_defined` متوقف می‌شود و `limits_snapshot` را در `ReportVersion` ثابت می‌کند.
۸. **API** — `GET/POST /api/rules/methods/{id}/limits`، `.../number-policy` و `.../qualifier-policy` با مجوز `technical_manager` و رویداد `limit_changed`/`policy_changed`.
۹. **تست‌ها** — `tests/rules/test_limits_validation.py` (۱۲)، `tests/rules/test_limit_snapshot_in_report.py` (۳)، `tests/reporting/test_qualifier_policy.py` (۱۱)، `tests/reporting/test_number_formatting.py` (۷).

### تصمیم‌های اجرا

1. **سرویس در `apps/rules/limits.py`** — ماژول `services.py` وجود دارد و ساخت پوشهٔ هم‌نام importهای موجود را می‌شکست؛ منطق تازه جدا ماند.
2. **دروازهٔ انتشار در `issue_report()` نه در `build_workbook()`** — تابع ساخت فایل برای پیش‌نمایش هم استفاده می‌شود؛ فقط صدور رسمی مسدود می‌شود.
3. **سیاست نمایش نسخه‌محور است** (`OneToOneField` با نسخهٔ روش) — ارقام و عدم قطعیت عنصر‌محور ماند.
4. **حد و سیاست فقط روی پیش‌نویس نوشته می‌شوند** — نسخهٔ مصوب قفل می‌ماند و تغییر یعنی پیش‌نویس جدید.
5. **مقدار منفی هرگز صفر نمی‌شود** — با `negative_behavior=report_raw` با علامت خودش نوشته می‌شود و همیشه پرچم `negative` دارد.

### چک‌ها (خروجی واقعی)

```text
pytest tests -q                                 → 387 passed (پیش از این پلن: 356)
pytest tests/rules tests/reporting -q           → 146 passed
ruff check --select E4,E7,E9,F,B apps tests     → All checks passed
manage.py check                                 → System check identified no issues
makemigrations rules reporting                  → rules/0003_… و reporting/0002_reportversion_limits_snapshot
```

### تغییر آزمایش‌های موجود

هیچ تست قبلی حذف یا سست نشد. `tests/fixtures/report_data.py` بازنویسی شد تا روش را پیش‌نویس بسازد، حد «حد پایین گزارش» را ثبت کند و سپس مصوب کند؛ بدون این تغییر، گزارش fixture با دروازهٔ تازهٔ FR-008 مسدود می‌شد.

### آنچه بررسی نشد

- **رابط کاربری برای ورود حد و سیاست ساخته نشد** (طبق دامنهٔ پلن، بک‌اند بود)؛ تا اضافه‌شدن فرم در پنل ۰۱۲، مقدارها فقط از API وارد می‌شوند.
- **هیچ حد یا رقم واقعی آزمایشگاه ثبت نشد**؛ تست‌ها با fixture ساختگی و برچسب‌دار (`HYPOTHETICAL APPROVED RULE - NOT LAB APPROVED`) اجرا شدند.
- **رفتار گزارش با مقدارهای واقعی زیر/بالای حد دیده نشد**؛ فقط سلول‌های XLSX و خروجی سرویس آزموده شدند.

### فایل‌های تغییریافته

- `backend/apps/rules/models.py` (`MeasurementLimit`, `NumberPolicy`, `QualifierPolicy`, دو اکشن رویداد)
- `backend/apps/rules/limits.py` (نو)، `backend/apps/rules/api/limits.py` (نو)، `api/serializers.py`، `api/urls.py`
- `backend/apps/rules/migrations/0003_…`، `backend/apps/reporting/migrations/0002_reportversion_limits_snapshot.py`
- `backend/apps/reporting/models.py` (`limits_snapshot`)، `reporting/services/formatting.py` (نو)، `reporting/services/exporter.py`، `reporting/services/issue.py`، `reporting/templates_config.py`
- `backend/tests/rules/test_limits_validation.py`، `test_limit_snapshot_in_report.py`، `backend/tests/reporting/test_qualifier_policy.py`، `test_number_formatting.py`
- `backend/tests/fixtures/hypothetical_rules.py`، `backend/tests/fixtures/report_data.py`
- `specs/015-…/tasks.md` و `spec.md`، `specs/FEATURE_INDEX.md`، `docs/ACCEPTANCE_TRACEABILITY_FA.md`، `docs/TEST_MATRIX.md`، `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md`

### موارد باز

- **Q12–Q14** با استقرار مدل‌ها بازتر نشدند: مسئول فنی باید هر چهار حد، ارقام معنادار و سیاست نمایش را وارد کند. تا آن زمان هر سیاست «تعریف‌نشده» است و صدور گزارش بدون «حد پایین گزارش» مسدود می‌ماند.
- **Q31–Q33** تازه ثبت شد: کدام حدها اجباری‌اند، روش گرد‌کردن، و رفتار حد بالای خطی.
- **فرم رابط کاربری** برای این سه منبع در پنل ۰۱۲ ساخته نشده است؛ ورود داده فعلاً از API است.

---

## ۲۶. اجرای پلن ۰۱۴ — داشبورد اول، روند QC و صفحهٔ گزارش (۶ دسامبر ۲۰۲۶)

### چه ساخته شد

۱. **خلاصهٔ داشبورد** — `backend/apps/reporting/api/dashboard.py` با `GET /api/dashboard/summary/`: شش کارت «فایل‌های واردشده»، «خطای پارس»، «کدهای بی‌تطبیق»، «QC قبول»، «QC رد» و «موارد منتظر بررسی». همهٔ اعداد با `QuerySet.count()` روی دیتابیس محاسبه می‌شوند و هر کارت `href` فهرست مقصد خود را دارد.
۲. **صف اقدام** — `GET /api/dashboard/pending/` سه صف می‌دهد (فایل بدون روش مصوب، فایل با نگاشت تأییدنشده، نتیجهٔ نیازمند بررسی) با سقف ۲۰ مورد و اعلام صریح بریدگی.
۳. **روند QC و فهرست ارزیابی‌ها** — `GET /api/dashboard/qc-trend/?element=` فقط `QcEvaluation` ثبت‌شده را برمی‌گرداند و عنصر بدون ارزیابی، فهرست خالی می‌گیرد (نه خط صفر)؛ `GET /api/dashboard/qc-evaluations/?status=&element=` فهرست پشتوانهٔ دو کارت QC است.
۴. **صفحهٔ گزارش** — `GET/POST /api/reports/` و `GET /api/reports/<pk>/download/`: فهرست با شماره، نسخه، نوع، وضعیت، سازنده، مجموعه و لینک دانلود؛ ساخت فقط برای نقش علمی و دانلود با مجوز و رویداد (منطق ۰۰۶ دوباره استفاده شد).
۵. **فرانت‌اند** — `pages/dashboard/{DashboardPage,SummaryCards,QcTrendChart,PendingQueue}.tsx`، `pages/reports/ReportsPage.tsx`، `pages/qc/QcEvaluationsPage.tsx`، `api/{dashboard,reports}.ts`؛ مسیر `/` داشبورد شد و سه آیتم منو («داشبورد»، «ارزیابی‌های QC»، «گزارش‌ها») اضافه شد.
۶. **تست‌ها** — `backend/tests/dashboard/` (fixture ساختگی + ۱۴ تست) و `backend/tests/reporting/test_report_download_auth.py` (۴ تست).

### تصمیم‌های اجرا

1. **صفحهٔ `/qc` به پلن اضافه شد** — دو کارت QC برای رعایت FR-002 به فهرست مقصد نیاز داشتند و هیچ فهرست سراسری ارزیابی وجود نداشت؛ endpoint و صفحهٔ سبک اضافه شد (انحراف در `tasks.md` ثبت شد).
2. **فیلتر فایل‌ها سمت سرور** — `?filter=parse_failed|unmapped|no_method` روی `/api/imports/files` اضافه شد تا عدد کارت با فهرست بازشده یکی بماند (SC-001) و تجمیع در مرورگر انجام نشود.
3. **کارت «کدهای بی‌تطبیق» فایل‌محور است** — شمار فایل‌های دارای کد بدون نگاشت تأییدشده؛ تعریف کد‌محور عددی می‌داد که با فهرست فایل‌ها برابر نبود. متن کارت و Q27 در سند تصمیم‌ها این را روشن می‌کند.
4. **کارت «موارد منتظر بررسی» به صف همان صفحه پیوند دارد** — فهرست بازبینی نوبت‌محور است و شمار سراسری با شمار یک نوبت برابر نمی‌شد؛ عدد کارت و صف از یک endpoint می‌آیند.
5. **مسیرهای گزارش جدا شد** — `api/reports/` برای پوشهٔ گزارش و `api/dashboard/` برای داشبورد؛ مسیرهای ۰۰۶ دست‌نخورده ماندند تا کلاینت قبلی نشکند.
6. **تشخیص نسخهٔ تأییدشده در انتخاب‌گر** — `ResultSetList` فیلد `approved_versions` گرفت؛ رابط کاربری فقط مجموعه‌های دارای نسخهٔ تأییدشده را پیشنهاد می‌دهد، اما کنترل نهایی همان سرویس ۰۰۶ است.
7. **`/review` پارامتر `run` و `filter` را می‌خواند** — تا پیوند صف داشبورد مستقیم با همان فیلتر باز شود.

### چک‌ها (خروجی واقعی)

```text
pytest tests -q                                 → 356 passed (پیش از این پلن: 338)
pytest tests/dashboard tests/reporting -q       → 42 passed
ruff check --select E4,E7,E9,F,B apps tests     → All checks passed
manage.py check                                 → System check identified no issues
npm run build                                   → tsc --noEmit + vite build موفّق (هشدار chunk > 500kB)
```

### تغییر آزمایش‌های موجود

هیچ تست قبلی حذف یا سست نشد. یک اصلاح در تست تازه: مقدار `QcEvaluation.value` به‌صورت رشتهٔ Decimal ده‌رقمی ذخیره می‌شود، بنابراین تست روند با `Decimal(...)` مقایسه می‌کند نه رشتهٔ `"96"`.

### آنچه بررسی نشد

- **صفحه‌های `/`، `/qc` و `/reports` در مرورگر باز و کلیک نشدند**؛ فقط `tsc`/`vite build` و تست API اجرا شد. چیدمان کارت‌ها، نمودار Recharts در حالت RTL و مودال ساخت گزارش باید توسط کاربر دیده شود.
- **تست خودکار UI ممکن نیست** (فرانت test runner ندارد)؛ رفتار سرور آزموده شده است.
- **صدور و دانلود گزارش با دادهٔ واقعی آزمایشگاه اجرا نشد**؛ fixture ساختگی و برچسب‌دار است.

### فایل‌های تغییریافته

- `backend/apps/reporting/api/dashboard.py`، `dashboard_urls.py`، `reports.py`، `report_urls.py` (نو)
- `backend/apps/reporting/api/views.py` (برچسب‌ها، سازنده، `download_url`، `approved_versions`)
- `backend/apps/imports/api/files.py` و `upload.py` (فیلتر سمت سرور)
- `backend/config/urls.py` (دو prefix تازه)
- `backend/tests/dashboard/` (۵ فایل) و `backend/tests/reporting/test_report_download_auth.py`
- `frontend/src/api/{dashboard,reports}.ts` (نو) و `imports.ts` (پارامتر فیلتر)
- `frontend/src/pages/dashboard/` (۴ فایل)، `pages/reports/ReportsPage.tsx`، `pages/qc/QcEvaluationsPage.tsx`
- `frontend/src/pages/imports/ImportFileList.tsx`، `pages/review/RunReviewPage.tsx`، `App.tsx`، `components/AppShell.tsx`
- `specs/014-…/tasks.md` و `spec.md`، `specs/FEATURE_INDEX.md`، `docs/ACCEPTANCE_TRACEABILITY_FA.md`، `docs/TEST_MATRIX.md`، `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md`

### موارد باز

- Q27–Q30 (تعریف شمارش کارت، دامنهٔ «منتظر بررسی»، محور نمودار و مجازبودن صدور گزارش بدون نسخهٔ تأییدشده) نیازمند پاسخ مسئول فنی است.
- A25 با دادهٔ واقعی بی‌نام و امضای مسئول فنی همچنان PASS نمی‌شود؛ شواهد این پلن فقط نمایش و دانلود با دادهٔ ساختگی است.
- نمودار روند QC به ۵۰۰ نقطهٔ آخر یک عنصر محدود است؛ صفحه‌بندی/بازهٔ زمانی به پلن نمودارهای مدیریتی بند ۱۰ سپرده شد.

---

## ۲۵. اجرای پلن ۰۱۳ — صفحهٔ بازبینی نتایج، جزئیات محاسبه و تأیید (۶ دسامبر ۲۰۲۶)

### چه ساخته شد

۱. **سطح خواندن بازبینی** — `backend/apps/reporting/api/review.py` با `RunResultsView` روی مسیر `GET /api/reporting/runs/{id}/results/`: فهرست نتایج یک نوبت دستگاه با صفحه‌بندی، فیلتر `needs_review` و جست‌وجوی عنصر/شناسهٔ نمونه. هر ردیف از رکوردهای ذخیره‌شده ساخته می‌شود (قرائت، مقدار خام با متن اصلی، نسخهٔ روش، ارزیابی QC، تبدیل‌ها، زنجیرهٔ محاسبه، نسخهٔ بازبینی).
۲. **تغییر با دلیل و قفل خوش‌بینانه** — `ResultChangeView` روی `POST /api/reporting/results/{id}/review/`: دلیل اجباری، `expected_version_no` اختیاری (ناسازگار → ۴۰۹ `stale_result`) و نسخهٔ جدید `draft` با `supersedes`.
۳. **تأیید گروهی** — `BulkApproveView` روی `POST /api/reporting/results/bulk-approve/`: تأیید صریح (`confirm`)، بازبینی ردیف‌به‌ردیف روی سرور، و کنار گذاشتن ردیف‌های هشداردار با کد `open_warning`.
۴. **فرانت‌اند** — `frontend/src/api/results.ts`، `pages/review/RunReviewPage.tsx`، `ResultsTable.tsx`، `TraceDrawer.tsx`، `ChangeValueModal.tsx`، `BulkApproveBar.tsx`؛ مسیر `/review` با `import.view` و آیتم منوی «بازبینی نتایج».
۵. **تست‌ها** — `backend/tests/fixtures/review_data.py` (نوبت ساختگی با چهار حکم متفاوت) و چهار فایل تست: `test_run_results.py` (۷)، `test_reason_required.py` (۵)، `test_bulk_approve_guard.py` (۵)، `test_retest_request_link.py` (۳).

### تصمیم‌های اجرا

1. **مسیر API زیر `api/reporting` ماند** — پلن `GET /api/runs/{id}/results` را نوشته بود، اما همهٔ endpointهای نتیجه/نسخه در `apps/reporting` هستند و نوبت در `apps/labconfig` ساخته می‌شود؛ مسیر در `api/reporting/runs/{id}/results/` ثبت شد تا منطق بازبینی از منطق پیکربندی جدا بماند و هیچ ایمپورت حلقه‌ای ساخته نشود.
2. **«نیازمند بررسی» با «در انتظار تأیید» جدا شد** — اگر نسخهٔ `draft` خودش هشدار شمرده می‌شد، تأیید گروهی هرگز ردیفی برای تأیید پیدا نمی‌کرد. اکنون `needs_review` فقط حکم موتور یا QC غیرقبول را نشان می‌دهد و `pending_approval` انتظار تأیید را؛ تأیید گروهی فقط دومی را می‌گیرد.
3. **قفل خوش‌بینانه در سرور** — `expected_version_no` در بدنهٔ تغییر: نسخهٔ کهنه ۴۰۹ می‌دهد و نسخهٔ فعلی را برمی‌گرداند، تا دو کارشناس هم‌زمان یکدیگر را بازنویسی نکنند.
4. **دلیل خالی کد ثابت می‌دهد** — فیلد `reason` در سریالایزر `allow_blank=True` شد تا سرویس همان کد `reason_required` را با ۴۰۰ برگرداند، نه خطای فیلد DRF.
5. **چرخهٔ رقیق‌سازی ساخته نشد** — ردیف `retest_or_dilution_required` فقط `retest: {required, available: false, plan: "016-dilution-and-retest-cycle"}` می‌گیرد و در UI یک دکمهٔ غیرفعال با توضیح نمایش می‌دهد؛ هیچ مدل، مسیر یا مودال موازی ساخته نشد (تست `test_no_dilution_route_is_created_in_this_plan`).
6. **جزئیات در مرورگر محاسبه نمی‌شود** — `TraceDrawer` فقط همان `trace` ذخیره‌شده را نشان می‌دهد؛ تست، برابری ردیف‌های API با `CalculationTrace` پایگاه‌داده را می‌سنجد.
7. **`<0.01` متنی می‌ماند** — ستون «مقدار خام» از `raw_text` و `value_state` خوانده می‌شود؛ مقدار عددی جعلی ساخته نمی‌شود (`raw_value` و `official_value` تهی می‌مانند).

### چک‌ها (خروجی واقعی)

```text
pytest tests/review -q                       → 20 passed
pytest tests -q                              → 338 passed (پیش از این پلن: 318)
ruff check --select E4,E7,E9,F,B apps tests  → All checks passed
manage.py check                              → System check identified no issues
npm run build                                → tsc --noEmit + vite build موفّق
```

### تغییر آزمایش‌های موجود

هیچ تست قبلی تغییر نکرد. دو اصلاح در تست‌های تازه: کاربر تستِ «دلیل خالی» نقش مسئول فنی گرفت (پیش‌فرض `operator` بود و پیش از اعتبارسنجی ۴۰۳ می‌گرفت)، و انتظار خطا از `Field` به کد پایدار `reason_required` تغییر کرد.

### آنچه بررسی نشد

- **صفحهٔ `/review` در مرورگر باز و کلیک نشد**؛ فقط `tsc`/`vite build` و تست API اجرا شد. چیدمان جدول افقی، Drawer و مودال تغییر باید توسط کاربر دیده شود.
- **تست خودکار UI اجرا نشد** (فرانت test runner ندارد)؛ رفتار سرور آزموده شده است.
- تأیید گروهی روی دادهٔ واقعی آزمایشگاه اجرا نشد؛ fixture ساختگی و برچسب‌دار است.

### موارد باز

- چرخهٔ کامل رقیق‌سازی/قرائت مجدد در پلن ۰۱۶ است؛ تا آن زمان دکمهٔ مربوط غیرفعال می‌ماند.
- تصمیم‌های علمی Q1–Q22 همچنان باز است و این پلن هیچ حد، ضریب یا طول‌موجی پیش‌فرض نگرفت.
- صفحهٔ `/review` نوبت را از فهرست `GET /api/lab/runs/` می‌گیرد؛ انتخاب نوبت پیش‌فرض آخرین نوبت است و ترجیح کاربر ذخیره نمی‌شود.

---

## ۲۴. اجرای پلن ۰۱۲ — پنل روش‌ها، QC و مواد مرجع (۶ دسامبر ۲۰۲۶)

### چه ساخته شد

۱. **API پیش‌نمایش بی‌اثر** — `backend/apps/rules/api/preview.py` و مسیر `POST /api/rules/preview`: ورودی ساختگی می‌گیرد، با فرمول‌های پلن ۰۰۵ و حد ذخیره‌شدهٔ همان نسخه محاسبه می‌کند و هیچ رکوردی نمی‌نویسد. سریالایزر محدود `PreviewRequestSerializer` فقط نوع کنترل، ورودی‌های عددی و واحد را می‌پذیرد؛ فیلد فرمول رد می‌شود.
۲. **فرانت‌اند** — `frontend/src/api/rules.ts`، `pages/settings/RulesPage.tsx`، `MethodVersionForm.tsx`، `QcRuleTable.tsx`، `CorrectionRuleTable.tsx`، `RulePreviewPanel.tsx`، `ReferenceMaterialPage.tsx`. مسیر `/rules` از جای‌نگهدار به صفحهٔ واقعی تبدیل شد.
۳. **تست‌ها** — `backend/tests/rules/test_preview_endpoint.py` (۹ تست) و `test_rules_ui_access.py` (۴ تست).

### تصمیم‌های اجرا

1. **پیش‌نمایش هم‌زمان گزارش تعارض می‌دهد** — پاسخ `preview` فهرست `conflicts` را از `detect_conflicts` برمی‌گرداند، تا دکمهٔ تأیید در UI تا رفع تعارض غیرفعال بماند (A32) و سرور همچنان مستقلاً ۴۰۹ بدهد.
2. **تأیید در UI بدون پیش‌نمایش ممکن نیست** — مودال تأیید قاعدهٔ QC پیش‌نمایش را درون خود دارد و تا پیش‌نمایش موفق و بدون تعارض، دکمهٔ «تأیید نهایی» غیرفعال است.
3. **پیش‌نمایش فقط‌خواندنی است** — با مجوز خواندن (`import.view`) قابل استفاده است، چون هیچ نوشتنی ندارد؛ تأیید همچنان محدود به `rules.approve` است.
4. **واحد فقط برای معیار غلظت سنجیده می‌شود** — قاعده‌های درصدی واحد `%` دارند و مقدار ورودی غلظت است؛ مقایسهٔ واحد فقط وقتی `comparison_basis` برابر `absolute_concentration` است انجام می‌شود، مثل موتور ۰۰۵.
5. **نسخهٔ منقضی/مصوب ویرایش نمی‌شود** — فرم روش فقط برای پیش‌نویس فعال است؛ خطای ۴۰۹ با راهنمای `hint` به «ساخت نسخهٔ جدید» هدایت می‌شود.
6. **مسیر `/rules` با `import.view` محافظت شد** — منو همچنان فقط برای `rules.approve` دیده می‌شود؛ اما کاربری که آدرس را مستقیم باز کند، نسخهٔ فقط‌خواندنی را می‌بیند، هم‌راستا با API.

### چک‌ها (خروجی واقعی)

```text
pytest tests/rules -q                        → 87 passed
pytest tests -q                              → 318 passed (پیش از این پلن: 305)
ruff check --select E4,E7,E9,F,B apps tests  → All checks passed
manage.py check                              → System check identified no issues
npm run build                                → tsc --noEmit + vite build موفّق
```

### تغییر آزمایش‌های موجود

هیچ تست قبلی تغییر نکرد؛ فقط تست‌های تازه اضافه شد. یک انتظار در تست تازه اصلاح شد: مقدار پیش‌نمایش به‌خاطر `DecimalField(decimal_places=10)` در سریالایزر با ۱۰ رقم اعشار برمی‌گردد، پس تست به جای مقایسهٔ رشته، `Decimal` را مقایسه می‌کند (دقت کم نمی‌شود).

### آنچه بررسی نشد

- **صفحه‌های `/rules` در مرورگر باز و کلیک نشدند**؛ فقط `tsc`/`vite build` و تست API اجرا شد. تأیید بصری RTL، چیدمان جدول‌ها و رفتار مودال‌ها روی کاربر است.
- **تست خودکار UI برای T019 اجرا نشد** (فرانت test runner ندارد)؛ رفتار «نامشخص» در سرور آزموده شد و در فرانت فقط بازبینی کد شد.
- پیش‌نمایش روی دادهٔ واقعی/فایل آزمایشگاه اجرا نشد؛ همهٔ ورودی‌ها ساختگی و برچسب‌دارند.

### موارد باز

- تصمیم‌های علمی Q1–Q22 همچنان باز است و هیچ حد یا ضریبی در این پلن پیش‌فرض نگرفت.
- صفحهٔ مدیریت کاربران هنوز پلن ندارد؛ منو آیتم آن را نشان نمی‌دهد.

---

## ۲۳. اجرای پلن ۰۱۱ — پوستهٔ اپ، ورود و منوی نقش‌آگاه (۶ دسامبر ۲۰۲۶)

### چه ساخته شد

۱. **بک‌اند نشست** — مدل فقط‌افزودنی `AuthEvent` (مهاجرت `accounts.0003_authevent`) و API `GET /api/auth/csrf/`, `POST /api/auth/login/`, `POST /api/auth/logout/` در `backend/apps/accounts/api/auth.py`؛ نشست روی کوکی `HttpOnly`/`SameSite=Lax`/`Secure` بیرون از `DEBUG`.
۲. **پاسخ ۴۰۱** — کلاس `apps/accounts/authentication.py:SessionAuthentication401` در `REST_FRAMEWORK` هر دو فایل تنظیمات: درخواست بدون نشست حالا `401` JSON می‌دهد، نه `403`.
۳. **فرانت‌اند** — `api/client.ts` (اعتبارنامه + هدر CSRF، توکن فقط در حافظه)، `api/auth.ts`، `components/AuthContext.tsx`، `ProtectedRoute.tsx`، `RequireCapability.tsx`، `AppShell.tsx`، `LatinText.tsx`، `ErrorBoundary.tsx`، `pages/Login.tsx`، `pages/errors/ErrorPages.tsx`، `theme.ts`.
۴. **بازآرایی مسیرها** — `/login` تنها مسیر عمومی؛ بقیه زیر `ProtectedRoute` و پوسته؛ `/rules` با مجوز `rules.approve` به صفحهٔ «در پلن ۰۱۲» می‌رسد.

### تصمیم‌های اجرا

1. **توکن CSRF در بدنهٔ پاسخ** — چون `CSRF_COOKIE_HTTPONLY=True` است، جاوااسکریپت کوکی را نمی‌خواند؛ `GET /api/auth/csrf/` توکن ماسک‌شده را در JSON می‌دهد و SPA آن را فقط در حافظهٔ ماژول نگه می‌دارد. نه `localStorage` و نه URL.
2. **چک CSRF صریح روی ورود/خروج** — DRF view را CSRF-exempt می‌کند؛ `SessionAuthentication.enforce_csrf` پیش از هر تغییر اجرا می‌شود.
3. **ورود، نشست را می‌چرخاند** — توکن CSRF پس از ورود باطل می‌شود؛ پاسخ ورود توکن تازه را برمی‌گرداند و کلاینت جایگزین می‌کند.
4. **پیام ورود ناموفق** — یک پیام خنثی برای نام کاربری/گذرواژهٔ نادرست؛ حساب غیرفعال پیام جدا دارد (بند Edge Case سند) و هر دو حالت رویداد ثبت می‌شوند، بدون گذرواژه یا توکن.
5. **آیتم منو پنهان می‌شود، نه غیرفعال** — منو از `capabilities` ساخته می‌شود؛ اما مرز امنیتی همان permission سرور است و مسیر مستقیم هم مستقل ۴۰۳ می‌دهد.
6. **بخش «کاربران و نقش‌ها» منو ساخته نشد** — پلنی برای صفحهٔ مدیریت کاربران وجود ندارد؛ منو آیتم بدون صفحه نمی‌سازد.
7. **`imports.ts` روی کلاینت مشترک** — کلاس `ApiError` و `request` به `api/client.ts` منتقل شد و از `imports.ts` بازصادر می‌شود، تا یک کلاس خطا و یک مسیر CSRF در کل اپ باشد.

### چک‌ها (خروجی واقعی)

```text
pytest tests/accounts/test_login_flow.py -q  → 8 passed
pytest tests -q                              → 305 passed (پیش از این پلن: 297)
ruff check --select E4,E7,E9,F,B apps tests  → All checks passed
manage.py check + makemigrations accounts    → OK / 0003_authevent
npm run build                                → tsc --noEmit + vite build موفق
بررسی dist                                  → هیچ منبع خارجی در index.html و CSS
```

### تغییر آزمایش موجود

`backend/tests/reporting/test_report_api.py::test_anonymous_download_is_refused` از `403` به `401` تغییر کرد، چون FR-002 پلن ۰۱۱ پاسخ «بدون نشست» را در همهٔ مسیرهای API یکسان می‌کند؛ این تضعیف تست نیست، انتظار به قرارداد تازه منتقل شده است.

### موارد باز

- A20 هنوز **BLOCKED** است: بازرسی `dist` بدون منبع خارجی انجام شد، ولی اجرای واقعی روی ماشین با شبکهٔ قطع و امضای مالک انجام نشده.
- عمر نشست روی مقدار پیش‌فرض جنگو (۲ هفته) مانده؛ اگر آزمایشگاه مدت کوتاه‌تری می‌خواهد، مقدار `SESSION_COOKIE_AGE` باید در تنظیمات تعیین شود.
- صفحهٔ `/rules` فعلاً جای‌نگهدار است و محتوای واقعی در پلن ۰۱۲ ساخته می‌شود؛ صفحهٔ مدیریت کاربران پلن جدا ندارد و از `admin` جنگو استفاده می‌شود.

---

## ۲۲. اجرای پلن ۰۱۰ — تنظیمات پایهٔ آزمایشگاه (۲ دسامبر ۲۰۲۶)

### چه ساخته شد

اپ `backend/apps/labconfig/` با مدل‌های `Instrument`، `TestType`، `Element`، `Unit`، `Matrix`، `InstrumentRun`، `MethodElement` و `SettingsChangeEvent`؛ فیلد `run` روی `imports.UploadedFile` (مهاجرت `0006`، همهٔ فایل‌های موجود `NULL`)؛ سرویس‌های ساخت دستگاه، غیرفعال‌سازی، علامت «واردکنندهٔ آزموده»، ساخت نوبت، اتصال فایل/روش و افزودن عناصر روش؛ API `/api/lab/`.

### تصمیم‌های اجرا

1. **هیچ مقدار علمی پیش‌فرض** — حد، ضریب، طول‌موج و روش در تنظیمات پایه ساخته نمی‌شود (FR-007).
2. **«فعال» با «آمادهٔ ورود فایل» یکی نیست** — دستگاه نو `has_tested_importer=False` دارد و علامت‌زدن آن بدون شاهد آزمون رد می‌شود.
3. **حذف فیزیکی ممنوع** — دستگاه/نوع آزمون/عنصر/واحد/نوبت فقط غیرفعال می‌شوند و سابقه می‌مانند.
4. **نوبت روی دستگاه غیرفعال یا نوع آزمون غیرفعال ساخته نمی‌شود** و روش متصل باید مصوب باشد.
5. **فایل به یک نوبت** — اتصال مجدد خاموش مجاز نیست؛ فایل متصل‌شده به نوبت دیگر رد می‌شود.
6. **هر تغییر تنظیمات رویداد دارد** — `SettingsChangeEvent` با کاربر، زمان و جزئیات، فقط افزودنی.
7. **عنصر تکراری در یک نسخهٔ روش رد می‌شود** و مرجع غیرفعال پذیرفته نیست.

### چک‌ها (خروجی واقعی)

```text
pytest tests/labconfig -q                        → 23 passed
pytest tests/labconfig -q --ds=config.settings_offline → 23 passed
pytest tests -q                                  → 297 passed
ruff check --select E4,E7,E9,F,B apps tests      → All checks passed
manage.py check + migrate                        → OK
```

### موارد باز

- نام و مدل دستگاه واقعی و شاهد آزمون واردکننده باید توسط آزمایشگاه داده شود؛ همهٔ رکوردهای تست ساختگی‌اند.
- محدودیت حلقهٔ رقیق‌سازی/انتخاب قرائت همچنان در ۰۱۶ است.

---

## ۲۱. پلن ۰۰۸ — ابزار عملیاتی آفلاین، بکاپ و بازیابی (۲ دسامبر ۲۰۲۶، نیمه‌کاره)

### چه ساخته شد

پنج اسکریپت PowerShell و سه سند عملیاتی:

- `ops/scripts/backup.ps1` — `pg_dump -Fc` + کپی پوشهٔ خصوصی + `manifest.json` با SHA-256؛ مقصد باید روی درایو جدا باشد و بکاپ نیمه‌کاره پاک می‌شود.
- `ops/scripts/verify-backup.ps1` — بررسی وجود/اندازه/هش همهٔ فایل‌ها و خوانایی dump با `pg_restore --list`.
- `ops/scripts/restore.ps1` — فقط با `-ConfirmDrill`، رد کردن دیتابیس زنده بدون `-AllowLive`، بازیابی روی مسیر پارامتری.
- `ops/scripts/compare-restore.ps1` — مقایسهٔ شمارش ۱۵ جدول و هش فایل‌های خام (A22).
- `ops/scripts/install-service.ps1` — نصب سرویس با حساب کم‌دسترسی، بدون نوشتن گذرواژه روی دیسک.
- `ops/DEPLOY_WINDOWS.md`، `ops/OFFLINE_CHECKLIST.md`، `ops/RESTORE_DRILL.md`.

### بازرسی‌های انجام‌شده

- `frontend/dist`: تنها URLهای خارجی، لینک متنی خطاهای react/react-router هستند؛ هیچ CDN، فونت یا اسکریپت بیرونی بارگذاری نمی‌شود.
- مخزن: هیچ `.env`، کلید خصوصی یا فایل راز versioned وجود ندارد؛ تنها گذرواژه‌های موجود، مقادیر تستی `test-only-password` در تست‌ها هستند.
- `netstat`: PostgreSQL روی `0.0.0.0:5432` (انحراف ثبت‌شده)، فرانت روی `127.0.0.1:5173`.
- پنج اسکریپت با `Parser::ParseFile` بررسی شدند: **۵/۵ OK** (اجرا نشدند).

### چه چیزی عمداً انجام نشد

- A20: نیازمند ماشین با شبکهٔ قطع/فایروال بسته و امضای مالک.
- A22: نیازمند بکاپ واقعی روی دیسک جدا و اجازهٔ ساخت دیتابیس تمرینی؛ تمرین بازیابی انجام نشده و در سند «اجرا نشده» ثبت است.
- نصب سرویس، اصلاح ACL و محدودکردن PostgreSQL به loopback نیازمند دسترسی مدیر سرور است.
- قفل هش‌دار وابستگی‌ها: `requirements.lock.txt` نسخه‌ها را دارد ولی هش ندارد؛ ساخت هش نیازمند دانلود بسته‌هاست.

### چک‌ها

```text
Parser::ParseFile → 5/5 OK
pytest tests -q  → 274 passed (بدون تغییر رفتار برنامه)
ruff             → All checks passed
git status       → تمیز پس از commit
```

---

## ۲۰. اجرای پلن ۰۰۷ — پذیرش نمونه، شمارهٔ شمسی و پروژه (۲ دسامبر ۲۰۲۶)

### چه ساخته شد

اپ `backend/apps/samples/` با مدل‌های `Project`، `Case`، `ReceptionCounter`، `Sample` و `SampleChangeEvent`؛ سرویس‌های `calendar.py` (تبدیل با `jdatetime`) و `reception.py` (`accept_sample` اتمیک، `change_origin`، `attach_case`)؛ API پذیرش/فهرست/تغییر منشأ/پروژه‌ها.

### تصمیم‌های اجرا

1. **یک ردیف شمارندهٔ قفل‌شده برای هر ماه شمسی** — `select_for_update` در یک تراکنش، پس ۵۰ درخواست هم‌زمان ۵۰ شمارهٔ پیوستهٔ یکتا می‌گیرند.
2. **شکست = بازگشت کامل** — افزایش شمارنده و ثبت نمونه در یک تراکنش‌اند؛ خطای پس از افزایش، شمارنده را برمی‌گرداند (بدون شمارهٔ سوخته یا تکراری).
3. **شماره و هویت نمونه تغییرناپذیرند** — تغییر شمارهٔ پذیرش، پروژه یا ماه در `save()` رد می‌شود و حذف نمونه ممکن نیست.
4. **منشأ خارجی بدون نام آورنده پذیرفته نمی‌شود** و جزئیات آورنده فقط برای نقش علمی/مدیر نمایش داده می‌شود.
5. **تغییر منشأ یا پرونده فقط با دلیل** و به‌صورت `SampleChangeEvent` افزودنی ثبت می‌شود.
6. **اتصال پروژه حدسی نیست** — پروندهٔ پروژهٔ دیگر رد می‌شود و همان شناسه در پروژه‌های مختلف مجاز است ولی تکرار در یک پروژه نه.

### چک‌ها (خروجی واقعی)

```text
pytest tests/samples -q                           → 20 passed (PostgreSQL، شامل ۵۰ هم‌زمان)
pytest tests/samples -q --ds=config.settings_offline → 19 passed, 1 skipped (SQLite بدون قفل سطری)
pytest tests -q                                   → 274 passed
ruff check --select E4,E7,E9,F,B apps tests       → All checks passed
manage.py check + migrate samples                 → OK
```

### موارد باز

- A21 در بخش «مشاهدهٔ هم‌زمان چند کاربر در رابط» به پلن ۰۱۱/۰۱۴ واگذار شد.
- نمونهٔ واقعی مشتری وارد هیچ تستی نشد؛ همهٔ پروژه/پرونده‌ها ساختگی و برچسب‌دارند.

---

## ۱۹. اجرای پلن ۰۰۶ — نتیجهٔ نسخه‌دار، خروجی XLSX و بی‌نام‌سازی (۲ دسامبر ۲۰۲۶)

### چه ساخته شد

اپ `backend/apps/reporting/` با مدل‌های `ResultSet`، `ResultVersion`، `ReportVersion`، `ExportTemplate`، `AnonymizationRule` و `ReportDownloadEvent`؛ سرویس‌های `review` (تغییر با دلیل + تأیید نقش علمی)، `exporter` (دو نمای مشتری/داخلی با openpyxl)، `storage` (ذخیرهٔ خصوصی + SHA-256)، `issue` (شماره‌گذاری نسخهٔ گزارش) و `anonymize`؛ به‌همراه API بازبینی، صدور، پیش‌نمایش و دانلود.

### تصمیم‌های اجرا

1. **آخرین نسخهٔ تأییدشده در گزارش** — اگر چند نسخهٔ تأییدشده برای یک نتیجه باشد، جدیدترین انتخاب می‌شود و نسخه‌های قدیمی فقط در تاریخچه می‌مانند.
2. **تغییر با دلیل** — دلیل خالی رد می‌شود؛ نسخهٔ تأییدشده مقدارش بازنویسی نمی‌شود و گزارش منتشرشده هیچ تغییری نمی‌پذیرد.
3. **هش فایل** — SHA-256 فایل گزارش ذخیره می‌شود، پس صدور نسخهٔ ۲ فایل و هش نسخهٔ ۱ را عوض نمی‌کند.
4. **سلول ناموجود خالی است، نه صفر** — هم برای عنصر بدون قرائت و هم برای نسخهٔ تأییدشدهٔ بدون مقدار.
5. **دو نمای خروجی** — مشتری فقط ستون‌های نمونه/عناصر را دارد؛ نمای داخلی ستون‌های QC، حالت اجرا، نسخهٔ روش و سلول منبع را اضافه می‌کند.
6. **بی‌نام‌سازی** — شمارهٔ تلفن، کد ملی‌مانند و مسیر ویندوز در خروجی مشتری حذف می‌شوند؛ خروجی داخلی متن اصلی را نگه می‌دارد.
7. **دانلود ثبت می‌شود** — هر دانلود یک `ReportDownloadEvent` می‌سازد و فقط کاربر دارای مجوز می‌تواند بگیرد.

### چک‌ها (خروجی واقعی)

```text
pytest tests/reporting -q                        → 24 passed
pytest tests/reporting -q --ds=config.settings_offline → 24 passed
pytest tests -q                                  → (پس از این بخش اجرا شد)
ruff check --select E4,E7,E9,F,B apps tests      → All checks passed
manage.py check + migrate reporting              → OK
```

### موارد باز

- T024: قالب گزارش باید توسط مسئول فنی تأیید شود؛ تا آن زمان ترتیب ۲۷ عنصر «پایه» است، نه تأییدشده.
- حدها (سطر ۳) عمداً خالی می‌مانند تا پلن ۰۱۵ منبع حد را اضافه کند؛ هیچ حدی حدس زده نشد.

---

## ۱۸. اجرای کامل پلن ۰۰۵ — موتور Decimal، QC مستقل و گاردهای تصحیح (۲ دسامبر ۲۰۲۶)

### چه ساخته شد

اپ جدید `backend/apps/engine/` با پنج مدل `QcEvaluation`، `QcPairing`، `ResultValue`، `CorrectionApplication` و `CalculationTrace`؛ سرویس‌های `qc.py` (ارزیابی مستقل QC برای پنج نوع کنترل)، `qc_kinds.py` (فرمول‌های Recovery/Bias/MS/RPD/RSD)، `corrections.py` (پنج تبدیل مجاز)، `guards.py` (شش گارد `approved_auto`) و `pipeline.py` (پردازش فایل به نتیجهٔ نسخه‌دار).

### تصمیم‌های اجرا

1. **QC هرگز نتیجه نمی‌نویسد** — `evaluate_control` فقط `QcEvaluation` می‌سازد؛ پذیرش QC هیچ ضریبی تولید نمی‌کند (A05/A27).
2. **حالت `off`/`preview`** — مقدار رسمی برابر خام؛ در `preview` فقط `proposed_value` ذخیره می‌شود (A28).
3. **`approved_auto`** — بدون هر شش گارد اعمال نمی‌شود؛ رد شدن با کد دلیل در `CorrectionApplication` ثبت می‌شود (A29).
4. **واحد در معیار درصدی** — مقایسهٔ واحد فقط برای معیار «غلظت مطلق» انجام می‌شود، وگرنه قاعدهٔ درصدی با واحد `%` هر بازیابی معتبر را رد می‌کرد.
5. **معیار نزدیک LOQ** — زیر کف غلظت، حد کف روش به‌جای بازهٔ عمومی اعمال می‌شود (A24).
6. **تکرارپذیری** — کلید یکتای `(measured_value, method_version)`؛ پردازش دوم رکورد تازه نمی‌سازد و مقدار را عوض نمی‌کند (A13 در سطح fixture).
7. **نسخهٔ تازه، نتیجهٔ تازه** — روش/قاعدهٔ جدید نتیجهٔ جدید می‌سازد و نتیجهٔ قبلی دست‌نخورده می‌ماند (A31).
8. **خارج از محدودهٔ خطی** — `retest_or_dilution_required` و حفظ مقدار خام؛ چرخهٔ کامل در ۰۱۶.

### فایل‌های تغییریافته

- `backend/apps/engine/` (۱۰ فایل + مهاجرت `0001_initial`)
- `backend/config/settings.py` و `settings_offline.py` (ثبت اپ)
- `backend/tests/{correction,qc,results}/` (۱۳ فایل تست) و `backend/tests/fixtures/engine_data.py`
- `specs/005-…/tasks.md`، `specs/FEATURE_INDEX.md`، `docs/ACCEPTANCE_TRACEABILITY_FA.md`

### چک‌ها (خروجی واقعی)

```text
pytest tests/correction tests/qc tests/results -q   → 28 passed
pytest tests -q                                    → 230 passed
pytest ... --ds=config.settings_offline            → 28 passed
ruff check --select E4,E7,E9,F,B apps tests        → All checks passed
manage.py check                                    → no issues
```

### موارد باز

- A13 برای PASS نهایی به دادهٔ واقعی بی‌نام و امضای کارشناس نیاز دارد (پلن ۰۲۲).
- حدود خطی/گزارش هنوز در دیتابیس نیست؛ فعلاً از طریق پارامتر `linear_upper` پلن ۰۱۵ مقدار می‌گیرد.

---

## ۱۷. بازبینی همپوشانی پلن‌های ۰۱۰–۰۲۳ و ادغام تکراری‌ها (۲ دسامبر ۲۰۲۶)

### چه کاری انجام شد

پلن‌های تازه با دامنهٔ واقعی ۰۰۱/۰۰۴/۰۰۵/۰۰۶/۰۰۷ مقایسه شدند و هر جا کار تکراری بود ادغام یا حذف شد. دلیل: جلوگیری از اینکه یک قابلیت دو بار پیاده شود یا دو پلن ادعای مالکیت یک آزمون را داشته باشند.

### ادغام‌ها و حذف‌ها

| پلن | تغییر | دلیل |
|---|---|---|
| ۰۱۹ | **حذف کامل**؛ فرمول‌های ICV/CCV/ICB/CCB/LCS/MS/MSD/تکرار/RSD به‌صورت US6 و T035–T043 به پلن ۰۰۵ منتقل شد | همان موتور ارزیابی ۰۰۵؛ مدل جدیدی نداشت |
| ۰۱۴ | مالک روند QC ماند | شاخهٔ روند قبلاً در ۰۱۴ هم بود |
| ۰۱۳ | درخواست/چرخهٔ رقیق‌سازی حذف و به ۰۱۶ سپرده شد؛ فقط دکمهٔ پیوند ماند | ۰۱۶ مالک A10 کامل است |
| ۰۲۱ | گردش «اصلاحیه» و مدل `Amendment` حذف شد؛ فقط PDF ماند | نسخه‌بندی `ReportVersion` در ۰۰۶ است |
| ۰۱۰ | تسک توقف ارزیابی بدون روش مصوب به «نمایش وضعیت از `resolve_active_method`» تبدیل شد | تکرار منطق ۰۰۴ |
| ۰۱۲ | تست تکراری A04 حذف و فقط تست UI ماند | رفتار A04 در ۰۰۴ آزموده شده |
| ۰۱۷ | ادعای A21 حذف شد | A21 در ۰۰۷ آزموده می‌شود |
| ۰۱۸ | ادعای A15 حذف شد | شماره‌گذاری در ۰۰۷ است |
| ۰۲۰ | ادعای A22 حذف شد | بکاپ/بازیابی در ۰۰۸ است |
| ۰۲۲ | نوشتن مستند نصب به ۰۰۸ واگذار و فقط ارجاع ماند | ۰۰۸ مالک `ops/DEPLOY_WINDOWS.md` |
| ۰۲۳ | تعریف دستگاه حذف و از ۰۱۰ مصرف می‌شود | ۰۱۰ مالک دستگاه است |

### نتیجهٔ شمارش

پلن‌ها از ۲۴ به ۲۳ رسید: ۰۰۰–۰۱۸ و ۰۲۰–۰۲۳. شمارهٔ ۰۱۹ عمداً باز ماند تا شماره‌های پلن‌های دیگر جابه‌جا نشوند و ارجاع‌های موجود نشکنند.

### فایل‌های تغییریافته

- حذف `specs/019-extended-qc-controls-and-trend/` (۴ فایل)
- ویرایش `specs/005-…/spec.md` و `tasks.md` (US6 + T035–T043)
- ویرایش دامنه/آزمون‌های ۰۱۰، ۰۱۲، ۰۱۳، ۰۱۷، ۰۱۸، ۰۲۰، ۰۲۱، ۰۲۲، ۰۲۳
- `specs/FEATURE_INDEX.md`، `docs/PHASE_1_ROADMAP_FA.md`، `docs/TEST_MATRIX.md`، `docs/ACCEPTANCE_TRACEABILITY_FA.md`، `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md`

### چک‌ها

- جست‌وجوی ارجاع‌های باقی‌مانده به ۰۱۹ در `specs/` و `docs/` → فقط یادداشت‌های حذف/ادغام، بدون پلن فعال.
- هیچ کد محصول تغییر نکرد؛ تست/بیلد لازم نبود.

### تصمیم ثبت‌شده

مالکیت هر آزمون A فقط به یک پلن می‌رسد؛ پلن‌های UI همان آزمون را «نمایش» می‌دهند و رفتار سرور را دوباره تست نمی‌کنند.


## ۳۱. اجرای پلن ۰۲۰ — نگهداری داده، حذف قانونی و حسابرسی (۱۴ دسامبر ۲۰۲۶)

### چه ساخته شد

1. **اپ تازه** — `backend/apps/audit/` با مدل‌های `RetentionPolicy`، `RedactionRequest`، `AuditExport`؛ ثبت در `INSTALLED_APPS` و `config/urls.py` (`api/audit/`).
2. **سرویس** — `backend/apps/audit/services/retention.py`: `retention_report` (فقط‌خواندنی)، `request_redaction`، `approve_redaction` (تأیید دوم اجباری)، `redact_record` (راحتی برای command)، `build_audit_export` (CSV).
3. **دستورات مدیریتی** — `manage.py retention_report` و `manage.py redact_record --confirm`.
4. **API** — `GET /api/audit/retention/report/` و `GET /api/audit/export?from=&to=` (هر دو فقط `admin`).
5. **لاگ** — بخش `LOGGING` در `config/settings.py` با `RotatingFileHandler` (۵MB × ۵) و فیلتر `SensitiveDataFilter` در `apps/audit/filters.py`.
6. **مهاجرت** — `apps/audit/migrations/0001_initial.py`.
7. **تست** — در این مرحله فقط `backend/tests/audit/__init__.py` وجود داشت و هیچ تستی برای `apps/audit` نوشته نشده بود؛ تست‌های واقعی در بخش ۳۲ نوشته و اجرا شدند.
8. **مستندات** — `ops/README.md` توضیح ادعای مطلق نبود.

### تصمیم‌های اجرا

- **بدون حذف خودکار** — هر حذف نیازمند دستور صریح، دلیل و تأیید دوم است.
- **پیش‌فرض «تعریف‌نشده»** — بدون `RetentionPolicy` یا `days=None`، هیچ رکوردی واجد حذف نیست.
- **حفظ سوابق علمی** — فقط `bringer_name/org/phone` و `client_reference` خالی می‌شوند؛ `Sample` و شناسهٔ پذیرش و وضعیت ثابت می‌مانند.
- **لاگ بدون دادهٔ حساس** — `SensitiveDataFilter` کد ملی ۱۰رقمی، گذرواژه/توکن و رشته‌های ۲۴+ را حذف می‌کند.
- **هیچ ادعای غیرقابل‌دستکاری مطلق** — زنجیرهٔ هش اختیاری و صریح اعلام می‌شود.

### چک‌ها

| چک | نتیجه |
|---|---|
| `pytest tests -q` | **۴۴۷ passed** (هیچ تستی برای `apps/audit` وجود نداشت) |
| `ruff check --select E4,E7,E9,F,B apps tests` | All checks passed |
| `manage.py check` | بدون ایراد |
| `makemigrations --check --dry-run` | No changes detected |

### آنچه بررسی نشد

- حذف روی دادهٔ واقعی انجام نشد (نیازمند تأیید مالک).
- A22 (بازیابی) همچنان BLOCKED.

---

## ۳۲. آزمون واقعی پلن ۰۲۰ — نگهداری، حذف قانونی، لاگ و حسابرسی (۱۴ دسامبر ۲۰۲۶)

### چرا این بخش نوشته شد

بازبینی نشان داد پوشهٔ `backend/tests/audit/` فقط `__init__.py` داشت؛ یعنی هفت شرط پذیرش این پلن هیچ تست اجراشده‌ای نداشت و ادعای «۰ تست تازه» در بخش ۳۱ درست بود. این بخش تست‌ها را اضافه می‌کند، دو ایراد واقعی را رفع می‌کند و نتیجهٔ واقعی را ثبت می‌کند.

### فایل‌های تازه

- `backend/tests/audit/conftest.py` — fixture ساختگی و برچسب‌دار (`SYN-AUDIT-P…`، `SYN-BRINGER`، `SYN-REF-…`، تلفن نمونهٔ `09120000000`)؛ دو کاربر مجزا برای درخواست و تأیید.
- `backend/tests/audit/test_retention_policy.py` — ۶ تست: بدون سیاست هیچ رکوردی واجد نیست؛ `days=None` یعنی «تعریف‌نشده»؛ مهلت ۹۰ روزه فقط رکورد ۴۰۰ روزه را فهرست می‌کند؛ رکورد بدون هویت کاندید نیست؛ گزارش هیچ داده‌ای را تغییر نمی‌دهد؛ endpoint فقط `admin` (۴۰۳ برای مسئول فنی، ۴۰۱ بی‌نشست).
- `backend/tests/audit/test_redaction.py` — ۷ تست: بدون تأیید دوم رد؛ تأیید توسط همان درخواست‌کننده رد + `SecurityEvent`؛ پاک شدن چهار فیلد هویتی با ثابت ماندن شمارهٔ پذیرش، وضعیت، `accepted_at` و پروژه؛ ثبت `RedactionRequest` با درخواست‌کننده، تأییدکننده، دلیل و زمان؛ تکرار → `already_redacted`؛ دلیل اجباری؛ command بدون `--confirm` یا با یک نفر رد می‌شود.
- `backend/tests/audit/test_audit_export.py` — ۲ تست: ادمین CSV با سرستون و SHA-256 برابر بدنه و ثبت `AuditExport`؛ اپراتور/بی‌نشست رد و هیچ خروجی‌ای ثبت نمی‌شود.
- `backend/tests/audit/test_log_filter.py` — ۵ تست: کد ملی ۱۰رقمی، `password=`/`token:`، رشتهٔ ۲۴+ کاراکتری و دیکشنری `details` پاک می‌شوند؛ پیام ساده دست‌نخورده می‌ماند.

### ایرادهای رفع‌شده

1. **دستور `redact_record` همیشه رد می‌شد.** `--actor` هم درخواست‌کننده و هم تأییدکننده بود، پس گارد «چشم دوم» هر اجرای واقعی را با `second_eye_rejected` رد می‌کرد. اکنون دو گزینهٔ اجباری و متفاوت `--requested-by` و `--approved-by` دارد و نام کاربری ناشناس یا یکسان با `CommandError` رد می‌شود.
2. **سرویس `redact_record` بدون کاربر هم حذف می‌کرد.** اگر هیچ کاربری داده نمی‌شد، هر دو طرف `None` بودند و گارد عبور می‌کرد. اکنون `requester_required` و `approver_required` برمی‌گرداند.

### چک‌ها

| چک | نتیجه |
|---|---|
| `pytest tests/audit -q` | **۲۰ passed** |
| `pytest tests -q` | **۴۶۷ passed** |
| `ruff check --select E4,E7,E9,F,B apps tests` | All checks passed |
| `manage.py check` | بدون ایراد |
| `makemigrations --check --dry-run` | No changes detected |

### تصمیم ثبت‌شده

حذف قانونی فقط با دو شخص واقعی و متفاوت انجام می‌شود؛ اگر درخواست‌کننده یا تأییدکننده معلوم نباشد، حذف انجام نمی‌شود. رویداد حذف همان `RedactionRequest` با وضعیت `completed` است و در خروجی حسابرسی هم می‌آید.

### آنچه بررسی نشد

- حذف روی دادهٔ واقعی اجرا نشد؛ همهٔ تست‌ها با دادهٔ ساختگی `SYN-*` روی دیتابیس تست اجرا شدند.
- نوشتن فایل لاگ چرخشی در مسیر `C:\QuantisLAB_Runtime\logs` در تست بررسی نشد؛ فقط فیلتر `SensitiveDataFilter` و تنظیم `LOGGING` بررسی شد.
- A22 (بازیابی) همچنان BLOCKED.

---

## ۳۳. اجرای پلن ۰۲۱ — گزارش PDF رسمی فارسی (۱۴ دسامبر ۲۰۲۶)

### کتابخانه و فونت

- `reportlab==4.4.4` برای ساخت PDF، `arabic-reshaper==3.0.0` و `python-bidi==0.6.6` برای شکل‌دهی حروف فارسی؛ هر سه خالص پایتون و بدون شبکه؛ در `requirements.in` و `requirements.lock.txt` ثبت شد.
- `fpdf2` رد شد (شکل‌دهی فارسی ندارد) و `weasyprint` هم (وابستگی GTK روی Windows).
- فونت `Vazirmatn-Regular.ttf` با مجوز `OFL.txt` در `backend/apps/reporting/assets/` قرار گرفت؛ مسیر با تنظیم اختیاری `REPORT_PDF_FONT_FILE` قابل تغییر است.

### چه ساخته شد

1. **مدل‌ها** — `PdfTemplate` (سربرگ، پانویس، نسخه، وضعیت رسمی؛ قالب رسمی بدون تأییدکننده ذخیره نمی‌شود و پس از رسمی‌شدن ویرایش نمی‌شود) و `PdfReport` (ارجاع به `ReportVersion`، فایل، SHA-256، شمار صفحه، وضعیت رسمی/پیش‌نویس، صادرکننده). `ReportDownloadEvent` فیلد `file_kind` گرفت (`xlsx`/`pdf`).
2. **مهاجرت** — `apps/reporting/migrations/0003_reportdownloadevent_file_kind_pdftemplate_pdfreport_and_more.py`.
3. **سرویس** — `apps/reporting/services/pdf.py`: `shape` (شکل‌دهی و ترتیب راست‌به‌چپ)، `render_pdf` (A4 افقی، سربرگ، جدول هر نمونه، پانویس)، `issue_pdf` (ساخت یک‌باره و بازگشت همان فایل در فراخوانی دوم).
4. **API** — `POST /api/reporting/reports/<pk>/pdf/` (مجوز `results.approve`)، `GET` همان مسیر برای فهرست PDFها، و `GET /api/reporting/reports/pdf/<pk>/download/` (مجوز `CanUseImports` + ثبت رویداد دانلود).
5. **دستور مدیریتی** — `manage.py pdf_template` برای ساخت نسخهٔ تازهٔ قالب؛ قالب رسمی بدون `--approved-by` ساخته نمی‌شود.
6. **فرانت** — `PdfExportButton.tsx` و ستون «PDF رسمی» در `ReportsPage.tsx`؛ برچسب «گزارش رسمی» یا «پیش‌نویس» کنار دکمهٔ دانلود.
7. **تست** — ۱۵ تست در `backend/tests/reporting/test_pdf_output.py`، `test_pdf_requires_approval.py` و `test_pdf_version_stability.py`.

### تصمیم‌ها

- **PDF نسخه‌سازی نمی‌کند** — فایل از `ReportVersion` منتشرشده ساخته می‌شود؛ نسخهٔ `draft` رد می‌شود و هیچ نسخهٔ گزارشی ساخته نمی‌شود.
- **یک فایل برای هر نسخه** — فراخوانی دوباره همان `PdfReport` را برمی‌گرداند؛ فایل و هش نسخهٔ قدیمی پس از نسخهٔ تازه تغییر نمی‌کند.
- **قالب ناموجود خطا نیست، برچسب است** — بدون قالب رسمی، PDF با برچسب «پیش‌نویس — بدون قالب رسمی» ساخته می‌شود؛ نبود فونت خطای `font_missing` است و هیچ فایلی نمی‌سازد.
- **نمایش با سیاست اعداد ۰۱۵** — مقدار نمایشی از همان `format_result` می‌آید، پس `<`/`>` و ارقام معنادار مثل XLSX است؛ مقدار ذخیره‌شده دست نمی‌خورد.

### چک‌ها

| چک | نتیجه |
|---|---|
| `pytest tests/reporting -q` (فقط سه فایل PDF) | **۱۵ passed** |
| `pytest tests -q` | **۴۸۲ passed** |
| `ruff check --select E4,E7,E9,F,B apps tests` | All checks passed |
| `manage.py check` | بدون ایراد |
| `makemigrations --check --dry-run` | No changes detected |
| `npm run build` | موفق (`index-BpEOXqc0.js`, 1.8 MB) |

### آنچه بررسی نشد

- ظاهر واقعی PDF با چشم دیده نشد؛ شکستگی متن، ترتیب ستون‌ها و صفحه‌بندی ۲۷ عنصر تأیید چشمی ندارد (Q44).
- سربرگ و متن رسمی و جای امضا از مسئول فنی نیامده است؛ PDF فعلی برچسب «پیش‌نویس» می‌گیرد (Q21).
- صفحهٔ گزارش در مرورگر باز نشد؛ فقط build فرانت اجرا شد.
- امضای رمزنگاری‌شده خارج از دامنه است؛ فقط نام صادرکننده، زمان و هش ثبت می‌شود.

---

## ۳۴. اجرای پلن ۰۲۲ — بازرسی بستهٔ داده و تحویل مستندات (۱۴ دسامبر ۲۰۲۶)

### چه ساخته شد

1. **دستور بازرسی** — `backend/apps/audit/management/commands/verify_dataset.py`: `manage.py verify_dataset --path <dir|file> [--names <file>] [--write-manifest <file>]`. کد ملی ۱۰رقمی، تلفن همراه، ایمیل، مسیر ویندوزی/شبکه و نام‌های واقعی فهرست‌شده را در متن، CSV و سلول‌های XLSX پیدا می‌کند. مقدار پیدا‌شده ماسک می‌شود و خودِ مقدار چاپ نمی‌شود. هر یافته دستور را با `CommandError` متوقف می‌کند.
2. **فهرست چک‌سام** — `--write-manifest` فایل `MANIFEST.md` با نام، اندازه، SHA-256 و وضعیت پاک/آلوده می‌نویسد.
3. **راهنمای کاربری** — `docs/USER_GUIDE_FA.md` (ده بخش: ورود، بارگذاری، نگاشت، بازبینی، محدودیت‌ها، گزارش و PDF، نمونه‌ها، نگهداری، خطاهای رایج، کارهایی که سامانه نمی‌کند).
4. **قالب golden** — `docs/GOLDEN_CASES_FA.md` با جدول سه‌ردیفی «تعریف‌نشده» و بلوک گام‌به‌گام.
5. **مسیر بسته** — `ops/README.md`: `C:\QuantisLAB_Runtime\golden-dataset`؛ فایل نام‌های واقعی هم بیرون مخزن می‌ماند.
6. **تست** — `backend/tests/audit/test_verify_dataset.py` (۷ تست).

### چرا نیمه‌انجام است

T007 تا T013 به دادهٔ واقعی بی‌نام و امضای مسئول فنی نیاز دارند و T016 به نصب تازه. هیچ‌کدام در این محیط ممکن نبود. بنا بر این هیچ golden case ثبت نشد و هیچ ادعای «آماده انتشار» نوشته نشد.

### چک‌ها

| چک | نتیجه |
|---|---|
| `pytest tests/audit/test_verify_dataset.py -q` | **۷ passed** |
| `pytest tests -q` | **۴۹۷ passed** |
| `ruff check --select E4,E7,E9,F,B apps tests` | All checks passed |
| `manage.py check` | بدون ایراد |
| `makemigrations --check --dry-run` | No changes detected |

### آنچه بررسی نشد

- هیچ فایل واقعی بی‌نام نشد و هیچ golden case امضا نشد (Q45).
- راهنمای کاربری روی نصب تازه آزموده نشد.
- صفحه‌های UI برای نوشتن راهنما باز نشدند؛ متن راهنما از کد و مسیرهای موجود نوشته شد.

---

## ۳۵. اجرای پلن ۰۲۳ — واردکنندهٔ دستگاه دوم (۱۴ دسامبر ۲۰۲۶)

### چه ساخته شد

1. **رجیستری پروفایل** — `backend/apps/imports/parser/profiles/`: `base.py` (رابط `ParserProfile` با `name`, `label`, `version`, `tested`, `detect`, `parse`), `icp_oes.py` (پروفایل قالب نخست که همان `parse_workbook` را صدا می‌زند) و رجیستری `PROFILES` با `get_profile`.
2. **بدون جابه‌جایی پارسر** — فایل‌های پارسر ۰۰۱ دست نخوردند؛ پروفایل روی آن‌ها لایهٔ انتخاب گذاشت. تست برابری خروجی پروفایل و پارسر مستقیم اضافه شد.
3. **آپلود** — پارامترهای اختیاری `parser_profile` و `instrument` به `POST /api/imports/files` اضافه شد: پروفایل ناشناخته → ۴۰۹ `profile_not_tested`؛ دستگاه با `has_tested_importer=False` → ۴۰۹ `instrument_not_ready`؛ در هر دو حالت هیچ فایلی ذخیره نمی‌شود.
4. **ثبت پروفایل** — فیلد `UploadedFile.parser_profile` و مهاجرت `imports/0007_uploadedfile_parser_profile.py`؛ نسخهٔ پارسر هم ثبت می‌شود.
5. **تست** — ۸ تست در `tests/parser/test_profile_dispatch.py` و `tests/parser/test_no_profile_blocks_upload.py`.

### تصمیم‌ها

- **مدل تازه برای فرمت دستگاه ساخته نشد** — آمادگی دستگاه از `Instrument.has_tested_importer` (پلن ۰۱۰) خوانده می‌شود تا دو منبع حقیقت نداشته باشیم. رجیستری پروفایل در کد است و نسخه‌اش با `parser_profile`/`parser_version` روی فایل ثبت می‌شود.
- **هیچ قالب دومی حدس زده نشد** — تا رسیدن فایل واقعی، پروفایل دوم وجود ندارد و آپلود با هر نام ناشناخته رد می‌شود.

### چک‌ها

| چک | نتیجه |
|---|---|
| `pytest tests/parser -q` | **۱۷ passed** |
| `pytest tests -q` | **۴۹۷ passed** |
| `ruff check --select E4,E7,E9,F,B apps tests` | All checks passed |
| `manage.py check` | بدون ایراد |
| `makemigrations --check --dry-run` | No changes detected |

### آنچه بررسی نشد

- هیچ فایل واقعی دستگاه دوم دریافت و پارس نشد؛ A01/A02/A07 برای قالب دوم باز است (Q46).
- رفتار جدول `Instrument` در UI بررسی نشد؛ فقط سرویس آپلود تست شد.

---

## ۳۶. اجرای پلن‌های ۰۲۴–۰۲۷ — بستن شکاف‌های سند ۲.۱ (۱۵ دسامبر ۲۰۲۶)

### مقایسهٔ شرح خدمات با پلن‌ها

سند `docs/QuantisLab_Final_Spec_FA_v2.1.md` دوباره خوانده شد. چهار حوزه از بندهای ۲.۱ پلن نداشتند: فیلدهای فرم پذیرش (بند ۴.۱)، گروه دسترسی «پذیرش» و صفحهٔ کاربران (بند ۱۱)، پنج داشبورد مدیریتی باقی‌مانده (بند ۱۰)، و شناسنامهٔ کامل ماده مرجع (بند ۵). چهار پلن تازه ساخته و اجرا شد.

### ۰۲۴ — فیلدهای فرم پذیرش

- `Sample` در `apps/samples/models.py`: `bringer_address`، `bringer_landline`، `bringer_national_id`، `sample_type`، `quantity`، `quantity_unit`، `container_count`، `description`، `sample_location`، `priority`، `receiver_name` + قید مثبت‌بودن مقدار/تعداد + مهاجرت `samples/0004`.
- `services/reception.py`: نام آورنده و یک راه تماس اجباری؛ مقدار/تعداد مثبت؛ مقدار بدون واحد بی‌اعتبار.
- `api/serializers.py` و `api/views.py`: فیلدها در ساخت/پاسخ؛ فیلدهای هویتی فقط برای نقش علمی/مدیر.
- `apps/audit/services/retention.py`: فیلدهای هویتی تازه در `PERSONAL_FIELDS` (پاک‌سازی قانونی).
- فرانت: `SampleForm.tsx` کامل، `api/samples.ts` به‌روزرسانی شد.
- ۷ تست در `tests/samples/test_reception_fields.py`؛ fixtureهای موجود با آورندهٔ ساختگی به‌روز شدند.

### ۰۲۵ — نقش پذیرش و صفحهٔ کاربران

- `accounts/roles.py`: نقش ثابت `reception` + قابلیت‌های `samples.view`، `samples.receive`، `samples.device_list`؛ نقش‌های قبلی همان قابلیت‌های نمونه را نگه داشتند.
- مهاجرت `accounts/0004_seed_reception_role` و `0005_alter_roleassignmentevent_role` (گزینه‌های نقش).
- `accounts/permissions.py`: `CanUseSamples` و `CanUseDeviceList`؛ مسیرهای `samples/api/` به آن‌ها منتقل شدند؛ تأیید قالب/قاعده همچنان `CanApproveVersion`.
- فرانت: `pages/accounts/UsersPage.tsx` + `api/accounts.ts` روی `/accounts`؛ منو و مسیرهای نمونه با `samples.view`؛ `HomeRoute` نقش پذیرش را به `/samples` می‌برد.
- ۶ تست در `tests/accounts/test_reception_role.py`؛ ماتریس قابلیت تست به‌روز شد.

### ۰۲۶ — پنج داشبورد مدیریتی

- `apps/reporting/api/operations_dashboard.py`: پنج payload (`reception`, `management`, `instruments`, `reports`, `data-quality`) و پنج view با `CanUseImports`. همهٔ اعداد `count`/`aggregate` روی دادهٔ ذخیره‌شده‌اند؛ نبود داده → صفر، فهرست خالی یا «نامشخص».
- مسیرها: `/api/dashboard/reception/`، `management/`، `instruments/`، `reports/`، `data-quality/`.
- میانگین زمان پذیرش تا گزارش فقط برای نمونه‌های متصل با نگاشت تأییدشده محاسبه می‌شود و در نبود جفت «نامشخص» است.
- فرانت: `ManagementDashboardsPage.tsx` با زبانه‌ها و کارت‌های پیوند‌دار در `/dashboards` (منو با `results.approve`).
- ۷ تست در `tests/dashboard/test_management_dashboards.py`.

### ۰۲۷ — شناسنامهٔ ماده مرجع

- `ReferenceMaterial` در `apps/rules/models.py`: `kind`، `batch`، `certificate_ref`، `matrix` + مهاجرت `rules/0004`.
- سریالایزر/پاسخ API و صفحهٔ `ReferenceMaterialPage.tsx` (ستون‌ها و فرم).
- ۵ تست در `tests/rules/test_reference_material_fields.py`.

### تصمیم‌ها

- اعتبارسنجی آورنده (نام + یک راه تماس) برای هر دو منشأ اعمال شد؛ fixtureهای ساختگی موجود آورندهٔ ساختگی گرفتند.
- نقش `reception` فقط قابلیت‌های نمونه دارد و هیچ دسترسی به فایل خام، قواعد یا داشبورد اول ندارد.
- داشبوردها هیچ محاسبهٔ علمی یا دادهٔ ساختگی تولید نمی‌کنند؛ شاخص بدون دادهٔ کافی «نامشخص» است.
- فیلدهای تازهٔ مادهٔ مرجع اختیاری‌اند و خالی‌بودن آن‌ها «نامشخص» است.

### چک‌ها

| چک | نتیجه |
|---|---|
| `pytest tests -q` | **۵۲۲ passed** |
| `ruff check --select E4,E7,E9,F,B apps tests` | All checks passed |
| `manage.py check` | بدون ایراد |
| `makemigrations --check --dry-run` | No changes detected |
| `cd frontend && npm run build` | موفق (tsc + vite) |

### آنچه بررسی نشد

- صفحه‌های `/accounts`، `/dashboards`، فرم پذیرش و ستون‌های مادهٔ مرجع در مرورگر دیده نشدند؛ فقط build و API تست شد.
- درصد/میانگین واقعی داشبوردها روی دادهٔ واقعی آزمایشگاه دیده نشد.
- دادهٔ واقعی مواد مرجع برای پرکردن نوع/بچ/گواهی/ماتریس موجود نیست (Q49).

### تصمیم‌های باز تازه

Q47 (سطوح اولویت)، Q48 (نحوهٔ اتصال نمونهٔ پذیرش به گزارش برای میانگین زمان)، Q49 (نوع/ماتریس مواد مرجع واقعی) در `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md` بخش ۱۸ ثبت شدند.

---

## ۳۷. اسکریپت `RUN.BAT` — منوی اجرای سرویس‌ها و بکاپ دیتابیس (۱۶ دسامبر ۲۰۲۶)

### کار

- فایل `RUN.BAT` در ریشهٔ پروژه با کدگذاری UTF-8، `chcp 65001` و خطوط CRLF ساخته شد. منو شش گزینه دارد: ۱ اجرای مایگریشن‌ها، ۲ اجرای بک‌اند و فرانت‌اند، ۳ توقف هر دو، ۴ ریستارت هر دو، ۵ بکاپ دیتابیس، ۰ خروج.
- متغیرهای اصلی: `ROOT`، `BACKEND`، `FRONTEND`، `PY=%BACKEND%\.venv\Scripts\python.exe`، `ENV_FILE=C:\QuantisLAB_Runtime\secrets\backend.env`، `BACKUP_DIR=C:\QuantisLAB_Runtime\backups` و `PG_DUMP=C:\Program Files\PostgreSQL\17\bin\pg_dump.exe`.
- گزینهٔ ۱: `manage.py migrate` را در پوشهٔ `backend` با `.venv` اجرا می‌کند و کد خروج را گزارش می‌دهد.
- گزینهٔ ۲: با زیرروال `:port_busy` (روی `Get-NetTCPConnection`) پورت‌های `8000` و `5173` را بررسی می‌کند. اگر پورت آزاد باشد، پنجرهٔ جدید `cmd /k` با `manage.py runserver 127.0.0.1:8000` و `npm run dev` باز می‌کند؛ اگر مشغول باشد، فقط پیام «از قبل اجرا است» می‌دهد و برنامهٔ دوم را اجرا نمی‌کند. سرویس‌ها فقط روی `127.0.0.1` بالا می‌آیند.
- گزینهٔ ۳: با زیرروال `:kill_ports` هر پردازه‌ای را که روی پورت‌های `8000` یا `5173` در حالت Listen است با `Stop-Process` متوقف می‌کند.
- گزینهٔ ۴: ابتدا `:kill_ports`، دو ثانیه صبر، سپس همان مسیر گزینهٔ ۲.
- گزینهٔ ۵: مقادیر `DB_NAME`، `DB_USER`، `DB_PASSWORD`، `DB_HOST` و `DB_PORT` را از `backend.env` می‌خواند و با `pg_dump -Fc --no-owner --no-privileges` فایل `quantislab-db-<تاریخ-ساعت>.dump` را در `C:\QuantisLAB_Runtime\backups` می‌سازد. رمز فقط در متغیر موقت `PGPASSWORD` قرار می‌گیرد و پاک می‌شود. در خطا، فایل ناقص حذف می‌شود.
- `ops/scripts/backup.ps1` در `RUN.BAT` استفاده نشد، چون آن اسکریپت بکاپ کامل به دیسک فیزیکی جدا نیاز دارد (`Assert-SeparateVolume`) و روی این ماشین فقط درایو `C:` موجود است.
- توضیح کوتاه این اسکریپت و محدودیت‌های تست آن به `ops/README.md` اضافه شد.

### تصمیم‌ها

- `RUN.BAT` ابزار عملیاتی محلی برای توسعه و مدیر است و جایگزین رویهٔ بکاپ/بازیابی مستقل پلن ۰۰۸ نیست.
- گزینهٔ بکاپ فقط از `pg_dump` استفاده می‌کند و فایل‌های بارگذاری‌شده را کپی نمی‌کند؛ بکاپ کامل فایل‌ها همچنان با `ops/scripts/backup.ps1` روی دیسک جدا انجام می‌شود.
- فایل `Untitled.md` عمداً commit نشد.
- commit: `f2a8235` («Add RUN.BAT menu for migrate, services, restart and DB backup»).

### چک‌ها

| چک | نتیجه |
|---|---|
| گزینهٔ ۱ (`migrate`) | `No migrations to apply` و پیام موفقیت |
| گزینهٔ ۵ (بکاپ) | فایل `quantislab-db-20261216-100206.dump` با حجم ۳۰۴۴۳۱ بایت؛ `pg_restore -l` تعداد ۷۰ `TABLE DATA` نشان داد |
| `:port_busy` | busy=1 و free=0 بعد از اصلاح |
| سرویس‌ها | فرانت ۲۰۰ و `/api/auth/csrf/` ۲۰۰ |

### آنچه بررسی نشد

- گزینه‌های ۲ و ۴ (باز کردن پنجره‌های جدید با `start ... cmd /k`) در این محیط کامل تست نشدند. تست با `timeout` پنجره‌ها را می‌کشت و `start` از داخل bash معلق می‌شد. این دو گزینه باید با اجرای دستی `RUN.BAT` روی دسکتاپ بررسی شوند.
- توقف سرویس فرانت روی پورت `5173` که متعلق به ابزار پیش‌نمایش بود از این محیط ممکن نشد (`Access is denied`)؛ `:kill_ports` هنوز پیام خطای دقیقی برای دسترسی ردشده ندارد.
- گزینهٔ ۳ جدا از گزینهٔ ۴ و روی سرویسی که از این محیط متوقف‌شدنی بود تست نشد.

### مرحلهٔ بعد

- آزمون دستی گزینه‌های ۲، ۳ و ۴ روی دسکتاپ توسط کاربر.

---

## ۳۸. تکمیل کارهای باز — آزمون منو، بازبینی مرورگر، رفع CSRF و تنظیمات امنیتی (۱۹ دسامبر ۲۰۲۶)

### کار

- **رفع CSRF ورود از مرورگر:** در `backend/config/settings.py` مقدار `CSRF_TRUSTED_ORIGINS` اضافه شد و از `DJANGO_CSRF_TRUSTED_ORIGINS` خوانده می‌شود؛ پیش‌فرض فقط دو مبدأ loopback توسعه (`http://127.0.0.1:5173,http://localhost:5173`) است. پیش از این، POST ورود از Vite با `403 CSRF Failed: Origin checking failed` رد می‌شد. تست `backend/tests/accounts/test_csrf_origin.py` (۲ تست) مبدأ محلی را می‌پذیرد و مبدأ ناشناس را ۴۰۳ می‌کند.
- **بازبینی صفحه‌ها در مرورگر واقعی:** با ورود `admin` در `http://127.0.0.1:5173` صفحه‌های `/review`، `/rules` (چهار زبانه)، `/reports`، `/dashboards` (پنج زبانه، حالت خالی)، `/accounts` (سه کاربر) و `/samples` باز شدند. فرم «پذیرش نمونه» با پروژهٔ ساختگی `UI-CHECK` پر و ثبت شد؛ پیام موفقیت و ردیف `1405-09-0001` نمایش داده شد. مودال «برچسب نمونه» باز شد و `label.svg` با کد ۲۰۰ و `image/svg+xml` (شامل QR) بارگذاری شد. داده‌ها ساختگی/خالی‌اند و هیچ نتیجهٔ آزمایشگاهی ساخته نشد.
- **RUN.BAT — گزینه‌های ۲، ۳ و ۴:** گزینهٔ ۲ هر دو سرویس را روی `127.0.0.1:8000` و `127.0.0.1:5173` بالا آورد (HTTP 200)؛ گزینهٔ ۳ هر دو را متوقف کرد (بدون شنونده)؛ گزینهٔ ۴ در حالت اجرا پردازه‌ها را کشت و با PID تازه دوباره بالا آورد (HTTP 200). در گزینهٔ ۴ فرمان `timeout` به `%SystemRoot%\System32\timeout.exe` تغییر کرد تا با `timeout` گیت‌بش تداخل نکند. زیرروال `:kill_ports` اکنون پردازه‌های قابل‌توقف را نام می‌برد و خطای دسترسی ردشده را گزارش می‌کند.
- **PostgreSQL:** خط `listen_addresses` در `C:\QuantisLAB_Runtime\postgres-data\postgresql.conf` به `'localhost'` تغییر کرد. **ری‌استارت سرویس انجام نشد** (دسترسی مدیر لازم است؛ درخواست ارتقا تأیید نشد). تا ری‌استارت بعدی، `netstat` هنوز `0.0.0.0:5432` و `[::]:5432` نشان می‌دهد.
- **قفل هش‌دار و `ops/README.md`:** فایل‌های `backend/requirements.lock.txt` و `ops/README.md` متعلق به `BUILTIN\Administrators` و برای کاربر فقط‌خواندنی‌اند؛ درخواست دسترسی مدیر دو بار تأیید نشد. محتوای آمادهٔ قفل با ۲۸ بسته و ۴۹۴ هش SHA-256 و متن به‌روز `ops/README.md` ساخته شد ولی روی فایل اصلی اعمال نشد.
- **دادهٔ ساختگی مرورگر:** پروژهٔ `UI-CHECK` (نام لاتین) و نمونهٔ `1405-09-0001` با برچسب «ساختگی» در دیتابیس توسعه ثبت شدند تا مسیر فرم پذیرش و برچسب آزموده شود؛ حذف انجام نشد.

### چک‌ها

| چک | نتیجه |
|---|---|
| `pytest tests/accounts/test_csrf_origin.py tests/accounts/test_login_flow.py -q` | **۱۰ passed** |
| `manage.py check` | بدون ایراد |
| `ruff check` روی دو فایل تست | All checks passed |
| گزینه‌های ۲/۳/۴ `RUN.BAT` | هر سه واقعاً اجرا و با `netstat`/`curl` تأیید شدند |
| مرورگر: صفحه‌های نام‌برده + فرم + برچسب | باز و بررسی شد؛ خطای مسدودکننده نبود (فقط هشدارهای deprecation آنت دیزاین) |
| رفع CSRF در مرورگر | ورود موفق و هدایت به `/review` |

### مسدود / بررسی‌نشده

- **دادهٔ واقعی (مسدود):** پلن ۰۲۲ (دادهٔ بی‌نام و golden case با امضای مسئول فنی)، پلن ۰۲۳ (فایل واقعی دستگاه دوم) و آزمون‌های A13/A19/A25 بدون دادهٔ واقعی PASS نمی‌شوند.
- **تصمیم‌های علمی (مسدود):** پرسش‌های Q1–Q49 در `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md` بی‌پاسخ‌اند؛ هیچ حد، ضریب، طول‌موج یا مادهٔ مرجع واقعی ثبت نشد. تست‌ها و صفحه‌ها فقط دادهٔ ساختگی/خالی دارند.
- **A20 (آفلاین):** اجرای کامل روی ماشین با شبکهٔ قطع انجام نشد؛ بازرسی `dist` همچنان بدون منبع خارجی است. **A22 (بازیابی):** درایو `D:` فقط CD-ROM خالی است و دیسک جدا برای تمرین بازیابی وجود ندارد.
- **PostgreSQL:** تغییر فایل اعمال شد ولی سرویس هنوز ری‌استارت نشده و روی `0.0.0.0:5432` گوش می‌دهد؛ نیازمند اجرای `Restart-Service postgresql-x64-17` با دسترسی مدیر.
- **قفل هش‌دار و `ops/README.md`:** نیازمند دسترسی نوشتن مدیر روی دو فایل هستند.
- **`docs/TEST_MATRIX.md`:** این سند نیز فقط‌خواندنی است؛ ردیف آزمون CSRF/مرورگر قابل افزودن نبود و نتیجه در همین بخش ثبت شد.
- **اصلاح ادعای بخش ۳۷:** جملهٔ «توضیح کوتاه ... به `ops/README.md` اضافه شد» در بخش ۳۷ نادرست بود؛ آن ویرایش در آن زمان با `PermissionError` رد شد و فایل تا این لحظه تغییر نکرده است.

---

## ۳۹. تلاش برای اعمال تغییرات مدیریتی و ابزار بازتولید قفل هش‌دار (۲۶ دسامبر ۲۰۲۶)

### کار

- **قفل هش‌دار:** محتوای هش‌دار دوباره از فرادادهٔ JSON در PyPI ساخته شد: ۲۸ بسته و ۴۹۴ هش SHA-256 (همهٔ فایل‌های توزیع هر نسخه). هنوز روی `backend/requirements.lock.txt` اعمال نشده است.
- **ابزار بازتولید:** `ops/scripts/hash-lock.py` اضافه شد. قفل هش‌دار را از فهرست `name==version` (فایل ساده یا قفل هش‌دار) بازتولید می‌کند؛ خروجی‌اش با محتوای ساخته‌شده یکسان است و اجرای دوباره روی خروجی خودش همان بایت‌ها را می‌دهد.
- **اعمال مدیریتی انجام نشد:** برای ری‌استارت `postgresql-x64-17`، جای‌گزینی `backend/requirements.lock.txt`، افزودن یادداشت قفل به `ops/README.md`، ردیف آزمون CSRF به `docs/TEST_MATRIX.md` و به‌روزرسانی جدول پورت `ops/DEPLOY_WINDOWS.md` چهار بار درخواست دسترسی مدیر شد؛ هر چهار بار «Approval timed out» برگشت. هیچ‌یک از این فایل‌ها تغییر نکرد و سرویس ری‌استارت نشد.

### چک‌ها

| چک | نتیجه |
|---|---|
| `hash-lock.py --output <temp>` | `packages=28 hashes=494 bytes=42665`؛ محتوا با قفل ساخته‌شده یکسان (تفاوت فقط پایان خط CRLF/LF) |
| `hash-lock.py --input <قفل هش‌دار> --output <temp>` | همان بایت‌ها (بازتولید تکرارپذیر) |
| `ruff check --select E4,E7,E9,F,B ops/scripts/hash-lock.py` | All checks passed |
| باز کردن سه فایل فقط‌خواندنی برای نوشتن | `PermissionError`؛ `icacls`: `BUILTIN\Users:(RX)` |
| `netstat -ano` | هنوز `0.0.0.0:5432` و `[::]:5432` با PID 4248 |

### مسدود / گام دستی مدیر

- ری‌استارت سرویس و به‌روزرسانی سه فایل فقط‌خواندنی (`backend/requirements.lock.txt`، `ops/README.md`، `docs/TEST_MATRIX.md`) و `ops/DEPLOY_WINDOWS.md` نیازمند پنجرهٔ Administrator است. در همان پنجره: `Restart-Service postgresql-x64-17`؛ سپس جای‌گزینی `backend/requirements.lock.txt` با خروجی `python ops/scripts/hash-lock.py --output <file>`.
- پس از ری‌استارت، `ops/DEPLOY_WINDOWS.md` (جدول پورت و چک‌لیست)، `specs/001-icp-oes-xlsx-import/tasks.md` (T001/P4) و `docs/BOOTSTRAP_AUDIT_FA.md` باید با خروجی واقعی `netstat` به‌روز شوند.
- دادهٔ واقعی (۰۲۲/۰۲۳، A13/A19/A25)، تصمیم‌های Q1–Q49 و آزمون‌های A20/A22 همچنان بازند.

---

## ۴۰. مرحلهٔ بعد: بازبینی ACL، آزمون خشک قفل هش‌دار و آماده‌سازی اعمال مدیریتی (۲۶ دسامبر ۲۰۲۶)

### کار

- **بازبینی ACL مسیر رازها (T002 پلن ۰۰۸):** خروجی `icacls` برای `C:\QuantisLAB_Runtime\secrets`، `backend.env`، دو فایل دیگر پوشهٔ `secrets` و پوشه‌های `private-files` و `logs` گرفته شد؛ جدول و انحراف‌ها در بخش ۸.۲ `docs/BOOTSTRAP_AUDIT_FA.md` ثبت شد. هیچ ACL تغییر نکرد و محتوای راز خوانده نشد. در `specs/008-offline-ops-restore/tasks.md` تیک T002 خورد (۱۴/۲۰) و `specs/FEATURE_INDEX.md` به‌روز شد.
- **آماده‌سازی اعمال مدیریتی:** نسخهٔ آمادهٔ چهار فایل فقط‌خواندنی در `C:\Users\afsoon\AppData\Local\Temp\qlab_stage\` ساخته شد (`requirements.lock.txt` هش‌دار، `README.md`، `TEST_MATRIX.md`، `DEPLOY_WINDOWS.md`) همراه `apply.ps1` که سرویس `postgresql-x64-17` را ری‌استارت می‌کند و فقط در صورت تأیید loopback شدن bind، سند استقرار را جای‌گزین می‌کند.
- **درخواست دسترسی مدیر:** یک بار دیگر `request_elevation` با همین اسکریپت فرستاده شد؛ «Approval timed out» برگشت. سرویس ری‌استارت نشد و چهار فایل تغییری نکردند.

### چک‌ها

| چک | نتیجه |
|---|---|
| `ops/scripts/hash-lock.py --output <temp>` | `packages=28 hashes=494 bytes=42665` |
| `pip install --dry-run --ignore-installed --require-hashes -r <قفل هش‌دار>` | کد خروج ۰؛ «Would install» با ۲۸ بسته |
| syntax `apply.ps1` با PowerShell Parser | بدون خطا |
| `icacls` مسیر رازها | جدول بخش ۸.۲ `docs/BOOTSTRAP_AUDIT_FA.md` |
| `netstat -ano` | هنوز `0.0.0.0:5432` و `[::]:5432` (PID 4248) |

### مسدود / گام دستی مدیر

- گام دستی بخش ۳۹ هنوز لازم است: در پنجرهٔ Administrator دستور `powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Users\afsoon\AppData\Local\Temp\qlab_stage\apply.ps1"` اجرا شود. اسکریپت سرویس را ری‌استارت می‌کند، `backend/requirements.lock.txt`، `ops/README.md` و `docs/TEST_MATRIX.md` را جای‌گزین می‌کند و اگر `netstat` فقط `127.0.0.1:5432`/`[::1]:5432` را نشان دهد، `ops/DEPLOY_WINDOWS.md` را هم به‌روز می‌کند. گزارش در `...\qlab_stage\apply.log` نوشته می‌شود.
- اگر پوشهٔ موقت پاک شد، محتوای قفل با `backend/.venv/Scripts/python.exe ops/scripts/hash-lock.py --output <file>` از نو ساخته می‌شود؛ تغییر سه سند دیگر دستی است.
- پس از ری‌استارت، این اسناد با خروجی واقعی `netstat` به‌روز می‌شوند: `docs/BOOTSTRAP_AUDIT_FA.md` (بخش ۶ و ۸)، `docs/PHASE_1_ROADMAP_FA.md` (P4) و `specs/001-icp-oes-xlsx-import/tasks.md` (T001).
- دادهٔ واقعی (۰۲۲/۰۲۳، A13/A19/A25)، تصمیم‌های Q1–Q49 و آزمون‌های A20/A22 همچنان بازند.

## ۴۱. رفع انحراف شنود PostgreSQL و بستن T001 پلن ۰۰۱ (۸ دی ۱۴۰۵ / ۲۹ دسامبر ۲۰۲۶)

### کار

- **P4 انجام شد:** سرویس `postgresql-x64-17` با `listen_addresses = 'localhost'` در `C:\QuantisLAB_Runtime\postgres-data\postgresql.conf` ری‌استارت شد (PID از 4248 به 5288 تغییر کرد). `netstat -ano` اکنون فقط `127.0.0.1:5432` و `[::1]:5432` را نشان می‌دهد و `0.0.0.0:5432`/`[::]:5432` وجود ندارد.
- **اسناد با خروجی واقعی به‌روز شد:** `docs/BOOTSTRAP_AUDIT_FA.md` (بند ۳، جدول بخش ۳، بخش ۵، جدول ریسک P1، جدول تعارض‌ها)، `docs/PHASE_1_ROADMAP_FA.md` (P4 و جمع‌بندی پیش‌نیازها)، `specs/001-icp-oes-xlsx-import/tasks.md` (T001 تیک خورد؛ ۳۶/۳۶)، `specs/001-icp-oes-xlsx-import/spec.md` (`Status`)، `specs/FEATURE_INDEX.md` (ردیف ۰۰۱).
- **چهار فایل فقط‌خواندنی هنوز اعمال نشده‌اند:** `backend/requirements.lock.txt`، `ops/README.md`، `docs/TEST_MATRIX.md`، `ops/DEPLOY_WINDOWS.md` همچنان `Users:(RX)` دارند؛ `cp` از نسخهٔ آماده در `C:\Users\afsoon\AppData\Local\Temp\qlab_stage\` با `Permission denied` رد شد. `apply.log` ساخته نشد، پس `apply.ps1` اجرا نشده است.

### چک‌ها

| چک | نتیجه |
|---|---|
| `netstat -ano` | فقط `127.0.0.1:5432` و `[::1]:5432` (LISTENING، PID 5288) |
| اتصال Django به دیتابیس (`connection.ensure_connection()`) | برقرار؛ خطای بعدی فقط `AttributeError` روی `server_version` در اسنیپت آزمون بود |
| `cp` نسخه‌های آماده به چهار فایل مقصد | `Permission denied` برای هر چهار فایل (بدون تغییر) |
| `sha256` در `backend/requirements.lock.txt` | صفر مورد؛ فایل هنوز قفل ساده است |

### مسدود / گام دستی مدیر

- گام دستی مدیر برای چهار فایل باز است: پنجرهٔ Administrator و اجرای `powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\Users\afsoon\AppData\Local\Temp\qlab_stage\apply.ps1"`. از آنجا که شنود اکنون loopback است، شرط کپی `ops/DEPLOY_WINDOWS.md` هم برقرار می‌شود.
- دادهٔ واقعی (۰۲۲/۰۲۳، A13/A19/A25)، تصمیم‌های Q1–Q49 و آزمون‌های A20/A22 همچنان بازند.

## ۴۲. بستن نمونهٔ ساختگی UI-CHECK و مرور دوبارهٔ کارهای باز (۸ دی ۱۴۰۵ / ۲۹ دسامبر ۲۰۲۶)

### کار

- **نمونهٔ ساختگی باطل شد:** نمونهٔ `1405-09-0001` در پروژهٔ `UI-CHECK` (ساختهٔ آزمون مرورگر، ۱۹ دسامبر ۲۰۲۶) طبق FR-007 و با سرویس `void_sample` باطل شد — نه حذف. دلیل ثبت‌شده: «Synthetic UI-CHECK test data; closed after review.» وضعیت از `accepted` به `voided` رفت و رویداد در `SampleStatusEvent` ثبت شد. خود پروژه و فایل خام ساختگی `synthetic-preview.xlsx` طبق قاعدهٔ «حذف نشود، فقط باطل» دست‌نخورده ماندند.
- **گام مدیر دوباره درخواست شد:** `request_elevation` برای `apply.ps1` فرستاده شد و «Approval timed out» برگشت. چهار فایل فقط‌خواندنی هنوز تغییر نکرده‌اند.
- **مرور کارهای باز:** همهٔ موارد باقی‌مانده یا به دسترسی مدیر نیاز دارند یا به داده/تصمیم مالک و مسئول فنی.

### چک‌ها

| چک | نتیجه |
|---|---|
| `cp` نسخه‌های آماده به چهار فایل مقصد | `Permission denied` (بررسی دوباره) |
| `mv` آزمایشی روی `ops/README.md` | `Permission denied` — پس تغییر نام هم ممکن نیست |
| `mv` آزمایشی `netstat -ano` | فقط `127.0.0.1:5432` و `[::1]:5432` (PID 5288) |
| خواندن `rolcreatedb` نقش `quantislab_app` | `False` — ساخت دیتابیس تمرینی بازیابی از این نقش ممکن نیست |
| درایوهای موجود | فقط `C:`؛ `D:` وجود ندارد — پس `backup.ps1` به‌درستی متوقف می‌شود (دیسک جدا لازم است) |
| وضعیت نمونه پس از `void_sample` | `voided`، رویداد `accepted → voided` ثبت شد |

### مسدود (چرا نمی‌شود ادامه داد)

- **T004 پلن ۰۰۸:** اعمال قفل هش‌دار روی `backend/requirements.lock.txt` و سه سند فقط‌خواندنی نیازمند پنجرهٔ Administrator است.
- **T008–T009/A20:** نیازمند ماشین با شبکهٔ خروجی قطع و تأیید مالک؛ از این حساب قطع شبکه ممکن نیست.
- **T016–T017/A22:** نیازمند دیسک جدا (فقط `C:` موجود است) و نقش دیتابیس با `CREATEDB` برای ساخت دیتابیس تمرینی.
- **۰۲۲/۰۲۳ و A13/A19/A25:** فایل واقعی بی‌نام و بازبین دوم نرسیده است.
- **Q1–Q49:** بی‌پاسخ مسئول فنی.
- **گذرواژهٔ `admin`:** تغییرش کار مالک است و در چت تکرار نمی‌شود.
