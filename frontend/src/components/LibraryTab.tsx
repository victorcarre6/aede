/** Library tab: browse downloaded tracks, play them in-app, select + download to the browser. */

import { Check, Download, Play, Search } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { api, fileDownloadUrl, zipBlob } from "../lib/api";
import { formatBytes, formatDuration, timeAgo } from "../lib/format";
import type { LibraryTrack } from "../lib/types";
import { Select } from "./controls";
import { Button, Card, Empty, Pill, SectionTitle, Spinner, Thumb } from "./ui";

const SORTS = [
  { value: "recent", label: "Newest" },
  { value: "title", label: "Title" },
  { value: "artist", label: "Artist" },
  { value: "size", label: "Size" },
];

/** Trigger a browser download for a URL (server sets the attachment filename). */
function browserDownload(url: string, filename?: string) {
  const a = document.createElement("a");
  a.href = url;
  if (filename) a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

interface Props {
  version: number;
  playingPath: string | null;
  onPlay: (track: LibraryTrack) => void;
}

export function LibraryTab({ version, playingPath, onPlay }: Props) {
  const [tracks, setTracks] = useState<LibraryTrack[]>([]);
  const [query, setQuery] = useState("");
  const [debounced, setDebounced] = useState("");
  const [sort, setSort] = useState("recent");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [downloading, setDownloading] = useState(false);

  // Debounce the search box.
  useEffect(() => {
    const id = setTimeout(() => setDebounced(query.trim()), 250);
    return () => clearTimeout(id);
  }, [query]);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    api
      .library(debounced, sort)
      .then((data) => {
        if (!alive) return;
        setTracks(data);
        // Drop selections for tracks that are no longer listed.
        setSelected((prev) => {
          const ids = new Set(data.map((t) => t.id));
          return new Set([...prev].filter((id) => ids.has(id)));
        });
      })
      .catch((e) => alive && setError(e instanceof Error ? e.message : "Failed"))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, [debounced, sort, version]);

  const allSelected = tracks.length > 0 && tracks.every((t) => selected.has(t.id));

  const toggleOne = (id: number) =>
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  const toggleAll = () =>
    setSelected(allSelected ? new Set() : new Set(tracks.map((t) => t.id)));

  const chosen = useMemo(
    () => tracks.filter((t) => selected.has(t.id)),
    [tracks, selected],
  );

  const downloadSelected = async () => {
    const paths = chosen.map((t) => t.path);
    if (paths.length === 0) return;
    setDownloading(true);
    setError(null);
    try {
      if (paths.length === 1) {
        browserDownload(fileDownloadUrl(paths[0]));
      } else {
        const blob = await zipBlob(paths);
        const url = URL.createObjectURL(blob);
        browserDownload(url, "spotdl-web.zip");
        setTimeout(() => URL.revokeObjectURL(url), 10000);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Download failed");
    } finally {
      setDownloading(false);
    }
  };

  return (
    <div className="space-y-4">
      <Card className="p-4">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search your library…"
              className="h-9 w-full rounded-md border border-border bg-background pl-9 pr-3 text-sm text-foreground outline-none placeholder:text-muted-foreground focus:border-brand"
            />
          </div>
          <div className="flex items-center gap-2">
            <span className="text-xs text-muted-foreground">Sort</span>
            <Select value={sort} onValueChange={setSort} options={SORTS} />
          </div>
        </div>
      </Card>

      {error && (
        <div className="rounded-md border border-error bg-error/10 px-3 py-2 text-sm text-error">
          {error}
        </div>
      )}

      <Card className="p-5">
        <div className="mb-3 flex items-center justify-between gap-2">
          <div className="flex items-center gap-3">
            <SectionTitle>
              {tracks.length} track{tracks.length === 1 ? "" : "s"}
            </SectionTitle>
            {loading && <Spinner className="text-muted-foreground" />}
          </div>
          <div className="flex items-center gap-2">
            {selected.size > 0 && (
              <span className="text-xs text-muted-foreground">
                {selected.size} selected
              </span>
            )}
            <Button variant="ghost" onClick={toggleAll} disabled={tracks.length === 0}>
              {allSelected ? "Clear" : "Select all"}
            </Button>
            <Button
              onClick={downloadSelected}
              disabled={selected.size === 0 || downloading}
              iconStart={
                downloading ? <Spinner /> : <Download className="size-4" />
              }
            >
              Download selected {selected.size || ""}
            </Button>
          </div>
        </div>

        {tracks.length === 0 && !loading ? (
          <Empty>
            {debounced
              ? "No tracks match your search."
              : "Your library is empty — download something from the Download tab."}
          </Empty>
        ) : (
          <div className="flex flex-col divide-y divide-border/60">
            {tracks.map((track) => {
              const isPlaying = playingPath === track.path;
              const isSelected = selected.has(track.id);
              return (
                <div
                  key={track.id}
                  className={
                    "group flex items-center gap-3 py-2.5 " +
                    (isPlaying ? "text-brand" : "")
                  }
                >
                  <button
                    type="button"
                    onClick={() => toggleOne(track.id)}
                    aria-label={isSelected ? "Deselect" : "Select"}
                    aria-pressed={isSelected}
                    className={
                      "flex size-5 shrink-0 items-center justify-center rounded border transition-colors " +
                      (isSelected
                        ? "border-brand bg-brand text-brand-foreground"
                        : "border-border hover:border-brand")
                    }
                  >
                    {isSelected && <Check className="size-3.5" />}
                  </button>

                  <button
                    type="button"
                    onClick={() => onPlay(track)}
                    className="relative shrink-0"
                    aria-label={`Play ${track.title}`}
                  >
                    <Thumb src={track.cover_url} alt={track.title} size="sm" />
                    <span className="absolute inset-0 flex items-center justify-center rounded-md bg-background/60 opacity-0 transition-opacity group-hover:opacity-100">
                      <Play className="size-4 text-foreground" />
                    </span>
                  </button>

                  <div className="min-w-0 flex-1">
                    <div className="truncate text-sm font-medium text-foreground">
                      {track.title}
                    </div>
                    <div className="truncate text-xs text-muted-foreground">
                      {track.artist}
                      {track.album ? ` · ${track.album}` : ""}
                      {track.year ? ` · ${track.year}` : ""}
                    </div>
                  </div>

                  <div className="hidden shrink-0 items-center gap-2 sm:flex">
                    <Pill>{track.fmt.toUpperCase()}</Pill>
                    <span className="w-14 text-right text-xs tabular-nums text-muted-foreground">
                      {formatDuration(track.duration)}
                    </span>
                    <span className="w-16 text-right text-xs tabular-nums text-muted-foreground">
                      {formatBytes(track.size_bytes)}
                    </span>
                    <span className="w-20 text-right text-xs text-muted-foreground">
                      {timeAgo(track.downloaded_at)}
                    </span>
                  </div>

                  <a
                    href={fileDownloadUrl(track.path)}
                    className="flex size-8 shrink-0 items-center justify-center rounded-md text-muted-foreground opacity-0 transition-opacity hover:bg-muted hover:text-foreground group-hover:opacity-100"
                    aria-label={`Download ${track.title}`}
                    title="Download this track"
                  >
                    <Download className="size-4" />
                  </a>
                </div>
              );
            })}
          </div>
        )}
      </Card>
    </div>
  );
}
