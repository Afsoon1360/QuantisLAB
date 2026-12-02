# QuantisLAB | Freebuff workspace instructions

Project: internal organization-only web application for ICP-OES spreadsheet import, versioned QC/correction rules, expert review, XLSX export. Baseline specification: `docs/QuantisLab_Final_Spec_FA_v2.1.md` (read it before coding).

## Mandatory reading and workflow
1. `docs/CONSTITUTION.md` is binding for every change.
2. `docs/IMPLEMENTATION_PLAN.md` defines priorities. Start at stage 0 then stage 1. Do not start reception/dashboard unless asked.
3. Use native `.specify/` workflow and `specs/`; generic Spec Kit commands are in `.agents/commands/`. Freebuff is **not** assumed to recognize Spec Kit slash commands automatically.
4. For each task select matching skill(s) from `.agents/skills/*/SKILL.md` and read that complete file. These are real Freebuff-discoverable skills.
5. `.agents/roles/*.md` are role checklists; do not claim they are dynamically spawned subagents.
6. Before file edits identify target acceptance cases (A01–A34). After edit run checks and report the evidence.
7. **Standing owner rule (1 December 2026):** when every task of a plan in `specs/` is done and its checks pass, commit the whole codebase and push it to the project remote (`https://github.com/Afsoon1360/QuantisLAB.git`). Tasks blocked only by an owner/server-admin decision must be reported as such before pushing.
8. **Standing owner rule (2 December 2026) — docs travel with the change:** every executed task or plan must leave its dependent documents updated and carry a short Persian summary of the work inside the matching section. A change is not complete until you can answer, from the documents alone, *why this code or document changed and which action caused it*.
   - Minimum update set per plan: `specs/<plan>/tasks.md` (checkboxes with real results), `specs/<plan>/spec.md` (`Status`), `specs/FEATURE_INDEX.md` (status cell), `docs/ACCEPTANCE_TRACEABILITY_FA.md` (A-cases touched), `docs/TEST_MATRIX.md` (new or changed tests), `docs/SCIENTIFIC_DECISIONS_PENDING_FA.md` (new open decisions), and a new numbered section in `WORK_LOG.md` (date, what was built, files touched, checks run, decisions, open items).
   - Add any other document that the change makes stale (plan, roadmap, bootstrap audit, contract/spec, README of the app); never leave a document describing behaviour that no longer exists.
   - The `WORK_LOG.md` section is the reference entry: later reports and commits point at it instead of re-explaining the change.

## Reporting format (standing owner rule, 2 December 2026)
- Every report to the owner is **heading-based**: a short heading per topic, each followed by one short explanation.
- Reports are in **simple, fully Persian prose** (technical identifiers, paths and commands stay in Latin script).
- Reports stay **concise**: drop repetition and process chatter, but never drop a decision, blocker, risk, check result or unverified claim.

## Available specialist skills
- `spec-workflow`: specification/plan/tasks
- `excel-parser`: ICP-OES sheets and provenance
- `qc-science`: QC evaluation and SOP
- `correction-engine`: approved versioned correction + Decimal trace
- `lab-database`: Django/Postgres models and atomic Jalali numbers
- `backend-api`: DRF API and secure file processing
- `frontend-rtl`: React 19 / Ant Design 6 RTL
- `report-xlsx`: report export and revisions
- `qa-acceptance`: tests A01–A34
- `security-privacy`: auth, privacy, file safety
- `windows-operations`: Windows deploy and recovery
- `code-review`: risk review and completion evidence

## Invariants
- Acceptance of QC does NOT authorize correction. Missing method/SOP, wrong units, absent reference or invalid time/range means BLOCK/REVIEW.
- Default correction `off`; `preview` never changes reported value; `approved_auto` requires technical approval and valid limits.
- Never guess QC code 276 or choose per-sample wavelength because its QC is better.
- Raw file and values preserved; all report results and rules versioned. No duplicated blank subtraction, no out-of-range drift extrapolation.
- Real lab files and person identifiers must not be uploaded to cloud models. Runtime secrets live in `C:\QuantisLAB_Runtime\secrets`, outside repo.
- No hardcoded 20 percent QC acceptance; no fake demonstrations posing as lab measurements.
- Bootstrap is **not production**; do not expose Django dev server or Vite to network.

## Validation commands
- Backend: `C:\QuantisLAB\backend\.venv\Scripts\python.exe C:\QuantisLAB\backend\manage.py check`
- Backend tests when available: `cd backend && .venv\Scripts\python.exe -m pytest`
- Frontend: `cd frontend && npm run build`

Always be explicit about decisions that require the technical lab manager; never invent certified results.
