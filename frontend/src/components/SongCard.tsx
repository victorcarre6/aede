/** One live-download row: cover, title/artist, animated progress + status pill. */

import { statusTone } from "../lib/downloads";
import type { QueueItem } from "../lib/downloads";
import { Pill, ProgressBar, Thumb } from "./ui";

export function SongCard({ item }: { item: QueueItem }) {
  const tone = statusTone(item.status);
  return (
    <div className="flex items-center gap-3 rounded-lg border border-border bg-background p-3">
      <Thumb src={item.coverUrl} alt={item.name} size="sm" />
      <div className="min-w-0 flex-1">
        <div className="flex items-center justify-between gap-2">
          <div className="truncate text-sm font-medium text-foreground">
            {item.name || "—"}
          </div>
          <Pill tone={tone}>{item.status || "…"}</Pill>
        </div>
        <div className="truncate text-xs text-muted-foreground">{item.artist}</div>
        <div className="mt-2 flex items-center gap-2">
          <ProgressBar value={item.progress} tone={tone} />
          <span className="w-9 shrink-0 text-right text-[11px] tabular-nums text-muted-foreground">
            {item.progress}%
          </span>
        </div>
      </div>
    </div>
  );
}
