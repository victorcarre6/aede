import { House, Music2 } from "lucide-react";
import { lazy, Suspense, useCallback, useEffect, useState } from "react";

import { AudioPlayer } from "./components/AudioPlayer";
import { DownloadTab } from "./components/DownloadTab";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { LibraryTab } from "./components/LibraryTab";
import { SettingsTab } from "./components/SettingsTab";
import { Tabs } from "./components/Tabs";
import { Pill, Spinner } from "./components/ui";

// Code-split the charts (recharts) so they load only when the Stats tab opens.
const StatsTab = lazy(() =>
  import("./components/StatsTab").then((m) => ({ default: m.StatsTab })),
);
import { api } from "./lib/api";
import { applyEvent, isActive, seedJob } from "./lib/downloads";
import type { Queue } from "./lib/downloads";
import { connectEvents } from "./lib/sse";
import type { ConnState } from "./lib/sse";
import type { Health, LibraryTrack, RecommendationSeed } from "./lib/types";

type TabValue = "download" | "library" | "stats" | "settings";

const TAB_ITEMS: { value: TabValue; label: string }[] = [
  { value: "download", label: "Download" },
  { value: "library", label: "Library" },
  { value: "stats", label: "Stats" },
  { value: "settings", label: "Settings" },
];

const CONN_TONE: Record<ConnState, "success" | "warning" | "neutral"> = {
  open: "success",
  connecting: "warning",
  closed: "neutral",
};

const CONN_LABEL: Record<ConnState, string> = {
  open: "live",
  connecting: "connecting…",
  closed: "offline",
};

export function App() {
  const [tab, setTab] = useState<TabValue>("download");
  const [queue, setQueue] = useState<Queue>({});
  const [conn, setConn] = useState<ConnState>("connecting");
  const [libraryVersion, setLibraryVersion] = useState(0);
  const [health, setHealth] = useState<Health | null>(null);
  const [playing, setPlaying] = useState<LibraryTrack | null>(null);
  const [recommendationSeed, setRecommendationSeed] =
    useState<RecommendationSeed | null>(null);

  const refreshHealth = useCallback(() => {
    api.health().then(setHealth).catch(() => setHealth(null));
  }, []);

  useEffect(() => {
    refreshHealth();
  }, [refreshHealth]);

  // Single SSE connection for the whole app lifetime.
  useEffect(() => {
    return connectEvents({
      onState: setConn,
      onEvent: (event) => {
        if (event.type === "song_update") {
          setQueue((q) => applyEvent(q, event));
        } else if (event.type === "library_changed") {
          setLibraryVersion((v) => v + 1);
        } else if (
          event.type === "download_completed" &&
          typeof event.title === "string" &&
          typeof event.artist === "string"
        ) {
          setRecommendationSeed({
            title: event.title,
            artist: event.artist,
            album: typeof event.album === "string" ? event.album : "",
            cover_url:
              typeof event.cover_url === "string" ? event.cover_url : null,
          });
        }
      },
    });
  }, []);

  const startJob = useCallback(async (queries: string[], name?: string) => {
    const job = await api.createJob(queries, name);
    setQueue((q) => seedJob(q, job));
  }, []);

  const clearFinished = useCallback(() => {
    setQueue((q) => {
      const next: Queue = {};
      for (const [url, item] of Object.entries(q)) {
        if (isActive(item.status)) next[url] = item;
      }
      return next;
    });
  }, []);

  const downloadsDisabled = health != null && !health.downloader_ready;

  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground">
      <header className="sticky top-0 z-20 border-b border-border bg-background/80 backdrop-blur">
        <div className="mx-auto flex w-full max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2">
            <div className="flex size-8 items-center justify-center rounded-lg bg-brand text-brand-foreground">
              <Music2 className="size-4" />
            </div>
            <a
              href="http://192.168.1.50:3141"
              target="_blank"
              rel="noreferrer"
              title="Ouvrir l'accueil Atlas"
              aria-label="Ouvrir l'accueil Atlas"
              className="flex size-8 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
            >
              <House className="size-4" />
            </a>
            <span className="font-semibold">Aede</span>
          </div>
          <div className="flex items-center gap-2">
            {downloadsDisabled && <Pill tone="warning">downloads off</Pill>}
            <Pill tone={CONN_TONE[conn]}>
              <span className="inline-flex items-center gap-1.5">
                <span
                  className={
                    "size-1.5 rounded-full " +
                    (conn === "open"
                      ? "bg-success"
                      : conn === "connecting"
                        ? "bg-warning"
                        : "bg-muted-foreground")
                  }
                />
                {CONN_LABEL[conn]}
              </span>
            </Pill>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-6 py-6">
        <Tabs<TabValue>
          items={TAB_ITEMS}
          value={tab}
          onValueChange={setTab}
          theme="pill"
          className="mb-5"
        />

        <ErrorBoundary key={tab}>
          {tab === "download" && (
            <DownloadTab
              queue={queue}
              recommendationSeed={recommendationSeed}
              downloaderReady={!!health?.downloader_ready}
              onStartJob={startJob}
              onClearFinished={clearFinished}
            />
          )}
          {tab === "library" && (
            <LibraryTab
              version={libraryVersion}
              playingPath={playing?.path ?? null}
              onPlay={setPlaying}
            />
          )}
          {tab === "stats" && (
            <Suspense
              fallback={
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Spinner /> Loading charts…
                </div>
              }
            >
              <StatsTab version={libraryVersion} />
            </Suspense>
          )}
          {tab === "settings" && (
            <SettingsTab health={health} onAfterSave={refreshHealth} />
          )}
        </ErrorBoundary>
      </main>

      {playing && (
        <AudioPlayer track={playing} onClose={() => setPlaying(null)} />
      )}
    </div>
  );
}
