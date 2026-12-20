export interface BioUser {
  id: string;
  email: string;
  full_name: string;
  role: string;
}

export interface BioDataset {
  id: string;
  slug: string;
  name: string;
  organism: string;
  assay_type: "fasta" | "expression_csv";
  sha256_hash: string;
  sample_count: number;
  qc_json: Record<string, unknown>;
}

export interface PipelineRun {
  id: string;
  dataset_id: string;
  pipeline_name: string;
  params_json: Record<string, unknown>;
  metrics_json: Record<string, number | string>;
  results_json: Record<string, unknown>;
  provenance_hash: string;
  status: string;
  duration_ms: number;
  created_at: string;
}
