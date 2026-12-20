# Technical Decisions — BioCompute: Biological Data Analysis (R02)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## Recorded Architectural & Implementation Decisions
# Architectural Decision Records — BioCompute

## ADR-001: Biopython + Polars Dual-Engine Analysis
- **Decision**: Use `Biopython` (`Bio.SeqIO`, `Bio.SeqUtils`) for FASTA sequence parsing/translation and `Polars` for high-speed tabular expression/QC aggregations.
- **Consequences**: Clean separation between sequence bioinformatics and columnar assay analytics.

## ADR-002: Embedded Provenance & Lineage (DVC/MLflow-Compatible)
- **Decision**: Store immutable SHA-256 content hashes, DVC-compatible `.dvc` metadata manifests, and MLflow-compatible `params` / `metrics` JSON records in PostgreSQL.
- **Consequences**: Zero external tracking-server dependency for local/containerized runs while preserving full reproducibility.

## ADR-003: Vue 3 Composition API (`<script setup lang="ts">`)
- **Decision**: Build the frontend with Vue 3 + Vite + TypeScript + Tailwind CSS v4 using strict props-down/events-up component boundaries.

- Local Docker networking uses `docker-compose.host.yml` alongside `docker-compose.yml` on hosts where bridge `veth` creation is restricted.
