import type { PipelineResult, TrialMetadata, PatientProfile } from "../types";

const BASE = `${import.meta.env.BASE_URL}demo-data/`;

export const IS_GITHUB_PAGES =
  typeof window !== "undefined" && window.location.hostname.endsWith("github.io");

async function fetchJsonOrThrow<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(url, init);
  if (!resp.ok) {
    throw new Error(`HTTP ${resp.status} for ${url}`);
  }
  return (await resp.json()) as T;
}

export async function apiFetchHealth(): Promise<Record<string, unknown>> {
  if (!IS_GITHUB_PAGES) {
    try {
      return await fetchJsonOrThrow("/api/health");
    } catch {
      // Fallback to static cache
    }
  }
  return fetchJsonOrThrow(`${BASE}health.json`);
}

export async function apiFetchDemoTrials(): Promise<TrialMetadata[]> {
  if (!IS_GITHUB_PAGES) {
    try {
      return await fetchJsonOrThrow("/api/trials/demo");
    } catch {
      // Fallback to static cache
    }
  }
  return fetchJsonOrThrow(`${BASE}trials.json`);
}

export async function apiFetchTrial(nctId: string): Promise<TrialMetadata> {
  const id = nctId.trim().toUpperCase();
  if (!IS_GITHUB_PAGES) {
    try {
      return await fetchJsonOrThrow(`/api/trials/${encodeURIComponent(id)}?prefer_mock=false`);
    } catch {
      // Fallback to static cache
    }
  }
  const trials = await apiFetchDemoTrials();
  const found = trials.find((t) => t.nct_id.toUpperCase() === id);
  if (found) return found;
  throw new Error(
    `Trial ${id} is not in the static offline demo cache. Select one of the 4 cached trials or run locally with Docker + FastAPI.`
  );
}

export async function apiRunMatch(
  nctId: string,
  preferMockTrial = true,
  forceFallback = false
): Promise<PipelineResult> {
  const id = nctId.trim().toUpperCase();
  if (!IS_GITHUB_PAGES) {
    try {
      return await fetchJsonOrThrow("/api/match", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          nct_id: id,
          prefer_mock_trial: preferMockTrial,
          force_fallback: forceFallback,
        }),
      });
    } catch {
      // Fallback to static cache
    }
  }
  return fetchJsonOrThrow(`${BASE}match_${encodeURIComponent(id)}.json`);
}

export async function apiFetchPatientProfile(patientId: string): Promise<PatientProfile> {
  const id = encodeURIComponent(patientId);
  if (!IS_GITHUB_PAGES) {
    try {
      return await fetchJsonOrThrow(`/api/patients/${id}/profile`);
    } catch {
      // Fallback to static cache
    }
  }
  return fetchJsonOrThrow(`${BASE}patients/${id}.json`);
}

export async function apiFetchDocumentBase64(
  docId: string
): Promise<{ doc_id: string; pdf_base64: string }> {
  const id = encodeURIComponent(docId);
  if (!IS_GITHUB_PAGES) {
    try {
      return await fetchJsonOrThrow(`/api/documents/${id}/content`);
    } catch {
      // Fallback to static cache
    }
  }
  return fetchJsonOrThrow(`${BASE}documents/${id}.json`);
}
