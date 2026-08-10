# tests

## Backend (`tests/backend/`)

Unit tests for the spotdl-free modules — they run **without** spotdl or ffmpeg installed.
`conftest.py` puts `backend/` on the path and points the app at a throwaway temp data dir.

```bash
pip install pytest
pytest tests/backend -q
```

- `test_config.py` — settings validation/clamping, save/load round-trip, forced
  downloader flags (`simple_tui`, `load_config`, output path).
- `test_store.py` — SQLite record/upsert/list/search/sort + stats + genre tally.
- `test_media.py` — path-safety (traversal/escape/missing), Range parsing, chunked reads.
- `test_recommendations.py` — normalization, fallback behavior, and caching for
  YouTube Music recommendations without importing spotDL.

## Frontend

The `src/lib/` layer is pure and unit-testable (e.g. `downloads.ts` queue reducer,
`format.ts`). The house template ships oxlint only; a `vitest` setup is on the backlog
(`docs/ROADMAP.md`). For now the frontend is validated by strict `tsc -b` + `vite build`:

```bash
cd frontend && npm run lint && npm run build
```

## Live / integration

A real end-to-end download requires ffmpeg and network access. Validate the complete
resolve, download, persistence, library, and recommendation flow on the deployment host.
