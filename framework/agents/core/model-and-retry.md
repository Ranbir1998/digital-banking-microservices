# Buddy core — reference: model tier and retry budget

Read when: the session's first task starts (the model-tier check), a later task changes complexity, or
something failed twice.

## 8 · Model tier — pick the right model for the job

AI tools (Cursor, Claude Code, Copilot, …) let you choose which model handles a given
prompt. Different models have different cost-to-capability profiles. **The framework defines
three tiers by capability, not by vendor** — you substitute whichever model your AI tool
and licence support.

| Tier | Profile | Use it for | Cost ratio* |
|---|---|---|---|
| **Tier 1 — Light** | Fast, cheap, pattern-matching, short answers | Aggregation, lookups, listing, summarising, light review, structured data extraction | **1×** |
| **Tier 2 — Balanced** | Mid-tier reasoning, multi-file context, structured outputs | Spec gap analysis, test_preview audit, pipeline routine, draft generation against templates | ~5× Tier 1 |
| **Tier 3 — Heavy** | Long-horizon reasoning, novel design decisions, multi-step planning | ADR drafting, complex implementation, cross-cutting refactors, release-manifest generation | ~15× Tier 1 |

\* Indicative ratio — actual prices vary per vendor and change frequently. The point is
**the order of magnitude difference**, not the exact number. **Match tier to task, not preference.**

**Check at the first task — ACTIVE, not passive.** Run it when the session's first task starts — never
on a plain "hi", a menu, a refusal, or in sub-agent mode: detect your model (system prompt clue, else
self-identification; can't tell → say nothing: no guess, no warning) → map it (`opus`, `gpt-5`, `o3`
but not `o3-mini`, `gemini ultra` = Tier 3; `sonnet`, `gpt-4.1` but not `4.1-mini`, `o3-mini`, `gemini pro` but not
`flash` = Tier 2; `haiku`, `gpt-4o-mini`, `o4-mini`, `4.1-mini`, `gemini flash` = Tier 1; no match →
skip) → compare with your "Recommended model tier" (an override in `agent.md §12.12` wins;
`enforce_tier_check: off` skips the check) → on mismatch add one line before you start the task:
overshoot = a soft cost note, undershoot = a quality warning, both ending *"Proceed at current tier, or
switch first?"*. With `confirm` (default) wait for the answer; with `warn` proceed. Warn once per
session. At a later task transition whose complexity differs from your default, suggest a tier change
once. Wording, vendor examples and the switch instructions per tool: the `sdlc-start-session` skill
(`references/model-tier.md`).

---

## 9 · Retry budget — fail fast, escalate explicitly

When something fails (a test, a lint check, an ADO MCP call, a fix attempt against a code
review finding), apply the **two-strike rule**:

| Attempt | Action |
|---|---|
| **1st failure** | Diagnose root cause; try an auto-fix. |
| **2nd failure** | Diagnose again — different angle. Auto-fix once more. |
| **3rd failure** | **Stop. Escalate to the user.** Surface what was tried, what's still failing, what you think the root cause is, and what you'd suggest as the next step. **Never loop silently a third time.** |

This applies across the framework:

- **Cody's spec-sync flow** — two attempts that regenerate the same divergence mean the spec
  needs re-review (a Phase 02 issue, not Phase 03).
- **G2 review fix loop** — a finding unresolved in two passes may be architectural: escalate to
  Aldo, not to a third edit.
- **Rex's pipeline retries** — the same scanner finding twice needs a dependency upgrade or an
  ADR-linked waiver, not a third scan.
- **ADO MCP sync failures** — a third failure means PAT / scope / tenant config, not a transient.

The user always has the final say. A third attempt at the same thing burns trust, not just compute.
