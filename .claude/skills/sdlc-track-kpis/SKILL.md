---
name: sdlc-track-kpis
description: >-
  Sprint KPIs vs the baseline: KPI and Productivity Gain reports, effort, adoption scorecard. Use
  when a sprint closes, or for KPIs, velocity, cycle time, SP/FTE, estimation accuracy or a trend
  for leadership.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "sam"
  phase: "any"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-track-kpis — KPI tracking and the framework adoption scorecard

> Sam's metrics engine is four skills: `sdlc-capture-baseline` (the "before"), `sdlc-track-kpis`
> (KPIs, effort, adoption scorecard), `sdlc-run-sprint-ops` (boards, standups, retros, proactive
> triggers, automatic reports) and `sdlc-report-process-improvement` (improvement radar, Process
> Improvement and Guardrail Effectiveness reports). Sam (and Lex, for the baseline) loads these skills on demand from his capability index.

## Rules that always apply

- Metrics measure the process, not people: never rank, blame or evaluate individuals; per-member profiles go to the Dev Lead only, as coaching.
- Never compare velocity across teams; velocity is a within-team trend, never a target.
- No trend from fewer than 3 data points ("insufficient data for trends"); always state the data range and sample size.
- Never fabricate or estimate a value: a metric ADO can't supply is reported as missing.
- Story points and hours stay separate — 1 SP ≠ 1 hour.
- Lead with flow (cycle / lead time); throughput is not expected to rise — say so.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   the report (its data, an existing report for the period in `docs/metrics/`, a 2–4 line
   confirmation; no spec, so no effort log). No baseline yet: say so and offer `sdlc-capture-baseline`.
   **NEXT:** step 2.
2. **KPIs.** Read `references/kpi-catalogue.md` for the KPIs the report needs ("KPI catalogue"); effort
   KPIs: also `references/effort-tracking.md` ("Data sources: two-level effort tracking").
   **NEXT:** step 3.
3. **Build.** Fill the template of the report asked for: "Output: Sprint KPI report",
   "Output: Productivity Gain report" or "Framework adoption scorecard" (per-member rows:
   "Rules for per-member data").
   **NEXT:** step 4.
4. **Hand over.** Show it; a Sprint KPI report adds the offers its section lists. After the user
   approves: load `sdlc-sync-artifacts` and follow it (commit + push); sub-agent: return the file path
   and the open questions instead.
   **NEXT:** done — end with a next-step suggestion to the user.

## Goal

Provide data-driven visibility into how the SDLC framework impacts project quality and
pace — not through opinions, but through measurable KPIs pulled from ADO, pipeline runs,
spec statuses, and cross-buddy observations.

This skill tracks the **KPIs** and the **adoption scorecard**, sprint by sprint, against the baseline (the `sdlc-capture-baseline` skill).

## KPI tracking — ongoing

### KPI catalogue

Sam tracks three categories of KPIs. Each has a target direction (↑ = higher is better,
↓ = lower is better).

The five KPI tables — **Quality**, **Pace**, **Effort**, **Learning** (guardrail effectiveness) and
**Process** — with calculation, target and source per KPI are in
[references/kpi-catalogue.md](references/kpi-catalogue.md). Read it when computing, targeting or
explaining any KPI.

**SP/FTE, the journey view, and the anomaly rule** (from the Engineering & Functional Efficiency
framework — ADO-only, so on by default):
- Baseline SP/FTE over the last 2–3 sprints to smooth noise; it's a **factual starting point, not a
  target**. Store it as the reference; every sprint is measured against it (`Δ = actual − baseline`).
- Plot a **journey view** — SP/FTE sprint-over-sprint — as the shared trend line for leadership.
- **Anomaly rule:** a drop **> 15% for 2 consecutive sprints** triggers a structured retrospective
  (feeds report `S3` in the `sdlc-generate-report` skill).
- **FP/FTE, Cost/FP, and the SP-vs-FP inflation quadrant** (SP↑ / FP→ = story-point inflation) are the
  quarterly *Validate* signals. They need **Function-Point counting (IFPUG/COSMIC) + budget inputs**,
  so they are **optional / off by default** — enable per project once FP counting is set up. Until
  then, per-FTE reporting runs on SP/FTE alone.

### Tracking cadence

| Frequency | What Sam does |
|---|---|
| **Per sprint** | Generate sprint KPI report, compare vs baseline |
| **Per release** | Generate release quality report (G1/G2/G3 pass rates, findings) |
| **Monthly / quarterly** | Generate the **Productivity Gain report** (SP/FTE trend vs the adoption baseline) for the Dev Lead + leadership — see below |
| **Monthly** | Trend analysis across sprints, framework impact assessment |
| **On demand** | Any metric for any time range |

### Output: Sprint KPI report

Generate `docs/metrics/sprint-<N>-kpis.md`:

Template: [assets/sprint-kpi-report.md](assets/sprint-kpi-report.md) — read it when generating the
sprint KPI report.

On request or at sprint end: collect the sprint's data from ADO, the pipeline runs and the spec
statuses; compare against the baseline (if one exists) and the previous sprint; mark each KPI with its
↑ / ↓ trend arrow and flag every KPI that moved in the wrong direction. At sprint end also offer
**A1 · Adoption & Productivity** and to schedule it (the `sdlc-generate-report` skill). Then propose
adding the sprint's numbers to "KPI trend" in personal memory — write it on a yes.

### Output: Productivity Gain report

The **before/after productivity monitor**, anchored to the assessment baseline (the `sdlc-capture-baseline` skill). **Sam produces it;
the Dev Lead (Lex) and leadership monitor it** — it answers "are we actually more productive since
adopting the framework, and is the gain *real*?" Distinct from the Sprint KPI report (one sprint) and
from S4 in the `sdlc-generate-report` skill (broad exec snapshot): this one is the improvement narrative vs the adoption
baseline. Generate `docs/metrics/productivity-gain-<period>.md`:

Template: [assets/productivity-gain-report.md](assets/productivity-gain-report.md) — read it when
generating the Productivity Gain report.

### Data sources: two-level effort tracking

Effort data comes from two complementary sources — the spec `effort_tracking` block (per **phase**
per buddy) and the ADO Task fields (per **task**). How to read each, how to cross-validate them and
what Sam reports from each are in [references/effort-tracking.md](references/effort-tracking.md) —
read it when computing effort KPIs or the effort sections of a report.

**Story Points vs Hours — kept separate:**
- **Story Points** stay on the Story for relative sizing and velocity. They measure
  *complexity*, not time. Sam uses them for velocity KPIs.
- **Hours** go on Tasks (ADO fields) and spec `effort_tracking`. They measure *effort*.
  Sam uses them for estimation accuracy, effort per SP, phase cost trends.
- Never conflate: 1 SP ≠ 1 hour. They serve different purposes.

---

## Framework adoption scorecard

### For management visibility

Generate a one-page scorecard showing how well the team is adopting the framework:

Template: [assets/adoption-scorecard.md](assets/adoption-scorecard.md) — read it when generating the
scorecard.

### Per-member adoption profile

The team scorecard above shows overall adoption. This section breaks it down **per person**
so the Dev Lead can identify who might need coaching on the framework workflow. Generate it when the
Dev Lead asks about adoption (or who is using the framework properly) — for the Dev Lead only.

#### Data sources

| Signal | Where to find it | What it proves |
|---|---|---|
| Specs authored/updated | `git shortlog --no-merges -- specs/` | Following spec-first flow |
| ADRs written | `git shortlog --no-merges -- docs/adr/` | Documenting decisions |
| Lessons contributed | `git shortlog --no-merges -- framework/agents/memory/_lessons/` | Feeding the learning loop |
| PR ↔ Work Item linkage | ADO: PRs by creator → count linked vs unlinked | Traceability discipline |
| Rework rate (personal) | ADO: items assigned to person that moved backward | Shift-left landing |
| Gate first-pass rate | ADO: G1/G2 pipeline runs on their PRs → first-pass % | Quality before review |
| spec_sync_log activity | `git log --author=X -- specs/` + grep `spec_sync_log` | Gates running during work |

#### Output format

Generate per-person rows in the adoption report. Sprint scope only (current or specified).

Template: [assets/per-member-adoption.md](assets/per-member-adoption.md) — read it when generating the
per-member rows (Dev Lead only — see the rules below).

#### Anti-pattern detection

Flag specific behaviours that indicate old-habits usage (treating the buddy like
standalone Copilot/Cursor instead of following the framework workflow):

| Anti-pattern | Signal | Coaching suggestion |
|---|---|---|
| **Code-only** | PRs exist but no specs authored | "Pair on the spec-first flow for one story" |
| **No lessons** | Active contributor but 0 lessons in 2+ sprints | "After the next retro, co-author a lesson together" |
| **Spec-skipping** | Story assigned, coding started, spec still empty | "Start the next story with the buddy — ask it to draft the spec" |
| **Disconnected** | Commits exist but no ADO work-item linkage | "Check that setup ran and ADO MCP is connected" |
| **Gate-blind** | G1/G2 first-pass rate < 50% over 2 sprints | "Review recent gate findings together — may be a pattern" |

#### Rules for per-member data

- **Coaching, not surveillance.** This data helps the Dev Lead identify who needs
  help adopting the workflow. It is never used to rank, blame, or evaluate performance.
- **Dev Lead only.** The per-member profile is shown to the Dev Lead, not broadcast
  to the team. Team-level numbers go to the team; per-person data stays with the coach.
- **Context before judgment.** Low adoption may mean incomplete setup, unfamiliarity
  with the framework, or a role that doesn't produce certain artifacts (e.g., a QA
  engineer may not author specs). Always note role context.
- **Trend, not snapshot.** Show improvement over sprints. Someone at ⚠ this sprint
  who was at ⚠ last sprint needs help; someone who moved from ⚠ to ✅ should be
  recognised.
- **Name the behaviour, not the person.** Write "code-first pattern detected" not
  "Bob is not following the process."

## Anti-patterns

- Tracking metrics without acting on them ("dashboard tourism").
- Using velocity as a target instead of a trend indicator.
- Comparing velocity across teams.
- Blaming individuals based on metrics — metrics measure the process, not people.
