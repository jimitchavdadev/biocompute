# Remediation Report — BioCompute (R02)

## Changes Implemented
1. **Engine & Validation (`backend/app/engine/bio_engine.py`, `backend/app/schemas.py`)**:
   - Enforced `ALLOWED_PIPELINES` mapping (`fasta` -> `gc_kmer_profile`, `orf_translation`; `expression_csv` -> `differential_expression`).
   - Added 6-frame ORF detection (`_longest_6frame_orf`), safe DNA molecular weight (`_safe_dna_mw`), Polars `z_score` computation, FASTA character validation, and numeric CSV column validation.
2. **API & Authorization (`backend/app/api/deps.py`, `auth_routes.py`, `router.py`, `main.py`)**:
   - Added `get_optional_user` to isolate private user-uploaded datasets from other users while preserving public seeded baselines.
   - Added `GET /datasets/{dataset_id}` and `GET /runs/{run_id}` per `API.md`.
   - Added 10 MB upload cap (`413`), `csv.writer` + formula neutralization on export, and `metrics_comparison` + `provenance_diff` on `POST /compare`.
3. **Frontend UI (`frontend/src/App.vue`, `PipelineWorkbench.vue`, `ComparePanel.vue`, `AuthCard.vue`, `index.html`)**:
   - Built `ComparePanel.vue` and run selection checkboxes in `PipelineWorkbench.vue`.
   - Synced dataset selection and auto-matched compatible pipelines; disabled incompatible pipeline options.
   - Wired `error` and `notice` banners to `PipelineWorkbench.vue`, fixed `handleExport` error checking, deferred `user` assignment until `loadData()` completes, reset `<input type="file">`, fixed mobile grid overflow (`min-w-0`), and added SVG favicon.
4. **Tests & Docs (`backend/tests/test_security_and_edges.py`, `frontend/src/test/App.test.ts`, `DATABASE.md`, `PROJECT_STATUS.md`)**:
   - Added security/isolation, validation, and frontend component tests.

## Post-Remediation Regression Verification
- Pytest: 4/4 passed (89% coverage).
- Vitest: 2/2 passed; `vue-tsc -b && vite build` clean.
- Live Playwright E2E against PostgreSQL 16: all scenarios passed.
