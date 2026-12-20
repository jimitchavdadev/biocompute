"""Seed documented FASTA and RNA-seq expression datasets."""
from __future__ import annotations

from pathlib import Path
from typing import Any


def ensure_seed_datasets(datasets_dir: Path) -> list[dict[str, Any]]:
    datasets_dir.mkdir(parents=True, exist_ok=True)
    fasta_path = datasets_dir / "sars_cov2_spike_panel.fasta"
    if not fasta_path.exists():
        fasta_path.write_text(
            ">SEQ_ALPHA_01 Spike RBD Variant Alpha\n"
            "ATGTTTGTTTTTCTTGTTTTATTGCCACTAGTCTCTAGTCAGTGTGTTAATCTTACAACCAGAACTCAATTACCCCCTGCATACACTAATTCTTTCACACGTGGTGTTTATTACCCTGACAAAGTTTTCAGATCCTCAGTTTTACATTCAACTCAGGACTTGTTCTTACCTTTCTTTTCCAATGTTACTTGGTTCCATGCTATACATGTCTCTGGGACCAATGGTACTAAGAGGTTTGATAACCCTGTC\n"
            ">SEQ_BETA_02 Spike RBD Variant Beta\n"
            "ATGTTTGTTTTTCTTGTTTTATTGCCACTAGTCTCTAGTCAGTGTGTTAATTTTACAACCAGAACTCAATTACCCCCTGCATACACTAATTCTTTCACACGTGGTGTTTATTACCCTGACAAAGTTTTCAGATCCTCAGTTTTACATTCAACTCAGGACTTGTTCTTACCTTTCTTTTCCAATGTTACTTGGTTCCATGCTATACATGTTTCTGGGACCAATGGTACTAAGAGGTTTGCTAACCCTGTC\n"
            ">SEQ_OMICRON_03 Spike RBD Variant Omicron\n"
            "ATGTTTGTTTTTCTTGTTTTATTGCCACTAGTCTCTAGTCAGTGTGTTAATCTTACAACCAGAACTCAATTACCCCCTGCATACACTAATTCTTTCACACGTGGTGTTTATTACCCTGACAAAGTTTTCAGATCCTCAGTTTTACATTCAACTCAGGACTTGTTCTTACCTTTCTTTTCCAATGTTACTTGGTTCCATGTTATCTCTGGGACCAATGGTACTAAGAGGTTTGATAACCCTGTCCTACC\n",
            encoding="utf-8",
        )

    csv_path = datasets_dir / "rnaseq_hypoxia_panel.csv"
    if not csv_path.exists():
        csv_path.write_text(
            "gene_id,ctrl_1,ctrl_2,hypoxia_1,hypoxia_2\n"
            "VEGFA,12.4,11.8,68.2,71.5\n"
            "LDHA,45.0,42.1,158.4,162.0\n"
            "SLC2A1,18.2,19.0,84.1,88.6\n"
            "CA9,4.1,3.9,41.2,44.0\n"
            "GAPDH,210.0,215.2,212.4,209.8\n"
            "ACTB,185.4,188.0,183.1,186.5\n"
            "BNIP3,9.8,10.2,52.6,55.1\n",
            encoding="utf-8",
        )

    return [
        {
            "slug": "sars-cov2-spike-panel",
            "name": "SARS-CoV-2 Spike RBD Variant Panel",
            "organism": "Severe acute respiratory syndrome coronavirus 2",
            "assay_type": "fasta",
            "file_path": fasta_path,
        },
        {
            "slug": "rnaseq-hypoxia-panel",
            "name": "Human Hypoxia Stress RNA-seq Expression Matrix",
            "organism": "Homo sapiens",
            "assay_type": "expression_csv",
            "file_path": csv_path,
        },
    ]
