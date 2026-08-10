/** Compact post-download discovery powered by spotDL's YTMusic dependency. */

import { Disc3, Search, Sparkles, Users } from "lucide-react";
import { useEffect, useState } from "react";

import { api } from "../lib/api";
import type {
  RecommendationItem,
  Recommendations,
  RecommendationSeed,
} from "../lib/types";
import { Button, Card, Empty, Pill, Spinner, Thumb } from "./ui";

function SuggestionList({
  items,
  empty,
  onSearch,
}: {
  items: RecommendationItem[];
  empty: string;
  onSearch: (query: string) => void;
}) {
  if (items.length === 0) {
    return <Empty>{empty}</Empty>;
  }
  return (
    <div className="flex flex-col divide-y divide-border/60">
      {items.map((item) => (
        <div
          key={`${item.kind}:${item.title}:${item.subtitle}`}
          className="flex items-center gap-3 py-2.5"
        >
          <Thumb src={item.cover_url} alt={item.title} size="sm" />
          <div className="min-w-0 flex-1">
            <div className="truncate text-sm font-medium text-foreground">
              {item.title}
            </div>
            <div className="truncate text-xs text-muted-foreground">
              {item.subtitle}
            </div>
          </div>
          <Button
            variant="ghost"
            className="shrink-0"
            onClick={() => onSearch(item.query)}
            iconStart={<Search className="size-3.5" />}
          >
            Search
          </Button>
        </div>
      ))}
    </div>
  );
}

export function RecommendationsPanel({
  seed,
  onSearch,
}: {
  seed: RecommendationSeed;
  onSearch: (query: string) => void;
}) {
  const [data, setData] = useState<Recommendations | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    setError(null);
    setData(null);
    api
      .recommendations(seed)
      .then((result) => alive && setData(result))
      .catch((reason) => {
        if (alive) {
          setError(reason instanceof Error ? reason.message : "Suggestions unavailable");
        }
      })
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, [seed]);

  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-sm font-semibold text-foreground">
            <Sparkles className="size-4 text-brand" />
            Keep discovering
          </h2>
          <p className="mt-0.5 text-xs text-muted-foreground">
            Inspired by {seed.artist} — {seed.title}
          </p>
        </div>
        <Pill tone="brand">Listening</Pill>
      </div>

      {loading && (
        <Card className="flex items-center gap-2 p-5 text-sm text-muted-foreground">
          <Spinner /> Finding related music…
        </Card>
      )}
      {error && (
        <div className="rounded-md border border-warning bg-warning/10 px-3 py-2 text-sm text-warning">
          {error}
        </div>
      )}
      {data && (
        <>
          <Card className="p-5">
            <h3 className="mb-1 flex items-center gap-2 text-sm font-semibold">
              <Sparkles className="size-4 text-brand" /> 5 suggested songs
            </h3>
            <SuggestionList
              items={data.songs}
              empty="No related songs found."
              onSearch={onSearch}
            />
          </Card>

          <div className="grid gap-3 md:grid-cols-2">
            <Card className="p-5">
              <h3 className="mb-1 flex items-center gap-2 text-sm font-semibold">
                <Users className="size-4 text-brand" /> 2 suggested artists
              </h3>
              <SuggestionList
                items={data.artists}
                empty="No related artists found."
                onSearch={onSearch}
              />
            </Card>
            <Card className="p-5">
              <h3 className="mb-1 flex items-center gap-2 text-sm font-semibold">
                <Disc3 className="size-4 text-brand" /> 2 suggested albums
              </h3>
              <SuggestionList
                items={data.albums}
                empty="No related albums found."
                onSearch={onSearch}
              />
            </Card>
          </div>
        </>
      )}
    </section>
  );
}
