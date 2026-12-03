# sdlc-review-code — reference: Why four parallel read-only reviewers

> Part of the `sdlc-review-code` skill. The reasons behind the four-reviewer pattern; the procedure
> itself is in SKILL.md.

## Why four parallel read-only reviewers (instead of one combined pass)

Previous versions of this skill ran a single review agent doing all checks in one pass. That
worked but had three problems:

1. **The writer audits the writer.** If Cody just wrote the code, asking Cody to review it
   risks rationalising the choices it just made.
2. **Sequential is slower.** Eight check categories run end-to-end on one model.
3. **Conflicting fixes.** If a single agent finds five issues and starts fixing them, the
   fixes can collide (a rename in one finding contradicts a hard-code-removal in another).

The new pattern: **four parallel read-only reviewer agents, then a single consolidation
fix pass**. Each reviewer focuses on one concern; none of them can modify files. After all
four report, findings are deduplicated and severity-ranked, then a separate writer agent
(usually Cody, or the human) applies the fixes in one consistent edit pass.

> **Optional fifth reviewer.** Security is one line-item under the correctness-reviewer by default.
> A repo that wants security as a first-class, per-category lens can enable an **optional
> `security-reviewer`** (see "Optional fifth reviewer" below) that delegates to
> the `sdlc-review-security` skill. The default stays **four** reviewers — the fifth is opt-in and no
> workflow breaks without it.

This pattern came from the multi-agent SDLC literature — see the comparison page if you're
curious. The advantages are real: each reviewer is sharper because it has a narrower brief,
fixes can't collide because they're consolidated before any file is touched, and the
deduplication step kills the duplicate-finding-different-words noise that plagues
multi-pass reviews.
