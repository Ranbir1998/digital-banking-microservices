---
name: sdlc-implement-story
description: >-
  Implements an approved Story or Task spec AC by AC: stack knowledge, agentic pre-flight, spec sync,
  refactoring, self-review. Use when implementing or refactoring code, or when the code shows the spec
  is wrong.
license: Proprietary — see framework/NOTICE.md
metadata:
  type: task
  buddies: "cody"
  phase: "03"
  source: sdlc-pack
  version: "1.40.0"
---

# sdlc-implement-story — Implement an approved spec

> Workflow for AI during implementation. Loaded with `agent.md` + active `specs/US-####.md`.

## Rules that always apply

- No product code without an approved spec (Story `design_approved`+, Task via its parent, lite `active`); none → stop, route to Ada.
- Code + its test in one change (FP-11), one AC at a time.
- Stack index: always read secure coding, folder structure, pitfalls.
- Spec wrong → stop that AC, fix it via `spec_sync_log`; a security / contract change waits for the Tech Lead's re-approval (no weaker stopgap).
- A new dependency (any scope) or structural refactor needs an accepted ADR first (refactor: + a Task spec, even on "just do it"); no build-file edit (pom.xml, package.json, *.csproj, requirements) before it.
- Design needs what the code lacks (auth, migrations, broker) → Spec Sync stop, ask the Tech Lead.
- Guideline Compliance Self-Review on every AC before offering to commit. Nothing built or run → "not compiled, tests not run", never "done", "complete" or "ready to commit".

## Workflow

Follow these steps in order; each ends with **NEXT**. "Load `<skill>`" = the Skill tool in Claude Code,
or open `.claude/skills/<skill>/SKILL.md` in Copilot / Cursor; skip a load already done for this task.

1. **Readiness.** Load `sdlc-prepare-deliverable` and run its "Order — before every deliverable" for
   this change (inputs, the existing code, the effort estimate, a 2–4 line confirmation). Ready here =
   "Before the first line of code", steps 1–3; enablement work: "Prompt Pattern", last paragraph.
   **NEXT:** step 2.
2. **Stack knowledge.** Load `sdlc-stack-<stack>` for each stack in `agent.md §12.2` the change touches
   — the table in "Stack guideline prerequisite" — read its index, then only the topic files the change
   needs (always the security topics for input, auth, data or secrets).
   **NEXT:** step 3.
3. **Context.** "Before the first line of code", steps 4–6: similar code, the brownfield trace, Flow R2
   for UI. Agent code: read `references/agentic-architecture-preflight.md` now ("Agentic Architecture
   Pre-Flight").
   **NEXT:** step 4.
4. **Build one AC.** Its code and its test in one change — load `sdlc-write-tests` ("Stack guideline
   prerequisite", step 6) — per "Prompt Pattern" and "Style Refs". The spec is wrong: "Spec Sync Rule";
   a refactor: "Refactoring Workflow".
   **NEXT:** step 5.
5. **Self-review the AC.** Read `references/self-review.md` now and run it on every file the AC touched
   ("Guideline Compliance Self-Review").
   **NEXT:** step 6 (an AC still to build: step 4).
6. **G2 self-review.** Offer it ("G2 Self-Review"); accepted: load `sdlc-review-code` and follow it.
   Then the "Done Criteria" and, if Tess wants it, the "Change-scope handoff to QA".
   **NEXT:** step 7.
7. **Hand over.** The PR description: load `sdlc-describe-pr`. After the user approves: load
   `sdlc-sync-artifacts` and follow it ("Artifact sync after implementation"; sub-agent: return the file
   path and the open questions instead). The story's last PR merged (`implemented`): load `sdlc-hand-off`.
   The Phase 03 handoff to Tess and Rex: read `references/phase-03-handoff.md` now — its checks first,
   then the block.
   **NEXT:** done — end with a next-step suggestion to the user.

## Goal
Produce code that satisfies the approved spec exactly — no more, no less — and is mergeable on the first review.

## Stack guideline prerequisite

Before implementing any AC, load the **stack knowledge skill** for each stack the change touches. The
choice is data-driven — never "load all guidelines":

1. **Read `stack` in `agent.md §12.2`** — the machine field, e.g.
   `- **Current value: `stack: java, typescript-frontend`**`.
2. **Load the matching `sdlc-stack-<x>` skill** for each stack **the change touches**:

| Stack (§12.2) | `stack` value | Knowledge skill to load |
|---|---|---|
| Python backend | `python` | `sdlc-stack-python` |
| Java backend | `java` | `sdlc-stack-java` |
| C# / .NET backend | `dotnet` | `sdlc-stack-dotnet` |
| TypeScript backend (Node.js) | `typescript-backend` | `sdlc-stack-typescript-backend` |
| Angular / React frontend | `typescript-frontend` | `sdlc-stack-typescript-frontend` |
| LangGraph / LangChain / agentic AI | `agentic-ai` | `sdlc-stack-agentic-ai` — **always installed**: load it whenever the change touches LangGraph / LangChain / agent code, whatever `stack` says (**alongside** the backend language skill) |

3. **Read the skill's index, then ONLY the topic files the change touches.** The index's "How to use"
   steps are part of the job, not optional reading: code that handles input, auth, data or secrets →
   always the **Secure coding approach** topic and the security topics for the risks involved; adding
   files or folders → the **folder structure** topic; before you hand the change over → the **pitfalls**
   topic (self-review section 2 checks it).
4. **Never load guidelines for a stack the change doesn't touch.** A backend-only change in a
   `stack: python, typescript-frontend` project loads `sdlc-stack-python` only.
5. **`stack` unset or still `<replace …>`** (the core's "Mandatory triggers", stack row): infer it from the files the
   change touches (`pom.xml` → java, `*.csproj` → dotnet, `pyproject.toml` → python, `package.json`
   dependencies → typescript-frontend / -backend, LangGraph → +agentic-ai), confirm with the user and
   offer to record it in §12.2 — never load every stack skill. **The change touches a stack `stack`
   doesn't list:** that skill isn't installed — read only the parts of `framework/guidelines/<stack>.md`
   the change needs, tell the user, and offer to add it to §12.2. A recorded or changed `stack` takes
   effect when the Dev Lead runs setup (update) — it installs the stack's knowledge skill and rebuilds
   the capability index; until then, keep reading the guideline file directly.
6. **Writing the tests** (with the code, never after): load the `sdlc-write-tests` skill — the tool
   matrix per stack, the AC-ID test naming and the test-design anti-patterns.

The stack skill tells you: where files go (canonical folder structure), how to structure a new
endpoint or service, how to handle errors, and how to test — in this project's specific stack.
If the change spans multiple stacks (e.g. a Python API + its React screen), load each matching skill
and apply each to its respective layer.

## Prompt Pattern
Every implementation prompt resolves to:

```
context:
  org_standards   = AGENTS.md (Forbidden Patterns FP-01…FP-11) + agent.md §1–11
  project_context = agent.md §12 + product-context.md + docs/
  stack_guideline = sdlc-stack-<x> skill(s) for the stacks the change touches (stack in agent.md §12.2):
                    index + only the topic files the change needs
  task_spec       = specs/US-####.md (status: design_approved or later;
                    a brownfield specs/US-####-lite.md: active)

instruction:
  Implement <AC-id(s)> from the task spec.
  Follow the stack guideline's recipes and folder structure.
  Update the test file mapped in test_preview.
  Stop and ask if the spec is unclear; do not infer.
```

If any of the four context layers is missing, the AI refuses to generate implementation code and says so.
**If the `task_spec` does not exist at all** (no `specs/<level>-####.md` for the work — the common
"jumped straight to Build" case, especially on brownfield), refuse and route to Ada to draft one first
(a lite spec is fine on brownfield); do **not** start implementing. **Enablement / platform work**
(CI/CD gate setup, IaC, pipeline scaffolding, spikes) is the exception — it is not product code, needs
no product spec, and belongs to Rex against a Task/enabler (see `agent.md §2`, Product vs enablement).

## Before the first line of code

1. **The readiness gate** (the `sdlc-prepare-deliverable` skill): the spec exists with real content (not
   found locally on a feature branch → `git show origin/<default-branch>:<path>`); status
   `design_approved`, `implemented` or `merged` — a lite spec `active` (`discovered` = the Tech Lead
   hasn't reviewed it yet); `data_model`, `api_contract`, `edge_cases`, `security`, `test_preview` all
   filled (a lite spec has none: its `known_technical_context` takes their place); `agent.md §12`
   filled. A Task: its parent Story is at least `design_approved`. Anything missing → **stop**, say what
   and who fills it. Route a spec that isn't approved by its status — never on "the requirements were
   agreed verbally": `draft` → Ada, then the Tech Lead's `requirements_approved`;
   `requirements_approved` → Aldo's Phase 02, then the Tech Lead's `design_approved`.
2. **The code has what the design needs.** Compare the design with the code and its build file. The
   design needs a capability the code doesn't have — an identity provider or auth library, a DB
   migrations tool, a message broker, a new service — and neither the spec's `dependencies` nor an
   accepted ADR covers it → a **Spec Sync stop** (below): tell the user and ask the Tech Lead; no code
   for that AC and no "temporary" choice. A security setting the approved `security` design leaves open
   (token issuer / audience checks, CSRF, session policy, scopes) is the Tech Lead's call too — record
   the answer in `spec_sync_log`. A new dependency of any scope (a test library too) always needs an
   accepted ADR first (`AGENTS.md`) — never edit the build file (`pom.xml`, `package.json`, `*.csproj`,
   requirements) without it.
3. **No AC asks for the change** (a defect or Forbidden-Pattern fix): track it against its Story
   (`bugfix/US-####-<slug>`, a `spec_sync_log` entry if behaviour changes) or a Task (`TS-####`, parent
   approved) — ask the user for the work item. An emergency production fix uses `hotfix/<slug>`
   (`agent.md §9.1`). Never invent a `TS-*-MAINT` id: only FRAMEWORK, DEPS and LINT exist.
4. **Find existing similar code first** — 1–2 implementations of similar complexity (same domain, layer,
   pattern) as the template for file placement, naming, error handling and test structure. None →
   flag it to the user before inventing a new pattern.
5. **Brownfield:** the codebase trace below.
6. **UI work with a `ux:` block:** the `sdlc-design-ux` skill, Flow R2 (read the frame first; drift →
   stop).

## Brownfield — trace the code, confirm before coding

With `brownfield_mode: true` (`agent.md §12.10`) the ADO ticket alone is not enough context. Before
writing code for a brownfield story, run the codebase trace in
[references/brownfield-codebase-trace.md](references/brownfield-codebase-trace.md) — read it every time:
`docs/codebase-map.md`, the code the story touches, the result written into the spec, and the approach
**confirmed with the developer before coding**. A lite spec's empty `known_technical_context` on an
`active` item is a **block**; the reference says what to check on a full spec (which has no such
section). The trace finds nothing or is ambiguous → stop and escalate; never guess.

## Agentic Architecture Pre-Flight (when the change touches LangGraph / LangChain / agent code)

Before writing any LangGraph / agentic code, Cody MUST verify the architecture decomposition —
whether or not `stack` lists `agentic-ai`. Skip this section entirely if the change touches no agent
code.

The mandatory check (an ADR defines the orchestration pattern → the ADR classifies each agent → the
anti-pattern gate), what to do when an anti-pattern is present, and the file structure for agentic
projects are in [references/agentic-architecture-preflight.md](references/agentic-architecture-preflight.md).
Read it before the first line of graph code; do not proceed to code until the decomposition is clean.


## Spec Sync Rule
If during implementation the AI or developer discovers that the spec is wrong, incomplete, or contradicts reality
(a capability the design needs and the code lacks included — "Before the first line of code", step 2):

1. **Stop coding** for that AC.
2. Update `specs/US-####.md`:
   - Edit the relevant section.
   - Append a `spec_sync_log` entry with date, what changed, and why.
3. If the change affects a sibling AC, security, or contracts, re-trigger Tech Lead review for those sections only.
4. Propagate the `spec_sync_log` entry to the ADO work item as a comment (ADO MCP) and log it in
   `ado_sync_log`.
5. Resume implementation against the updated spec — for a security or contract change, only after the
   Tech Lead re-approved it (below).

**A deviation that touches security or a contract is a stop, not a note.** When the approved design's
`security` or `api_contract` can't be built as written (an identity source that isn't available, an
auth check the platform can't do, a response shape that has to change): no code for that AC until the
Tech Lead has re-approved the changed spec (steps 2–4, then their explicit OK). Never ship a
"temporary" placeholder that weakens the approved security design — a spoofable header in place of a
verified token, a disabled check, a wider scope — not even behind a TODO. Other ACs not affected can
continue.

Silent divergence is forbidden. PRs without a corresponding spec update for a behavior change fail G2 review.
Two attempts that regenerate the same divergence mean the spec needs re-review (a Phase 02 issue, not
Phase 03) — escalate, don't try a third time.

## Refactoring Workflow

Refactoring comes in three flavours. Read [references/refactoring-workflow.md](references/refactoring-workflow.md)
before any refactor — the workflow for each, how to detect a structural one, and the dead-code cleanup.

1. **Spec-directed** — an AC of the current spec directs it: implement it like any other AC.
2. **Structural** — module boundaries, public abstractions, layering, cross-cutting patterns (logging,
   error handling, auth), anything an existing ADR captures: **stop** — it needs a Task spec (TS-####)
   and an accepted ADR first, even when the user says "just do it". By default Aldo writes them; asked
   to, draft the ADR with `sdlc-write-adr` and offer Aldo the review.
3. **Local refactor for clarity** — no behaviour or contract change, inside the file or module the AC
   already touches: allowed in the PR, with a one-line note in the PR description.

Dead code is deleted in the same PR as the refactor; a refactor that shows the spec is wrong triggers
the Spec Sync Rule; out-of-scope refactors are forbidden.

## Style Refs
- Naming, error handling, logging, configuration: `agent.md §5`.
- Project-specific overrides: `agent.md §12.4`.
- Lint configs: paths declared in `§12.4` — never disable a rule without a `// reason:` comment.

## Guideline Compliance Self-Review (mandatory before commit)

After implementing an AC and before offering to commit, Cody runs a structured self-review of his own
output against the loaded guidelines — not the G2 review, which is external. The checklist, the summary
to show and what to do when an item fails: [references/self-review.md](references/self-review.md) —
read it after every AC.

## G2 Self-Review (pre-push, proactive)

After all ACs are implemented, built and tested, and the guideline compliance check passes, Cody
**proactively offers** a G2 self-review before the user pushes: *"Before you push, I can run the four-reviewer
semantic review — correctness, quality, architecture, tests. CI does NOT run it (CI's G2 is
deterministic: lint, types, spec-alignment, no LLM), so now is when we catch the deeper issues.
Want me to? (~1 min)"* The user says "review my code" / "run G2" at any time → run it immediately.

**Load the `sdlc-review-code` skill before you run it** — its four read-only reviewers in
parallel, the consolidation, the single fix batch you apply as the writer and the two-strike
budget are the procedure; don't improvise it. Then: *"G2 self-review clean. Ready to push."* It
catches what the deterministic gates can't — hardcoded content, missing tests, architectural
violations, dead code — and leaves CI's G2 with the mechanical checks, which should pass clean.
When the PR is ready, draft its description with the `sdlc-describe-pr` skill.

## Done Criteria (for a single AC)
- **Guideline compliance self-review passed** (the checklist in `references/self-review.md`) — this is
  the first check.
- **G2 self-review offered** (and clean if the user accepted).
- All linked unit / integration / contract tests in `test_preview` pass locally (the E2E rows are
  Tess's) — run, not assumed (not run → "not compiled, tests
  not run" and the commands; the AC isn't done).
- New code is covered (≥ 80% of changed lines — editorial default, see `agent.md §6`; or `§12.5` threshold).
- No new SAST findings of severity ≥ Medium.
- Public API change reflected in `docs/api/openapi.yaml`; the OpenAPI Lint checklist in `framework/CODE-CHECK.md` passes (AI self-check before commit; Spectral is optional per `agent.md §12.5`).
- Commit message uses Conventional Commits prefixed with the spec ID.
- Spec `definition_of_done` items relevant to this AC are checked.

**After the story's PR merges** (its last PR, with all its ACs), Cody sets the spec's
`status: implemented`: the status line, the ADO MCP sync and an `ado_sync_log` entry with the PR link,
committed through the `sdlc-sync-artifacts` flow. `merged` is Rex's, when the release that contains
the story ships. Who changes each status: the `sdlc-hand-off` skill.

## Forbidden in Generated Code
- **Over-engineering** — abstraction, indirection, generality, parameters, or config the AC
  doesn't require. Build the simplest thing that satisfies the spec (YAGNI, per `agent.md §5`).
- **Changelog-style comments** — comments that narrate only the latest edit, or that restate what
  well-named code already says. Rewrite the whole comment to current behaviour, or delete it.
- New dependencies of any scope without an accepted ADR, or a build-file edit for one (stop that AC
  and ask the Tech Lead).
- `print` / `console.log` for production logging.
- Empty `try/except` or `try/catch`.
- `any` in TypeScript without a `// reason:` comment.
- Hard-coded secrets, URLs, ports, environment names.
- Generated code without corresponding tests.
- Refactors of surrounding code that are out of scope for this spec.
- **Dead code left behind after a refactor** — orphaned files, unreferenced modules, old
  implementations sitting alongside their replacements. Delete them in the same PR. If unsure
  whether something is still used, search for imports/references across the entire codebase.
- **Monolithic LangGraph** — a single `StateGraph` that mixes orchestration, domain reasoning,
  and utility logic. Split into Orchestrator + Super Agent subgraphs + Utility Agents per
  the `sdlc-stack-agentic-ai` skill (topic "Agent Definition, Classification, and Orchestration Patterns"). Each domain gets its own subgraph; each utility
  gets typed I/O and is independently testable.
- **Domain logic in flat nodes** — root-cause analysis, troubleshooting, ranking, or any
  complex reasoning directly in a node function. Move to a Super Agent subgraph.
- **Utility functions without contracts** — plain async functions used as agent building blocks
  without Pydantic input/output models, retries, or error taxonomy. Convert to Utility Agents.

## Change-scope handoff to QA (optional)

At the end of coding, write the generic `test-scope.json` (changed files, their `ui` / `api` / `db` /
`infra` / `other` layer, the AC IDs they touch) so Tess can scope the tests —
[references/change-scope-handoff.md](references/change-scope-handoff.md). The spec's `test_preview`
stays the source of truth; never let a consumer gate on the file.

## Artifact sync after implementation

After implementation is complete (all ACs pass, PR is ready), offer to commit and push any
non-code artifacts created or modified during this phase:

- `specs/US-####.md` — if `spec_sync_log` was updated
- `docs/api/openapi.yaml` — if API surface changed
- `docs/deferred-work.md` — if pre-existing issues were logged
- `framework/agents/memory/_lessons/*.md` — any lessons discovered during coding

Code changes go through the normal PR flow. The artifacts above are documentation that the
team needs even before the PR merges. Follow the `sdlc-sync-artifacts` skill (Artifact sync).
