import type { BioDataset, BioUser, PipelineRun } from "../types/bio";

const TOKEN_KEY = "biocompute_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null): void {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function req<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const res = await fetch(`/api/v1${path}`, { ...init, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err?.detail ?? `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export const bioApi = {
  login: (email: string, password: string) =>
    req<{ access_token: string; user: BioUser }>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  register: (email: string, password: string, full_name: string) =>
    req<{ access_token: string; user: BioUser }>("/auth/register", { method: "POST", body: JSON.stringify({ email, password, full_name }) }),
  me: () => req<BioUser>("/auth/me"),
  listDatasets: () => req<BioDataset[]>("/datasets"),
  uploadDataset: (fd: FormData) => req<BioDataset>("/datasets/upload", { method: "POST", body: fd }),
  listRuns: () => req<PipelineRun[]>("/runs"),
  createRun: (dataset_id: string, pipeline_name: string, params: Record<string, unknown>) =>
    req<PipelineRun>("/runs", { method: "POST", body: JSON.stringify({ dataset_id, pipeline_name, params }) }),
  compareRuns: (run_ids: string[]) => req<{ runs: PipelineRun[] }>("/compare", { method: "POST", body: JSON.stringify({ run_ids }) }),
};
