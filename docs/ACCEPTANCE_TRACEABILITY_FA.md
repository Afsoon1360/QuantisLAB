# ماتریس رهگیری آزمون‌های پذیرش A01–A34

**وضعیت فعلی (به‌روزرسانی ۲ دسامبر ۲۰۲۶، پس از پلن ۰۰۴):** سیزده آزمون تست خودکار پاس‌شده دارند: **A01، A02، A03، A04، A06، A07، A09، A11، A12، A23، A24، A26، A32** و **A34** (پایهٔ مجوز در ۰۰۹ + مسیر فعال‌سازی قاعده در ۰۰۴). **A30** بخش ذخیرهٔ حد نامعتبر پوشش دارد و بخش توقف موتور آن در ۰۰۵ است. مجموعهٔ کامل `backend/tests` روی **PostgreSQL واقعی** اجرا شد: `pytest tests -q` → **202 passed**.

**محدودهٔ این به‌روزرسانی:** پلن `specs/003-structural-preview-ui` نیز کامل اجرا شد؛ فهرست فایل‌ها، کارت ۹ شیت، توزیع `value_state`، جدول خطاهای ساختاری، زنجیرهٔ وضعیت با کاربر/زمان/علت، فهرست شناسه‌های نگاشت‌نشده و جدول مقادیر با اسکرول/صفحه‌بندی اضافه شدند و صفحه با fixture ساختگی در مرورگر بازبینی شد. هیچ آزمون جدیدی برای QC/تصحیح/گزارش اجرا نشده است.
**ستون «وضعیت» را فقط پس از اجرای واقعی و ثبت خروجی می‌توان تغییر داد.**

> **محیط اجرای تست‌ها:** دسترسی به `backend.env` و فایل‌های `config/settings.py` و `config/urls.py` باز شد. `apps.imports` اکنون در `INSTALLED_APPS` و `api/imports/` در `config/urls.py` ثبت شده و مجموعهٔ تست روی PostgreSQL توسعه (`quantislab`) و دیتابیس تست `test_quantislab` اجرا می‌شود. `backend/config/settings_offline.py` (SQLite در حافظه) فقط به‌عنوان مسیر پشتیبان بدون راز باقی مانده و در تنظیمات اصلی استفاده نمی‌شود.

نام برش‌ها مطابق `docs/PHASE_1_ROADMAP_FA.md`: S1 زیرساخت، S2 آپلود، S3 پارسر، S4 نوع ردیف/نگاشت، S5 پیش‌نمایش، S6 قواعد نسخه‌دار، S7 موتور، S8 گزارش. `P2` = فاز ۲ (پذیرش/پروژه)، `OPS` = بهره‌برداری.

---

## الف) ساختار Excel و ورود فایل

| آزمون | سناریو (خلاصه سند) | گام | فایل تست پیشنهادی | وضعیت |
|---|---|---|---|---|
| A01 | ورود `source.xlsx`؛ ۹ شیت شناخته شوند و شیت خالی مشکل نسازد | S3 (+S2) | `backend/tests/parser/test_nine_sheets.py` + `backend/tests/api/test_preview_payload.py` + `backend/tests/api/test_file_list_and_status_history.py` + بازبینی مرورگر صفحهٔ `003` | **PASS (پارسر + API + UI)** — ۹ کارت شیت با وضعیت «دارای داده/خالی» در مرورگر رندر شد (۵ شیت خالی، بدون خطای صفحه)؛ شیت غایب هم با کارت قرمز پشتیبانی می‌شود. fixture ساختگی، نه دادهٔ آزمایشگاهی |
| A02 | سرستون تکراری/متفاوت؛ مقدار به عنصر، طول‌موج و واحد بخش درست وصل شود | S3 | `backend/tests/parser/test_repeated_headers.py` | **PASS (سطح پارسر، fixture ساختگی)** |
| A03 | `ncs5` چند بار قرائت شده؛ هر بار با زمان و موقعیت مستقل حفظ شود | S3 | `backend/tests/parser/test_reference_material_repeats.py` | **PASS (سطح پارسر، fixture ساختگی)** |
| A07 | شیت Internal Standards خالی؛ هیچ ادعای تصحیح IS نشود | S3 (+S7) | `backend/tests/parser/test_empty_internal_standards.py` | **PASS (سطح پارسر)** — بخش موتور تصحیح در S7 باقی است |
| A12 | یک فایل دو بار بارگذاری شود؛ هشدار هش و جلوگیری از نتیجهٔ تکراری | S2 | `backend/tests/api/test_duplicate_hash.py` + `backend/tests/api/test_upload_security.py` + `backend/tests/api/test_upload_permissions.py` | **PASS** (۱۶ تست، PostgreSQL واقعی): آپلود اول ۲۰۱ و پارس‌شده، همان بایت‌ها با نام دیگر ۴۰۹ `duplicate_file` و تنها یک رکورد، `confirm_duplicate=true` رکورد دوم با `duplicate_of`؛ رد فایل جعلی/غیر XLSX/بزرگ‌تر از ۲۵ مگابایت/ZIP bomb پیش از هر نوشتن؛ پیام خطای بدون مسیر سرور؛ کاربر ناشناس ۴۰۱/۴۰۳ برای آپلود و پیش‌نمایش |
| A23 | متن، `<`، `>`، خانهٔ خالی، منفی؛ وضعیت معنایی حفظ و عدد ساختگی تولید نشود | S3 | `backend/tests/parser/test_value_states.py` + `backend/tests/api/test_preview_payload.py` + بازبینی مرورگر صفحهٔ `003` | **PASS (پارسر + API + UI)** — در مرورگر، پنج مقدار ویژه با متن خام خودشان دیده شدند: `<0.01` (کمتر از حد)، `>20` (بیشتر از حد)، `n.a.` (متن)، خانهٔ خالی `L7` (خالی) و `-0.5` (منفی)؛ هیچ‌کدام به عدد تبدیل نشد و توزیع هشت‌گانه با شمارش نمایش داده شد |

## ب) روش، QC و تصحیح

| آزمون | سناریو | گام | فایل تست پیشنهادی | وضعیت |
|---|---|---|---|---|
| A04 | مقدار مرجع QC موجود نیست؛ QC «نامشخص/در انتظار مرجع» و بدون ضریب خودکار | S6/S7 | `backend/tests/rules/test_reference_missing.py` | PASS (سرویس مرجع؛ اعمال در موتور ۰۰۵) |
| A05 | QC در محدودهٔ SOP؛ نتیجه صرفاً به‌خاطر قبولی QC ضرب نشود | S7 | `backend/tests/correction/test_accepted_qc_no_multiply.py` | PLANNED / NOT RUN |
| A06 | QC خارج از حد؛ هشدار + جلوگیری از انتشار، بدون ضرب خودکار | S6/S7 | `backend/tests/rules/test_out_of_limit_blocks.py` | PASS (مسدودسازی انتشار؛ اجرای موتور در ۰۰۵) |
| A08 | روش بلنک را قبلاً در دستگاه اعمال کرده؛ تفریق دوباره رخ ندهد | S7 | `backend/tests/correction/test_no_double_blank.py` | PLANNED / NOT RUN |
| A09 | دو طول‌موج برای یک عنصر؛ طول‌موج مبنا از روش، تغییر موردی فقط با دلیل | S6 (+S8) | `backend/tests/rules/test_wavelength_policy.py` | PASS |
| A24 | QC نزدیک LOQ؛ معیار غلظت‌محور روش، نه حد عمومی | S6 | `backend/tests/rules/test_near_loq_criterion.py` | PASS |
| A26 | مسئول فنی حد QC یک عنصر را تغییر دهد؛ نسخهٔ جدید پس از تأیید، بدون تغییر کد و بدون اثر بر نسخهٔ قبلی | S6 | `backend/tests/rules/test_rule_versioning.py` | PASS |
| A27 | QC قبول ولی حالت `off`؛ نتیجه در هیچ ضریبی ضرب نشود | S7 | `backend/tests/correction/test_mode_off.py` | PLANNED / NOT RUN |
| A28 | روش روی `preview`؛ ضریب و نتیجهٔ فرضی نمایش، نتیجهٔ رسمی بدون تغییر | S7 | `backend/tests/correction/test_mode_preview.py` | PLANNED / NOT RUN |
| A29 | `approved_auto` با داده/فرمول/محدودهٔ مجاز؛ اعمال صحیح و ذخیرهٔ ردپا | S7 | `backend/tests/correction/test_mode_approved_auto.py` | PLANNED / NOT RUN |
| A30 | QC صفر، واحد ناسازگار یا خارج بازه؛ توقف محاسبه و ثبت نیاز به بررسی | S7 | ذخیره: `backend/tests/rules/test_no_default_threshold.py`؛ توقف موتور: `backend/tests/correction/test_invalid_inputs_stop.py` (۰۰۵) | PARTIAL — حد صفر/منفی/واحد خالی رد می‌شود؛ توقف موتور در ۰۰۵ |
| A31 | تغییر بعدی نسخهٔ قواعد؛ گزارش قبلی ثابت، بازپردازش نسخهٔ نتیجهٔ تازه | S7/S8 | `backend/tests/results/test_rule_change_immutability.py` | PLANNED / NOT RUN |
| A32 | دو قاعدهٔ فعال متناقض در یک دامنه؛ توقف پردازش بدون انتخاب سلیقه‌ای | S6/S7 | `backend/tests/rules/test_conflicting_rules.py` | PASS |
| A33 | درخواست QC زمانی خارج از بازهٔ دو کنترل معتبر؛ برون‌یابی ممنوع | S7 | `backend/tests/correction/test_no_extrapolation.py` | PLANNED / NOT RUN |
| A34 | کاربر عادی تلاش برای فعال‌کردن قاعدهٔ مصوب؛ رد + ثبت رویداد | S6 | پایهٔ مجوز: `backend/tests/accounts/test_capability_matrix.py`؛ فعال‌سازی قاعده: `backend/tests/rules/test_activation_permission.py` | PASS |

## ج) نتایج و گزارش

| آزمون | سناریو | گام | فایل تست پیشنهادی | وضعیت |
|---|---|---|---|---|
| A10 | مقدار خارج از محدودهٔ خطی؛ ارجاع به رقیق‌سازی و حفظ قرائت اولیه | S7 | `backend/tests/correction/test_out_of_range_retest.py` | PLANNED / NOT RUN |
| A11 | `s1` در خام و `BMU-S1` در گزارش؛ بدون نگاشت تأییدشده تطبیق قطعی نشود | S4 | `backend/tests/imports/test_id_mapping.py` + `test_status_gate.py` + `test_mapping_conflict.py` | **PASS** (۱۶ تست، PostgreSQL واقعی): پیش از تأیید نگاشت پیش‌نویس می‌ماند و فایل در `NEEDS_MAPPING` است؛ پس از تأیید همهٔ شناسه‌ها فایل `READY_FOR_QC` می‌شود؛ هر تغییر رویداد جدا در `MappingEvent` دارد؛ تعارض بین دو فایل آشکار و بدون حل خودکار می‌ماند؛ تطبیق فقط متنی و حساس به حروف است |
| A13 | همان فایل/نسخهٔ روش دوباره پردازش شود؛ خروجی محاسباتی بازتولیدپذیر | S5/S7/S8 | `backend/tests/results/test_reproducibility.py` | PLANNED / NOT RUN |
| A14 | گزارش ۲۷ عنصر؛ ترتیب، واحد، حدها، `Sample NO.` و `Lab. NO.` درست | S8 | `backend/tests/reporting/test_xlsx_layout.py` | PLANNED / NOT RUN |
| A19 | تغییر نتیجهٔ تأییدشده؛ نسخهٔ جدید + دلیل + تأیید دوباره | S8 | `backend/tests/results/test_result_versioning.py` | PLANNED / NOT RUN |
| A25 | خروجی قدیمی حاوی نام شخص؛ دادهٔ منتشرشده بی‌نام‌سازی شود | S2/S8 | `backend/tests/reporting/test_anonymization.py` | PLANNED / NOT RUN |

## د) پذیرش و پروژه (فاز ۲)

| آزمون | سناریو | گام | فایل تست پیشنهادی | وضعیت |
|---|---|---|---|---|
| A15 | دو کاربر هم‌زمان پذیرش؛ شمارهٔ ماهانه بدون تکرار | P2 | `backend/tests/samples/test_concurrent_sequence.py` | PLANNED / NOT RUN |
| A16 | گذر از آبان به آذر؛ شمارهٔ آذر از `1405-09-0001` | P2 | `backend/tests/samples/test_jalali_rollover.py` | PLANNED / NOT RUN |
| A17 | نمونهٔ داخلی و خارجی؛ ثبت مشخصات آورنده و تفکیک گزارش | P2 | `backend/tests/samples/test_origin_separation.py` | PLANNED / NOT RUN |
| A18 | فایل ۱۰۰ نمونه از پروژه‌های مختلف؛ هر شناسه به پروندهٔ خودش | P2 | `backend/tests/imports/test_multi_project.py` | PLANNED / NOT RUN |

> در فاز ۱، `Lab. NO.` فقط از نگاشت دستی تأییدشده پر می‌شود؛ داده‌های واقعی نمونه‌ها تا فاز ۲ موجود نیست.

## ه) بهره‌برداری

| آزمون | سناریو | گام | فایل تست پیشنهادی | وضعیت |
|---|---|---|---|---|
| A20 | بدون اینترنت عمومی؛ ورود، پردازش، UI، فونت، نمودار و خروجی کار کنند | OPS | `ops/tests/offline-checklist.md` + آزمون دستی ثبت‌شده | PLANNED / NOT RUN |
| A21 | چند کاربر هم‌زمان نتایج را ببینند؛ بدون تداخل/ازدست‌رفتن داده و با کنترل ویرایش | OPS | `backend/tests/ops/test_concurrent_access.py` | PLANNED / NOT RUN |
| A22 | از کار افتادن سرور/دیسک؛ بازیابی داده و فایل خام/گزارش از بکاپ جدا | OPS | `ops/tests/restore-drill.md` | PLANNED / NOT RUN |

---

## پوشش تجمیعی

| گام | آزمون‌ها |
|---|---|
| S1 | (زیرساخت؛ بدون آزمون پذیرش) |
| S2 | A12، بخش فایلِ A25 |
| S3 | A01, A02, A03, A07, A23 |
| S4 | A11 |
| S5 | A01/A23 (UX)، بخشی از A13 |
| S6 | A04, A06, A09, A24, A26, A32, A34 |
| S7 | A05, A08, A10, A13, A27, A28, A29, A30, A31, A33 |
| S8 | A14, A19, A25 |
| فاز ۲ | A15, A16, A17, A18 |
| بهره‌برداری | A20, A21, A22 |

**جمع:** ۳۴ شناسه، ۳۴ ردیف، هیچ شناسه‌ای حذف نشده است.

### شواهد UX برش S5 (`specs/003-structural-preview-ui`)

| مورد | شاهد واقعی |
|---|---|
| ۹ شیت با وضعیت | مرورگر روی `http://127.0.0.1:5173/imports/1` با fixture ساختگی: ۹ کارت (۴ دارای داده، ۵ خالی) و شمارش ردیف هر شیت |
| توزیع وضعیت مقدار | ۳۶ مقدار: عددی ۲۸، صفر ۳، منفی ۱، متن ۱، خالی ۱، کمتر از حد ۱، بیشتر از حد ۱، خطای خواندن ۰ — برابر با پاسخ API |
| برچسب علمی | متن ثابت «مقدار خام، بدون اعتبار علمی؛ هیچ ارزیابی QC اعمال نشده است.» در سربرگ صفحه، بالای جدول خطاها و بالای جدول مقادیر |
| نبود دکمهٔ تأیید/انتشار | در درخت دسترس‌پذیری صفحه فقط این دکمه‌ها وجود دارند: «فهرست فایل‌ها»، «تازه‌سازی»، «کپی» و صفحه‌بندی؛ جست‌وجوی `grep -rn "انتشار نتیجه\|تأیید نتیجه" frontend/src` فقط متن توضیحی همان Alert را برمی‌گرداند (نه عنصر دکمه) |
| زنجیرهٔ وضعیت | دو گذار `— → بارگذاری شد` و `بارگذاری شد → نیازمند نگاشت شناسه` با زمان شمسی، کاربر `devpreview` و علت `file_uploaded` / `structure_parsed` |
| موارد باقی‌مانده | سه شناسهٔ خام `Cal`، `ncs5`، `s1` بدون نگاشت با شمارش قرائت و شیت‌ها |
| فونت و RTL | فونت Vazirmatn از `@fontsource` محلی بارگذاری شد؛ هیچ درخواست خارجی/CDN در شبکه نبود |

> این شواهد با fixture **ساختگی** (`tests/fixtures/synthetic_workbook.py`) گرفته شده‌اند و به‌معنای تأیید هیچ نتیجهٔ آزمایشگاهی نیستند. `A13` (بازتولیدپذیری محاسباتی) هنوز `PLANNED / NOT RUN` است؛ این برش هیچ محاسبه‌ای ندارد.

---

### شواهد پلن ۰۰۹ (`specs/009-accounts-and-roles`) — پایهٔ مجوز

| مورد | شاهد واقعی |
|---|---|
| default deny | کاربر بدون نقش روی `GET /api/imports/files` → `403` و `POST` هم پیش از خواندن بدنه `403` می‌شود؛ پس از اعطای `operator` همان درخواست `200` است |
| ثبت تلاش غیرمجاز | `SecurityEvent` با `action=permission_denied`، `actor_username` و `resource="GET /api/imports/files"`؛ بدون بار داده یا نام شخص |
| ماتریس نقش | `operator` = `import.view`+`import.upload`؛ `technical_manager` = همان + `rules.approve`+`results.approve`؛ `admin` = همه + `accounts.manage` |
| اصل چشم دوم | `assert_second_eye` برای سازنده → `second_eye_rejected` + رویداد؛ برای کاربر دیگر بی‌خطا |
| نقض با دلیل | مدیر با دلیل `reason` → رویداد `second_eye_override`؛ بدون دلیل/با نقش غیرمدیر → رد + رویداد |
| تغییر نقش | اعطا/سلب فقط توسط ادمین، هر تغییر یک `RoleAssignmentEvent` با کاربر، زمان و دلیل؛ تلاش غیرمجاز `403` + رویداد |
| گاردها | آخرین مدیر فعال قابل سلب نیست (`last_admin_guard`)، تغییر نقش خود ممنوع (`self_role_change_rejected`) |
| کاربر غیرفعال | با نقش معتبر هم `403` می‌گیرد و علت `inactive_account` ثبت می‌شود |

> این شواهد کاربران **ساختگی** تست هستند، نه حساب واقعی آزمایشگاه.

### شواهد پلن ۰۰۴ (`specs/004-qc-and-rule-versioning`) — نسخه‌دارسازی و گردش تأیید

| مورد | شاهد واقعی |
|---|---|
| پیش‌نویس مصرف نمی‌شود | `resolve_active_method` برای روش فقط‌پیش‌نویس `None` می‌دهد و `require_active_method` خطای `no_approved_method`؛ پس از تأیید همان نسخه resolve می‌شود |
| تغییر حد بدون کد (A26) | نسخهٔ ۲ پیش‌نویس از نسخهٔ مصوب ساخته می‌شود، حد به ۱۰۵ تغییر و تأیید می‌شود؛ نسخهٔ ۱ همچنان `approved` با حد ۱۱۰ و رویداد تأیید خودش |
| ویرایش درجا ممنوع | `save()` روی نسخهٔ مصوب، `QuerySet.update()`/`delete()` و تریگر PostgreSQL همه رد می‌کنند؛ API با ۴۰۹ و `hint` به `new-draft` پاسخ می‌دهد |
| چشم دوم | تأیید توسط سازنده ۴۰۳ `second_eye_rejected` + `SecurityEvent`؛ ادمین بدون دلیل ۴۰۳ و با دلیل ۲۰۰ + رویداد `second_eye_override` |
| مجوز (A34) | اپراتور روی `POST /api/rules/qc/{id}/approve` و `execution-mode` → ۴۰۳ و رویداد `permission_denied`؛ مسئول فنی → ۲۰۰ |
| حالت اجرا | پیش‌فرض `off`؛ تغییر فقط روی روش مصوب؛ نسخهٔ فرضی با `approved_auto` هم از سرویس و هم از قید پایگاه‌داده رد می‌شود |
| دادهٔ مرجع (A04) | عنصر بدون مقدار گواهی‌شده یا با مقدار منقضی → `reference_missing` و `auto_correction_allowed=False` |
| معیار نزدیک LOQ (A24) | با غلظت ۰٫۱ و کف ۰٫۵ حد کف (۲۵) اعمال می‌شود، با غلظت ۲ حد عمومی (۱۵)؛ نبود حد کف → `criterion_missing` |
| تعارض (A32) | دو مجموعهٔ قاعدهٔ متفاوت در یک دامنه → تأیید دوم ۴۰۹ `conflicting_rules`؛ نسخهٔ بالاتر همان مجموعه تعارض نیست |
| سنجاق نسخه | `VersionPin` فقط نسخهٔ مصوب را می‌پذیرد؛ نسخهٔ پیش‌نویس `version_not_approved` |
| هیچ حد پیش‌فرض | فیلدهای حد بدون `default`؛ قیدهای پایگاه‌داده حد صفر/منفی/واحد خالی/بازهٔ وارونه و `allow_extrapolation=True` را رد می‌کنند |

> همهٔ نسخه‌های آزمون **فرضی** و با برچسب `HYPOTHETICAL APPROVED RULE - NOT LAB APPROVED` ساخته شده‌اند؛ هیچ حد یا روش واقعی آزمایشگاه در این برش ادعا نشده است.

## قواعد ثبت نتیجه

1. وضعیت هر ردیف فقط با خروجی واقعی اجرا (`pytest -q` یا مدرک آزمون دستی امضاشده) از `NOT RUN` به `PASS`/`FAIL` تغییر می‌کند.
2. آزمون مقایسه با دادهٔ واقعی (۲–۳ نمونهٔ تأییدشده) بدون امضای مسئول فنی **PASS نیست**.
3. هر آزمون باید fixture ساختگیِ **برچسب‌دار** داشته باشد؛ عدد ساختگی نباید شبیه نتیجهٔ лабораторی واقعی باشد.
4. A20/A21/A22 آزمون دستی/زیرساختی هستند و با چک‌لیست امضاشده ثبت می‌شوند، نه با ادعا.
