/** Sticky bottom audio player. Lives in the app shell so playback survives tab switches. */

import { Pause, Play, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { streamUrl } from "../lib/api";
import { formatDuration } from "../lib/format";
import type { LibraryTrack } from "../lib/types";
import { Thumb } from "./ui";

export function AudioPlayer({
  track,
  onClose,
}: {
  track: LibraryTrack;
  onClose: () => void;
}) {
  const audioRef = useRef<HTMLAudioElement>(null);
  const [playing, setPlaying] = useState(false);
  const [current, setCurrent] = useState(0);
  const [duration, setDuration] = useState(track.duration || 0);

  // Autoplay whenever the selected track changes.
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;
    setCurrent(0);
    audio.load();
    audio
      .play()
      .then(() => setPlaying(true))
      .catch(() => setPlaying(false));
  }, [track.path]);

  const toggle = () => {
    const audio = audioRef.current;
    if (!audio) return;
    if (audio.paused) {
      void audio.play();
      setPlaying(true);
    } else {
      audio.pause();
      setPlaying(false);
    }
  };

  const seek = (value: number) => {
    const audio = audioRef.current;
    if (!audio) return;
    audio.currentTime = value;
    setCurrent(value);
  };

  return (
    <div className="sticky bottom-0 z-30 border-t border-border bg-background/95 backdrop-blur">
      <audio
        ref={audioRef}
        src={streamUrl(track.path)}
        preload="metadata"
        onTimeUpdate={(e) => setCurrent(e.currentTarget.currentTime)}
        onLoadedMetadata={(e) =>
          setDuration(e.currentTarget.duration || track.duration)
        }
        onEnded={() => setPlaying(false)}
      />
      <div className="mx-auto flex max-w-5xl items-center gap-3 px-6 py-2.5">
        <Thumb src={track.cover_url} alt={track.title} size="sm" />
        <div className="w-40 min-w-0">
          <div className="truncate text-sm font-medium text-foreground">
            {track.title}
          </div>
          <div className="truncate text-xs text-muted-foreground">{track.artist}</div>
        </div>

        <button
          type="button"
          onClick={toggle}
          aria-label={playing ? "Pause" : "Play"}
          className="flex size-9 shrink-0 items-center justify-center rounded-full bg-brand text-brand-foreground hover:opacity-90"
        >
          {playing ? <Pause className="size-4" /> : <Play className="size-4" />}
        </button>

        <span className="w-10 shrink-0 text-right text-[11px] tabular-nums text-muted-foreground">
          {formatDuration(current)}
        </span>
        <input
          type="range"
          min={0}
          max={duration || 0}
          step={0.1}
          value={current}
          onChange={(e) => seek(Number(e.target.value))}
          className="h-1 flex-1 cursor-pointer accent-brand"
          aria-label="Seek"
        />
        <span className="w-10 shrink-0 text-[11px] tabular-nums text-muted-foreground">
          {formatDuration(duration)}
        </span>

        <button
          type="button"
          onClick={onClose}
          aria-label="Close player"
          className="flex size-9 shrink-0 items-center justify-center rounded-md text-muted-foreground hover:bg-muted"
        >
          <X className="size-4" />
        </button>
      </div>
    </div>
  );
}
