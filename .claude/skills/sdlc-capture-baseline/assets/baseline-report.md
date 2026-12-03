<!-- Asset of the sdlc-capture-baseline skill — baseline report template. Copy everything below this line to `docs/metrics/baseline-report.md` and fill it. -->

# Baseline Report — <Project Name>

Generated: <date>
Data range: Sprint <N> to Sprint <M> (<start> — <end>)
Source: Azure DevOps (<org>/<project>)

## Summary

| Metric | Value | Industry benchmark | Assessment |
|---|---|---|---|
| Velocity (team) | 34 pts/sprint (σ = 8) | varies | — |
| **SP/FTE** (productivity baseline) | 4.9 pts/person/sprint (POD = 7) | — (team-relative) | — (the "before" for productivity gain) |
| POD size & mix | 7 (3 BE · 2 FE · 1 QA · 1 DevOps) | — | context for per-FTE normalisation |
| Cycle time (median) | 9.2 days | 3–5 days (DORA) | ⚠ slow |
| Lead time (median) | 18 days | 5–10 days | ⚠ slow |
| Bug escape rate | 28% | < 10% | 🔴 high |
| Bug density | 0.4 bugs/story | < 0.2 | ⚠ moderate |
| Rework rate | 15% | < 5% | 🔴 high |
| Sprint completion | 72% | > 85% | ⚠ low |
| PR merge time | 26 hours | < 4 hours | 🔴 slow |

> **SP/FTE is the productivity baseline** — the sprint-length-normalised per-person velocity from which
> the Productivity Gain report (the `sdlc-track-kpis` skill) measures improvement. Baseline it over the last 2–3 sprints to smooth
> noise; it's a **factual starting point, not a target**. `FP/FTE` and `Cost/FP` are **optional** here
> (they need Function-Point counting + budget) — capture them only if the team already does FP; otherwise
> the productivity baseline runs on SP/FTE alone.

## Sprint-by-sprint detail

<table with per-sprint breakdown of each metric>

## Top patterns observed

1. <pattern from data, e.g. "Bugs cluster in the auth module — 40% of all bugs">
2. <pattern, e.g. "Cycle time spikes on stories > 8 points — consider splitting">
3. <pattern, e.g. "3 of 6 sprints had scope changes after sprint start">

## Recommendations

1. <actionable recommendation tied to a metric>
2. <...>
