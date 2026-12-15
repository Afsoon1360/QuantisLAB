# Implementation Plan: شناسنامهٔ ماده مرجع (027)

- `apps/rules/models.py`: افزودن `kind`، `batch`، `certificate_ref`، `matrix` با `blank=True, default=""`.
- مهاجرت تازه روی `rules.ReferenceMaterial`؛ بدون تغییر داده.
- `apps/rules/api/serializers.py` و `views.py`: ورود/خروجی چهار فیلد.
- `frontend/src/api/rules.ts` و `pages/settings/ReferenceMaterialPage.tsx`: نوع‌ها، ستون‌ها، فرم.
- تست: `backend/tests/rules/test_reference_material_fields.py`.
