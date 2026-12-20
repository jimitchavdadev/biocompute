<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Play, Download, GitCompare } from "lucide-vue-next";
import ComparePanel from "./ComparePanel.vue";
import type { BioDataset, CompareResponse, PipelineRun } from "../types/bio";

const props = defineProps<{
  datasets: BioDataset[];
  runs: PipelineRun[];
  activeRun: PipelineRun | null;
  comparison: CompareResponse | null;
  busy: boolean;
  error: string | null;
  notice: string | null;
}>();

const emit = defineEmits<{
  (e: "run", datasetId: string, pipelineName: string, params: Record<string, unknown>): void;
  (e: "selectRun", run: PipelineRun): void;
  (e: "exportRun", runId: string, format: "csv" | "json"): void;
  (e: "upload", fd: FormData): void;
  (e: "compare", runIds: string[]): void;
  (e: "closeCompare"): void;
}>();

const selectedDsId = ref(props.datasets[0]?.id ?? "");
const pipelineName = ref("gc_kmer_profile");
const kmerSize = ref(3);
const fcThreshold = ref(1.0);
const upName = ref("");
const upOrg = ref("Homo sapiens");
const upFile = ref<File | null>(null);
const fileInput = ref<HTMLInputElement | null>(null);
const compareIds = ref<string[]>([]);

const selectedDataset = computed(() => props.datasets.find((d) => d.id === selectedDsId.value) ?? props.datasets[0]);

watch(
  () => props.datasets,
  (list) => {
    if (list.length > 0 && !list.some((d) => d.id === selectedDsId.value)) {
      selectedDsId.value = list[0].id;
    }
  },
  { immediate: true }
);

watch(
  selectedDataset,
  (ds) => {
    if (!ds) return;
    if (ds.assay_type === "expression_csv" && pipelineName.value !== "differential_expression") {
      pipelineName.value = "differential_expression";
    } else if (ds.assay_type === "fasta" && pipelineName.value === "differential_expression") {
      pipelineName.value = "gc_kmer_profile";
    }
  },
  { immediate: true }
);

function toggleCompare(runId: string) {
  if (compareIds.value.includes(runId)) {
    compareIds.value = compareIds.value.filter((id) => id !== runId);
  } else if (compareIds.value.length < 4) {
    compareIds.value = [...compareIds.value, runId];
  }
}

function launch() {
  const dsId = selectedDataset.value?.id;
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
  if (fileInput.value) fileInput.value.value = "";
}
</script>

<template>
  <div class="space-y-4">
    <p v-if="error" role="alert" class="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">{{ error }}</p>
    <p v-if="notice" role="status" class="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">{{ notice }}</p>

    <div class="grid gap-6 lg:grid-cols-12">
      <aside class="min-w-0 space-y-4 lg:col-span-4">
        <form class="space-y-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm" @submit.prevent="launch">
          <h2 class="text-sm font-semibold text-slate-900">Run Bioinformatics Pipeline</h2>
          <div>
            <label for="ds-select" class="mb-1 block text-xs font-medium text-slate-700">Dataset</label>
            <select id="ds-select" v-model="selectedDsId" aria-label="Select Dataset" class="w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-xs">
              <option v-for="d in datasets" :key="d.id" :value="d.id">{{ d.name }} ({{ d.assay_type }})</option>
            </select>
          </div>
          <div>
            <label for="pipe-select" class="mb-1 block text-xs font-medium text-slate-700">Pipeline</label>
            <select id="pipe-select" v-model="pipelineName" aria-label="Select Pipeline" class="w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-xs">
              <option value="gc_kmer_profile" :disabled="selectedDataset?.assay_type !== 'fasta'">GC% &amp; k-mer Profile (FASTA · Biopython)</option>
              <option value="orf_translation" :disabled="selectedDataset?.assay_type !== 'fasta'">ORF Protein Translation (FASTA · Biopython)</option>
              <option value="differential_expression" :disabled="selectedDataset?.assay_type !== 'expression_csv'">Differential Expression (CSV · Polars)</option>
            </select>
          </div>
          <div v-if="pipelineName === 'gc_kmer_profile'">
            <label for="kmer-input" class="block text-xs text-slate-600">k-mer Size</label>
            <input id="kmer-input" v-model.number="kmerSize" type="number" min="2" max="6" class="mt-1 w-full rounded-md border border-slate-300 px-2.5 py-1 text-xs font-mono" />
          </div>
          <div v-else-if="pipelineName === 'differential_expression'">
            <label for="fc-input" class="block text-xs text-slate-600">log2FC Threshold</label>
            <input id="fc-input" v-model.number="fcThreshold" type="number" step="0.2" min="0.2" max="5" class="mt-1 w-full rounded-md border border-slate-300 px-2.5 py-1 text-xs font-mono" />
          </div>
          <button type="submit" :disabled="busy || datasets.length === 0" class="flex w-full items-center justify-center gap-1.5 rounded-lg bg-emerald-700 py-2 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-50">
            <Play class="h-3.5 w-3.5" /> {{ busy ? "Executing..." : "Execute Pipeline" }}
          </button>
        </form>

        <form class="space-y-2.5 rounded-xl border border-slate-200 bg-white p-4 shadow-sm" @submit.prevent="submitUpload">
          <h3 class="text-xs font-semibold uppercase tracking-wide text-slate-600">Import FASTA / Expression CSV</h3>
          <input v-model="upName" required minlength="3" placeholder="Dataset Name" aria-label="Dataset Name" class="w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-xs" />
          <input v-model="upOrg" required minlength="2" placeholder="Organism" aria-label="Organism" class="w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-xs" />
          <input ref="fileInput" type="file" accept=".fasta,.fa,.csv" required aria-label="Dataset File" class="block w-full text-xs" @change="(e) => upFile = (e.target as HTMLInputElement).files?.[0] ?? null" />
          <button type="submit" :disabled="busy" class="w-full rounded-lg bg-slate-900 py-1.5 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50">Upload &amp; Run QC</button>
        </form>
      </aside>

      <section class="min-w-0 space-y-4 lg:col-span-8">
        <div class="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <h2 class="mb-3 text-sm font-semibold text-slate-900">Datasets &amp; Automated QC ({{ datasets.length }})</h2>
          <div class="grid gap-3 sm:grid-cols-2">
            <article v-for="d in datasets" :key="d.id" class="min-w-0 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
              <div class="flex items-center justify-between gap-2 font-semibold text-slate-900">
                <span class="truncate">{{ d.name }}</span>
                <span class="shrink-0 rounded bg-emerald-100 px-1.5 py-0.5 font-mono text-[10px] text-emerald-800">{{ d.qc_json.status }}</span>
              </div>
              <p class="mt-1 text-slate-600">{{ d.organism }} · {{ d.sample_count }} samples</p>
              <p class="mt-1 truncate font-mono text-[10px] text-slate-500">SHA-256: {{ d.sha256_hash.slice(0, 14) }}…</p>
            </article>
          </div>
        </div>

        <ComparePanel v-if="comparison" :comparison="comparison" @close="emit('closeCompare')" />

        <div v-if="activeRun" class="min-w-0 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="min-w-0">
              <h3 class="text-sm font-semibold text-slate-900">Run: {{ activeRun.pipeline_name }}</h3>
              <p class="truncate font-mono text-[11px] text-slate-500">Provenance: {{ activeRun.provenance_hash.slice(0, 16) }}… · {{ activeRun.duration_ms }}ms</p>
            </div>
            <div class="flex gap-2">
              <button type="button" class="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs hover:bg-slate-50" @click="emit('exportRun', activeRun.id, 'csv')"><Download class="h-3 w-3" /> CSV</button>
              <button type="button" class="rounded border border-slate-300 px-2.5 py-1 text-xs hover:bg-slate-50" @click="emit('exportRun', activeRun.id, 'json')">JSON</button>
            </div>
          </div>
          <div class="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
            <div v-for="(val, key) in activeRun.metrics_json" :key="key" class="rounded-lg bg-slate-50 p-2.5 text-xs">
              <div class="truncate text-slate-500">{{ key }}</div>
              <div class="mt-0.5 font-mono font-bold text-slate-900">{{ val }}</div>
            </div>
          </div>
          <pre class="mt-3 max-h-52 overflow-auto rounded-lg bg-slate-900 p-3 font-mono text-[11px] text-emerald-300">{{ JSON.stringify(activeRun.results_json, null, 2) }}</pre>
        </div>

        <div class="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div class="mb-2 flex flex-wrap items-center justify-between gap-2">
            <h3 class="text-xs font-semibold uppercase tracking-wide text-slate-500">Pipeline Run History ({{ runs.length }})</h3>
            <button type="button" :disabled="busy || compareIds.length < 2" class="inline-flex items-center gap-1 rounded-md border border-emerald-600 px-2.5 py-1 text-xs font-medium text-emerald-800 hover:bg-emerald-50 disabled:opacity-40" @click="emit('compare', compareIds)">
              <GitCompare class="h-3.5 w-3.5" /> Compare Selected ({{ compareIds.length }})
            </button>
          </div>
          <div class="flex flex-wrap gap-2">
            <div v-for="r in runs" :key="r.id" class="inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs" :class="activeRun?.id === r.id ? 'border-emerald-600 bg-emerald-50 font-medium' : 'border-slate-200'">
              <input type="checkbox" :aria-label="`Select ${r.pipeline_name} ${r.provenance_hash.slice(0, 6)} for comparison`" :checked="compareIds.includes(r.id)" @change="toggleCompare(r.id)" />
              <button type="button" class="text-left" @click="emit('selectRun', r)">
                {{ r.pipeline_name }} · {{ r.provenance_hash.slice(0, 6) }}
              </button>
            </div>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>
