# Audit Report — BioCompute (R02)

## 1. Executive Summary
Independent adversarial audit of **BioCompute** (`biocompute/`) revealed that although the initial repository passed its 2 smoke backend tests and 1 frontend render test, real end-to-end execution uncovered multiple functional, UX, validation, and documentation defects—most critically a silent pipeline/assay mismatch bug, an unimplemented comparison UI despite backend/client stubs, missing documented GET detail endpoints, and mobile horizontal overflow. All P1/P2 defects discovered have been remediated and verified end-to-end against PostgreSQL 16, FastAPI, and Vue 3.

## 2. Baseline Findings (Pre-Remediation)
- **Pipeline/Assay Mismatch (P1)**: Default dataset (`expression_csv`) paired with default pipeline (`gc_kmer_profile`) executed `differential_expression` silently while recording `pipeline_name="gc_kmer_profile"` in PostgreSQL.
- **Missing Comparison UI & Incomplete `/compare` Payload (P1)**: `API.md` and `README.md` advertised side-by-side comparison with metrics deltas and provenance diff; `client.ts` exported `compareRuns`, yet `PipelineWorkbench.vue` had 0 compare controls and `/compare` returned raw run objects without deltas or provenance diff.
- **Silent Workbench Errors (P1)**: `App.vue` captured errors from `handleRun`/`handleUpload` into `error.value`, but never passed `error` to `PipelineWorkbench.vue`. `handleExport` also ignored non-OK HTTP responses.
- **Missing Documented Endpoints & Cross-User Dataset Leakage (P1/P2)**: `GET /datasets/{id}` and `GET /runs/{id}` were listed in `API.md` but missing in `router.py`. Private user-uploaded datasets were exposed to all users in `GET /datasets` and `POST /runs`.
- **CSV/FASTA Input & Engine Gaps (P2)**: Non-numeric CSV sample columns or <2 sample columns passed QC and caused `500` errors in `execute_pipeline`; `z_score` (differential expression), `molecular_weight` (`gc_kmer_profile`), and 6-frame ORF detection (`orf_translation`) were advertised in `README.md` but absent from `bio_engine.py`.
- **Mobile Overflow & Console 404 (P2)**: `375x812` mobile viewport exhibited horizontal overflow (`scrollWidth > innerWidth`); missing favicon produced a `404` console error.
- **Documentation Drift (P3)**: `DATABASE.md` documented a nonexistent `bio_samples` table; `PROJECT_STATUS.md` still stated Phase 2 in progress.

## 3. Post-Remediation Condition
All P1 and P2 defects are fixed and verified via Pytest (4/4), Vitest (2/2), TypeScript/Vite build, line-limit checks (`<= 200` lines), and live Playwright E2E testing across desktop, tablet, and mobile viewports.
