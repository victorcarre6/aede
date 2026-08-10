/** Stats tab: an analytics dashboard over the download history (recharts). */

import { Clock, HardDrive, Music2, Users } from "lucide-react";
import { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { api } from "../lib/api";
import { formatBytes, formatDuration } from "../lib/format";
import type { Stats } from "../lib/types";
import { Card, Empty, SectionTitle, Spinner, Stat } from "./ui";

const PALETTE = [
  "oklch(62% 0.15 158)",
  "oklch(64% 0.13 210)",
  "oklch(70% 0.15 130)",
  "oklch(72% 0.15 85)",
  "oklch(63% 0.16 300)",
  "oklch(65% 0.19 25)",
  "oklch(68% 0.12 250)",
  "oklch(62% 0.14 340)",
];

const TOOLTIP_STYLE = {
  background: "oklch(var(--background))",
  border: "1px solid oklch(var(--border))",
  borderRadius: 8,
  fontSize: 12,
  color: "oklch(var(--foreground))",
} as const;

const AXIS = { fill: "currentColor", fontSize: 11 } as const;

function ChartCard({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <Card className="p-5">
      <SectionTitle>{title}</SectionTitle>
      <div className="text-muted-foreground">{children}</div>
    </Card>
  );
}

export function StatsTab({ version }: { version: number }) {
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    api
      .stats()
      .then((data) => alive && setStats(data))
      .catch(() => alive && setStats(null))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
  }, [version]);

  if (loading && !stats) {
    return (
      <div className="flex items-center gap-2 text-sm text-muted-foreground">
        <Spinner /> Loading stats…
      </div>
    );
  }

  if (!stats || stats.total_tracks === 0) {
    return <Empty>No download history yet — your stats will appear here.</Empty>;
  }

  const avg =
    stats.total_tracks > 0 ? stats.total_bytes / stats.total_tracks : 0;

  return (
    <div className="space-y-4">
      {/* Headline numbers */}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat
          label="Tracks"
          value={stats.total_tracks}
          icon={<Music2 className="size-4" />}
        />
        <Stat
          label="Library size"
          value={formatBytes(stats.total_bytes)}
          hint={`~${formatBytes(avg)} avg`}
          icon={<HardDrive className="size-4" />}
        />
        <Stat
          label="Total time"
          value={formatDuration(stats.total_duration)}
          icon={<Clock className="size-4" />}
        />
        <Stat
          label="Artists"
          value={stats.top_artists.length}
          hint="distinct (top 10 shown)"
          icon={<Users className="size-4" />}
        />
      </div>

      {/* Timeline */}
      <ChartCard title="Downloads over time">
        <ResponsiveContainer width="100%" height={220}>
          <AreaChart data={stats.timeline} margin={{ top: 8, right: 8, left: -18 }}>
            <defs>
              <linearGradient id="dl" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={PALETTE[0]} stopOpacity={0.5} />
                <stop offset="100%" stopColor={PALETTE[0]} stopOpacity={0.03} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="currentColor" strokeOpacity={0.12} vertical={false} />
            <XAxis dataKey="day" tick={AXIS} stroke="currentColor" strokeOpacity={0.3} />
            <YAxis allowDecimals={false} tick={AXIS} stroke="currentColor" strokeOpacity={0.3} />
            <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ stroke: PALETTE[0] }} />
            <Area
              type="monotone"
              dataKey="value"
              name="tracks"
              stroke={PALETTE[0]}
              fill="url(#dl)"
              strokeWidth={2}
            />
          </AreaChart>
        </ResponsiveContainer>
      </ChartCard>

      <div className="grid gap-4 lg:grid-cols-2">
        {/* Top artists */}
        <ChartCard title="Top artists">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart
              data={stats.top_artists}
              layout="vertical"
              margin={{ left: 12, right: 12 }}
            >
              <CartesianGrid stroke="currentColor" strokeOpacity={0.12} horizontal={false} />
              <XAxis type="number" allowDecimals={false} tick={AXIS} stroke="currentColor" strokeOpacity={0.3} />
              <YAxis
                type="category"
                dataKey="key"
                width={110}
                tick={AXIS}
                stroke="currentColor"
                strokeOpacity={0.3}
              />
              <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: "currentColor", fillOpacity: 0.06 }} />
              <Bar dataKey="value" name="tracks" radius={[0, 4, 4, 0]}>
                {stats.top_artists.map((_, i) => (
                  <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>

        {/* Format mix */}
        <ChartCard title="By format">
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie
                data={stats.by_format}
                dataKey="value"
                nameKey="key"
                cx="50%"
                cy="50%"
                innerRadius={55}
                outerRadius={95}
                paddingAngle={2}
                label={(e: { key?: string }) => e.key ?? ""}
              >
                {stats.by_format.map((_, i) => (
                  <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
                ))}
              </Pie>
              <Tooltip contentStyle={TOOLTIP_STYLE} />
            </PieChart>
          </ResponsiveContainer>
        </ChartCard>
      </div>

      {stats.genres.length > 0 && (
        <ChartCard title="Top genres">
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={stats.genres} margin={{ top: 8, left: -18 }}>
              <CartesianGrid stroke="currentColor" strokeOpacity={0.12} vertical={false} />
              <XAxis dataKey="key" tick={AXIS} stroke="currentColor" strokeOpacity={0.3} interval={0} angle={-20} textAnchor="end" height={60} />
              <YAxis allowDecimals={false} tick={AXIS} stroke="currentColor" strokeOpacity={0.3} />
              <Tooltip contentStyle={TOOLTIP_STYLE} cursor={{ fill: "currentColor", fillOpacity: 0.06 }} />
              <Bar dataKey="value" name="tracks" radius={[4, 4, 0, 0]}>
                {stats.genres.map((_, i) => (
                  <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </ChartCard>
      )}
    </div>
  );
}
