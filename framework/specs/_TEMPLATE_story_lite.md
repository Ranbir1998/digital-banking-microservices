# Lite Story Spec — `US-####`

> Condensed spec for brownfield items — existing Stories that predate framework adoption.
> Created during Phase 00 (Brownfield Discovery) for the current sprint's ready stories, or later in
> the normal workflow (sprint planning / when picked up) for the rest — always before coding.
>
> **This is NOT a shortcut.** The gap report at the bottom tells you exactly what's missing
> to align with the full framework process. Items graduate to full specs when gaps are closed.
>
> Status lifecycle: `discovered → active → graduated | closed` — Ada writes it at `discovered`; the
> Tech Lead reviews it and decides, and on their explicit approval Ada sets `active` (quoted in
> `ado_sync_log` — the status the spec gates accept, so Cody can code). Only an `active` lite spec
> graduates: when its full spec reaches `design_approved`, Ada sets it `graduated`. It is `closed` when
> the story is done or dropped. A backlog story pulled into a sprint gets a full spec instead
> (`_TEMPLATE_story.md`); a lite spec it already has is set `closed`, pointing to the full one.

---

## id
- **level**: `story`
- **ado_id**: `US-####` (must match the existing ADO work item)
- **parent_feature**: `F-####` | `null` (if orphan — flag in gap report)
- **type**: `feature` | `bug` | `enhancement` | `tech-debt`
- **owner**: `<dev-handle>`
- **tech_lead**: `<lead-handle>` — reviews this lite spec and decides `active` (the owner doesn't)
- **status**: `discovered` | `active` | `graduated` | `closed`
- **source**: `brownfield` (marks this as a retrofit, not greenfield)

---

## summary
One-paragraph plain-language description pulled from the ADO work item. If the ADO
description is vague, Ada rewrites it during discovery.

## acceptance_criteria
Converted to **GIVEN / WHEN / THEN** from whatever format exists in ADO. Each AC must be
independently testable. If the original ADO item has informal criteria ("should work for
logged-in users"), Ada converts them.

```
AC-1
  GIVEN <preconditions>
  WHEN  <action>
  THEN  <outcome>

AC-2
  GIVEN ...
```

> If the original ADO item has no acceptance criteria at all, Ada drafts them from the
> ADO title + description + any linked comments. The gap report flags this as `fix` severity.

## test_mapping
Maps each AC to existing tests (if any) and identifies gaps. For a lite spec, the GIVEN/WHEN/THEN ACs
plus this table replace `test_preview` / `edge_cases` at the gates: G1's AC-coverage check and Tess
read it.

| AC | Existing test | File | Gap |
|----|--------------|------|-----|
| AC-1 | `test_order_creation` | `tests/test_orders.py:45` | None — covered |
| AC-2 | — | — | **No test exists** |
| AC-3 | `test_order_cancel` | `tests/test_orders.py:102` | Assertion incomplete — only checks status, not side effects |

## known_technical_context
The per-feature context pack (Layer 2). Replaces the full Phase 02 fields (`data_model`,
`api_contract`, etc.) with a grounded summary of the actual code this item touches.

```
- Implementation: [file paths where this feature lives]
- API endpoints: [routes involved, if any]
- Data: [tables/entities touched]
- Dependencies: [upstream services, libraries]
- Tests: [test files, coverage %]
- Closest exemplar: [path to the existing implementation to copy the shape of]
- Approach confirmed with: [dev handle + date]
```

> **Required before Cody codes an active item.** Cody fills this via the codebase-trace step
> at build time (reading `docs/codebase-map.md` + tracing the feature), then confirms the
> approach with the developer before writing code. For an **active** item, an empty
> `known_technical_context` is a **block** in the gap report — not `info`. (Backlog/`discovered`
> items may leave it empty until they become active.)

---

## gap_report
What's missing compared to the full Story spec template (`_TEMPLATE_story.md`).
Each gap has a severity and a suggested action.

| # | Severity | Gap | What's missing | Suggested action | Effort |
|---|----------|-----|---------------|-----------------|--------|
| 1 | | Full Phase 02 fields | `data_model`, `api_contract`, `edge_cases`, `security`, `dependencies`, `test_preview` not filled | Graduate it when capacity allows: ask Ada to draft the full spec, then (after `requirements_approved`) Aldo for Phase 02 | M |
| 2 | | GIVEN/WHEN/THEN ACs | Original ACs were informal text | Ada converted — review for accuracy | S |
| 3 | | Test coverage | AC-2 has no test | Ask Tess: "Generate the test for US-####.AC-2" | S |
| 4 | | ADR reference | Implementation uses a caching pattern but no ADR documents the decision | Ask Aldo: "Draft a retroactive ADR for the caching strategy" | S |
| 5 | | Definition of Done | No DoD checklist | Add when graduating to full spec | S |

### Severity guide

| Severity | Meaning | When to fix |
|----------|---------|-------------|
| **block** | Cannot continue work safely without this | Before next commit on this item |
| **fix** | Quality risk — should address within 1-2 sprints | Sprint 1-2 after adoption |
| **suggest** | Alignment improvement — address when convenient | Backlog |
| **info** | Context only — no action needed | — |

---

## graduation_checklist
When all `block` and `fix` gaps are resolved, this item (status `active`) can graduate to a full spec —
through the normal gates (the `sdlc-assess-brownfield` skill → "Graduation path").

```
[ ] All ACs in GIVEN/WHEN/THEN format and reviewed
[ ] All ACs have at least one test
[ ] Full spec drafted at specs/US-####.md by Ada; Tech Lead approved → requirements_approved
[ ] Phase 02 fields filled by Aldo (data_model, api_contract, edge_cases, security, dependencies,
    test_preview) — with Faye's ux: block (UI scope) and Tess's test_preview audit
[ ] ADR referenced for any architectural decisions
[ ] Definition of Done checklist added
[ ] Tech Lead approved the design → design_approved (recorded by Aldo)
[ ] This lite spec set to `graduated` by Ada, with a link to the full spec (kept as history)
```

---

## effort_tracking

Same structure as the full Story template. For lite specs, only phases that are actually
worked on get logged (e.g. if no UX or design phase, omit those rows).

```yaml
effort_tracking:
  # Add rows for each phase worked on — see _TEMPLATE_story.md for full format
  - phase: coding
    buddy: Cody
    estimated_hours:
    actual_hours:
    started:
    completed:
```

---

## ado_sync_log
```
<date>  discovered — lite spec created during brownfield discovery (or at sprint planning). Source: ADO US-####.
<date>  active — approved by the Tech Lead (<handle>): "<their approval, quoted>". Set by Ada. ADO US-#### updated.
<date>  graduated — full spec specs/US-####.md reached design_approved. ADO US-#### updated.
```

---

## Anti-patterns (reject at review)

- Creating a lite spec for a backlog item not in active/upcoming sprint (waste).
- Leaving a lite spec in `discovered` status for more than 2 sprints — have the Tech Lead review it
  (→ `active`) or close it. Only an `active` lite spec graduates.
- Setting `active` (or any status) on a hint or someone else's OK — only the Tech Lead's explicit
  approval, quoted in `ado_sync_log`.
- Using lite specs for new work created after framework adoption (use full template).
- Skipping the gap report — it's the whole point of the lite spec.
