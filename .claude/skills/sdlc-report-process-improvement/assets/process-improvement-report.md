<!-- Asset of the sdlc-report-process-improvement skill — Process Improvement Report template. Copy everything below this line to `docs/metrics/improvement-report-sprint-<N>-<M>.md` and fill it. -->

# Process Improvement Report — Sprint <N> to <M>

Generated: <date>
Data range: Sprint <N> — Sprint <M> (<X> sprints)
Source: KPI trends + shared lessons + pipeline data + handoff analysis

## Executive summary

<2-3 sentences: top finding, overall framework health, number of actions recommended>

---

## 👤 People actions

### P-1: <title, e.g. "Improve edge-case coverage in spec writing">

- **Observation:** 40% of rework items (7 of 18 stories over 3 sprints) trace to
  missing edge_cases in Phase 01 specs.
- **KPI impact:** Rework rate: currently 7%, target < 5%. Estimated improvement: −40%
  (7% → 4%) based on correlation data.
- **Root cause:** BAs write 0-1 edge cases per story. Stories with ≥ 3 edge cases had
  zero rework in the same period.
- **Action:** Workshop with BAs on edge-case identification techniques. Use "what if"
  prompting during Ada sessions. Share the 3 rework examples as case studies.
- **Owner:** Scrum Master (facilitate), BA team (execute)
- **Discuss at:** Next sprint retro
- **Effort:** Small — 1-hour workshop + Ada prompt adjustment
- **Priority:** High — directly reduces the #1 rework driver

### P-2: <title, e.g. "Reduce design phase bottleneck">

- **Observation:** Design phase averages 3.5 days — up from 2.1 days at baseline.
  6 of 10 stories queued waiting for architect review.
- **KPI impact:** Cycle time: could drop ~1.4 days (3.5 → 2.1) if resolved.
- **Root cause:** Single architect reviewing all ADRs. Simple ADRs (< 3 alternatives)
  don't need the same depth as complex ones.
- **Action:** Introduce peer review for simple ADRs (Tech Lead or senior dev reviews,
  architect spot-checks). Define "simple ADR" criteria with the team.
- **Owner:** Dev Lead (approve delegation), Architect (define criteria)
- **Discuss at:** Team meeting
- **Effort:** Medium — needs agreement on delegation criteria
- **Priority:** High — design phase is the longest phase

---

## 🔧 Process actions

### PR-1: <title, e.g. "WIP limit of 2 stories per developer">
- **Observation / KPI impact / Root cause / Action / Effort / Priority:** as for People actions
- **Target file:** a PROJECT-OWNED doc — `agent.md §12` or a `docs/` runbook — `[project-tailorable]`
- **Applied by:** the buddy that owns that file, once the Dev Lead approves (SKILL.md → "Who applies a
  [project-tailorable] action" — e.g. Rex for `docs/ops/gate-config.md`, Tess for `agent.md §12.5`)

---

## 🤖 Buddy/Framework actions

> Framework, Guideline (📘) and Buddy-behaviour (🎭) actions. Tag each `[project-tailorable]` or
> `[core-team / new version]` — a framework-owned file is proposed for a new framework version,
> not edited in the project (see SKILL.md → "Five change types").

### F-1: <title, e.g. "Make edge_cases ≥ 3 mandatory in spec template">

- **Observation:** Same as P-1. The spec template currently has `edge_cases: []` as
  optional. Stories with ≥ 3 edge cases have 0% rework rate.
- **KPI impact:** Rework rate: −40% estimated (supplements the P-1 people action).
- **Root cause:** Template doesn't enforce a minimum. Ada doesn't require it either.
- **Action:** Add minimum validation to the spec template + Ada's pre-handoff check.
- **Target files:**
  1. `framework/specs/_TEMPLATE_story.md` — Add note: "Minimum 3 edge cases required"
  2. `framework/agents/ada-requirements-buddy.md` — Add to pre-handoff checklist:
     "□ edge_cases has ≥ 3 entries"
- **Change type:** Add rule
- **Suggested change (file 1):**
  ```yaml
  edge_cases:        # Minimum 3 required — stories with < 3 have 40% higher rework
    - scenario: "..."
      expected: "..."
  ```
- **Suggested change (file 2):**
  ```
  □ edge_cases has ≥ 3 entries (data shows 0% rework rate with ≥ 3)
  ```
- **Affected buddy:** Ada (requirements)
- **Effort:** Small — 2 line changes
- **Priority:** High — directly enforces the P-1 improvement

### F-2: <title, e.g. "Clarify content externalization guideline">

- **Observation:** Cody's compliance self-review: 'content externalization' fails 60%
  of the time — highest non-compliance rate of any guideline.
- **KPI impact:** First-pass G2 rate: could improve ~12% (currently 78%, failures
  concentrated on this rule).
- **Root cause:** Guideline wording is ambiguous — developers don't know what counts
  as "user-facing content."
- **Action:** Rewrite the rule with examples of what is/isn't user-facing content.
- **Target file:** `framework/guidelines/typescript-frontend.md` §3.2
- **Change type:** Modify rule
- **Suggested change:**
  ```markdown
  ### Content externalization
  All user-visible text must be in i18n resource files, never hardcoded in components.
  
  **Counts as user-facing:** labels, buttons, error messages, tooltips, placeholder
  text, validation messages, page titles, notification text.
  
  **Does NOT count:** log messages, developer comments, internal error codes, test
  fixture strings, CSS class names.
  ```
- **Affected buddy:** Cody (coding)
- **Effort:** Small — rewrite one section
- **Priority:** Medium — high failure rate but limited KPI impact

### F-3: <title, e.g. "Add database migration review to Aldo's checklist">

- **Observation:** 2 production incidents in the last quarter traced to unreviewed
  database migrations (missing index, breaking column rename).
- **KPI impact:** Bug escape rate: these 2 incidents account for 25% of escaped bugs.
- **Root cause:** No buddy covers database migration review. Aldo reviews ADRs and
  OpenAPI but not migration scripts.
- **Action:** Add migration review to Aldo's pre-handoff checklist.
- **Target file:** `framework/agents/aldo-architect-buddy.md` — pre-handoff checklist
- **Change type:** Add checklist item
- **Suggested change:**
  ```
  □ Database migrations reviewed: backward-compatible, indexed, no data loss on rollback
  ```
- **Affected buddy:** Aldo (architect)
- **Effort:** Small — 1 line addition
- **Priority:** High — prevents production incidents

---

## Implementation plan

| # | Action | Type | Owner tag | Priority | Owner | Target sprint | Status |
|---|---|---|---|---|---|---|---|
| P-1 | Edge-case workshop for BAs | 👤 People | — | High | Scrum Master | Sprint 13 | Proposed |
| F-1 | Enforce edge_cases ≥ 3 in spec template + Ada | 🤖 Framework · 🎭 Buddy | [core-team / new version] | High | Core team | Sprint 13 | Proposed |
| R-1 | Route simple ADRs to peer review (DoD change) | 🔧 Process | [project-tailorable] | High | Dev Lead | Sprint 13 | Proposed |
| G-1 | Clarify migration-safety rule in devops guideline | 📘 Guideline | [core-team / new version] | Medium | Core team | Sprint 14 | Proposed |
| F-3 | Add migration review to Aldo | 🎭 Buddy | [core-team / new version] | High | Core team | Sprint 13 | Proposed |

## Tracking

Sam will track each action:
- **People actions:** completion status (discussed / agreed / implemented / measured)
- **Framework actions:** file change applied? KPI improved in next 2-3 sprints?
- Actions that don't improve their target KPI within 3 sprints → re-evaluate at next report
