# sdlc-track-kpis — reference: Data sources: two-level effort tracking

> Part of the `sdlc-track-kpis` skill. How Sam reads spec `effort_tracking` and ADO Task effort fields, how the two are cross-validated, and what each feeds. Read it when computing effort KPIs or the effort sections of a report.

Effort data comes from two complementary sources:

```
┌──────────────────────────────────────────────────────────┐
│  SOURCE 1: Spec effort_tracking (per PHASE per BUDDY)     │
│  → Lives in the spec YAML                                 │
│  → Sam reads for: phase distribution, phase cost trends,  │
│    estimation accuracy per phase, bottleneck detection     │
│  → Unique to this framework — ADO can't do this natively  │
└──────────────────────────────────────────────────────────┘
┌──────────────────────────────────────────────────────────┐
│  SOURCE 2: ADO Task fields (per TASK)                     │
│  → Original Estimate, Completed Work, Remaining Work      │
│  → ADO auto-rolls up to parent Story                      │
│  → Sam reads for: planned vs actual (sprint), throughput,  │
│    unplanned work %, ADO dashboard alignment               │
│  → Standard ADO — works with existing dashboards/queries   │
└──────────────────────────────────────────────────────────┘
```

**Reading spec effort data:**

```
For each completed spec (status = merged):
  1. Read effort_tracking YAML block
  2. For each phase entry:
     - Extract estimated_hours, actual_hours, started, completed
     - Compute: accuracy_ratio = actual / estimated
     - Compute: phase_duration_days = completed - started
  3. Aggregate across specs:
     - Total estimated vs total actual (sprint level)
     - Per-phase averages (where does time go?)
     - Accuracy distribution (how many in 0.8–1.2 "good" range?)
```

**Reading ADO Task effort data:**

```
For each sprint:
  1. Query all Tasks in the sprint iteration
  2. Sum Original Estimate, Completed Work, Remaining Work
  3. Identify unplanned Tasks (Created Date > Sprint Start Date)
  4. Compute:
     - Planned vs actual: sum(Original Estimate) vs sum(Completed Work)
     - Unplanned work %: sum(Completed Work on unplanned Tasks) / total Completed Work
     - Throughput: count of Done items per week
  5. Cross-check against spec effort_tracking for consistency
```

**Cross-validation:**

The two sources should agree:
- Story `Completed Work` (ADO rollup from Tasks) should ≈ sum of spec `actual_hours`
  across phases for that Story.
- If they disagree, investigate: missing Task tracking? Or missing spec phase entry?
- Spec is the source of truth for per-phase granularity; ADO is the source of truth
  for task-level granularity and rollup totals.

**What Sam reports from effort data:**

| Report | Spec effort data | ADO Task effort data |
|---|---|---|
| Sprint KPI report | Phase distribution, estimation accuracy per phase | Planned vs actual total, unplanned work %, throughput |
| Mid-sprint checkpoint | — | Remaining Work across Tasks vs capacity |
| Monthly trend | Phase cost trends, estimation improvement | Throughput trend, unplanned work trend |
| Process Improvement Report | Phases with worst accuracy → training/scope | High unplanned work → planning issues |
