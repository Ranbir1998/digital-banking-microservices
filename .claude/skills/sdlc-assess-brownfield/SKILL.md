---
name: sdlc-assess-brownfield
description: >-
  Phase 00 brownfield assessment (Lex; specialists when he invokes their audit): codebase map, gap
  reports, lite specs, migration plan. Use when running or continuing it, for a lite spec or
  graduation, or in steady state.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "lex"
  phase: "00"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-assess-brownfield — Brownfield discovery and assessment

> Phase 00 workflow for adopting the SDLC framework on an existing project with code,
> ADO tickets, and artifacts already in place. **The Dev Lead runs it up front — before the
> rest of the team sets up.** Lex orchestrates every buddy's domain audit in the Dev Lead's
> AI tool and produces **draft** deliverables. The team reviews the drafts, then the Dev Lead
> marks them **official** — which is what unblocks team onboarding.

## Rules that always apply

- Every deliverable stays `draft` until the Dev Lead says "mark the assessment official"; Lex never self-approves.
- No ADO inventory (the ADO MCP doesn't answer) → stop: no finished assessment without it.
- Pre-fill goes into the files, marked draft: fill placeholders only, never overwrite the Dev Lead's text.
- A specialist audits only when Lex invokes it, in the Dev Lead's session.
- Only the current sprint's `spec-ready` stories get a lite spec during the assessment; it turns `active` only on the Tech Lead's explicit approval.
- Run the 15-item checklist at 0C and again at 0D; close every ❌ before handing over, or record it as open.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   the assessment's drafts (inputs, the existing assessment files, the effort estimate, a 2–4 line
   confirmation). Continuing one: resume at its phase in "Discovery phases".
   **NEXT:** step 2 (a lite spec, graduation or steady state only: "Lite specs — which stories get one,
   and when", "Graduation path", "Relationship to normal framework operations"; then step 6).
2. **Kick-off (0A).** Phase 0A of "Discovery phases": the ADO inventory first, then the scope; read
   `references/scan-depth.md` now and record the depth; the plan from `assets/migration-plan.md`.
   **NEXT:** step 3.
3. **Knowledge for the audits.** Each audit loads its own first, then reads only the topics it checks:
   Cody and Tess `sdlc-stack-<stack>` per stack the code uses (`agent.md §12.2`; unset: infer it, the
   core's "Mandatory triggers", stack row); Aldo `sdlc-architecture-patterns` (its pillars); Rex `sdlc-devops-guide`.
   **NEXT:** step 4.
4. **Audits (0B).** Lex invokes each audit in turn: the buddy reads its section of
   `references/per-buddy-audits.md`, writes its pre-fill ("Pre-fill goes into the files — not into the
   plan") and its gap report (`assets/gap-report.md`); Cody + Aldo the map (`assets/codebase-map.md`).
   **NEXT:** step 5.
5. **Consolidate (0C).** Phase 0C; read `references/assessment-checklist.md` now and run it.
   **NEXT:** step 6.
6. **Hand over.** After the Dev Lead approves a phase's outputs: load `sdlc-sync-artifacts` and follow it
   ("Artifact sync after discovery"; sub-agent: return the file path and the open questions instead).
   A lite spec's status is to change: load `sdlc-hand-off`. "Mark the assessment official": Phase 0D.
   **NEXT:** done — end with a next-step suggestion to the user.

## Goal

Get an existing (brownfield) project to framework-ready state with minimal disruption, and give
the whole team a shared, agreed picture of the codebase before they start. Discovery runs
**once, up front, driven by the Dev Lead**. The current sprint's ready stories get lite specs during
the assessment; other existing stories get theirs in the normal workflow; new items use the full
framework (see "Lite specs — which stories get one, and when").

## Who runs it, and when

**The Dev Lead runs the entire assessment as the step right after bootstrapping the project —
before anyone else sets up.** They don't do the audits by hand: they open the project in their
AI tool and Lex orchestrates the specialist buddies (Ada, Aldo, Cody, Tess, Rex; Sam for the
baseline). The outputs are produced as **drafts** for the team to review.

This is deliberately different from normal per-role work: the specialist buddies here are all
invoked in the **Dev Lead's** session (all buddies are available in one tool), so one person
produces the whole draft assessment. Team members do **not** run their own audits later — they
inherit the official result.

**How it's triggered:**

1. **Setup script (brownfield)** — `setup-project.py` sets `brownfield_mode: true` and
   `assessment_status: draft` in `agent.md §12.10`, then prints the exact prompt for the Dev
   Lead to paste into their AI tool to kick this off.
2. **Explicit command** — the Dev Lead pastes `Lex, run the brownfield assessment` at any time.

## Discovery phases

```
Phase 0A — Lex kick-off (Dev Lead, ~30 min)
  ├─ Scan ADO via MCP: inventory Epics, Features, Stories, Bugs — if the ADO MCP server doesn't
  │   answer, STOP and ask the user to make it work (see the checklist); no inventory, no finished
  │   assessment
  ├─ Classify: active (current sprint) / upcoming (next sprint) / backlog / done
  ├─ Decide scope: current sprint (lite specs now, for ready stories) / next sprint (readiness score
  │   now, lite spec in the normal workflow) / backlog / done
  ├─ Set scan depth (default DEEP in brownfield — see "Scan depth" below) + record it in §12.10
  │   (`discovery_scan_depth` and `codebase_map` as Current-value markers)
  ├─ Trigger Cody + Aldo to build the codebase map (Layer 1 — see below)
  └─ Output: ADO inventory + scope decision → docs/brownfield-migration.md (status: draft)

Phase 0B — Buddy audits, orchestrated by Lex in the Dev Lead's session
  ├─ Lex invokes each buddy's domain-specific audit in turn (see below)
  ├─ Cody + Aldo also produce docs/codebase-map.md (the durable code context)
  ├─ Tess also produces docs/test-relocation-plan.md (pyramid-layer disposition, before CI triage)
  ├─ Each buddy WRITES its pre-fill into agent.md §12 / product-context.md, marked draft
  │   (see "Pre-fill goes into the files" below) — not a to-do in the plan
  ├─ Each produces a gap report in the standard format
  └─ Sam produces the baseline (docs/metrics/baseline-report.md) — INCLUDING the productivity
     baseline (SP/FTE + POD size), the "before" the S5 Productivity Gain report measures against
     ↳ RUNNABLE: framework/pipelines/scripts/baseline-metrics.py executes the sdlc-capture-baseline skill's
       queries and emits the JSON + markdown table, so the "before" is reproducible, not a one-off
       manual read. Re-run it after adoption; the Δ% on SP/FTE is the S5 headline.

Phase 0C — Lex consolidation (~30 min)
  ├─ Merge all gap reports into the migration plan
  ├─ Prioritize: block items first, then fix, then suggest
  ├─ Set milestones: "Sprint N: all block items resolved"
  ├─ Check every pre-fill section is written; a missing one goes back to its buddy NOW
  │   (never a Dev Lead to-do); the plan points to the pre-filled sections for review
  ├─ Run the ASSESSMENT CHECKLIST (below) and show it; close every ❌ before handing over
  └─ Output: docs/brownfield-migration.md + docs/codebase-map.md + the pre-filled agent.md §12 /
     product-context.md sections, ALL marked draft

Phase 0D — Team alignment & officialization (Dev Lead + team)
  ├─ Dev Lead shares the DRAFT deliverables with the team
  ├─ Team reviews together: what goes in the backlog, what each role must do
  ├─ Refine with the buddies until the team is aligned
  ├─ Dev Lead tells Lex "mark the assessment official" → Lex RE-RUNS the checklist: any ❌ is a
  │   warning; confirmed anyway → each open item goes into the plan's "Open at officialization"
  ├─ Lex then applies ALL of the officialization (checklist 12–15): status: official on EVERY
  │   status line (header + footer) of the migration plan, codebase map and test relocation plan,
  │   an "official" revision-history row in each, removes the draft lines from the pre-filled
  │   agent.md §12 / product-context.md sections, AND sets assessment_status: official in §12.10,
  │   then commits it on its own and pushes
  └─ ONLY NOW does the Dev Lead share the join info (project-setup.json) with the team
```

### Pre-fill goes into the files — not into the plan

What the code can tell, the buddies **write** during their 0B audits, straight into `agent.md §12` and
`product-context.md`. The Dev Lead and the team then **review content that is already there** (0D); the
migration plan never lists "fill §12 / product-context.md" as a to-do.

| Buddy | Writes during 0B (from the code, pipelines and ADO) |
|---|---|
| Aldo | `§12.2` tech stack · `§12.3` folder structure (with Cody) · `product-context.md` Domain Glossary, Key Flows, External Systems |
| Cody | `§12.3` folder structure (with Aldo) · `§12.4` lint / format / logging conventions · `product-context.md` Codebase Patterns |
| Tess | `§12.5` test strategy — frameworks, markers, coverage baseline, the CI-safe set |
| Rex | `§12.9` pipeline / deployment as found · `§12.15` repository layout (`components:`), when the repo has more than one component |

Rules:
- **Mark it draft.** Right under each section a buddy fills, add one line:
  `> **Draft — pre-filled by <Buddy> in the brownfield assessment (Phase 0B).** The team reviews it before the Dev Lead approves (0D).` (with the buddy's name). Lex removes these lines when the assessment becomes official (0D).
- **Fill placeholders, never overwrite.** Replace `<replace…>` placeholders and empty fields only. If
  the Dev Lead already wrote something that the code contradicts, keep their text and record the
  difference in the §12 alignment report.
- **Only what the code can tell.** Vision and Personas stay the Dev Lead's (setup says so); decisions
  with no evidence in the repo — a deadline such as `§12.10 advisory_until` (only when
  `gate_onboarding_mode: true`), a coverage target — are real action items and do go in the plan.
- **Commit with the other 0B deliverables**, after the Dev Lead approves the push, as
  `docs(brownfield): TS-FRAMEWORK-MAINT Phase 0B pre-fill agent.md §12 + product-context.md`.
- In 0B the invoked buddy does the writing. Lex's read-only rule covers Lex's own orchestration and
  reports; it never turns a buddy's pre-fill into a to-do.

### Assessment checklist — Lex runs it at 0C and again at 0D

Lex runs the 15-item checklist at **0C** (before handing the draft over) and again at **0D** (before
marking it official), one ✅ / ❌ line per item. The items, their "done when" criteria and what Lex does
with a ❌ are in [references/assessment-checklist.md](references/assessment-checklist.md) — read it at
0C and at 0D, every time.

> **Ownership:** Lex *orchestrates* discovery (scope, depth, consolidation) but does not read
> code itself — Cody (code half) and Aldo (architecture half) produce the codebase map during
> their 0B audits; Lex assembles and curates it. **Approval stays with the Dev Lead:** the team
> reviews, the Dev Lead decides it's ready, and only then does Lex apply the `official` status
> (buddies apply, humans gate — Lex never self-approves).

> **Status lifecycle of the assessment:** `draft` (produced in 0A–0C) → `official` (set in 0D by
> Lex on the Dev Lead's say-so). `assessment_status` lives in `agent.md §12.10` and is the flag
> the setup script reads: **while it is `draft`, a team-member setup run hard-blocks**; once
> `official`, team members set up and inherit the assessment as their first activity.

## Scan depth — deep is the default

**In brownfield mode the default is a DEEP scan.** Lex sets the depth at kick-off and records it in
`agent.md §12.10`. What each depth covers and what to tell the Dev Lead:
[references/scan-depth.md](references/scan-depth.md) — read it at kick-off (0A).

## Per-buddy audit scope

In 0B Lex invokes, in turn, the audits of **Ada** (requirements), **Aldo** (architecture), **Cody** (code
quality), **Tess** (tests) and **Rex** (pipeline). What each reads, checks and produces is in
[references/per-buddy-audits.md](references/per-buddy-audits.md) — the invoked buddy reads its own
section before its audit; Lex reads all of them at 0C.

## Layer 1 — the codebase map (`docs/codebase-map.md`)

The durable, reusable picture of how the existing system is built. Produced once during
discovery (Cody = code half, Aldo = architecture half), assembled by Lex, approved by the team,
then loaded into every buddy's context like `product-context.md`. It's the answer to the
developers' complaint that "the ADO ticket isn't enough context."

This is a **block-severity** output for the in-scope areas: discovery is not complete until the
map covers the modules the active + upcoming items touch.

Template: [assets/codebase-map.md](assets/codebase-map.md) — read it when Cody and Aldo build or update
`docs/codebase-map.md`.


## Layer 2 — Cody's per-feature context pack (build time)

The map gives the lay of the land; this grounds the *specific* story. Before implementing any
brownfield item, Cody runs a **codebase-trace step** (the `sdlc-implement-story` skill → "Brownfield —
trace the code, confirm before coding"), writes the result into the lite spec's
`known_technical_context`, and **confirms the approach with the developer before writing code**. In
`brownfield_mode`, a filled `known_technical_context` is a required input for an active lite spec —
empty = `block`, not `info` (a full spec has no such section: that skill says what Cody checks instead).

## Gap report format — standard across all buddies

Every buddy's audit output uses the same format so Lex can merge them:

Template: [assets/gap-report.md](assets/gap-report.md) — read it when writing a buddy's audit output (it
includes the block / fix / suggest / info severity guide).


### Lite specs — which stories get one, and when

Lite specs are for stories that **existed before adoption**. Only the current sprint needs one during
the assessment: those stories are being built now, a PR without a spec fails the spec gates once they
are on, Cody won't code without one, and a lite spec needs the Tech Lead's review (Gate 1) before the
gate accepts it — the Tech Lead decides, and on their explicit approval Ada sets it `discovered →
active` (quoted in `ado_sync_log`, ADO synced), the status the gates accept (its handoff: the
`sdlc-hand-off` skill → "Lite spec"). Everything else gets its spec **in the normal workflow**, so
nothing is written for stories that change or get dropped.

| Stories | When their spec is made |
|---|---|
| **Current sprint, `spec-ready`** | **During the assessment (0B)** — Ada writes the lite spec (`status: discovered`); it is reviewed with the other deliverables at 0D |
| **Current sprint, `needs-rework` / `too-vague`** | Ada lists what is missing; the story is fixed first, then gets its lite spec **in the normal workflow, before any coding** |
| **Next sprint** | **Normal workflow** — Ada writes the lite spec at sprint planning or when the story is picked up |
| **Backlog** | A **full** spec when pulled into a sprint (normal Phase 01 flow); a lite spec it already has is set `closed`, pointing to the full one |
| **Spec already written elsewhere** (`spec_drafted` tag, a file outside the repo) | Ada **commits that file** instead of writing a new one; if it can't be found, it is an open item |

Every in-scope story (current + next sprint) still gets a **readiness score** during the assessment.

## Lite spec template

Active brownfield items get a condensed spec: `specs/US-####-lite.md`. This is NOT
a shortcut that avoids the framework — it's a bridge. The gap report section tells the
team exactly what's needed to "graduate" to a full spec.

See `framework/specs/_TEMPLATE_story_lite.md` for the template.

### Graduation path

Only an **`active`** lite spec graduates (a `discovered` one is first reviewed → `active`, or
`closed`). When its gap report has no remaining `block` or `fix` items — or the story is next changed
substantially — it is promoted to a full spec, through the normal gates:

1. **Ada** drafts `specs/US-####.md` from the lite spec (full template; the ACs carry over, the DoD is
   added) — the `sdlc-draft-spec` skill.
2. **Tech Lead** approves it → Ada records `requirements_approved` (quoted in `ado_sync_log`).
3. **Aldo** fills the Phase 02 fields the lite spec skipped (`known_technical_context` and the
   retroactive ADRs are his inputs) — with **Faye**'s `ux:` block when the story has UI scope, and
   **Tess**'s `test_preview` audit (the lite `test_mapping` rows seed it).
4. **Tech Lead** approves the design → Aldo records `design_approved`. Design implicit in the code is
   no shortcut: the Tech Lead still approves the filled fields.
5. **Ada** sets the lite spec `graduated`, with a link to the full spec (keep the file — it is the
   history; don't delete it), and syncs ADO.

Who changes each status: the `sdlc-hand-off` skill. Lex tracks graduation progress in the migration
plan.

## Migration plan template — Lex's output

Template: [assets/migration-plan.md](assets/migration-plan.md) — read it when Lex writes or updates
`docs/brownfield-migration.md` (0A inventory, 0C consolidation, 0D officialization).


## Relationship to normal framework operations

After Phase 0C is complete and the migration plan is approved:

- **New items** (created after adoption): full framework process — Ada drafts spec,
  Aldo fills Phase 02, Cody implements, Tess tests, Rex gates.
- **Active items with lite specs**: continue implementation, Tess adds tests against the
  lite spec's ACs and `test_mapping`, graduate to a full spec per the "Graduation path".
- **Next-sprint and reworked items**: Ada writes their lite spec at sprint planning or when the story
  is picked up — always before coding starts.
- **Backlog items**: get full specs when pulled into a sprint (normal Phase 01 flow).
- **`brownfield_mode` flag**: stays `true` in §12.10 until the plan's "Steady state" milestone is met;
  then Lex, on the Dev Lead's approval, marks the migration plan steady state and sets
  `brownfield_mode: false`. Buddies use it to adjust expectations (e.g., don't block on missing
  ADRs for items that predate the framework).

## What changes for buddies in brownfield mode

When `agent.md §12.10 brownfield_mode: true`:

- **Ada**: accepts ADO items without specs as normal work input (creates lite specs, not
  full specs, unless the user requests full).
- **Aldo**: generates retroactive ADRs with `status: accepted (retroactive)` instead of
  `proposed`. Doesn't block Phase 02 on missing ADRs for pre-existing decisions.
- **Cody**: flags anti-patterns as deferred work (not block) unless they're security issues.
  Uses §12 draft even if not fully reviewed. **Before implementing any item, runs the
  codebase-trace step, fills `known_technical_context`, and confirms the approach with the
  developer before writing code** (Layer 2). Treats an empty `known_technical_context` on an
  active item as `block`, not `info`.
- **Tess**: applies coverage threshold only to new/changed lines, not the full codebase.
  Establishes baseline first.
- **Rex**: turns the gates on as setup configured them (`docs/ops/gate-config.md`) — **G1 + G2 +
  G3-Static run on every PR from the first pipeline run**. While the inherited suite isn't CI-ready
  (Tess's relocation plan `block` rows and the CI triage still open), `gate_onboarding_mode: true`
  (§12.10, with its `advisory_until` date) keeps G2 and G3-Static running when G1 is red; the gates
  become Required in the branch policy by `advisory_until`, and Lex sets the mode back to `false` once
  G1 is green. **G3-Deploy comes later** — when there is a registry and a deployed environment
  (`§12.14 deploy_readiness: ready`).
- **Lex**: tracks migration plan progress. Includes brownfield status in weekly digest.

## Artifact sync after discovery

Brownfield discovery produces many artifacts that the whole team needs. After each phase,
offer to commit and push:

- **Phase 0A (Lex):** `docs/brownfield-migration.md` (ADO inventory + scope decision)
- **Phase 0B (each buddy):** gap reports, lite specs for the current sprint's ready stories
  (`specs/US-####-lite.md`), the pre-filled
  `agent.md §12` / `product-context.md` sections (in the files, marked draft),
  `docs/codebase-map.md` (Cody + Aldo), `docs/test-relocation-plan.md` (Tess), `product-context.md` fill,
  retroactive ADRs (`docs/adr/####-*.md`), `docs/deferred-work.md` entries,
  `framework/agents/memory/_lessons/*.md`
- **Phase 0C (Lex):** final `docs/brownfield-migration.md` with consolidated plan, assembled
  `docs/codebase-map.md` approved by the team

Each buddy pushes its own outputs after user approval. If multiple buddies run in parallel
across team members, the reconciliation protocol in the `sdlc-sync-artifacts` skill (Artifact sync)
handles conflicts (append, deduplicate, show merged result, push after approval).

## Keeping the codebase map current (after discovery)

The map must not go stale. It does **not** require a full Lex-run Phase 0 to update — when work
changes the architecture, Cody/Aldo update the relevant section of `docs/codebase-map.md` as part
of that PR (the same discipline as updating an ADR or OpenAPI), and Lex curates it in the normal
weekly lessons curation pass. A structural change that isn't reflected in the map is treated like
ADR drift — flag it at G2 review.
