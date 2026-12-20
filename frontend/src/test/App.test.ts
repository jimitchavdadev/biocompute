import { fireEvent, render, screen } from "@testing-library/vue";
import { describe, expect, it } from "vitest";
import App from "../App.vue";
import PipelineWorkbench from "../components/PipelineWorkbench.vue";
import type { BioDataset, PipelineRun } from "../types/bio";

describe("BioCompute Vue App", () => {
  it("renders BioCompute Sign-In and demo researcher login button", () => {
    localStorage.clear();
    render(App);
    expect(screen.getByText(/BioCompute Sign-In/i)).toBeInTheDocument();
    expect(screen.getByText(/Sign in with Demo Researcher/i)).toBeInTheDocument();
  });

  it("auto-matches pipeline to selected dataset and enables comparison when 2 runs selected", async () => {
    const datasets: BioDataset[] = [
      { id: "d1", slug: "expr", name: "RNA Matrix", organism: "Homo sapiens", assay_type: "expression_csv", sha256_hash: "aaaa", sample_count: 4, qc_json: { status: "pass" } },
      { id: "d2", slug: "fasta", name: "Spike Panel", organism: "SARS-CoV-2", assay_type: "fasta", sha256_hash: "bbbb", sample_count: 3, qc_json: { status: "pass" } },
    ];
    const runs: PipelineRun[] = [
      { id: "r1", dataset_id: "d1", pipeline_name: "differential_expression", params_json: {}, metrics_json: { genes_analyzed: 7 }, results_json: {}, provenance_hash: "11111111", status: "completed", duration_ms: 10, created_at: "" },
      { id: "r2", dataset_id: "d2", pipeline_name: "gc_kmer_profile", params_json: {}, metrics_json: { sequences_analyzed: 3 }, results_json: {}, provenance_hash: "22222222", status: "completed", duration_ms: 12, created_at: "" },
    ];
    const { emitted } = render(PipelineWorkbench, {
      props: { datasets, runs, activeRun: runs[0], comparison: null, busy: false, error: null, notice: null },
    });

    const pipeSelect = screen.getByLabelText("Select Pipeline") as HTMLSelectElement;
    expect(pipeSelect.value).toBe("differential_expression");

    const compareBtn = screen.getByRole("button", { name: /Compare Selected/i });
    expect(compareBtn).toBeDisabled();

    const boxes = screen.getAllByRole("checkbox");
    await fireEvent.click(boxes[0]);
    await fireEvent.click(boxes[1]);
    expect(compareBtn).not.toBeDisabled();
    await fireEvent.click(compareBtn);
    expect(emitted().compare).toBeTruthy();
  });
});
