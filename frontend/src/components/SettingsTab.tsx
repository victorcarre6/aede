/** Settings tab: edit the exposed spotdl options + read-only engine status. */

import { Check, Save } from "lucide-react";
import { useEffect, useState } from "react";
import type { ReactNode } from "react";

import { api } from "../lib/api";
import type { Health, Options, Settings } from "../lib/types";
import { ChipToggle, Select, Switch } from "./controls";
import { Button, Card, Field, Pill, SectionTitle, Spinner } from "./ui";

function Row({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: ReactNode;
}) {
  return (
    <div className="flex items-center justify-between gap-4 py-2.5">
      <div className="min-w-0">
        <div className="text-sm font-medium text-foreground">{label}</div>
        {hint && <div className="text-xs text-muted-foreground">{hint}</div>}
      </div>
      <div className="shrink-0">{children}</div>
    </div>
  );
}

const opts = (values: string[]) => values.map((v) => ({ value: v }));

export function SettingsTab({
  health,
  onAfterSave,
}: {
  health: Health | null;
  onAfterSave: () => void;
}) {
  const [form, setForm] = useState<Settings | null>(null);
  const [options, setOptions] = useState<Options | null>(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.getSettings(), api.options()])
      .then(([s, o]) => {
        setForm(s);
        setOptions(o);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load"));
  }, []);

  if (!form || !options) {
    return (
      <div className="flex items-center gap-2 text-sm text-muted-foreground">
        <Spinner /> Loading settings…
      </div>
    );
  }

  const patch = (p: Partial<Settings>) => setForm({ ...form, ...p });

  const save = async () => {
    setSaving(true);
    setError(null);
    try {
      const next = await api.putSettings(form);
      setForm(next);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
      onAfterSave();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to save");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <div className="space-y-4 lg:col-span-2">
        <Card className="p-5">
          <SectionTitle>Audio</SectionTitle>
          <div className="divide-y divide-border/60">
            <Row label="Format" hint="Container / codec for the output file">
              <Select
                value={form.format}
                onValueChange={(v) => patch({ format: v })}
                options={opts(options.format)}
              />
            </Row>
            <Row label="Bitrate" hint="'auto' follows the source, 'disable' copies it">
              <Select
                value={form.bitrate}
                onValueChange={(v) => patch({ bitrate: v })}
                options={opts(options.bitrate)}
              />
            </Row>
            <Row label="Concurrent downloads" hint={`${form.threads} thread(s)`}>
              <input
                type="number"
                min={1}
                max={16}
                value={form.threads}
                onChange={(e) =>
                  patch({
                    threads: Math.max(1, Math.min(16, Number(e.target.value) || 1)),
                  })
                }
                className="h-9 w-20 rounded-md border border-border bg-background px-3 text-sm text-foreground outline-none focus:border-brand"
              />
            </Row>
          </div>
        </Card>

        <Card className="p-5">
          <SectionTitle>Files</SectionTitle>
          <div className="divide-y divide-border/60">
            <Row
              label="Output template"
              hint="Relative to the music directory. spotdl tokens, must end in {output-ext}"
            >
              <input
                value={form.output_template}
                onChange={(e) => patch({ output_template: e.target.value })}
                spellCheck={false}
                className="h-9 w-72 rounded-md border border-border bg-background px-3 font-mono text-xs text-foreground outline-none focus:border-brand"
              />
            </Row>
            <Row label="On existing file">
              <Select
                value={form.overwrite}
                onValueChange={(v) => patch({ overwrite: v })}
                options={opts(options.overwrite)}
              />
            </Row>
            <Row label="Skip explicit tracks">
              <Switch
                checked={form.skip_explicit}
                onCheckedChange={(v) => patch({ skip_explicit: v })}
              />
            </Row>
          </div>
        </Card>

        <Card className="p-5">
          <SectionTitle>Providers & extras</SectionTitle>
          <div className="space-y-4">
            <div>
              <div className="mb-2 text-sm font-medium text-foreground">
                Audio providers
              </div>
              <ChipToggle
                options={options.audio_providers}
                value={form.audio_providers}
                onChange={(v) => patch({ audio_providers: v })}
              />
            </div>
            <div>
              <div className="mb-2 text-sm font-medium text-foreground">
                Lyrics providers
              </div>
              <ChipToggle
                options={options.lyrics_providers}
                value={form.lyrics_providers}
                onChange={(v) => patch({ lyrics_providers: v })}
              />
            </div>
            <div className="divide-y divide-border/60">
              <Row label="SponsorBlock" hint="Strip non-music segments from YouTube">
                <Switch
                  checked={form.sponsor_block}
                  onCheckedChange={(v) => patch({ sponsor_block: v })}
                />
              </Row>
              <Row label="Generate .lrc" hint="Write synced lyrics next to the audio">
                <Switch
                  checked={form.generate_lrc}
                  onCheckedChange={(v) => patch({ generate_lrc: v })}
                />
              </Row>
            </div>
          </div>
        </Card>

        <div className="flex items-center gap-3">
          <Button
            onClick={save}
            disabled={saving}
            iconStart={saving ? <Spinner /> : <Save className="size-4" />}
          >
            Save settings
          </Button>
          {saved && (
            <span className="inline-flex items-center gap-1 text-sm text-success">
              <Check className="size-4" /> Saved
            </span>
          )}
          {error && <span className="text-sm text-error">{error}</span>}
        </div>
      </div>

      {/* Engine status (read-only) */}
      <Card className="h-fit p-5">
        <SectionTitle>Engine status</SectionTitle>
        <div className="flex flex-col gap-3">
          <Field label="spotdl" value={health?.spotdl_version ?? "—"} />
          <div className="flex items-center justify-between">
            <Pill tone="brand">ffmpeg</Pill>
            <Pill tone={health?.ffmpeg ? "success" : "error"}>
              {health?.ffmpeg ? "available" : "missing"}
            </Pill>
          </div>
          <div className="flex items-center justify-between">
            <Pill tone="brand">spotify</Pill>
            <Pill tone={health?.spotify_ready ? "success" : "error"}>
              {health?.spotify_ready ? "ready" : "down"}
            </Pill>
          </div>
          <div className="flex items-center justify-between">
            <Pill tone="brand">downloads</Pill>
            <Pill tone={health?.downloader_ready ? "success" : "error"}>
              {health?.downloader_ready ? "enabled" : "disabled"}
            </Pill>
          </div>
          <div className="flex items-center justify-between">
            <Pill tone="brand">cookies</Pill>
            <Pill tone={health?.cookies_present ? "success" : "neutral"}>
              {health?.cookies_present ? "loaded" : "none"}
            </Pill>
          </div>
          <div className="mt-1 border-t border-border/60 pt-2">
            <div className="text-[11px] uppercase tracking-wider text-secondary-foreground">
              Music directory
            </div>
            <div className="mt-1 break-all font-mono text-xs text-muted-foreground">
              {health?.download_dir ?? "—"}
            </div>
          </div>
          {health?.reason && (
            <div className="rounded-md border border-warning bg-warning/10 px-3 py-2 text-xs text-warning">
              {health.reason}
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}
