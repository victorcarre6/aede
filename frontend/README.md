# react template

An opinionated, **domain-agnostic** React starter — the reusable UI/UX and
tooling distilled from real projects. Batteries: a semantic design-token theme
(oklch, auto light/dark), a small set of presentational primitives, a controlled
tabs shell, safe markdown, an error boundary, and a multi-stage Docker → nginx
deploy.

See **[GUIDELINES.md](./GUIDELINES.md)** for the conventions to follow.

## Use it for a new project

```bash
cp -r /Users/victorcarre/code/templates/react my-app && cd my-app
rm -rf .git node_modules dist
npm install
npm run dev        # http://localhost:5173
```

Then: set the app name in `package.json` / `index.html`, drop your logic into
`src/lib/`, and build your screens from `src/components/ui.tsx` + `Tabs`.

## Scripts

```bash
npm run dev        # Vite dev server
npm run build      # tsc -b && vite build → dist/
npm run preview    # serve the built bundle
npm run lint       # oxlint
```

## Deploy (container)

```bash
docker compose up -d --build     # → http://localhost:8080
```

Multi-stage build (`node:22-alpine` → `nginx:1.27-alpine`) serving static files.
Change the host port in `docker-compose.yml` per project. On an always-on host
(e.g. Atlas): `rsync` the repo, then `docker compose up -d --build`; the service
uses `restart: unless-stopped`.

## Stack

React 19 · TypeScript · Vite · Tailwind CSS 3 · Radix Tabs · lucide-react ·
react-markdown. See GUIDELINES for the why.

## Structure

```
src/
├── theme.css            design tokens (oklch, light/dark) — retheme here
├── index.css            tailwind entry + markdown (.md) styles
├── components/
│   ├── ui.tsx           primitives: Button, Card, Pill, Field, KV, Label,
│   │                    SectionTitle, Empty, Expander, Code
│   ├── Tabs.tsx         controlled pill/underline tab bar
│   ├── Markdown.tsx     safe markdown renderer
│   └── ErrorBoundary.tsx
├── lib/                 pure logic / data layer (no React) — see lib/README.md
├── App.tsx              demo shell (header + tabs + kitchen-sink)
└── main.tsx
```
