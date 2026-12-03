---
name: sdlc-run-adversary-review
description: >-
  Read-only stress test of a spec, ADR, plan, PR or deploy plan for omissions and broken
  assumptions; never a gate. Use when asked for an adversary review or a second opinion before
  approving, coding or deploying.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "ada, aldo, cody, faye, tess, rex, lex, sam"
  phase: "any"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-run-adversary-review — Attack an artifact for omissions

> **Optional skill.** Stress-test any artifact for omissions and broken assumptions.
> Not a gate — use it when you want a second opinion before committing to a spec,
> ADR, architecture decision, or claim. Can be removed from the framework without
> breaking any workflow.

## Rules that always apply

- Opt-in and never a gate: run it only when it is asked for or accepted.
- Read-only: no edits to the artifact under review.
- Self-refute every candidate finding; report only the ones that survive.
- The only clean verdict is "Could not find a problem" — never "there is no problem".

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Read what you review.** Only when it is asked for or accepted ("When to use"): the artifact, and
   what it rests on (its spec, ADRs, `agent.md`, the codebase map).
   **NEXT:** step 2.
2. **Attack.** "Step 1 — Attack", plus your own "Phase-specific attack vectors".
   **NEXT:** step 3.
3. **Self-refute.** "Step 2 — Self-refutation (the noise filter)", on every candidate finding.
   **NEXT:** step 4.
4. **Report.** "Step 3 — Report", in the "Output format".
   **NEXT:** step 5.
5. **Hand over.** The report goes to the user. A fix to the artifact is its own task, with the skill
   that produces it (a spec: `sdlc-draft-spec`); sub-agent: return the report and the open questions
   instead.
   **NEXT:** done — end with a next-step suggestion to the user.

## Goal

Catch what was **left out**, not what was written wrong. A spec that says nothing about
authentication isn't broken in any way a correctness reviewer can flag — it's simply
silent, and silence in a spec is a different kind of problem. The adversary review
complements the G2 code review (which finds bugs in what was written) by attacking
artifacts *before* coding starts.

## When to use

Use it at **any phase**, with **any buddy**, on **any artifact** that will drive decisions:

- **Requirements** (Ada) — attack a spec before approval: "what requirements am I missing?"
- **Architecture** (Aldo) — attack an ADR or design: "what assumptions will break at scale?"
- **Coding** (Cody) — attack an approach before implementing: "what edge cases will bite me?"
- **Review** (Lex) — attack a PR when the spec was thin: "what was left out?"
- **Testing** (Tess) — attack a test plan: "what scenarios am I not covering?"
- **Deployment** (Rex) — attack infra decisions: "what will break in prod?"
- **Any artifact** — a claim, a task breakdown, a sprint commitment, a README

The adversary review is **always opt-in**. It is never triggered automatically and is
not wired into any gate. Any buddy can invoke it on request.

## How it works

### Step 1 — Attack

Assume the artifact is wrong or incomplete. Try to prove that assumption by looking for:

| Attack vector | What to find |
|---|---|
| **Missing requirements** | Functionality the artifact should cover but doesn't mention |
| **Unstated assumptions** | Things the artifact takes for granted without saying so |
| **Missing error paths** | What happens when things go wrong — timeouts, retries, failures |
| **Missing security surface** | Auth, authz, input validation, secrets, PII not addressed |
| **Missing edge cases** | Concurrency, empty states, boundary values, scale limits |
| **Contradictions** | Claims in the artifact that conflict with each other or with `agent.md` |
| **Missing non-functionals** | Performance, observability, accessibility, compliance not covered |
| **Dependency risks** | External systems, APIs, packages that could break or change |

### Step 2 — Self-refutation (the noise filter)

For **every** candidate finding, construct an explicit argument that the artifact is
actually fine:

- Find the guard that was missed during the attack
- Construct the scenario that makes the concern moot
- Check whether another artifact already covers it (spec, ADR, `agent.md`, codebase map)

**A finding that gets killed by its own refutation is dropped silently.** Only findings
that survive refutation are reported. This step is mandatory — it is the mechanism
that makes the output useful rather than noisy. A false positive costs trust as fast as
a missed finding.

### Step 3 — Report

The verdict is constrained to exactly one of:

- **"Found problems"** — list each surviving finding with:
  - What's missing or broken
  - Why the self-refutation failed to kill it
  - Suggested fix (one sentence)
  - Severity: `critical` / `major` / `minor`

- **"Could not find a problem"** — this is the only allowed "clean" verdict. The phrasing
  "there is no problem" is **prohibited** — that would be a claim about the artifact's
  correctness, not about the quality of the attack. "I attacked it and couldn't break it"
  is honest; "it has no problems" is not.

## Output format

```markdown
## Adversary Review — <artifact name>

**Verdict:** Found problems (3 findings survived self-refutation, 5 were refuted)

### Finding 1 — Missing retry logic on payment API [critical]

**Attack:** The spec describes the payment flow but never mentions what happens
when the payment provider returns a 503 or times out.

**Self-refutation attempt:** Checked whether the architecture ADR or codebase map
covers retry policies globally. Neither mentions payment retries. The API client
in `src/services/payment.ts` has no retry wrapper.

**Refutation failed.** The gap is real.

**Suggested fix:** Add an edge-case entry to the spec: "Payment API timeout/503 →
retry with exponential backoff, max 3 attempts, then fail with user-visible error."
```

## Relationship to other review steps

| Review | What it attacks | When it runs | Lens |
|---|---|---|---|
| **G2 code review** | Code diffs | After PR is opened | Bugs in what was written |
| **Adversary review** | Any artifact | On request, before coding | Omissions and assumptions |
| **G1 pipeline** | Code quality | On every commit | Lint, tests, coverage |
| **G3 pipeline** | Release readiness | Before deploy | Security scans, E2E, perf |

All four are complementary, not redundant. The adversary review is the only one whose
lens is "what's missing" rather than "what's wrong with what's here" — and it runs at
every phase, not just before coding.

## Which buddy runs it

**Any buddy can run it at their own phase.** The adversary review is a shared skill,
not owned by a single buddy. Each buddy applies it to the artifacts they produce or
consume:

| Buddy | When to use | What to attack | Example |
|---|---|---|---|
| **Ada** | After drafting requirements, before spec approval | Specs, user stories, acceptance criteria | "Attack this spec — what requirements am I missing?" |
| **Aldo** | After architecture decisions, before coding starts | ADRs, architecture docs, component designs | "Adversary-check this ADR — what assumptions will break?" |
| **Cody** | Before implementing a complex feature | Task breakdowns, approach decisions, API contracts | "Attack my implementation plan — what edge cases am I missing?" |
| **Lex** | During review, when something feels too clean | PRs, diffs, integration plans | "This PR looks clean but the spec was thin — attack it for omissions" |
| **Tess** | After test plan, before execution | Test strategies, coverage plans | "Attack my test plan — what scenarios am I not covering?" |
| **Rex** | Before deploy, on infrastructure decisions | IaC configs, platform prerequisites, pipeline designs | "Attack this deployment plan — what will break in prod?" |

The user asks their **current buddy** directly — no handoff needed:
- "Ada, run an adversary review on this spec before I approve it"
- "Aldo, attack this architecture decision"
- "Cody, stress-test my approach before I start coding"

The buddy running it should use **read-only tools** (Read, Grep, Glob) — no edits
to the artifact being reviewed.

### Phase-specific attack vectors

Each buddy adds its own domain expertise to the general attack vectors (§ "Step 1"):

| Buddy | Additional attack vectors |
|---|---|
| **Ada** | Missing personas, missing regulatory constraints, ambiguous acceptance criteria, untestable requirements |
| **Aldo** | Single points of failure, missing fallbacks, scalability assumptions, coupling risks, missing ADR for significant decisions |
| **Cody** | Concurrency bugs, missing input validation, unhandled error propagation, missing rollback logic, performance blind spots |
| **Lex** | Spec↔code drift, missing tests for edge cases in spec, compliance gaps, cross-cutting concerns not addressed |
| **Tess** | Missing negative tests, untested error paths, coverage gaps in integration boundaries, flaky-test risks |
| **Rex** | Missing health checks, secret rotation gaps, missing capacity planning, disaster recovery gaps, permission over-provisioning |

## Model tier

**Tier 3 (Heavy / Opus)** recommended. The attack + self-refutation loop requires
deep reasoning about what's absent, not pattern-matching on what's present.
Tier 2 (Sonnet) works for simpler artifacts but may miss subtle assumption gaps.

## Removing this skill

This skill has zero dependencies. No gate references it, no buddy requires it, no
trigger fires it. To remove: delete this skill folder. Nothing else changes.
