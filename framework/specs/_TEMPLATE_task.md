# Task Spec — `TS-####`

> Technical sub-work of a parent Story. Lightweight by design.
> Owner: Developer (or Tech Lead for cross-story tasks). **No Phase 02** — design is inherited
> from the parent Story's `design_approved` spec.
> Status lifecycle: `draft → approved → done` — the Tech Lead approves; Cody records `approved` (after
> that explicit approval) and `done` (when the PR lands). For the spec gates a Task rides its parent
> Story's status.

---

## id
- **level**: `task`
- **ado_id**: `TS-####` (must match file name and the ADO Task work-item ID)
- **parent_story**: `US-####` (required)
- **owner**: `<dev-handle>`
- **status**: `draft` | `approved` | `done`

## summary
Two-to-five sentence description of the technical work and why it is split out from the parent
Story. Tasks should be small enough to land in a single PR.

## scope
Bounded statement of what this Task changes — files, modules, or capabilities.

```
- src/auth/oidc_callback.py            (new endpoint handler)
- src/auth/errors.py                   (extend OidcCallbackError variants)
- tests/integration/test_oidc.py       (AC-3, EC-1 coverage)
```

## contributes_to
List the parent Story's AC and edge-case IDs that this Task helps satisfy. Tasks do not introduce
new ACs — those belong on the Story.

```
- US-1234.AC-3 (IdP error redirect)
- US-1234.EC-1 (state mismatch)
```

## technical_notes
One-paragraph implementation guidance. Constraints, hot paths, gotchas. Not a design doc — those
live in the parent Story's `data_model` / `api_contract` (Phase 02 elaboration) or in an ADR.

```
The OIDC callback endpoint runs on the auth service. State validation must happen before the code
exchange to avoid hitting the IdP with replayable codes. Redis state TTL is 10 min; align timeout
to that. Reuse the existing oidc-client builder in src/auth/clients.py.
```

## done_criteria
Inherited from the parent Story's `definition_of_done`, specialized to this Task's scope. Use this
section to call out anything Task-specific (e.g., "no UI changes — exclude from visual regression").

```
[ ] Tests for US-1234.AC-3 and US-1234.EC-1 pass locally
[ ] Lint + type-check clean for changed files
[ ] PR description references parent Story and contributes_to AC/EC IDs
[ ] Coverage threshold met on changed lines
```

## effort_tracking

**Tasks are the PRIMARY unit for hours-based effort tracking in ADO.** ADO rolls up
Task hours to the parent Story automatically.

### ADO fields (mandatory — update at each handoff)

| ADO field | When set | What it means |
|---|---|---|
| `Original Estimate` | When buddy starts this Task | Planned hours |
| `Completed Work` | When buddy finishes this Task | Actual hours spent |
| `Remaining Work` | During work (update mid-sprint if needed) | Hours left |

The buddy syncs these to ADO via MCP at pre-handoff. ADO dashboards, queries, and
burndown charts use these fields directly.

### Spec-level tracking (for Sam's phase analysis)

```yaml
effort_tracking:
  - phase: coding              # Cody — main implementation
    buddy: Cody
    estimated_hours:           # Set when Cody starts the task
    actual_hours:              # Set at pre-handoff
    started:                   # ISO date (YYYY-MM-DD)
    completed:                 # ISO date
  - phase: qa                  # Tess — if task-specific testing needed
    buddy: Tess
    estimated_hours:
    actual_hours:
    started:
    completed:
```

### Rules

- Same as the Story template — see `_TEMPLATE_story.md` for full details.
- Only include phases that apply. Buddy estimates at start, logs actual at handoff.
- **Sync both:** update the spec `effort_tracking` AND the ADO Task fields.
- Story Points: Tasks typically don't have SP — those stay on the parent Story for
  relative sizing. Hours on Tasks, SP on Stories.

---

## ado_sync_log
Append-only. Tasks usually only sync once — at `approved` (link + status) — and once at `done`
(PR link + status).

```
2026-05-09  approved — ADO Task TS-1235 linked to US-1234 as child; status synced.
2026-05-15  done — PR #432 link synced; status set to Closed in ADO.
```

## spec_sync_log
Rare for Tasks. If implementation reveals the parent Story's spec is wrong, **stop the Task** and
update the parent Story's `spec_sync_log` instead — Tasks do not own ACs and cannot diverge from
them on their own authority.

---

## Anti-patterns (reject at review)
- Task spec with its own `acceptance_criteria` — those belong on the parent Story.
- Task spec with `data_model` or `api_contract` sections — those belong on the parent Story.
- Tasks larger than a single PR — split them, or promote to a Story.
- `parent_story` missing or set to `null` — every Task must belong to a Story.
- Task that contradicts the parent Story's `design_approved` spec — fix the Story first.
