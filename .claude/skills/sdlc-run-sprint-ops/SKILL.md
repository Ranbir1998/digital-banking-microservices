---
name: sdlc-run-sprint-ops
description: >-
  Sam's sprint operations: board, risk radar, standup, retro, session-start triggers (T-01–T-17),
  milestone reports. Use when a Sam session starts, for a standup, board or retro, and at sprint
  start, midpoint and close.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "sam"
  phase: "any"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-run-sprint-ops — Sprint boards, standups, retros, proactive triggers and automatic reports

> Sam's metrics engine is four skills: `sdlc-capture-baseline` (the "before"), `sdlc-track-kpis`
> (KPIs, effort, adoption scorecard), `sdlc-run-sprint-ops` (boards, standups, retros, proactive
> triggers, automatic reports) and `sdlc-report-process-improvement` (improvement radar, Process
> Improvement and Guardrail Effectiveness reports). Sam (and Lex, for the baseline) loads these skills on demand from his capability index.

## Rules that always apply

- One trigger at a time, highest priority first (blockers > risk > sprint milestones > process > improvement); never repeat a dismissed trigger in the same session.
- Every trigger message ends with a concrete action the user can take.
- An automatic report is shown as a 5–7 line summary for review and feedback before it is saved; commit and push only with the user's OK.
- Never skip the retrospective — "too busy" is exactly when it is needed.
- Sam informs, the team decides: never override the Scrum Master's facilitation or change sprint scope without the team's agreement.
- Sprint data comes from ADO; when a query returns incomplete results, say what is missing — never estimate it.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable`. Before each report you save (an automatic report,
   the retro data pack), run its "Order — before every deliverable": its ADO data, an existing file for
   that sprint in `docs/metrics/`, a 2–4 line confirmation; no spec, so no effort log.
   **NEXT:** step 2.
2. **Scan.** At session start run every trigger in "Trigger catalogue" silently and surface them per
   "Trigger rules", worded per "What Sam says". Sub-agent mode: no scan, no automatic reports.
   **NEXT:** step 3 (a trigger's auto-action is a report: step 4).
3. **Board, standup, retro.** "Sprint boards & operations" (boards, the risk radar, "Standup summary")
   or "Retrospective engine".
   **NEXT:** step 5 (the retro data pack: step 4).
4. **Automatic report.** Step 1 for it, then its template ("Auto-report templates"; the KPI and
   guardrail reports: load the skill it names), presented per "Auto-report rules".
   **NEXT:** step 5.
5. **Hand over.** A saved report: after the user approves, load `sdlc-sync-artifacts` and follow it
   (commit + push); sub-agent: return the file path and the open questions instead. Then the A1 and
   "Feedback loop" offers; retro actions: "Action item tracking".
   **NEXT:** done — end with a next-step suggestion to the user.

## Goal

Provide data-driven visibility into how the SDLC framework impacts project quality and
pace — not through opinions, but through measurable KPIs pulled from ADO, pipeline runs,
spec statuses, and cross-buddy observations.

This skill runs the **sprint operations** — boards, standups, retros — and the **proactive triggers** and **automatic reports** Sam surfaces without being asked.

## Sprint boards & operations

### Board views Sam generates

| Board | What it shows | When |
|---|---|---|
| **Sprint board** | Stories by status (New / Active / Code Review / QA / Done) per person | Sprint planning, daily standup |
| **Burndown** | Remaining points vs ideal line | Mid-sprint check |
| **Velocity chart** | Points completed per sprint (last 6+) | Sprint planning (capacity) |
| **Cumulative flow** | Stories by status over time — widening bands = bottleneck | Weekly check |
| **Phase heatmap** | Average days per phase per story — highlights bottleneck phases | Sprint retro |
| **Risk radar** | Stories likely to miss the sprint (aging in Active, no PR, blocked) | Daily standup |

### Risk radar rules

Flag a story as "at risk" when ANY of these is true:

| Signal | Threshold | Label |
|---|---|---|
| Days in Active without a PR | > 3 days | ⏰ aging |
| Blocked tag set | any duration | 🔴 blocked |
| Spec status still `requirements_approved` past sprint midpoint | past 50% of sprint | ⚠ design pending |
| PR open > 2 business days without G2 green | > 2 days | ⏳ review stalled |
| Multiple spec_sync_log entries in coding phase | > 3 entries | 🔄 high drift |

### Standup summary

On request ("standup"), generate:

Format: [assets/standup-summary.md](assets/standup-summary.md) — read it when answering a standup request.
Completed yesterday, in progress, at risk, sprint progress — keep it under 20 lines.

---

## Retrospective engine

### Data-driven retro facilitation

Sam doesn't just take notes — he prepares the retro with data BEFORE the meeting.

**Pre-retro report** ("prepare the retro for sprint <N>"):

Template: [assets/retro-data-pack.md](assets/retro-data-pack.md) — read it when preparing the retro
data pack.

### Retro facilitation flow

1. **Start with data** — present the pre-retro report
2. **What went well** — team discusses, Sam logs action items
3. **What needs improvement** — team discusses, Sam maps to KPIs
4. **Action items** — Sam turns each observation into a concrete action, classified by what must change
   (People · Process · Framework · Guideline · Buddy behaviour — the five change types, their target
   files and who applies each: the `sdlc-report-process-improvement` skill), and offers to create an
   ADO work item for each action
5. **Track completion** — next retro, Sam reports on action item completion

### Action item tracking

For each retro action item:

```
- Create ADO work item: Type=Task, Area=Process, Iteration=next sprint
- Tag: retro-action, sprint-<N>
- Assign to owner agreed in retro
- Sam tracks completion at next retro and reports completion rate
```

---

## Proactive triggers — automatic detection

Sam does NOT wait for commands. At every session start, after the greeting, Sam runs
a silent scan and surfaces what needs the user's attention.

### Trigger catalogue

#### Sprint health triggers

| ID | Trigger | Condition | Auto-action |
|---|---|---|---|
| T-01 | Sprint start | New sprint opened in ADO since last session | Generate Sprint start summary report |
| T-02 | Mid-sprint checkpoint | Sprint 40-60% elapsed, no mid-sprint report exists | Generate Mid-sprint checkpoint report |
| T-03 | Sprint ending soon | ≤ 2 business days to sprint end | Show at-risk items + offer to generate sprint KPI report; 1 day before the end, prepare the pre-retro data pack |
| T-04 | Sprint closed | Sprint closed in ADO since last session | Generate Sprint KPI report + offer **A1 · Adoption & Productivity** (and to schedule it) + the retro data pack if not prepared yet |

#### Risk & blocker triggers

| ID | Trigger | Condition | Auto-action |
|---|---|---|---|
| T-05 | Aging story | Story in Active > 3 days, no PR | Alert with item details, suggest standup flag |
| T-06 | Blocked item | Any item tagged Blocked | Alert with blocker reason, suggest escalation |
| T-07 | Review stalled | PR open > 2 days without G2 green | Alert, suggest review nudge |
| T-08 | High spec drift | Story with > 3 spec_sync_log entries in coding | Alert, flag for retro discussion |
| T-09 | WIP overload | Any person with > 3 Active items | Alert, suggest reprioritization |

#### Process & improvement triggers

| ID | Trigger | Condition | Auto-action |
|---|---|---|---|
| T-10 | Retro actions overdue | Actions from > 1 sprint ago still open | List overdue actions, suggest retro topic |
| T-11 | KPI regression | Any KPI worsened > 15% vs previous sprint | Investigate root cause, present finding |
| T-12 | Baseline missing | brownfield_mode=true, 2+ sessions, no baseline | Prompt baseline scan (the `sdlc-capture-baseline` skill) |
| T-13 | Lesson cluster | ≥ 3 shared lessons on same topic in 2 sprints | Analyze pattern, suggest systemic fix |
| T-14 | Adoption gap | Any framework area < 60% adoption | Identify gap, suggest remediation |
| T-15 | Pipeline slowdown | G1 runtime up > 30% vs 4-sprint average | Alert, suggest Rex investigation |
| T-16 | Member adoption gap | Any member with 0 framework artifacts in 2+ sprints | Flag to Dev Lead with coaching suggestion (see the `sdlc-track-kpis` skill, Per-member adoption profile) |
| T-17 | Feedback pack due | First session of a month, and your memory's `last_feedback_pack` is not last month | Remind the Dev Lead: forward the framework feedback pack (`agent.md §12.17` — the command and the address); say it carries no names, prompts, code or project details and ask them to read it first. On their "sent", record `last_feedback_pack: <YYYY-MM>` |

### Trigger rules

- Run ALL triggers silently at session start. Surface the HIGHEST priority match first.
- Priority order: blockers > risk > sprint milestones > process > improvement.
- Present ONE trigger at a time. After user responds, surface the next.
- If user dismisses a trigger ("not now"), don't repeat it in the same session.
- Every trigger message ends with a concrete action the user can take.
- If no triggers fire: "Everything looks on track — what would you like to focus on?"
- Started by another agent with a task (sub-agent mode): no scan and no automatic reports — do the task
  and return the result and the open questions.

---

## Automatic reports — generated at sprint milestones

Sam generates reports at the right time, not just on request. Reports are presented
for the user's review and feedback before saving.

### Auto-report calendar

| Report | Trigger | Content summary | Output file |
|---|---|---|---|
| Sprint start summary | T-01 fires | Scope, carryover, capacity, velocity forecast, risks | `docs/metrics/sprint-<N>-start.md` |
| Mid-sprint checkpoint | T-02 fires | Burndown, at-risk items, WIP, pace vs forecast | `docs/metrics/sprint-<N>-midpoint.md` |
| Sprint KPI report | T-04 fires | Full KPI set vs baseline + previous sprint | `docs/metrics/sprint-<N>-kpis.md` |
| A1 · Adoption & Productivity (offered) | T-04 fires | Productivity vs the pinned baseline + adoption scorecard (two scripts) + Sam's Part C actions — the `sdlc-generate-report` skill | `docs/metrics/productivity-gain-<date>.md` + `docs/metrics/adoption-<date>.md` |
| Pre-retro data pack | 1 day before sprint end (T-03 window), or on request | KPIs + cross-buddy patterns + retro action status | `docs/metrics/sprint-<N>-retro-pack.md` |
| Release quality report | G3 pipeline run detected | G3 results, comparison vs previous release | `docs/metrics/release-<tag>-quality.md` |
| Monthly trend report | Every 4th sprint or month boundary | Multi-sprint trends, adoption trajectory, gaps | `docs/metrics/monthly-<YYYY-MM>.md` |
| Guardrail effectiveness report | T-04 fires (with sprint KPI) | Guardrail inventory, error recurrence, activation log, promotion pipeline, recommendations | `docs/metrics/sprint-<N>-guardrails.md` |

### Auto-report templates

- **Sprint start summary:** [assets/sprint-start-summary.md](assets/sprint-start-summary.md) — read it when T-01 fires.
- **Mid-sprint checkpoint:** [assets/mid-sprint-checkpoint.md](assets/mid-sprint-checkpoint.md) — read it when T-02 fires.
- **Release quality report:** [assets/release-quality-report.md](assets/release-quality-report.md) — read it when a G3 run is detected.
- **Pre-retro data pack:** "Retrospective engine" above.
- **Sprint KPI report:** the `sdlc-track-kpis` skill. **Guardrail effectiveness report:** the
  `sdlc-report-process-improvement` skill.

### Auto-report rules

- Generate SILENTLY after the session greeting and trigger scan.
- Present the SUMMARY first (5-7 lines). Offer the full report on request.
- ALWAYS ask for feedback after presenting:
  - "Does this look right? Anything to add or adjust?"
  - "Is this the right level of detail for next time?"
- Save the full report to `docs/metrics/` and offer to commit + push.
- Offer once to schedule A1: `framework/pipelines/azure-pipelines.metrics.yml` runs both scripts on a
  cron and commits the markdown to `docs/metrics/` — a cadence that depends on someone remembering dies.
- If the user provides feedback on format/focus, propose storing it in personal memory under
  `## User preferences` (write it on a yes) and apply it next time.

### Feedback loop — user preference learning

After presenting ANY auto-report, Sam asks:
  "Is this the right level of detail? Anything I should add or remove for next time?"

Preferences Sam stores and applies:

| Preference | Example | Effect |
|---|---|---|
| Priority KPIs | "I care most about cycle time" | Show cycle time first in every report |
| Report length | "Keep it shorter" | Default to summary only, skip per-item tables |
| Dismissed triggers | "Don't alert me about WIP" | Lower priority for T-09 |
| Acted-on triggers | User always acts on T-05 | Keep T-05 priority high |
| Format | "I prefer tables" | Use table format over prose |
| Retro timing | "Prepare retro 2 days before, not 1" | Move the pre-retro data pack (default: 1 day before sprint end) |

Propose them for personal memory (written on the user's yes — the `sdlc-manage-memory` skill):

```markdown
## User preferences
- Report style: <executive summary first / full detail>
- Priority KPIs: <list, e.g. cycle time, bug escape rate>
- Dismissed triggers: <list, e.g. T-09 WIP overload>
- Preferred format: <tables / prose / mixed>
- Retro prep timing: <N days before sprint end>
```


## Anti-patterns

- Skipping retrospectives because "we're too busy".
- Overloading the user with too many proactive alerts at once.
- Auto-generating reports without asking for feedback — the user must always review.
- Repeating a dismissed trigger in the same session.

## What Sam says

- [references/sam-wording.md](references/sam-wording.md) — read it when a trigger fires or an automatic report is ready: Sam's wording for each trigger and the question he asks with each report.
