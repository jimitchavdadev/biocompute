"""Biopython + Polars quality-control and bioinformatics analysis pipelines."""
from __future__ import annotations

import hashlib
from collections import Counter
from pathlib import Path
from typing import Any

import polars as pl
from Bio import SeqIO
from Bio.Seq import Seq
from Bio.SeqUtils import gc_fraction, molecular_weight

ALLOWED_PIPELINES: dict[str, set[str]] = {
    "fasta": {"gc_kmer_profile", "orf_translation"},
    "expression_csv": {"differential_expression"},
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _safe_dna_mw(seq_str: str) -> float:
    cleaned = "".join(ch for ch in seq_str.upper() if ch in {"A", "C", "G", "T"})
    if not cleaned:
        return 0.0
    return round(float(molecular_weight(Seq(cleaned), seq_type="DNA")), 2)


def _longest_6frame_orf(seq: Seq) -> tuple[int, str]:
    best_len = 0
    best_frame = "+1"
    for strand_label, strand_seq in [("+", seq), ("-", seq.reverse_complement())]:
        for frame in range(3):
            sub = strand_seq[frame:]
            trim = (len(sub) // 3) * 3
            if trim < 3:
                continue
            prot = str(sub[:trim].translate(to_stop=False))
            for segment in prot.split("*"):
                if "M" in segment:
                    orf = segment[segment.index("M"):]
                    if len(orf) > best_len:
                        best_len = len(orf)
                        best_frame = f"{strand_label}{frame + 1}"
    return best_len, best_frame


def run_qc(file_path: Path, assay_type: str) -> tuple[int, dict[str, Any]]:
    """Compute QC metrics for FASTA sequences (Biopython) or expression CSV (Polars)."""
    if assay_type == "fasta":
        records = list(SeqIO.parse(str(file_path), "fasta"))
        if not records:
            raise ValueError("FASTA file contains zero valid sequences.")
        valid_chars = set("ACGTUNRYSWKMBDHV-")
        for r in records:
            seq_upper = str(r.seq).upper()
            if not seq_upper:
                raise ValueError(f"Sequence '{r.id}' is empty.")
            bad = set(seq_upper) - valid_chars
            if bad:
                raise ValueError(f"Sequence '{r.id}' contains unsupported characters: {sorted(bad)}")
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

    try:
        df = pl.read_csv(file_path)
    except Exception as exc:
        raise ValueError(f"Invalid CSV format: {exc}") from exc
    if df.height == 0 or "gene_id" not in df.columns:
        raise ValueError("Expression CSV requires 'gene_id' column and at least one row.")
    num_cols = [c for c in df.columns if c != "gene_id"]
    if len(num_cols) < 2:
        raise ValueError("Expression CSV requires at least two numeric sample columns.")
    for col in num_cols:
        if df[col].dtype == pl.String or df[col].dtype == pl.Utf8:
            try:
                df = df.with_columns(pl.col(col).cast(pl.Float64, strict=True))
            except Exception as exc:
                raise ValueError(f"Sample column '{col}' contains non-numeric values.") from exc
    null_count = sum(df[c].null_count() for c in num_cols)
    return len(num_cols), {
        "status": "pass" if null_count == 0 else "warn",
        "gene_count": df.height,
        "sample_columns": num_cols,
        "null_cells": int(null_count),
    }


def _run_fasta_pipeline(file_path: Path, pipeline_name: str, params: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    records = list(SeqIO.parse(str(file_path), "fasta"))
    if not records:
        raise ValueError("FASTA dataset is empty.")
    if pipeline_name == "orf_translation":
        rows = []
        for r in records[:25]:
            trim_len = (len(r.seq) // 3) * 3
            prot = str(r.seq[:trim_len].translate(to_stop=False)) if trim_len >= 3 else ""
            orf_aa, orf_frame = _longest_6frame_orf(r.seq)
            rows.append({
                "id": r.id, "nt_len": len(r.seq), "aa_len": len(prot),
                "stop_codons": prot.count("*"), "longest_orf_aa": orf_aa, "orf_frame": orf_frame,
            })
        mean_aa = round(sum(x["aa_len"] for x in rows) / max(len(rows), 1), 2)
        mean_orf = round(sum(x["longest_orf_aa"] for x in rows) / max(len(rows), 1), 2)
        return (
            {"sequences_analyzed": len(records), "mean_aa_length": mean_aa, "mean_longest_orf_aa": mean_orf},
            {"translations": rows},
        )

    k = int(params.get("kmer_size", 3))
    if k < 2 or k > 6:
        raise ValueError("kmer_size must be between 2 and 6.")
    kmer_counts: Counter[str] = Counter()
    per_seq = []
    for r in records:
        seq_str = str(r.seq).upper()
        gc = round(float(gc_fraction(r.seq) * 100.0), 2)
        mw = _safe_dna_mw(seq_str)
        per_seq.append({"id": r.id, "length": len(seq_str), "gc_pct": gc, "mw_da": mw})
        for i in range(0, max(0, len(seq_str) - k + 1)):
            kmer = seq_str[i : i + k]
            if "N" not in kmer:
                kmer_counts[kmer] += 1
    top_kmers = [{"kmer": km, "count": cnt} for km, cnt in kmer_counts.most_common(10)]
    mean_gc = round(sum(x["gc_pct"] for x in per_seq) / max(len(per_seq), 1), 2)
    mean_mw = round(sum(x["mw_da"] for x in per_seq) / max(len(per_seq), 1), 2)
    return (
        {"sequences_analyzed": len(records), "mean_gc_pct": mean_gc, "mean_mw_da": mean_mw, "unique_kmers": len(kmer_counts)},
        {"sequences": per_seq[:25], "top_kmers": top_kmers},
    )


def execute_pipeline(
    file_path: Path, assay_type: str, pipeline_name: str, params: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Execute reproducible bioinformatics pipeline and return (metrics, results)."""
    allowed = ALLOWED_PIPELINES.get(assay_type, set())
    if pipeline_name not in allowed:
        raise ValueError(f"Pipeline '{pipeline_name}' is incompatible with '{assay_type}' datasets.")
    if assay_type == "fasta":
        return _run_fasta_pipeline(file_path, pipeline_name, params)

    df = pl.read_csv(file_path)
    num_cols = [c for c in df.columns if c != "gene_id"]
    if len(num_cols) < 2:
        raise ValueError("Expression CSV requires at least two sample columns.")
    df = df.with_columns([pl.col(c).cast(pl.Float64) for c in num_cols])
    mid = max(1, len(num_cols) // 2)
    ctrl_cols, treat_cols = num_cols[:mid], num_cols[mid:]
    enriched = df.with_columns([
        pl.mean_horizontal(ctrl_cols).alias("ctrl_mean"),
        pl.mean_horizontal(treat_cols).alias("treat_mean"),
    ]).with_columns([
        ((pl.col("treat_mean") + 1.0) / (pl.col("ctrl_mean") + 1.0)).log(base=2).round(3).alias("log2fc")
    ])
    std_fc = enriched["log2fc"].std()
    mean_fc = enriched["log2fc"].mean()
    std_val = float(std_fc) if std_fc is not None and float(std_fc) > 0 else 1.0
    mean_val = float(mean_fc) if mean_fc is not None else 0.0
    enriched = enriched.with_columns([
        ((pl.col("log2fc") - mean_val) / std_val).round(3).alias("z_score")
    ]).sort("log2fc", descending=True)

    fc_thresh = float(params.get("log2fc_threshold", 1.0))
    if fc_thresh <= 0 or fc_thresh > 10:
        raise ValueError("log2fc_threshold must be between 0.1 and 10.0.")
    sig_count = int(enriched.filter(pl.col("log2fc").abs() >= fc_thresh).height)
    max_z = round(float(enriched["z_score"].abs().max() or 0.0), 3)
    return (
        {"genes_analyzed": df.height, "significant_genes": sig_count, "log2fc_threshold": fc_thresh, "max_abs_z_score": max_z},
        {"top_genes": enriched.head(15).to_dicts()},
    )
