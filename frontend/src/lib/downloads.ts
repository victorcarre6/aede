/** Pure reducer + helpers for the live download queue. No React. */

import { clampPct } from "./format";
import type { Job, SSEEvent } from "./types";

export type Tone = "neutral" | "brand" | "success" | "error" | "warning";

export interface QueueItem {
  url: string;
  name: string;
  artist: string;
  coverUrl: string | null;
  progress: number;
  status: string;
  jobId: string | null;
}

/** Queue keyed by track URL (stable identity across a song's lifecycle). */
export type Queue = Record<string, QueueItem>;

const str = (v: unknown): string => (typeof v === "string" ? v : "");

/** Seed queue items from a freshly created job (before any SSE arrives). */
export function seedJob(queue: Queue, job: Job): Queue {
  const next: Queue = { ...queue };
  for (const song of job.songs ?? []) {
    if (!song?.url) continue;
    next[song.url] = {
      url: song.url,
      name: song.name ?? "",
      artist: song.artist ?? "",
      coverUrl: song.cover_url ?? null,
      progress: clampPct(song.progress),
      status: song.status || "Queued",
      jobId: job.job_id,
    };
  }
  return next;
}

/** Fold a `song_update` SSE event into the queue (tolerant of partial data). */
export function applyEvent(queue: Queue, event: SSEEvent): Queue {
  if (!event || event.type !== "song_update") return queue;
  const ev = event as Extract<SSEEvent, { type: "song_update" }>;
  const url = str(ev.url);
  if (!url) return queue;

  const prev = queue[url];
  const next: Queue = { ...queue };
  next[url] = {
    url,
    name: str(ev.name) || prev?.name || "",
    artist: str(ev.artist) || prev?.artist || "",
    coverUrl: ev.cover_url ?? prev?.coverUrl ?? null,
    progress: clampPct(ev.progress ?? prev?.progress ?? 0),
    status: str(ev.status) || prev?.status || "",
    jobId: ev.job_id ?? prev?.jobId ?? null,
  };
  return next;
}

/** Map a spotdl status string to a semantic tone for pills/bars. */
export function statusTone(status: string): Tone {
  const s = status.toLowerCase();
  if (s.includes("error") || s.includes("fail")) return "error";
  if (s.includes("done") || s.includes("complete")) return "success";
  if (s.includes("skip")) return "warning";
  if (!s || s.includes("queue")) return "neutral";
  return "brand"; // searching / downloading / converting / embedding
}

export const isDone = (status: string): boolean => {
  const t = statusTone(status);
  return t === "success" || t === "error" || t === "warning";
};

export const isActive = (status: string): boolean => !isDone(status);

/** Newest-first, active items before finished ones. */
export function orderedItems(queue: Queue): QueueItem[] {
  return Object.values(queue).sort((a, b) => {
    const aActive = isActive(a.status) ? 0 : 1;
    const bActive = isActive(b.status) ? 0 : 1;
    return aActive - bActive;
  });
}

export function overallProgress(items: QueueItem[]): number {
  if (items.length === 0) return 0;
  return Math.round(items.reduce((sum, it) => sum + it.progress, 0) / items.length);
}

export interface QueueSummary {
  total: number;
  done: number;
  active: number;
  failed: number;
}

export function summarize(items: QueueItem[]): QueueSummary {
  let done = 0;
  let failed = 0;
  let active = 0;
  for (const it of items) {
    const tone = statusTone(it.status);
    if (tone === "error") failed += 1;
    else if (tone === "success" || tone === "warning") done += 1;
    else active += 1;
  }
  return { total: items.length, done, active, failed };
}
