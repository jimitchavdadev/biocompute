# API Reference — BioCompute (`/api/v1`)

- `GET /health` — Service & DB health check
- `POST /auth/register`, `POST /auth/login`, `GET /auth/me`
- `GET /datasets`, `GET /datasets/{id}`, `POST /datasets/upload` (FASTA/CSV + QC)
- `GET /runs`, `POST /runs` (execute pipeline), `GET /runs/{id}`, `GET /runs/{id}/export?format=csv|json`
- `POST /compare` — Compare 2–4 pipeline runs (metrics deltas + provenance diff)
