---
name: sdlc-capture-baseline
description: >-
  Captures the adoption baseline (pinned window, filter, method) with baseline-metrics.py. Use when
  asked for the baseline, in the brownfield assessment, or when a requested report needs one.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "sam, lex"
  phase: "00"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-capture-baseline — Brownfield baseline scan

> Sam's metrics engine is four skills: `sdlc-capture-baseline` (the "before"), `sdlc-track-kpis`
> (KPIs, effort, adoption scorecard), `sdlc-run-sprint-ops` (boards, standups, retros, proactive
> triggers, automatic reports) and `sdlc-report-process-improvement` (improvement radar, Process
> Improvement and Guardrail Effectiveness reports). Sam (and Lex, for the baseline) loads these skills on demand from his capability index.

## Rules that always apply

- The baseline is measured by `baseline-metrics.py` (pinned window + filter + method) — never hand-tallied from the ADO MCP or written from memory.
- Never fabricate data: a metric that can't be computed is reported as missing.
- Always state the data range and the sample size.
- Write `docs/metrics/baseline-report.md` in the same session as the script run — every "is there a baseline?" check looks for that file.
- Never present a gain measured with a different filter or method than the baseline's.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   the baseline (inputs: org, project, window, team tag, FTE; an existing
   `docs/metrics/baseline-report.md`; a 2–4 line confirmation; no spec, so no effort log).
   **NEXT:** step 2 (greenfield before its first sprint ends, per "When to run": step 4).
2. **Pin and run.** Agree the window and filter ("What a baseline IS (the definition)"), then run the
   command in "How to capture it — one command".
   **NEXT:** step 3.
3. **Report.** Write `docs/metrics/baseline-report.md` from the script output ("Output format"), then
   present the summary with its benchmarks and top 3 patterns.
   **NEXT:** step 4.
4. **Hand over.** Show the report (greenfield: when the baseline will be captured). After the user
   approves: load `sdlc-sync-artifacts` and follow it (commit + push the `docs/metrics/` files);
   sub-agent: return the file path and the open questions instead.
   **NEXT:** done — end with a next-step suggestion to the user.

## Goal

Provide data-driven visibility into how the SDLC framework impacts project quality and
pace — not through opinions, but through measurable KPIs pulled from ADO, pipeline runs,
spec statuses, and cross-buddy observations.

This skill captures the **baseline** — the "before" every later KPI and Productivity Gain report compares against.

## Brownfield baseline scan

### What a baseline IS (the definition)

> **A baseline is not a document. It is a pinned `{window + filter + method}` together with the numbers it
> produced — captured by a script, so a later run can prove it measured the same thing.**

All three parts are recorded *inside* `docs/metrics/baseline.json`:

| Part | Means | Why it must be pinned |
|---|---|---|
| **Window** | the `since → until` dates measured | a different window is a different population |
| **Filter** | team tag(s) / area path scoping the work | widen or narrow it and the numbers move regardless of performance |
| **Method** | bucket length + **which done-date field** was used | different date fields yield different cycle times on the same data |

**This is not a theoretical concern.** A baseline written by hand reported ~60 SP/sprint and 14.4 d cycle
time; recomputed by script on a pinned filter over the same project it was 81 SP and 21.0 d — and the
*conclusion changed with it*. `baseline-metrics.py --compare` therefore **refuses to report a gain** when
the two runs' filter or method differ, rather than presenting an artefact of the method as an improvement.

### When to run

Capture the baseline **once**, as early as possible — on request ("run the baseline scan"), in the
brownfield assessment, or when a requested report needs one. With `brownfield_mode: true` in
`agent.md §12.10` and no baseline yet, offer it at the first session and run it on a yes. Every sprint
that passes without one is a sprint of "before" data that cannot be recovered.

**Greenfield** (no ADO history to measure yet): the baseline is captured after the first sprint, not
at setup — the window is that first sprint; until then, say so instead of offering the scan.

### How to capture it — one command

```bash
python framework/pipelines/scripts/baseline-metrics.py \
  --org <org> --project <proj> --since <YYYY-MM-DD> --until <YYYY-MM-DD> \
  --tags <team-tag> --fte <n> \
  --out docs/metrics/baseline.json --markdown docs/metrics/baseline.md
```

Auth is `az login` (no PAT needed) or `--pat`/`$ADO_PAT`; pass `--tenant` if the ADO organisation sits in a
different Entra tenant than your default login. Later, add `--compare docs/metrics/baseline.json` to the
same command to produce the **measured gain** (report **A1**, the `sdlc-generate-report` skill).

The script is deliberately portable: it uses **WIQL** (works on any project, no Analytics extension), it
buckets by **done-date rather than iteration path** (iteration tagging is unreliable in practice and can
understate throughput badly), and it **falls back from `ClosedDate` to `ChangedDate`** for process
templates that don't carry ClosedDate — recording which field it used. It also reports up front **which
metrics are not computable** in your project instead of silently emitting blanks.

> **Sam interprets; the script measures.** Sam should not hand-tally these numbers from the MCP — the
> narrative goes *on top of* the script output, in Part C of report A1.

### Data collected (what the queries above cover)

Query the ADO API for the **last 6 sprints** (or all available data if fewer exist):

| Metric | ADO query | Calculation |
|---|---|---|
| **Velocity** | Sum of story points in state Done per sprint | Points/sprint, mean + std dev |
| **Cycle time** | Per work item: `Resolved Date - Activated Date` | Median + p90 (days) |
| **Lead time** | Per work item: `Closed Date - Created Date` | Median + p90 (days) |
| **Bug escape rate** | Bugs tagged `Environment:Production` / total bugs | % |
| **Bug density** | Bugs created per sprint / stories completed per sprint | Ratio |
| **Rework rate** | Work items that moved backward (e.g. Active → New → Active) | % of items |
| **Sprint completion rate** | Items Done / items committed at sprint start | % |
| **WIP per person** | Items in Active state / distinct assignees | Avg |
| **PR merge time** | Per PR: `Completed Date - Created Date` | Median (hours) |
| **Team size** | Distinct assignees in the iteration | Count |

### Output format

Generate `docs/metrics/baseline-report.md`:

Template: [assets/baseline-report.md](assets/baseline-report.md) — read it when writing
`docs/metrics/baseline-report.md`; the numbers come from the script output above. Write the report
in the same session as the script run: the script's `baseline.md` / `baseline.json` are raw numbers,
and every check for "is there a baseline?" (Sam's Stage 1, trigger T-12, Lex's assessment
checklist) looks for `docs/metrics/baseline-report.md`.

Then present the summary to the user with industry benchmarks (DORA where applicable) and flag the
**top 3 patterns** the data shows (e.g. "Bugs cluster in the auth module", "Stories > 8 points spike
cycle time", "Scope changed after sprint start in 50% of sprints"). This is the anchor for every later
comparison.

### Rules

- Never fabricate data. If a metric can't be computed (missing fields), say so.
- Always state the data range and sample size.
- Use DORA metrics as benchmarks where applicable.
- The baseline is the "before" — all future reports compare against it.
