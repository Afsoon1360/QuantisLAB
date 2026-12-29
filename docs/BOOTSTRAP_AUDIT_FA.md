# ممیزی غیرتخریبی محیط و مخزن — مرحله صفر

**تاریخ:** ۱ آذر ۱۴۰۵ / ۲۲ نوامبر ۲۰۲۶
**دامنه:** ممیزی فقط‌خواندنی مخزن `C:\QuantisLAB`، ابزارها و وضعیت اجرا. هیچ کد محصولی، مدل داده، migration، تنظیم سرویس، پورت شبکه یا commit تغییر نکرد.
**مرجع قطعی:** `docs/QuantisLab_Final_Spec_FA_v2.1.md` (نسخه ۲.۱)

---

## ۱. خلاصه اجرایی

زیرساخت توسعه (پایتون، Node، PostgreSQL، Spec Kit، مهارت‌ها) واقعاً نصب است، اما **هیچ بخشی از محصول QuantisLAB پیاده‌سازی نشده است**. آنچه وجود دارد اسکلت Django (بدون هیچ app و بدون مدل/migration) و یک صفحهٔ React نمونه است. هیچ تست خودکاری در مخزن نیست؛ بنابراین هیچ‌یک از آزمون‌های A01–A34 نه نوشته و نه اجرا شده است.

سه مانع واقعی در همین ممیزی دیده شد:

1. **فایل راز محیط برای این حساب قابل خواندن نیست** (`PermissionError` روی `C:\QuantisLAB_Runtime\secrets\backend.env`)؛ در نتیجه `manage.py check` و `pytest` اجرا نشدند. طبق سیاست پروژه، این مسیر نه خوانده و نه دور زده شد.
2. **`npm run build` روی پاک‌سازی `frontend/dist` شکست می‌خورد** (`EPERM`)؛ همان بیلد با پوشهٔ خروجی تازه موفق شد، پس مشکل کد نیست، محدودیت فایل‌سیستم/قفل است.
3. **PostgreSQL روی `0.0.0.0:5432` گوش می‌دهد**، در حالی که `README-START-HERE.md` ادعا می‌کند فقط `127.0.0.1` است. — **رفع شد (۸ دی ۱۴۰۵ / ۲۹ دسامبر ۲۰۲۶):** پس از ری‌استارت سرویس با `listen_addresses = 'localhost'`، `netstat` فقط `127.0.0.1:5432` و `[::1]:5432` را نشان می‌دهد (PID 5288) و اتصال Django به دیتابیس برقرار است.

Git نیز **هیچ commitی ندارد**؛ همهٔ فایل‌ها untracked هستند. یعنی در حال حاضر نقطهٔ بازگشت (rollback) وجود ندارد.

---

## ۲. روش ممیزی

اجرا شد (همه فقط‌خواندنی):

- `git status` و `git log` (بدون add/commit)
- فهرست‌گیری درخت فایل‌ها با `find`/`ls`
- خواندن `AGENTS.md`، `docs/*`، `.specify/**`، `.agents/skills/*/SKILL.md`، `.agents/roles/*`، `specs/README.md`، فایل‌های پیکربندی
- `python --version`، `node --version`، `npm --version`، `specify --version`، `pip list`
- `python.exe -m manage check`, `python -m pytest -q`, `npm run build`, `tsc --noEmit`, `vite build --outDir .audit-build` (پوشهٔ موقت پس از آزمون حذف شد)
- `sc query postgresql-x64-17`، `netstat -an`، `tasklist`
- بررسی **فقط وجود** مسیرهای `C:\QuantisLAB_Runtime\{secrets,private-files,logs}`

اجرا نشد / عمداً انجام نشد:

- خواندن محتوای `backend.env` یا هر فایل `private-files` یا `logs`
- اتصال به دیتابیس اپلیکیشن، `migrate`، `makemigrations`، `collectstatic`
- تغییر ACL، سرویس PostgreSQL، پورت‌ها، Firewall، نصب/ارتقای ابزار
- هرگونه `git add/commit/push`

> نکته: در فرمان اول، با اینکه خروجی خطا بود، `django_exit` به‌دلیل pipe درست ثبت نشد. اجرای تکرارشده و بررسی مستقیم نشان داد `manage.py check` واقعاً **شکست می‌خورد** با `PermissionError`. در ادامه فقط نتیجهٔ واقعی گزارش شده است.

---

## ۳. محیط و نسخه‌ها

| مورد | مقدار مشاهده‌شده | مدرک |
|---|---|---|
| Python | 3.13.17 | `backend/.venv/Scripts/python.exe --version` |
| Node.js | v24.22.3 | `node --version` |
| npm | 11.19.1 | `npm --version` |
| Django | 5.2.19 | `pip list` در venv |
| Django REST Framework | 3.17.2 | `pip list` |
| psycopg | 3.3.9 (binary) | `pip list` |
| openpyxl | 3.1.5 | `pip list` |
| jdatetime | 5.3.0 | `pip list` |
| pytest / pytest-django | 9.2.0 / 4.14.0 | `pip list` |
| ruff / waitress | 0.17.6 / 3.0.2 | `pip list` |
| PostgreSQL 17 | سرویس `postgresql-x64-17` در وضعیت `RUNNING` | `sc query` |
| شنود PostgreSQL | `127.0.0.1:5432` و `[::1]:5432` (LISTENING) — پیش‌تر در ۲ دسامبر ۲۰۲۶: `0.0.0.0` و `[::]` | `netstat -ano` |
| GitHub Spec Kit | `specify 1.4.3` | `~/.local/bin/specify.exe --version` |
| Vite / TypeScript | v7.3.8 / 5.9.x | خروجی build و `tsc --noEmit` |
| `frontend/node_modules` | موجود | آزمون وجود مسیر |
| فرایند Node فعال | هیچ (`No tasks are running`) | `tasklist` |
| پورت 5173/8000 | بسته؛ هیچ سرویسی منتشر نیست | `netstat -an` |

---

## ۴. چک‌لیست ممیزی

| مورد | نتیجه | مدرک |
|---|---|---|
| ساختار درخت پروژه (backend/frontend/tests/ops/scripts/specs/docs/.agents/.specify) | **PASS** | فهرست‌گیری کامل انجام شد |
| `AGENTS.md` و ۱۲ مهارت و ۸ راهنمای نقش | **PASS** | همهٔ پوشه‌ها موجود؛ هر ۱۲ `SKILL.md` نام و توضیح معتبر دارد |
| `.specify/` با نسخهٔ ۱.4.3 و integration=`generic` | **PASS** | `init-options.json`, `integration.json` |
| `.agents/commands/` شامل ۹ فرمان speckit | **PASS** | فایل‌های `speckit.{specify,plan,tasks,clarify,analyze,checklist,constitution,implement,converge}.md` |
| `docs/` مرجع‌ها (spec 2.1، constitution، plan، test matrix، sources) | **PASS** | همه موجود و خوانده شدند |
| تطابق `.specify/memory/constitution.md` با `docs/CONSTITUTION.md` | **PASS** | متن یکسان؛ تعارض قانونی وجود ندارد |
| Git: وجود نقطهٔ بازگشت | **FAIL** | `fatal: your current branch 'master' does not have any commits yet`؛ همه فایل‌ها untracked |
| وضعیت Django (`manage.py check`) | **BLOCKED** | `PermissionError: [Errno 13] Permission denied: 'C:\QuantisLAB_Runtime\secrets\backend.env'` — اجرا نیازمند خواندن راز است |
| تست‌های بک‌اند (`pytest`) | **BLOCKED / NOT RUN** | همان خطای settings؛ ضمناً هیچ فایل تستی وجود ندارد (`backend/tests/` فقط README) |
| typecheck فرانت‌اند (`tsc --noEmit`) | **PASS** | خروجی صفر، `tsc_exit=0` |
| build استاندارد فرانت‌اند (`npm run build`) | **FAIL (محیط)** | `[vite:prepare-out-dir] EPERM ... 'C:\QuantisLAB\frontend\dist\assets'` |
| build فرانت‌اند با پوشهٔ خروجی تازه | **PASS** | `vite build --outDir .audit-build` → `✓ built in 4.46s` (سپس پوشه حذف شد) |
| Django appهای دامنه (`imports`, `lab_methods`, `qc`, `results`, `reporting`) | **FAIL (وجود ندارند)** | `backend/apps/` فقط `README.md` دارد |
| مدل داده و migration | **FAIL (وجود ندارد)** | هیچ `models.py`/`migrations/` در مخزن نیست |
| API | **FAIL (وجود ندارد)** | `config/urls.py` تنها `admin/` را مسیردهی می‌کند |
| واردکنندهٔ XLSX (parser) | **FAIL (وجود ندارد)** | هیچ کد openpyxl در `backend/` نیست |
| موتور QC | **FAIL (وجود ندارد)** | — |
| موتور تصحیح/ضریب نسخه‌دار | **FAIL (وجود ندارد)** | — |
| خروجی XLSX گزارش | **FAIL (وجود ندارد)** | — |
| RBAC و رویدادهای تأیید | **FAIL (وجود ندارد)** | فقط `DEFAULT_PERMISSION_CLASSES = IsAuthenticated`؛ گروه‌های چهارگانه سند پیاده نشده |
| UI محصول (RTL) | **FAIL (فقط اسکلت)** | `App.tsx` یک Card اطلاع‌رسانی است؛ بدون مسیر، بدون جدول، بدون بارگذاری |
| فایل‌های نمونهٔ آزمایشگاهی (`source.xlsx`, `procced.xlsx`) | **NOT PRESENT (درست)** | `tests/fixtures/` فقط README؛ `.gitignore` هم `**/*.xlsx` را حذف می‌کند |
| اسکریپت بکاپ/restore | **FAIL (وجود ندارد)** | `ops/README.md` فقط مرز مسئولیت را توضیح می‌دهد |
| پیکربندی محیطی ایمن | **PASS (طراحی)** / **BLOCKED (اجرا)** | settings راز را از بیرون مخزن می‌خواند و در نبود آن عمداً خطا می‌دهد؛ ولی همین رفتار اجرای check/test را برای این حساب مسدود کرد |
| انتشار شبکه‌ای | **PASS (منتشر نشده)** | نه 5173 و نه 8000 گوش نمی‌دهند |
| آزمون‌های A01–A34 | **NOT RUN** | هیچ تست پذیرشی در مخزن وجود ندارد |

---

## ۵. تفکیک «موجود / اسکلت / ناقص / آزموده‌نشده»

**موجود و واقعی (IMMEDIATE)**
- نصب Python 3.13 + venv با همهٔ وابستگی‌های اعلام‌شده
- نصب Node 24 + `node_modules` کامل فرانت‌اند
- PostgreSQL 17 در حال اجرا
- Spec Kit 1.4.3 با integration عمومی و پوشهٔ دستورها/قالب‌ها، ۱۲ مهارت، ۸ راهنمای نقش
- اسناد محصول/قانون/نقشه/ماتریس آزمون

**اسکلت بدون منطق (SCAFFOLD)**
- `backend/config/*` (settings, urls, wsgi/asgi) — فقط پیکربندی استاندارد Django
- `frontend/src/App.tsx`, `main.tsx`, `style.css` — یک کارت اطلاع‌رسانی با ConfigProvider و فونت محلی
- `scripts/Start-Backend.bat`, `Start-Frontend.bat`, `Start-Freebuff.bat`

**ناقص / ناسازگار با سند**
- `README-START-HERE.md` و `scripts/Start-Backend.bat` به `Setup-QuantisLAB.bat` ارجاع می‌دهند که **در مخزن نیست**.
- ~~README می‌گوید PostgreSQL فقط روی `127.0.0.1` است؛ واقعیت `0.0.0.0` است.~~ **رفع شد (۸ دی ۱۴۰۵):** شنود اکنون فقط loopback است و README با واقعیت می‌خواند.
- `echo "Run Setup..."` در `Start-Backend.bat` با `&` نوشته شده که در CMD معنای «اجرای دستور بعدی» دارد؛ پیام خطا درست مدیریت نمی‌شود (ریسک کم، ولی باید اصلاح شود).

**آزموده‌نشده (UNTESTED)**
- هیچ رفتاری از محصول وجود ندارد که آزموده شود. تنها شواهد اجرایی این ممیزی: `tsc --noEmit` (PASS)، `vite build` در پوشهٔ تازه (PASS)، وجود سرویس PostgreSQL و نسخهٔ ابزارها.

---

## ۶. یافته‌های ریسک

| سطح | یافته | اثر | اقدام پیشنهادی (نیازمند تأیید مالک) |
|---|---|---|---|
| **P0** | هیچ commit در Git نیست | بازگشت‌پذیری صفر؛ هر تغییر آینده غیرقابل مقایسه | commit اولیهٔ محیط پس از تأیید |
| **P1** | PostgreSQL روی `0.0.0.0:5432` | در صورت وجود مسیر شبکه، دیتابیس از بیرون میزبان قابل دسترسی است | **رفع شد (۸ دی ۱۴۰۵ / ۲۹ دسامبر ۲۰۲۶):** `listen_addresses = 'localhost'` در `postgresql.conf` و ری‌استارت سرویس؛ `netstat -ano` فقط `127.0.0.1:5432` و `[::1]:5432` (PID 5288) را نشان می‌دهد؛ اتصال Django به دیتابیس برقرار است |
| **P1** | `backend.env` برای حساب اجراکنندهٔ فعلی غیرقابل خواندن | `check`/`test`/`runserver` از این حساب ممکن نیست؛ توسعه متوقف می‌شود | تصمیم مالک: یا اجرا با حساب سرویس مجاز، یا اصلاح ACL توسط مدیر سرور (نه با خواندن راز) |
| **P1** | `npm run build` روی `dist` موجود `EPERM` می‌دهد | هر CI/آزمون آیندهٔ فرانت‌اند ناپایدار می‌شود | بررسی قفل/ACL/آنتی‌ویروس روی `frontend/dist`؛ در صورت نیاز پاک‌سازی دستی توسط مالک |
| **P2** | ارجاع به `Setup-QuantisLAB.bat` ناموجود | راه‌اندازی از صفر روی سرور تازه ممکن نیست | یا فایل اضافه شود یا README اصلاح شود |
| **P2** | نبود تست و API و مدل | فاصلهٔ زیاد تا «محصول قابل استفاده» | اجرای برش‌های نقشهٔ فاز ۱ |

---

## ۷. محدودیت‌های این ممیزی

- وضعیت واقعی دیتابیس (وجود جدول‌ها/نقش‌ها) **بررسی نشد**، چون نیازمند اعتبارنامه بود.
- رفتار runtime سرور Django و Vite **آزموده نشد**، چون هر دو به settings/راز وابسته‌اند.
- صحت علمی هیچ محاسبه‌ای بررسی نشد؛ هیچ محاسبه‌ای وجود ندارد.
- تطابق نهایی با فایل‌های `source.xlsx` و `procced.xlsx` **قابل بررسی نبود**؛ این فایل‌ها در مخزن نیستند و طبق سند فقط نسخهٔ بی‌نام‌شده در محل امن مجاز است.

---

## ۸. تعارض‌های سندی

| موضوع | منبع ۱ | منبع ۲ | داوری |
|---|---|---|---|
| دسترسی PostgreSQL | `README-START-HERE.md`: فقط `127.0.0.1` | واقعیت محیط تا ۲ دسامبر ۲۰۲۶: `0.0.0.0:5432`؛ از ۸ دی ۱۴۰۵: فقط loopback | سند محصول ۲.۱ مقدم است: سامانه فقط شبکهٔ داخلی. این یک **انحراف محیطی** بود که با محدودکردن شنود اصلاح شد، نه با بازنویسی سند. |
| زمان مرجع | `docs/CONSTITUTION.md` ساکت است | سند ۲.۱ §4.2: `Asia/Tehran` برای تاریخ شمسی و UTC برای رویداد | `settings.py` الان `TIME_ZONE = 'UTC'` دارد؛ در برش مدل/پذیرش باید منطقهٔ `Asia/Tehran` برای محاسبهٔ شمسی لحاظ شود. تعارض واقعی نیست، **کار باقی‌مانده** است. |
| ترتیب فاز ۱ | `docs/IMPLEMENTATION_PLAN.md` برش ۴ (قواعد) را قبل از برش ۵ (موتور) می‌گذارد | سند §17 همین ترتیب را تأیید می‌کند | تعارضی نیست. |

---

## ۸.۱. پیوست: یافتهٔ ACL فایل‌های مخزن (کشف‌شده در اجرای برش S2/S3)

همهٔ فایل‌های اصلی bootstrap (مثل `AGENTS.md`، `docs/CONSTITUTION.md`، `backend/config/settings.py`، `backend/config/urls.py`، `frontend/src/App.tsx`، `scripts/*.bat`، `backend/manage.py`) برای حساب اجراکنندهٔ فعلی فقط `Users:(RX)` دارند؛ یعنی **خواندنی ولی غیرقابل‌نوشتن**. فایل‌های تازه‌ساخته‌شدهٔ همین نشست (زیر `backend/apps/imports/` و `backend/tests/`) مجوز `afsoon:(F)` را به ارث می‌برند و قابل ویرایش‌اند.

پیامدها:
- ویرایش تنظیمات/مسیرها برای ثبت app و API ممکن نشد؛
- `npm run build` همان مشکل را روی `frontend/dist` نشان می‌دهد (`EPERM`).

راه‌حل پیشنهادی (نیازمند مجوز مدیر):

```powershell
icacls "C:\QuantisLAB" /grant "QUANTISLAB\afsoon:(OI)(CI)M"
```

این دستور فقط در محدودهٔ `C:\QuantisLAB` اجرا می‌شود، رازها و `C:\QuantisLAB_Runtime` را در بر نمی‌گیرد و با `/remove "QUANTISLAB\afsoon"` قابل بازگشت است.

## ۸.۲. بازبینی ACL مسیر رازها و دادهٔ خصوصی (پلن ۰۰۸ / T002، ۲۶ دسامبر ۲۰۲۶)

خروجی `icacls` با حساب عادی `QUANTISLAB\afsoon`، بدون تغییر ACL و بدون خواندن محتوای راز:

| مسیر | ACL دیده‌شده | ارزیابی |
|---|---|---|
| `C:\QuantisLAB_Runtime\secrets` (پوشه) | `Administrators:(F)`، `SYSTEM:(I)(OI)(CI)(F)`، `Users:(I)(OI)(CI)(RX)`، `Users:(I)(CI)(AD)`، `Users:(I)(CI)(WD)`، `CREATOR OWNER:(I)(OI)(CI)(IO)(F)` | **انحراف**: هر کاربر محلی می‌تواند نام فایل‌ها را ببیند و فایل تازه بسازد. خواندن محتوای راز ممکن نیست. |
| `...\secrets\backend.env` | `QUANTISLAB\afsoon:(R)`، `SYSTEM:(F)`، `Administrators:(F)`؛ وراثت بسته | **قابل قبول برای توسعه**: فقط حساب توسعه‌دهنده می‌خواند و فقط مدیر/SYSTEM می‌نویسد. روی سرور باید `afsoon` با حساب سرویس `QUANTISLAB-SVC` عوض شود. |
| `...\secrets\postgres_admin_password.txt` | `icacls`: `Access is denied` (حساب غیرمدیر حتی ACL را نمی‌خواند) | **انحراف سندی**: `ops/DEPLOY_WINDOWS.md` می‌گوید `backend.env` تنها منبع راز است. این فایل گذرواژهٔ مدیر PostgreSQL را نگه می‌دارد و باید به محل نگهداری مدیر منتقل شود یا در سند ثبت شود. |
| `...\secrets\database-provisioned.txt` | `icacls`: `Access is denied` | یادداشت آماده‌سازی دیتابیس؛ همان انحراف مسیر. |
| `C:\QuantisLAB_Runtime\private-files` و `C:\QuantisLAB_Runtime\logs` (پوشه‌ها) | همان الگوی `Users:(RX)+(AD)(WD)` | **انحراف**: هر کاربر محلی می‌تواند فایل تازه بسازد؛ خواندن فایل موجود به ACL خود فایل بستگی دارد. |
| `C:\QuantisLAB` (کد برنامه) | فایل‌های اصلی `Users:(RX)`؛ `afsoon` فقط روی فایل‌های تازه‌ساخته‌شده `(F)` دارد (بخش ۸.۱) | **انحراف**: توسعه‌دهنده نمی‌تواند فایل‌های موجود را جای‌گزین کند؛ در این نوبت `backend/requirements.lock.txt`، `ops/README.md`، `docs/TEST_MATRIX.md` و `ops/DEPLOY_WINDOWS.md` به همین دلیل به‌روزرسانی نشدند. |

اقدام پیشنهادی (اجرا نشده؛ نیازمند مدیر سرور و تأیید مالک): حذف وراثت `BUILTIN\Users` از `C:\QuantisLAB_Runtime` و اعطای دسترسی فقط به `Administrators`، `SYSTEM` و حساب سرویس با الگوی بخش ۲ سند `ops/DEPLOY_WINDOWS.md`؛ انتقال `postgres_admin_password.txt` به محل نگهداری مدیر؛ و اعطای دسترسی نوشتن به حساب توسعه فقط روی فایل‌های مخزن لازم. این بازبینی فقط خواندنی بود و هیچ ACL تغییر نکرد.

---

## ۹. جمع‌بندی

محیط «آمادهٔ شروع توسعه» است، اما «محصول» هنوز صفر است. سه پیش‌نیاز فنی پیش از اولین برش کد لازم است: نقطهٔ بازگشت Git، دسترسی‌پذیری settings برای حساب توسعه، و رفع `EPERM` در `frontend/dist`. پیش‌نیازهای علمی در `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md` فهرست شده‌اند.
