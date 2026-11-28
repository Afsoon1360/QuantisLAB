# QuantisLAB engineering constitution (binding for coding agents)

1. The sole source of product requirements is `docs/QuantisLab_Final_Spec_FA_v2.1.md`, version 2.1. Log any conflict, do not silently reinterpret it.
2. The first useful flow is import real ICP-OES Excel, parse traceably, independently evaluate QC, review proposals, export XLSX. Samples/registration come later.
3. Raw file bytes and parsed raw readings are immutable in the application. Every value retains sheet, row, column, cell, active header, analyte, wavelength, unit, source hash, and run.
4. No automatic QC-derived multiplication and no default scientific thresholds. QC acceptance and result correction are separate rules. Missing SOP/CRM/units/reference means BLOCK or REVIEW, never guess.
5. Only approved, versioned methods and correction rules may affect official results. Default execution mode `off`. `preview` may not alter official results. `approved_auto` requires all guards.
6. Never extrapolate time-drift correction, silently choose the wavelength with best QC, repeat blank correction, or coerce blank/negative/less-than/greater-than/text to zero.
7. A reviewer change creates a new result version with reason, actor, timestamp. A published report is immutable; amendments create revisions.
8. A01–A34 acceptance cases in the spec must be explicit tests before claiming release readiness. Golden comparisons need lab-expert approval.
9. Use Python 3.13, Django 5.2 LTS, DRF, PostgreSQL 17, React 19, TypeScript, Ant Design 6. No microservices or AI/chatbots for phase one.
10. Default deny authentication & authorization. Secrets and real lab data never inside Git or external model prompts. No raw uploads in public static files.
11. Windows Server is the DEV target in this scaffold; production deploy (HTTPS/reverse proxy/service/backup/restore) requires a separately reviewed plan.
12. Each task: specify -> plan -> tests -> implement -> inspect diff -> run checks -> document evidence. Never claim tests passed without executing them.
