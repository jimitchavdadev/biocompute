<script setup lang="ts">
import { ref } from "vue";
import { Play, Download } from "lucide-vue-next";
import type { BioDataset, PipelineRun } from "../types/bio";

const props = defineProps<{
  datasets: BioDataset[];
  runs: PipelineRun[];
  activeRun: PipelineRun | null;
  busy: boolean;
}>();

const emit = defineEmits<{
  (e: "run", datasetId: string, pipelineName: string, params: Record<string, unknown>): void;
  (e: "selectRun", run: PipelineRun): void;
  (e: "exportRun", runId: string, format: "csv" | "json"): void;
  (e: "upload", fd: FormData): void;
}>();

const selectedDsId = ref(props.datasets[0]?.id ?? "");
const pipelineName = ref("gc_kmer_profile");
const kmerSize = ref(3);
const fcThreshold = ref(1.0);
const upName = ref("");
const upOrg = ref("Homo sapiens");
const upFile = ref<File | null>(null);

function launch() {
  const dsId = selectedDsId.value || props.datasets[0]?.id;
  if (!dsId) return;
  const params = pipelineName.value === "differential_expression"
    ? { log2fc_threshold: fcThreshold.value }
    : { kmer_size: kmerSize.value };
  emit("run", dsId, pipelineName.value, params);
}

function submitUpload() {
  if (!upFile.value || !upName.value.trim()) return;
  const fd = new FormData();
  fd.append("file", upFile.value);
  fd.append("name", upName.value.trim());
  fd.append("organism", upOrg.value.trim());
  emit("upload", fd);
  upName.value = "";
  upFile.value = null;
}
</script>

<template>
  <div class="grid gap-6 lg:grid-cols-12">
    <aside class="space-y-4 lg:col-span-4">
      <form class="space-y-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm" @submit.prevent="launch">
        <h2 class="text-sm font-semibold text-slate-900">Run Bioinformatics Pipeline</h2>
        <select v-model="selectedDsId" aria-label="Select Dataset" class="w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-xs">
          <option v-for="d in datasets" :key="d.id" :value="d.id">{{ d.name }} ({{ d.assay_type }})</option>
        </select>
        <select v-model="pipelineName" aria-label="Select Pipeline" class="w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-xs">
          <option value="gc_kmer_profile">GC% &amp; k-mer Profile (Biopython)</option>
          <option value="orf_translation">ORF Protein Translation (Biopython)</option>
          <option value="differential_expression">Differential Expression (Polars)</option>
        </select>
        <div v-if="pipelineName !== 'differential_expression'">
          <label class="block text-xs text-slate-600">k-mer Size</label>
          <input v-model.number="kmerSize" type="number" min="2" max="6" class="mt-1 w-full rounded-md border border-slate-300 px-2.5 py-1 text-xs font-mono" />
        </div>
        <div v-else>
          <label class="block text-xs text-slate-600">log2FC Threshold</label>
          <input v-model.number="fcThreshold" type="number" step="0.2" min="0.2" max="5" class="mt-1 w-full rounded-md border border-slate-300 px-2.5 py-1 text-xs font-mono" />
        </div>
        <button type="submit" :disabled="busy || datasets.length === 0" class="flex w-full items-center justify-center gap-1.5 rounded-lg bg-emerald-700 py-2 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-50">
          <Play class="h-3.5 w-3.5" /> {{ busy ? "Executing..." : "Execute Pipeline" }}
        </button>
      </form>

      <form class="space-y-2.5 rounded-xl border border-slate-200 bg-white p-4 shadow-sm" @submit.prevent="submitUpload">
        <h3 class="text-xs font-semibold uppercase tracking-wide text-slate-600">Import FASTA / Expression CSV</h3>
        <input v-model="upName" required placeholder="Dataset Name" class="w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-xs" />
        <input v-model="upOrg" required placeholder="Organism" class="w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-xs" />
        <input type="file" accept=".fasta,.fa,.csv" required class="block w-full text-xs" @change="(e) => upFile = (e.target as HTMLInputElement).files?.[0] ?? null" />
        <button type="submit" class="w-full rounded-lg bg-slate-900 py-1.5 text-xs font-medium text-white hover:bg-slate-800">Upload &amp; Run QC</button>
      </form>
    </aside>

    <section class="space-y-4 lg:col-span-8">
      <div class="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <h2 class="mb-3 text-sm font-semibold text-slate-900">Datasets &amp; Automated QC ({{ datasets.length }})</h2>
        <div class="grid gap-3 sm:grid-cols-2">
          <article v-for="d in datasets" :key="d.id" class="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
            <div class="flex items-center justify-between font-semibold text-slate-900">
              <span class="truncate">{{ d.name }}</span>
              <span class="rounded bg-emerald-100 px-1.5 py-0.5 font-mono text-[10px] text-emerald-800">{{ d.qc_json.status }}</span>
            </div>
            <p class="mt-1 text-slate-600">{{ d.organism }} · {{ d.sample_count }} samples</p>
            <p class="mt-1 font-mono text-[10px] text-slate-500">SHA-256: {{ d.sha256_hash.slice(0, 14) }}…</p>
          </article>
        </div>
      </div>

      <div v-if="activeRun" class="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 class="text-sm font-semibold text-slate-900">Run: {{ activeRun.pipeline_name }}</h3>
            <p class="font-mono text-[11px] text-slate-500">Provenance: {{ activeRun.provenance_hash.slice(0, 16) }}… · {{ activeRun.duration_ms }}ms</p>
          </div>
          <div class="flex gap-2">
            <button type="button" class="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs" @click="emit('exportRun', activeRun.id, 'csv')"><Download class="h-3 w-3" /> CSV</button>
            <button type="button" class="rounded border border-slate-300 px-2.5 py-1 text-xs" @click="emit('exportRun', activeRun.id, 'json')">JSON</button>
          </div>
        </div>
        <div class="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
          <div v-for="(val, key) in activeRun.metrics_json" :key="key" class="rounded-lg bg-slate-50 p-2.5 text-xs">
            <div class="text-slate-500">{{ key }}</div>
            <div class="mt-0.5 font-mono font-bold text-slate-900">{{ val }}</div>
          </div>
        </div>
        <pre class="mt-3 max-h-52 overflow-auto rounded-lg bg-slate-900 p-3 font-mono text-[11px] text-emerald-300">{{ JSON.stringify(activeRun.results_json, null, 2) }}</pre>
      </div>

      <div class="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <h3 class="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Pipeline Run History ({{ runs.length }})</h3>
        <div class="flex flex-wrap gap-2">
          <button v-for="r in runs" :key="r.id" type="button" class="rounded-lg border px-3 py-1.5 text-xs" :class="activeRun?.id === r.id ? 'border-emerald-600 bg-emerald-50 font-medium' : 'border-slate-200'" @click="emit('selectRun', r)">
            {{ r.pipeline_name }} · {{ r.provenance_hash.slice(0, 6) }}
          </button>
        </div>
      </div>
    </section>
  </div>
</template>
