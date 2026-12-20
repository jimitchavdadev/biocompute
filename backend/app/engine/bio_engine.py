"""Biopython + Polars quality-control and bioinformatics analysis pipelines."""
from __future__ import annotations

import hashlib
from collections import Counter
from pathlib import Path
from typing import Any

import polars as pl
from Bio import SeqIO
from Bio.SeqUtils import gc_fraction


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_qc(file_path: Path, assay_type: str) -> tuple[int, dict[str, Any]]:
    """Compute QC metrics for FASTA sequences (Biopython) or expression CSV (Polars)."""
    if assay_type == "fasta":
        records = list(SeqIO.parse(str(file_path), "fasta"))
        if not records:
            raise ValueError("FASTA file contains zero valid sequences.")
        lengths = [len(r.seq) for r in records]
        gcs = [round(float(gc_fraction(r.seq) * 100.0), 2) for r in records]
        n_counts = [str(r.seq).upper().count("N") for r in records]
        total_bases = max(sum(lengths), 1)
        ambiguous_pct = round(sum(n_counts) / total_bases * 100.0, 3)
        return len(records), {
            "status": "pass" if ambiguous_pct < 5.0 else "warn",
            "sequence_count": len(records),
            "min_length": min(lengths),
            "max_length": max(lengths),
            "mean_length": round(sum(lengths) / len(lengths), 1),
            "mean_gc_pct": round(sum(gcs) / len(gcs), 2),
            "ambiguous_n_pct": ambiguous_pct,
        }

    df = pl.read_csv(file_path)
    if df.height == 0 or "gene_id" not in df.columns:
        raise ValueError("Expression CSV requires 'gene_id' column and at least one row.")
    num_cols = [c for c in df.columns if c != "gene_id"]
    null_count = sum(df[c].null_count() for c in num_cols)
    return len(num_cols), {
        "status": "pass" if null_count == 0 else "warn",
        "gene_count": df.height,
        "sample_columns": num_cols,
        "null_cells": int(null_count),
    }


def execute_pipeline(
    file_path: Path,
    assay_type: str,
    pipeline_name: str,
    params: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Execute reproducible bioinformatics pipeline and return (metrics, results)."""
    if assay_type == "fasta":
        records = list(SeqIO.parse(str(file_path), "fasta"))
        if pipeline_name == "orf_translation":
            rows = []
            for r in records[:25]:
                trim_len = (len(r.seq) // 3) * 3
                prot = str(r.seq[:trim_len].translate(to_stop=False))
                rows.append({"id": r.id, "nt_len": len(r.seq), "aa_len": len(prot), "stop_codons": prot.count("*")})
            mean_aa = round(sum(x["aa_len"] for x in rows) / max(len(rows), 1), 2)
            return {"sequences_analyzed": len(records), "mean_aa_length": mean_aa}, {"translations": rows}

        # Default FASTA pipeline: gc_kmer_profile
        k = int(params.get("kmer_size", 3))
        kmer_counts: Counter[str] = Counter()
        per_seq = []
        for r in records:
            seq_str = str(r.seq).upper()
            gc = round(float(gc_fraction(r.seq) * 100.0), 2)
            per_seq.append({"id": r.id, "length": len(seq_str), "gc_pct": gc})
            for i in range(0, max(0, len(seq_str) - k + 1)):
                kmer = seq_str[i : i + k]
                if "N" not in kmer:
                    kmer_counts[kmer] += 1
        top_kmers = [{"kmer": km, "count": cnt} for km, cnt in kmer_counts.most_common(10)]
        mean_gc = round(sum(x["gc_pct"] for x in per_seq) / max(len(per_seq), 1), 2)
        return (
            {"sequences_analyzed": len(records), "mean_gc_pct": mean_gc, "unique_kmers": len(kmer_counts)},
            {"sequences": per_seq[:25], "top_kmers": top_kmers},
        )

    # Expression CSV pipeline: differential_expression via Polars
    df = pl.read_csv(file_path)
    num_cols = [c for c in df.columns if c != "gene_id"]
    mid = max(1, len(num_cols) // 2)
    ctrl_cols = num_cols[:mid]
    treat_cols = num_cols[mid:] or num_cols[:mid]
    enriched = df.with_columns([
        pl.mean_horizontal(ctrl_cols).alias("ctrl_mean"),
        pl.mean_horizontal(treat_cols).alias("treat_mean"),
    ]).with_columns([
        ((pl.col("treat_mean") + 1.0) / (pl.col("ctrl_mean") + 1.0)).log(base=2).round(3).alias("log2fc")
    ]).sort("log2fc", descending=True)

    fc_thresh = float(params.get("log2fc_threshold", 1.0))
    sig_count = int(enriched.filter(pl.col("log2fc").abs() >= fc_thresh).height)
    top_genes = enriched.head(15).to_dicts()
    return (
        {"genes_analyzed": df.height, "significant_genes": sig_count, "log2fc_threshold": fc_thresh},
        {"top_genes": top_genes},
    )
