---
name: sdlc-review-security
description: >-
  Read-only OWASP review (Top 10, API, LLM, Agentic), CWE-tagged, against ASVS 5.0;
  never triggered automatically. Use when a security review or scanner triage is asked for, or as
  the code review's fifth reviewer.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "cody, rex, aldo, lex"
  phase: "02-05"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-review-security — Per-category OWASP security review

> **Optional skill — recommended for any code that handles untrusted input, auth, secrets,
> or an LLM.** A structured, per-category security review organized by open industry standards
> (OWASP Top 10 **2025**, OWASP API Security Top 10 **2023**, OWASP Top 10 for LLM Applications
> **2025**, OWASP Top 10 for **Agentic** Applications, CWE). It is **opt-in**: the buddy-side code
> review (the `sdlc-review-code` skill) runs four reviewers and is complete without it. Turn it on as an
> optional **fifth reviewer** or run it standalone. Can be removed from the framework without
> breaking any workflow — delete this skill folder and drop the optional reviewer.

## Rules that always apply

- Read-only: never edit what you review; fixes go to the consolidation pass.
- Never self-review: the agent that wrote the code doesn't security-review it.
- Walk every applicable category; mark the others `n/a — no <surface> in scope`, never drop one silently.
- Never fabricate a finding. The only clean verdict is "Reviewed against the categories above; no security finding" — never "the code is secure".
- A missing scanner is said in the summary, never a silent "no findings"; the gate scanners stay mandatory.
- A change that weakens the spec's `security` posture is a `block`.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Read what you review.** "Step 1 — Scope": the change set and its layers, the spec's `security`
   block, any scanner output — under the "Review discipline".
   **NEXT:** step 2.
2. **Stack security knowledge.** Load `sdlc-stack-<stack>` for each stack in `agent.md §12.2` the change
   touches (agent code: also `sdlc-stack-agentic-ai`) — its index, then the "Secure coding approach" and
   the security topics for the risks in scope. A design: `sdlc-architecture-patterns`, security pillar.
   **NEXT:** step 3.
3. **Walk the categories.** Read `references/owasp-categories.md` now and walk it ("Step 2 — Walk the
   categories").
   **NEXT:** step 4.
4. **Rank and report.** "Step 3 — Rank & report", in the "Output format".
   **NEXT:** step 5.
5. **Hand over.** The summary goes to the consolidator or the user; fixes go to the consolidation pass
   (`sdlc-review-code`, "The consolidation step"). Nothing to commit (sub-agent: return the summary and
   the open questions instead).
   **NEXT:** done — end with a next-step suggestion to the user.

## Goal

Give security its own **owner and its own per-category workflow**, instead of leaving it spread
thinly across a correctness-review line-item, the gate scanners, and a `CODE-CHECK.md` bullet. The
scanners (secrets in G1; SAST and dependency/licence in G3-Static; DAST and image scan in G3-Deploy)
find a **machine-detectable** subset; this review is the
**human-grade reasoning** layer over the OWASP categories a scanner can't judge — broken access
control, business-logic authz, SSRF intent, prompt injection — each tied to a **CWE** so a finding
is traceable, and each with **generic per-stack find cues** for the stacks this framework targets.

This is the *review* half of a pair. Its *write-it-right-the-first-time* counterpart is the
**`## Security-sensitive patterns`** section in each `sdlc-stack-<lang>` skill (its security topic files) — it opens with that
language's **Secure coding approach** and gives paired wrong/correct examples with the same CWE tags.
Fixes discovered here should be prevented next time by that section — no duplication: the guideline
says how to write it, this skill says how to find it when it wasn't.

**Requirements baseline: OWASP ASVS 5.0, Level 2** by default (business applications handling
sensitive data). A project that needs Level 3 — or accepts Level 1 for a low-risk internal tool —
records it in `agent.md §12.5` (`asvs_level`). The OWASP Top 10 lists below are the *review lens*;
ASVS is the *requirement set* the spec's `security` block and the design are checked against.

## When to use

- **Opt-in fifth reviewer in the buddy-side code review** — enable `security-reviewer` in
  the `sdlc-review-code` skill for repos that want security as a first-class parallel lens (default stays four
  reviewers). CI G2 itself is deterministic (lint, types, spec alignment) and runs no AI review.
- **Standalone, at any phase** — review a diff, a PR, a set of files, or a whole branch:
  - "Security-review this PR against OWASP Top 10."
  - "Run a security review on `src/api/` — focus on access control and injection."
  - Rex, after a G3 scanner flags something: "triage these SAST findings and check for siblings."
  - Aldo, with a threat model in hand: "review the auth boundary this ADR introduces."

Always opt-in. Never triggered automatically; never a hard gate on its own. It **informs** the code-review
decision and the human reviewer — it does not replace the gate scanners, which stay mandatory.

## Review discipline (identical to the G2 reviewers)

- **Read-only.** Use `Read`, `Grep`, `Glob`, `Bash` (for `git diff`-style introspection) only —
  **no `Edit`, no `Write`.** The reviewer never fixes what it finds; fixes go to the consolidation
  pass (usually Cody), exactly like the other reviewers.
- **Never self-review.** The agent that wrote the code does not security-review it.
- **Per-finding approval.** Each finding is surfaced for human/consolidator decision; nothing is
  silently actioned.
- **Never fabricate.** A false "vulnerability" costs trust as fast as a missed one. If a category is
  clean after a real pass, say what was checked and why it's clean — do not invent a finding.
- **Graceful degradation.** If a scanner MCP (SAST/secret/SCA) is unavailable, the review still runs
  on reasoning + grep cues and **says so** in the summary ("SAST MCP absent — categories A05/A08
  reasoned manually, recommend a scanner pass before merge"). Missing tooling never silently
  downgrades to "no findings."

## How it works

### Step 1 — Scope

Establish what is under review and read the security context first:

1. The **change set** (diff / PR / files / branch) and which layers it touches (UI / API / DB / infra / LLM).
2. The spec's **`security`** block (`auth`, `data_classification`, `pii`, `compliance`, `threat_notes`)
   and any parent-Feature `shared_security_posture` — the review must confirm the code honours it and
   never *weakens* it.
3. Existing scanner output (G3 SAST/DAST/secret/SCA) if present — reconcile, don't duplicate: a scanner
   hit is confirmed and CWE-tagged here; the review adds the categories scanners miss.

### Step 2 — Walk the categories

Walk **every** applicable category below. For each: apply the **find cues** for the stacks in play,
decide whether the change introduces or fails to defend the category, and record a finding **or** an
explicit "checked, clean" note. Categories that don't apply to the change (e.g. no API surface → skip
the API list) are marked `n/a — no <surface> in scope`, not silently dropped.

The category lists — **A · OWASP Top 10 (2025)**, **B · OWASP API Security Top 10** (when the change
touches an API surface), **C · OWASP Top 10 for LLM Applications 2025** (when the change touches an LLM,
RAG, or model-serving path) and **D · OWASP Top 10 for Agentic Applications** (when the change touches an
agent, tool-calling, MCP, or multi-agent path) — with their find cues and CWE tags are in
[references/owasp-categories.md](references/owasp-categories.md). Read it at the start of Step 2, every
review: it is the checklist you walk.

> Not every category applies to every change. The review states which were **in scope**, which were
> **`n/a`**, and — for anything reasoned without a scanner — that a scanner pass is still recommended.

### Step 3 — Rank & report

Deduplicate against any scanner findings, assign severity, and emit the summary. Severity uses the
same ladder as G2 (`block` / `fix` / `suggest` / `nit`), with a security lens:

- **block** — exploitable now, or weakens the spec's stated `security` posture (e.g. auth bypass,
  injection on an untrusted path, secret in code). Merge cannot proceed.
- **fix** — a real weakness that must be fixed in this PR (e.g. missing rate limit on a sensitive
  flow, PII in logs).
- **suggest** — defence-in-depth improvement; PR can merge without it.
- **nit** — hardening preference (e.g. header ordering, stricter type).

## Output format

A severity-ranked, **CWE-tagged Security Review Summary** — the finding shape is the G2 comment style
(the `sdlc-review-code` skill, "Comment Style") with a `cwe:` line added, so the consolidator merges security
findings alongside the other reviewers' without translation.

```markdown
## Security Review — <scope: PR #123 / src/api / branch feat/orders>

**Standards:** ASVS 5.0 L2 · OWASP Top 10 (2025), API Top 10 (2023), LLM Top 10 (2025), Agentic Top 10 · CWE-tagged
**Scanner status:** SAST present · secret-scan present · SCA present  (or: "SAST MCP absent — A05/A08 reasoned manually, scanner pass recommended")
**Categories in scope:** A01, A05, A06, A07, A09, A10, API01, API05  ·  n/a: LLM*, ASI* (no model or agent path), A04 (no crypto changed)

[block] api/orders/router.py:88 — order fetched by id with no owner check (A01 / API01 BOLA) [security]
cwe:  CWE-639
why:  any authenticated user can read another tenant's order by guessing the id — weakens spec US-1234 security.auth
how:  scope the query to the caller (WHERE customer_id = current_user.id) or enforce the org guard used in orders.list

[fix] services/payment.py:142 — reset flow has no rate limit (A06 / API06) [security]
cwe:  CWE-770
why:  enables credential-stuffing / abuse of the password-reset flow
how:  apply the shared throttle middleware (per-account + per-IP) used on /login

[suggest] core/logging.py:31 — auth-failure path logs the raw token (A09) [security]
cwe:  CWE-532
why:  a leaked log line becomes a credential; PII/secret must never enter logs
how:  log the token id / hashed prefix, never the token

**Clean (checked, no finding):** A08 (no deserialization of untrusted input), A10 (the new error paths
fail closed).
```

If nothing survives a genuine pass, the only allowed clean verdict is **"Reviewed against the categories
above; no security finding"** with the "checked, clean" notes per category — never "the code is secure"
(a claim about the artifact, not about the review).

## Which buddy runs it

No new persona. Invocation is shared across existing buddies, matching how security already spans the
framework:

| Caller | When | What they bring |
|---|---|---|
| **`security-reviewer`** (optional 5th, buddy-side code review) | On a PR, in parallel with the four reviewers | The full category walk on the diff |
| **Rex** | After a G3 scanner flags something | Triage the scanner hit + hunt for siblings the scanner missed |
| **Aldo** | Design time, with a threat model | Review the auth/trust boundary an ADR introduces |
| **Lex / the human reviewer** | When a change touches auth, secrets, PII, or an LLM path | A focused standalone pass before approval |

The caller uses **read-only tools** and reports in the format above; fixes are applied by the
consolidation/fix pass, never by the reviewer.

## Model tier

**Tier 2 (Balanced / Sonnet)** for the category walk — this is pattern-matching against known cues,
like the other G2 reviewers. Escalate to **Tier 3 (Heavy / Opus)** for business-logic authorization,
multi-step SSRF/prompt-injection chains, or when reasoning about whether a defence actually holds —
the cases where "looks guarded" and "is guarded" diverge.

## Relationship to the rest of the framework

| Layer | Role | This skill's relationship |
|---|---|---|
| `sdlc-stack-<lang>` skills → `## Security-sensitive patterns` | Write it right the first time (✅/❌, CWE-tagged) | Prevention; this skill is detection — same CWE vocabulary |
| Gate scanners (secrets G1 · SAST/SCA G3-Static · DAST/image G3-Deploy) | Machine-detectable subset, mandatory | This skill reasons over the categories scanners can't judge and triages what they flag |
| `sdlc-review-code` correctness-reviewer | Security as one line-item among many | This skill is the deep, owned, per-category version when enabled |
| `sdlc-run-adversary-review` | What's *missing* from an artifact | Complementary lens; this skill attacks what's *present* against known categories |
| `CODE-CHECK.md` Security + API blocks | The checklist | This skill is the workflow that walks it and tags CWE |

## Removing this skill

Opt-in with zero hard dependencies. To remove: delete this skill folder and remove the optional
`security-reviewer` from the `sdlc-review-code` skill. The four-reviewer code-review default and the gate
scanners are unaffected; nothing else changes.
