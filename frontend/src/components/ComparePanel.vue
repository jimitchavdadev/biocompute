<script setup lang="ts">
import { X } from "lucide-vue-next";
import type { CompareResponse } from "../types/bio";

defineProps<{ comparison: CompareResponse }>();
const emit = defineEmits<{ (e: "close"): void }>();
</script>

<template>
  <section class="rounded-xl border border-emerald-200 bg-white p-4 shadow-sm" aria-label="Pipeline Run Comparison">
    <div class="flex items-center justify-between gap-2 border-b border-slate-100 pb-2">
      <div>
        <h3 class="text-sm font-semibold text-slate-900">Side-by-Side Run Comparison ({{ comparison.runs.length }} runs)</h3>
        <p class="text-[11px] text-slate-500">
          Same Dataset: {{ comparison.provenance_diff.same_dataset ? "Yes" : "No" }} ·
          Same Pipeline: {{ comparison.provenance_diff.same_pipeline ? "Yes" : "No" }} ·
          Identical Provenance: {{ comparison.provenance_diff.same_provenance_hash ? "Yes" : "No" }}
        </p>
      </div>
      <button type="button" aria-label="Close comparison" class="rounded p-1 text-slate-500 hover:bg-slate-100" @click="emit('close')">
        <X class="h-4 w-4" />
      </button>
    </div>
    <div class="mt-3 overflow-x-auto">
      <table class="w-full border-collapse text-left text-xs">
        <thead>
          <tr class="border-b border-slate-200 text-slate-600">
            <th class="py-1.5 pr-3">Metric</th>
            <th v-for="(run, idx) in comparison.runs" :key="run.id" class="px-2 py-1.5 font-mono">
              #{{ idx + 1 }} {{ run.pipeline_name }} ({{ run.provenance_hash.slice(0, 6) }})
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, metric) in comparison.metrics_comparison" :key="metric" class="border-b border-slate-100">
            <td class="py-1.5 pr-3 font-medium text-slate-700">{{ metric }}</td>
            <td v-for="(val, idx) in row.values" :key="idx" class="px-2 py-1.5 font-mono">
              <span>{{ val ?? "—" }}</span>
              <span v-if="idx > 0 && row.deltas_vs_first[idx] !== null" class="ml-1 text-[10px] text-emerald-700">
                ({{ row.deltas_vs_first[idx]! >= 0 ? "+" : "" }}{{ row.deltas_vs_first[idx] }})
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
