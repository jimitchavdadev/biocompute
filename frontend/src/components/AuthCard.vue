<script setup lang="ts">
import { ref } from "vue";
import { Dna } from "lucide-vue-next";

defineProps<{ loading: boolean; error: string | null }>();
const emit = defineEmits<{
  (e: "login", email: string, password: string): void;
  (e: "register", email: string, password: string, fullName: string): void;
}>();

const mode = ref<"login" | "register">("login");
const email = ref("");
const password = ref("");
const fullName = ref("");

function submit() {
  if (mode.value === "login") emit("login", email.value, password.value);
  else emit("register", email.value, password.value, fullName.value);
}
</script>

<template>
  <section class="mx-auto mt-10 max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
    <div class="mb-4 flex items-center gap-3">
      <div class="flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-700 text-white">
        <Dna class="h-5 w-5" aria-hidden="true" />
      </div>
      <div>
        <h2 class="text-lg font-semibold text-slate-900">{{ mode === "login" ? "BioCompute Sign-In" : "Register Researcher" }}</h2>
        <p class="text-xs text-slate-500">Reproducible bioinformatics &amp; QC workbench</p>
      </div>
    </div>
    <p v-if="error" role="alert" class="mb-3 rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{{ error }}</p>
    <form class="space-y-3" @submit.prevent="submit">
      <input v-if="mode === 'register'" v-model="fullName" required placeholder="Full Name" class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
      <input v-model="email" type="email" required placeholder="Email (bio@biocompute.org)" class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
      <input v-model="password" type="password" required minlength="8" placeholder="Password" class="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" />
      <button type="submit" :disabled="loading" class="w-full rounded-lg bg-slate-900 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-50">
        {{ loading ? "Signing in..." : mode === "login" ? "Sign In" : "Create Account" }}
      </button>
    </form>
    <button type="button" class="mt-3 w-full rounded-lg border border-emerald-200 bg-emerald-50 py-2 text-xs font-medium text-emerald-800 hover:bg-emerald-100" @click="emit('login', 'bio@biocompute.org', 'BioCompute2026!')">
      Sign in with Demo Researcher (bio@biocompute.org)
    </button>
    <p class="mt-3 text-center text-xs text-slate-600">
      <button type="button" class="font-semibold text-emerald-700 hover:underline" @click="mode = mode === 'login' ? 'register' : 'login'">
        {{ mode === "login" ? "Need an account? Register" : "Already registered? Sign in" }}
      </button>
    </p>
  </section>
</template>
