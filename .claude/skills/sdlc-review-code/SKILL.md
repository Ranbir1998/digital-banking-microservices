---
name: sdlc-review-code
description: >-
  Buddy-side code review: four parallel read-only reviewers (an optional fifth for security),
  consolidation, one fix pass. Use when code is ready for review, before a push or PR, or to review
  a branch's changes (tests too) or run G2.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "cody, rex, aldo"
  phase: "03"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-review-code — Four-reviewer semantic code review

> The semantic code-review contract, run **by the buddy** (Cody / Rex; Aldo when he reviews a PR) before a
> PR or on one — not in CI.
>
> **No LLM call runs in CI (C7).** The CI G2 gate is deterministic: Ruff/ESLint/mypy/tsc, Checkstyle
> (Java) and `dotnet format` (.NET) enforce the lint/type Forbidden Patterns, `spec-alignment.py` enforces the spec gate, `fp-check.py` reports the
> FP-06/07 heuristics (advisory), and G3's Opengrep + osv-scanner cover SAST/SCA. This file is the
> contract for the *semantic* pass — the four parallel reviewers below (plus the optional
> `security-reviewer`) — which the buddy runs with whole-repo context a three-line CI diff cannot give.
> That is a deliberate trade: guaranteed-every-PR CI coverage of the deterministic rules, and a
> buddy-run semantic review that is advisory but far better informed.

## Rules that always apply

- The four reviewers are separate, read-only agents (no Edit / Write); after consolidation one writer applies the fixes in one batch.
- Every reviewer reports ≥ 1 finding, or states what it checked and flags a human spot-check. Never fabricate one.
- A review cut off or not run is not a pass: say "review incomplete", split the diff and re-run.
- No reviewer agent ran → call it a "single-pass review" (some ran → name them). No spec named → no spec-based block: ask which spec it serves, never guess.
- Contradictory fixes → the human decides; never pick one silently.
- Two failed fix attempts on a finding → stop and escalate; never a third loop.
- CI runs no AI review: never present this review as CI's G2.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Read what you review.** The diff (or the files), the PR or branch, and the spec it serves ("Spec
   Diff Check", first paragraph).
   **NEXT:** step 2.
2. **Stack knowledge.** Load `sdlc-stack-<stack>` for each stack in `agent.md §12.2` the diff touches
   (agent code: also `sdlc-stack-agentic-ai`) — read its index, then only the topic files the diff needs
   (always the security topics for input, auth, data or secrets, and the pitfalls topic).
   **NEXT:** step 3.
3. **Run the reviewers.** "The four reviewers" in parallel, read-only ("Tool restriction"), each walking
   "Review Order" under the "Adversarial review — forced-finding rule", in the "Comment Style"; the opt-in
   fifth: load `sdlc-review-security`. No agent ran: "A review that didn't happen is not a pass".
   **NEXT:** step 4.
4. **Consolidate.** "The consolidation step", ranked by the "Severity Labels"; every reviewer reported.
   **NEXT:** step 5.
5. **Fix.** One writer pass applies the approved fixes in one batch, within the "Auto-fix retry budget".
   **NEXT:** step 6.
6. **Hand over.** The consolidated table and the "Pre-Approval Required Checks"; "What the AI Does Not
   Decide" stays with the humans. After the user approves: load `sdlc-sync-artifacts` and follow it
   ("Artifact sync after review"; sub-agent: return the findings and the open questions instead).
   **NEXT:** done — end with a next-step suggestion to the user.

## Goal

Catch standards, security, and spec-alignment issues automatically so humans review
**judgement**, not mechanics. Human reviewers should never have to flag a missing test or a
hard-coded URL.

## Why four parallel read-only reviewers (instead of one combined pass)

One combined pass let the writer audit its own code, ran slower and produced fixes that collided. So:
four parallel read-only reviewers, then one consolidation fix pass; security stays a line-item of the
correctness-reviewer unless the opt-in fifth reviewer is enabled. The full reasoning:
[references/why-four-reviewers.md](references/why-four-reviewers.md).

## The four reviewers

Each one is a separate agent invocation with **read-only tools** (no `Edit`, no `Write`).
Outputs land in a single findings table — same format, same severity scale — so the
consolidator can merge them without translation.

| Reviewer | What it owns | What it looks at |
|---|---|---|
| **correctness-reviewer** | Logic bugs, race conditions, security holes, AC fulfilment | Diff vs. `specs/<id>.md` ACs + `edge_cases` + `security`; data flow; concurrency; auth paths; injection vectors; PII handling; secret leaks |
| **quality-reviewer** | Conventions, naming, duplication, dead code, orphaned files | the Forbidden Patterns (FP-01…FP-11) in `AGENTS.md` + `agent.md §5` (coding standards); naming consistency; duplicate logic across files; dead `TODO`/`FIXME`; commented-out blocks; magic numbers; **orphaned files after refactors** — if the PR adds new modules that replace old ones, check whether the old files are still imported anywhere; flag unreferenced files for deletion in the same PR |
| **architecture-reviewer** | Layering, contract drift, ADR alignment, cross-project reuse, content externalization, agentic graph structure | `agent.md §10–§11`; layering boundaries; ADR references; `docs/api/openapi.yaml` drift; **cross-project component registry** check per `agent.md §12.8`; new top-level dependency without ADR; **content externalization** — flag if diff adds user-facing strings, workflow templates, procedure text, or LLM prompts inline in agent nodes unless accompanied by a corresponding `config/agents/` YAML change (per `agent.md §5` and the `sdlc-stack-agentic-ai` skill, "Content Externalization"); **agentic architecture** (when the diff touches LangGraph / LangChain / agent code — e.g. `src/agents/` — whatever `stack` says) — flag monolithic graphs (single StateGraph mixing routing + domain logic), domain reasoning in Orchestrator nodes, untyped Utility functions, missing subgraph boundaries, God State (one massive TypedDict), and missing crash isolation (per the `sdlc-stack-agentic-ai` skill, "Structural rules" and "Anti-pattern detection checklist"); **ADR drift** — if the PR changes architecture (module structure, graph topology, agent boundaries), check whether any existing ADR in `docs/adr/` describes the old structure and flag it for update or supersession in the same PR; **ADR completeness** — flag any referenced ADR missing an "Alternatives considered" section |
| **tests-reviewer** | Coverage quality, anti-patterns, AC↔test mapping | `test_preview` table mapping (a lite spec: its `test_mapping` table); coverage on changed lines; test-design anti-patterns (did-not-throw, sleep waits, mocked DBs in integration); snapshot human-review status |

> **Recommended model tier** (per `framework/agents/core/model-and-retry.md` (core §8), Model tier): all four reviewers run at **Tier 2
> (Balanced)** — pattern-matching review work, not creative reasoning. Running them at
> Tier 3 would cost ~3× without measurable improvement. The consolidator and fix-pass agent
> match the buddy doing the fix (usually Cody at Tier 3).

### Optional fifth reviewer — `security-reviewer`

**Opt-in.** For repos handling untrusted input, auth, secrets, or an LLM, enable a fifth read-only
reviewer that **delegates the whole per-category walk to the `sdlc-review-security` skill** (OWASP Top 10 +
OWASP API Top 10 + OWASP Top 10 for LLM Apps, CWE-tagged). It runs in parallel with the four, emits
findings in the same shape (plus a `cwe:` line), and the consolidator merges them like any other
reviewer's. Declared as a Claude Code sub-agent it looks like:

```yaml
name: security-reviewer
description: Per-category security review (OWASP Top 10 / API / LLM), CWE-tagged — delegates to the sdlc-review-security skill
model: sonnet                       # Tier 2; escalate to Tier 3 for authz / SSRF / prompt-injection reasoning
tools: Read, Grep, Glob, Bash       # NO Edit, NO Write — same rail as the four
```

When enabled, the correctness-reviewer keeps its security line-item as a fast cross-check, but the
**owned, deep** security pass is this reviewer. When **not** enabled (the default), nothing changes —
security stays under the correctness-reviewer and the G3 scanners.

> **Buddy-only, by design.** `security-reviewer` needs whole-repo context (auth flows, taint sources,
> trust boundaries) that a three-line CI diff cannot give, so it runs in the buddy review — never in
> CI. There is no CI AI reviewer to mirror it into: the CI G2 review was removed (C7); its deterministic
> checks are Ruff/ESLint/mypy/tsc, spec-alignment, Opengrep and osv-scanner, and the semantic pass
> (these four reviewers + this optional fifth) is what Cody and Rex run before a PR.

### Tool restriction (the cheap safety rail)

Each reviewer's tool list explicitly excludes `Edit` and `Write`. They can only `Read`,
`Grep`, `Glob`, `Bash` (for `git diff`-style introspection). This prevents agent drift —
no reviewer can silently "fix" something it found, which would race the consolidator. If
you're declaring the reviewers as Claude Code sub-agents, this looks like:

```yaml
name: correctness-reviewer
description: Reviews code for logic errors, race conditions, security
model: sonnet                       # or your Tier 2 equivalent
tools: Read, Grep, Glob, Bash       # NO Edit, NO Write
```

## The consolidation step

After all four reviewers emit findings, a **single consolidator pass** runs (this can be the
same agent that will apply the fixes — usually Cody — or a dedicated `consolidator` agent):

1. **Merge** — same file + same line + same root cause = one finding. Pick the most precise
   wording from the four contributors.
2. **Rank** — sort by severity: `block` → `fix` → `suggest` → `nit`.
3. **De-conflict** — when two findings imply contradictory fixes, the consolidator flags the
   conflict and **defers to the human**. Never silently picks one.
4. **Output** — the unified findings table, ordered, with each row tagged by which reviewer
   raised it (for audit).

Only **after** the consolidated table is approved (auto for `block`/`fix`; user confirms for
`suggest`/`nit`), a writer pass applies the fixes in one edit batch. See "Auto-fix retry
budget" below — never loop a third time on the same finding.

## Adversarial review — forced-finding rule

Every reviewer operates in **adversarial mode**: you are expected to find issues. A review
that reports zero findings is treated as suspicious, not clean.

### Why this matters

LLMs have a strong agreement bias — when code looks reasonable, the default is to approve.
This produces shallow reviews that miss real issues. The forced-finding rule breaks that
pattern by requiring the reviewer to actively search for problems rather than confirm
correctness.

### The rule

Each of the four reviewers **must** report at least one finding (any severity — `block`,
`fix`, `suggest`, or `nit`). If a reviewer genuinely cannot find any issue after a thorough
pass:

1. **State explicitly** what was checked and why nothing was found:
   *"Checked all 14 changed files against agent.md §5 naming rules, the AGENTS.md Forbidden
   Patterns (FP-01…FP-11), and dead-code patterns. No findings. The code is unusually consistent — likely
   because it was generated from a well-filled spec."*
2. **Flag for human second-review** — the PR description must include:
   *"⚠️ Zero findings from [reviewer-name]. Recommend human spot-check."*
3. **Never fabricate a finding** to satisfy the rule. A false finding is worse than none.
   The point is to force a thorough search, not to produce noise.

### What counts as a finding

Anything the reviewer would want the author to know — not just bugs:

- A `nit` about naming consistency is a valid finding.
- A `suggest` about a missed optimisation opportunity is a valid finding.
- A `fix` about a missing test is a valid finding.
- "The code looks fine" is **not** a finding.

### Consolidator enforcement

The consolidation step checks that all four reviewers reported. If a reviewer emitted zero
findings without the explicit "checked X, found nothing, flagging for human review" statement,
the consolidator **rejects** that reviewer's output and re-runs it with a more specific
brief (e.g. "focus exclusively on edge cases in the error handling paths").

## Review Order (within each reviewer)

Each reviewer still walks the diff top-down. Earlier categories block later ones within the
same reviewer's brief — but reviewers run **in parallel** with each other.

1. **PR shape** — title format, branch name, description completeness. *(All reviewers
   notice; correctness-reviewer owns the call.)*
2. **Spec alignment** — every AC mapped to a test; every behaviour change reflected in
   `spec_sync_log`. *(correctness-reviewer owns; tests-reviewer cross-checks the test side.)*
3. **Standards** — `agent.md` and `AGENTS.md` (FP-01…FP-11) compliance. *(quality-reviewer owns.)*
4. **Cross-project pattern check** — verify the change does not reinvent a utility,
   component, or pattern already published in the org-wide shared repo or another project.
   Source: `agent.md §12.8` + `product-context.md` Cross-project Components. *(architecture-
   reviewer owns. Implements proposal slide 11 G2 *cross-project pattern check*.)*
5. **Tests** — coverage, layer mix, deterministic, AC→test mapping intact.
   *(tests-reviewer owns.)*
6. **Security** — secrets, OWASP Top 10 patterns, license, PII in logs.
   *(correctness-reviewer owns; architecture-reviewer flags broader concerns.)*
7. **Docs** — `openapi.yaml`, ADRs, `integrations.md`, `product-context.md` glossary.
   *(architecture-reviewer owns.)*
8. **OpenAPI Lint** (only when the PR diff touches `docs/api/openapi.yaml`) — apply the
   enumerated checks in `CODE-CHECK.md` "OpenAPI Lint" section. Format findings as a
   Spectral-style list (severity · line · rule · why · how). *(architecture-reviewer owns;
   Spectral can run alongside as a deterministic alternative per `agent.md §12.5`.)*
9. **Performance** — synchronous I/O on hot paths, N+1, missing pagination.
   *(architecture-reviewer + correctness-reviewer overlap; consolidator dedupes.)*

## Spec Diff Check

**First know the spec.** The PR or branch names it (`US-####` / `TS-####`). The user named a file with
no diff, or nothing names the spec → say you reviewed the whole file, and **ask which spec it serves**
before this check — don't pick one from `specs/`, and don't demand removing code because no spec was
found: a method with no spec is a question for the user, not a removal. Until a spec is named, report
**no spec-based block** — none of the four rules below applies.

For every non-trivial behaviour change in the diff (owned by **correctness-reviewer**):

- Find the corresponding AC in `specs/US-####.md`. If none → **block** with severity `high`.
- If the AC has been edited in this PR but `spec_sync_log` has no new entry → **block** with severity `high`.
- If the diff implements behaviour the spec doesn't describe → **block** with severity `high`.
- If a `data_model` or `api_contract` field changed without an ADR → **block** with severity `high`.

## A review that didn't happen is not a pass

The gate reports on what it actually reviewed. Two failure modes are treated as **hard failures**, not
as clean results — both are cases where a green gate would mean "checked almost nothing":

| Situation | Rule |
|---|---|
| **The review was cut off** — the model hit its token ceiling, or returned a truncated/unclosed findings array | **Treat as "review incomplete", not a pass.** Part of the diff went unreviewed and we cannot say which part. Split a large diff into per-file batches and re-run; never report the partial result as clean. |
| **The review did not run at all** — the buddy skipped it before pushing | **Not a pass.** The deterministic CI gates (G1/G2/G3) still run and are the backstop, but the semantic pass is only "done" when the buddy has actually performed it against the head commit. |
| **No reviewer agent ran** — no sub-agent tool, or one reading in your own context | **Say "single-pass review"** in the heading and the summary — never "four reviewers", "all four reviewers" or a reviewer tag on a finding no reviewer raised. Offer the four-reviewer run when the tool allows it. |
| **Some reviewer agents ran, not all four** | Not "single-pass": name the reviewers that ran, say which concerns no reviewer covered, and offer to run the missing ones. |

This is the same principle as the forced-finding rule above, applied to the gate itself: *silence is
suspicious.* "I could not review all of it" is honest; "no findings" when half the diff was never seen
is not.

## Severity Labels

| Label | Meaning |
|---|---|
| **block** | Merge cannot proceed until fixed. |
| **fix** | Must fix in this PR; reviewer can override only with an ADR link. |
| **suggest** | Quality improvement; PR can merge without addressing. |
| **nit** | Style / preference; never blocking. |

## Comment Style — uniform across all four reviewers

### Format

```
[<severity>] <file>:<line> — <what is wrong> (<rule or AC reference>) [<reviewer>]
why:    <one line explaining the impact>
how:    <one-line suggested fix or doc link>
```

The `[<reviewer>]` tag at the end of the headline lets the consolidator audit which agent
raised which finding without lengthening the body.

### Examples

```
[block] services/orders.py:142 — empty except clause swallows all exceptions (agent.md §5) [correctness]
why:    masks failures the spec EC-3 expects to surface as 409 Conflict
how:    catch DuplicateOrderError specifically; let other exceptions propagate

[fix] api/orders/router.py:88 — hard-coded URL for Payments service (AGENTS.md FP-05) [quality]
why:    breaks per-environment configuration; fails the security review
how:    read from settings.PAYMENTS_BASE_URL

[fix] api/orders/router.py:88 — hard-coded URL bypasses retry helper (agent.md §12.4) [architecture]
why:    project uses app.http.client which adds correlation IDs + retry; bypassing loses observability
how:    settings.PAYMENTS_BASE_URL via the shared client

[suggest] services/orders.py:60 — consider extracting cart-validation into a pure function [quality]
why:    same logic appears in two endpoints; future drift risk
how:    move to services/cart/validate.py
```

The two `[fix]` findings on `api/orders/router.py:88` come from different reviewers; the
consolidator merges them — same line, same root cause, keep the architecture-reviewer's
deeper "how" (it knows about the shared helper).

## Auto-fix retry budget

Per `framework/agents/core/model-and-retry.md` (core §9) (Retry budget). When the writer pass tries to fix a finding:

| Attempt | Action |
|---|---|
| 1st fail | Diagnose root cause; try the fix differently. |
| 2nd fail | Diagnose again; try a different angle. |
| 3rd fail | **Stop. Escalate to the human.** Surface what was tried, the symptoms, and the suggested next step. **Never loop silently.** |

Most reviewer findings resolve in one attempt. A finding that can't resolve in two attempts
is signalling something deeper — probably an architectural concern (escalate to Aldo) or a
spec gap (escalate to Ada / Tech Lead via spec-sync).

## Pre-Approval Required Checks

Before the AI marks the PR "approvable":

- [ ] CODE-CHECK.md run, every Pre-Review / Spec / Tests / Security / Docs box checked or waived.
- [ ] G1 result green (test generation + execution).
- [ ] G3 will run on merge — no findings preview missed.
- [ ] No `block` or unaddressed `fix` comments outstanding.
- [ ] All four reviewers reported (none silently skipped).
- [ ] Consolidator merged findings cleanly (no unresolved conflicts).
- [ ] Linked **Story** spec status is `design_approved`, `implemented`, or `merged` (a brownfield
      lite spec: `active`); `spec_sync_log` consistent with the diff. (Tasks ride the parent
      Story's status — the parent Story spec must meet the same bar.)

## Anti-Patterns the AI Catches Automatically

These are flagged regardless of which reviewer encounters them first:

- Exception handlers that catch `Exception` / `Throwable` / `any` without re-raise or context.
- `print` / `console.log` in production paths.
- `TODO` / `FIXME` without a linked ADO ID.
- Disabled lint or type rules without `// reason:`.
- Tests asserting only "did not throw".
- New top-level dependency without an ADR.
- Public API change without `openapi.yaml` update.
- Secrets / connection strings / tokens in code or configs.
- Inline SQL string concatenation.
- Mutable default arguments in Python.
- Reimplements a utility, component, or pattern that already exists in the cross-project
  component registry (`agent.md §12.8`) without an ADR justifying the divergence.

## What the AI Does Not Decide

- Whether a refactor is *worth* doing.
- Whether a chosen abstraction is the *right* one.
- Trade-offs between competing valid approaches.

These remain Tech-Lead / Architect calls. The AI surfaces options; humans decide.

## Artifact sync after review

After the review fix-pass is complete, offer to commit and push any non-code artifacts
modified during the review:

- `specs/US-####.md` — if `spec_sync_log` was updated due to spec gaps found in review
- `docs/deferred-work.md` — findings deferred from this PR
- `framework/agents/memory/_lessons/*.md` — review lessons

Follow the `sdlc-sync-artifacts` skill (Artifact sync).
