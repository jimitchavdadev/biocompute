<script setup lang="ts">
import { onMounted, ref } from "vue";
import { Dna, LogOut } from "lucide-vue-next";
import { bioApi, getToken, setToken } from "./api/client";
import AuthCard from "./components/AuthCard.vue";
import PipelineWorkbench from "./components/PipelineWorkbench.vue";
import type { BioDataset, BioUser, CompareResponse, PipelineRun } from "./types/bio";

const user = ref<BioUser | null>(null);
const loading = ref(false);
const busy = ref(false);
const error = ref<string | null>(null);
const notice = ref<string | null>(null);
const datasets = ref<BioDataset[]>([]);
const runs = ref<PipelineRun[]>([]);
const activeRun = ref<PipelineRun | null>(null);
const comparison = ref<CompareResponse | null>(null);

async function loadData() {
  const [ds, rs] = await Promise.all([bioApi.listDatasets(), bioApi.listRuns()]);
  datasets.value = ds;
  runs.value = rs;
  activeRun.value = rs[0] ?? null;
}

onMounted(async () => {
  if (!getToken()) return;
  try {
    const me = await bioApi.me();
    await loadData();
    user.value = me;
  } catch {
    setToken(null);
  }
});

async function handleLogin(email: string, password: string) {
  loading.value = true; error.value = null; notice.value = null;
  try {
    const res = await bioApi.login(email, password);
    setToken(res.access_token);
    await loadData();
    user.value = res.user;
  } catch (e) { error.value = e instanceof Error ? e.message : "Login failed"; }
  finally { loading.value = false; }
}

async function handleRegister(email: string, password: string, fullName: string) {
  loading.value = true; error.value = null; notice.value = null;
  try {
    const res = await bioApi.register(email, password, fullName);
    setToken(res.access_token);
    await loadData();
    user.value = res.user;
  } catch (e) { error.value = e instanceof Error ? e.message : "Registration failed"; }
  finally { loading.value = false; }
}

function handleLogout() {
  setToken(null);
  user.value = null;
  datasets.value = [];
  runs.value = [];
  activeRun.value = null;
  comparison.value = null;
  error.value = null;
  notice.value = null;
}

async function handleRun(datasetId: string, pipelineName: string, params: Record<string, unknown>) {
  busy.value = true; error.value = null; notice.value = null;
  try {
    const created = await bioApi.createRun(datasetId, pipelineName, params);
    runs.value = [created, ...runs.value];
    activeRun.value = created;
    notice.value = `Completed ${created.pipeline_name} in ${created.duration_ms}ms.`;
  } catch (e) { error.value = e instanceof Error ? e.message : "Pipeline failed"; }
  finally { busy.value = false; }
}

async function handleUpload(fd: FormData) {
  busy.value = true; error.value = null; notice.value = null;
  try {
    const ds = await bioApi.uploadDataset(fd);
    datasets.value = [ds, ...datasets.value];
    notice.value = `Imported dataset "${ds.name}" (QC: ${ds.qc_json.status}).`;
  } catch (e) { error.value = e instanceof Error ? e.message : "Upload failed"; }
  finally { busy.value = false; }
}

async function handleCompare(runIds: string[]) {
  busy.value = true; error.value = null;
  try {
    comparison.value = await bioApi.compareRuns(runIds);
  } catch (e) { error.value = e instanceof Error ? e.message : "Comparison failed"; }
  finally { busy.value = false; }
}

async function handleExport(runId: string, format: "csv" | "json") {
  error.value = null;
  try {
    const res = await fetch(`/api/v1/runs/${runId}/export?format=${format}`, {
      headers: getToken() ? { Authorization: `Bearer ${getToken()}` } : {},
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err?.detail ?? `Export failed (${res.status})`);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = `biocompute-${runId.slice(0, 8)}.${format}`; a.click();
    URL.revokeObjectURL(url);
  } catch (e) { error.value = e instanceof Error ? e.message : "Export failed"; }
}
</script>

<template>
  <div class="min-h-screen overflow-x-hidden bg-slate-50 text-slate-900">
    <header class="border-b border-slate-800 bg-slate-950 text-white">
      <div class="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
        <div class="flex items-center gap-2.5">
          <Dna class="h-5 w-5 text-emerald-400" aria-hidden="true" />
          <div>
            <h1 class="text-base font-bold">BioCompute</h1>
            <p class="text-[11px] text-slate-400">Biological Data Analysis · Biopython + Polars + Provenance</p>
          </div>
        </div>
        <button v-if="user" type="button" class="inline-flex items-center gap-1 rounded border border-slate-700 px-2.5 py-1 text-xs text-slate-300 hover:bg-slate-800" @click="handleLogout">
          <LogOut class="h-3.5 w-3.5" /> Sign Out
        </button>
      </div>
    </header>
    <main class="mx-auto max-w-7xl px-4 py-6">
      <AuthCard v-if="!user" :loading="loading" :error="error" @login="handleLogin" @register="handleRegister" @clear-error="error = null" />
      <PipelineWorkbench v-else :datasets="datasets" :runs="runs" :active-run="activeRun" :comparison="comparison" :busy="busy" :error="error" :notice="notice" @run="handleRun" @select-run="(r) => activeRun = r" @export-run="handleExport" @upload="handleUpload" @compare="handleCompare" @close-compare="comparison = null" />
    </main>
  </div>
</template>
