# Database Schema — BioCompute

- `users`: `id` (PK), `email` (unique, indexed), `full_name`, `hashed_password`, `role`, `created_at`
- `bio_datasets`: `id` (PK), `slug` (unique, indexed), `name`, `organism`, `assay_type` (`fasta` | `expression_csv`), `file_path`, `sha256_hash`, `sample_count`, `qc_json`, `owner_id` (FK -> `users.id`, nullable for public seeded baselines), `created_at`
- `pipeline_runs`: `id` (PK), `dataset_id` (FK -> `bio_datasets.id`), `owner_id` (FK -> `users.id`), `pipeline_name`, `params_json`, `metrics_json`, `results_json`, `provenance_hash`, `status`, `duration_ms`, `error_message`, `created_at`
