# WORK_LOG — گزارش کار QuantisLAB

**آخرین به‌روزرسانی:** ۲ آذر ۱۴۰۵ / ۲۳ نوامبر ۲۰۲۶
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

**پوشهٔ `.obsidian/`:** این پوشه (وضعیت ویرایشگر Obsidian، شامل `workspace.json`) فقط تنظیمات محلی است و نباید منتشر شود. در کامیت `90ed9ce` به‌اشتباه همراه شد و سپس با `git rm -r --cached .obsidian` از مخزن خارج شد (فایل‌ها روی دیسک باقی می‌مانند). چون `.gitignore` هم برای این حساب فقط‌خواندنی است، الگوی `.obsidian/` هنوز به آن اضافه نشده؛ پس از بازشدن ACL یک خط `.obsidian/` زیر بخش «OS/editor» اضافه کنید.
