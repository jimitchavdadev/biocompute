# Development and Setup — BioCompute: Biological Data Analysis (R02)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Environment Variables (`.env.example`)
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_DB`
- `DATABASE_URL`
- `JWT_SECRET`
- `DATA_DIR`
- `CORS_ORIGINS`

## 2. Setup Instructions (from `README.md`)
# BioCompute: Biological Data Analysis Workbench

**BioCompute** is a reproducible bioinformatics and biological data analysis platform built with **Vue.js 3 (Composition API + TypeScript)**, **FastAPI**, **Biopython**, **Polars**, and **PostgreSQL**.

## Capabilities
- **Dataset & Sample Metadata**: Import FASTA nucleotide/protein sequences or CSV expression/assay matrices; automatic Biopython + Polars parsing.
- **Automated Quality Checks (QC)**: Sequence GC-content, N-base/ambiguous base ratio, length distribution, and expression matrix null/variance checks.
- **Reproducible Analysis Pipelines**:
  - `gc_kmer_profile`: Biopython GC%, molecular weight, and k-mer frequency profiling.
  - `orf_translation`: 6-frame / primary ORF detection & protein translation stats.
  - `differential_expression`: Polars-accelerated log2 fold-change & z-score differential analysis.
- **Provenance & Experiment Tracking**: SHA-256 dataset & parameter digests, DVC-style data lineage, and MLflow-compatible run metrics/params JSON.
- **Comparison & Export**: Side-by-side pipeline run comparison and CSV/JSON report export.

