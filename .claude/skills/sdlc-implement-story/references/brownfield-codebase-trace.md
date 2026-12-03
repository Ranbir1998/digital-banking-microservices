# sdlc-implement-story — reference: Brownfield codebase trace (Layer 2)

> Part of the `sdlc-implement-story` skill. Mandatory before coding any story when
> `agent.md §12.10 brownfield_mode: true`. The codebase map (`docs/codebase-map.md`, Layer 1 — the
> `sdlc-assess-brownfield` skill) gives the lay of the land; this step grounds the *specific* story.

## The trace — before writing code

1. **Read `docs/codebase-map.md`** for the lay of the land. It must exist; missing → stop and say so
   (it is a Phase 0B deliverable — Cody + Aldo build it, Lex assembles it).
2. **Trace the specific feature:** from the requirement and the spec, find the actual code it will
   touch — entry points, related modules / classes, data models / tables, endpoints, dependencies, the
   closest existing implementation, and the tests covering them.
3. **Write it into the spec** so it is persisted and reviewable, not trapped in this session:
   - **Lite spec** (`specs/US-####-lite.md`): fill `known_technical_context` — file paths, entities,
     endpoints, dependencies, tests, the closest exemplar, "approach confirmed with". It is required: an
     empty `known_technical_context` on an `active` item is a **block**, not `info`.
   - **Full spec** (`specs/US-####.md`): there is no `known_technical_context` section. Check instead
     that its Phase 02 fields name the real code — `data_model` the real tables / entities,
     `api_contract` the real endpoints, `dependencies` the real services and libraries — and that
     `docs/codebase-map.md` covers the area. Record the trace (paths, exemplar, confirmed approach) in
     the PR description; where it contradicts a Phase 02 field, fix the spec with the Spec Sync Rule
     (a contract or security change → the Tech Lead re-approves first).
4. **Confirm before coding.** Show the developer a short summary: *"Here's how this fits the existing
   system, and here's my implementation approach — anything off?"* Proceed only after they confirm or
   correct. Capture any correction back into the spec (`known_technical_context`, or the PR notes on a
   full spec).
5. **The trace finds nothing or is ambiguous** (an undocumented legacy area): **stop and escalate** —
   ask the developer for pointers, or ask Aldo for a retroactive ADR / a `codebase-map.md` update. Never
   guess.

## Brownfield expectations while coding

- Anti-patterns found in pre-existing code are deferred work (`docs/deferred-work.md`), not a block —
  unless they are security issues.
- The `agent.md §12` pre-fill may still be a draft; use it.
- A change that alters the architecture updates the relevant section of `docs/codebase-map.md` in the
  same PR (like an ADR or OpenAPI change).
