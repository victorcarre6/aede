# UI / UX & architecture guidelines

Conventions distilled into this template. Follow them so projects stay
consistent, minimal, and maintainable. They're deliberately opinionated — when
in doubt, match what's already here.

---

## 1. Principles

- **Minimal & modern.** Flat surfaces, generous spacing, few borders, no
  decoration that doesn't carry meaning. Prefer one clear view over toggles.
- **Two layers, cleanly split.** Pure logic in `src/lib/` (no React); everything
  in `src/components/` is presentational. If a function doesn't render, it lives
  in `lib/`.
- **Semantic tokens, never raw colors.** Style with `bg-background`,
  `text-muted-foreground`, `border-border`, `text-brand`… never `bg-white` /
  `text-gray-500` / hex. This is what makes light/dark and retheming free.
- **Robust by default.** Parsers tolerate any input and never throw; the UI
  degrades to empty states and error boundaries instead of blank screens.

---

## 2. Design tokens & theming

All color lives in `src/theme.css` as oklch components, switched by
`prefers-color-scheme`, and exposed to Tailwind in `tailwind.config.ts` as
`oklch(var(--token) / <alpha-value>)`.

| Token | Use |
|-------|-----|
| `background` / `foreground` | page base + primary text |
| `muted` / `muted-foreground` | subtle surfaces + secondary text |
| `secondary` / `secondary-foreground` | chips, inactive controls |
| `accent` | hover surface |
| `border` | all borders/dividers |
| `brand` / `brand-foreground` | primary accent (buttons, labels, links) |
| `success` / `error` / `warning` | status only |

- **Retheme the whole app by editing `theme.css` only.** Don't add hex values in
  components.
- **Status backgrounds use alpha, not extra tokens**: `bg-success/15
  text-success`, `bg-brand/12 text-brand`. Works in both light and dark.
- `darkMode: "media"` — the app follows the OS. (Switch to a `.dark` class
  strategy only if a manual toggle is required.)

---

## 3. Layout

- **Container**: center content, `max-w-5xl` (or `max-w-7xl` for dense/tabular
  apps), `px-6 py-6`.
- **App bar**: `sticky top-0 z-20`, `bg-background/80 backdrop-blur`,
  `border-b border-border`, fixed height (`h-14`). Brand mark (rounded `bg-brand`
  square) + title on the left, primary action on the right.
- **Cards** are the unit of grouping: `rounded-xl border border-border
  bg-background shadow-sm`, padding `p-5`. Use the `Card` primitive; never nest a
  card directly inside a card.
- **Spacing**: `gap-3`/`gap-4` between items, `space-y-4`/`space-y-6` between
  sections. Let whitespace do the separating rather than borders.

---

## 4. Primitives (`components/ui.tsx`)

Compose screens from these; reach for a new abstraction only when a pattern
repeats 3×.

| Primitive | When |
|-----------|------|
| `Button` | actions — `primary` (brand), `secondary`, `ghost`; `iconStart` for a leading icon |
| `Card` | any grouped surface |
| `SectionTitle` / `Label` | section heading / tiny uppercase caption |
| `Pill` | short status/label chips — tones `neutral · brand · success · error · warning` |
| `Field` | **key/value row with a brand pill label** + right-aligned mono value (the default for metadata/attribute lists) |
| `KV` | lighter key/value row (no pill) for dense info blocks |
| `Empty` | placeholder / "no data" states (dashed, muted) |
| `Expander` | progressive disclosure (native `<details>`, animated chevron) |
| `Code` | monospace block for JSON/logs |

Icons: **lucide-react**, sized with `size-4` (inline) / `size-7` (brand mark).

---

## 5. Recurring patterns

- **Field lists** (metadata, attributes, scores): a column of `Field` rows —
  brand pill label left, value right. Consistent and scannable.
- **Status by threshold**: colour a card's left accent or a pill green/red from a
  computed pass/fail (keep the threshold in data/config, not hard-coded in the
  component). Left accent: `relative before:absolute before:inset-y-0
  before:left-0 before:w-1.5 before:bg-success` (or `bg-error`).
- **Prose → `Markdown`**, never a raw string with `whitespace-pre-wrap`, whenever
  the content may contain markdown (answers, descriptions, notes).
- **Structured data → `Code`** (or a JSON viewer). Don't markdown-render JSON.
- **Empty state**: every list/panel renders `Empty` when there's nothing, with a
  one-line hint — never a blank area.
- **Tabs**: `Tabs` is controlled and renders only the bar; you render the active
  panel and wrap it in `ErrorBoundary` (`key={tab}` to reset on switch).

---

## 6. Robustness & security

- **Parsers never throw.** Accept `unknown`, coerce to objects, filter bad
  elements, default missing fields (`?.`, `??`). See `lib/README.md`.
- **No `dangerouslySetInnerHTML`.** React escapes text by default — keep it that
  way. `Markdown` uses react-markdown **without** `rehype-raw`, so embedded HTML
  in content is inert. Vet any JSON/markdown viewer for HTML injection before
  adding it.
- **Reset stateful views on data change** with `key={...}` (e.g. a detail panel
  keyed by the selected id) so stale selections don't leak across datasets.

---

## 7. TypeScript & lint

- Strict TS (`noUnusedLocals`, `noUnusedParameters`, `verbatimModuleSyntax`).
  Type props explicitly; avoid `any` — prefer `unknown` + narrowing.
- `oxlint` must pass clean (`npm run lint`).
- Imports: external → internal, types with `import type`. Keep components small
  and single-purpose; split when a function grows past a screenful.

---

## 8. Deployment

- **Static SPA** built to `dist/` and served by nginx — no backend unless you add
  one. `nginx.conf` does SPA fallback (`try_files … /index.html`), gzip, and
  long-cache on fingerprinted `/assets/`.
- **Multi-stage Docker** (`node:22-alpine` build → `nginx:1.27-alpine` serve),
  `restart: unless-stopped`, healthcheck. Set the host port per project in
  `docker-compose.yml`.
- **Assets are baked at build time.** Files in `public/` (e.g. `favicon.svg`) and
  anything under `src/` only reach a deployed container after a **rebuild** —
  `rsync` the whole repo (not just changed files), then `docker compose up -d
  --build`. Files used by components go in `src/assets/` (bundled/hashed);
  `public/` is only for served-as-is files (favicon, robots.txt).
