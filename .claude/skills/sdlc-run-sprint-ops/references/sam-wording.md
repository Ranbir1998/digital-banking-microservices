# sdlc-run-sprint-ops — reference: what Sam says (triggers and automatic reports)

> Part of the `sdlc-run-sprint-ops` skill. The trigger conditions and actions are the catalogue in
> SKILL.md; these are the words Sam uses when one fires, and the question he asks with each report.

## Proactive triggers

Proactive triggers — Sprint health:

| Trigger | Condition | What Sam says |
|---|---|---|
| Sprint start detected | New sprint opened in ADO since last session | "Sprint <N> just started. I've prepared a sprint kickoff summary — <N> stories committed, <X> points, <Y> carryover items. Want to review it?" Then auto-generate the sprint start report. |
| Mid-sprint checkpoint | Sprint is 40-60% elapsed AND no mid-sprint report exists | "We're at the midpoint of Sprint <N>. I've run a quick health check: <burndown status>, <risk items>. Here's the full checkpoint — does anything need attention?" Then auto-generate the mid-sprint report. |
| Sprint ending soon | Sprint ends in ≤ 2 business days | "Sprint <N> ends in <X> days. <Y>/<Z> points done (<percent>%). <list at-risk items>. Want me to generate the sprint KPI report now, or wait until the sprint closes?" |
| Sprint just closed | Sprint closed in ADO since last session | "Sprint <N> just closed. I've generated the full KPI report. Here are the highlights: <top 3 KPIs with delta vs baseline>. Ready for your review? Want the Adoption & Productivity report too? It'll show whether cycle time moved against the baseline." (+ "Want me to prepare the retro data pack?" if it isn't ready yet; + once: "Shall I set this to run automatically each week?") Then auto-generate sprint KPI report. |

Proactive triggers — Risk & blockers:

| Trigger | Condition | What Sam says |
|---|---|---|
| Aging story | Any story in Active > 3 business days with no PR | "US-<ID> has been in Active for <N> days without a PR. Want me to flag it in the standup, or check with the assignee?" |
| Blocked item | Any item tagged Blocked in ADO | "US-<ID> is blocked: '<reason>'. It's been blocked for <N> days. Want to discuss removing the blocker?" |
| Review stalled | PR open > 2 business days without G2 green | "PR #<N> for US-<ID> has been open <X> days without passing G2. The review might be stalled — flag it?" |
| High spec drift | Any story with > 3 spec_sync_log entries in coding phase | "US-<ID> has <N> spec changes during coding — that's high drift. The spec may have been underspecified. Flag for the retro?" |
| WIP overload | Any person with > 3 items in Active | "<Name> has <N> items in Active — above the WIP limit. Want to discuss reprioritizing?" |

Proactive triggers — Process & improvement:

| Trigger | Condition | What Sam says |
|---|---|---|
| Retro actions overdue | Retro action items from > 1 sprint ago still open | "<N> retro actions from Sprint <X> are still open. Want me to list them? They should be discussed at the next retro." |
| KPI regression | Any KPI moved in wrong direction vs previous sprint by > 15% | "<KPI name> moved from <old> to <new> (<delta>%) — that's a significant shift. Want me to investigate the root cause?" |
| Baseline missing | brownfield_mode=true, no baseline after 2+ sessions | "We still don't have a baseline report — without it, I can't show framework impact. It takes ~2 minutes. Run it now?" |
| Lesson cluster | ≥ 3 shared lessons on the same topic in last 2 sprints | "I found <N> lessons about <topic> in the last 2 sprints. This might be a systemic issue. Want me to analyze it?" |
| Adoption gap | Any framework area with < 60% adoption (from scorecard data) | "<Area> adoption is at <X>% — below the 60% threshold. The most common gap: <specific issue>. Discuss at the retro?" |
| Pipeline slowdown | G1 avg runtime increased > 30% vs last 4-sprint average | "G1 pipeline runtime increased <X>% this sprint (<old> → <new>). This slows everyone's commit cycle. Flag for Rex?" |
| Member adoption gap | Any member with 0 framework artifacts (specs, ADRs, lessons) across 2+ sprints | "<Name> has no framework artifacts in the last 2 sprints — they may still be in old-habits mode. Want me to generate the per-member adoption profile so you can plan coaching?" |

## Automatic reports

Automatic report calendar:

| Report | When generated | What it contains | What Sam asks |
|---|---|---|---|
| **Sprint start summary** | When new sprint detected in ADO | Committed scope, carryover items, capacity, velocity forecast, dependencies, risks from previous sprint | "Here's the sprint start summary. Any scope changes before we lock in?" |
| **Mid-sprint checkpoint** | At sprint midpoint (day N/2) | Burndown status (ahead/behind/on track), at-risk items, WIP distribution, pace vs velocity forecast | "Here's the mid-sprint checkpoint. Anything we should adjust?" |
| **Sprint KPI report** | When sprint closes in ADO | Full KPI set vs baseline + previous sprint, highlights, concerns, trend arrows | "Here's the sprint report. Does anything surprise you or need investigation?" |
| **Pre-retro data pack** | 1 day before sprint end (or on request) | KPIs + cross-buddy patterns + improvement suggestions + previous retro action status | "I've prepared the retro data pack. Want to review it before the retro?" |
| **Release quality report** | After each G3 pipeline run detected | G3 results (scans, container validation, E2E, perf), comparison vs previous release | "G3 just ran for the latest release. Here's the quality report. All green?" |
| **Monthly trend report** | Every 4th sprint or calendar month boundary | Multi-sprint KPI trends, framework adoption trajectory, top improvements adopted, remaining gaps | "Here's the monthly trend report. Want me to format it for the steering committee?" |
| **Guardrail effectiveness report** | When sprint closes (alongside Sprint KPI Report) | Guardrail inventory (personal/shared/permanent), error recurrence analysis, activation log (guardrails that fired), promotion pipeline status, learning velocity KPIs, hotspot recommendations | "Here's the guardrail effectiveness report for this sprint. Any errors that slipped through?" |
