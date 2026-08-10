/** Radix-backed form controls, skinned with semantic tokens. Presentational only. */

import * as RadixSelect from "@radix-ui/react-select";
import * as RadixSlider from "@radix-ui/react-slider";
import * as RadixSwitch from "@radix-ui/react-switch";
import cn from "classnames";
import { Check, ChevronDown } from "lucide-react";

export const Switch = ({
  checked,
  onCheckedChange,
}: {
  checked: boolean;
  onCheckedChange: (value: boolean) => void;
}) => (
  <RadixSwitch.Root
    checked={checked}
    onCheckedChange={onCheckedChange}
    className={cn(
      "relative h-6 w-11 shrink-0 rounded-full border border-border transition-colors",
      checked ? "bg-brand" : "bg-secondary",
    )}
  >
    <RadixSwitch.Thumb className="block size-5 translate-x-0.5 rounded-full bg-background shadow transition-transform data-[state=checked]:translate-x-[22px]" />
  </RadixSwitch.Root>
);

export interface SelectOption {
  value: string;
  label?: string;
}

export const Select = ({
  value,
  onValueChange,
  options,
}: {
  value: string;
  onValueChange: (value: string) => void;
  options: SelectOption[];
}) => (
  <RadixSelect.Root value={value} onValueChange={onValueChange}>
    <RadixSelect.Trigger
      aria-label="Select"
      className="inline-flex h-9 min-w-[8rem] items-center justify-between gap-2 rounded-md border border-border bg-background px-3 text-sm text-foreground hover:bg-accent"
    >
      <RadixSelect.Value />
      <RadixSelect.Icon>
        <ChevronDown className="size-4 opacity-60" />
      </RadixSelect.Icon>
    </RadixSelect.Trigger>
    <RadixSelect.Portal>
      <RadixSelect.Content
        position="popper"
        sideOffset={4}
        className="z-50 overflow-hidden rounded-md border border-border bg-background shadow-lg"
      >
        <RadixSelect.Viewport className="p-1">
          {options.map((opt) => (
            <RadixSelect.Item
              key={opt.value}
              value={opt.value}
              className="relative flex cursor-pointer select-none items-center rounded px-6 py-1.5 text-sm text-foreground outline-none data-[highlighted]:bg-accent"
            >
              <RadixSelect.ItemIndicator className="absolute left-1">
                <Check className="size-3.5 text-brand" />
              </RadixSelect.ItemIndicator>
              <RadixSelect.ItemText>{opt.label ?? opt.value}</RadixSelect.ItemText>
            </RadixSelect.Item>
          ))}
        </RadixSelect.Viewport>
      </RadixSelect.Content>
    </RadixSelect.Portal>
  </RadixSelect.Root>
);

export const Slider = ({
  value,
  min,
  max,
  step = 1,
  onValueChange,
}: {
  value: number;
  min: number;
  max: number;
  step?: number;
  onValueChange: (value: number) => void;
}) => (
  <RadixSlider.Root
    className="relative flex h-5 w-44 touch-none select-none items-center"
    value={[value]}
    min={min}
    max={max}
    step={step}
    onValueChange={(v) => onValueChange(v[0])}
  >
    <RadixSlider.Track className="relative h-1.5 grow rounded-full bg-secondary">
      <RadixSlider.Range className="absolute h-full rounded-full bg-brand" />
    </RadixSlider.Track>
    <RadixSlider.Thumb
      aria-label="Value"
      className="block size-4 rounded-full border border-border bg-background shadow focus:outline-none focus:ring-2 focus:ring-brand/50"
    />
  </RadixSlider.Root>
);

/** Multi-select as a row of toggle chips. */
export const ChipToggle = ({
  options,
  value,
  onChange,
}: {
  options: string[];
  value: string[];
  onChange: (value: string[]) => void;
}) => (
  <div className="flex flex-wrap gap-2">
    {options.map((opt) => {
      const on = value.includes(opt);
      return (
        <button
          key={opt}
          type="button"
          onClick={() =>
            onChange(on ? value.filter((v) => v !== opt) : [...value, opt])
          }
          className={cn(
            "rounded-full border px-3 py-1 text-xs font-medium transition-colors",
            on
              ? "border-brand bg-brand/12 text-brand"
              : "border-border bg-secondary text-secondary-foreground hover:bg-accent",
          )}
        >
          {opt}
        </button>
      );
    })}
  </div>
);
