# Story Spec — `US-####`

> The canonical unit of work the proposal slide 09 describes.
> Owner: Tech Lead. Goes through **both review gates** (Phase 01 Requirements + Phase 02 Design).
> Status lifecycle: `draft → requirements_approved → design_approved → implemented → merged`.
> Coding starts only after `design_approved`. The Tech Lead decides both approvals; Ada records
> `requirements_approved` and Aldo `design_approved` after that explicit approval (quoted in
> `ado_sync_log`); Cody sets `implemented` after the story's PR merges; Rex sets `merged` when the release
> ships. A spec waiting for review stays `draft` (the full table: the `sdlc-hand-off` skill).

---

## id
- **level**: `story`
- **ado_id**: `US-####` (must match file name and the ADO User Story work-item ID)
- **parent_feature**: `F-####` (required) — `null` allowed only for stand-alone stories with TL approval
- **type**: `feature` | `bug` | `enhancement` | `tech-debt`
- **owner**: `<dev-handle>`
- **tech_lead**: `<lead-handle>`
- **status**: `draft` | `requirements_approved` | `design_approved` | `implemented` | `merged`

---

## Phase 01 — Required at Requirements approval

> Tech Lead approves the **intent** at this gate. Only the four sections in this block are
> required to be filled. Phase 02 sections may be left empty or marked `pending_design`.

### summary
One-paragraph plain-language description of *what* this Story delivers and *why* it matters.
No implementation detail.

### acceptance_criteria
Every Story has at least one. Use **GIVEN / WHEN / THEN**. Each AC must be independently testable.

```
AC-1
  GIVEN <preconditions / state>
  WHEN  <user/system action>
  THEN  <observable outcome>
   AND  <secondary outcome, if any>

AC-2
  GIVEN ...
```

Atomic · observable · independent · numbered. Stable IDs survive spec edits so tests stay linked.

### definition_of_done
Testable checklist — not vibes. Every box must be objectively verifiable.

```
[ ] All ACs have passing automated tests
[ ] OpenAPI updated and lint-clean (if api_contract changed)
[ ] No new SAST findings of severity ≥ Medium
[ ] No new OSS license violations
[ ] Coverage on changed lines ≥ 80% (editorial default — see agent.md §6)
[ ] ADR added/updated if architecture changed
[ ] Release note entry drafted
[ ] Telemetry/logging in place for new error paths
[ ] ADO sync-back performed at each status transition
```

---

## Phase 02 — Required at Design approval

> Architect / Tech Lead approves the **technical realization** at this gate. Until then, the
> sections below may be marked `pending_design`. After this gate, the spec is locked for coding.

### Phase 02 quality bar — every item holds before `design_approved`

Whoever fills these fields (Aldo by default) meets this bar; the Tech Lead checks it at the gate.

- `data_model`: typed entity definitions (name, fields, types, nullability, constraints,
  relationships) in the OpenAPI-flavoured YAML shape below — or pure
  `docs/api/openapi.yaml#components/schemas` `$ref`s for shared schemas. Never prose paragraphs,
  Pydantic / SQLAlchemy stubs or a bare ER diagram.
- `api_contract`: the OpenAPI delta is written into `docs/api/openapi.yaml` in the same edit; the
  spec links to the operations. Error responses use the shared `ErrorResponse` schema.
- `edge_cases`: ≥ 3 entries with unique IDs; each maps to a negative test in `test_preview`.
- `security`: all five sub-fields filled; "n/a" needs a justification line; posture ≥ the parent
  Feature's `shared_security_posture`.
- `dependencies`: all upstream services, library versions, feature flags, predecessor work items —
  no unknowns.
- `test_preview`: every AC + every edge case → at least one row, layer + tool from the canonical
  matrix (the `sdlc-write-tests` skill, Tool Matrix: Pytest — incl. AI-generated contract assertions —
  / JUnit 5 (Java) / xUnit (.NET) / Jest / Vitest / Playwright / JMeter; Schemathesis only when the
  project opted in per `agent.md §12.5`), only the tools the project's surfaces need; it also covers
  the security posture (e.g. authz tests) and any perf SLOs.
- `docs/integrations.md` — the catalog of upstream / downstream services (setup creates it empty):
  a row for every external system this story adds — service, direction (upstream / downstream),
  contract location (`openapi.yaml#path` or vendor docs URL), owner team and contact, and in its notes
  the authentication mechanism and failure mode + fallback. No new external system → nothing to add.
- **Exit gate:** no `pending_design` left; an ADR at `Status: accepted` for every structural decision
  (or an existing ADR confirmed sufficient); `docs/api/openapi.yaml` lint-clean; the `ux:` block
  resolves every Figma node ID (UI scope); Tess's `test_preview` audit done; then the Tech Lead's
  explicit approval → `design_approved`.

### data_model
Schema specifications, types, constraints. Reference existing entities, define new ones inline.

```yaml
entities:
  Order:
    fields:
      id: uuid (pk)
      customer_id: uuid (fk → Customer.id, not null)
      total: decimal(10,2) (not null, >= 0)
      status: enum[draft, paid, shipped, cancelled]
      created_at: timestamp (utc, not null)
    constraints:
      - unique(customer_id, created_at)
```

### api_contract
Endpoints, request/response shapes. Reference `docs/api/openapi.yaml` for the canonical contract;
inline only the deltas this Story introduces.

```yaml
POST /v1/orders
  request:
    body: { customer_id, items[] }
  responses:
    201: OrderCreated
    400: ValidationError
    409: DuplicateOrder
  errors:
    - DuplicateOrder when (customer_id, idempotency_key) already exists
```

### edge_cases
Numbered list of error scenarios, boundary conditions, and "what happens when" questions. Each
must map to at least one negative test.

```
EC-1  Empty cart → 400 with code EMPTY_CART
EC-2  Customer not found → 404
EC-3  Concurrent submission with same idempotency_key → 409, idempotent return of existing order
EC-4  Total exceeds account credit limit → 402, no order created
```

### security
- **auth**: required scopes / roles
- **data_classification**: `public` | `internal` | `confidential` | `restricted`
- **pii**: list any PII fields touched
- **compliance**: GDPR / HIPAA / SOC2 obligations relevant to this change
- **threat_notes**: known threats considered (auth bypass, IDOR, injection, etc.)

If the parent Feature carries a `shared_security_posture`, this Story's `security` may extend
it but must not weaken it.

### dependencies
Upstream services, libraries, integration points, feature flags, predecessor work items. Name every
capability the design needs that the code doesn't have yet (an auth library, a DB migrations tool, a
message broker, a new service) — a new top-level dependency needs an accepted ADR, and Cody stops an
AC whose design needs one that isn't listed here.

```
- service: Payments API v2 (must be available)
- lib:     stripe-sdk ^14.0
- flag:    orders.v2_pricing (default off)
- ado:     US-1199 (must merge first)
```

### architecture_diagrams
Mermaid diagrams generated by Aldo during Phase 02. The user selects which types are needed
from the diagram catalogue (the `sdlc-draw-architecture-diagrams` skill). Inline diagrams
(ER, sequence) live here; standalone diagrams (reference arch, deployment, agent orchestration)
live in `docs/architecture/` and are linked below.

```
Selected: <list of diagram numbers chosen, e.g. "1 (ER), 2 (API flow)">
```

#### Data model (ER)

```mermaid
erDiagram
    %% Generated by Aldo from data_model above — do not edit manually
```

#### API flow (sequence)

```mermaid
sequenceDiagram
    %% Generated by Aldo from api_contract above — do not edit manually
```

#### Standalone diagrams (linked)

- Reference architecture: `docs/architecture/reference-architecture.md`
- Deployment topology: `docs/architecture/deployment.md`
- Agent orchestration: `docs/architecture/agent-orchestration.md`

> **Note:** Remove unused diagram sub-sections. Keep only the types selected by the user.
> Aldo will clean up this section when generating diagrams.

### ux
**Faye's** (the UX buddy), and filled only for a story with a UI — no UI: `n/a — no UI`. Faye writes
it into this spec once Ada has created the draft and the designer has approved the frames (usually
before the Phase 01 review); Aldo checks at the exit gate that every Figma node ID resolves. Ada fills
it from a linked Figma frame only when there is no Faye work on the story. Fields and format: the
`sdlc-design-ux` skill, "UX Spec Template".

```yaml
ux:
  figma:
    file: <key>
    primary_frame: <node-id>
    figma_snapshot_ref: <the frame's last-modified timestamp>   # the drift baseline
    states_covered: [default, hover, focus, error, loading, empty, disabled]
  components:      # name · reuses (<design-system component> | new) · props
  interactions:    # trigger → response
  copy:            # id · text (i18n-ready)
  accessibility:   # WCAG 2.2 AA · keyboard · screen reader · contrast · focus
  responsive:      # breakpoints · behaviour
```

### test_preview
Mapping from each AC + edge case to the test scenarios that will verify it. Drives test
generation in Phase 04.

| Source | Test ID | Layer | Tool |
|---|---|---|---|
| AC-1 | `US-####.AC-1` | E2E | Playwright |
| AC-1 | `US-####.AC-1.unit` | Unit | Pytest / Jest |
| AC-2 | `US-####.AC-2.contract` | Contract | Schemathesis |
| EC-1 | `US-####.EC-1` | Unit | Pytest |
| EC-3 | `US-####.EC-3.integration` | Integration | Pytest |
| Perf SLO | `US-####.perf` | Load | JMeter |

---

## effort_tracking

Two-level effort tracking: **per-phase** in this spec (for Sam's phase analysis) and
**per-Task** in ADO (for standard rollup and dashboards).

### Story Points vs Hours — keep them separate

- **Story Points** stay on the Story for relative sizing and sprint planning (velocity).
  They measure *complexity*, not time.
- **Hours** track actual effort. Never conflate them: 1 SP ≠ 1 hour.
- Sam uses SP for velocity KPIs and hours for effort KPIs — different purposes.

### Phase-level tracking (in this spec)

Each buddy logs when it **starts** work (estimated_hours) and when it **completes**
work (actual_hours + completed date). This gives Sam per-phase analysis that ADO
can't provide natively.

```yaml
effort_tracking:
  # Each buddy adds its row when starting work, updates when handing off
  - phase: requirements       # Ada — Phase 01
    buddy: Ada
    estimated_hours:           # Set when Ada starts working on the spec
    actual_hours:              # Set by Ada at pre-handoff
    started:                   # ISO date (YYYY-MM-DD)
    completed:                 # ISO date — set at pre-handoff
  - phase: ux_design           # Faye — before/parallel to Phase 01 (only if UI-scoped)
    buddy: Faye
    estimated_hours:
    actual_hours:
    started:
    completed:
  - phase: design              # Aldo — Phase 02
    buddy: Aldo
    estimated_hours:
    actual_hours:
    started:
    completed:
  - phase: coding              # Cody — Phase 03
    buddy: Cody
    estimated_hours:
    actual_hours:
    started:
    completed:
  - phase: qa                  # Tess — Phase 04
    buddy: Tess
    estimated_hours:
    actual_hours:
    started:
    completed:
  - phase: deployment          # Rex — Phase 05
    buddy: Rex
    estimated_hours:
    actual_hours:
    started:
    completed:
```

### Task-level tracking (in ADO)

The **primary ADO effort tracking** happens on child **Task** items, not on the Story
itself. ADO rolls up Task hours to the parent Story automatically.

Each ADO Task gets three fields updated by the buddy working on it:

| ADO field | When set | What it means |
|---|---|---|
| `Original Estimate` | When buddy starts the Task | Planned hours for this Task |
| `Completed Work` | When buddy finishes the Task | Actual hours spent |
| `Remaining Work` | During work (optional mid-sprint) | Hours left on this Task |

**Rollup to Story:**
- Story `Original Estimate` = sum of child Tasks' `Original Estimate`
- Story `Completed Work` = sum of child Tasks' `Completed Work`
- Story `Remaining Work` = sum of child Tasks' `Remaining Work`
- ADO handles this rollup natively via queries/dashboards.

**When there are no child Tasks** (small Story, single-phase work):
- Set the fields directly on the Story work item.

### Rules

- `estimated_hours`: the buddy's best estimate BEFORE starting, stated to the user.
  Ask: "I estimate this will take ~X hours. Does that match your expectation?"
- `actual_hours`: wall-clock hours of buddy + user work, logged at pre-handoff.
  If work spanned multiple sessions, sum the active time (not idle/waiting time).
- Only include phases that are relevant. If no UX work, omit the `ux_design` row.
- Never fabricate effort numbers. If the buddy can't estimate (first-time task,
  unknown scope), say so: "I don't have enough data to estimate — I'll track
  actual time and use it for future estimates."
- **Sync both:** update the spec `effort_tracking` AND the ADO Task fields at handoff.
  The spec is the detailed record; ADO is the team-visible rollup.

---

## ado_sync_log
Append-only. Each entry: date · which gate · what was synced.

```
2026-05-08  requirements_approved — approved by <tech lead> ("<their approval, quoted>"); synced to
            ADO US-1234: spec link, ACs (rendered to ADO AC field), DoD checklist, status tag.
            ADO MCP: update the work item (wit_work_item_write · update).
2026-05-12  design_approved — approved by <tech lead>; synced data_model summary, api_contract link,
            dependencies as ADO predecessor links.
2026-05-15  implemented — the story's PR merged; PR link added.
2026-05-16  merged — the release containing it shipped; release-note link + spec_sync_log diff added.
```

## spec_sync_log
Append-only. Records corrections after `requirements_approved`.

```
2026-05-09  EC-1 corrected from 400 to 303 redirect after UX-consistency review during Phase 02.
2026-05-13  data_model OidcSession.scopes constraint tightened after security review.
```

---

## Anti-patterns (reject at review)

- ACs written as paragraphs instead of GIVEN/WHEN/THEN.
- Filling in Phase 02 sections at Phase 01 (forces premature design).
- Leaving Phase 02 sections empty at `design_approved` (the gate is unmet).
- `definition_of_done` containing vague items like "looks good", "works as expected", "tested".
- `security` set to "n/a" without a justification line.
- `test_preview` mapping fewer ACs than the `acceptance_criteria` section defines.
- Story without a `parent_feature` link, except for explicitly stand-alone stories with Tech Lead
  approval.
