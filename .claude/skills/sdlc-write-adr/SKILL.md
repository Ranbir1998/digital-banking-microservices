---
name: sdlc-write-adr
description: >-
  Writes or updates an ADR in docs/adr/: Context, Decision, Consequences, mandatory Alternatives,
  status lifecycle. Use when a structural decision has no accepted ADR, or an
  ADR is asked for, reviewed or stale.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "aldo"
  phase: "02"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-write-adr — Write an Architecture Decision Record

> One structural decision per ADR, written before the code that depends on it. Mid-PR architecture
> debates mean the ADR is missing — the ADR should already exist when coding starts.

## Rules that always apply

- Check `docs/adr/` first: an accepted ADR that covers the decision is referenced from the spec, not re-decided.
- Forces come from a spec, the user or the code; none → ask one question or mark each "Assumption — confirm" (never invent one).
- "Alternatives considered" is mandatory: ≥ 2 options and why each was rejected, or the ADR can't be accepted.
- A new ADR starts `proposed`; only the Architect's / Tech Lead's approval makes it `accepted` (brownfield, already in the code: `accepted (retroactive)`).
- Keep the body current (body, diagrams, Revision History in the same PR) or supersede it; a revision note alone is not enough.
- The commit cites the spec the decision serves (none: ask for the Task / enabler item); `TS-FRAMEWORK-MAINT` only for framework maintenance.
- Org-wide decisions go to the Architecture board (`agent.md §11`); numbers are never reused.

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness — first, before you write a line of the ADR.** Load `sdlc-prepare-deliverable` and run
   its "Order — before every deliverable" for this ADR (inputs, an existing ADR in `docs/adr/`, the effort estimate, a 2–4 line confirmation).
   Ready here = "Inputs to read first" 1–2: the spec or Task the decision serves, and its forces.
   **NEXT:** step 2.
2. **Patterns.** Load `sdlc-architecture-patterns` — read its index, then only the pillars the decision
   touches ("Inputs to read first" 3). Agent code: also `sdlc-stack-agentic-ai` (item 4).
   **NEXT:** step 3.
3. **Decide and draft.** "Steps" 1–4: decide new, reference, update or supersede; number and name it;
   fill the template, "Alternatives considered" included.
   **NEXT:** step 4 (an accepted ADR already covers it: reference it from the spec, then step 6).
4. **Diagram and status.** "Steps" 5–7: the C4 diagram when boundaries change
   (`sdlc-draw-architecture-diagrams`), the MADR status and, for an update, a body kept current.
   **NEXT:** step 5.
5. **Check and link.** Run "Quality check before handing the ADR over", then "Steps" 8 (link it) and
   offer 9 (stress test).
   **NEXT:** step 6.
6. **Hand over.** Show the ADR and the forces marked "Assumption — confirm". After the user approves:
   load `sdlc-sync-artifacts` and follow it ("Commit message"); sub-agent: return the file path and the
   open questions instead. The spec's Phase 02 is complete: load `sdlc-hand-off`.
   **NEXT:** done — end with a next-step suggestion to the user.

## When to use

- **New ADR required when:** a structural decision is not covered by an existing accepted ADR; a
  module boundary changes; a new external dependency (any new top-level dependency needs an ADR); a
  new public-contract surface; a cross-cutting pattern (auth, logging, error handling).
- **Existing ADR reference instead when:** a previously accepted ADR (`status: accepted`) covers the
  decision. Back-link it from the spec; don't re-decide.
- **Structural refactor** (module boundaries, public abstractions, layering, cross-cutting patterns,
  anything an existing ADR captures): the ADR is authored or updated and accepted **first**, then an AC
  referencing it is added to the spec, then Cody implements. Phase 02 owns this step, not Phase 03.
- **An ADR has gone stale** — a refactor or later decision changed what it describes.
- **Brownfield assessment:** decisions found in the code are documented as retroactive ADRs
  (`status: accepted (retroactive)`, not `proposed`).
- **Org-wide decisions:** never authored alone — escalate to the Architecture board (`agent.md §11`).

## Inputs to read first

**The forces come from a spec, the user or the code — never invent one.** A driver nobody stated (a
30-day retention need, a consumer list, a throughput figure, a compliance rule) is not a force. None
given → ask one question ("What drives this — which consumers, ordering, retention, volume?"), or
write each force you infer as *"Assumption — confirm"* in Context and list them in your read-back.

1. The spec the decision serves (`specs/<level>-####.md`) — `data_model`, `api_contract`, `security`,
   `dependencies`, and the parent Feature's `feature_level_adrs` / `shared_security_posture`. No spec
   yet → ask the user for the Story, or the Task / enabler item, the decision serves (it goes in the
   commit).
2. **Existing ADRs** in `docs/adr/` (and your personal-memory ADR registry shorthand, e.g.
   "OIDC → ADR-0010") — before creating anything, per the `sdlc-prepare-deliverable` skill (Existing
   artifact check).
3. **The `sdlc-architecture-patterns` skill** — read its index, then only the patterns relevant to the
   decision. If one applies, reference it in the ADR ("Adopts the … pattern"); if none fits, say why
   in the Context section.
4. For a decision that touches LangGraph / LangChain / agent code (whatever `stack` says — the skill is
   always installed), the `sdlc-stack-agentic-ai` skill — its communication patterns
   (intra-framework, inter-container same framework, cross-framework A2A) and agent classification.
5. `agent.md §12` (tech stack `§12.2`, constraints `§12.6`, deployment `§12.9`) and `agent.md §11`
   (escalation rules).

## Steps

1. **Decide: new, reference, update or supersede.** Accepted ADR already covers it → reference it from
   the spec and stop. Existing ADR is close but stale → update or supersede it (step 7).
2. **Number and name it.** Take the next unused number in `docs/adr/`, four digits zero-padded
   (`0042`); numbers are never reused — a superseded ADR keeps its number. File:
   `docs/adr/NNNN-<slug>.md`, slug in kebab-case (`0042-payments-idempotency.md`). Cite it as
   `ADR-NNNN` everywhere else (specs, PRs, commits).
3. **Fill the template** — [assets/adr-template.md](assets/adr-template.md); read it every time you
   write an ADR. Context states the forces, constraints and problem in plain language; Decision is one
   concrete paragraph; Consequences lists positive, negative and the follow-ups required. A filled
   example: [references/example-adr.md](references/example-adr.md) — read it when unsure of the depth.
4. **Alternatives considered is MANDATORY.** List at least 2 options that were evaluated and why each
   was rejected. An ADR without alternatives is incomplete and cannot be accepted. For agentic ADRs the
   alternatives reference the `sdlc-stack-agentic-ai` communication patterns where applicable; cite
   options from the `sdlc-architecture-patterns` skill or stack-specific alternatives.
5. **Diagram when boundaries change.** If the ADR introduces or changes module boundaries, offer the
   component interaction (C4) diagram — the `sdlc-draw-architecture-diagrams` skill, template 3 —
   placed inside the ADR body after the "Decision" section. Mermaid only; never PNG / Visio.
6. **Status — MADR lifecycle.** A new ADR starts `proposed`. `proposed → accepted` when the Architect
   approves — the approval is recorded in the ADR's `Status` field. A retroactive ADR (brownfield — the
   decision is already in the code) starts at `accepted (retroactive)`. From `accepted`, the terminal
   states are **either** `deprecated` **or** `superseded by NNNN` — alternatives, not sequential. A spec
   moves to `design_approved` only when every structural decision has an ADR at `Status: accepted` (or an
   existing ADR confirmed sufficient).
7. **Keep the body current.** When a refactor or a later decision changes what an ADR describes, either
   (a) update the ADR body + its Mermaid diagrams + add a row to its Revision History table (the
   template's last section; format and rules: the `sdlc-prepare-deliverable` skill) in the same PR, or
   (b) supersede it with a new ADR and mark the old one `Superseded by NNNN`. A revision note alone is not
   enough — rewrite the Decision and Consequences to match. An accepted ADR whose body contradicts the
   current code is a defect; the PR cannot merge alongside it.
8. **Link it.** Back-link the ADR from the spec (Feature specs: `feature_level_adrs`), and list it in
   the PR description's `## ADRs` section (the `sdlc-describe-pr` skill).
9. **Optional stress test.** Offer an adversary review of the decision (the `sdlc-run-adversary-review`
   skill); for an auth or trust boundary, a security review (the `sdlc-review-security` skill).
10. **Commit and push** after the user approves (the `sdlc-sync-artifacts` skill).

## Commit message

`<type>(<scope>): <SPEC-ID> <summary>` (`agent.md §9`) — type `docs`, scope `adr`, the spec the decision
serves first in the subject, then the ADR id:

```
docs(adr): US-1240 ADR-0042 payments service idempotency keys

<body — optional, why not what>

Refs: ADO/US-1240, ADR-0042
```

No spec names the decision yet → ask the user for the Story, or the Task / enabler item, it serves;
never fall back to a maintenance id. `TS-FRAMEWORK-MAINT` is only for framework maintenance — e.g. a
retroactive ADR written during the brownfield assessment:
`docs(adr): TS-FRAMEWORK-MAINT ADR-0007 retroactive session storage decision`.

## Quality check before handing the ADR over

- Follows the template (Context, Decision, Consequences, Alternatives)?
- Alternatives Considered present with ≥ 2 options + rejection reasons?
- For agentic ADRs: references the communication patterns from the `sdlc-stack-agentic-ai` skill?
- Status is correct (`proposed` for new, `accepted` if approved, `accepted (retroactive)` for a
  brownfield decision already in the code)?
- ADR body matches what was actually designed (not stale from a prior iteration)?
- Revision History entry added if updating an existing ADR?

## Anti-patterns

- ADRs that are decisions without alternatives considered.
- An ADR body that contradicts the current codebase — stale ADRs are architectural debt.
- ADR-less structural decisions; mid-PR architecture debates.
- Diagrams as PNG / Visio committed to the repo.
- A Revision History entry added without rewriting the body to match the new decision.
