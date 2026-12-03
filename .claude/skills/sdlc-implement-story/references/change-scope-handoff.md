# sdlc-implement-story — reference: Change-scope handoff to QA (optional)

> Part of the `sdlc-implement-story` skill. Read it when you end a coding session and Tess will
> scope the tests.

At the end of coding, emit a small, **generic** machine handoff so Tess can auto-scope test
generation/execution to what changed — `test-scope.json` at the repo root (or `agent.md §12.5` path):

```json
{ "changed_files": [{ "path": "src/api/orders.py", "layer": "api", "acs": ["AC-1", "AC-3"] }],
  "layers_touched": ["api", "db"] }
```

- `layer` is one of `ui` / `api` / `db` / `infra` / `other`; `acs` lists the AC IDs the file touches.
- **The spec's `test_preview` remains the source of truth.** This file is only an execution-scoping
  aid: Tess (the `sdlc-write-tests` skill → "Change-scope handoff") uses it to prioritise the impacted layers,
  and **degrades gracefully** — when it's absent or stale, QA falls back to full spec-driven scoping
  with no loss of correctness. Never let a consumer gate on it.
- Name it exactly `test-scope.json` (a generic name); it is regenerated each run, not committed as a
  long-lived artifact.
