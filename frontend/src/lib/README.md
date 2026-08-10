# `lib/` — data / logic layer

Put **pure, framework-agnostic logic here**: parsing, transforms, API clients,
domain queries. No React, no JSX, no Tailwind.

Keep components (`src/components`) presentational and push all data-shaping into
`lib/` so it stays testable in isolation and swappable. Rule of thumb: if a
function doesn't render anything, it belongs here.

Example:

```ts
// lib/parse.ts
export interface Item { id: string; label: string }

/** Tolerate any input shape without throwing. */
export function parseItems(data: unknown): Item[] {
  if (!Array.isArray(data)) return [];
  return data
    .filter((x): x is Record<string, unknown> => !!x && typeof x === "object")
    .map((x) => ({ id: String(x.id ?? ""), label: String(x.label ?? "") }));
}
```
