---
name: excel-parser
description: Use when writing or reviewing ICP-OES XLSX importer, headers, raw data traceability, and uploaded file handling.
---

# excel-parser

Use openpyxl and stream/iterate as appropriate. Support nine named sheets including empty ones, repeating active headers, mixed units and wavelengths, row/column/cell reference, text/negative/zero/</>. Preserve original bytes and SHA256. Never use sheet fixed A1 CB58 or infer dataset QC Status codes. Add A01 A02 A03 A07 A12 A23 tests.

## Required reading
- `AGENTS.md`
- `docs/CONSTITUTION.md`
- `docs/QuantisLab_Final_Spec_FA_v2.1.md`

## Completion evidence
State changed files, applicable acceptance test IDs, executed tests and open lab-expert decisions.
