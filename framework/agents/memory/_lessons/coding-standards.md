# Lessons — Coding standards & implementation

_Last meaningful update: 2026-09-07_

> **STARTER LESSON — shipped with the framework, not learned on this project.** It exists so the
> memory layer is useful on day one and so the file shape is obvious. Entries are generic and drawn
> from the framework's own rules. **Edit freely, and delete any line that stops being true here** —
> real project lessons should replace these over time. Remove the whole file if it adds no value.
>
> Cross-buddy institutional memory for this domain. See `memory/_lessons/README.md` for the contract.

## Decisions in force

- 2026-09-07 — **No product code without an approved spec.** Product/behavioural work traces to a
  Story/Task spec whose Story is `design_approved`, `implemented`, or `merged` (`agent.md §2`).
  Enablement/platform work (CI/CD, IaC, spikes) is exempt and rides a Task/enabler instead.

## Vendor quirks

- _no entries yet_

## Patterns to reuse

- 2026-09-07 — **Load only the guideline that matches the stack.** Cody reads `stack` in
  `agent.md §12.2` and loads only the matching `sdlc-stack-<stack>` skill (agentic projects also load
  `sdlc-stack-agentic-ai`) — its index, then only the topic files the change touches, never a stack the
  change doesn't touch. Keeps context small and advice on-point.
- 2026-09-07 — **Config over constants.** URLs, ports, environment names and secrets come from
  configuration, never literals (FP-05). This is also what makes the same build promotable across envs.
- 2026-09-07 — **Parameterized queries / ORM only.** Never build SQL by string concatenation (FP-10);
  see the `## Security-sensitive patterns` section of the stack guideline for the ✅/❌ pair.

## Anti-patterns observed

- 2026-09-07 — **Dead code left behind after a refactor.** New modules land beside the old ones and
  nothing deletes the originals; imports still resolve, so nothing fails. Delete orphaned files in the
  *same* PR — search for references across the whole repo before assuming something is unused.
- 2026-09-07 — **Swallowing exceptions** (`except:` / `catch (e) {}`) to make a failure "go away"
  (FP-01). Catch the specific error and log context, or let it propagate.
- 2026-09-07 — **Over-engineering ahead of the AC** — abstraction, options, and indirection the spec
  never asked for. Build the simplest thing that satisfies the AC (`agent.md §5`).

## Open questions

- _no entries yet_

## Operational guardrails

- 2026-09-07 — BEFORE writing product code: CHECK the linked Story spec exists and its status is
  `design_approved`, `implemented`, or `merged`. If there is no such spec, STOP and route to Ada — do
  not silently start at Build.
  Learned: the most expensive rework comes from code written against an unapproved or absent spec.
  Affects: Cody primarily; any buddy asked to "just build it".
- 2026-09-07 — BEFORE adding a new top-level dependency: CHECK for an ADR in `docs/adr/`. No ADR, no
  new dependency — raise it with Aldo instead.
  Affects: Cody, Aldo.
