# Spec Templates — Index

> The framework supports **four levels** of work, mirroring the ADO hierarchy.
> Pick the template that matches the ADO work-item type. File naming convention:
> `specs/<prefix>-<ado-id>.md`.

| ADO level | File name pattern | Template | Owner | Has Phase 02? |
|---|---|---|---|---|
| **Epic** | `specs/E-####.md` | [`_TEMPLATE_epic.md`](_TEMPLATE_epic.md) | Product / Architect | No — strategic intent only |
| **Feature** | `specs/F-####.md` | [`_TEMPLATE_feature.md`](_TEMPLATE_feature.md) | Tech Lead + Architect | Yes — feature-level ADRs / contracts |
| **User Story** | `specs/US-####.md` | [`_TEMPLATE_story.md`](_TEMPLATE_story.md) | Tech Lead | Yes — full Phase 01 + Phase 02 elaboration |
| **Task** | `specs/TS-####.md` | [`_TEMPLATE_task.md`](_TEMPLATE_task.md) | Developer | No — references parent Story spec |

> **Brownfield lite spec.** A Story that existed before the framework was adopted gets a condensed
> `specs/US-####-lite.md` from [`_TEMPLATE_story_lite.md`](_TEMPLATE_story_lite.md) (status
> `discovered → active → graduated | closed`) — a bridge, not a fifth level. At `active` the spec gates
> accept it; its ACs + `test_mapping` stand in for `test_preview` / `edge_cases`.

> **A note on numeric IDs.** Each ADO work-item type has its own number space. That means
> the *same numeric* — say `1235` — can appear under different levels for unrelated work items
> (e.g. `US-1235` is a User Story; `TS-1235` is a Task; they are *not* related just because
> the number matches). When citing IDs in prose, always include the prefix (`US-`, `TS-`, etc.)
> so the level is unambiguous. The pack's worked example uses `US-1234` (the SSO Story) and
> `TS-1235` (a Task under that Story); these share no relationship beyond proximity in the
> example.

## Why four levels

- **Epic** captures strategic intent. Outcomes, in/out of scope, success metrics. No ACs, no
  technical fields. Approved once (Product/Architect) — no separate Design gate.
- **Feature** coordinates a cluster of Stories that share a contract, integration boundary, or
  cross-cutting concern. Carries shared posture (security, integrations) that flows down to its
  Stories. Goes through Phase 02 for feature-level ADRs and OpenAPI scoping.
- **Story** is the canonical unit the proposal slide 09 describes. ACs in GIVEN/WHEN/THEN, edge
  cases, security, DoD, test preview. Goes through both review gates (Requirements approval,
  Design approval). Coding starts only after Design approval.
- **Task** is technical sub-work of a Story. References the parent Story's ACs; rarely needs its
  own ACs. Approved lightly (Tech Lead or Developer-self for trivial tasks).

## Decomposition philosophy

**Core rule:** Epics and Features are scoped by **business capability or user outcome** —
never by technical layer.

### Decision tree — "what level is this?"

1. Does this body of work deliver a **measurable business outcome** a non-engineer could
   evaluate? → **Epic**.
2. Does the Epic span **multiple user-visible flows** that share a contract, security posture,
   or integration boundary? → each flow cluster is a **Feature**.
3. Does a flow have **multiple testable behaviours** expressible as GIVEN/WHEN/THEN? → each
   behaviour is a **Story**.
4. Is it a **technical sub-task** of a Story (one PR, one codebase concern)? → **Task**.

### The stakeholder test

> Could a non-engineer understand this Epic's scope without knowing the tech stack?
> If yes → the scoping is correct. If they'd need to know what "front-end" means → restructure.

### WRONG vs RIGHT — same initiative, two decompositions

**WRONG — tech-layer Epics** (creates cross-Epic dependencies on every user flow):

```
E-2001   Front-End Modernization                          ← tech layer
   └── F-2010  React Login Components
          ├── US-2011  SSO button component
          ├── US-2012  Error page component

E-2002   Back-End Services                                ← tech layer
   └── F-2020  Auth Service
          ├── US-2021  OIDC callback handler
          ├── US-2022  Session store

E-2003   Integration Layer                                ← tech layer
   └── F-2030  IdP Connector
          └── US-2031  Entra ID OIDC integration
```

Delivering "SSO sign-in" now requires US-2011 + US-2021 + US-2031 coordinated across three
Epics and (typically) three teams. Progress at the Epic level is meaningless to stakeholders.

**RIGHT — capability-oriented Epics** (end-to-end ownership within a single team):

```
E-1000   Customer Account Modernization                   ← business capability
   └── F-1100  Identity Modernization                     ← user-visible flow
          ├── US-1234  SSO sign-in         (spans FE + BE + IdP)
          ├── US-1235  Account migration   (spans BE + DB + audit)
          └── US-1236  Forced re-auth      (spans BE + cache + revocation)
```

Each Story cuts **vertically** through the stack. One team owns the full flow. The Feature
is shippable as a unit of customer value.

**Why it matters:** Tech-layer Epics create cross-team handoff boundaries at every Story.
Capability-oriented Epics keep end-to-end ownership — and progress tracking — within a single
team.

---

## Progressive elaboration — what is required when

For Story specs, fields are split between two review gates:

- **Phase 01 — Requirements approval** (Tech Lead). Required fields:
  - `id` (ADO linkage), `summary`, `acceptance_criteria` (GIVEN/WHEN/THEN), `definition_of_done`.
  - Everything else may be `pending_design` or absent at this stage.
- **Phase 02 — Design approval** (Architect / Tech Lead). Required additions:
  - `data_model`, `api_contract`, `edge_cases`, `security`, `dependencies`, `test_preview`.
  - All previously-deferred items are filled in. Spec status moves to `design_approved`.

The Phase 01 minimum bar (ACs + DoD) reflects that several technical fields legitimately come
**out of** Design analysis, not into it. Forcing them at Requirements approval would require the
analyst to invent design choices before the architect is engaged.

> *Editorial note.* The Strategic Proposal lists all eight technical fields as "every spec must
> include" but does not specify *when* each field becomes required. The two-gate split above is
> an editorial extension; confirm with your engineering leadership before adopting it as the
> team standard.

## Status lifecycle

```
draft
  ↓  Tech Lead approves intent (Phase 01)
requirements_approved
  ↓  Architect/TL approve technical realization (Phase 02)
design_approved
  ↓  Developer implements; the story's PR merges (Phase 03 + 04) — Cody sets implemented
implemented
  ↓  The release that contains it ships (Phase 05) — Rex sets merged at the release tag
merged
```

Epic specs use a simpler lifecycle: `draft → approved → archived`.
Task specs typically use: `draft → approved → done`.
Brownfield lite specs: `discovered → active → graduated | closed`.

**Who changes a status.** The approvals are human decisions — `requirements_approved` and
`design_approved` are the Tech Lead's (an Epic's `approved`: the PO / Tech Lead). A buddy edits the
status line, runs the ADO sync and appends `ado_sync_log` only **after the decider's explicit approval
in the conversation**, quoted in the log — never on a hint. "Ready for review" is not a status: a spec
waiting for review stays `draft`. Who decides and who records each transition: the `sdlc-hand-off`
skill.

## ADO sync-back

ADO remains the **official tracking system**. `specs/<level>-<id>.md` is the source of truth for
*technical content*; the ADO work item is the source of truth for *workflow state* (assignment,
sprint, board column, dependencies between work items).

Spec content is mirrored back to ADO via the **ADO MCP client** (Microsoft's Azure DevOps MCP
server, loaded into the team's AI assistant). On every status change:

| Trigger | What is mirrored back to the ADO work item |
|---|---|
| `requirements_approved` | Spec link · `acceptance_criteria` rendered to ADO Acceptance Criteria field · DoD checklist · status tag |
| `design_approved` | Updated ACs (if changed) · `data_model` summary · `api_contract` link · dependencies as ADO predecessor links · status tag |
| `implemented` | PR link · status tag |
| `merged` | Release-note link · spec_sync_log diff (if any) · status tag |

The MCP-tool invocation lives in `agent.md §4 Spec Workflow` and is used by Cursor/Copilot/Claude
Code automatically when the spec status changes.

## Common across all levels

Every spec includes:
- `id` block — ADO linkage (level + ID + parent chain)
- `summary` — plain language
- `status` — per the lifecycle above
- `spec_sync_log` — append-only record of corrections

Anti-patterns rejected at any level:
- **Epic or Feature scoped by technical layer** (front-end, back-end, database, integration)
  instead of by business capability or user outcome. See *Decomposition philosophy* above.
- ACs written as paragraphs instead of GIVEN/WHEN/THEN (Story level).
- Filling in `pending_design` fields at Phase 01 — they should be left explicitly deferred and
  filled by the Architect/TL in Phase 02.
- Skipping the ADO sync-back step. PMs/EMs read ADO; the spec is meaningless to them otherwise.
- Story specs without a `parent_feature` link. Feature specs without a `parent_epic` link.
