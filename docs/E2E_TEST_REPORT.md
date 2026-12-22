# End-to-End Test Report — BioCompute (R02)

## 1. Execution Environment
- **Database**: PostgreSQL 16 (`postgres:16-alpine` on `127.0.0.1:22432`)
- **Backend**: FastAPI + Uvicorn (`http://127.0.0.1:22800`)
- **Frontend**: Vue 3 + Vite (`http://127.0.0.1:22300`)
- **Browser**: Chromium headless via Playwright

## 2. E2E Scenarios & Results
| Scenario | Steps & Assertions | Result | Evidence |
|---|---|---|---|
| Invalid Login Error | Submit `wrong@biocompute.org` -> assert `role="alert"` displays `Invalid credentials` | Pass | E2E run log |
| Demo Login & Auto-Pipeline Match | Click demo button -> select FASTA dataset -> assert pipeline auto-switches off CSV-only option | Pass | E2E run log |
| Execute `orf_translation` | Run `orf_translation` on FASTA -> assert completion notice, `mean_longest_orf_aa`, `orf_frame` | Pass | `02-workbench-compare-desktop.png` |
| Upload Valid FASTA & Reload Persistence | Upload `e2e_sample.fasta` -> reload page -> assert `E2E Spike Probe` dataset card persists | Pass | E2E run log |
| Upload Invalid CSV | Upload `gene_id,s1,s2` with `not_a_number` -> assert visible `role="alert"` containing `non-numeric` | Pass | E2E run log |
| Multi-Run Side-by-Side Comparison | Select 2 runs -> click `Compare Selected (2)` -> assert comparison table with deltas & provenance diff | Pass | `02-workbench-compare-desktop.png` |
| CSV Export | Click `CSV` -> assert download event filename matches `biocompute-*.csv` | Pass | E2E run log |
| Responsive Viewports | Check `scrollWidth <= innerWidth` at `768x1024` (tablet) and `375x812` (mobile) | Pass | `03-workbench-mobile.png` |
| Sign Out | Click `Sign Out` -> assert return to `BioCompute Sign-In` | Pass | `01-login-desktop.png` |
