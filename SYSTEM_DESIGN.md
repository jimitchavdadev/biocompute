# System Design — BioCompute

```
[ Vue 3 + TypeScript UI ] --(Bearer JWT / REST JSON)--> [ FastAPI (api/v1) ]
                                                            |-- Auth (JWT + Argon2id)
                                                            |-- Dataset & Sample Service (Biopython / Polars)
                                                            |-- QC Engine (GC%, N-rate, null/variance)
                                                            |-- Pipeline Runner (k-mer, ORF, DiffExp)
                                                            '-- Provenance & Comparison Service
                                                                   |
                                                         [ PostgreSQL 16 ] + [ data/ FASTA & CSV ]
```
