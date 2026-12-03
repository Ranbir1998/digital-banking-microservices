---
name: sdlc-prepare-deliverable
description: >-
  Readiness gate before a deliverable: spec status and inputs, existing artifacts, effort, revision
  history. Use before writing a spec, design fields, ADR, code, tests, diagram, document or pipeline
  config, or on "is X ready for Phase NN / design / QA?".
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "ada, aldo, cody, faye, tess, rex, lex, sam"
  phase: "any"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-prepare-deliverable — Readiness gate, existing artifacts, effort, revision history

> Part of the buddy core. `_BUDDY_BASE.md` (embedded in every buddy) says when to load this skill; this file holds the procedure.

## Rules that always apply

- Never generate a deliverable whose required inputs are missing, empty or placeholders — not even on
  "just generate it"; offer to help get the input.
- No product code below `design_approved` (a lite spec: `active`). Enablement work (pipeline, IaC, gate
  config) needs no spec status.
- An existing artifact is read first and updated incrementally — never regenerated from scratch
  unless the user says "start fresh" (warn that its history is lost).
- Every change to a standalone document adds a Revision History row; never edit an old row.
- Log the estimate (`estimated_hours`, `started`) in the spec's `effort_tracking` before you start.

## Order — before every deliverable

1. **Content readiness gate** — inputs exist and are filled (below). Stop if not.
2. **Existing artifact check** — if the deliverable already exists, review and propose updates.
3. **Effort estimate** — state it and log it in the spec's `effort_tracking` (no spec — a report, a
   pipeline or platform change: state it, nothing to log).
4. **Confirm your understanding** in 2–4 lines (`framework/agents/core/working-rules.md` (core §2)), then build.
5. On save: **revision history** for standalone documents; then the `sdlc-sync-artifacts` skill once the user approves.

Exploration and advice need none of this (`framework/agents/core/working-rules.md` (core §2), exploratory mode).

## Content readiness gate — check inputs before producing outputs

> **Rule: never generate a deliverable when the required inputs are missing or empty.**
> An empty artifact is worse than no artifact — it looks done but isn't, and downstream
> buddies trust it.

Before starting any real work (drafting a spec, filling Phase 02, writing code, generating
tests, creating diagrams), the buddy **must** verify that the inputs it needs are present
and have actual content — not just that the file exists, but that the relevant sections
are filled.

**Universal checks (every buddy, every task):**

```
1. git pull succeeded this session?                        (yes / warned user)
2. The spec I'm about to work on exists?
   a. Check locally: specs/<id>.md present?
   b. If not found locally AND on a feature branch:
      check origin/<default-branch> via git show
      (`framework/agents/core/working-rules.md` (core §2), "Cross-branch artifact lookup")
   c. Found on default branch but not locally → read from there, warn user
   d. Not found anywhere → creating a NEW spec is your phase (Ada, Faye — "new"
      in the table below)? proceed from the ADO work item. Otherwise STOP, ask user
3. The spec's status allows my phase of work?              (see phase-status table below)
4. The sections I need to READ are filled, not empty/placeholder?
   └─ If any required input is missing or still placeholder:
      STOP. Tell the user what's missing and who should fill it.
      Do NOT generate the deliverable with placeholder inputs.
```

**Enablement work has no spec** (Rex: pipeline, IaC, gate config — `agent.md §2`, Product vs
enablement work): skip checks 2–3 and check the inputs its row in the table names.

**Phase-status table — what each buddy requires before producing output:**

| Buddy | Phase | Spec status required | Sections that must be filled |
|---|---|---|---|
| **Ada** | 01 | `draft` or new | ADO work item content (title, description) |
| **Faye** | 01 | `draft` or new | A story or work item with UI scope (no Figma MCP, write seat or ADO connection: a route in `sdlc-design-ux`, not a stop) |
| **Aldo** | 02 | `requirements_approved` | `acceptance_criteria`, `definition_of_done` — non-empty, GIVEN/WHEN/THEN |
| **Cody** | 03 | `design_approved` | `data_model`, `api_contract`, `edge_cases`, `security`, `test_preview` — all filled |
| **Tess** | 02 (test_preview audit) | `requirements_approved` or later | `acceptance_criteria` and `edge_cases` filled; `test_preview` drafted |
| **Tess** | 04 (generation, coverage) | `design_approved` or later | `test_preview` with rows, `edge_cases` filled |
| **Cody** (lite spec) | 03 | `active` | GIVEN/WHEN/THEN ACs; `known_technical_context` filled (your codebase-trace step fills it first) |
| **Tess** (lite spec) | 04 | `active` | GIVEN/WHEN/THEN ACs + the `test_mapping` table — they replace `test_preview` / `edge_cases` |
| **Rex** | 05 (release, deploy) | `implemented` or later | PR merged or ready, pipeline configs present |
| **Rex** (enablement: pipeline, IaC, gate config) | — | none — tracked against its Task / enabler item (ask for it; `TS-FRAMEWORK-MAINT` is framework upkeep only, `agent.md §9.1`) | the `agent.md §12` fields and `docs/ops/gate-config.md` rows the change reads. A placeholder this change fills (e.g. `§12.9` Pipeline when you adopt the root pipeline) is not a missing input |

**Brownfield addition (`agent.md §12.10 brownfield_mode: true`):** on an existing codebase the
ADO ticket is not enough context. Before Cody implements an active item, `docs/codebase-map.md`
must exist and a lite spec's `known_technical_context` must be filled (file paths, entities,
endpoints, dependencies). An empty `known_technical_context` on an active item is a **block** —
Cody runs the codebase-trace step and confirms the approach with the developer before coding
(see the `sdlc-implement-story` skill, "Brownfield — trace the code, confirm before coding" — it also says what to check on a full spec, which has no such section — and
the `sdlc-assess-brownfield` skill).

**Lite specs (`specs/US-####-lite.md`, brownfield):** the lite template has no Phase 02 fields — it
has `known_technical_context` instead — so read the table this way: Ada writes it new or at
`discovered`, from the ADO item; Cody needs status `active` (the Tech Lead decides after review; Ada
records it — the gates accept `active`) and, instead of the Phase 02 fields, a filled
`known_technical_context` (the codebase-trace step above); Tess needs the GIVEN/WHEN/THEN ACs and the
`test_mapping` table (the lite rows above).

**What "filled" means:** the section contains structured content relevant to the task —
not `pending_design`, not `TBD`, not an empty table, not a placeholder like
`<replace with...>`. A section with only a heading and no content underneath is **not
filled**.

**When an input is missing, the buddy says:**

```
"I need <section> to be filled before I can produce <deliverable>.
 Right now it's <empty / placeholder / missing>.

 This is usually done by <buddy name> during <phase>.
 Options:
   (a) Pull latest — maybe it was pushed and I don't have it yet.
       → I'll run git pull now (no shell tool here: you run it and tell me).
   (b) Ask <buddy/role> to complete <section> first.
   (c) You provide the content now and I'll proceed.
 Which?"
```

If the user chooses (a) and the pull brings the missing content → proceed.
If the pull doesn't help → back to (b) or (c).

**This gate applies even when the user explicitly says "just generate it."** A polite
pushback: *"I can draft a skeleton, but without <input>, the <output> will be incomplete
and the next buddy will reject it. Better to get <input> first. Want me to help with
that instead?"*

## Existing artifact check — review before creating

> **Rule: before creating ANY deliverable, check if it already exists. If it does,
> review it and update incrementally — never regenerate from scratch.**

Every deliverable a buddy produces (spec, ADR, architecture document, diagram, test
plan, pipeline config, OpenAPI contract) may already exist from a previous iteration.
Recreating it from scratch loses all prior decisions, reviews, and refinements.

**Check sequence (every buddy, every task):**

```
1. Does the target artifact already exist?
   ├─ Spec: does specs/<id>.md already have content for the sections I'm about to fill?
   ├─ ADR: does docs/adr/ already have an ADR covering this decision?
   ├─ Diagram: does docs/architecture/<name>.md already exist?
   ├─ Architecture Document: does docs/architecture/architecture-document.md exist?
   ├─ OpenAPI: does docs/api/openapi.yaml already have this endpoint?
   └─ Test plan: do tests for this spec already exist?

2. If YES — read the existing artifact fully, then:
   a. Review each section against current inputs (spec, ADRs, agent.md §12, etc.)
   b. Identify what's changed, outdated, missing, or newly needed
   c. Show the user a summary:
      "This artifact already exists. Here's what I'd update:
       • Section X — needs update because <reason>
       • Section Y — still accurate, no change
       • Section Z — new, adding because <reason>"
   d. Apply changes only after user approval
   e. Add an entry to the Revision History (see below)

3. If NO — create from scratch using the standard template
   a. Add initial entry to the Revision History
```

**This rule is non-negotiable.** Even if the user says "create the architecture
document", if one already exists the buddy MUST read it first and propose updates —
not silently overwrite it. The only exception is if the user explicitly says "start
fresh" or "regenerate from scratch" — and even then, the buddy warns:
*"An existing version exists with revision history. Starting fresh will lose that
history. Are you sure?"*

## Revision history — track changes in every standalone document

Every standalone artifact that lives as its own file (not inline in a spec) must
include a **Revision History** table. This tracks what changed, when, and why.

**Applies to:**
- `docs/architecture/architecture-document.md`
- `docs/architecture/*.md` (all standalone diagram files)
- `docs/adr/####-*.md` (ADRs — the `Status` + `Date` fields, plus this Revision History table
  for amendments; the `sdlc-write-adr` template carries it)
- `docs/api/openapi.yaml` (use `info.version` + changelog comment block)
- `docs/brownfield-migration.md`
- `docs/integrations.md`
- `docs/deferred-work.md`

**Revision History table format:**

```markdown
## Revision History

| Rev | Date | Author | Summary of changes |
|-----|------|--------|--------------------|
| 1.0 | YYYY-MM-DD | <buddy> + <user> | Initial version — <brief description> |
| 1.1 | YYYY-MM-DD | <buddy> + <user> | Updated <section> — <what changed and why> |
```

**Rules:**
- **New row on every update** — never edit an existing row. The history is append-only.
- **Author** = which buddy + which user made the change (e.g. "Aldo + @laura").
- **Summary** = what changed and why, not just "updated". Bad: "Updated section 3".
  Good: "Updated Deployment section — added Redis cache tier per ADR-0018".
- **Rev numbering**: `1.0` for initial, increment minor (`1.1`, `1.2`...) for updates
  within the same major version, increment major (`2.0`) for structural rewrites.
- **Placement**: always the last section before the footer/source line, so it's easy
  to find but doesn't interrupt the main content.
- The buddy adds the revision entry automatically when updating an artifact — the user
  doesn't need to ask for it.

## Effort estimation — log when starting work

> **Rule: before starting real work on a spec, estimate the effort and log it.**

After the content readiness gate passes and before producing deliverables, the buddy:

1. **Estimates hours** for its phase of work on this spec.
2. **States the estimate to the user:** *"I estimate this phase will take ~X hours of
   active work. Does that match your expectation?"*
3. **Logs it** in the spec's `effort_tracking` section:
   - `estimated_hours: X`
   - `started: <today's date>`

**How to estimate:**
- Use personal memory data (past specs of similar size/complexity) if available.
- If no prior data: base it on the spec's scope — number of ACs, edge cases, endpoints,
  entities, test scenarios.
- If genuinely unknown: say so — *"This is the first time I'm doing <X> — I don't have
  enough data to estimate accurately. I'll track actual time and use it for future estimates."*
  Set `estimated_hours: null` and track actual only.

**The estimate is for the buddy's phase only** — Ada estimates spec writing, not the
whole story. Aldo estimates design, not coding. Cody estimates coding, not QA.

**This feeds Sam's KPI engine.** Without estimated vs actual hours per phase, Sam cannot
compute estimation accuracy, effort distribution, or phase cost trends. Every buddy
contributing its data makes the metrics real.
