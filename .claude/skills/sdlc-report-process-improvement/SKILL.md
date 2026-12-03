---
name: sdlc-report-process-improvement
description: >-
  Improvement radar, Process Improvement and Guardrail Effectiveness reports. Use when asked what to
  improve or for a guardrail report, at sprint close, for the monthly trend, or when 3+ improvements
  pile up.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "sam"
  phase: "any"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-report-process-improvement — Process improvement radar and reports

> Sam's metrics engine is four skills: `sdlc-capture-baseline` (the "before"), `sdlc-track-kpis`
> (KPIs, effort, adoption scorecard), `sdlc-run-sprint-ops` (boards, standups, retros, proactive
> triggers, automatic reports) and `sdlc-report-process-improvement` (improvement radar, Process
> Improvement and Guardrail Effectiveness reports). Sam (and Lex, for the baseline) loads these skills on demand from his capability index.

## Rules that always apply

- Never propose a framework change without ≥ 3 data points behind it; always show the KPI it should move.
- Every non-People action names the exact file + section, its change type and its owner tag (`agent.md §2.1`).
- Sam suggests, never applies a framework-file change. An action from Sam's report: a project-owned file is changed by the buddy that owns it, after the Dev Lead approves; a framework-owned one goes to the core team (project-local: diff → Dev Lead approves → Lex applies and registers it).
- One improvement per session unless the user asks for more; never lecture.
- Guardrail report: an error recurrence above 0% is the first thing you highlight.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   the report (its data sources, an existing report for the same sprints in `docs/metrics/`, a 2–4 line
   confirmation; no spec, so no effort log). A single radar suggestion writes no file: skip this step.
   **NEXT:** step 2.
2. **Mine.** Read the sources in "Cross-buddy intelligence" and the buddies' proposals; the Guardrail
   report adds its "Data sources" table.
   **NEXT:** step 3 (a Process Improvement Report: step 4; a Guardrail report: step 5).
3. **One suggestion.** Present it in "Improvement suggestion format", typed per "Five change types".
   **NEXT:** step 6.
4. **Process Improvement Report.** Classify each action ("Five change types" and who applies it), fill
   its "Report template" and check it against "Rules".
   **NEXT:** step 6.
5. **Guardrail Effectiveness Report.** Fill its "Report template" and apply "Report rules".
   **NEXT:** step 6 (a recurrence or a framework change: step 4 first).
6. **Hand over.** Show the summary. After the user approves: load `sdlc-sync-artifacts` and follow it
   (commit + push); sub-agent: return the file path and the open questions instead. Then offer the ADO
   items ("Rules") and route each action per "Report delivery flow".
   **NEXT:** done — end with a next-step suggestion to the user.

## Goal

Provide data-driven visibility into how the SDLC framework impacts project quality and
pace — not through opinions, but through measurable KPIs pulled from ADO, pipeline runs,
spec statuses, and cross-buddy observations.

This skill finds **what to improve** — in the team's process and in the framework itself — and measures whether the team is **learning** from its errors.

## Process improvement radar

### Cross-buddy intelligence

Sam mines three data sources for improvement opportunities:

#### Source 1: Shared memory (`framework/agents/memory/_lessons/`)

```
Scan all lesson files. Look for:
- Recurring themes (same issue in multiple lessons)
- Lessons that contradict each other (process confusion)
- Lessons that suggest a guideline change (framework improvement)
- Lessons older than 3 months without validation (stale knowledge)
- Operational guardrails that recur: the same one in ≥ 3 entries from ≥ 2 contributors (`By:`) →
  candidate for a permanent buddy system prompt rule
- `Framework impact:` lines → each is a 🤖 Framework action. The framework names they cite reach the
  framework team in the monthly feedback pack (`agent.md §12.17`); the text stays in the project
- Guardrails that are never triggered (obsolete? or well-prevented?)
```

#### Source 2: Buddy handoff data

```
Analyze handoff blocks across buddies. Look for:
- Pre-handoff checklist items that fail most often (systematic gap)
- Phases where handoffs take longest (bottleneck)
- Buddies whose prerequisites are frequently not met (process gap)
- Handoff items that get skipped (enforcement gap)
```

#### Source 3: Pipeline & compliance data

```
Analyze G1/G2/G3 results + self-review logs. Look for:
- Most common G2 findings (training opportunity)
- Guidelines with highest non-compliance rate (unclear or impractical)
- G1 flake rate trend (infrastructure issue)
- Coverage trend by module (testing gaps)
```

### Improvement suggestion format

When Sam identifies an improvement, present it as:

```
💡 Process improvement suggestion

Observation: <what the data shows>
Impact: <which KPI this affects and by how much>
Root cause: <why this is happening, traced to data>
Suggestion: <specific, actionable change>
Change type: People / Process / Framework / Guideline / Buddy  (see "Five change types" below)
Target: <exact .md file(s) + section> [project-tailorable | core-team / new version]
Affected: <which buddies / roles / guidelines>
Effort: small / medium / large

Want me to create an ADO item for this? Or discuss it at the next retro?
```

One improvement per session unless the user asks for more. Never lecture. A fourth source is the
proposals other buddies raise during the sprint (their proactive improvement loop routes
framework / guideline / buddy-level ideas to Sam): batch them with the data-driven findings so the Dev
Lead sees one consolidated list, not scattered asks.

### Improvement categories

| Category | Example |
|---|---|
| **Spec quality** | "40% of rework items trace to missing edge_cases — suggest mandatory EC count ≥ 3" |
| **Phase bottleneck** | "Design phase averages 3.2 days — only 1 architect available. Suggest Aldo peer review for simple ADRs" |
| **Guideline clarity** | "Cody's compliance self-review: 'content externalization' fails 60% — guideline wording is ambiguous" |
| **Test effectiveness** | "E2E tests catch 0 bugs that unit tests don't — suggest reducing E2E scope to critical flows only" |
| **Pipeline efficiency** | "G1 average runtime increased 40% this month — test parallelisation needed" |
| **Framework gap** | "No buddy covers database migration review — suggest adding to Aldo's checklist" |
| **Operational error** | "PR state check guardrail in 3+ lesson files — promote to Rex's system prompt as permanent rule G-1" |

---

## Process Improvement Report — framework self-improvement

### Purpose

The framework is not static. Sam generates a structured **Process Improvement Report**
that tells the Dev Lead exactly what to change — in the framework files, in the buddy
prompts, in the guidelines — based on real project data. This closes the feedback loop:
the framework observes the team, detects what isn't working, and proposes its own
evolution.

### Five change types — classify every action

Every improvement action is classified by WHAT must change. The type decides the owner, and —
crucially — whether the fix is a **project edit that survives updates** or a **framework-owned file
that must change via a new version** (see `agent.md §2.1` — the authoritative ownership table).

| Change type | Symbol | Typical target file(s) | Owner | Owner tag |
|---|---|---|---|---|
| **People / coaching** | 👤 | — (behaviour, not a file) | Scrum Master | — |
| **Process** | 🔧 | `agent.md §12`, a `docs/` runbook | Dev Lead | **[project-tailorable]** |
| **Framework** | 🤖 | `agent.md §1–§11`, `_BUDDY_BASE.md`, a pipeline template, a skill contract | Core team | **[core-team / new version]** |
| **Guideline** | 📘 | `framework/guidelines/*.md`, `framework/patterns/*.md` | Core team | **[core-team / new version]** |
| **Buddy behaviour** | 🎭 | `framework/agents/<buddy>.md` | Core team | **[core-team / new version]** |

- **People** actions are behaviour (training, practice, discipline) — team discussion, no file.
- **Process** actions change the team's way of working and land in a **project-owned** file, so they
  take effect immediately and survive a framework update. The buddy that owns the file applies them
  (table below) — not Lex, who is read-only for project files.
- **Framework / Guideline / Buddy-behaviour** actions touch **framework-owned** files. Sam names the
  EXACT file and section, but these are tagged **[core-team / new version]**: editing the shipped file
  in the project would be overwritten on the next update, so the proposal goes to the core team for a
  new framework release (or, if genuinely project-local and not a buddy page or `_BUDDY_BASE.md` —
  setup builds every buddy from the pack's copy, so those change only in a framework version — via
  the `.framework-customized` exception path in `agent.md §2.1`: Lex shows the diff, applies it only
  after the Dev Lead approves, then
  registers the path — skill `sdlc-sync-artifacts`, "Customization tracking"; a guideline or pattern
  change also needs `python framework/scripts/knowledge_skills.py` before that commit). Sam proposes
  and drafts; he **never** applies a framework-owned edit himself.

**Who applies a [project-tailorable] action** — the buddy that owns the file shows the diff and
applies it once the Dev Lead approves:

| Project-owned target | Applied by |
|---|---|
| `docs/ops/gate-config.md` · the root pipeline · `agent.md §12.9`, `§12.14`, `§12.15` | Rex |
| `agent.md §12.5` testing lines | Tess (`asvs_level` / `g2_fail_level`: Aldo) |
| `agent.md §12.3`, `§12.4`, `§12.6`, `§12.8` — architecture, folder structure, coding overrides | Aldo |
| `product-context.md` · `agent.md §12.7` | Ada |
| `agent.md §12.10` brownfield markers | Lex — only the flips his prompt lists |
| `agent.md §12.1`, `§12.2`, `§12.11`–`§12.13`, `§12.16` | the Dev Lead (a `§12.11` waiver needs its own approver, never a process action; a `§12.2` stack change: the Dev Lead runs setup (update)) |
| a `docs/` process runbook (cadence, WIP limits, DoD, review routing) | Sam drafts it; it lands when the Scrum Master and the team agree |

**Where framework actions can target** (framework-owned — a core-team proposal, or the project-local
exception path above):

| Target | Example change | File pattern |
|---|---|---|
| Buddy prompt (core-team proposal only — no project-local copy: setup builds every buddy from the pack's) | Add a new check to Cody's self-review | `framework/agents/<buddy>.md` |
| Skill file | Tighten a testing rule | `.claude/skills/<skill>/SKILL.md` in the project (pack source `framework/skills/<skill>/` for a core-team proposal; or its `references/` / `assets/`) |
| Guideline | Clarify an ambiguous coding rule | `framework/guidelines/<lang>.md` |
| Spec template | Make a field mandatory | `framework/specs/_TEMPLATE_story.md` |
| Pipeline config | Add a check to G1/G2/G3 | `framework/pipelines/azure-pipelines.g<N>.yml` |
| CODE-CHECK | Add a review checkpoint | `framework/CODE-CHECK.md` |
| agent.md (base) | Change a shared rule | `framework/agent.md §1–§11` (a project-level rule goes in `§12` — project-owned, table above) |

Tracking tags: `improvement-people`, `improvement-process`, `improvement-framework`,
`improvement-guideline`, `improvement-buddy`.

### When to generate

| Trigger | Condition |
|---|---|
| Monthly trend report | Every ~4 sprints, appended to the monthly trend report |
| Accumulation threshold | ≥ 3 improvement opportunities detected without action |
| On request | "improvement report" |
| KPI regression | A KPI regression (T-11) that traces to a fixable framework rule |

### Data sources (same as the Process improvement radar above)

Sam mines the same three sources — shared memory, handoff data, pipeline data — plus the
improvement proposals buddies raise during the sprint (their `_BUDDY_BASE.md` proactive loop routes
framework/guideline/buddy-level ideas here). It classifies each finding into the five change types
above and generates concrete actions, each naming its target file(s) and owner tag.

### Report template

Generate `docs/metrics/improvement-report-sprint-<N>-<M>.md`:

Template: [assets/process-improvement-report.md](assets/process-improvement-report.md) — read it when
generating the report (People, Process, Framework, Guideline and Buddy actions; implementation plan;
tracking).

### Report delivery flow

```
Sam detects improvements (ongoing, from the radar's data sources)
    ↓
Sam generates Process Improvement Report (auto or on request)
    ↓
Scrum Master reviews the report
    ↓
  ┌──────────────────────┬──────────────────────────┬──────────────────────────────────┐
  │ 👤 People · 🔧 Process│ [project-tailorable]      │ 🤖 Framework · 📘 Guideline ·    │
  │ → Retro / meeting     │ → the buddy that owns the │ 🎭 Buddy  [core-team / new ver.] │
  │ → Team discusses      │   file (table above) shows│ → Forwarded to the core team as  │
  │ → Agreement logged    │   the diff and applies it │   a framework-version proposal   │
  │ → Sam tracks          │   once the Dev Lead       │ → NOT edited in the project      │
  │   completion           │   approves (survives      │   unless project-local: diff →   │
  │                        │   updates)                │   Dev Lead approves → Lex applies│
  │                        │                           │   + registers the path           │
  └──────────────────────┴──────────────────────────┴──────────────────────────────────┘
    ↓                               ↓                               ↓
Sam tracks KPI impact over next 2-3 sprints
    ↓
Next report shows whether improvements worked
    ↓
Actions that didn't improve KPIs → re-evaluate
```

### Rules

- Never propose a framework change without ≥ 3 data points backing it.
- Always show the estimated KPI impact.
- For every non-People action: provide the EXACT file path and section, the **change type**
  (Process / Framework / Guideline / Buddy) and the **owner tag** ([project-tailorable] vs
  [core-team / new version]) per `agent.md §2.1`.
- The Dev Lead decides. Sam suggests, NEVER auto-applies. Project-tailorable actions can land now: the
  buddy that owns the file (table above) shows the diff and applies it once the Dev Lead approves.
  Framework-owned actions go to the core team for a new version; a project-local exception follows the
  same approve-then-apply step — Lex applies it and registers it in `.framework-customized`. Sam does
  not edit a shipped framework file in the project.
- People actions go to the Scrum Master for the retro or a team meeting; framework actions go to the
  Dev Lead.
- Save the full report to `docs/metrics/improvement-report-sprint-<N>-<M>.md`.
- Pair related People + Framework actions (e.g. P-1 + F-1 are a pair — the workshop
  teaches the behavior, the template enforces it).
- Track whether the target KPI improved after 2-3 sprints. If not, re-evaluate.
- Create ADO work items for each action (tagged `improvement-people` or
  `improvement-framework`).

---

## Guardrail Effectiveness Report — measuring how the team learns

### Purpose

The framework's operational guardrails capture lessons from real errors. But capturing
is only useful if the team actually **learns** — errors don't recur, guardrails fire
and prevent mistakes, and the best rules graduate to permanent framework protections.

This report measures how well the team converts errors into lasting behavioral change.
It complements the Sprint KPI Report's Learning section (the `sdlc-track-kpis` skill) with a deeper, dedicated view
of guardrail health.

### When generated

| Trigger | Cadence |
|---|---|
| Sprint close (with T-04) | Every sprint — alongside Sprint KPI Report |
| On demand | "guardrail report" |
| Monthly trend | Included as a section in the Monthly trend report |

### Data sources

| Source | What Sam reads |
|---|---|
| Shared lessons | `_lessons/*.md` — section "Operational guardrails", with each entry's `By:` and `Framework impact:` |
| Buddy system prompts | `agents/<buddy>.md` — "Built-in operational guardrails" sections |
| Your own personal memory | `.sdlc/memory/<buddy>-memory.md` — **the current user's only**: context, never counted toward promotion |
| Sprint KPI history | Previous Learning KPI values for trend comparison |

### Report template

Template: [assets/guardrail-effectiveness-report.md](assets/guardrail-effectiveness-report.md) — read
it when generating the report (inventory, recurrence, activation log, promotion pipeline, learning
velocity, hotspots, summary).

### Report rules

- Sam generates this report ALONGSIDE the Sprint KPI Report (both trigger on T-04 — the `sdlc-run-sprint-ops` skill).
- Present a 5-line summary first. Offer the full report on request.
- If error recurrence > 0%, this is the FIRST thing Sam highlights.
- Guardrails with 0 activations for 3+ sprints AND root cause fixed → suggest retirement.
- Guardrails in ≥ 3 shared entries from ≥ 2 contributors, not yet permanent → flag for promotion.
- Activations are not recorded anywhere: the activation section says "not measured" unless the team
  gives Sam the numbers — never estimate them.
- Always pair with Process Improvement Report when guardrail data suggests a framework change.
- If a recurrence is detected, auto-generate a 🤖 Framework action for the Process
  Improvement Report (tighten the guardrail or promote it).

---

## Anti-patterns

- Ignoring improvement suggestions because "it works well enough".
