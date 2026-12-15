# ماتریس رهگیری آزمون‌های پذیرش A01–A34

**وضعیت فعلی (به‌روزرسانی ۶ دسامبر ۲۰۲۶، پس از پلن ۰۱۵):** سیزده آزمون تست خودکار پاس‌شده دارند: **A01، A02، A03، A04، A06، A07، A09، A11، A12، A23، A24، A26، A32** و **A34** (پایهٔ مجوز در ۰۰۹ + مسیر فعال‌سازی قاعده در ۰۰۴ + مسیر کاربر در ۰۱۲ و ۰۱۳). **A19** و **A28** در موتور و API پوشش کامل دارند و مسیر رابط کاربری آن‌ها در ۰۱۳ آزموده شد؛ تأیید نهایی هر دو (مثل A13) به دادهٔ واقعی بی‌نام و امضای مسئول فنی نیاز دارد. **A30** بخش ذخیرهٔ حد نامعتبر پوشش دارد و بخش توقف موتور آن در ۰۰۵ است. مجموعهٔ کامل `backend/tests` روی **PostgreSQL واقعی** اجرا شد: `pytest tests -q` → **387 passed** (پس از ۰۱۵).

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
| A23 | متن، `<`، `>`، خانهٔ خالی، منفی؛ وضعیت معنایی حفظ و عدد ساختگی تولید نشود | S3 | `backend/tests/parser/test_value_states.py` + `backend/tests/api/test_preview_payload.py` + بازبینی مرورگر صفحهٔ `003` | **PASS (پارسر + API + UI)** — در مرورگر، پنج مقدار ویژه با متن خام خودشان دیده شدند: `<0.01` (کمتر از حد)، `>20` (بیشتر از حد)، `n.a.` (متن)، خانهٔ خالی `L7` (خالی) و `-0.5` (منفی)؛ هیچ‌کدام به عدد تبدیل نشد و توزیع هشت‌گانه با شمارش نمایش داده شد. ۰۱۵: در خروجی، `<` و `>` فقط با سیاست مصوب و منفی/صفر هرگز تبدیل نمی‌شوند (`test_qualifier_policy.py`) |

## ب) روش، QC و تصحیح

| آزمون | سناریو | گام | فایل تست پیشنهادی | وضعیت |
|---|---|---|---|---|
| A04 | مقدار مرجع QC موجود نیست؛ QC «نامشخص/در انتظار مرجع» و بدون ضریب خودکار | S6/S7 | `backend/tests/rules/test_reference_missing.py` | PASS (سرویس مرجع؛ اعمال در موتور ۰۰۵) |
| A05 | QC در محدودهٔ SOP؛ نتیجه صرفاً به‌خاطر قبولی QC ضرب نشود | S7 | `backend/tests/correction/test_accepted_qc_no_multiply.py` | **PASS (موتور ۰۰۵)** — با QC قبول و قاعدهٔ مصوب در حالت `off`، مقدار رسمی برابر خام ماند؛ Proposed تهی |
| A06 | QC خارج از حد؛ هشدار + جلوگیری از انتشار، بدون ضرب خودکار | S6/S7 | `backend/tests/rules/test_out_of_limit_blocks.py` | PASS (مسدودسازی انتشار؛ اجرای موتور در ۰۰۵) |
| A08 | روش بلنک را قبلاً در دستگاه اعمال کرده؛ تفریق دوباره رخ ندهد | S7 | `backend/tests/correction/test_no_double_blank.py` | **PASS (موتور ۰۰۵)** — `double_blank_subtraction`؛ حالت نامعلوم دستگاه → `device_blank_state_unknown` و بازبینی |
| A09 | دو طول‌موج برای یک عنصر؛ طول‌موج مبنا از روش، تغییر موردی فقط با دلیل | S6 (+S8) | `backend/tests/rules/test_wavelength_policy.py` | PASS |
| A24 | QC نزدیک LOQ؛ معیار غلظت‌محور روش، نه حد عمومی | S6 | `backend/tests/rules/test_near_loq_criterion.py` | PASS |
| A26 | مسئول فنی حد QC یک عنصر را تغییر دهد؛ نسخهٔ جدید پس از تأیید، بدون تغییر کد و بدون اثر بر نسخهٔ قبلی | S6 | `backend/tests/rules/test_rule_versioning.py`؛ مسیر کاربر (۰۱۲): `frontend/src/pages/settings/RulesPage.tsx`, `MethodVersionForm.tsx`, `QcRuleTable.tsx` و `backend/tests/rules/test_rules_ui_access.py` | PASS (سرور)؛ مسیر UI فقط build/بازبینی، بدون تست مرورگر |
| A27 | QC قبول ولی حالت `off`؛ نتیجه در هیچ ضریبی ضرب نشود | S7 | `backend/tests/correction/test_mode_off.py` | **PASS (موتور ۰۰۵)** — با ضریب ۲ ثبت‌شده، مقدار رسمی ۸٫۰۰ ماند و اعمال ثبت‌شده `refused` است |
| A28 | روش روی `preview`؛ ضریب و نتیجهٔ فرضی نمایش، نتیجهٔ رسمی بدون تغییر | S7 | `backend/tests/correction/test_mode_preview.py` | **PASS (موتور ۰۰۵)** — «Proposed ۱۹٫۶۰» و «Official ۹٫۸۰» جدا ذخیره شدند. نمایش (۰۱۳): ستون «پیشنهادی» با برچسب «پیشنهاد» و ستون جدای «مقدار رسمی» در `pages/review/ResultsTable.tsx`؛ `test_run_results.py` مقدار پیشنهادی را از رسمی جدا می‌سنجد |
| A29 | `approved_auto` با داده/فرمول/محدودهٔ مجاز؛ اعمال صحیح و ذخیرهٔ ردپا | S7 | `backend/tests/correction/test_mode_approved_auto.py` | **PASS (موتور ۰۰۵)** — با شش گارد، ۸٫۰۰×۲=۱۶٫۰۰ و ردپای چهارگامی؛ بدون QC قبول → `needs_review` |
| A30 | QC صفر، واحد ناسازگار یا خارج بازه؛ توقف محاسبه و ثبت نیاز به بررسی | S7 | ذخیره: `backend/tests/rules/test_no_default_threshold.py`؛ توقف موتور: `backend/tests/correction/test_invalid_inputs_stop.py` | **PASS** — ذخیرهٔ حد نامعتبر رد می‌شود و موتور با مشاهدهٔ صفر (یا واحد ناسازگار) متوقف و `needs_review` ثبت می‌کند؛ هیچ عدد جایگزینی ساخته نشد |
| A31 | تغییر بعدی نسخهٔ قواعد؛ گزارش قبلی ثابت، بازپردازش نسخهٔ نتیجهٔ تازه | S7/S8 | `backend/tests/results/test_rule_change_immutability.py`، `backend/tests/reporting/test_pdf_version_stability.py` | **PASS** — نسخهٔ ۲ نتیجهٔ تازه ساخت و نتیجهٔ نسخهٔ ۱ ثابت ماند؛ ۰۲۱: PDF نسخهٔ ۱ پس از انتشار نسخهٔ ۲ همان بایت‌ها و همان SHA-256 را دارد |
| A32 | دو قاعدهٔ فعال متناقض در یک دامنه؛ توقف پردازش بدون انتخاب سلیقه‌ای | S6/S7 | `backend/tests/rules/test_conflicting_rules.py`؛ پیش از تأیید در UI (۰۱۲): `test_preview_endpoint.py::test_preview_reports_a_conflict_in_the_same_domain` و `ApprovalModal` با دکمهٔ غیرفعال | PASS |
| A33 | درخواست QC زمانی خارج از بازهٔ دو کنترل معتبر؛ برون‌یابی ممنوع | S7 | `backend/tests/correction/test_no_extrapolation.py` | **PASS (موتور ۰۰۵)** — درون‌یابی خطی داخل بازه؛ بیرون بازه `no_extrapolation` و یک کنترل `insufficient_controls` |
| A34 | کاربر عادی تلاش برای فعال‌کردن قاعدهٔ مصوب؛ رد + ثبت رویداد | S6 | پایهٔ مجوز: `backend/tests/accounts/test_capability_matrix.py`؛ فعال‌سازی قاعده: `backend/tests/rules/test_activation_permission.py`؛ مسیر کاربر (۰۱۱): `backend/tests/accounts/test_login_flow.py` و منوی ساخته‌شده از `capabilities` در `AppShell.tsx`؛ پنل قواعد (۰۱۲): `backend/tests/rules/test_rules_ui_access.py`؛ بازبینی نتایج (۰۱۳): `tests/review/test_reason_required.py::test_operator_cannot_change_and_the_attempt_is_recorded` و `test_bulk_approve_guard.py::test_operator_cannot_use_bulk_approval` — ۴۰۳ + `SecurityEvent` | PASS |

## ج) نتایج و گزارش

| آزمون | سناریو | گام | فایل تست پیشنهادی | وضعیت |
|---|---|---|---|---|
| A10 | مقدار خارج از محدودهٔ خطی؛ ارجاع به رقیق‌سازی و حفظ قرائت اولیه | S7 | `backend/tests/correction/test_out_of_range_retest.py` | **PASS (موتور ۰۰۵)** — مقدار ۲۵ با حد خطی ۲۰ → `retest_or_dilution_required` و خام ثابت؛ چرخهٔ کامل رقیق‌سازی/انتخاب قرائت در ۰۱۶ ساخته شد (۲۶ تست، بخش «شواهد پلن ۰۱۶»). نمایش (۰۱۳): ردیف فقط `retest.required=true` و پیوند غیرفعال به پلن ۰۱۶ می‌گیرد؛ هیچ مدل/مسیر موازی ساخته نشد (`test_retest_request_link.py`). ۰۱۵: حد بالا/پایین عنصر ثبت می‌شود و `format_result` وضعیت `above` را می‌دهد؛ `review_only` یعنی «نیازمند رقیق‌سازی» و بدون نشانهٔ `>` (`test_qualifier_policy.py`) |
| A11 | `s1` در خام و `BMU-S1` در گزارش؛ بدون نگاشت تأییدشده تطبیق قطعی نشود | S4 | `backend/tests/imports/test_id_mapping.py` + `test_status_gate.py` + `test_mapping_conflict.py` | **PASS** (۱۶ تست، PostgreSQL واقعی): پیش از تأیید نگاشت پیش‌نویس می‌ماند و فایل در `NEEDS_MAPPING` است؛ پس از تأیید همهٔ شناسه‌ها فایل `READY_FOR_QC` می‌شود؛ هر تغییر رویداد جدا در `MappingEvent` دارد؛ تعارض بین دو فایل آشکار و بدون حل خودکار می‌ماند؛ تطبیق فقط متنی و حساس به حروف است |
| A13 | همان فایل/نسخهٔ روش دوباره پردازش شود؛ خروجی محاسباتی بازتولیدپذیر | S5/S7/S8 | `backend/tests/results/test_reproducibility.py`، `backend/tests/audit/test_verify_dataset.py` | **PARTIAL** — بازتولید با fixture ساختگی پاس شد؛ ۰۲۲ ابزار بازرسی بسته (`verify_dataset`) آماده شد اما هیچ دادهٔ بی‌نام و هیچ امضای کارشناسی نرسیده است؛ PASS نهایی مسدود (Q45) |
| A14 | گزارش ۲۷ عنصر؛ ترتیب، واحد، حدها، `Sample NO.` و `Lab. NO.` درست | S8 | `backend/tests/reporting/test_xlsx_layout.py`، `test_missing_value_blank.py` | **PASS در سطح ساختار (۰۰۶)** — ترتیب ۲۷ عنصر از قالب، واحد در سطر ۲، `Sample NO.`/`Lab. NO.`، سلول ناموجود خالی؛ قالب نهایی هنوز تأیید مسئول فنی ندارد (T024). ۰۱۵: ستون‌های «Limit status» و «Uncertainty» به شیت داخلی اضافه شد، شیت مشتری بی‌تغییر ماند، و گزارش بدون حد پایین گزارش صادر نمی‌شود. ۰۲۱: PDF فارسی همان مقدار نمایشی (`format_result`)، شمارهٔ گزارش و نسخه را نشان می‌دهد؛ چیدمان نهایی هنوز تأیید مسئول فنی ندارد (Q21/Q44) |
| A19 | تغییر نتیجهٔ تأییدشده؛ نسخهٔ جدید + دلیل + تأیید دوباره | S8 | `backend/tests/reporting/test_result_versioning.py` | **PASS (۰۰۶)** — بدون دلیل رد می‌شود؛ با دلیل نسخهٔ ۲ (`draft`) ساخته و نسخهٔ ۱ دست‌نخورده می‌ماند؛ فقط نقش علمی تأیید می‌کند. مسیر کاربر (۰۱۳): `tests/review/test_reason_required.py` — دلیل اجباری با کد `reason_required`، مقدار خام و رسمی پس از تغییر ثابت، قفل خوش‌بینانه ۴۰۹ |
| A25 | خروجی قدیمی حاوی نام شخص؛ دادهٔ منتشرشده بی‌نام‌سازی شود | S2/S8 | `backend/tests/reporting/test_anonymization.py`، `backend/tests/audit/test_verify_dataset.py` | **PASS (۰۰۶ + ۰۲۰)** — شمارهٔ تلفن/کد ملی در خروجی مشتری حذف می‌شود؛ ۰۲۲: ابزار بازرسی بستهٔ آزمون، کد ملی/تلفن/ایمیل/مسیر ویندوزی/نام واقعی را پیدا می‌کند و `MANIFEST.md` با SHA-256 می‌نویسد (۷ تست) |

## د) پذیرش و پروژه (فاز ۲)

| آزمون | سناریو | گام | فایل تست پیشنهادی | وضعیت |
|---|---|---|---|---|
| A15 | دو کاربر هم‌زمان پذیرش؛ شمارهٔ ماهانه بدون تکرار | P2 | `backend/tests/samples/test_concurrent_sequence.py` | **PASS روی PostgreSQL (۰۰۷)** — ۵۰ درخواست هم‌زمان، ۵۰ شمارهٔ پیوستهٔ یکتا؛ این تست روی SQLite خودکار skip می‌شود چون قفل سطری ندارد |
| A16 | گذر از آبان به آذر؛ شمارهٔ آذر از `1405-09-0001` | P2 | `backend/tests/samples/test_jalali_rollover.py` | **PASS (۰۰۷)** — ۱۴۰۵-۰۸-۳۰ → ۱۴۰۵-۰۹-۰۰۰۱، سال نو ۱۴۰۶-۰۱-۰۰۰۱ و مرز نیمه‌شب با `jdatetime` |
| A17 | نمونهٔ داخلی و خارجی؛ ثبت مشخصات آورنده و تفکیک گزارش | P2 | `backend/tests/samples/test_origin_separation.py`، `test_test_requests.py` | **PASS (۰۰۷ + ۰۱۷)** — تفکیک داخلی/خارجی، آورندهٔ اجباری و دید محدود در ۰۰۷؛ ۰۱۷ درخواست آزمون با عناصر بررسی‌شده، هشدار درخواست تکراری و هشدار درخواست بدون عنصر را افزود |
| A18 | فایل ۱۰۰ نمونه از پروژه‌های مختلف؛ هر شناسه به پروندهٔ خودش | P2 | `backend/tests/samples/test_multi_project.py`، `test_status_transitions.py`، `test_search.py`، `test_device_list_export.py` | **PASS در سطح اتصال و خروجی فهرست (۰۰۷ + ۰۱۷ + ۰۱۸)** — همان شناسه در دو پروژه مجاز، تکرار در یک پروژه رد و پروندهٔ پروژهٔ دیگر پذیرفته نیست؛ ۰۱۷ نمای پرونده و ۰۱۸ فهرست CSV/XLSX با ستون پایدار و برچسب هشدار را افزودند |

> در فاز ۱، `Lab. NO.` فقط از نگاشت دستی تأییدشده پر می‌شود؛ داده‌های واقعی نمونه‌ها تا فاز ۲ موجود نیست.

## ه) بهره‌برداری

| آزمون | سناریو | گام | فایل تست پیشنهادی | وضعیت |
|---|---|---|---|---|
| A20 | بدون اینترنت عمومی؛ ورود، پردازش، UI، فونت، نمودار و خروجی کار کنند | OPS | `ops/OFFLINE_CHECKLIST.md` (رویه آماده، اجرا نشده)؛ پس از ۰۱۱: `dist/index.html`، CSS و JS هیچ درخواست CDN ندارند و فونت از `@fontsource` محلی بار می‌شود | **BLOCKED (۰۰۸)** — چک‌لیست ۱۲ گامی نوشته شد؛ بازرسی `dist` هر دو بار هیچ منبع خارجی نشان نداد؛ اجرای واقعی روی ماشین با شبکهٔ قطع و امضای مالک انجام نشده است |
| A21 | چند کاربر هم‌زمان نتایج را ببینند؛ بدون تداخل/ازدست‌رفتن داده و با کنترل ویرایش | OPS | `backend/tests/samples/test_roles.py`، `test_concurrent_sequence.py` | **PARTIAL (۰۰۷)** — کنترل ویرایش سرورساید (اپراتور رد + ثبت `SecurityEvent`) و هم‌زمانی پذیرش پاس شد؛ مشاهدهٔ هم‌زمان چند کاربر در UI با پلن ۰۱۱/۰۱۴ بررسی می‌شود |
| A22 | از کار افتادن سرور/دیسک؛ بازیابی داده و فایل خام/گزارش از بکاپ جدا | OPS | `ops/RESTORE_DRILL.md` + `ops/scripts/{backup,verify-backup,restore,compare-restore}.ps1` | **BLOCKED (۰۰۸)** — چهار اسکریپت نوشته و از نظر syntax تأیید شدند (۵/۵ OK) ولی تمرین واقعی روی دیسک جدا و دیتابیس تمرینی اجرا نشده؛ A22 پاس نیست |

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

### شواهد پلن ۰۱۱ (`specs/011-app-shell-and-auth-ui`) — ورود، نشست و پوسته

| مورد | شاهد واقعی |
|---|---|
| ۴۰۱ بدون نشست | `GET /api/accounts/me` بدون کوکی → `401` با بدنهٔ JSON؛ `SessionAuthentication401` سرآیند `WWW-Authenticate` می‌دهد |
| CSRF | `POST /api/auth/login/` بدون هدر `X-CSRFToken` → `403` و هیچ `AuthEvent` ساخته نمی‌شود؛ نشست هم باز نمی‌شود |
| ورود موفق | `test_successful_login_opens_a_session_and_records_an_event` → `200`، `roles == ["operator"]`، `me` قابل خواندن، رویداد `login_succeeded` |
| ورود ناموفق | پیام خنثی `invalid_credentials`، رویداد `login_failed`، بدون فیلد گذرواژه در مدل |
| حساب غیرفعال | پیام `inactive_account` + رویداد `login_failed` با کاربر، بدون نشست |
| خروج | `204`، سپس `me` → `401`، رویداد `logout`؛ خروج بدون نشست → `401` و بدون توکن CSRF → `403` |
| منوی نقش‌آگاه | `AppShell.tsx` آیتم‌ها را با `capabilities` فیلتر می‌کند؛ مسیر `/rules` برای اپراتور `ForbiddenPage` می‌دهد و API همان مسیر مستقل ۴۰۳ است |
| دارایی محلی | `npm run build` موفق؛ `dist/index.html` و CSS هیچ `http(s)` خارجی ندارند |

> حساب‌های تست ساختگی‌اند (`operator1`، `inactive1`) و هیچ هویت واقعی آزمایشگاه در تست‌ها ساخته نشده است.

### شواهد پلن ۰۱۳ (`specs/013-expert-review-ui`) — بازبینی نتایج و تغییر با دلیل

| مورد | شاهد واقعی |
|---|---|
| حکم جدا برای هر عنصر | نوبت ساختگی با چهار ردیف (Cu قبول، Zn QC رد، Pb `<0.01`، Cd نیازمند رقیق‌سازی)؛ API سه وضعیت متفاوت را در یک نوبت برمی‌گرداند و هیچ حکم یکپارچه‌ای ساخته نمی‌شود (`test_each_element_keeps_its_own_verdict`) |
| حفظ متن اصلی | مقدار `<0.01` با `raw_text="<0.01"`، `value_state="less_than"` و `raw_value=None` برمی‌گردد؛ صفر یا عدد جعلی ساخته نمی‌شود (`test_less_than_value_keeps_its_original_text`) |
| زنجیرهٔ محاسبه | `tests/review/test_run_results.py` ردیف `trace` پاسخ API را با `CalculationTrace` پایگاه‌داده برابر می‌سنجد؛ `TraceDrawer` فقط همین داده را نمایش می‌دهد |
| دلیل اجباری (A19) | `POST /api/reporting/results/{id}/review/` با دلیل خالی → ۴۰۰ `reason_required` و بدون نسخهٔ تازه؛ با دلیل → نسخهٔ ۲ `draft` با `supersedes` |
| تغییرناپذیری خام | پس از تغییر دستی، `raw_value` و `official_value` نتیجه در پایگاه‌داده تغییر نمی‌کند (`test_a_manual_change_never_touches_the_raw_value`) |
| قفل خوش‌بینانه | `expected_version_no` نادرست → ۴۰۹ `stale_result` با `current_version_no` و بدون نوشتن نسخه |
| تأیید گروهی | ردیف دارای QC رد با کد `open_warning` کنار گذاشته می‌شود و فقط ردیف پاک تأیید می‌شود (`test_warned_row_is_skipped_and_clean_row_is_approved`) |
| مجوز (A34) | اپراتور روی تغییر و تأیید گروهی → ۴۰۳ و رویداد `permission_denied` با مسیر درخواست |
| رقیق‌سازی (بخشی از A10) | ردیف `retest_or_dilution_required` فقط `retest.required=true`، `available=false` و `plan=016-dilution-and-retest-cycle` می‌گیرد؛ `resolve('/api/reporting/retest-requests/')` → `Resolver404` |

> همهٔ ردیف‌ها از `tests/fixtures/review_data.py` می‌آیند: فایل با نام `synthetic-review-*.xlsx` و مقادیر ساخته‌شده؛ هیچ فایل یا نتیجهٔ واقعی آزمایشگاه در این شواهد نیست. صفحهٔ `/review` در مرورگر باز نشده و فقط `tsc`/`vite build` و تست API اجرا شده است.

### شواهد پلن ۰۱۴ (`specs/014-dashboard-and-report-ui`) — داشبورد اول و صفحهٔ گزارش

| مورد | شاهد واقعی |
|---|---|
| عدد از دادهٔ واقعی (بند ۱۰) | `GET /api/dashboard/summary/` شش کارت را فقط با `QuerySet.count()` روی ردیف‌های ذخیره‌شده می‌سازد؛ هیچ تجمیعی در مرورگر نیست (`tests/dashboard/test_summary_counts.py`) |
| برابری کارت و فهرست (SC-001) | `test_summary_numbers_match_the_destination_lists`: شمار خطای پارس، کد بی‌تطبیق، فایل بدون روش و QC قبول/رد با `count` فهرست‌های مقصد (`/api/imports/files?filter=…`، `/api/dashboard/qc-evaluations/`) و با `counts` صف (`/api/dashboard/pending/`) برابر است |
| حالت خالی بدون عدد/نمودار ساختگی | دیتابیس خالی → همهٔ کارت‌ها صفر، سه صف خالی و `points=[]` و `elements=[]`؛ کامپوننت نمودار `Empty` نشان می‌دهد (`test_empty_state.py`) |
| نمودار روند QC | `GET /api/dashboard/qc-trend/?element=Cu` فقط `QcEvaluation` ثبت‌شده را برمی‌گرداند؛ عنصر بدون QC → `count=0` و `points=[]`، بدون خط صفر (`test_qc_trend.py`) |
| فهرست گزارش‌ها (A14/A25 نمایش) | `GET /api/reports/` شماره، نسخه، نوع، وضعیت، سازنده، مجموعه و `download_url` را برمی‌گرداند (`test_manager_issues_a_report_and_list_shows_it`) |
| دسترسی بسته (A34) | اپراتور روی `POST /api/reports/` → ۴۰۳؛ کاربر بدون نقش روی دانلود → ۴۰۳؛ بی‌نشست → ۴۰۱ |
| تغییرناپذیری نسخه (SC-004) | پس از صدور نسخهٔ ۲ با همان شماره، هش و مسیر فایل نسخهٔ ۱ تغییر نمی‌کند و دانلود آن ۲۰۰ است (`test_previous_revision_stays_downloadable_and_unchanged`) |
| ثبت دانلود (SC-003) | هر دانلود یک `ReportDownloadEvent` با کاربر می‌سازد؛ همان مسیر پلن ۰۰۶ با مجوز `import.view` (`test_previous_revision_stays_downloadable_and_unchanged`) |
| صف اقدام (FR-008) | `GET /api/dashboard/pending/` سه صف می‌دهد: فایل بدون روش مصوب، فایل با نگاشت تأییدنشده، نتیجهٔ نیازمند بررسی؛ عدد هر صف همان `count` فهرستش است |

> داده‌ها از `tests/dashboard/fixtures.py` (نام `synthetic-*`) و `tests/fixtures/report_data.py` می‌آیند. صفحه‌های `/`، `/qc` و `/reports` در مرورگر باز نشده‌اند؛ فقط `tsc`/`vite build` و تست API اجرا شده است. آزمون A25 با دادهٔ واقعی بی‌نام و امضای مسئول فنی همچنان باز است.

## شواهد پلن ۰۱۵ — حدود اندازه‌گیری و سیاست اعداد (۶ دسامبر ۲۰۲۶)

| موضوع | شاهد | وضعیت |
|---|---|---|
| چهار حد جدا (A10/A14) | `MeasurementLimit` با یکتایی `(version, element, limit_kind)`، واحد اجباری و مقدار نامنفی؛ واحد عنصر یکسان می‌ماند (`test_limits_validation.py`) | **PASS (بک‌اند)** |
| ترتیب حدها | حد پایین > حد بالا و MDL > LOQ رد می‌شود و ردیف نیمه‌نوشته با `transaction.atomic` برنمی‌گردد | **PASS** |
| نسخه‌دار ماندن (SC-003) | حد فقط روی پیش‌نویس ثبت می‌شود؛ مقدار روی نسخهٔ مصوب با `ImmutableVersionError`/`version_locked` رد می‌شود | **PASS** |
| برچسب خنثی (FR-002) | تا `meaning_confirmed=False` برچسب «حد گزارش فعلی» است؛ پس از تأیید «حد تشخیص (MDL)» | **PASS** |
| `<` و `>` (A23) | فقط با سیاست مصوب؛ `>` بدون اجازه به `needs_dilution` تبدیل می‌شود و نشانه نمی‌گذارد | **PASS (سرویس خروجی)** |
| منفی/صفر (A23) | منفی هرگز صفر یا مقدار دیگر نمی‌شود؛ پرچم `negative` دارد؛ صفر فقط با `report_raw` صفر می‌ماند | **PASS** |
| ارقام معنادار (A14) | `round_significant` فقط کپی را برای نمایش گرد می‌کند؛ `ResultVersion.value` و `ResultValue.official_value` بدون تغییر می‌مانند | **PASS** |
| عدم قطعیت خالی | ستون «Uncertainty» شیت داخلی خالی می‌ماند، نه صفر | **PASS** |
| مسدودسازی انتشار (SC-004) | `issue_report()` با `limit_not_defined` متوقف می‌شود اگر حد پایین گزارش عنصر ثبت نشده باشد | **PASS** |
| snapshot حد در گزارش | `ReportVersion.limits_snapshot`؛ تغییر حد در پیش‌نویس جدید، snapshot گزارش پیشین را عوض نمی‌کند | **PASS** |

> آزمون با دادهٔ ساختگی و برچسب‌دار (`tests/fixtures/*`) اجرا شد. صفحه یا رابط کاربری تازه‌ای در این پلن ساخته نشد؛ پیش‌نویس سیاست و مقادیر حد هنوز از API و پنل ۰۱۲ وارد می‌شوند و باید توسط مسئول فنی پر شوند. Q12–Q14 باز است: تا آن زمان هر چهار سیاست «تعریف‌نشده» است و گزارش هیچ `<`/`>` تولید نمی‌کند.

## شواهد پلن ۰۱۶ — چرخهٔ رقیق‌سازی و آزمون تکراری (۶ دسامبر ۲۰۲۶)

| موضوع | شاهد | وضعیت |
|---|---|---|
| حفظ قرائت اولیه (A10) | `DilutionEvent.base_reading`، `RetestRequest.base_reading` و `ReadingSelection.selected_reading` همه `PROTECT`؛ حذف قرائت پایه `ProtectedError` می‌دهد (`test_the_first_reading_cannot_be_deleted`) | **PASS** |
| عامل رقیق‌سازی (SC-004) | `CheckConstraint` مثبت‌بودن عامل و بررسی سرویس؛ صفر، منفی و واحد خالی با کد پایدار رد می‌شوند (`test_dilution_validation.py`) | **PASS** |
| علت و کاربر | رقیق‌سازی، درخواست تکرار و انتخاب بدون علت رد می‌شوند؛ هر ردیف `actor`/`requested_by`/`recorded_by` دارد | **PASS** |
| انتخاب قرائت (SC-002) | انتخاب تازه ردیف قبلی را `superseded_at` می‌کند و حذف نمی‌کند؛ دو قرائت هر دو باقی می‌مانند (`test_a_new_selection_supersedes_instead_of_deleting`) | **PASS** |
| یکتایی انتخاب فعال | قید جزئی `uniq_active_selection_per_element` روی `(cycle, element)` با شرط `superseded_at IS NULL` | **PASS** |
| فقط‌افزودنی بودن | بازنویسی `DilutionEvent`/`RetestReading`/`RetestCycle` و حذف `ReadingSelection` با `RetestError` رد می‌شود | **PASS** |
| بازپردازش نسخه‌دار (FR-008) | دو نسخهٔ روش روی یک مقدار → دو `ResultValue`؛ `official_value` قبلی ثابت و بازنویسی آن `ImmutableTraceError` (`test_no_silent_replace.py`) | **PASS** |
| ارجاع در گزارش (FR-007) | ستون‌های «Reading source» و «Dilution» در شیت داخلی از نگاشت تأییدشده پر می‌شوند؛ شیت مشتری بی‌تغییر | **PASS (شیت داخلی)** |
| چرخهٔ باز/بسته | بستن بدون قرائت مجدد ۴۰۹ `cycle_without_result`؛ چرخهٔ بسته رکورد تازه نمی‌پذیرد (`cycle_closed`) | **PASS** |
| مجوز (A34) | رقیق‌سازی و درخواست با `import.upload`؛ انتخاب قرائت با `results.approve`؛ اپراتور روی `/api/retest/select` ۴۰۳ | **PASS** |

> داده‌ها فقط از `tests/fixtures/retest_data.py` و `tests/fixtures/engine_data.py` با نام `SYN-RT-*`/`synthetic-*` می‌آیند. پنل `RetestCyclePanel` فقط `tsc`/`vite build` شده و در مرورگر باز نشده است. PASS نهایی A10 با دادهٔ واقعی بی‌نام و امضای کارشناس در پلن ۰۲۲ می‌ماند.

## شواهد پلن ۰۱۷ — پیگیری نمونه، درخواست آزمون و پرونده (۶ دسامبر ۲۰۲۶)

| موضوع | شاهد | وضعیت |
|---|---|---|
| درخواست با عناصر مجاز (A17) | `TestRequest.requested_elements` در برابر فهرست عناصر نسخهٔ روش یا فهرست عناصر فعال بررسی می‌شود؛ `element_not_in_method` و `unknown_element` (`test_test_requests.py`) | **PASS** |
| دو درخواست برای یک نمونه (SC-001) | هر دو `TestRequest` ذخیره و در `GET .../requests/` دیده می‌شوند | **PASS** |
| درخواست تکراری | بدون `confirm_duplicate` کد `duplicate_request` (۴۰۹)؛ با تأیید `duplicate_confirmed=true` | **PASS** |
| درخواست بدون عنصر | ذخیره با `element_warning=true` و برچسب «بدون عنصر — با هشدار» در UI | **PASS** |
| مسیر وضعیت (SC-002) | `STATUS_FLOW`: پذیرش → صف → نتیجه → بازبینی → گزارش؛ هر گام یک `SampleStatusEvent` با کاربر، زمان و علت | **PASS** |
| گذار نامجاز (FR-003) | پرش از «پذیرش‌شده» به «گزارش‌شده» با ۴۰۹ `transition_not_allowed`؛ رویداد ساخته نمی‌شود | **PASS** |
| بازگشت از «گزارش‌شده» | فقط با `allow_backward` و مجوز `results.approve` و دلیل؛ اپراتور همان درخواست را ۴۰۹ می‌گیرد | **PASS** |
| حذف ممنوع، باطل مجاز (SC-003) | `Sample.delete()` همیشه رد می‌شود؛ `POST .../void/` با دلیل، `voided_at` و رویداد `accepted → voided`؛ نمونهٔ گزارش‌شده باطل نمی‌شود | **PASS** |
| جست‌وجو (SC-004) | کد پذیرش نتیجهٔ یکتا می‌دهد؛ جست‌وجو با شناسهٔ مشتری، عنوان پروژه و شناسهٔ خام نگاشت هم کار می‌کند | **PASS** |
| نگاشت تأییدنشده (FR-004) | نتیجهٔ متصل به نگاشت `draft` با `mapping_status=draft` و برچسب «نگاشت تأییدنشده» برمی‌گردد | **PASS** |
| نمای پرونده (FR-005) | `GET /api/samples/cases/{id}/` شمار هر وضعیت را از دیتابیس می‌دهد، نه از مرورگر | **PASS** |
| پروندهٔ خودکار (FR-006) | نمونهٔ بدون پرونده با `AUTO-<reception_number>` وصل می‌شود و رویداد `case_changed` می‌گیرد | **PASS** |
| مجوز (A21) | خواندن با `import.view`، نوشتن با `import.upload`، باطل‌سازی با `results.approve`؛ اپراتور روی `/void/` ۴۰۳ می‌گیرد | **PASS** |

> دادهٔ تست فقط ساختگی است: نمونه‌های `SYN-*`، پروندهٔ `C1`، روش `SYN-METHOD` و فایل `synthetic-track.xlsx`. صفحه‌های `/samples`، `/samples/:id` و `/cases/:id` فقط build شده‌اند و در مرورگر باز نشده‌اند.

## شواهد پلن ۰۱۸ — فهرست دستگاه و برچسب‌ها (۶ دسامبر ۲۰۲۶)

| موضوع | شاهد | وضعیت |
|---|---|---|
| ستون‌های پایدار (FR-001) | قالب عمومی چهار ستون `Acceptance code, Lab. NO., Sample type, Requested elements`؛ ترتیب از قالب نسخه‌دار می‌آید نه از دیکشنری (`test_the_csv_keeps_the_column_order…`) | **PASS** |
| CSV و XLSX (FR-001) | CSV با BOM و خط هشدار؛ XLSX با هشدار در ردیف ۱، سرستون در ردیف ۳ و ردیف داده از ۴ | **PASS** |
| برچسب هشدار (FR-002, SC-002) | خط اول CSV، ردیف اول XLSX، سرستون `X-Device-List-Warning` و متن روی برچسب؛ متن ثابت `WARNING_TEXT` | **PASS** |
| نسخهٔ قالب (FR-003, SC-003) | نسخهٔ تأییدشده در `save()` قفل است؛ نسخهٔ تازه شمارهٔ بعدی می‌گیرد و نسخهٔ قبلی `retired` می‌شود؛ ساختن/تأیید قالب با اپراتور ۴۰۳ | **PASS** |
| بازتولید خروجی قدیمی (T016) | همان نسخهٔ منسوخ دوباره همان بایت‌ها را می‌دهد (`again.content == old.content`) | **PASS** |
| کپی کد (FR-004) | `CopyCodeButton` روی هر ردیف فهرست؛ `navigator.clipboard` با پیام خطای صریح در صورت رد مرورگر | **PASS (کد؛ در مرورگر دیده نشده)** |
| برچسب چاپی (FR-005) | `GET /api/samples/samples/<pk>/label.svg` با QR محلی (`segno`) به‌صورت data URI؛ کد و پروژه به‌صورت متن؛ بدون هیچ آدرس خارجی در SVG | **PASS** |
| باطل‌شده (FR-006) | پیش‌فرض حذف با شمارش در `DeviceListExport.excluded_voided` و هدر `X-Device-List-Excluded-Voided`؛ با `include_voided=1` برمی‌گردد | **PASS** |
| رویداد خروجی (FR-007) | `DeviceListExport` (فقط‌افزودنی) با کاربر، زمان، فیلترها، شمار ردیف و SHA-256 | **PASS** |
| آفلاین (FR-008, SC-004) | `segno` خالص پایتون؛ بازرسی `dist` هیچ درخواست زمان‌اجرا به بیرون نشان نداد (فقط رشته‌های خطای کتابخانه‌ها) | **PASS** |
| شمارهٔ تکراری (T011) | هر کد پذیرش یک‌بار در فایل می‌آید | **PASS** |

> آزمون واقعی دستگاه انجام نشده است: هیچ فایل فهرست در نرم‌افزار دستگاه بار نشد و قالب دقیق دستگاه (Q15) هنوز تأیید نشده؛ به همین دلیل همهٔ خروجی‌ها برچسب «نیازمند آزمون دستگاه» دارند.

## شواهد پلن ۰۲۰ — نگهداری داده، حذف قانونی و حسابرسی (۱۴ دسامبر ۲۰۲۶)

| مورد | شاهد واقعی |
|---|---|
| سیاست «تعریف‌نشده» | بدون `RetentionPolicy` یا با `days=None`، `retention_report` و `eligible_samples` فهرست خالی برمی‌گردانند؛ هیچ حذف خودکاری رخ نمی‌دهد (`tests/audit`) |
| مهلت کوتاه → فهرست درست | با `days=1` و نمونهٔ ۱۰ روزه، فقط آن نمونه فهرست می‌شود و داده تغییر نمی‌کند |
| حذف قانونی دو مرحله | `request_redaction` + `approve_redaction` با `--confirm`/`confirm=True`؛ بدون تأیید دوم `AuditError confirmation_required` |
| حفظ سوابق علمی | پس از حذف، `Sample` و شناسهٔ پذیرش و وضعیت ثابت می‌مانند؛ فقط `bringer_name/org/phone` و `client_reference` خالی می‌شوند |
| رویداد حذف | `RedactionRequest` با وضعیت `completed`، دلیل، درخواست‌کننده و تأییدکننده ثبت می‌شود |
| تکرار | درخواست برای رکورد already-redacted → `already_redacted` با پیام «قبلاً انجام شده» |
| دومین چشم | تأیید توسط همان درخواست‌کننده → `second_eye_rejected` + `SecurityEvent` |
| لاگ چرخشی | `settings.LOGGING` با `RotatingFileHandler` (`maxBytes=5MB`, `backupCount=5`) و فیلتر `SensitiveDataFilter` |
| پاک‌سازی لاگ | کد ملی ۱۰رقمی، گذرواژه/توکن و رشته‌های ۲۴+ کاراکتر از پیام لاگ حذف می‌شوند |
| خروجی حسابرسی | `GET /api/audit/export?from=&to=` CSV با ستون‌های `created_at,actor,action,resource,detail` و ثبت `AuditExport` |
| مجوز | هر دو endpoint فقط برای `admin`؛ اپراتور/مسئول فنی → ۴۰۳ |
| مدیریتی | `manage.py retention_report` (فقط‌خواندنی) و `manage.py redact_record --confirm --requested-by --approved-by` (دو کاربر متفاوت اجباری) |
| ادعای مطلق نبود | `ops/README.md` بیان می‌کند هیچ ادعای «غیرقابل‌دستکاری مطلق» وجود ندارد |

> دادهٔ تست فقط ساختگی (`SYN-*`)؛ هیچ حذف روی دادهٔ واقعی انجام نشد. A22 (بازیابی) همچنان نیازمند تمرین واقعی است.

**شاهد اجرایی (۱۴ دسامبر ۲۰۲۶):** `backend/tests/audit/` با ۲۰ تست، `pytest tests/audit -q` → ۲۰ passed و `pytest tests -q` → ۴۶۷ passed. هر ردیف جدول بالا دست‌کم یک تست نام‌دار دارد، جز «لاگ چرخشی» (فقط تنظیم `LOGGING` بررسی شد، نه نوشتن فایل). حذف روی دادهٔ واقعی اجرا نشد.

## شواهد پلن ۰۲۲ — بازرسی بستهٔ داده و تحویل مستندات (۱۴ دسامبر ۲۰۲۶)

| مورد | شاهد واقعی |
|---|---|
| بازرسی الگوهای هویتی (FR-002) | `manage.py verify_dataset` کد ملی ۱۰رقمی، تلفن همراه، ایمیل و مسیر ویندوزی را در متن، CSV و سلول‌های XLSX پیدا می‌کند؛ مقدار پیدا‌شده ماسک می‌شود و خودِ مقدار چاپ نمی‌شود |
| توقف تحویل (FR-001) | هر یافته، دستور را با `CommandError` و کد خروج غیرصفر متوقف می‌کند؛ بستهٔ ناقص رد می‌شود |
| چک‌سام و فهرست | `--write-manifest` فایل `MANIFEST.md` با اندازه و SHA-256 هر فایل و وضعیت `Clean` می‌نویسد |
| مسیر بیرون مخزن (FR-007) | مسیر بسته در `ops/README.md` ثبت شد: `C:\QuantisLAB_Runtime\golden-dataset` |
| golden cases (FR-003/FR-004) | `docs/GOLDEN_CASES_FA.md` قالب جدول و بلوک گام‌به‌گام دارد؛ هر سه ردیف «تعریف‌نشده» است و هیچ امضایی ثبت نشده |
| مستندات کاربری (FR-005) | `docs/USER_GUIDE_FA.md` نوشته شد؛ نصب/بازیابی به `ops/DEPLOY_WINDOWS.md` ارجاع دارد |
| ادعای آمادهٔ انتشار (FR-006) | هیچ ادعایی نیست؛ `docs/GOLDEN_CASES_FA.md` و `WORK_LOG.md` بخش ۳۴ صریح می‌گویند golden تأییدشده وجود ندارد |

> آنچه بررسی نشد: هیچ فایل واقعی بی‌نام نشد، هیچ golden case امضا نشد و راهنمای کاربری روی نصب تازه آزموده نشد.

## شواهد پلن ۰۲۳ — واردکنندهٔ دستگاه دوم (۱۴ دسامبر ۲۰۲۶)

| مورد | شاهد واقعی |
|---|---|
| مسدودسازی دستگاه بدون واردکننده (FR-001) | آپلود با `instrument` دستگاهی که `has_tested_importer=False` دارد → ۴۰۹ `instrument_not_ready` و صفر `UploadedFile` |
| فرمت بدون پروفایل آزموده | `parser_profile` ناشناخته → ۴۰۹ `profile_not_tested` و صفر `UploadedFile` |
| افزونهٔ قالب (FR-002) | `parser/profiles/` با `ParserProfile`، `icp_oes` و رجیستری؛ پارسر ۰۰۱ تغییر نکرد و تست‌های ۰۰۱ و تست برابری خروجی پاس شد |
| provenance و نسخه (FR-003/FR-005) | `UploadedFile.parser_profile` و `parser_version` در هر رکورد؛ مهاجرت `imports/0007` |
| قالب دوم (FR-006) | هیچ کد واردکنندهٔ دوم نوشته نشد؛ فایل واقعی دستگاه دوم نرسیده است |

> آنچه بررسی نشد: هیچ فایل واقعی دستگاه دوم دریافت و پارس نشد؛ A01/A02/A07 برای قالب دوم همچنان باز است.

## شواهد پلن ۰۲۱ — گزارش PDF رسمی (۱۴ دسامبر ۲۰۲۶)

| مورد | شاهد واقعی |
|---|---|
| PDF فارسی/RTL با فونت محلی | `render_pdf` متن را با `arabic-reshaper` و `python-bidi` شکل می‌دهد و فونت `Vazirmatn-Regular.ttf` (OFL، داخل `apps/reporting/assets/`) را جاسازی می‌کند؛ تست: `b"Vazirmatn" in data` و وجود فرم‌های نمایشی U+FE70–U+FEFF |
| بدون وابستگی خارجی | کتابخانه‌ها خالص پایتون‌اند؛ فونت در مخزن است؛ هیچ درخواست شبکه‌ای در مسیر تولید وجود ندارد |
| فقط نتایج تأییدشده | نسخهٔ `draft` گزارش → `report_not_published`؛ گزارش بدون نسخهٔ تأییدشده → `no_approved_results`؛ هر دو تست دارند |
| شماره، نسخه، صادرکننده، زمان | سربرگ PDF این چهار قلم را نشان می‌دهد؛ تست فهرست نسخهٔ درست (`revision == 1`) |
| ساخت از `ReportVersion` موجود | `issue_pdf` هیچ نسخهٔ گزارشی نمی‌سازد؛ فقط `PdfReport` با ارجاع به همان نسخه |
| هش و رویداد دانلود | SHA-256 فایل هم روی رکورد و هم در هدر `X-Pdf-Sha256`؛ دانلود `ReportDownloadEvent` با `file_kind=pdf` می‌سازد |
| ثبات نسخهٔ قبلی | `test_old_pdf_keeps_its_hash_after_a_new_revision`: فایل و هش نسخهٔ ۱ پس از نسخهٔ ۲ تغییر نکرد |
| خطای روشن بدون فایل ناقص | فونت ناموجود → `font_missing` و صفر `PdfReport` |
| مجوز | `POST` نیازمند `results.approve` (اپراتور ۴۰۳، بی‌نشست ۴۰۱ یا ۴۰۳)؛ دانلود با `CanUseImports` و ثبت رویداد |
| قالب پیش‌نویس | بدون `PdfTemplate` رسمی، برچسب «پیش‌نویس — بدون قالب رسمی» در سربرگ و پانویس می‌آید |

> چیدمان واقعی PDF (شکستگی متن، ترتیب ستون‌ها، صفحه‌بندی ۲۷ عنصر) با چشم دیده نشد؛ تست‌ها فقط جاسازی فونت، شکل‌دهی متن، شمار صفحه و هش را بررسی می‌کنند. تأیید ظاهری با مسئول فنی می‌ماند (Q21/Q44).

## قواعد ثبت نتیجه

1. وضعیت هر ردیف فقط با خروجی واقعی اجرا (`pytest -q` یا مدرک آزمون دستی امضاشده) از `NOT RUN` به `PASS`/`FAIL` تغییر می‌کند.
2. آزمون مقایسه با دادهٔ واقعی (۲–۳ نمونهٔ تأییدشده) بدون امضای مسئول فنی **PASS نیست**.
3. هر آزمون باید fixture ساختگیِ **برچسب‌دار** داشته باشد؛ عدد ساختگی نباید شبیه نتیجهٔ лабораторی واقعی باشد.
4. A20/A21/A22 آزمون دستی/زیرساختی هستند و با چک‌لیست امضاشده ثبت می‌شوند، نه با ادعا.

---

## پلن‌های مکمل و آزمون‌هایی که کامل‌تر می‌شوند (۲ دسامبر ۲۰۲۶)

این جدول **وضعیت هیچ آزمونی را PASS نمی‌کند**؛ فقط نشان می‌دهد پس از اجرای هر پلن، کدام آزمون شاهد تازه می‌گیرد.

| پلن | آزمون‌هایی که تکمیل می‌شوند |
|---|---|
| ۰۱۰ | پیش‌نیاز A18/A21 (بدون A اختصاصی) |
| ۰۱۱ | پایهٔ A34 (مسیر کاربر)، A20 (دارایی محلی) — شواهد در بخش پیشین ثبت شد |
| ۰۱۲ | A04، A26، A32، A34 (از مسیر کاربر) — شواهد در بخش پیشین ثبت شد |
| ۰۱۳ | A19، A28، بخشی از A10، A34 — شواهد در بخش پیشین ثبت شد |
| ۰۱۴ | A14، A25 (نمایش/دانلود) — شواهد در بخش پیشین ثبت شد |
| ۰۱۵ | A10، A14، A23 (سیاست نمایش) — شواهد در بخش پیشین ثبت شد |
| ۰۱۶ | A10 (کامل)، بخشی از A19 — شواهد در بخش پیشین ثبت شد |
| ۰۱۷ | A17، A18، A21 (شواهد در بخش پیشین ثبت شد) |
| ۰۱۸ | A15، A18 (شواهد در بخش پیشین ثبت شد) |
| ۰۲۰ | A22، A25 |
| ۰۲۱ | A14، A31 (نسخهٔ PDF) — شواهد در بخش «شواهد پلن ۰۲۱» ثبت شد؛ چیدمان هنوز تأیید چشمی/مسئول فنی ندارد |
| ۰۲۲ | A25 (ابزار بازرسی بسته) — شواهد در بخش «شواهد پلن ۰۲۲»؛ A13 همچنان PARTIAL |
| ۰۲۳ | مسدودسازی قالب بدون واردکننده و ثبت `parser_profile` — شواهد در بخش «شواهد پلن ۰۲۳»؛ A01/A02/A07 برای قالب دوم باز |

**هشدار:** A13 و A19 و A22 تنها با دادهٔ واقعی بی‌نام و امضای مسئول فنی/مالک PASS می‌شوند؛ پلن ۰۲۲ پیش‌نیاز آن است.

## شواهد پلن‌های ۰۲۴–۰۲۷ (۱۵ دسامبر ۲۰۲۶)

| پلن | شواهد | وضعیت |
|---|---|---|
| ۰۲۴ | `test_reception_fields.py`: ذخیرهٔ فیلدهای بند ۴.۱، رد نبود نام/راه تماس و مقدار نامعتبر، پنهان‌بودن هویت از اپراتور، پاک‌سازی قانونی (A17/A25) | PASS تست؛ UI با build بررسی شد، با چشم دیده نشد |
| ۰۲۵ | `test_reception_role.py`: نقش `reception` فقط نمونه/فهرست دستگاه؛ رد فایل خام، تأیید قاعده و تأیید قالب؛ ثبت `SecurityEvent` (A21/A34) | PASS تست؛ صفحهٔ `/accounts` با چشم دیده نشد |
| ۰۲۶ | `test_management_dashboards.py`: پنج داشبورد از دادهٔ ذخیره‌شده، صفر/خالی/«نامشخص» در نبود داده، پیوند کارت‌ها | PASS تست؛ UI با چشم دیده نشد |
| ۰۲۷ | `test_reference_material_fields.py`: نوع/بچ/گواهی/ماتریس، فیلد خالی «نامشخص»، رد فیلد ناشناخته (A04) | PASS تست؛ ستون‌های UI با چشم دیده نشد |

**هیچ آزمون A جدیدی به PASS کامل تغییر نکرد**؛ A13/A19/A22 همچنان منتظر دادهٔ واقعی و امضا هستند.
