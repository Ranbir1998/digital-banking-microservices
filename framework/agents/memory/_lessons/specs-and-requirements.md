# Lessons — Specs & requirements

_Last meaningful update: 2026-09-07_

> **STARTER LESSON — shipped with the framework, not learned on this project.** It exists so the
> memory layer is useful on day one and so the file shape is obvious. Entries are generic and drawn
> from the framework's own rules. **Edit freely, and delete any line that stops being true here** —
> real project lessons should replace these over time. Remove the whole file if it adds no value.
>
> Cross-buddy institutional memory for this domain. See `memory/_lessons/README.md` for the contract.

## Decisions in force

- 2026-09-07 — **The spec is the review object, not the code.** Four levels mirror the tracker
  hierarchy (`E-` / `F-` / `US-` / `TS-`), with **two human gates**: `requirements_approved` (intent)
  and `design_approved` (technical realization). Coding starts only after `design_approved`.
- 2026-09-07 — **Specs are living.** A correction after approval is recorded in `spec_sync_log` in the
  *same* PR as the code that revealed it — never a silent divergence.

## Vendor quirks

- _no entries yet_

## Patterns to reuse

- 2026-09-07 — **ACs as GIVEN / WHEN / THEN, atomic and independently testable,** with stable IDs
  (`AC-1`, `EC-1`) that survive spec edits so test links don't rot.
- 2026-09-07 — **Every AC and every edge case gets a `test_preview` row.** This is mechanically
  enforced in G1 — an unmapped AC fails the build — so the table is the contract between the spec and
  the test suite, not documentation.
- 2026-09-07 — **Record the security posture per Story** (`auth`, `data_classification`, `pii`,
  `threat_notes`). A Story may extend its parent Feature's posture but never weaken it.

## Anti-patterns observed

- 2026-09-07 — **ACs written as prose paragraphs.** They read fine and are untestable; the ambiguity
  surfaces during implementation as rework. Reject at review.
- 2026-09-07 — **Filling Phase 02 sections at Phase 01** (forces premature design), or leaving them
  empty at `design_approved` (the gate is simply unmet).
- 2026-09-07 — **A `test_preview` row with no real assertion behind it** — a mapping that exists to
  satisfy the coverage gate while the test only asserts "did not throw".
- 2026-09-07 — **`security: n/a`** with no justification line.

## Open questions

- _no entries yet_

## Operational guardrails

- 2026-09-07 — BEFORE approving a spec: CHECK that every AC is independently testable and every
  `edge_cases` entry has a mapped negative test. A 15–30 minute spec review is the cheapest place in
  the whole lifecycle to catch a defect.
  Affects: Ada (drafting), Tech Lead / Architect (approving), Tess (test design).
- 2026-09-07 — BEFORE changing behaviour that the spec describes: CHECK whether the spec is now wrong,
  and if so append `spec_sync_log` in the same PR and re-trigger review for the affected sections.
  Affects: Cody, Ada, Tech Lead.
