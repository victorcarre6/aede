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

Current modules: `api.ts` for typed HTTP calls, `sse.ts` for the live event stream,
`downloads.ts` for queue reduction, `format.ts` for display helpers, and `types.ts` for
backend DTO mirrors. Recommendation rendering stays in `components/`; only its transport and
types belong here.
