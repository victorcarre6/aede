/** Typed HTTP client for the Aede backend. Pure — no React. */

import type {
  Health,
  Job,
  LibraryTrack,
  Options,
  Recommendations,
  RecommendationSeed,
  ResolveResp,
  Settings,
  Song,
  Stats,
} from "./types";

const BASE = "/api";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = (await res.json()) as { detail?: string };
      if (body?.detail) detail = body.detail;
    } catch {
      /* non-JSON error body */
    }
    throw new Error(detail || `Request failed (${res.status})`);
  }
  return (await res.json()) as T;
}

export const api = {
  health: () => req<Health>("/health"),
  options: () => req<Options>("/options"),

  search: (q: string) =>
    req<Song[]>(`/search?q=${encodeURIComponent(q)}`),

  resolve: (query: string) =>
    req<ResolveResp>("/resolve", {
      method: "POST",
      body: JSON.stringify({ query }),
    }),

  recommendations: (seed: RecommendationSeed) =>
    req<Recommendations>(
      `/recommendations?title=${encodeURIComponent(seed.title)}` +
        `&artist=${encodeURIComponent(seed.artist)}` +
        `&album=${encodeURIComponent(seed.album)}`,
    ),

  createJob: (queries: string[], name?: string) =>
    req<Job>("/jobs", {
      method: "POST",
      body: JSON.stringify({ queries, name: name ?? null }),
    }),

  library: (q = "", sort = "recent") =>
    req<LibraryTrack[]>(
      `/library?q=${encodeURIComponent(q)}&sort=${encodeURIComponent(sort)}`,
    ),

  stats: () => req<Stats>("/stats"),

  getSettings: () => req<Settings>("/settings"),
  putSettings: (settings: Settings) =>
    req<Settings>("/settings", {
      method: "PUT",
      body: JSON.stringify(settings),
    }),
};

/** URL to stream an audio file (accepts a path relative to the music dir). */
export const streamUrl = (path: string) =>
  `${BASE}/stream?path=${encodeURIComponent(path)}`;

/** URL to the embedded cover art of a file (may 404 → fall back to cover_url). */
export const coverUrl = (path: string) =>
  `${BASE}/library/cover?path=${encodeURIComponent(path)}`;

/** URL that serves a single file as a browser download (attachment). */
export const fileDownloadUrl = (path: string) =>
  `${BASE}/download?path=${encodeURIComponent(path)}`;

/** POST several paths and get back a zip blob to save in the browser. */
export async function zipBlob(paths: string[]): Promise<Blob> {
  const res = await fetch(`${BASE}/library/zip`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ paths }),
  });
  if (!res.ok) throw new Error(`Zip download failed (${res.status})`);
  return res.blob();
}
