# Database Schema — BioCompute

- `users`: `id`, `email` (unique), `full_name`, `hashed_password`, `role`, `created_at`
- `bio_datasets`: `id`, `slug`, `name`, `organism`, `assay_type` (`fasta` | `expression_csv`), `file_path`, `sha256_hash`, `sample_count`, `qc_json`, `owner_id`, `created_at`
- `bio_samples`: `id`, `dataset_id` (FK), `sample_code`, `tissue`, `condition`, `metadata_json`
- `pipeline_runs`: `id`, `dataset_id` (FK), `owner_id` (FK), `pipeline_name`, `params_json`, `metrics_json`, `results_json`, `provenance_hash`, `status`, `duration_ms`, `created_at`
