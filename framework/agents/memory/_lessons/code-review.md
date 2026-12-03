# Lessons — Code review (G2)

_Last meaningful update: 2026-09-07_

> **STARTER LESSON — shipped with the framework, not learned on this project.** It exists so the
> memory layer is useful on day one and so the file shape is obvious. Entries are generic and drawn
> from the framework's own rules. **Edit freely, and delete any line that stops being true here** —
> real project lessons should replace these over time. Remove the whole file if it adds no value.
>
> Cross-buddy institutional memory for this domain. See `memory/_lessons/README.md` for the contract.

## Decisions in force

- 2026-09-07 — **Four parallel read-only reviewers, then one consolidation fix pass**
  (correctness · quality · architecture · tests). An optional **fifth `security-reviewer`** can be
  enabled per repo (the `sdlc-review-security` skill); the default stays four.

## Vendor quirks

- 2026-09-07 — **A truncated model response is an incomplete review, not a clean one.** If the
  answer is cut off at the token ceiling (or the findings list is left unclosed), report the review as
  incomplete — never the partial result as a pass. Review large diffs in per-file batches for this
  reason.

## Patterns to reuse

- 2026-09-07 — **Reviewers are read-only; only the consolidator's fix pass edits files.** This is what
  stops two findings from producing colliding fixes, and it keeps a reviewer from quietly "fixing"
  what it just reported.
- 2026-09-07 — **One severity ladder everywhere:** `block` > `fix` > `suggest` > `nit`, with findings
  in the canonical `[severity] file:line — what (rule) [reviewer]` shape so findings from different
  reviewers merge without translation.

## Anti-patterns observed

- 2026-09-07 — **The writer reviewing its own work.** If the same agent just wrote the code, it
  rationalises its own choices. Never self-review.
- 2026-09-07 — **A zero-finding review reported as "clean".** Silence is treated as suspicious: state
  what was checked and why nothing was found, and flag it for a human spot-check — but **never
  fabricate** a finding to satisfy the rule.

## Open questions

- _no entries yet_

## Operational guardrails

- 2026-09-07 — BEFORE reporting a review clean: CHECK it covered the whole diff (no truncated batch).
  A green G2 is lint, types and spec alignment only — no LLM runs in CI — so it is not the semantic
  review. A review that reports success while reviewing nothing is worse than no review at all.
  Affects: Lex (approving), Rex (pipeline config), any reviewer.
- 2026-09-07 — BEFORE applying review fixes: CHECK the consolidated, deduplicated findings table, and
  route contradictory findings to the human rather than silently picking one.
  Affects: Cody (fix pass), Lex.
