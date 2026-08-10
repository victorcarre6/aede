/** Download tab: resolve a URL/search, pick tracks, and watch the live queue. */

import { Check, Download, ListChecks, Search } from "lucide-react";
import { useMemo, useState } from "react";

import { api } from "../lib/api";
import {
  orderedItems,
  overallProgress,
  summarize,
} from "../lib/downloads";
import type { Queue } from "../lib/downloads";
import { formatDuration } from "../lib/format";
import type { Song } from "../lib/types";
import type { RecommendationSeed } from "../lib/types";
import { RecommendationsPanel } from "./RecommendationsPanel";
import { SongCard } from "./SongCard";
import {
  Button,
  Card,
  Empty,
  Label,
  Pill,
  ProgressBar,
  SectionTitle,
  Spinner,
  Thumb,
} from "./ui";

interface Props {
  queue: Queue;
  recommendationSeed: RecommendationSeed | null;
  downloaderReady: boolean;
  onStartJob: (queries: string[], name?: string) => Promise<void>;
  onClearFinished: () => void;
}

const EXAMPLES = [
  "https://open.spotify.com/track/…",
  "https://open.spotify.com/playlist/…",
  "artist - title",
];

export function DownloadTab({
  queue,
  recommendationSeed,
  downloaderReady,
  onStartJob,
  onClearFinished,
}: Props) {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [results, setResults] = useState<Song[] | null>(null);
  const [listName, setListName] = useState<string | null>(null);
  const [selected, setSelected] = useState<Set<string>>(new Set());

  const items = useMemo(() => orderedItems(queue), [queue]);
  const summary = useMemo(() => summarize(items), [items]);
  const overall = overallProgress(items);

  const fetchTracks = async (requestedQuery?: string) => {
    const q = (requestedQuery ?? query).trim();
    if (!q) return;
    setQuery(q);
    setLoading(true);
    setError(null);
    setResults(null);
    try {
      const isUrl = /open\.spotify\.com|https?:\/\//.test(q);
      if (isUrl) {
        const resp = await api.resolve(q);
        setResults(resp.songs);
        setListName(resp.songs[0]?.list_name ?? null);
        setSelected(new Set(resp.songs.map((s) => s.url)));
      } else {
        const songs = await api.search(q);
        setResults(songs);
        setListName(null);
        setSelected(new Set());
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to fetch tracks");
    } finally {
      setLoading(false);
    }
  };

  const toggle = (url: string) =>
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(url)) next.delete(url);
      else next.add(url);
      return next;
    });

  const startSelected = async () => {
    const urls = (results ?? [])
      .filter((s) => selected.has(s.url))
      .map((s) => s.url);
    if (!urls.length) return;
    setStarting(true);
    try {
      await onStartJob(urls, listName ?? undefined);
      setResults(null);
      setSelected(new Set());
      setQuery("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to start download");
    } finally {
      setStarting(false);
    }
  };

  return (
    <div className="space-y-5">
      {!downloaderReady && (
        <div className="rounded-lg border border-warning bg-warning/10 px-4 py-3 text-sm text-warning">
          Downloads are disabled — ffmpeg isn't available on the server. You can still
          browse and resolve tracks.
        </div>
      )}

      {/* Search / URL box */}
      <Card className="p-5">
        <SectionTitle>Download from Spotify</SectionTitle>
        <div className="flex flex-col gap-2 sm:flex-row">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && fetchTracks()}
            placeholder="Paste a track / album / playlist URL, or search…"
            className="h-9 flex-1 rounded-md border border-border bg-background px-3 text-sm text-foreground outline-none placeholder:text-muted-foreground focus:border-brand"
          />
          <Button
            onClick={() => void fetchTracks()}
            disabled={loading || !query.trim()}
            iconStart={loading ? <Spinner /> : <Search className="size-4" />}
          >
            Fetch tracks
          </Button>
        </div>
        <div className="mt-2 flex flex-wrap gap-1.5">
          {EXAMPLES.map((ex) => (
            <span key={ex} className="text-[11px] text-muted-foreground">
              {ex}
            </span>
          ))}
        </div>
        {error && (
          <div className="mt-3 rounded-md border border-error bg-error/10 px-3 py-2 text-sm text-error">
            {error}
          </div>
        )}
      </Card>

      {recommendationSeed && (
        <RecommendationsPanel
          seed={recommendationSeed}
          onSearch={(suggestion) => void fetchTracks(suggestion)}
        />
      )}

      {/* Resolved track picker */}
      {results && (
        <Card className="p-5">
          <div className="mb-3 flex items-center justify-between gap-2">
            <SectionTitle>
              {listName ? `${listName} · ` : ""}
              {results.length} track{results.length === 1 ? "" : "s"}
            </SectionTitle>
            <div className="flex items-center gap-2">
              <Button
                variant="ghost"
                onClick={() => setSelected(new Set(results.map((s) => s.url)))}
              >
                Select all
              </Button>
              <Button variant="ghost" onClick={() => setSelected(new Set())}>
                Clear
              </Button>
              <Button
                onClick={startSelected}
                disabled={!downloaderReady || starting || selected.size === 0}
                iconStart={
                  starting ? <Spinner /> : <Download className="size-4" />
                }
              >
                Download {selected.size || ""}
              </Button>
            </div>
          </div>

          {results.length === 0 ? (
            <Empty>No tracks found for this query.</Empty>
          ) : (
            <div className="flex flex-col gap-1">
              {results.map((song) => {
                const on = selected.has(song.url);
                return (
                  <button
                    key={song.url}
                    type="button"
                    onClick={() => toggle(song.url)}
                    className={
                      "flex items-center gap-3 rounded-lg border px-3 py-2 text-left transition-colors " +
                      (on
                        ? "border-brand bg-brand/8"
                        : "border-border hover:bg-muted")
                    }
                  >
                    <span
                      className={
                        "flex size-5 shrink-0 items-center justify-center rounded border " +
                        (on
                          ? "border-brand bg-brand text-brand-foreground"
                          : "border-border")
                      }
                    >
                      {on && <Check className="size-3.5" />}
                    </span>
                    <Thumb src={song.cover_url} alt={song.name} size="sm" />
                    <span className="min-w-0 flex-1">
                      <span className="flex items-center gap-2">
                        <span className="truncate text-sm font-medium text-foreground">
                          {song.name}
                        </span>
                        {song.downloaded && <Pill tone="success">in library</Pill>}
                      </span>
                      <span className="truncate text-xs text-muted-foreground">
                        {song.artist}
                        {song.album ? ` · ${song.album}` : ""}
                      </span>
                    </span>
                    <span className="shrink-0 text-xs tabular-nums text-muted-foreground">
                      {formatDuration(song.duration)}
                    </span>
                  </button>
                );
              })}
            </div>
          )}
        </Card>
      )}

      {/* Live queue */}
      <Card className="p-5">
        <div className="mb-3 flex items-center justify-between gap-2">
          <SectionTitle>
            <span className="inline-flex items-center gap-2">
              <ListChecks className="size-4 text-brand" />
              Download queue
            </span>
          </SectionTitle>
          {items.length > 0 && (
            <div className="flex items-center gap-2">
              <Pill tone="brand">{summary.active} active</Pill>
              <Pill tone="success">{summary.done} done</Pill>
              {summary.failed > 0 && <Pill tone="error">{summary.failed} failed</Pill>}
              <Button variant="ghost" onClick={onClearFinished}>
                Clear finished
              </Button>
            </div>
          )}
        </div>

        {items.length === 0 ? (
          <Empty>Nothing downloading yet. Fetch some tracks above to begin.</Empty>
        ) : (
          <div className="space-y-3">
            <div className="flex items-center gap-3">
              <Label>Overall</Label>
              <ProgressBar value={overall} />
              <span className="w-9 shrink-0 text-right text-[11px] tabular-nums text-muted-foreground">
                {overall}%
              </span>
            </div>
            <div className="grid gap-2 md:grid-cols-2">
              {items.map((item) => (
                <SongCard key={item.url} item={item} />
              ))}
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
