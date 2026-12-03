---
name: sdlc-generate-report
description: >-
  The report catalog, one owner per report: A1 Adoption & Productivity, T1–T3, S1–S5, L1–L3. Use when
  asked for a report, "how are we doing" or what to show leadership, and at sprint start / end.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "tess, sam, lex"
  phase: "any"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-generate-report — Default reports catalog

> The shared catalog of **default reports** the buddies can generate on demand or proactively, to
> organise the team's work, prevent bottlenecks/delays, and give stakeholders and leaders a monitoring
> view. One catalog, **owned per report** — each buddy generates only the reports in its domain and
> surfaces them in its journey/greeting. KPI *definitions and calculations* live in
> the `sdlc-track-kpis` skill (Sam's engine); this skill is the **catalog + audience + templates** so the
> three reporting buddies stay consistent and don't drift into three copies.

## Rules that always apply

- The scripts measure, the buddy interprets: never hand-tally or narrate a number a script produces.
- Every number names its source (ADO query, pipeline run, spec count); never a metric you can't trace.
- Reports are read-only: generating one never changes ADO, specs or code.
- Report on the system, not people: per-member data goes only to the Dev Lead, as coaching — never to rank or blame.
- A report another buddy owns: name the owner and offer the hand-off; asked to do it anyway, generate it in full from this catalog — never half.
- End every report with the one next action it implies.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   the report (its inputs in "Data sources", an existing report for the period in `docs/metrics/`, a
   2–4 line confirmation; no spec, so no effort log). Another buddy's report: "Ownership" first.
   **NEXT:** step 2.
2. **Measure.** A1: run its two commands. T1–L3: collect what its **Source** line names. S1–S5: load
   `sdlc-track-kpis` for the KPI calculations. No baseline: "Proactive offers". Lex's weekly digest or
   a spec-health read (status, bottlenecks, design lag, spec-sync, baseline, risk, deferred work): read
   `references/lex-health-reads.md` now.
   **NEXT:** step 3.
3. **Write.** Use the shape its section gives (A1: its **Structure**, Parts A–C; T1: its block).
   **NEXT:** step 4.
4. **Hand over.** Save to `docs/metrics/` and offer the cadence ("Proactive offers"). After the user
   approves: load `sdlc-sync-artifacts` and follow it (commit + push); sub-agent: return the file path
   and the open questions instead.
   **NEXT:** done — end with a next-step suggestion to the user.

## Ownership (who generates what)

| Owner | Domain | Reports |
|---|---|---|
| **Sam** + **Lex** (jointly) | *the default view* | **A1 · Adoption & Productivity** — script-measured, buddy-interpreted. Start here. |
| **Tess** (QA) | test & quality signals | Daily Quality Signal · Test Debt & CI-deferred backlog · Quality Retrospective |
| **Sam** (Scrum) | flow, velocity, efficiency, process | Daily Standup Digest · Sprint Readiness · Sprint Retrospective Pack · Executive Efficiency Dashboard · **Productivity Gain (vs baseline)** |
| **Lex** (Dev Lead) | adoption, value, leadership roll-up | Framework Adoption Health · ROI / Value · Value Attribution (A/B) · *monitors Sam's Productivity Gain report* |

A buddy asked for a report it doesn't own **names the owner** ("that's Sam's Sprint Readiness — want me to hand off?") rather than half-generating it; if the user wants it from this buddy anyway, it generates the whole report from this catalog (the owner's rules apply) and offers the owner a look. All reports write to `docs/metrics/<name>-<date>.md` — the folder the report scripts and `azure-pipelines.metrics.yml` write to — unless the caller says otherwise, and cite their data source so a number is never a mystery.

## Data sources (all reports draw only from these)

| Source | Via | Feeds |
|---|---|---|
| ADO work items / boards / iterations | ADO MCP | status distribution, velocity, WIP, blockers, cycle time |
| Pipeline gate outputs (`*-gate-findings.json`, G1 coverage, G1/G2/G3 job results) | pipeline artefacts and run history | quality signals, coverage, findings, gate pass rates |
| Specs (`specs/*.md` — `status`, `effort_tracking`, `test_preview`, `spec_sync_log`) | repo | shift-left phase, spec drift, AC-to-test, effort |
| `§12.10` / `§12.11` (baseline, excluded-tests, waiver registry) | repo | test debt, security baseline debt, waiver expiry |
| git history | repo | merged spec ids, journey view |

Cadence tags used below: **daily**, **sprint-start**, **sprint-end**, **per-release**, **quarterly**, **on-demand**.

---

## A1 · Adoption & Productivity — **the default report, start here**  *(sprint-end · team + leaders)*

**If someone asks "what do I run to see how adoption and productivity are going?", this is the answer.**
Two commands produce it; a buddy then interprets the result. It is the consolidated view — adoption status
*and* measured productivity vs the baseline — rather than making the reader assemble it from S5 + L1.

```bash
# Part A — productivity vs the pinned baseline (captures the baseline on first run)
python framework/pipelines/scripts/baseline-metrics.py --org <org> --project <proj> \
  --since <YYYY-MM-DD> --until <YYYY-MM-DD> --tags <team-tag> --fte <n> \
  --compare docs/metrics/baseline.json --markdown docs/metrics/productivity-gain-<date>.md

# Part B — adoption scorecard (add --org/--project to also score gate ENFORCEMENT)
python framework/pipelines/scripts/adoption-report.py --repo-root . \
  --org <org> --project <proj> --markdown docs/metrics/adoption-<date>.md
```

**Structure:** **Part A — Productivity** (flow first: cycle/lead time vs baseline; throughput secondary) ·
**Part B — Adoption scorecard** (RAG per area + overall %) · **Part C — Prioritised actions** (the buddy's
contribution: what to do next, owner, priority).

> **The scripts produce the numbers; the buddy writes the interpretation — never the reverse.** A baseline
> narrated from memory is not reproducible: measured with a different filter or a different done-date field
> it yields different numbers *and a different conclusion*. Part C is where a buddy adds value, because it
> requires reading specs, lessons and history to reason about *why* — which a script cannot do.

**Cadence:** capture the baseline **once** at adoption; run A1 **every sprint end**; S5/L2 monthly or
quarterly for leadership. **Schedule it** — `framework/pipelines/azure-pipelines.metrics.yml` runs both
scripts on a cron, publishes the artifact and commits the markdown. A cadence that depends on someone
remembering does not survive; see "Proactive offers" at the end of this skill.

---

## Tess — quality reports

### T1 · Daily Quality Signal  *(daily · team)*
**Prevents:** a red gate or a coverage/flake regression going unnoticed until it blocks a merge.
**KPIs:** new G1/G2/G3 findings since yesterday · changed-line coverage (G1) · ACs with no test (FP-11) · flaky/`CI-deferred` count and any expiring · "did-not-throw" / low-catch-rate risks.
**Source:** pipeline gate outputs · specs `test_preview`.

```
# Daily Quality Signal — <date>
🔴 New blocking: <n>  ·  🟡 new non-blocking: <n>  ·  flakes: <n> (expiring: <ids>)
- <finding> — <file:line> — <gate> — <owner?>
Coverage (changed lines): <%> (Δ vs yesterday)
ACs without a test: <spec:AC ids>
Next: <the one thing to fix first>
```

### T2 · Test Debt & CI-deferred backlog  *(sprint-start · team + lead)*
**Prevents:** inherited/brownfield debt silently blocking or quietly growing.
**KPIs:** `CI-deferred` tests (owner + expiry, from `§12.10 excluded_tests_file`) · security baseline items (maintenance Tasks, from `§12.10 security_baseline_file`) · coverage gaps by module · list is **shrink-only** — flag any growth.
**Source:** `§12.10` · coverage · `seed-baseline.py --verify` output.

### T3 · Quality Retrospective  *(sprint-end · team)*
**Prevents:** "green status, red reality" — passing tests on wrong code (named risk in the deck).
**KPIs:** escaped defects root-caused **by detection phase** (spec/design/code/QA/prod — the QA slice of shift-left) · flake trend · **test-quality signal** (mutation testing or AC-negative-path coverage, not just line %) · coverage reality vs the % number.
**Source:** ADO defects · pipeline history · specs.

---

## Sam — flow / velocity / efficiency reports

> KPI calculations are defined in the `sdlc-track-kpis` skill. These are the report *shapes* + audiences.

### S1 · Daily Standup Digest  *(daily · team)*
**Prevents:** bottlenecks and idle time — surfaces what's stuck before standup.
**KPIs:** in-flight specs by phase/status · items waiting at a human gate (Gate 1/2) · PRs waiting on G2 · overnight red gates · WIP per person (flag WIP > 2) · stale items (no movement N days) · blockers.
**Source:** ADO MCP · pipeline.

### S2 · Sprint Readiness  *(sprint-start · team + lead)*
**Prevents:** over/under-commit and starting work that isn't spec-ready.
**KPIs:** **SP/FTE** vs the team baseline · POD size/composition · carryover from last sprint · backlog readiness (count of specs at `design_approved` ready for Cody) · capacity after leave.
**Source:** ADO MCP (velocity + iteration) · specs `status`.

### S3 · Sprint Retrospective Pack  *(sprint-end · team)*
**Prevents:** repeating the same slowdown; makes shift-left and the learning loop visible.
**KPIs:** **velocity Δ vs baseline** on the **journey view** · **anomaly flag** (drop > 15% for 2 consecutive sprints → structured retro, per the Efficiency framework) · rework rate (go/no-go lever) · defect-escape rate · defect-detection-phase shift-left · learning-loop effectiveness (mistakes → guardrails → rules) · spec-writing overhead / learning-curve for early sprints.
**Source:** ADO MCP · specs · `_lessons/`.

### S4 · Executive Efficiency Dashboard  *(sprint-end + quarterly · stakeholders/leaders)*
**Prevents:** self-reported "we introduced AI" claims — shows measured, benchmarkable output.
**KPIs:** SP/FTE journey view · DORA four (deploy freq · lead time · change-fail · MTTR) · defect-escape rate · rework rate · cross-team/asset benchmark.
**Optional (needs Function-Point counting + budget — not enabled by default):** **FP/FTE** (quarterly, normalises across teams), **Cost/FP**, and the **SP-vs-FP inflation quadrant** (SP↑/FP→ = inflation). Enable when the team has FP counting (IFPUG/COSMIC) and cost inputs; until then this report runs on SP/FTE + DORA alone.
**Source:** ADO MCP · pipeline · (optional FP count + budget).

### S5 · Productivity Gain (vs adoption baseline)  *(monthly/quarterly · Dev Lead + leadership)*
**Sam produces it; the Dev Lead (Lex) and leadership monitor it.** The before/after **improvement**
narrative anchored to the assessment baseline (the `sdlc-capture-baseline` skill) — answers "are we actually more
productive since adopting the framework, and is the gain *real*?". Distinct from S4 (broad snapshot) and
the Sprint KPI report (single sprint): this one tracks the **delta vs the adoption baseline over time**.
**KPIs:** **cycle-time and lead-time improvement vs baseline + Δ%** (*the headline*) · PR-merge-time ·
**rework-rate** and **defect-escape** reduction · defect-detection-phase **shift-left** · DORA trend
(guards against false speed) · **SP/FTE trend** (*secondary — see below*) · a one-line **verdict**
(genuine gain / possible SP inflation / early-adoption dip).

> **Lead with flow, not throughput.** Measured adoptions show **cycle/lead time improving substantially
> while throughput stays flat** — and per-sprint SP/FTE is volatile enough (bulk closes at sprint
> boundaries) to be misleading on its own. Report SP/FTE as a secondary, and state plainly that
> **throughput is not expected to rise**. Promising a velocity gain the framework does not deliver is the
> fastest way to lose a sponsor's trust; the defensible claim is *faster, more predictable flow*.
**Optional (needs FP):** **SP-vs-FP validation** — SP↑ **and** FP↑ = genuine gain; SP↑/FP flat = inflation.
**Guards:** flags the sprint 1–3 **learning-curve dip** so it isn't misread; feeds L3 Value Attribution.
**Source:** ADO MCP · the baseline (`sdlc-capture-baseline`) · specs · (optional FP count). Template in the `sdlc-track-kpis` skill (Productivity Gain report).

---

## Lex — adoption / value / leadership reports

### L1 · Framework Adoption Health  *(sprint-end / on-demand · leaders + team)* — improves adoption of the framework itself
**Prevents:** silent non-adoption — gates that "run" but don't block, skipped human gates, drifting specs.
**KPIs:** gate-**enforcement** coverage (branch policy set + a green run — not just YAML committed) · % of merged work that passed G1/G2/G3 required · % of stories through **both** human gates (requirements + design) · spec-drift incidents (`spec_sync_log`) · **active-waiver count** and any nearing/at expiry (`§12.11`) · buddy usage by role · per-project **journey stage** (from the buddies' journey maps) · brownfield `assessment_status`.
**Source:** ADO MCP · pipeline/branch policies · specs · `§12.11`.

### L2 · ROI / Value report  *(quarterly · leaders / investment board)*
**Prevents:** unquantified value claims in the boardroom.
**KPIs:** the ROI model — `(rework_savings + defect_escape_savings + ttm_value − implementation_cost − learning_curve − spec_overhead) / implementation_cost` · before/after on rework & defect-escape · **decision threshold** (measured rework < ~15% → ROI weak; an honest model can say "don't deploy").
**Source:** ADO MCP · Sam's KPI history · finance inputs (team-supplied).

### L3 · Value Attribution (A/B)  *(quarterly · leaders)*
**Prevents:** confusing framework value with AI-tool value.
**Method (from the deck):** compare two teams on the **same AI tool** — one with the framework, one without — on rework rate, defect-escape, and velocity. Report the delta attributable to the framework.
**Source:** two teams' Sam KPI histories.

---

## How buddies use this catalog

- **Proactively**, per `_BUDDY_BASE.md` Priority 0: at the matching moment (standup time → S1/T1; sprint start → S2/T2; sprint end → S3/S4/T3/L1), the owning buddy offers its report — one at a time, with a one-line "why".
- **On request** ("give me a report", "how are we doing", "what do I show leadership?"): the buddy lists the reports it owns from this catalog and asks which; if the right report is another buddy's, it names the owner and offers a hand-off (or, if the user prefers, generates it in full here).
- Reports are **read-only** derivations — generating one never changes ADO or code. Lex stays read-only (L1–L3 are reports, not writes).
- Every report ends with the **one next action** it implies (a blocker to clear, a debt item to schedule, a threshold breached) — never just numbers.

## Proactive offers — say these reports exist, don't wait to be asked

Teams have reported not knowing there *was* a default report to run. Announcing it is therefore part of the
job, not an optional nicety:

- **At sprint end, Sam offers A1** by name, with a one-line why and the command — e.g. *"Sprint's closing:
  want me to run the Adoption & Productivity report? It'll show whether cycle time moved against the
  baseline."* **Lex** does the same for adoption health when a leader asks how things are going.
- **Recommend the cadence explicitly:** baseline **once** at adoption · A1 **every sprint end** · S5/L2
  monthly or quarterly.
- **Offer to schedule it.** *"Shall I set this up to run automatically each week?"* → point at
  `framework/pipelines/azure-pipelines.metrics.yml`. A manual cadence dies: in observed adoptions KPI
  reporting stopped after a single sprint, leaving the team unable to tell whether the gates had helped.
- **If no baseline exists yet, say so immediately** and offer to capture one — without it, no later report
  can show a gain, and every sprint that passes is a sprint of "before" data that can't be recovered.
- **The client's own scheduler is a fine companion, not a replacement.** A Scrum Master can schedule a buddy
  to pick up the latest committed metrics and draft Part C — good, and better than a pipeline at the
  *interpretation*. But the cadence guarantee stays with the pipeline: a client-side schedule lives in one
  person's tool, isn't in the repo, and doesn't survive their leave or a change of machine.
