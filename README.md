# BioCompute — Biological Data Analysis Workbench

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Vue 3](https://img.shields.io/badge/Vue.js-3.5-4FC08D?logo=vuedotjs&logoColor=white)](https://vuejs.org/)
[![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)

**BioCompute** is a full-stack bioinformatics workbench for ingesting FASTA nucleotide sequences and RNA-seq expression matrices, running automated quality-control (QC) checks, executing reproducible Biopython and Polars pipelines with SHA-256 provenance digests, and comparing pipeline runs side by side.

---

## Table of Contents

- [Problem & Value Proposition](#problem--value-proposition)
- [Key Capabilities](#key-capabilities)
- [Application Screenshots](#application-screenshots)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Major Workflows](#major-workflows)
- [Database & Data Model](#database--data-model)
- [API Overview](#api-overview)
- [Authentication & Security](#authentication--security)
- [Directory Structure](#directory-structure)
- [Local Setup & Running](#local-setup--running)
- [Automated Testing & Verification](#automated-testing--verification)
- [Deployment](#deployment)
- [Known Limitations & Roadmap](#known-limitations--roadmap)
- [Documentation Index](#documentation-index)

---

## Problem & Value Proposition

Bioinformatics exploratory analysis often relies on ad-hoc scripts where dataset versions, pipeline parameters, and quality metrics are disconnected from results. BioCompute unifies:

- **Automated Ingestion & QC**: Validates uploaded `.fasta`, `.fa`, and `.csv` files before persistence, computing sequence length/GC%/ambiguous-base rates or expression null counts.
- **Deterministic Provenance**: Computes SHA-256 digests over both raw dataset files (`sha256_hash`) and `(dataset_hash, pipeline_name, params)` tuples (`provenance_hash`).
- **Assay-Safe Execution**: Enforces strict compatibility between dataset assay types (`fasta` vs. `expression_csv`) and analysis pipelines at both the API and UI layers.

---

## Key Capabilities

| Capability | Implementation |
|---|---|
| **Dataset Import & QC** | Multipart upload (`.fasta`, `.fa`, `.csv`, 10 MB cap) with Biopython `SeqIO` and Polars CSV validation (`run_qc`) |
| **GC & k-mer Profiling** | `gc_kmer_profile`: Biopython GC%, DNA molecular weight (`Bio.SeqUtils.molecular_weight`), and top-10 k-mer frequencies (`k` in `2..6`) |
| **6-Frame ORF Translation** | `orf_translation`: Primary frame translation plus 6-frame (`+1..+3`, `-1..-3`) longest `M..*` ORF detection |
| **Differential Expression** | `differential_expression`: Polars-accelerated `log2fc` and `z_score` calculation with configurable `log2fc_threshold` |
| **Side-by-Side Comparison** | `POST /api/v1/compare` + `ComparePanel.vue` comparing 2–4 runs with metric deltas and provenance diff |
| **Report Export** | `GET /api/v1/runs/{run_id}/export` supporting JSON and formula-injection-sanitized CSV downloads |

---

## Application Screenshots

All screenshots below were captured from the live application running against PostgreSQL 16, FastAPI, and Vite/Vue 3 during Playwright E2E verification.

### Researcher Authentication
![BioCompute Sign-In](docs/assets/screenshots/login.png)

### Pipeline Workbench & Side-by-Side Run Comparison
![BioCompute Workbench and Run Comparison](docs/assets/screenshots/workbench-compare.png)

### Responsive Mobile Layout (`375x812`)
![BioCompute Mobile Layout](docs/assets/screenshots/mobile-workbench.png)

| Screenshot | Demonstrated State | E2E Verification |
|---|---|---|
| `login.png` | Sign-in / registration card with demo researcher shortcut and error alerts | Invalid login `401` + demo login |
| `workbench-compare.png` | Dataset QC cards, ORF translation output, run history, and 2-run delta comparison | Upload, execute, reload, compare, CSV export |
| `mobile-workbench.png` | Single-column responsive workbench with zero horizontal overflow at `375x812` | Mobile viewport overflow assertion |

---

## Technology Stack

- **Backend**: Python 3.12+, FastAPI, Uvicorn, SQLAlchemy 2.0 (async), `asyncpg`, Pydantic Settings, Biopython, Polars, PyJWT, `pwdlib[argon2]`
- **Frontend**: Vue 3 (`<script setup lang="ts">`), TypeScript, Vite, Tailwind CSS v4, Lucide Vue Next
- **Database**: PostgreSQL 16 (Docker), SQLite (`aiosqlite`) for isolated unit/integration tests
- **Testing**: Pytest, `pytest-asyncio`, `pytest-cov`, Vitest, `@testing-library/vue`, Playwright (E2E)

---

## System Architecture

```mermaid
flowchart LR
    UI["Vue 3 + TypeScript UI<br/>(AuthCard, PipelineWorkbench, ComparePanel)"]
    API["FastAPI REST API (/api/v1)<br/>JWT Auth · Ownership Scoping · Validation"]
    ENG["Bioinformatics Engine<br/>Biopython (SeqIO, GC, MW, 6-frame ORF) · Polars"]
    DB[("PostgreSQL 16<br/>users · bio_datasets · pipeline_runs")]
    FS[("Local / Volume Store<br/>data/datasets/*.fasta, *.csv")]

    UI -->|REST JSON + Bearer JWT| API
    API --> ENG
    API --> DB
    ENG --> FS
```

---

## Major Workflows

1. **Authentication**: Users register or sign in (`POST /api/v1/auth/register` or `/login`), receiving an HS256 JWT (`720` min TTL). Seeded demo researcher: `bio@biocompute.org` / `BioCompute2026!`.
2. **Dataset Upload & QC**: Uploading a `.fasta`/`.fa`/`.csv` file (`POST /api/v1/datasets/upload`) streams up to 10 MB, validates sequences/numeric columns via `run_qc`, computes SHA-256, and stores private ownership (`owner_id`).
3. **Pipeline Execution**: `POST /api/v1/runs` verifies dataset visibility, enforces `ALLOWED_PIPELINES[assay_type]`, executes the Biopython or Polars pipeline, and persists metrics, results, duration, and `provenance_hash`.
4. **Comparison & Export**: Selecting 2–4 owned runs triggers `POST /api/v1/compare` for metric deltas and provenance diff; `GET /api/v1/runs/{id}/export?format=csv|json` downloads results.

---

## Database & Data Model

| Table | Purpose | Key Columns |
|---|---|---|
| `users` | Researcher accounts | `id` (PK), `email` (unique), `full_name`, `hashed_password` (Argon2id), `role`, `created_at` |
| `bio_datasets` | Seeded baselines (`owner_id IS NULL`) & private uploads | `id` (PK), `slug` (unique), `name`, `organism`, `assay_type`, `file_path`, `sha256_hash`, `sample_count`, `qc_json`, `owner_id` (FK) |
| `pipeline_runs` | Executed runs & provenance | `id` (PK), `dataset_id` (FK), `owner_id` (FK), `pipeline_name`, `params_json`, `metrics_json`, `results_json`, `provenance_hash`, `status`, `duration_ms` |

---

## API Overview

Base prefix: `/api/v1`

| Method & Path | Auth | Description |
|---|---|---|
| `GET /health` | Public | DB connectivity check (`SELECT 1`) |
| `POST /auth/register` | Public | Register researcher & issue JWT |
| `POST /auth/login` | Public | Authenticate & issue JWT |
| `GET /auth/me` | Bearer | Current researcher profile |
| `GET /datasets` | Optional | List public baselines + caller's private datasets |
| `GET /datasets/{dataset_id}` | Optional | Dataset detail (404 for other users' private datasets) |
| `POST /datasets/upload` | Bearer | Upload FASTA/CSV (<=10 MB) & run QC |
| `GET /runs` | Bearer | List caller's pipeline runs |
| `GET /runs/{run_id}` | Bearer | Get single run owned by caller |
| `POST /runs` | Bearer | Execute compatible pipeline & persist provenance |
| `GET /runs/{run_id}/export` | Bearer | Export run as `json` or sanitized `csv` |
| `POST /compare` | Bearer | Compare 2–4 owned runs (deltas + provenance diff) |

---

## Authentication & Security

- **Password Hashing**: Argon2id via `pwdlib`.
- **Object-Level Authorization**: Private uploaded datasets and all pipeline runs/exports/comparisons are scoped to `owner_id == user.id`.
- **Upload & Export Safety**: Extension allowlist (`.fasta`, `.fa`, `.csv`), 10 MB read limit (`413`), slugged storage filenames, and CSV formula neutralization (`=`, `+`, `-`, `@`, `\t`, `\r` prefixing).

---

## Directory Structure

```text
biocompute/
├── backend/
│   ├── app/
│   │   ├── api/            # auth_routes.py, deps.py, router.py
│   │   ├── core/           # config.py, database.py, security.py
│   │   ├── engine/         # bio_engine.py, seeder.py
│   │   ├── models/         # SQLAlchemy ORM models
│   │   ├── main.py         # FastAPI app & lifespan seeder
│   │   └── schemas.py      # Pydantic v2 schemas
│   ├── tests/              # test_biocompute.py, test_security_and_edges.py
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/client.ts
│   │   ├── components/     # AuthCard.vue, PipelineWorkbench.vue, ComparePanel.vue
│   │   ├── test/           # App.test.ts
│   │   └── types/bio.ts
│   ├── Dockerfile
│   └── nginx.conf
├── docs/                   # Architecture, API, Audit & Verification reports
├── scripts/check_line_limits.py
└── docker-compose.yml
```

---

## Local Setup & Running

### 1. Environment Configuration
```bash
cp .env.example .env
```
Key variables in `.env`: `DATABASE_URL`, `JWT_SECRET`, `DATA_DIR`, `CORS_ORIGINS`, `SEED_DEMO_DATA`.

### 2. Start PostgreSQL
```bash
docker run -d --name biocompute-pg -p 22432:5432 \
  -e POSTGRES_USER=biocompute -e POSTGRES_PASSWORD=biocompute_dev_pass -e POSTGRES_DB=biocompute \
  postgres:16-alpine
```

### 3. Run Backend (`http://127.0.0.1:22800`)
```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt -r backend/requirements-dev.txt
set -a && source .env && set +a
.venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 22800 --reload
```

### 4. Run Frontend (`http://127.0.0.1:22300`)
```bash
cd frontend && npm install && npm run dev -- --port 22300
```

---

## Automated Testing & Verification

```bash
# Backend unit & integration tests (isolated SQLite async DB)
cd backend && ../.venv/bin/pytest -v --cov=app --cov-report=term-missing

# Frontend component tests & TypeScript/Vite production build
cd frontend && npm test && npm run build

# Line-limit check (<= 200 lines per source/test/config file)
python3 scripts/check_line_limits.py
```

| Suite | Result | Coverage / Scope |
|---|---|---|
| Backend Pytest | **4/4 passed** | `89%` statement coverage (engines, API, cross-user isolation, assay validation) |
| Frontend Vitest | **2/2 passed** | Auth screen render, dataset-pipeline auto-matching, comparison controls |
| TypeScript & Build | **Passed** | `vue-tsc -b && vite build` clean |
| Live Browser E2E | **Passed** | Login, ORF run, FASTA upload, invalid CSV alert, reload, compare, CSV export, mobile layout |

---

## Deployment

Multi-stage Docker builds are provided in `backend/Dockerfile`, `frontend/Dockerfile` (Nginx serving built static assets and proxying `/api/` to `backend:22800`), and `docker-compose.yml`:
```bash
docker compose up --build
```
Set a strong `JWT_SECRET` and production `CORS_ORIGINS` before deploying outside local development.

---

## Known Limitations & Roadmap

- **Known Limitations**:
  - `JWT_SECRET` has a development fallback in `config.py`; production deployments must override it.
  - No built-in rate limiting middleware or Alembic database migrations yet (`Base.metadata.create_all` is used on startup).
  - Pipeline execution runs synchronously in the request lifecycle; large multi-megabyte FASTA uploads should be offloaded to a background worker for production scale.
- **Roadmap**:
  - Add dataset and run deletion endpoints/UI, Alembic migrations, rate limiting, and async job queuing.

---

## Documentation Index

- [API.md](API.md) · [DATABASE.md](DATABASE.md) · [DEVELOPMENT.md](DEVELOPMENT.md) · [DEPLOYMENT.md](DEPLOYMENT.md)
- [Audit Report](docs/AUDIT_REPORT.md) · [Feature Verification Matrix](docs/FEATURE_VERIFICATION_MATRIX.md) · [Defect Register](docs/DEFECT_REGISTER.md)
- [E2E Test Report](docs/E2E_TEST_REPORT.md) · [Security Audit](docs/SECURITY_AUDIT.md) · [Final Quality Report](docs/FINAL_QUALITY_REPORT.md)

## License

Copyright 2026 Jimit Chavda. Licensed under the [Apache License, Version 2.0](LICENSE).
